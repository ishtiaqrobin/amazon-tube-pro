"""Verification helper: checks a rendered video for silent audio gaps.

Usage:
    python verify_output.py "files_created/wearable_cameras/wearable_cameras.mp4"

Reports total duration, audio stream presence and any silent stretches longer
than --min (default 2 seconds). Long silent stretches usually mean a TTS
segment failed to generate.
"""
import json
import re
import subprocess
import sys


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def main():
    if len(sys.argv) < 2:
        print("usage: python verify_output.py <video> [min_silence_seconds]")
        return 1
    video = sys.argv[1]
    min_silence = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0

    info = probe(video)
    duration = float(info["format"].get("duration", 0))
    audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
    print(f"file      : {video}")
    print(f"duration  : {duration:.2f}s")
    print(f"audio     : {len(audio)} stream(s)")
    if not audio:
        print("RESULT: NO AUDIO STREAM")
        return 1
    for a in audio:
        print(f"  codec={a.get('codec_name')} rate={a.get('sample_rate')} channels={a.get('channels')}")

    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", video,
         "-af", f"silencedetect=noise=-45dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", res.stderr)]

    gaps = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else duration
        gaps.append((s, e, e - s))

    if not gaps:
        print(f"RESULT: OK - no silence longer than {min_silence}s")
        return 0

    print(f"silent gaps (> {min_silence}s): {len(gaps)}")
    total_silence = 0.0
    for s, e, d in gaps:
        total_silence += d
        print(f"  {s:8.2f}s -> {e:8.2f}s   ({d:.2f}s)")
    pct = (total_silence / duration * 100) if duration else 0
    print(f"total silent: {total_silence:.2f}s ({pct:.1f}% of video)")
    print("RESULT: WARN - long silent stretches detected" if pct > 5 else "RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

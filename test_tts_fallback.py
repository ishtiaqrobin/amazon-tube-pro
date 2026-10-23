"""Worst-case test: the online TTS service never recovers.

The primary pass should queue the segment (no silent render yet), and the
recovery pass should then produce audio with the local offline voice so the
rendered video is never silent.
"""
import asyncio
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "app_files"))
import amazon_video_maker as avm
from edge_tts.exceptions import NoAudioReceived

OUT = "tts_fallback_test"
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

avm.TTS_SERVICE = "edge"
avm.TTS_MAX_ATTEMPTS = 2
avm._tts_retry_delay = lambda a: 0.01


async def always_fail(text, out, voice, attempt):
    raise NoAudioReceived("No audio was received.")


async def main():
    avm._synthesize_edge = always_fail          # simulate a total outage
    path = os.path.join(OUT, "outage.mp3")

    first = await avm.generate_tts("Number 1. These are the top six wearable cameras.", path)
    print(f"primary pass  : {first} | pending={len(avm._tts_pending_failures)} | exists={os.path.exists(path)}")

    await avm.retry_pending_tts(pause_seconds=0)
    dur = avm.get_audio_duration(path) if os.path.exists(path) else 0
    size = os.path.getsize(path) if os.path.exists(path) else 0
    print(f"after recovery: exists={os.path.exists(path)} size={size} duration={dur:.2f}s pending={len(avm._tts_pending_failures)}")
    print("PASS" if size > 1024 and dur > 1.0 else "FAIL")


asyncio.run(main())

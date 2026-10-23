import asyncio, os, sys, shutil
sys.path.insert(0, os.path.join(os.getcwd(), "app_files"))
import amazon_video_maker as avm
from edge_tts.exceptions import NoAudioReceived

avm.TTS_SERVICE = "edge"
OUT = "tts_recovery_test"; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
REAL = avm._synthesize_edge
real_delay = avm._tts_retry_delay
# fast retries for the test
avm._tts_retry_delay = lambda a: 0.01
avm.TTS_MAX_ATTEMPTS = 3

async def always_fail(text, out, voice, attempt):
    raise NoAudioReceived("No audio was received.")

async def main():
    path = os.path.join(OUT, "fail_then_recover.mp3")
    avm._synthesize_edge = always_fail
    r = await avm.generate_tts("Number 1", path)
    print("first pass result:", r, "| pending:", len(avm._tts_pending_failures), "| file exists:", os.path.exists(path))

    avm._synthesize_edge = REAL          # service "recovers"
    avm.TTS_MAX_ATTEMPTS = 12
    n = await avm.retry_pending_tts(pause_seconds=0)
    print("recovery pass:", n, "| file exists:", os.path.exists(path), "| size:", os.path.getsize(path) if os.path.exists(path) else 0)
    print("pending after recovery:", len(avm._tts_pending_failures))

asyncio.run(main())

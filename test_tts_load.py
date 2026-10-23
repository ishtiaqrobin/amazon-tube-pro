"""Live load test: mimics the pipeline (multiple products in threads, several
TTS segments per product) to verify pacing + retries keep every segment valid.
"""
import asyncio
import os
import shutil
import sys
import threading

sys.path.insert(0, os.path.join(os.getcwd(), "app_files"))
import amazon_video_maker as avm

avm.TTS_SERVICE = "edge"
OUT = "tts_load_test"
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

TEXTS = [
    "Top 6 Best Wearable Cameras",
    "Number 1",
    "Meet the DINOBROS Dinosaur Scooter Toys. These pull back cars are built for little hands.",
    "Number 2",
    "The QIO CHUANG emergency blankets keep your family warm in any survival situation.",
    "Number 3",
    "Thanks for watching! Check the links in description to find these products on Amazon.",
    "Number 4",
    "This mini body camera records crisp 1080p video with audio in a pocket sized shell.",
]

results = {}
lock = threading.Lock()


def worker(idx):
    async def run():
        paths = []
        tasks = []
        for j, text in enumerate(TEXTS):
            path = os.path.join(OUT, f"w{idx}_{j}.mp3")
            tasks.append(avm.generate_tts(text, path))
        await asyncio.gather(*tasks)
        for j in range(len(TEXTS)):
            path = os.path.join(OUT, f"w{idx}_{j}.mp3")
            paths.append(avm._tts_file_is_valid(path))
        with lock:
            results[idx] = paths

    asyncio.run(run())


threads = [threading.Thread(target=worker, args=(i,)) for i in range(1, 5)]
for t in threads:
    t.start()
for t in threads:
    t.join()

total = sum(len(v) for v in results.values())
ok = sum(1 for v in results.values() for x in v if x)
print(f"\nRESULT: {ok}/{total} segments generated successfully")
for idx in sorted(results):
    print(f"  worker {idx}: {results[idx]}")
print("PENDING FAILURES:", len(avm._tts_pending_failures))

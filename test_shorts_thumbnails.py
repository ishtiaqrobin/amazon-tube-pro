"""Fast Shorts-thumbnail visual check.

Cuts product images out once (cached), then renders every template. Keeps the
run short enough to iterate on the design.
"""
import glob
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.join(os.getcwd(), "app_files"))
import thumbnail_generator as tg

OUT = "shorts_thumb_test"
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)

APP = os.path.join(os.getcwd(), "app_files")
BG, AV = os.path.join(APP, "shorts_bg_img"), os.path.join(APP, "avatars")

products = []
for folder in sorted(glob.glob("files_created/*/B*/")):
    imgs = sorted(glob.glob(os.path.join(folder, "*_img_0.jpg")))
    if imgs:
        products.append(imgs[0])

print(f"products: {len(products)}")
TITLE = "Top 5 Best Wearable Cameras 2026 | Body Cameras"

# Warm the cutout cache once; later renders reuse it.
t0 = time.time()
tg._process_product_cutout(products[0], True, "birefnet-general")
print(f"cutout cached in {time.time()-t0:.1f}s")

COMMON = dict(bg_folder=BG, avatar_folder=AV, use_avatar=True,
              overlay_opacity=0.4, bg_blur=12, glow_opacity=0.35,
              font_name="Roboto_Condensed-Black.ttf", model_name="birefnet-general",
              show_year_badge=True)

for tmpl in ["hero", "split", "spotlight", "grid"]:
    imgs = products[:3] if tmpl == "grid" else products[:1]
    tg.generate_shorts_thumbnail(
        product_image_paths=imgs, title_text=TITLE,
        output_path=os.path.join(OUT, f"{tmpl}.jpg"),
        template=tmpl, seed=1234, **COMMON)

# Avatar off, same seed -> everything else identical.
tg.generate_shorts_thumbnail(
    product_image_paths=products[:1], title_text=TITLE,
    output_path=os.path.join(OUT, "hero_no_avatar.jpg"),
    template="hero", seed=1234, **{**COMMON, "use_avatar": False})

# Auto mode across three different keywords -> different layouts/bg.
for i, seed in enumerate([101, 202, 303], start=1):
    tg.generate_shorts_thumbnail(
        product_image_paths=products[:1], title_text=f"Best Wireless Earbuds {i}",
        output_path=os.path.join(OUT, f"auto_{i}.jpg"),
        template="auto", seed=seed, **COMMON)

tg.make_16x9_from_shorts(os.path.join(OUT, "hero.jpg"),
                         os.path.join(OUT, "hero_16x9.jpg"))

from PIL import Image
print("\n--- output ---")
for f in sorted(glob.glob(os.path.join(OUT, "*.jpg"))):
    im = Image.open(f)
    print(f"{os.path.basename(f):18s} {im.size[0]}x{im.size[1]:<5} {os.path.getsize(f)//1024:4d} KB")

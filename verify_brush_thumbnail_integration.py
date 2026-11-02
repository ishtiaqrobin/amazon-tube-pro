import os
import sys
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_files"))
import thumbnail_generator as tg

print("==================================================")
print("Verifying High-CTR Brush & Badge Thumbnail Integration")
print("==================================================")

out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "thumbnail_output_tests")
os.makedirs(out_dir, exist_ok=True)

app_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_files")
bg_dir = os.path.join(app_dir, "bg_img")

# Use real product image from Rooftop_Tent
prod_sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), "files_created", "Rooftop_Tent", "B08KZ57VGH", "B08KZ57VGH_img_0.jpg")
if not os.path.exists(prod_sample):
    prod_sample = None

test_cases = [
    {
        "title": "The 5 Best Cordless Electric Lawn Mowers 2026 | Wireless Electric Lawn Mowers",
        "output": os.path.join(out_dir, "verified_lawn_mower.jpg")
    },
    {
        "title": "The 6 Best Polarized Sunglasses For Men 2026 | Men'S Polarized Sunnies",
        "output": os.path.join(out_dir, "verified_sunglasses.jpg")
    },
    {
        "title": "The 5 Best Portable Tent For Camping 2026 | Car Top Tent",
        "output": os.path.join(out_dir, "verified_tent.jpg")
    }
]

for tc in test_cases:
    print(f"\n--- Testing: '{tc['title']}' ---")
    res = tg.generate_brush_badge_thumbnail(
        product_image_paths=prod_sample,
        title_text=tc["title"],
        output_path=tc["output"],
        bg_folder=bg_dir,
        year="2026",
        font_name="BebasNeue Bold.ttf"
    )
    assert res is True, "Thumbnail generation returned False!"
    assert os.path.exists(tc["output"]), f"Output file missing: {tc['output']}"
    
    img = Image.open(tc["output"])
    print(f"Verified image dimensions: {img.size[0]}x{img.size[1]}, File size: {os.path.getsize(tc['output']) // 1024} KB")
    assert img.size == (1280, 720), f"Incorrect dimensions: {img.size}"

print("\n==================================================")
print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY (3/3)!")
print("==================================================")

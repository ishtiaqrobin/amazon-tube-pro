import os
from PIL import Image, ImageFilter
from rembg import remove

TARGET_RES = (1696, 2528)

def process_image(src_path, dst_path):
    print(f"Processing: {src_path} -> {dst_path}")
    inp = Image.open(src_path)
    cutout = remove(inp)
    
    upscaled = cutout.resize(TARGET_RES, Image.Resampling.LANCZOS)
    
    r, g, b, a = upscaled.split()
    rgb = Image.merge('RGB', (r, g, b))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=3))
    r2, g2, b2 = rgb.split()
    result = Image.merge('RGBA', (r2, g2, b2, a))
    
    result.save(dst_path)
    print(f"Done! Saved: {dst_path} {result.size}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3:
        process_image(sys.argv[1], sys.argv[2])
    else:
        print("Usage: python process_avatars.py <input_image_path> <output_avatar_path>")

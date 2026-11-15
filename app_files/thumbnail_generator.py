import os
import re
import glob
import textwrap
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

NICHE_MAP = {
    "kitchen": [
        "oven", "blender", "air fryer", "airfryer", "microwave", "toaster", "toaster oven",
        "coffee maker", "espresso machine", "espresso", "cookware set", "cookware", "juicer", 
        "refrigerator", "fridge", "knife set", "knife", "grill", "bbq grill", "dishwasher", 
        "food processor", "electric kettle", "kettle", "stand mixer", "mixer", "frying pan", 
        "pan", "pot", "instant pot", "pressure cooker", "deep fryer", "waffle maker", "slow cooker", 
        "crock pot", "rice cooker", "bread maker", "meat grinder", "vacuum sealer", "ice maker", 
        "ice cream maker", "soda maker", "cutting board", "sous vide", "spice rack", "water filter", 
        "pitcher", "food scale", "skillet", "dutch oven", "baking sheet"
    ],
    "electronics": [
        "laptop", "gaming laptop", "headphone", "headphones", "wireless headphones", 
        "noise cancelling headphones", "earbuds", "wireless earbuds", "earphone", "earphones", 
        "monitor", "4k monitor", "gaming monitor", "keyboard", "mechanical keyboard", "mouse", 
        "wireless mouse", "gaming mouse", "speaker", "bluetooth speaker", "soundbar", "home theater", 
        "smartphone", "phone", "iphone", "android", "samsung galaxy", "tv", "television", "oled tv", 
        "qled tv", "camera", "mirrorless camera", "dslr", "vlogging camera", "action camera", "gopro", 
        "tablet", "ipad", "router", "wifi router", "mesh wifi", "smartwatch", "apple watch", 
        "fitness tracker", "projector", "4k projector", "mini projector", "microphone", "usb microphone", 
        "gpu", "graphics card", "cpu", "processor", "pc", "gaming pc", "desktop", "power bank", 
        "portable charger", "external hard drive", "external ssd", "ssd", "usb hub", "docking station", 
        "charger", "wireless charger", "drone", "dash cam", "e-reader", "kindle"
    ],
    "gaming": [
        "gaming chair", "gaming desk", "gaming headset", "headset", "gaming keyboard", 
        "gaming mouse", "gaming monitor", "controller", "gamepad", "ps5", "playstation 5", 
        "playstation", "xbox series x", "xbox", "nintendo switch", "nintendo", "switch oled", 
        "steam deck", "vr headset", "meta quest", "oculus", "capture card", "elgato", 
        "racing wheel", "steering wheel", "flight stick", "arcade stick", "joystick", "console"
    ],
    "fitness": [
        "treadmill", "under desk treadmill", "walking pad", "dumbbell", "dumbbells", 
        "adjustable dumbbells", "yoga mat", "exercise bike", "stationary bike", "spin bike", 
        "rowing machine", "elliptical", "massager", "massage gun", "deep tissue massager", 
        "resistance band", "resistance bands", "pull up bar", "weight bench", "squat rack", 
        "kettlebell", "kettlebells", "jump rope", "foam roller", "ankle weights", "gym bag", 
        "home gym", "ab roller", "exercise ball", "weight vest", "push up board", "pilates bar"
    ],
    "beauty": [
        "hair dryer", "hairdryer", "blow dryer", "straightener", "hair straightener", 
        "flat iron", "curler", "curling iron", "curling wand", "hot air brush", "trimmer", 
        "beard trimmer", "hair clipper", "shaver", "electric shaver", "razor", "skincare", 
        "serum", "moisturizer", "sunscreen", "cleanser", "eye cream", "makeup", "foundation", 
        "lipstick", "vanity mirror", "makeup mirror", "perfume", "cologne", "fragrance", 
        "epilator", "ipl hair removal", "face massager", "guasha", "led face mask", 
        "nail lamp", "nail drill", "dermaroller", "blackhead remover", "facial steamer"
    ],
    "home_decor": [
        "sofa", "couch", "sectional", "lamp", "floor lamp", "table lamp", "desk lamp", 
        "ceiling fan", "pendant light", "chandelier", "curtain", "curtains", "drapes", 
        "chair", "accent chair", "armchair", "recliner", "rocking chair", "table", 
        "coffee table", "dining table", "side table", "end table", "bed", "bed frame", 
        "mattress", "mattress topper", "pillow", "memory foam pillow", "bed sheets", 
        "comforter", "duvet", "blanket", "weighted blanket", "rug", "area rug", "runner rug", 
        "nightstand", "bookshelf", "bookcase", "dresser", "wardrobe", "mirror", 
        "full length mirror", "wall art", "canvas print", "clock", "wall clock", "vase", 
        "plant stand", "organizer", "closet organizer", "shoe rack"
    ],
    "outdoor": [
        "tent", "camping tent", "backpacking tent", "camping", "camping chair", "camp chair", 
        "flashlight", "headlamp", "lantern", "backpack", "hiking backpack", "daypack", 
        "binoculars", "monocular", "sleeping bag", "sleeping pad", "air mattress", "kayak", 
        "inflatable kayak", "paddle board", "sup", "cooler", "rotomolded cooler", "camping cooler", 
        "fire pit", "smokeless fire pit", "canopy", "pop up canopy", "hammock", "camping hammock", 
        "pocket knife", "multi tool", "multitool", "camp stove", "portable stove", "solar charger", 
        "solar generator", "portable power station", "metal detector", "fishing rod", "fishing reel", 
        "tackle box", "hiking boots", "trekking poles"
    ],
    "office": [
        "office chair", "ergonomic chair", "desk chair", "standing desk", "electric standing desk", 
        "computer desk", "desk", "paper shredder", "shredder", "label maker", "thermal printer", 
        "laminator", "file cabinet", "filing cabinet", "desk mat", "desk pad", "mouse pad", 
        "printer", "all in one printer", "laser printer", "scanner", "document camera", 
        "whiteboard", "bulletin board", "desk organizer", "monitor stand", "dual monitor arm", 
        "footrest", "seat cushion", "under desk bike"
    ],
    "tools_home_improvement": [
        "cordless drill", "drill", "impact driver", "power tools", "tool set", "mechanics tool set", 
        "lawn mower", "electric lawn mower", "robot lawn mower", "pressure washer", "power washer", 
        "leaf blower", "cordless leaf blower", "string trimmer", "weed eater", "hedge trimmer", 
        "chainsaw", "chain saw", "mini chainsaw", "circular saw", "miter saw", "jigsaw", 
        "reciprocating saw", "ladder", "telescoping ladder", "step ladder", "generator", 
        "inverter generator", "tool box", "tool chest", "screwdriver set", "socket set", 
        "wrench set", "tape measure", "laser level", "stud finder", "soldering iron", 
        "hot glue gun", "air compressor", "tire inflator", "snow blower", "work light"
    ],
    "automotive": [
        "dash cam", "car dash cam", "dual dash cam", "car vacuum", "portable car vacuum", 
        "car charger", "tire inflator", "portable tire inflator", "jump starter", "car jump starter", 
        "battery jump starter", "car cover", "car phone mount", "phone mount", "car stereo", 
        "apple carplay", "android auto", "car buffer", "polisher", "obd2 scanner", "diagnostic tool", 
        "car seat cover", "seat cover", "floor mats", "car floor mats", "car detailing kit", 
        "radar detector", "backup camera", "roof rack", "cargo carrier", "trunk organizer", 
        "windshield sun shade"
    ],
    "baby_kids": [
        "baby stroller", "stroller", "travel stroller", "double stroller", "car seat", 
        "convertible car seat", "booster seat", "baby monitor", "video baby monitor", "crib", 
        "baby crib", "bassinet", "pack and play", "high chair", "baby high chair", "baby carrier", 
        "baby wrap", "playpen", "baby swing", "baby bouncer", "breast pump", "electric breast pump", 
        "bottle warmer", "baby bottle", "diaper bag", "diaper backpack", "baby walker", 
        "toddler bed", "potty training", "baby bath", "sound machine", "white noise machine", 
        "toys", "lego", "educational toys", "kids scooter", "balance bike"
    ],
    "pets": [
        "dog bed", "orthopedic dog bed", "cat tree", "cat condo", "pet feeder", 
        "automatic pet feeder", "automatic cat feeder", "pet water fountain", "cat water fountain", 
        "pet camera", "dog camera", "dog leash", "retractable leash", "dog harness", 
        "no pull harness", "dog collar", "pet grooming kit", "dog clippers", "cat litter box", 
        "self cleaning litter box", "cat litter", "dog crate", "pet carrier", "dog car seat cover", 
        "dog toys", "chew toys", "cat scratcher", "aquarium", "fish tank", "aquarium filter", 
        "bird cage", "reptile terrarium"
    ],
    "smart_home": [
        "smart plug", "smart outlet", "smart bulb", "smart light bulb", "smart led strip", 
        "security camera", "outdoor security camera", "indoor security camera", "smart lock", 
        "keyless entry door lock", "video doorbell", "smart doorbell", "smart thermostat", 
        "nest thermostat", "ring doorbell", "echo dot", "smart speaker", "smart display", 
        "echo show", "robot vacuum and mop", "robot mop", "smart switch", "smart light switch", 
        "smart sensor", "smart blinds", "smart garage door opener", "smart smoke detector", 
        "smart sprinkler controller"
    ],
    "health_wellness": [
        "air purifier", "hepa air purifier", "humidifier", "cool mist humidifier", 
        "dehumidifier", "blood pressure monitor", "pulse oximeter", "scale", "smart scale", 
        "body fat scale", "electric toothbrush", "sonic toothbrush", "water flosser", 
        "dental flosser", "heating pad", "infrared heating pad", "white noise machine", 
        "sleep sound machine", "eye massager", "foot massager", "leg massager", 
        "posture corrector", "cervical pillow", "red light therapy", "thermometer", "first aid kit"
    ],
    "cleaning_laundry": [
        "vacuum cleaner", "cordless vacuum", "stick vacuum", "upright vacuum", "robot vacuum", 
        "steam mop", "mop and bucket", "spin mop", "carpet cleaner", "carpet shampooer", 
        "spot cleaner", "washing machine", "portable washing machine", "dryer", "clothes steamer", 
        "garment steamer", "steam iron", "ironing board", "laundry basket", "laundry hamper", 
        "drying rack", "window vacuum", "electric scrubber", "trash can", "touchless trash can"
    ],
    "travel_luggage": [
        "luggage set", "luggage", "suitcase", "carry on luggage", "hardside luggage", 
        "spinner luggage", "travel backpack", "carry on backpack", "travel pillow", "neck pillow", 
        "packing cubes", "compression packing cubes", "duffel bag", "weekender bag", "garment bag", 
        "toiletry bag", "hanging toiletry bag", "passport holder", "travel wallet", "luggage scale", 
        "travel adapter", "universal adapter", "umbrella", "travel umbrella"
    ],
    "fashion_apparel": [
        "running shoes", "sneakers", "walking shoes", "tennis shoes", "boots", "hiking boots", 
        "winter boots", "sandals", "dress shoes", "watch", "mens watch", "womens watch", 
        "sunglasses", "polarized sunglasses", "jacket", "winter jacket", "puffer jacket", 
        "rain jacket", "coat", "hoodie", "sweatshirt", "wallet", "rfid wallet", "leather wallet", 
        "handbag", "purse", "crossbody bag", "tote bag", "backpack purse", "belt", "leather belt", 
        "jewelry", "necklace", "bracelet", "earrings", "ring"
    ],
    "audio_musical": [
        "microphone", "vocal microphone", "podcast microphone", "condenser microphone", 
        "dynamic microphone", "studio microphone", "music studio", "recording studio", "studio",
        "guitar", "acoustic guitar", "electric guitar", "bass guitar", 
        "keyboard piano", "digital piano", "synthesizer", "midi keyboard", "audio interface", 
        "studio monitors", "studio headphones", "amplifier", "guitar amp", "drum set", 
        "electronic drum kit", "drum pad", "dj controller", "turntable", "record player", 
        "ukulele", "violin"
    ]
}

def format_thumbnail_title(title_text, use_top=True, use_year=True, year="2026"):
    """
    Formats the title for thumbnails based on whether Top {N} is enabled.
    Note: Year is ALWAYS stripped from the thumbnail title text so that
    it never appears duplicated at the end of the text. When use_year/show_year_badge
    is enabled, the year is rendered cleanly as a bottom-left badge.
    """
    if not title_text:
        return ""
    
    # 1. Take part before '|'
    title = title_text.split('|')[0].strip()
    
    # 2. If use_top is False, remove leading "Top \d+" or "Top "
    if not use_top:
        title = re.sub(r'^\s*top\s*\d*\s*', '', title, flags=re.IGNORECASE).strip()
        # Also clean up any leading punctuation
        title = re.sub(r'^[-:,\s]+', '', title).strip()
    
    # 3. Always remove year from the title text so the year doesn't appear at the end of the text
    if year:
        title = re.sub(rf'\b{re.escape(str(year).strip())}\b', '', title, flags=re.IGNORECASE).strip()
    title = re.sub(r'\b202\d\b|\b203\d\b', '', title).strip()
    
    # Clean up double spaces or dangling punctuation
    title = re.sub(r'\s+', ' ', title).strip()
    title = re.sub(r'\s+[-:]$', '', title).strip()
    
    return title

def _get_images_in_dir(directory):
    """Returns a list of valid image file paths directly inside directory (non-recursive)."""
    if not directory or not os.path.exists(directory) or not os.path.isdir(directory):
        return []
    return [
        os.path.join(directory, f) for f in os.listdir(directory)
        if os.path.isfile(os.path.join(directory, f)) and f.lower().endswith(('.jpg', '.png', '.jpeg', '.webp'))
    ]

def get_product_background(title_text, bg_folder, rng=None):
    """
    Selects a product-related background image based on keywords in title_text.
    Hierarchy:
    1. Matching product subfolder in category (e.g. bg_img/fashion_apparel/running shoes/*)
    2. Product-specific image in niche folder (e.g. bg_img/fashion_apparel/running shoes_1.jpg)
    3. Any random image in niche folder (e.g. bg_img/fashion_apparel/*)
    4. Any random image in root bg_folder (e.g. bg_img/*)

    ``rng`` is optional: when given (Shorts mode) every pick is driven by that
    seeded generator so the same keyword always yields the same layout.
    Landscape callers pass nothing and keep the previous behaviour.
    """
    picker = rng if rng is not None else random
    if not bg_folder or not os.path.exists(bg_folder):
        return None

    # Clean title text before pipe and clean words
    clean_title = title_text.split('|')[0] if title_text else ""
    title_lower = clean_title.lower()
    
    # Normalize title tokens
    title_words = re.findall(r'[a-z0-9]+', title_lower)
    title_norm = ' '.join(title_words)

    # 1. Identify matched niche and matched product keyword from NICHE_MAP
    matched_niche = None
    matched_product = None
    best_match_len = 0
    for niche, keywords in NICHE_MAP.items():
        for keyword in keywords:
            if keyword in title_norm and len(keyword) > best_match_len:
                matched_niche = niche
                matched_product = keyword
                best_match_len = len(keyword)

    # Determine folders to search for matching subfolders
    # Priority: matched niche folder first, then other category folders in bg_folder
    folders_to_check = []
    if matched_niche:
        niche_folder = os.path.join(bg_folder, matched_niche)
        if os.path.exists(niche_folder) and os.path.isdir(niche_folder):
            folders_to_check.append((matched_niche, niche_folder))
    
    for d in sorted(os.listdir(bg_folder)):
        full_d = os.path.join(bg_folder, d)
        if os.path.isdir(full_d) and d != 'downloaded_images' and (not matched_niche or d != matched_niche):
            folders_to_check.append((d, full_d))

    # --- STEP 1: Search for matched subfolder (e.g. 'running shoes' in fashion_apparel) ---
    best_subfolder_match = None
    best_subfolder_score = 0

    for cat_name, cat_dir in folders_to_check:
        try:
            subdirs = [s for s in os.listdir(cat_dir) if os.path.isdir(os.path.join(cat_dir, s))]
        except Exception:
            continue
        for s in subdirs:
            s_norm = re.sub(r'[_\s-]+', ' ', s).strip().lower()
            s_words = set(re.findall(r'[a-z0-9]+', s_norm))
            
            # Match scoring (with singular/plural stemming):
            s_stems = set(w.rstrip('s') for w in s_words)
            title_stems = set(w.rstrip('s') for w in title_words)

            score = 0
            if s_norm in title_norm:
                score = len(s_norm) * 10
            elif s_stems and s_stems.issubset(title_stems):
                score = len(s_norm) * 9
            elif matched_product and (s_norm == matched_product or s_stems == set(w.rstrip('s') for w in matched_product.split())):
                score = len(s_norm) * 8
            else:
                # Check overlapping words (2 or more words matching from title, or 1 strong keyword match)
                overlap = s_stems.intersection(title_stems)
                if len(overlap) >= 2:
                    score = len(overlap) * 5
                elif len(overlap) == 1:
                    matched_w = list(overlap)[0]
                    if matched_w in ['shoe', 'sneaker', 'boot', 'treadmill', 'studio', 'desk', 'gym', 'vanity', 'nursery', 'beach', 'mountain', 'snow', 'patio', 'laundry', 'workshop', 'airport', 'wardrobe', 'tennis', 'racket', 'jacket', 'coat', 'hoodie', 'sweatshirt', 'wallet', 'watch', 'belt', 'sandals', 'sunglass']:
                        score = 4
                    elif len(s_words) == 1:
                        score = 2
            
            if score > best_subfolder_score:
                sub_path = os.path.join(cat_dir, s)
                sub_imgs = _get_images_in_dir(sub_path)
                if sub_imgs:
                    best_subfolder_score = score
                    best_subfolder_match = (sub_path, sub_imgs, s, cat_name)

    if best_subfolder_match:
        sub_path, sub_imgs, s_name, cat_name = best_subfolder_match
        chosen = picker.choice(sub_imgs)
        print(f"[BG MATCH] Found matching subfolder '{s_name}' in '{cat_name}' ({len(sub_imgs)} images): {chosen}")
        return chosen

    # --- STEP 2 & 3: Search within matched niche folder ---
    if matched_niche:
        niche_folder = os.path.join(bg_folder, matched_niche)
        if os.path.exists(niche_folder) and os.path.isdir(niche_folder):
            # 2. Specific product images (e.g. running shoes_1.jpg)
            if matched_product:
                norm_prod = matched_product.lower().replace(" ", "_")
                clean_prod = matched_product.lower()
                specific_matches = []
                for f in os.listdir(niche_folder):
                    f_lower = f.lower()
                    if not f_lower.endswith(('.jpg', '.png', '.jpeg', '.webp')):
                        continue
                    name_part = os.path.splitext(f_lower)[0]
                    if (name_part == clean_prod or name_part == norm_prod or 
                        name_part.startswith(clean_prod + "_") or name_part.startswith(norm_prod + "_") or
                        name_part.startswith(clean_prod + "-") or name_part.startswith(norm_prod + "-") or
                        clean_prod in name_part):
                        specific_matches.append(os.path.join(niche_folder, f))
                
                if specific_matches:
                    chosen = picker.choice(specific_matches)
                    print(f"[BG MATCH] Found specific product background for '{matched_product}' in '{matched_niche}' ({len(specific_matches)} found): {chosen}")
                    return chosen
            
            # 3. Any image in Niche root folder (excluding subfolders)
            niche_files = _get_images_in_dir(niche_folder)
            if niche_files:
                chosen = picker.choice(niche_files)
                print(f"[BG MATCH] Found niche default background for '{matched_niche}': {chosen}")
                return chosen

            # 3b. If niche root is empty, pick from any subfolder in this niche
            all_niche_imgs = []
            for root_dir, _, files in os.walk(niche_folder):
                for f in files:
                    if f.lower().endswith(('.jpg', '.png', '.jpeg', '.webp')) and not f.startswith('.'):
                        all_niche_imgs.append(os.path.join(root_dir, f))
            if all_niche_imgs:
                chosen = picker.choice(all_niche_imgs)
                print(f"[BG MATCH] Found niche fallback background in '{matched_niche}' subfolder: {chosen}")
                return chosen

    # --- STEP 4: Fallback to Root bg_folder images ---
    root_files = _get_images_in_dir(bg_folder)
    if root_files:
        chosen = picker.choice(root_files)
        print(f"[BG MATCH] Using random global background: {chosen}")
        return chosen

    return None

_CUTOUT_MEM_CACHE = {}
_CUTOUT_CACHE_LIMIT = 12


def _cutout_cache_key(img_path, remove_bg, model_name):
    try:
        st = os.stat(img_path)
        return (os.path.abspath(img_path), int(st.st_mtime), st.st_size,
                bool(remove_bg), model_name)
    except OSError:
        return None


def _process_product_cutout(img_path, remove_bg=True, model_name="birefnet-general"):
    """Loads an image and removes background if not transparent, returning RGBA PIL Image.

    Background removal is expensive (several seconds per image), and the same
    product photo is often processed more than once per run. Results are cached
    in memory keyed by path + mtime + size so repeats are instant.
    """
    if not img_path or not os.path.exists(img_path):
        return None

    key = _cutout_cache_key(img_path, remove_bg, model_name)
    if key and key in _CUTOUT_MEM_CACHE:
        return _CUTOUT_MEM_CACHE[key].copy()

    try:
        img = Image.open(img_path).convert("RGBA")
        is_transparent = False
        if img.mode == 'RGBA':
            alpha = img.getchannel('A')
            total_p = img.width * img.height
            trans_p = sum(1 for p in alpha.getdata() if p < 250)
            if (trans_p / total_p) > 0.05:
                is_transparent = True

        if remove_bg and not is_transparent:
            from rembg import remove, new_session
            session = new_session(model_name)
            if img.width > 1200 or img.height > 1200:
                img.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            product_cutout = remove(img, session=session, alpha_matting=False)
        else:
            product_cutout = img

        bbox = product_cutout.getbbox()
        if bbox:
            product_cutout = product_cutout.crop(bbox)

        if key:
            if len(_CUTOUT_MEM_CACHE) >= _CUTOUT_CACHE_LIMIT:
                _CUTOUT_MEM_CACHE.pop(next(iter(_CUTOUT_MEM_CACHE)))
            _CUTOUT_MEM_CACHE[key] = product_cutout
            return product_cutout.copy()
        return product_cutout
    except Exception as e:
        print(f"[WARNING] Cutout processing error for {img_path}: {e}")
        try:
            return Image.open(img_path).convert("RGBA")
        except:
            return None

def _fit_and_wrap_title(clean_title, font_paths, max_w=700, max_h=330, max_lines=4, start_font_size=105, min_font_size=55, is_shorts=False, padding_v=14, box_gap=10):
    """
    Intelligently wraps title text into balanced lines and dynamically scales font size
    so that EVERY single word is preserved without ever truncating or dropping words,
    while maintaining a clean, consistent gap between line background boxes.
    """
    clean_title = clean_title.strip().upper()
    words = clean_title.split()
    spacing = 2 * padding_v + box_gap
    if not words:
        font = ImageFont.load_default()
        return [], font, 105, spacing

    font_file = None
    for fp in font_paths:
        if fp and os.path.exists(fp):
            font_file = fp
            break

    best_candidate = None
    dummy_img = Image.new('RGBA', (1920, 1920) if is_shorts else (1280, 720))
    draw = ImageDraw.Draw(dummy_img)

    for font_size in range(start_font_size, min_font_size - 1, -2):
        if font_file:
            try:
                font = ImageFont.truetype(font_file, font_size)
            except:
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()

        # Test wrap widths from ~8 chars up to 40 chars
        for wrap_w in range(8, 40):
            lines = textwrap.wrap(clean_title, width=wrap_w)
            if len(lines) > max_lines:
                continue
            if len(lines) == 1 and len(words) > 2 and wrap_w > 14 and not is_shorts:
                continue

            line_w_list = [draw.textbbox((0, 0), l, font=font)[2] - draw.textbbox((0, 0), l, font=font)[0] for l in lines]
            line_h_list = [draw.textbbox((0, 0), l, font=font)[3] - draw.textbbox((0, 0), l, font=font)[1] for l in lines]
            tot_h = sum(line_h_list) + spacing * (len(lines) - 1)
            max_lw = max(line_w_list) if line_w_list else 0

            if max_lw <= max_w and tot_h <= max_h:
                diff_w = max_lw - min(line_w_list)
                line_penalty = 0 if len(lines) in [2, 3] else (30 if len(lines) == 4 else 80)
                score = (font_size * 25) - (diff_w * 0.4) - line_penalty

                if best_candidate is None or score > best_candidate['score']:
                    best_candidate = {
                        'lines': lines,
                        'font': font,
                        'font_size': font_size,
                        'spacing': spacing,
                        'tot_h': tot_h,
                        'max_lw': max_lw,
                        'score': score
                    }

        if best_candidate and best_candidate['font_size'] >= 90 and len(best_candidate['lines']) in [2, 3]:
            break

    if not best_candidate:
        font = ImageFont.truetype(font_file, min_font_size) if font_file else ImageFont.load_default()
        lines = textwrap.wrap(clean_title, width=16)
        return lines, font, min_font_size, spacing

    return best_candidate['lines'], best_candidate['font'], best_candidate['font_size'], best_candidate['spacing']

def generate_thumbnail(product_image_path, title_text, output_path, bg_folder=None, 
                       bg_path=None, bg_overlay_color=(0,0,0), bg_overlay_opacity=0.4,
                       text_colors=[(255, 255, 0), (255, 255, 255)], 
                       text_bg_color=(0, 0, 0), text_bg_opacity=0.9,
                       glow_color=(119, 190, 240), glow_radius_mult=1.0, glow_opacity=0.8,
                       product_x_offset=0, product_y_offset=0, product_scale_mult=1.0,
                       font_name=None, remove_bg=True, model_name="birefnet-general",
                       bg_blur=0, blur_radius=None, blur_bg=None):
    """
    Generates a standard YouTube thumbnail with custom settings.
    """
    # Detect Shorts mode based on background folder name
    is_shorts = False
    if bg_folder and ("shorts_bg_img" in bg_folder.lower()):
        is_shorts = True

    # Use 1080x1920 for Shorts, otherwise 1280x720
    canvas_w, canvas_h = (1080, 1920) if is_shorts else (1280, 720)

    # Convert hex to RGB if needed
    def parse_color(c):
        if isinstance(c, str):
            c = c.lstrip('#')
            return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
        return c

    bg_overlay_color = parse_color(bg_overlay_color)
    text_colors = [parse_color(c) for c in text_colors]
    glow_color = parse_color(glow_color)
    text_bg_color = parse_color(text_bg_color)

    # Convert opacity to 0-255
    def to_255(v):
        if v <= 1.0: return int(v * 255)
        return int(v)

    bg_overlay_opacity = to_255(bg_overlay_opacity)
    text_bg_opacity = to_255(text_bg_opacity)

    print(f"\n[THUMBNAIL] Generating standard thumbnail for: {title_text}")
    
    # 1. Background Logic
    selected_bg_path = None
    if bg_path and os.path.exists(bg_path):
        selected_bg_path = bg_path
    elif bg_folder and os.path.exists(bg_folder):
        selected_bg_path = get_product_background(title_text, bg_folder)

    if selected_bg_path and os.path.exists(selected_bg_path):
        bg_image = Image.open(selected_bg_path).resize((canvas_w, canvas_h)).convert('RGBA')
    else:
        bg_image = Image.new('RGBA', (canvas_w, canvas_h), (30, 30, 30, 255))

    # Apply Gaussian blur to background if requested
    actual_blur = 0
    if bg_blur is not None:
        try: actual_blur = float(bg_blur)
        except: pass
    elif blur_radius is not None:
        try: actual_blur = float(blur_radius)
        except: pass
    elif blur_bg is True:
        actual_blur = 15

    if actual_blur > 0:
        bg_image = bg_image.filter(ImageFilter.GaussianBlur(actual_blur))

    # Apply Background Overlay
    overlay = Image.new('RGBA', (canvas_w, canvas_h), (*bg_overlay_color, bg_overlay_opacity))
    bg_image = Image.alpha_composite(bg_image, overlay)

    product_no_bg = _process_product_cutout(product_image_path, remove_bg=remove_bg, model_name=model_name)
    if not product_no_bg:
        product_no_bg = Image.new('RGBA', (100, 100), (0,0,0,0))

    # Crop and Resize product
    if product_no_bg.width > product_no_bg.height:
        base_width = 800 if is_shorts else 580
        new_width = int(base_width * product_scale_mult)
        new_height = int(product_no_bg.height * new_width / product_no_bg.width)
    else:
        base_height = 1000 if is_shorts else 630
        new_height = int(base_height * product_scale_mult)
        new_width = int(product_no_bg.width * new_height / product_no_bg.height)
    product_no_bg = product_no_bg.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # 3. Composite: Product Layout
    margin = 35
    if is_shorts:
        x_img = (canvas_w - product_no_bg.width) // 2 + int(product_x_offset)
        y_img = (canvas_h - product_no_bg.height) // 2 + 100 + int(product_y_offset)
    else:
        x_img = canvas_w - product_no_bg.width - margin + int(product_x_offset)
        y_img = (canvas_h - product_no_bg.height) // 2 + int(product_y_offset)

    # 4. Product Glow
    gradient_img = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(gradient_img)
    center_x = x_img + new_width // 2
    center_y = y_img + new_height // 2
    max_radius = int(max(new_width, new_height) * glow_radius_mult)
    peak_alpha = int(255 * glow_opacity)

    for r in range(max_radius, 0, -5):
        alpha = int(peak_alpha * (1 - r / max_radius))
        g_draw.ellipse([center_x-r, center_y-r, center_x+r, center_y+r], fill=(*glow_color, alpha))
    
    bg_image = Image.alpha_composite(bg_image, gradient_img)
    bg_image.paste(product_no_bg, (x_img, y_img), product_no_bg)

    # 5. Draw Title Text
    text_bg_layer = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    draw_bg = ImageDraw.Draw(text_bg_layer)
    draw_text = ImageDraw.Draw(bg_image)
    
    script_dir = os.path.dirname(__file__)
    font_paths = []
    if font_name:
        if os.path.isabs(font_name):
            font_paths.append(font_name)
        else:
            font_paths.append(os.path.join(script_dir, font_name))
            font_paths.append(font_name)

    font_paths += [
        os.path.join(script_dir, "Roboto_Condensed-Bold.ttf"),
        os.path.join(script_dir, "Roboto-Bold.ttf"),
        os.path.join(script_dir, "BebasNeue Bold.ttf"),
        os.path.join(script_dir, "arialbd.ttf"),
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "Roboto-Bold.ttf",
        "arial.ttf"
    ]

    clean_title = title_text.split('|')[0].strip().upper()
    padding_h = 30 if is_shorts else 20
    padding_v = 20 if is_shorts else 15
    box_gap = 14 if is_shorts else 10

    if is_shorts:
        max_w = 950
        max_h = 480
        max_lines = 5
        start_fs = 140
    else:
        max_w = min(x_img - 60, 640) if x_img > 200 else 640
        max_h = 360
        max_lines = 4
        start_fs = 110

    wrapped_lines, font, font_size, spacing = _fit_and_wrap_title(
        clean_title, font_paths, max_w=max_w, max_h=max_h, max_lines=max_lines,
        start_font_size=start_fs, min_font_size=55, is_shorts=is_shorts,
        padding_v=padding_v, box_gap=box_gap
    )

    line_heights = []
    for line in wrapped_lines:
        bbox = draw_text.textbbox((0, 0), line, font=font)
        line_heights.append(bbox[3] - bbox[1])
    total_height = sum(line_heights) + spacing * (len(wrapped_lines) - 1)

    if is_shorts:
        y_start = 200
    else:
        x_text = 40
        y_start = (canvas_h - total_height) // 2 - 30
    
    current_y = y_start
    for i, line in enumerate(wrapped_lines):
        t_bbox = draw_text.textbbox((x_text if not is_shorts else 0, current_y), line, font=font)
        if is_shorts:
            line_w = t_bbox[2] - t_bbox[0]
            line_x = (canvas_w - line_w) // 2
            t_bbox = (line_x, current_y, line_x + line_w, current_y + (t_bbox[3]-t_bbox[1]))
            
        bg_bbox = [t_bbox[0] - padding_h, t_bbox[1] - padding_v, t_bbox[2] + padding_h, t_bbox[3] + padding_v]
        draw_bg.rounded_rectangle(bg_bbox, radius=10, fill=(*text_bg_color, text_bg_opacity))
        current_y += line_heights[i] + spacing

    bg_image = Image.alpha_composite(bg_image, text_bg_layer)
    
    draw_final = ImageDraw.Draw(bg_image)
    current_y = y_start
    for i, line in enumerate(wrapped_lines):
        color = text_colors[i % len(text_colors)]
        draw_x = x_text if not is_shorts else (canvas_w - draw_final.textbbox((0, 0), line, font=font)[2]) // 2
        draw_final.text((draw_x, current_y), line, font=font, fill=color)
        current_y += line_heights[i] + spacing

    final_img = bg_image.convert('RGB')
    final_img.save(output_path, quality=95)
    print(f"[THUMBNAIL] Saved standard thumbnail: {output_path}")
    return True

def generate_avatar_thumbnail(product_image_paths, title_text, output_path,
                              avatar_folder=None, avatar_path=None,
                              bg_folder=None, bg_path=None,
                              bg_overlay_color=(0, 0, 0), bg_overlay_opacity=0.35,
                              text_colors=[(255, 255, 255), (255, 255, 255)],
                              text_bg_color=(0, 0, 0), text_bg_opacity=0.85,
                              glow_color=(119, 190, 240), glow_radius_mult=1.0, glow_opacity=0.6,
                              font_name=None, model_name="birefnet-general",
                              show_year_badge=True, year_text="2026",
                              year_badge_color=None,
                              year_badge_text_color=None,
                              blur_bg=True,
                              bg_blur=None,
                              blur_radius=None):
    """
    Generates a YouTube thumbnail using the 3rd method:
    - Blurred background (Gaussian blur)
    - 1-3 Product cutouts on the front/left side with soft glow/shadow
    - Random reviewer person avatar on the right side
    - Bold, stylish title text
    - Optional year pill badge at bottom corner
    """
    canvas_w, canvas_h = (1280, 720)
    script_dir = os.path.dirname(os.path.abspath(__file__))

    def parse_color(c):
        if isinstance(c, str):
            c = c.lstrip('#')
            return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
        return c

    bg_overlay_color = parse_color(bg_overlay_color)
    text_colors = [parse_color(c) for c in text_colors]
    glow_color = parse_color(glow_color)
    text_bg_color = parse_color(text_bg_color)

    def to_255(v):
        if v <= 1.0: return int(v * 255)
        return int(v)

    bg_overlay_opacity = to_255(bg_overlay_opacity)
    text_bg_opacity = to_255(text_bg_opacity)

    print(f"\n[THUMBNAIL] Generating Avatar Canvas thumbnail for: {title_text}")

    # 1. Prepare Background Image
    selected_bg_path = None
    if bg_path and os.path.exists(bg_path):
        selected_bg_path = bg_path
    elif bg_folder and os.path.exists(bg_folder):
        selected_bg_path = get_product_background(title_text, bg_folder)

    if selected_bg_path and os.path.exists(selected_bg_path):
        raw_bg = Image.open(selected_bg_path).convert('RGB')
        # Scale to fill canvas 1280x720 keeping aspect ratio
        w_ratio = canvas_w / raw_bg.width
        h_ratio = canvas_h / raw_bg.height
        scale = max(w_ratio, h_ratio)
        new_w, new_h = int(raw_bg.width * scale), int(raw_bg.height * scale)
        raw_bg = raw_bg.resize((new_w, new_h), Image.Resampling.LANCZOS)
        # Center crop to 1280x720
        left = (new_w - canvas_w) // 2
        top = (new_h - canvas_h) // 2
        bg_image = raw_bg.crop((left, top, left + canvas_w, top + canvas_h)).convert('RGBA')
    else:
        bg_image = Image.new('RGBA', (canvas_w, canvas_h), (25, 28, 36, 255))

    # Apply Gaussian blur to the background
    actual_blur = 15
    if bg_blur is not None:
        try: actual_blur = float(bg_blur)
        except: actual_blur = 15
    elif blur_radius is not None:
        try: actual_blur = float(blur_radius)
        except: actual_blur = 15
    elif blur_bg is False:
        actual_blur = 0
    elif isinstance(blur_bg, (int, float)):
        actual_blur = float(blur_bg)

    if actual_blur > 0:
        bg_image = bg_image.filter(ImageFilter.GaussianBlur(actual_blur))

    # Apply subtle darkening overlay
    overlay = Image.new('RGBA', (canvas_w, canvas_h), (*bg_overlay_color, bg_overlay_opacity))
    bg_image = Image.alpha_composite(bg_image, overlay)

    # 2. Select & Place Avatar
    chosen_avatar_path = None
    if avatar_path and os.path.exists(avatar_path):
        chosen_avatar_path = avatar_path
    else:
        if not avatar_folder or not os.path.exists(avatar_folder):
            avatar_folder = os.path.join(script_dir, "avatars")
        if os.path.exists(avatar_folder):
            avatar_files = [
                os.path.join(avatar_folder, f) for f in os.listdir(avatar_folder)
                if f.lower().endswith(('.png', '.webp'))
            ]
            if avatar_files:
                chosen_avatar_path = random.choice(avatar_files)

    avatar_img = None
    if chosen_avatar_path and os.path.exists(chosen_avatar_path):
        try:
            print(f"[THUMBNAIL] Using avatar: {os.path.basename(chosen_avatar_path)}")
            raw_avatar = Image.open(chosen_avatar_path).convert("RGBA")
            abbox = raw_avatar.getbbox()
            if abbox:
                raw_avatar = raw_avatar.crop(abbox)
            # Scale avatar to ~675px height
            target_av_h = 675
            target_av_w = int(raw_avatar.width * target_av_h / raw_avatar.height)
            avatar_img = raw_avatar.resize((target_av_w, target_av_h), Image.Resampling.LANCZOS)
        except Exception as e:
            print(f"[WARNING] Error loading avatar image: {e}")

    # Position avatar on right side (shifted slightly inwards so no side is clipped)
    av_x = canvas_w - (avatar_img.width if avatar_img else 400) - 25
    av_y = canvas_h - (avatar_img.height if avatar_img else 675)

    # 3. Avatar subtle rim lighting / glow
    if avatar_img:
        av_glow = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
        av_draw = ImageDraw.Draw(av_glow)
        av_cx = av_x + avatar_img.width // 2
        av_cy = av_y + avatar_img.height // 2
        r_max = int(max(avatar_img.width, avatar_img.height) * 0.7)
        for r in range(r_max, 0, -8):
            a = int(60 * (1 - r / r_max))
            av_draw.ellipse([av_cx - r, av_cy - r, av_cx + r, av_cy + r], fill=(255, 255, 255, a))
        bg_image = Image.alpha_composite(bg_image, av_glow)

    # 4. Prepare Product Cutouts (up to 3)
    if isinstance(product_image_paths, str):
        product_image_paths = [product_image_paths]
    elif not product_image_paths:
        product_image_paths = []

    valid_prod_paths = [p for p in product_image_paths if p and os.path.exists(p)][:3]
    prod_cutouts = []
    for p_path in valid_prod_paths:
        cutout = _process_product_cutout(p_path, remove_bg=True, model_name=model_name)
        if cutout:
            prod_cutouts.append(cutout)

    # 5. Composite Products
    prod_glow_layer = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    p_glow_draw = ImageDraw.Draw(prod_glow_layer)

    if len(prod_cutouts) == 1:
        # Single large product on center-left
        p = prod_cutouts[0]
        max_h = 390
        max_w = 450
        p_scale = min(max_w / p.width, max_h / p.height)
        pw, ph = int(p.width * p_scale), int(p.height * p_scale)
        p_resized = p.resize((pw, ph), Image.Resampling.LANCZOS)
        px = 85
        py = canvas_h - ph - 45
        for r in range(150, 0, -6):
            a = int(120 * (1 - r / 150))
            p_glow_draw.ellipse([px + pw//2 - r, py + ph//2 - r, px + pw//2 + r, py + ph//2 + r], fill=(*glow_color, a))
        bg_image = Image.alpha_composite(bg_image, prod_glow_layer)
        bg_image.paste(p_resized, (px, py), p_resized)

    elif len(prod_cutouts) == 2:
        # Two products
        p2 = prod_cutouts[1]
        p2_scale = min(360 / p2.width, 380 / p2.height)
        p2w, p2h = int(p2.width * p2_scale), int(p2.height * p2_scale)
        p2_res = p2.resize((p2w, p2h), Image.Resampling.LANCZOS)
        p2x, p2y = 40, canvas_h - p2h - 70

        p1 = prod_cutouts[0]
        p1_scale = min(400 / p1.width, 420 / p1.height)
        p1w, p1h = int(p1.width * p1_scale), int(p1.height * p1_scale)
        p1_res = p1.resize((p1w, p1h), Image.Resampling.LANCZOS)
        p1x, p1y = 260, canvas_h - p1h - 50

        for r in range(150, 0, -6):
            a = int(100 * (1 - r / 150))
            p_glow_draw.ellipse([p2x + p2w//2 - r, p2y + p2h//2 - r, p2x + p2w//2 + r, p2y + p2h//2 + r], fill=(*glow_color, a))
            p_glow_draw.ellipse([p1x + p1w//2 - r, p1y + p1h//2 - r, p1x + p1w//2 + r, p1y + p1h//2 + r], fill=(*glow_color, a))
        bg_image = Image.alpha_composite(bg_image, prod_glow_layer)

        bg_image.paste(p2_res, (p2x, p2y), p2_res)
        bg_image.paste(p1_res, (p1x, p1y), p1_res)

    elif len(prod_cutouts) >= 3:
        # 3 products
        p3 = prod_cutouts[2]
        p3_scale = min(320 / p3.width, 340 / p3.height)
        p3w, p3h = int(p3.width * p3_scale), int(p3.height * p3_scale)
        p3_res = p3.resize((p3w, p3h), Image.Resampling.LANCZOS)
        p3x, p3y = 30, canvas_h - p3h - 80

        p2 = prod_cutouts[1]
        p2_scale = min(340 / p2.width, 360 / p2.height)
        p2w, p2h = int(p2.width * p2_scale), int(p2.height * p2_scale)
        p2_res = p2.resize((p2w, p2h), Image.Resampling.LANCZOS)
        p2x, p2y = 190, canvas_h - p2h - 60

        p1 = prod_cutouts[0]
        p1_scale = min(370 / p1.width, 400 / p1.height)
        p1w, p1h = int(p1.width * p1_scale), int(p1.height * p1_scale)
        p1_res = p1.resize((p1w, p1h), Image.Resampling.LANCZOS)
        p1x, p1y = 340, canvas_h - p1h - 45

        for r in range(140, 0, -6):
            a = int(90 * (1 - r / 140))
            p_glow_draw.ellipse([p3x + p3w//2 - r, p3y + p3h//2 - r, p3x + p3w//2 + r, p3y + p3h//2 + r], fill=(*glow_color, a))
            p_glow_draw.ellipse([p2x + p2w//2 - r, p2y + p2h//2 - r, p2x + p2w//2 + r, p2y + p2h//2 + r], fill=(*glow_color, a))
            p_glow_draw.ellipse([p1x + p1w//2 - r, p1y + p1h//2 - r, p1x + p1w//2 + r, p1y + p1h//2 + r], fill=(*glow_color, a))
        bg_image = Image.alpha_composite(bg_image, prod_glow_layer)

        bg_image.paste(p3_res, (p3x, p3y), p3_res)
        bg_image.paste(p2_res, (p2x, p2y), p2_res)
        bg_image.paste(p1_res, (p1x, p1y), p1_res)

    # Paste Avatar over the right section
    if avatar_img:
        bg_image.paste(avatar_img, (av_x, av_y), avatar_img)

    # 6. Typography & Text Overlay
    font_paths = []
    if font_name:
        if os.path.isabs(font_name): font_paths.append(font_name)
        else:
            font_paths.append(os.path.join(script_dir, font_name))
            font_paths.append(font_name)

    font_paths += [
        os.path.join(script_dir, "Roboto_Condensed-Black.ttf"),
        os.path.join(script_dir, "Roboto_Condensed-Bold.ttf"),
        os.path.join(script_dir, "BebasNeue Bold.ttf"),
        os.path.join(script_dir, "Roboto-Bold.ttf"),
        "Roboto-Bold.ttf",
        "arial.ttf"
    ]

    clean_title = title_text.split('|')[0].strip().upper()
    x_text = 45
    y_text = 50
    padding_h = 24
    padding_v = 14
    box_gap = 10
    max_w = min(av_x - x_text - 40, 720) if avatar_img else 720
    max_h = 330

    wrapped_lines, font, font_size, spacing = _fit_and_wrap_title(
        clean_title, font_paths, max_w=max_w, max_h=max_h, max_lines=4,
        start_font_size=105, min_font_size=55, is_shorts=False,
        padding_v=padding_v, box_gap=box_gap
    )

    text_layer = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    d_bg = ImageDraw.Draw(text_layer)
    d_txt = ImageDraw.Draw(bg_image)

    line_heights = []
    for line in wrapped_lines:
        bbox = d_txt.textbbox((0, 0), line, font=font)
        line_heights.append(bbox[3] - bbox[1])

    current_y = y_text
    for i, line in enumerate(wrapped_lines):
        t_bbox = d_txt.textbbox((x_text, current_y), line, font=font)
        bg_bbox = [t_bbox[0] - padding_h, t_bbox[1] - padding_v, t_bbox[2] + padding_h, t_bbox[3] + padding_v]
        d_bg.rounded_rectangle(bg_bbox, radius=12, fill=(*text_bg_color, text_bg_opacity))
        current_y += line_heights[i] + spacing

    bg_image = Image.alpha_composite(bg_image, text_layer)
    draw_final = ImageDraw.Draw(bg_image)

    current_y = y_text
    for i, line in enumerate(wrapped_lines):
        color = text_colors[i % len(text_colors)]
        draw_final.text((x_text, current_y), line, font=font, fill=color)
        current_y += line_heights[i] + spacing

    # 7. Optional Year Badge (Bottom Left Corner)
    if show_year_badge and year_text:
        badge_font = None
        for fp in font_paths:
            try:
                badge_font = ImageFont.truetype(fp, 52)
                break
            except: continue
        if not badge_font:
            badge_font = ImageFont.load_default()

        y_str = str(year_text).strip()
        y_bbox = draw_final.textbbox((0, 0), y_str, font=badge_font)
        yw = y_bbox[2] - y_bbox[0]
        yh = y_bbox[3] - y_bbox[1]

        pad_x = 24
        pad_y = 12
        bw = yw + pad_x * 2
        bh = yh + pad_y * 2
        bx = 40
        by = canvas_h - bh - 30

        badge_bg_rgb = parse_color(year_badge_color) if year_badge_color else (22, 163, 74)
        badge_text_rgb = parse_color(year_badge_text_color) if year_badge_text_color else (255, 255, 255)

        badge_layer = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
        b_draw = ImageDraw.Draw(badge_layer)
        b_draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12, fill=(*badge_bg_rgb, 240), outline=(*badge_bg_rgb, 255), width=2)
        bg_image = Image.alpha_composite(bg_image, badge_layer)

        draw_final = ImageDraw.Draw(bg_image)
        # Perfectly centered both horizontally and vertically
        text_x = bx + pad_x - y_bbox[0]
        text_y = by + pad_y - y_bbox[1]
        draw_final.text((text_x, text_y), y_str, font=badge_font, fill=badge_text_rgb)

    # 8. Save final thumbnail
    final_img = bg_image.convert('RGB')
    final_img.save(output_path, quality=95)
    print(f"[THUMBNAIL] Saved Avatar Canvas thumbnail: {output_path}")
    return True

# ---------------------------------------------------------------------------
# HIGH-CTR BRUSH & BADGE (16:9) THUMBNAIL GENERATOR
# ---------------------------------------------------------------------------

def parse_thumbnail_title_components(title_text, default_year="2026"):
    """
    Intelligently splits a product review YouTube title into high-CTR thumbnail components:
    - count_badge: '5 BEST', '6 BEST', 'TOP 5', etc.
    - qualifier: 'CORDLESS ELECTRIC', 'POLARIZED', 'PORTABLE'
    - hero_words: ['LAWN', 'MOWER'] or ['SUNGLASSES'] (for giant yellow 3D text)
    - target_badge: 'FOR MEN', 'FOR CAMPING' (if present)
    - year_badge: '2026'
    """
    clean = title_text.split('|')[0].strip() if title_text else "TOP 5 BEST PRODUCTS"
    
    # 1. Year
    year_match = re.search(r'\b(202\d|203\d)\b', clean)
    year_badge = year_match.group(1) if year_match else default_year
    clean = re.sub(r'\b(202\d|203\d)\b', '', clean).strip()
    
    # 2. Target audience / use-case (e.g. "FOR MEN", "FOR CAMPING", "FOR TRAVEL", "FOR HOME")
    target_badge = None
    target_match = re.search(r'\b(FOR\s+[A-Za-z0-9\s]+?|UNDER\s+\$?\d+)\b', clean, flags=re.IGNORECASE)
    if target_match:
        target_badge = target_match.group(1).strip().upper()
        clean = clean[:target_match.start()] + clean[target_match.end():]
        clean = re.sub(r'\s+', ' ', clean).strip()

    # 3. Count / Number badge
    count_badge = "5 BEST"
    count_match = re.search(r'^(?:THE\s+)?(?:TOP\s+)?(\d+)\s*(?:BEST)?', clean, flags=re.IGNORECASE)
    if count_match:
        num = count_match.group(1)
        count_badge = f"{num} BEST"
        clean = clean[count_match.end():].strip()
    elif clean.upper().startswith("TOP"):
        count_badge = "TOP PICKS"
        clean = re.sub(r'^TOP\s*(?:BEST)?', '', clean, flags=re.IGNORECASE).strip()
    elif clean.upper().startswith("BEST"):
        count_badge = "TOP BEST"
        clean = re.sub(r'^BEST', '', clean, flags=re.IGNORECASE).strip()
        
    clean = re.sub(r'^[-:,\s]+', '', clean).strip()
    clean = re.sub(r'[-:,\s]+$', '', clean).strip()
    
    # Common singularization for thumbnail impact
    words = clean.split()
    singular_fixes = {
        "MOWERS": "MOWER", "TENTS": "TENT", "CAMERAS": "CAMERA",
        "LAPTOPS": "LAPTOP", "CHAIRS": "CHAIR", "DRONES": "DRONE",
        "VACUUMS": "VACUUM", "MATTRESSES": "MATTRESS", "BLENDERS": "BLENDER"
    }
    words = [singular_fixes.get(w.upper(), w.upper()) for w in words]
    
    if len(words) == 0:
        qualifier = "PREMIUM"
        hero_words = ["PRODUCTS"]
    elif len(words) == 1:
        qualifier = ""
        hero_words = [words[0]]
    elif len(words) == 2:
        qualifier = words[0]
        hero_words = [words[1]]
    elif len(words) == 3:
        qualifier = words[0]
        hero_words = words[1:]
    else:
        hero_words = words[-2:]
        qualifier = " ".join(words[:-2])
        
    return {
        "count_badge": count_badge,
        "qualifier": qualifier,
        "hero_words": hero_words,
        "target_badge": target_badge,
        "year_badge": year_badge
    }

def _draw_extruded_text(draw, pos, text, font, fill_color, stroke_color, stroke_width, shadow_depth=8):
    x, y = pos
    for depth in range(shadow_depth, 0, -1):
        sx = x + depth
        sy = y + depth
        draw.text((sx, sy), text, font=font, fill=(0, 0, 0, 255),
                  stroke_width=stroke_width, stroke_fill=(0, 0, 0, 255))
    draw.text((x, y), text, font=font, fill=fill_color,
              stroke_width=stroke_width, stroke_fill=stroke_color)

def _draw_brush_badge(canvas, brush_img, text, font, text_color, pos, target_h=80, padding_h=55):
    dummy = ImageDraw.Draw(canvas)
    bbox = dummy.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    
    bw = tw + padding_h * 2
    bh = target_h
    
    brush_resized = brush_img.resize((bw, bh), Image.Resampling.LANCZOS)
    
    shadow_pad = 14
    shadow = Image.new("RGBA", (bw + shadow_pad * 2, bh + shadow_pad * 2), (0, 0, 0, 0))
    brush_alpha = brush_resized.split()[3].filter(ImageFilter.GaussianBlur(radius=5))
    black_fill = Image.new("RGBA", (bw, bh), (0, 0, 0, 180))
    shadow.paste(black_fill, (shadow_pad + 4, shadow_pad + 5), brush_alpha)
    
    canvas.alpha_composite(shadow, (pos[0] - shadow_pad, pos[1] - shadow_pad))
    canvas.alpha_composite(brush_resized, pos)
    
    tx = pos[0] + (bw - tw) // 2 - bbox[0]
    ty = pos[1] + (bh - th) // 2 - bbox[1] - 3
    
    draw = ImageDraw.Draw(canvas)
    draw.text((tx + 2, ty + 2), text, font=font, fill=(0, 0, 0, 190))
    draw.text((tx, ty), text, font=font, fill=text_color)
    return bw, bh

def _get_brush_asset(name, fallback_color=(255, 222, 0)):
    assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "thumbnail_assets")
    path = os.path.join(assets_dir, f"{name}.png")
    if os.path.exists(path):
        return Image.open(path).convert("RGBA")
    # Resilient procedural fallback
    img = Image.new("RGBA", (600, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 10, 590, 130], radius=15, fill=(*fallback_color, 255))
    return img

def generate_brush_badge_thumbnail(
    product_image_paths,
    title_text,
    output_path,
    bg_folder=None,
    bg_path=None,
    model_name="birefnet-general",
    year="2026",
    font_name="BebasNeue Bold.ttf"
):
    """
    Renders high-CTR YouTube thumbnail matching the exact 3-tier brush badge & extruded typography layout.
    """
    canvas_w, canvas_h = 1280, 720
    
    # 1. Parse Title
    parsed = parse_thumbnail_title_components(title_text, default_year=str(year))
    print(f"[HIGH-CTR BRUSH THUMBNAIL] Parsed elements: {parsed}")
    
    # 2. Select Background
    selected_bg = None
    if bg_path and os.path.exists(bg_path):
        selected_bg = bg_path
    elif bg_folder and os.path.exists(bg_folder):
        selected_bg = get_product_background(title_text, bg_folder)
        
    if selected_bg and os.path.exists(selected_bg):
        try:
            bg = Image.open(selected_bg).convert("RGBA").resize((canvas_w, canvas_h))
        except Exception:
            bg = Image.new("RGBA", (canvas_w, canvas_h), (30, 32, 38, 255))
    else:
        bg = Image.new("RGBA", (canvas_w, canvas_h), (30, 32, 38, 255))
        
    bg = bg.filter(ImageFilter.GaussianBlur(radius=5))
    
    # 3. Cinematic Left Vignette / Gradient Overlay
    vignette = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    v_draw = ImageDraw.Draw(vignette)
    for x in range(0, 740):
        factor = 1.0 - (x / 740.0)
        alpha = int(220 * (factor ** 1.35))
        v_draw.line([(x, 0), (x, canvas_h)], fill=(10, 12, 16, alpha))
    bg = Image.alpha_composite(bg, vignette)
    
    # 4. Product Cutout on Right Side
    prod_path = None
    if isinstance(product_image_paths, list) and len(product_image_paths) > 0:
        prod_path = product_image_paths[0]
    elif isinstance(product_image_paths, str) and os.path.exists(product_image_paths):
        prod_path = product_image_paths
        
    if prod_path and os.path.exists(prod_path):
        prod = _process_product_cutout(prod_path, remove_bg=True, model_name=model_name)
        if prod:
            max_pw = 620
            max_ph = 600
            pw, ph = prod.size
            scale = min(max_pw / pw, max_ph / ph)
            new_pw = int(pw * scale)
            new_ph = int(ph * scale)
            prod = prod.resize((new_pw, new_ph), Image.Resampling.LANCZOS)
            
            px = 640 + (610 - new_pw) // 2
            py = max(50, canvas_h - new_ph - 30)
            
            # Glow
            glow_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
            g_draw = ImageDraw.Draw(glow_layer)
            gcx = px + new_pw // 2
            gcy = py + new_ph // 2
            gradius = int(max(new_pw, new_ph) * 0.72)
            for r in range(gradius, 0, -8):
                g_alpha = int(95 * (1.0 - r / gradius))
                g_draw.ellipse([gcx - r, gcy - r, gcx + r, gcy + r], fill=(255, 255, 255, g_alpha))
            bg = Image.alpha_composite(bg, glow_layer)
            
            # Ground Contact Shadow
            shadow_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
            s_draw = ImageDraw.Draw(shadow_layer)
            scx = px + new_pw // 2
            scy = min(canvas_h - 25, py + new_ph - 10)
            s_rx = int(new_pw * 0.45)
            s_ry = 24
            s_draw.ellipse([scx - s_rx, scy - s_ry, scx + s_rx, scy + s_ry], fill=(0, 0, 0, 175))
            shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=12))
            bg = Image.alpha_composite(bg, shadow_layer)
            
            bg.paste(prod, (px, py), prod)
            
    # 5. Load Brush Assets
    brush_yellow = _get_brush_asset("brush_yellow", (255, 222, 0))
    brush_red = _get_brush_asset("brush_red", (229, 9, 20))
    brush_white = _get_brush_asset("brush_white", (255, 255, 255))
    
    # 6. Typography Layout & Dynamic Sizing
    text_canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(text_canvas)
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    def load_font(size):
        candidates = [
            os.path.join(script_dir, font_name) if font_name else None,
            os.path.join(script_dir, "BebasNeue Bold.ttf"),
            os.path.join(script_dir, "Roboto_Condensed-Black.ttf"),
            os.path.join(script_dir, "Roboto_Condensed-Bold.ttf"),
            "C:\\Windows\\Fonts\\impact.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf"
        ]
        for p in candidates:
            if p and os.path.exists(p):
                try: return ImageFont.truetype(p, size)
                except Exception: pass
        return ImageFont.load_default()
        
    f_badge = load_font(62)
    f_qualifier = load_font(72)
    f_year = load_font(58)
    
    hero_words = parsed["hero_words"]
    hero_lines = hero_words if len(hero_words) <= 2 else [" ".join(hero_words)]
    base_hero_size = 110 if len(hero_lines) == 2 else 125
    hero_fonts = []
    for hline in hero_lines:
        font_h = load_font(base_hero_size)
        bbox_h = draw.textbbox((0, 0), hline, font=font_h)
        if (bbox_h[2] - bbox_h[0]) > 580:
            scale_f = 580.0 / (bbox_h[2] - bbox_h[0])
            font_h = load_font(max(75, int(base_hero_size * scale_f)))
        hero_fonts.append(font_h)
        
    q_text = parsed["qualifier"]
    if q_text:
        q_bbox = draw.textbbox((0, 0), q_text, font=f_qualifier)
        if (q_bbox[2] - q_bbox[0]) > 560:
            scale_q = 560.0 / (q_bbox[2] - q_bbox[0])
            f_qualifier = load_font(max(52, int(72 * scale_q)))
            
    badge_h = 80
    gap_1 = 18
    q_h = (draw.textbbox((0, 0), q_text, font=f_qualifier)[3] - draw.textbbox((0, 0), q_text, font=f_qualifier)[1]) if q_text else 0
    gap_2 = 20 if q_text else 0
    
    hero_heights = []
    for hl, hf in zip(hero_lines, hero_fonts):
        bb = draw.textbbox((0, 0), hl, font=hf)
        hero_heights.append(bb[3] - bb[1])
    gap_hero = 12 if len(hero_lines) > 1 else 0
    
    target_h = 72 if parsed["target_badge"] else 0
    gap_target = 18 if parsed["target_badge"] else 0
    year_h = 74
    gap_year = 18
    
    total_block_h = (
        badge_h + gap_1 +
        (q_h + gap_2 if q_text else 0) +
        sum(hero_heights) + (gap_hero if len(hero_lines) > 1 else 0) +
        (target_h + gap_target if target_h else 0) +
        gap_year + year_h
    )
    
    start_x = 45
    start_y = max(45, (canvas_h - total_block_h) // 2)
    cur_y = start_y
    
    # 1. Top Badge (5 BEST)
    bw, bh = _draw_brush_badge(text_canvas, brush_yellow, parsed["count_badge"], f_badge,
                               text_color=(15, 15, 15), pos=(start_x, cur_y), target_h=badge_h, padding_h=55)
    cur_y += bh + gap_1
    
    # 2. Qualifier
    if q_text:
        _draw_extruded_text(draw, (start_x + 5, cur_y), q_text, f_qualifier,
                            fill_color=(255, 255, 255), stroke_color=(0, 0, 0),
                            stroke_width=7, shadow_depth=6)
        cur_y += q_h + gap_2
        
    # 3. Hero Word(s) in Yellow
    for hl, hf, hh in zip(hero_lines, hero_fonts, hero_heights):
        _draw_extruded_text(draw, (start_x + 5, cur_y), hl, hf,
                            fill_color=(255, 222, 0), stroke_color=(0, 0, 0),
                            stroke_width=10, shadow_depth=8)
        cur_y += hh + (gap_hero if len(hero_lines) > 1 else 0)
    cur_y += 18
    
    # 4. Target Badge (Red)
    if parsed["target_badge"]:
        f_target = load_font(54)
        bw_r, bh_r = _draw_brush_badge(text_canvas, brush_red, parsed["target_badge"], f_target,
                                       text_color=(255, 255, 255), pos=(start_x + 6, cur_y), target_h=target_h, padding_h=50)
        cur_y += bh_r + gap_year
        
    # 5. Year Badge (White)
    bw_y, bh_y = _draw_brush_badge(text_canvas, brush_white, parsed["year_badge"], f_year,
                                   text_color=(15, 15, 15), pos=(start_x + 6, cur_y), target_h=year_h, padding_h=45)
    
    final_img = Image.alpha_composite(bg, text_canvas).convert("RGB")
    final_img.save(output_path, quality=95)
    print(f"[HIGH-CTR BRUSH THUMBNAIL] Successfully saved: {output_path}")
    return True

# ---------------------------------------------------------------------------
# SHORTS / REELS (9:16) THUMBNAIL GENERATOR
# ---------------------------------------------------------------------------
# This section is intentionally self-contained so the landscape generators
# above are never affected. Nothing here is called unless SHORTS_MODE is on.

SHORTS_W = 1080
SHORTS_H = 1920
SHORTS_SAFE_TOP = 150       # ~8%  hidden behind the Shorts player header
# YouTube overlays the title, channel and action rail on the lower part of the
# player. Keep text/badges above this line so nothing important is covered,
# while artwork is allowed to extend a little lower for a fuller composition.
SHORTS_SAFE_BOTTOM = 1660
SHORTS_ART_BOTTOM = 1770


def _rgb(value, default=(255, 255, 255)):
    """Accepts '#rrggbb', '#rgb' or an (r,g,b) tuple and returns a tuple."""
    if value is None:
        return default
    if isinstance(value, (tuple, list)) and len(value) >= 3:
        return tuple(int(v) for v in value[:3])
    s = str(value).strip().lstrip('#')
    if len(s) == 3:
        s = ''.join(ch * 2 for ch in s)
    if len(s) != 6:
        return default
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return default


def _luminance(rgb):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _contrast_ratio(a, b):
    la, lb = _luminance(a) + 0.05, _luminance(b) + 0.05
    return max(la, lb) / min(la, lb)


def _extract_accent(cutout, fallback=(0, 123, 255)):
    """Picks a vivid colour from the product itself for badges and accents.

    Most Amazon product photos are white/black/grey, so a percentile-based
    "dominant colour" would usually return something invisible on a thumbnail.
    We therefore only accept reasonably saturated pixels and fall back to the
    brand colour when nothing suitable is found.
    """
    try:
        from collections import Counter
        import colorsys
        probe = cutout.copy().convert('RGBA')
        probe.thumbnail((90, 90))
        buckets = Counter()
        for r, g, b, a in probe.getdata():
            if a < 200:
                continue
            mx, mn = max(r, g, b), min(r, g, b)
            if mx == 0:
                continue
            if (mx - mn) / mx < 0.35:      # near-grey
                continue
            if mx < 80 or mx > 245:        # near-black / near-white
                continue
            buckets[(r // 24 * 24, g // 24 * 24, b // 24 * 24)] += 1
        if not buckets:
            return fallback

        # Choose the bucket with the best balance of frequency and saturation.
        # Taking the plain most-common colour tends to return dull browns and
        # greys, which look muddy on a bright thumbnail.
        best_color, best_score = None, -1.0
        for (r, g, b), count in buckets.items():
            mx, mn = max(r, g, b), min(r, g, b)
            if mx == 0:
                continue
            sat = (mx - mn) / float(mx)
            score = (count ** 0.45) * sat
            if score > best_score:
                best_score, best_color = score, (r, g, b)
        base = best_color or buckets.most_common(1)[0][0]

        # Push saturation/lightness into a punchy, readable band.
        h, l, s = colorsys.rgb_to_hls(base[0] / 255.0, base[1] / 255.0, base[2] / 255.0)
        s = min(1.0, max(0.78, s * 1.4))
        l = min(0.60, max(0.44, l))

        # A warm accent (brown, tan, orange) on a warm/dark backdrop reads as
        # mud rather than as a design choice. Warm products look far better
        # against a cool brand accent, so fall back for the whole warm range.
        hue_deg = h * 360.0
        if hue_deg < 75 or hue_deg > 330:
            if not (s > 0.92 and 0.46 <= l <= 0.56):
                return fallback

        r, g, b = colorsys.hls_to_rgb(h, l, s)
        color = (int(r * 255), int(g * 255), int(b * 255))

        # Must stay readable against white badge text.
        if _contrast_ratio(color, (255, 255, 255)) < 2.2:
            return fallback
        return color
    except Exception:
        return fallback


def _fit_adaptive(cutout, box_w, box_h, fill_factor=0.55, max_upscale=3.0,
                  fit_axis="area"):
    """Resizes a cutout to fill a target *area* instead of a fixed box.

    A 1:4 bottle and a 4:1 keyboard cannot both look right in a fixed
    rectangle, so we scale by area and clamp to the box. The fill factor is
    nudged by aspect ratio: wide products have spare vertical room and can be
    pushed larger, while very tall products need a little breathing space.

    ``fit_axis="height"`` ignores the width clamp and drives the scale purely
    from the available height (the canvas crops any horizontal overflow). This
    is what the 9:16 hero layout uses to avoid dead vertical space.

    ``max_upscale`` defaults to 3.0 because Amazon cutouts are often only
    ~400px; a 9:16 canvas is viewed at roughly 150px wide, so a 2-3x upscale
    stays visually crisp while letting the product actually fill the frame.
    """
    w, h = cutout.size
    if w <= 0 or h <= 0:
        return cutout

    if fit_axis == "height":
        scale = (box_h * fill_factor) / float(h)
        scale = min(scale, max_upscale)
        scale = max(scale, 0.05)
    else:
        ratio = w / float(h)
        if ratio > 1.6:            # wide: plenty of vertical headroom
            fill_factor = min(0.95, fill_factor * 1.35)
        elif ratio < 0.55:         # very tall: keep margins so it does not crowd
            fill_factor = fill_factor * 0.92

        target_area = box_w * box_h * fill_factor
        scale = (target_area / float(w * h)) ** 0.5
        scale = min(scale, box_w / float(w), box_h / float(h))
        scale = max(scale, 0.05)
        scale = min(scale, max_upscale)

    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
    if new_size == cutout.size:
        return cutout
    return cutout.resize(new_size, Image.Resampling.LANCZOS)


def _oval_glow(size, cx, cy, radius, color, peak_alpha, steps=20):
    layer = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    step = max(1, radius // steps)
    for r in range(int(radius), 0, -step):
        alpha = int(peak_alpha * (1 - r / float(radius)) ** 1.4)
        if alpha <= 0:
            continue
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color, alpha))
    return layer


def _title_block_height(lines, font, gap=14, pad_v=16):
    """Pixel height of a wrapped title block (for bottom-anchored layouts)."""
    if not lines:
        return 0
    probe = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    heights = []
    for line in lines:
        bb = probe.textbbox((0, 0), line, font=font)
        heights.append(bb[3] - bb[1])
    return sum(heights) + gap * (len(lines) - 1) + pad_v * 2


def _vertical_fade(size, top_color, start_ratio=0.40, max_alpha=135, power=1.7):
    """Bottom-weighted fade so the area behind the Shorts UI is not flat."""
    width, height = size
    start = max(0, min(height - 1, int(height * start_ratio)))
    span = height - start
    strip = Image.new('RGBA', (1, span))
    px = strip.load()
    for y in range(span):
        t = y / float(span)
        px[0, y] = (*top_color, int(max_alpha * (t ** power)))
    return start, strip.resize((width, span), Image.Resampling.BILINEAR)


def _load_avatar(avatar_path, avatar_folder, max_height, rng):
    """Loads one avatar cutout, capped to ``max_height``. Returns None if off."""
    chosen = None
    if avatar_path and os.path.exists(avatar_path):
        chosen = avatar_path
    elif avatar_folder and os.path.exists(avatar_folder):
        files = [f for f in os.listdir(avatar_folder)
                 if f.lower().endswith(('.png', '.webp'))]
        if files:
            chosen = os.path.join(avatar_folder, rng.choice(sorted(files)))
    if not chosen:
        return None
    try:
        img = Image.open(chosen).convert('RGBA')
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
        if img.height <= 0:
            return None
        scale = min(1.0, max_height / float(img.height))
        if scale < 1.0:
            img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                             Image.Resampling.LANCZOS)
        print(f"[THUMBNAIL] Shorts avatar: {os.path.basename(chosen)}")
        return img
    except Exception as exc:
        print(f"[WARNING] Shorts avatar load failed: {exc}")
        return None


def _draw_title_block(canvas, lines, font, y_start, align='center',
                      x_anchor=90, colors=((255, 255, 255),), bg_color=(0, 0, 0),
                      bg_alpha=190, pad_h=28, pad_v=16, gap=12, radius=16,
                      stroke_width=0, stroke_color=(0, 0, 0)):
    """Draws wrapped title lines with rounded pills and/or a bold outline.

    ``bg_alpha`` of 0 switches to a modern outlined look (heavy stroke plus a
    soft drop shadow) which reads well over photographic backdrops and avoids
    the stacked grey boxes that make thumbnails look dated.
    """
    width, height = canvas.size
    measure = ImageDraw.Draw(canvas)
    metrics = []
    for line in lines:
        bb = measure.textbbox((0, 0), line, font=font)
        metrics.append((bb[2] - bb[0], bb[3] - bb[1], bb[1]))

    drawn = []
    cursor = y_start
    for i, line in enumerate(lines):
        line_w, line_h, top_offset = metrics[i]
        x = (width - line_w) // 2 if align == 'center' else x_anchor
        drawn.append((x, cursor - top_offset))
        cursor += line_h + gap

    if bg_alpha > 0:
        layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        d_layer = ImageDraw.Draw(layer)
        for i, line in enumerate(lines):
            line_w, line_h, _ = metrics[i]
            x = (width - line_w) // 2 if align == 'center' else x_anchor
            y = drawn[i][1] + metrics[i][2]
            box = [x - pad_h, y - pad_v, x + line_w + pad_h, y + line_h + pad_v]
            draw_radius = min(radius, max(4, (box[3] - box[1]) // 3))
            d_layer.rounded_rectangle(box, radius=draw_radius, fill=(*bg_color, bg_alpha))
        canvas.alpha_composite(layer)

    painter = ImageDraw.Draw(canvas)
    if bg_alpha <= 0:
        # Soft shadow first, then the stroked text on top.
        shadow = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        s_draw = ImageDraw.Draw(shadow)
        for i, line in enumerate(lines):
            sx, sy = drawn[i]
            s_draw.text((sx + 5, sy + 7), line, font=font,
                        fill=(0, 0, 0, min(200, int(255 * 0.62))),
                        stroke_width=stroke_width, stroke_fill=(0, 0, 0, 150))
        shadow = shadow.filter(ImageFilter.GaussianBlur(5))
        canvas.alpha_composite(shadow)

    stroke = stroke_width if bg_alpha <= 0 else max(0, stroke_width)
    for i, line in enumerate(lines):
        # First line gets the highlight colour, all following lines stay in the
        # body colour. Cycling every line (yellow/white/yellow) looked random.
        color = colors[0] if i == 0 else colors[1 % len(colors)]
        if stroke > 0:
            painter.text(drawn[i], line, font=font, fill=color,
                         stroke_width=stroke, stroke_fill=stroke_color)
        else:
            painter.text(drawn[i], line, font=font, fill=color)
    return cursor


def _shorten_title(text, max_words):
    """Keeps titles readable at ~150px wide on the Shorts shelf."""
    clean = (text or '').split('|')[0].strip()
    clean = re.sub(r'\s+', ' ', clean)
    words = clean.split()
    if max_words and len(words) > max_words:
        words = words[:max_words]
        # Drop dangling connectors left behind by the cut.
        while words and words[-1].lower().strip(',-:&+') in (
                'and', 'or', 'with', 'for', 'the', 'a', 'an', 'of', 'in', 'to', 'on', 'best'):
            words.pop()
        clean = ' '.join(words)
    clean = clean.strip(' ,-:')
    return clean.upper()


def _shorts_font_paths(script_dir, font_name):
    paths = []
    if font_name:
        if os.path.isabs(font_name):
            paths.append(font_name)
        else:
            paths.append(os.path.join(script_dir, font_name))
            paths.append(font_name)
    paths += [
        os.path.join(script_dir, "Roboto_Condensed-Black.ttf"),
        os.path.join(script_dir, "Roboto_Condensed-Bold.ttf"),
        os.path.join(script_dir, "BebasNeue Bold.ttf"),
        os.path.join(script_dir, "Roboto-Bold.ttf"),
        "arialbd.ttf",
        "Roboto-Bold.ttf",
    ]
    return paths


def _pick_font(font_paths, size):
    for path in font_paths:
        try:
            if path and os.path.exists(path):
                return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _cover_resize(img, width, height):
    """Scales to *cover* the canvas then centre-crops."""
    w_ratio = width / float(img.width)
    h_ratio = height / float(img.height)
    scale = max(w_ratio, h_ratio)
    new_size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
    resized = img.resize(new_size, Image.Resampling.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def generate_shorts_thumbnail(product_image_paths, title_text, output_path,
                              bg_folder=None, bg_path=None,
                              avatar_folder=None, avatar_path=None,
                              use_avatar=True,
                              template="auto",
                              accent_mode="auto",
                              fallback_accent="#007bff",
                              text_primary="#ffffff",
                              text_highlight="#fbff00",
                              text_bg_color="#000000",
                              text_bg_opacity=0.0,
                              text_outline=10,
                              overlay_color="#000000",
                              overlay_opacity=0.35,
                              bg_blur=12.0,
                              glow_color="#ffffff",
                              glow_radius_mult=1.0,
                              glow_opacity=0.35,
                              font_name=None,
                              model_name="birefnet-general",
                              show_year_badge=True,
                              year_text="2026",
                              year_badge_color=None,
                              year_badge_text_color=None,
                              max_words=6,
                              seed=None):
    """Generates a 1080x1920 (9:16) thumbnail for Shorts / Reels.

    Four compositions are available (``hero``, ``split``, ``grid``,
    ``spotlight``). Selection is driven by a deterministic seed derived from
    the keyword, so a given video always keeps the same design while different
    keywords get visibly different layouts, backgrounds, badges and accents.

    The landscape generators in this module are untouched and unaffected.
    """
    if isinstance(product_image_paths, str):
        product_image_paths = [product_image_paths]
    product_image_paths = [p for p in (product_image_paths or []) if p and os.path.exists(p)]
    if not product_image_paths:
        print("[THUMBNAIL] Shorts generator needs at least one product image.")
        return False

    script_dir = os.path.dirname(os.path.abspath(__file__))
    rng = random.Random(seed) if seed is not None else random.Random()

    primary = _rgb(text_primary, (255, 255, 255))
    highlight = _rgb(text_highlight, (251, 255, 0))
    box_bg = _rgb(text_bg_color, (0, 0, 0))
    overlay_rgb = _rgb(overlay_color, (0, 0, 0))
    glow_rgb = _rgb(glow_color, (255, 255, 255))
    brand_accent = _rgb(fallback_accent, (0, 123, 255))

    def to_alpha(value, default=200):
        try:
            v = float(value)
        except (TypeError, ValueError):
            return default
        return int(v * 255) if v <= 1.0 else int(v)

    box_alpha = to_alpha(text_bg_opacity, 0)
    overlay_alpha = to_alpha(overlay_opacity, 90)
    try:
        stroke_w = max(0, int(float(text_outline)))
    except (TypeError, ValueError):
        stroke_w = 10

    print(f"\n[THUMBNAIL] Generating Shorts thumbnail (9:16) for: {title_text}")

    # --- 1. Background -----------------------------------------------------
    selected_bg = None
    if bg_path and os.path.exists(bg_path):
        selected_bg = bg_path
    elif bg_folder and os.path.exists(bg_folder):
        # Pass the seeded RNG so the same keyword always gets the same backdrop.
        selected_bg = get_product_background(title_text, bg_folder, rng=rng)

    if selected_bg and os.path.exists(selected_bg):
        bg_image = _cover_resize(Image.open(selected_bg).convert('RGB'), SHORTS_W, SHORTS_H).convert('RGBA')
    else:
        bg_image = Image.new('RGBA', (SHORTS_W, SHORTS_H), (22, 26, 34, 255))

    try:
        blur_px = float(bg_blur)
    except (TypeError, ValueError):
        blur_px = 12.0
    if blur_px > 0:
        bg_image = bg_image.filter(ImageFilter.GaussianBlur(blur_px))

    # The bundled shorts backgrounds are bright, saturated graphics. Blurring
    # them as-is produces muddy brown mush that swallows the product. Instead we
    # keep only a faint tint of the artwork over a dark studio base, which is
    # both modern and safe with any product colour.
    try:
        dark_base = Image.new('RGBA', (SHORTS_W, SHORTS_H), (13, 15, 20, 255))
        bg_image = Image.blend(bg_image, dark_base, 0.86)
    except Exception:
        pass

    if overlay_alpha > 0:
        bg_image = Image.alpha_composite(
            bg_image, Image.new('RGBA', (SHORTS_W, SHORTS_H), (*overlay_rgb, overlay_alpha)))

    # --- 2. Product cutouts ------------------------------------------------
    cutouts = []
    for path in product_image_paths[:3]:
        cut = _process_product_cutout(path, remove_bg=True, model_name=model_name)
        if cut and cut.width > 0 and cut.height > 0:
            cutouts.append(cut)
    if not cutouts:
        print("[THUMBNAIL] Shorts generator could not prepare any cutouts.")
        return False

    # --- 3. Accent colour --------------------------------------------------
    # Derive an accent from the product, but only keep it when it actually
    # stands out. Brown/beige products (leather cases, wooden items) would
    # otherwise produce a muddy accent that blends into a warm background.
    if accent_mode == "fixed":
        accent = brand_accent
    else:
        accent = _extract_accent(cutouts[0], fallback=brand_accent)
        try:
            bg_probe = bg_image.convert('RGB').resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
            if _contrast_ratio(accent, bg_probe) < 2.6:
                print(f"[THUMBNAIL] Accent too close to backdrop; using brand accent")
                accent = brand_accent
        except Exception:
            pass

    # --- 4. Template choice (eligibility filtered, then seeded) -----------
    candidates = ["hero", "split", "spotlight"]
    if len(cutouts) >= 3:
        candidates.append("grid")
    wanted = (template or "auto").strip().lower()
    if wanted in candidates:
        layout = wanted
    else:
        layout = rng.choice(candidates)
    print(f"[THUMBNAIL] Shorts layout: {layout} | accent: #{accent[0]:02x}{accent[1]:02x}{accent[2]:02x}")

    # Bottom fade towards the overlay colour keeps the lower part of the frame
    # from looking like empty backdrop behind the player's UI.
    try:
        fade_start, fade = _vertical_fade((SHORTS_W, SHORTS_H), overlay_rgb,
                                          start_ratio=0.42, max_alpha=150)
        bg_image.alpha_composite(fade, (0, fade_start))
    except Exception as fade_err:
        print(f"[WARNING] Shorts bottom fade skipped: {fade_err}")

    # Accent halo behind the title. Without this the frame reads as one muddy
    # colour; a tinted glow ties the palette together and adds depth.
    try:
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), SHORTS_W // 2, 190, 780,
                                 accent, 85, steps=26))
    except Exception:
        pass

    # --- 5. Compose layout -------------------------------------------------
    # Every template works inside horizontal "bands" so nothing can drift into
    # the parts of a 9:16 frame that the Shorts player covers with its UI.
    font_paths = _shorts_font_paths(script_dir, font_name)
    title_source = title_text or ''
    if show_year_badge and str(year_text or '').strip():
        # The year is drawn as a badge, so never repeat it in the title text.
        title_source = re.sub(rf'\b{re.escape(str(year_text).strip())}\b', '',
                              title_source, flags=re.IGNORECASE)
    title_clean = _shorten_title(title_source, max_words)
    if not title_clean:
        title_clean = (title_text or '').strip().upper()

    def _measure_title(max_h, max_lines):
        """Wraps the title and returns (lines, font, spacing, block_height)."""
        lines, font, _size, spacing = _fit_and_wrap_title(
            title_clean, font_paths, max_w=SHORTS_W - 150, max_h=max_h,
            max_lines=max_lines, start_font_size=126, min_font_size=58,
            is_shorts=True, padding_v=16, box_gap=12)
        if not lines:
            return [title_clean], font, spacing, 120
        probe = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
        heights = []
        for line in lines:
            bb = probe.textbbox((0, 0), line, font=font)
            heights.append(bb[3] - bb[1])
        block = sum(heights) + 14 * (len(lines) - 1) + 32  # pills' vertical padding
        return lines, font, spacing, block

    if layout == "split":
        # Product occupies the upper ~2/3, title fills the lower third.
        media_band = (SHORTS_SAFE_TOP + 8, 1400)
        title_band = (1445, 1800)
        title_lines, title_font, title_gap, _ = _measure_title(340, 4)
    elif layout == "grid":
        title_band = (SHORTS_SAFE_TOP + 10, 470)
        media_band = (490, SHORTS_ART_BOTTOM)
        title_lines, title_font, title_gap, _ = _measure_title(300, 3)
    else:
        # Hero / spotlight: measure the title first, then give the product all
        # the space that is actually left. This removes the dead gap that a
        # fixed reserved band used to leave below short titles.
        title_band = (SHORTS_SAFE_TOP + 20, 1690)
        title_lines, title_font, title_gap, title_h = _measure_title(430, 4)
        title_top_y = title_band[0]
        title_band = (title_top_y, title_top_y + title_h)
        # Sit the product close under the title; a wide gap made the frame look
        # unfinished even when the product itself was correctly sized.
        media_top = title_band[1] + 6
        if layout == "spotlight":
            media_band = (media_top, max(media_top + 260, SHORTS_ART_BOTTOM))
        else:
            media_band = (media_top, SHORTS_ART_BOTTOM)

    glow_alpha = int(255 * min(1.0, max(0.0, float(glow_opacity or 0))))
    product_rects = []

    # Avatar strategy: the product always gets the full frame width and the
    # avatar sits in the bottom-right corner as a smaller overlay. Reserving a
    # whole column used to shrink the product badly on wide items.
    avatar_img = None
    av_rect = None
    reserve_avatar_column = False

    if use_avatar and layout != "grid":
        band_h = media_band[1] - media_band[0]
        av_max_h = min(int(band_h * 0.46), 470)
        avatar_img = _load_avatar(
            avatar_path, avatar_folder or os.path.join(script_dir, "avatars"),
            max_height=av_max_h, rng=rng)

    if avatar_img and reserve_avatar_column:
        av_x = SHORTS_W - avatar_img.width - 28
        av_y = media_band[1] - avatar_img.height
        av_rect = (av_x, av_y, av_x + avatar_img.width, av_y + avatar_img.height)
        prod_x0, prod_x1 = 24, av_x - 18
    else:
        prod_x0, prod_x1 = 40, SHORTS_W - 40

    if layout == "split":
        cut = _fit_adaptive(cutouts[0], prod_x1 - prod_x0,
                            media_band[1] - media_band[0], fill_factor=0.86,
                            fit_axis="height")
        px = (SHORTS_W - cut.width) // 2
        py = media_band[0] + max(0, (media_band[1] - media_band[0] - cut.height) // 2)
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), px + cut.width // 2, py + cut.height // 2,
                                 int(max(cut.width, cut.height) * 0.6 * glow_radius_mult),
                                 glow_rgb, glow_alpha))
        bg_image.paste(cut, (px, py), cut)
        product_rects.append((px, py, px + cut.width, py + cut.height))
        # Accent divider that visually separates product and title bands
        divider = Image.new('RGBA', (SHORTS_W, SHORTS_H), (0, 0, 0, 0))
        ImageDraw.Draw(divider).rounded_rectangle(
            [70, title_band[0] - 46, SHORTS_W - 70, title_band[0] - 34],
            radius=6, fill=(*accent, 235))
        bg_image = Image.alpha_composite(bg_image, divider)

    elif layout == "grid":
        big = _fit_adaptive(cutouts[0], 960, 860, fill_factor=0.90,
                            fit_axis="height", max_upscale=3.6)
        bx = (SHORTS_W - big.width) // 2
        by = media_band[0] + 10 + max(0, (860 - big.height) // 2)
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), bx + big.width // 2, by + big.height // 2,
                                 int(max(big.width, big.height) * 0.55 * glow_radius_mult),
                                 glow_rgb, glow_alpha))
        bg_image.paste(big, (bx, by), big)
        product_rects.append((bx, by, bx + big.width, by + big.height))

        # Bottom row: small product cards, with the avatar taking the last slot
        row_y, card_h = 1380, 400
        smalls = cutouts[1:4]
        if use_avatar and len(smalls) >= 2:
            smalls = smalls[:2]
            av_small = _load_avatar(
                avatar_path, avatar_folder or os.path.join(script_dir, "avatars"),
                max_height=card_h, rng=rng)
        else:
            av_small = None

        slots = len(smalls) + (1 if av_small else 0)
        if slots > 0:
            slot_w = 280
            gap = 22
            total = slots * slot_w + (slots - 1) * gap
            start_x = (SHORTS_W - total) // 2
            for i, small in enumerate(smalls):
                fit = _fit_adaptive(small, slot_w - 16, card_h - 20, fill_factor=0.68)
                sx = start_x + i * (slot_w + gap) + (slot_w - fit.width) // 2
                sy = row_y + (card_h - fit.height) // 2
                card = Image.new('RGBA', (SHORTS_W, SHORTS_H), (0, 0, 0, 0))
                ImageDraw.Draw(card).rounded_rectangle(
                    [start_x + i * (slot_w + gap), row_y,
                     start_x + i * (slot_w + gap) + slot_w, row_y + card_h],
                    radius=22, fill=(255, 255, 255, 30), outline=(*accent, 160), width=3)
                bg_image = Image.alpha_composite(bg_image, card)
                bg_image.paste(fit, (sx, sy), fit)
                product_rects.append((sx, sy, sx + fit.width, sy + fit.height))
            if av_small:
                idx = len(smalls)
                sx = start_x + idx * (slot_w + gap) + (slot_w - av_small.width) // 2
                sy = row_y + card_h - av_small.height
                bg_image.paste(av_small, (sx, sy), av_small)
                av_rect = (sx, sy, sx + av_small.width, sy + av_small.height)

    elif layout == "spotlight":
        cx = (prod_x0 + prod_x1) // 2
        cy = (media_band[0] + media_band[1]) // 2
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), cx, cy, 600, accent,
                                 int(min(150, glow_alpha * 0.6 + 40))))
        # Spotlight: same full-width product as hero, but with a radial accent
        # glow behind it and the title left-aligned below.
        cut = _fit_adaptive(cutouts[0], prod_x1 - prod_x0,
                            media_band[1] - media_band[0], fill_factor=0.80,
                            fit_axis="height")
        px = cx - cut.width // 2
        py = cy - cut.height // 2
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), cx, cy,
                                 int(max(cut.width, cut.height) * 0.58 * glow_radius_mult),
                                 glow_rgb, glow_alpha))
        bg_image.paste(cut, (px, py), cut)
        product_rects.append((px, py, px + cut.width, py + cut.height))

    else:  # hero
        # Drive the scale from the band height so the product genuinely fills
        # the space. Wide products bleed past the frame edges and get cropped,
        # which is exactly what premium Shorts covers do.
        cut = _fit_adaptive(cutouts[0], prod_x1 - prod_x0,
                            media_band[1] - media_band[0], fill_factor=1.0,
                            fit_axis="height", max_upscale=3.6)
        px = (SHORTS_W - cut.width) // 2
        # Bottom-anchored: the product stands on the frame's lower edge like a
        # studio hero shot, so any leftover space sits above it (behind the
        # title/glow) instead of as a visible gap in the middle.
        py = media_band[1] - cut.height
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H), px + cut.width // 2, py + cut.height // 2,
                                 int(max(cut.width, cut.height) * 0.6 * glow_radius_mult),
                                 glow_rgb, glow_alpha))
        bg_image.paste(cut, (px, py), cut)
        product_rects.append((max(0, px), py, min(SHORTS_W, px + cut.width), py + cut.height))

    # Paste the reserved avatar column (spotlight only).
    if avatar_img and layout != "grid":
        if reserve_avatar_column:
            av_x, av_y = av_rect[0], av_rect[1]
        else:
            # Corner placement: bottom-right, overlapping the product slightly.
            av_x = SHORTS_W - avatar_img.width - 22
            av_y = media_band[1] - avatar_img.height
            av_rect = (av_x, av_y, av_x + avatar_img.width, av_y + avatar_img.height)
        bg_image = Image.alpha_composite(
            bg_image, _oval_glow((SHORTS_W, SHORTS_H),
                                 av_x + avatar_img.width // 2,
                                 av_y + avatar_img.height // 2,
                                 int(avatar_img.width * 0.75), (255, 255, 255), 60))
        bg_image.paste(avatar_img, (av_x, av_y), avatar_img)

    # --- 7. Title (metrics were measured before laying out the product) ----
    # Bottom-anchored layouts (split) draw the title flush to the lower edge so
    # the frame does not end with an empty strip.
    title_y = title_band[0]
    if layout == "split":
        block_h = _title_block_height(title_lines, title_font)
        title_y = max(title_band[0], SHORTS_H - block_h - 120)

    title_end = _draw_title_block(
        bg_image, title_lines, title_font, title_y,
        align='left' if layout == "spotlight" else 'center',
        x_anchor=72,
        colors=(highlight, primary),
        bg_color=box_bg,
        bg_alpha=box_alpha,
        pad_h=30, pad_v=16, gap=14, radius=18,
        stroke_width=stroke_w, stroke_color=(0, 0, 0))

    # --- 8. Badges (auto-placed where they cannot overlap anything) --------
    badge_font = _pick_font(font_paths, 54)
    badges = []

    rank_match = re.search(r'\btop\s*(\d+)\b', (title_text or '').lower())
    title_has_rank = bool(re.search(r'\btop\s*\d', title_clean.lower()))
    if rank_match and not title_has_rank:
        badges.append((f"TOP {rank_match.group(1)}", accent, (255, 255, 255)))
    if show_year_badge and str(year_text or '').strip():
        # The year pill always uses a deliberate colour: the caller's badge
        # colour if provided, otherwise the accent. Never the muddy extracted
        # product colour.
        badges.append((str(year_text).strip(),
                       _rgb(year_badge_color, accent),
                       _rgb(year_badge_text_color, (255, 255, 255))))

    def _overlaps(a, b, pad=12):
        return not (a[2] + pad <= b[0] or b[2] + pad <= a[0]
                    or a[3] + pad <= b[1] or b[3] + pad <= a[1])

    occupied = list(product_rects)
    if av_rect:
        occupied.append(av_rect)
    occupied.append((0, title_band[0] - 24, SHORTS_W, title_end + 6))

    badge_layer = Image.new('RGBA', (SHORTS_W, SHORTS_H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(badge_layer)
    corners = ['bl', 'br', 'tl', 'tr']
    rng.shuffle(corners)

    for text_value, bg_rgb, fg_rgb in badges:
        bb = b_draw.textbbox((0, 0), text_value, font=badge_font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad_x, pad_y = 26, 13
        bw, bh = tw + pad_x * 2, th + pad_y * 2

        placed = None
        for corner in corners:
            if corner == 'tl':
                bx, by = 44, SHORTS_SAFE_TOP + 3
            elif corner == 'tr':
                bx, by = SHORTS_W - 44 - bw, SHORTS_SAFE_TOP + 3
            elif corner == 'bl':
                bx, by = 44, SHORTS_H - bh - 150
            else:
                bx, by = SHORTS_W - 44 - bw, SHORTS_H - bh - 150
            rect = (bx, by, bx + bw, by + bh)
            if not any(_overlaps(rect, occ) for occ in occupied):
                placed = (bx, by, rect)
                break
        if not placed:
            bx, by = 44, SHORTS_H - bh - 150
            placed = (bx, by, (bx, by, bx + bw, by + bh))
        bx, by, rect = placed
        occupied.append(rect)

        # Ensure the pill stands out from whatever is behind it. Blurred
        # backgrounds often share the accent hue, so fall back to a dark
        # neutral when the contrast is too low.
        draw_bg = bg_rgb if bg_rgb is not None else accent
        try:
            sample = bg_image.crop((int(bx), int(by), int(bx + bw), int(by + bh))).convert('RGB')
            sample = sample.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
        except Exception:
            sample = (0, 0, 0)
        if _contrast_ratio(draw_bg, sample) < 3.2:
            draw_bg = brand_accent
        if _contrast_ratio(draw_bg, sample) < 2.2:
            draw_bg = (18, 18, 20)

        b_draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14,
                                 fill=(*draw_bg, 242), outline=(255, 255, 255, 205), width=3)
        b_draw.text((bx + pad_x - bb[0], by + pad_y - bb[1]), text_value,
                    font=badge_font, fill=fg_rgb)
    if badges:
        bg_image = Image.alpha_composite(bg_image, badge_layer)

    # --- 9. Save -----------------------------------------------------------
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    bg_image.convert('RGB').save(output_path, quality=95)
    print(f"[THUMBNAIL] Saved Shorts thumbnail: {output_path}")
    return True


def make_16x9_from_shorts(shorts_image_path, output_path, width=1280, height=720,
                          art_scale=0.78):
    """Builds a 16:9 companion image from a 9:16 thumbnail.

    YouTube's thumbnail upload endpoint expects a landscape image, so a pure
    9:16 file can be rejected. The vertical art is centred over a blurred
    version of itself, which keeps every element visible instead of cropping
    away the product or the title.

    ``art_scale`` controls how much of the canvas height the vertical art
    occupies. YouTube crops the sides of a 16:9 thumbnail in several surfaces
    (search results, the Shorts shelf), so the art is deliberately kept below
    full height to leave a safety margin around the text.
    """
    try:
        src = Image.open(shorts_image_path).convert('RGB')
        backdrop = _cover_resize(src, width, height)
        backdrop = backdrop.filter(ImageFilter.GaussianBlur(28))
        backdrop = Image.blend(backdrop, Image.new('RGB', (width, height), (0, 0, 0)), 0.45)

        # Scale the vertical art down so its text never reaches the edges.
        art_h = max(1, int(round(height * art_scale)))
        scale = art_h / float(src.height)
        fg_w = max(1, int(round(src.width * scale)))
        foreground = src.resize((fg_w, art_h), Image.Resampling.LANCZOS)

        x = (width - fg_w) // 2
        y = (height - art_h) // 2
        backdrop.paste(foreground, (x, y))
        backdrop.save(output_path, quality=95)
        print(f"[THUMBNAIL] Saved 16:9 companion: {output_path} "
              f"(art {fg_w}x{art_h} at {art_scale:.0%} height)")
        return True
    except Exception as exc:
        print(f"[WARNING] 16:9 companion generation failed: {exc}")
        return False


if __name__ == "__main__":
    pass

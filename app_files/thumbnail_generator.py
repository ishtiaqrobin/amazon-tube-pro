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

def get_product_background(title_text, bg_folder):
    """
    Selects a product-related background image based on keywords in title_text.
    Hierarchy:
    1. Matching product subfolder in category (e.g. bg_img/fashion_apparel/running shoes/*)
    2. Product-specific image in niche folder (e.g. bg_img/fashion_apparel/running shoes_1.jpg)
    3. Any random image in niche folder (e.g. bg_img/fashion_apparel/*)
    4. Any random image in root bg_folder (e.g. bg_img/*)
    """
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
        chosen = random.choice(sub_imgs)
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
                    chosen = random.choice(specific_matches)
                    print(f"[BG MATCH] Found specific product background for '{matched_product}' in '{matched_niche}' ({len(specific_matches)} found): {chosen}")
                    return chosen
            
            # 3. Any image in Niche root folder (excluding subfolders)
            niche_files = _get_images_in_dir(niche_folder)
            if niche_files:
                chosen = random.choice(niche_files)
                print(f"[BG MATCH] Found niche default background for '{matched_niche}': {chosen}")
                return chosen

            # 3b. If niche root is empty, pick from any subfolder in this niche
            all_niche_imgs = []
            for root_dir, _, files in os.walk(niche_folder):
                for f in files:
                    if f.lower().endswith(('.jpg', '.png', '.jpeg', '.webp')) and not f.startswith('.'):
                        all_niche_imgs.append(os.path.join(root_dir, f))
            if all_niche_imgs:
                chosen = random.choice(all_niche_imgs)
                print(f"[BG MATCH] Found niche fallback background in '{matched_niche}' subfolder: {chosen}")
                return chosen

    # --- STEP 4: Fallback to Root bg_folder images ---
    root_files = _get_images_in_dir(bg_folder)
    if root_files:
        chosen = random.choice(root_files)
        print(f"[BG MATCH] Using random global background: {chosen}")
        return chosen

    return None

def _process_product_cutout(img_path, remove_bg=True, model_name="birefnet-general"):
    """Loads an image and removes background if not transparent, returning RGBA PIL Image."""
    if not img_path or not os.path.exists(img_path):
        return None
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

if __name__ == "__main__":
    pass

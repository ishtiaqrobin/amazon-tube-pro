# YouTube Shorts Thumbnail — Google Labs AI ফ্লো গাইড

> **এই ডকুমেন্ট কী:** বর্তমান কোড অনুযায়ী Google Labs দিয়ে Shorts থাম্বনেইল কীভাবে তৈরি হয়, কোন ধাপে কী ঘটে, ফাইল কোথায় যায়, এবং কোথায় পরিবর্তন করলে কী প্রভাব পড়বে — সব একসাথে।

---

## ১. এক নজরে সম্পূর্ণ ফ্লো

```mermaid
flowchart TD
    A["🎬 ভিডিও পাইপলাইন শেষ<br/>amazon_video_maker.py"] --> B{"Shorts থাম্বনেইল<br/>চালু আছে?"}
    B -->|না| Z1["⏭️ বাদ"]
    B -->|হ্যাঁ| C{"কোন ইঞ্জিন?<br/>SHORTS_THUMB_METHOD"}

    C -->|canvas| P1["🖌️ PIL ক্যানভাস<br/>২–৫ সেকেন্ড"]
    C -->|google_labs| D["📝 ধাপ ১: টেক্সট তৈরি<br/>build_thumbnail_text()"]

    D --> E["📄 ধাপ ২: প্রম্পট তৈরি<br/>thumbnail_prompt_shorts.txt"]
    E --> F["🌐 ধাপ ৩: Playwright চালু<br/>আপনার Chrome + লগইন সেশন"]
    F --> G["🔐 ধাপ ৪: লগইন যাচাই<br/>labs.google/fx/tools/flow"]
    G --> H["⌨️ ধাপ ৫: প্রম্পট ইনজেক্ট<br/>textarea-এ সম্পূর্ণ লেখা"]
    H --> I["🚀 ধাপ ৬: Submit<br/>Create বাটন / Enter"]
    I --> J["⏳ ধাপ ৭: অপেক্ষা<br/>সর্বোচ্চ ৯০ সেকেন্ড"]
    J --> K["💾 ধাপ ৮: ছবি ডাউনলোড<br/>৪ স্তরের fallback"]
    K --> L["📐 ধাপ ৯: 1080×1920 নরমালাইজ<br/>cover + center-crop"]
    L --> M["🔍 ধাপ ১০: ব্লিড চেক<br/>শুধু লগ করে"]
    M --> N["🖼️ ধাপ ১১: 16:9 কম্প্যানিয়ন<br/>মূল আর্টওয়ার্ক থেকে"]
    N --> O["🏷️ ধাপ ১২: SEO মেটাডেটা"]
    O --> P["✅ ফাইল সেভ"]

    P1 --> O
    K -->|ব্যর্থ| P1
```

---

## ২. ধাপে ধাপে বিস্তারিত

### ধাপ ০ — ট্রিগার

**ফাইল:** `app_files/amazon_video_maker.py`
**ফাংশন:** `_generate_shorts_thumbnail_assets()`

ভিডিও রেন্ডারিং শেষ হলে এই ফাংশন ডাকা হয়।

```python
if not SHORTS_THUMB_ENABLED:
    print("[THUMBNAIL] Shorts thumbnail disabled in settings; skipping.")
    return None
```

| সেটিং                  | ডিফল্ট | প্রভাব                          |
| ---------------------- | ------ | ------------------------------- |
| `shorts_thumb_enabled` | `True` | `False` করলে পুরো ধাপ বাদ পড়বে |

**আউটপুট পাথ নির্ধারণ:**

```python
thumb_path = os.path.join(base_dir, f"{keyword}_shorts.jpg")
```

---

### ধাপ ১ — টেক্সট তৈরি

**ফাইল:** `app_files/google_labs_thumbnail.py`
**ফাংশন:** `build_thumbnail_text(keyword, title_text, mode)`

এখানে ঠিক হয় থাম্বনেইলে **কী লেখা হবে**।

```python
built = build_thumbnail_text(raw_keyword, raw_title, mode=text_mode)
clean_title = built["text"]      # যেমন: "TEA CUP SET"
thumb_lines = built["lines"]     # যেমন: ["TEA CUP SET"]
```

#### তিনটি মোড

| মোড       | ইনপুট                   | আউটপুট                                  | কখন ভালো                    |
| --------- | ----------------------- | --------------------------------------- | --------------------------- |
| `keyword` | `Tea Cup Set`           | `TEA CUP SET`                           | ✅ ডিফল্ট, সবচেয়ে বড় ফন্ট |
| `hybrid`  | কীওয়ার্ড + টাইটেল      | `TEA CUP SET` / `2 SETS`                | কীওয়ার্ড + ছোট হুক         |
| `title`   | সম্পূর্ণ YouTube টাইটেল | `TEA CUP SET — 2 TEA CUP SETS WORTH...` | পুরনো আচরণ                  |

#### লাইন সংখ্যা কীভাবে ঠিক হয়

```python
def _line_count_for(text):
    length = len(text)
    if length <= 14:  return 1    # TEA CUP SET
    if length <= 30:  return 2    # CEREAL / STORAGE CONTAINERS
    return 3                      # লম্বা টাইটেল
```

#### শব্দ ভাগ করার নিয়ম

`_split_into_lines()` — শব্দের সীমানায় ভাগ করে, প্রতি লাইনে সমান অক্ষর রাখার চেষ্টা করে।

> **⚠️ এখানে পরিবর্তন করলে:** `_line_count_for()`-এর সংখ্যা বদলালে সব থাম্বনেইলের লাইন সংখ্যা বদলে যাবে। `_STOPWORDS`-এ শব্দ যোগ করলে hybrid মোডের হুক বদলাবে।

---

### ধাপ ২ — প্রম্পট তৈরি

**ফাইল:** `app_files/thumbnail_prompt_shorts.txt`

```python
template_name = "thumbnail_prompt_shorts.txt" if vertical else "thumbnail_prompt.txt"
prompt_template = open(prompt_template_path).read()

full_prompt = prompt_template.replace("[TITLE]", clean_title)
full_prompt = full_prompt.replace("[LINE_COUNT]", str(len(thumb_lines)))
full_prompt = full_prompt.replace("[LINES]", " / ".join(thumb_lines))
```

#### প্লেসহোল্ডার

| প্লেসহোল্ডার   | কী বসে             | উদাহরণ        |
| -------------- | ------------------ | ------------- |
| `[TITLE]`      | সম্পূর্ণ টেক্সট    | `TEA CUP SET` |
| `[LINE_COUNT]` | লাইন সংখ্যা        | `1`           |
| `[LINES]`      | লাইনগুলো `/` দিয়ে | `TEA CUP SET` |

#### প্রম্পটের মূল অংশ

```
SAFE AREA — CRITICAL, READ CAREFULLY:
• The artwork MUST fill the entire 1080×1920 canvas edge-to-edge.
  No borders, no frames, no letterboxing, no blurred edges, no side bars.
• The background is a full-bleed photograph that reaches every single edge.
• All text MUST fit inside a safe box that is 864 px wide (80% of the canvas).
• Measure the WIDEST line. If wider than 864 px, REDUCE THE FONT SIZE
  until it fits with at least 20 px to spare on each side.
• It is far better to use a SMALLER font that fits completely than a large
  font that gets cut off.
```

> **⚠️ এখানে পরিবর্তন করলে:** এটি **সবচেয়ে শক্তিশালী নিয়ন্ত্রণ**। টেক্সট কাটা পড়লে এই ফাইলেই সংখ্যা বদলাতে হবে। কোডে কোনো পরিবর্তন লাগবে না।

---

### ধাপ ৩ — Playwright চালু

**ফাংশন:** `generate_google_labs_thumbnail_async()`

```python
context = await p.chromium.launch_persistent_context(
    user_data_dir,                    # app_files/playwright_user_data
    headless=headless,                # ডিফল্ট False (উইন্ডো দেখা যায়)
    channel="chrome",                 # আপনার সিস্টেম Chrome
    args=["--disable-blink-features=AutomationControlled", ...],
    viewport={"width": 1280, "height": 850},
)
```

| প্যারামিটার     | মান                              | প্রভাব                                     |
| --------------- | -------------------------------- | ------------------------------------------ |
| `user_data_dir` | `app_files/playwright_user_data` | Google লগইন সেশন এখানে থাকে                |
| `headless`      | `False`                          | `True` করলে দ্রুত, কিন্তু লগইন করা যায় না |
| `channel`       | `"chrome"`                       | ব্যর্থ হলে bundled Chromium-এ ফলব্যাক      |

> **⚠️ এখানে পরিবর্তন করলে:** `headless=True` করলে ২০–৩০% দ্রুত হবে, কিন্তু Google bot-detection সহজে ধরবে।

---

### ধাপ ৪ — লগইন যাচাই

```python
await page.goto("https://labs.google/fx/tools/flow", ...)

# লগইন না থাকলে accounts.google.com-এ রিডাইরেক্ট হয়
if "accounts.google.com" in curr_url:
    print("ACTION REQUIRED: Please sign in...")
    await page.wait_for_url(is_authenticated_labs_url, timeout=300000)
```

লগইন সেশন `playwright_user_data/Default/Cookies`-এ সংরক্ষিত। মেয়াদোত্তীর্ণ হলে `google_labs_login.bat` চালাতে হবে।

---

### ধাপ ৫ — প্রম্পট ইনজেক্ট

```python
prompt_selectors = [
    'textarea[placeholder*="Describe"]',
    'textarea[placeholder*="prompt"]',
    'div[contenteditable="true"]',
    'textarea'
]
```

প্রথমে `fill()` চেষ্টা করে, ব্যর্থ হলে JavaScript দিয়ে সরাসরি `innerText`/`value` সেট করে।

> **কেন একবারে পুরো লেখা:** `type()` ব্যবহার করলে প্রতিটি newline-এ Enter চাপ পড়ে এবং প্রম্পট ভেঙে যায়।

---

### ধাপ ৬ — Submit

```python
send_selectors = [
    'button:has-text("Create")',
    'button[aria-label*="Send"]',
    'button[aria-label*="Generate"]',
    'button[type="submit"]'
]
```

বাটন না পেলে `prompt_el.press("Enter")`।

---

### ধাপ ৭ — জেনারেশন অপেক্ষা

```python
while is_generating and (time.time() - start_time < 90):
    await page.wait_for_timeout(800)

    # stop বাটন দেখা যাচ্ছে? → এখনো চলছে
    # 150×150+ সাইজের ছবি দেখা যাচ্ছে? → শেষ
    loaded_count = await page.evaluate("""() => {
        const imgs = Array.from(document.querySelectorAll('img'));
        return imgs.filter(img => {
            if (!img.src || (!img.src.includes('googleusercontent') && !img.src.startsWith('blob:'))) return false;
            const rect = img.getBoundingClientRect();
            return rect.width > 150 && rect.height > 150 && rect.top > 60;
        }).length;
    }""")
```

| প্যারামিটার        | মান        | প্রভাব                     |
| ------------------ | ---------- | -------------------------- |
| `timeout`          | 90 সেকেন্ড | বাড়ালে ধীর জেনারেশনও ধরবে |
| `rect.width > 150` | 150px      | ছোট আইকন বাদ দিতে          |

---

### ধাপ ৮ — ছবি ডাউনলোড (৪ স্তর)

```mermaid
flowchart LR
    A["স্তর ১<br/>3-dot → Download → 1K"] -->|ব্যর্থ| B["স্তর ২<br/>DOM থেকে fetch"]
    B -->|ব্যর্থ| C["স্তর ৩<br/>Network buffer"]
    C -->|ব্যর্থ| D["স্তর ৪<br/>DOM screenshot"]
    D -->|ব্যর্থ| E["❌ ব্যর্থ → PIL fallback"]
```

| স্তর | পদ্ধতি                                     | গুণমান      |
| ---- | ------------------------------------------ | ----------- |
| ১    | 3-dot মেনু → Download → 1K (Original size) | ⭐⭐⭐ সেরা |
| ২    | `<img>` ট্যাগের `src` থেকে blob fetch      | ⭐⭐ ভালো   |
| ৩    | পেজ লোডে ধরা পড়া ইমেজ বাফার               | ⭐⭐ ভালো   |
| ৪    | ইমেজ কার্ডের স্ক্রিনশট                     | ⭐ নিম্ন    |

---

### ধাপ ৯ — 1080×1920 নরমালাইজ

**ফাংশন:** `normalize_to_shorts(image_path, 1080, 1920, keep_original=...)`

```python
# ১. মূল আর্টওয়ার্ক সংরক্ষণ (16:9 কম্প্যানিয়নের জন্য)
if keep_original:
    im.save(keep_original, "JPEG", quality=95)

# ২. Cover + center-crop
scale = max(target_w / src_w, target_h / src_h)
resized = im.resize((new_w, new_h), Image.LANCZOS)
left = (new_w - target_w) // 2
top  = (new_h - target_h) // 2
cropped = resized.crop((left, top, left + target_w, top + target_h))
```

**কেন cover + crop:** Google Labs স্কয়ার (1024×1024) বা অফ-রেশিও ছবি দিতে পারে। YouTube ৯:১৬ চায়। Cover করলে ফ্রেম **পুরো ভরে যায়**, কোনো ব্লার বর্ডার থাকে না।

> **⚠️ এখানে পরিবর্তন করলে:** `target_w`/`target_h` বদলালে আউটপুট সাইজ বদলাবে (YouTube-এর জন্য 1080×1920 আদর্শ)।

---

### ধাপ ১০ — ব্লিড চেক (শুধু রিপোর্ট)

**ফাংশন:** `ensure_safe_margins(image_path)`

```python
ratios = _edge_ink_ratio(src, band, threshold)
worst = max(ratios)

if worst < bleed_threshold:      # 2.5%
    print("[SAFE MARGIN] Edges clear")
    return False

print("[SAFE MARGIN] WARNING: text touches the edge ... Image left untouched")
return True
```

**গুরুত্বপূর্ণ:** এই ফাংশন **ছবি পরিবর্তন করে না** — শুধু লগ করে।

**কেন পরিবর্তন করে না:**

- **ক্রপ করলে** আরও কাটা পড়ে (পরীক্ষায় প্রমাণিত: ৫.৯% → ৫.১%, কিন্তু টেক্সট আরও কাটা)
- **প্যাড করলে** ব্লার বর্ডার আসে (যা আপনি চান না)

একমাত্র সমাধান **প্রম্পট** — AI-কে ছোট ফন্টে আঁকতে বাধ্য করা।

#### `_edge_ink_ratio()` কীভাবে কাজ করে

```python
bands = [
    gray.crop((0, 0, band_px, h)),            # বাম
    gray.crop((w - band_px, 0, w, h)),        # ডান
    gray.crop((0, 0, w, band_px)),            # উপরে
    gray.crop((0, h - band_px, w, h)),        # নিচে
]
# প্রতিটি ব্যান্ডে উজ্জ্বল (>=200) পিক্সেলের শতাংশ
```

| প্যারামিটার       | ডিফল্ট  | অর্থ                         |
| ----------------- | ------- | ---------------------------- |
| `margin_pct`      | `0.06`  | প্রান্তের ৬% ব্যান্ড পরীক্ষা |
| `threshold`       | `200`   | এর বেশি উজ্জ্বল = "টেক্সট"   |
| `bleed_threshold` | `0.025` | ২.৫%-এর বেশি হলে সতর্কবার্তা |

---

### ধাপ ১১ — 16:9 কম্প্যানিয়ন

**ফাংশন:** `make_16x9_from_shorts(source, output)`

```python
# মূল আর্টওয়ার্ক থেকে (৯:১৬ ক্রপ করা ভার্সন থেকে নয়)
original_path = os.path.join(base_dir, f"{keyword}_shorts_original.jpg")
source_for_companion = original_path if os.path.exists(original_path) else thumb_path

backdrop = _cover_resize(src, 1280, 720)   # full-bleed, কোনো ব্লার নেই
backdrop.save(output_path, quality=95)
```

**কেন মূল থেকে:** ৯:১৬ ছবিকে ১৬:৯-এ ক্রপ করলে টাইটেল কেটে যায়। মূল আর্টওয়ার্কে সব পিক্সেল থাকে।

> **⚠️ এখানে পরিবর্তন করলে:** `SHORTS_THUMB_DUAL_16X9 = False` করলে কম্প্যানিয়ন তৈরি হবে না — YouTube কাস্টম থাম্বনেইল প্রত্যাখ্যান করতে পারে।

---

### ধাপ ১২ — SEO মেটাডেটা

```python
apply_seo_metadata(thumb_path, human_kw, meta['tags'], meta['title'])
```

JPEG-এর EXIF-এ কীওয়ার্ড, ট্যাগ ও টাইটেল এমবেড করে (SEO-এর জন্য)।

---

## ৩. ফাইল কোথায় যায়

```
files_created/
└── Tea_Cup_Set/
    ├── Tea_Cup_Set.mp4                    ← মূল ভিডিও
    ├── Tea_Cup_Set_shorts.jpg             ← 1080×1920 (YouTube Shorts)
    ├── Tea_Cup_Set_shorts_original.jpg    ← AI-এর মূল আর্টওয়ার্ক
    ├── Tea_Cup_Set_shorts_16x9.jpg        ← 1280×720 (কাস্টম থাম্বনেইল আপলোড)
    ├── metadata.json
    └── yt_title.txt
```

### কোন ফাইল কোথায় ব্যবহৃত হয়

| ফাইল                   | কোথায়                   | কেন                 |
| ---------------------- | ------------------------ | ------------------- |
| `_shorts.jpg`          | Upload পেজের প্রিভিউ     | ৯:১৬ ডিসপ্লে        |
| `_shorts_16x9.jpg`     | **YouTube API আপলোড**    | YouTube ১৬:৯ চায়   |
| `_shorts_original.jpg` | শুধু কম্প্যানিয়ন তৈরিতে | সব পিক্সেল সংরক্ষিত |

---

## ৪. নির্দিষ্ট সাইজের মধ্যে টেক্সট ম্যানেজ করা

এটি আপনার সবচেয়ে গুরুত্বপূর্ণ প্রশ্ন। এখানে **৪টি স্তর** আছে — প্রতিটির আলাদা শক্তি ও দুর্বলতা।

### স্তর ১ — প্রম্পটে পিক্সেল নির্দেশনা (সবচেয়ে সহজ)

**ফাইল:** `app_files/thumbnail_prompt_shorts.txt`

```
• All text MUST fit inside a safe box that is 864 px wide (80% of the canvas).
• Measure the WIDEST line. If wider than 864 px, REDUCE THE FONT SIZE
  until it fits with at least 20 px to spare on each side.
```

**গণনা:**

| ক্যানভাস | সেফ এরিয়া    | প্রতি পাশে মার্জিন |
| -------- | ------------- | ------------------ |
| 1080 px  | 864 px (80%)  | 108 px             |
| 1920 px  | 1536 px (80%) | 192 px             |

**সুবিধা:** কোনো কোড পরিবর্তন লাগে না
**অসুবিধা:** AI সবসময় মানে না (~৭০–৮০% কার্যকর)

---

### স্তর ২ — টেক্সট ছোট করা (কোডে)

**ফাইল:** `app_files/google_labs_thumbnail.py`

```python
def _line_count_for(text):
    length = len(text)
    if length <= 14:  return 1
    if length <= 30:  return 2
    return 3
```

**সীমা কমানো:**

```python
# আরও কঠোর — ছোট টেক্সট, বেশি লাইন
if length <= 10:  return 1
if length <= 22:  return 2
return 3
```

**অথবা শব্দ সংখ্যা সীমিত করা:**

```python
def _clean_keyword(keyword, max_words=3):
    words = keyword.split()
    return " ".join(words[:max_words])
```

| পদ্ধতি          | প্রভাব                                         |
| --------------- | ---------------------------------------------- |
| লাইন সীমা কমানো | বেশি লাইন → ছোট ফন্ট → কম কাটা                 |
| শব্দ সীমিত      | `Cereal Storage Containers` → `Cereal Storage` |

---

### স্তর ৩ — hybrid মোডে ছোট হুক

**সেটিং:** `thumb_text_mode = "hybrid"`

```
TEA CUP SET        ← কীওয়ার্ড (বড়)
2 SETS             ← হুক (ছোট)
```

**কোডে হুকের দৈর্ঘ্য নিয়ন্ত্রণ:**

```python
if words:
    hook = " ".join(words[:3]).upper()   # ← 3 শব্দের বেশি নয়
```

`words[:3]` → `words[:2]` করলে হুক আরও ছোট হবে।

---

### স্তর ৪ — প্রোগ্রাম্যাটিক ফিটিং (সবচেয়ে নির্ভরযোগ্য, কিন্তু জটিল)

AI-এর বদলে **PIL দিয়ে নিজে টেক্সট আঁকা** — এতে ফন্ট সাইজ গণনা করা যায়।

```python
from PIL import ImageFont

def fit_text_to_width(text, font_path, max_width, max_size=200, min_size=20):
    """সবচেয়ে বড় ফন্ট সাইজ খোঁজে যা max_width-এ ফিট করে।"""
    for size in range(max_size, min_size - 1, -2):
        font = ImageFont.truetype(font_path, size)
        bbox = font.getbbox(text)
        width = bbox[2] - bbox[0]
        if width <= max_width:
            return font, size
    return ImageFont.truetype(font_path, min_size), min_size
```

**ব্যবহার:**

```python
SAFE_WIDTH = 864   # 1080-এর 80%

font, size = fit_text_to_width("TEA CUP SET", "Roboto_Condensed-Black.ttf", SAFE_WIDTH)
print(f"ফন্ট সাইজ: {size}px")   # যেমন: 148px
```

| সুবিধা                 | অসুবিধা                      |
| ---------------------- | ---------------------------- |
| ✅ ১০০% নির্ভরযোগ্য    | ❌ AI-এর ডিজাইন হারায়       |
| ✅ ফন্ট সাইজ জানা যায় | ❌ PIL ইঞ্জিনে ফিরে যেতে হয় |

> **এটি কোথায় কাজে লাগে:** `SHORTS_THUMB_METHOD = "canvas"` (PIL ইঞ্জিন) ইতিমধ্যেই এটি করে। `thumbnail_generator.generate_shorts_thumbnail()`-এ `max_words` প্যারামিটার আছে।

---

## ৫. কোথায় পরিবর্তন করলে কী হবে — দ্রুত রেফারেন্স

| আমি চাই...                | কোথায় বদলাব                  | কী বদলাব                 |
| ------------------------- | ----------------------------- | ------------------------ |
| **টেক্সট আরও ছোট**        | `thumbnail_prompt_shorts.txt` | `864 px` → `760 px`      |
| **টেক্সট আরও বড়**        | `thumbnail_prompt_shorts.txt` | `864 px` → `950 px`      |
| **শুধু কীওয়ার্ড**        | Settings → Thumb Text Source  | `keyword`                |
| **কীওয়ার্ড + হুক**       | Settings → Thumb Text Source  | `hybrid`                 |
| **পুরো টাইটেল**           | Settings → Thumb Text Source  | `title`                  |
| **লাইন সংখ্যা বদলাতে**    | `google_labs_thumbnail.py`    | `_line_count_for()`      |
| **শব্দ সংখ্যা সীমিত**     | `google_labs_thumbnail.py`    | `_clean_keyword()`       |
| **দ্রুত জেনারেশন**        | `google_labs_thumbnail.py`    | `headless=True`          |
| **জেনারেশন সময় বাড়াতে** | `google_labs_thumbnail.py`    | `timeout=90` → `180`     |
| **16:9 বন্ধ**             | Settings                      | `shorts_thumb_dual_16x9` |
| **PIL ইঞ্জিনে ফিরতে**     | Settings → Shorts Engine      | `canvas`                 |
| **Shorts থাম্বনেইল বন্ধ** | Settings                      | `shorts_thumb_enabled`   |

---

## ৬. লগ পড়ার নিয়ম

সফল রানের লগ:

```
[THUMBNAIL] Using Google Labs AI generator for the Shorts (9:16) thumbnail...
[GOOGLE LABS THUMB] Aspect: 9:16 vertical
[GOOGLE LABS THUMB] Text mode: 'keyword'
[GOOGLE LABS THUMB] Thumbnail text (1 line(s)): ['TEA CUP SET']
[GOOGLE LABS THUMB] Launching Playwright Chromium persistent context...
[GOOGLE LABS THUMB] Session active! User is authenticated on Google Labs.
[GOOGLE LABS THUMB] Inserting complete prompt into Google Labs FX as a single message...
[GOOGLE LABS THUMB] Submitted prompt! Polling generation progress (up to 90s)...
[GOOGLE LABS THUMB] Image generation complete! (1 rendered image card(s) detected in 42s)
[GOOGLE LABS THUMB] Successfully downloaded 1K thumbnail to ..._shorts.jpg
[GOOGLE LABS THUMB] Normalised to 1080x1920 (9:16, full-bleed)
[SAFE MARGIN] Edges clear (max ink 0.0%).
[THUMBNAIL] Saved 16:9 companion: ..._shorts_16x9.jpg (full-bleed 1280x720, no border)
```

### সমস্যা চিহ্নিত করা

| লগে যা দেখবেন                                  | অর্থ                  | সমাধান                              |
| ---------------------------------------------- | --------------------- | ----------------------------------- |
| `Playwright module not found`                  | ইনস্টল নেই            | `pip install playwright`            |
| `User is not logged into Google account`       | সেশন নেই              | `google_labs_login.bat`             |
| `Prompt input element not found`               | Google UI বদলেছে      | `debug_google_labs_state.png` দেখুন |
| `[SAFE MARGIN] WARNING: text touches the edge` | **টেক্সট কাটা পড়ছে** | প্রম্পটে `864 px` কমান              |
| `Falling back to the canvas Shorts generator`  | AI ব্যর্থ             | লগে `[WARNING]` খুঁজুন              |
| `Shorts thumbnail could not be generated`      | দুই ইঞ্জিনই ব্যর্থ    | সেটিংস ও লগ চেক করুন                |

---

## ৭. সময় ও খরচ

| ধাপ                  | সময়                |
| -------------------- | ------------------- |
| টেক্সট তৈরি          | < 0.01 সেকেন্ড      |
| প্রম্পট তৈরি         | < 0.01 সেকেন্ড      |
| Playwright চালু      | ২–৫ সেকেন্ড         |
| লগইন যাচাই           | ১–৩ সেকেন্ড         |
| প্রম্পট ইনজেক্ট      | ১–২ সেকেন্ড         |
| **AI জেনারেশন**      | **৩০–৯০ সেকেন্ড**   |
| ডাউনলোড              | ১–৩ সেকেন্ড         |
| নরমালাইজ + ব্লিড চেক | ০.৫–১ সেকেন্ড       |
| 16:9 কম্প্যানিয়ন    | ০.৩–০.৫ সেকেন্ড     |
| **মোট**              | **~৪০–১০৫ সেকেন্ড** |

**তুলনা:** PIL ক্যানভাস ইঞ্জিনে মাত্র **২–৫ সেকেন্ড**।

---

## ৮. সারসংক্ষেপ

```mermaid
flowchart LR
    subgraph "নিয়ন্ত্রণ বিন্দু"
        A["১. টেক্সট<br/>build_thumbnail_text()"]
        B["২. প্রম্পট<br/>thumbnail_prompt_shorts.txt"]
        C["৩. AI জেনারেশন<br/>Playwright"]
        D["৪. নরমালাইজ<br/>normalize_to_shorts()"]
        E["৫. কম্প্যানিয়ন<br/>make_16x9_from_shorts()"]
    end

    A -->|"কী লেখা হবে"| B
    B -->|"কীভাবে আঁকবে"| C
    C -->|"কী ফিরে আসে"| D
    D -->|"সাইজ ঠিক"| E
```

**মনে রাখার মূল কথা:**

1. **টেক্সট কাটা পড়লে** → `thumbnail_prompt_shorts.txt`-এ `864 px` কমান
2. **টেক্সট বড় করতে** → `thumb_text_mode = "keyword"` রাখুন
3. **ব্লার বর্ডার চাই না** → ✅ ইতিমধ্যেই নেই (cover + crop)
4. **16:9-এ টাইটেল কাটা পড়লে** → মূল আর্টওয়ার্ক থেকে তৈরি হচ্ছে, তাই কমবে
5. **দ্রুত দরকার** → Settings → Shorts Engine → `canvas`

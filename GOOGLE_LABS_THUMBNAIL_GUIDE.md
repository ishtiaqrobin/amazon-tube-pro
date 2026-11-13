# Google Labs AI Thumbnail Generator — সম্পূর্ণ গাইড

> **সংক্ষেপে:** আপনার সফটওয়্যারে Google Labs (Flow / Imagen) দিয়ে AI থাম্বনেইল তৈরির কোড **আগে থেকেই লেখা আছে**, কিন্তু এটি চালানোর জন্য প্রয়োজনীয় **Playwright লাইব্রেরি ইনস্টল করা নেই** এবং **Google লগইন সেশন পুরনো (২ মাস আগের)**। এই দুটি ঠিক করলেই কাজ শুরু করবে।

---

## ১. এখন সফটওয়্যারে কী কী আছে

### ১.১ যে ফাইলটি এই কাজ করে

`app_files/google_labs_thumbnail.py` — ৫৩০+ লাইনের একটি সম্পূর্ণ অটোমেশন স্ক্রিপ্ট।

এটি যা করে:

| ধাপ | কাজ                                                                   |
| --- | --------------------------------------------------------------------- |
| ১   | `yt_title.txt` থেকে শিরোনাম পড়ে, `[TITLE]` প্লেসহোল্ডারে বসায়       |
| ২   | `thumbnail_prompt.txt` থেকে প্রম্পট টেমপ্লেট পড়ে                     |
| ৩   | Playwright দিয়ে **আপনার নিজের Chrome** ওপেন করে (persistent profile) |
| ৪   | `https://labs.google/fx/tools/flow` এ যায়                            |
| ৫   | লগইন আছে কিনা যাচাই করে; না থাকলে আপনাকে লগইন করতে দেয়               |
| ৬   | প্রম্পট বক্সে সম্পূর্ণ প্রম্পট একবারে ইনজেক্ট করে                     |
| ৭   | Submit করে, ৯০ সেকেন্ড পর্যন্ত জেনারেশন শেষ হওয়ার অপেক্ষা করে        |
| ৮   | ৪টি আলাদা পদ্ধতিতে ছবি ডাউনলোড করার চেষ্টা করে (নিচে দেখুন)           |
| ৯   | `files_created/<Keyword>/<Keyword>.jpg` হিসেবে সেভ করে                |

### ১.২ ছবি সংগ্রহের ৪টি স্তর (fallback chain)

স্ক্রিপ্টটি ব্যর্থ হলে ধাপে ধাপে চেষ্টা করে — এটাই এর সবচেয়ে শক্তিশালী দিক:

1. **3-dot মেনু → Download → 1K (Original size)** — সবচেয়ে ভালো, ফুল রেজোলিউশন
2. **DOM থেকে সরাসরি fetch** — `<img>` ট্যাগের `src` থেকে blob ডাউনলোড
3. **Network response capture** — পেজ লোড হওয়ার সময় ধরা পড়া ইমেজ বাফার
4. **DOM screenshot** — শেষ উপায়, ইমেজ কার্ডের স্ক্রিনশট

### ১.৩ প্রম্পট টেমপ্লেট

`app_files/thumbnail_prompt.txt` — ৬০+ লাইনের একটি খুবই সুসংগঠিত প্রম্পট। এতে নির্দিষ্ট করা আছে:

- **রেজোলিউশন:** 1920×1080 (16:9)
- **লেআউট:** বাম ৪৫% শুধু টাইটেল, ডান ৫৫% একটি হিরো প্রোডাক্ট
- **টেক্সট:** ALL CAPS, ডাইনামিক লাইন সংখ্যা (১–৩), প্রতি লাইনে আলাদা উজ্জ্বল রঙ
- **নিষিদ্ধ:** একাধিক প্রোডাক্ট, কোলাজ, লোগো, ব্যাজ, ওয়াটারমার্ক, তারকা, রিবন
- **ব্যাকগ্রাউন্ড:** টাইটেল কীওয়ার্ড অনুযায়ী প্রাসঙ্গিক দৃশ্য, ২০–৩৫% prominence, ব্লার + haze
- **লাইটিং:** সিনেম্যাটিক, হাই কন্ট্রাস্ট, প্রিমিয়াম কালার গ্রেডিং

### ১.৩.১ থাম্বনেইল টেক্সট সোর্স (নতুন)

আগে AI সম্পূর্ণ YouTube টাইটেল (৪০–৫০ অক্ষর) পেত। প্রম্পটে "সব লাইন একই ফন্ট সাইজে" বলা থাকায় AI ফন্ট ছোট করে দিত — মোবাইলে অপঠনীয়।

এখন **Settings → Thumbnail Studio → Thumbnail Text Source** থেকে ৩টি মোড বেছে নেওয়া যায়:

| মোড                       | কী দেখাবে                   | উদাহরণ                                             |
| ------------------------- | --------------------------- | -------------------------------------------------- |
| **Keyword only** (ডিফল্ট) | শুধু প্রোডাক্ট কীওয়ার্ড    | `TEA CUP SET`                                      |
| **Hybrid**                | কীওয়ার্ড + ছোট হুক লাইন    | `TEA CUP SET` / `2 SETS`                           |
| **Full title**            | পুরনো আচরণ (YouTube টাইটেল) | `TEA CUP SET — 2 TEA CUP SETS WORTH YOUR MONEY IN` |

লাইন সংখ্যা স্বয়ংক্রিয়ভাবে নির্ধারিত হয়:

| কীওয়ার্ড দৈর্ঘ্য | লাইন   |
| ----------------- | ------ |
| ≤ ১৪ অক্ষর        | ১ লাইন |
| ১৫–৩০ অক্ষর       | ২ লাইন |
| ৩১+ অক্ষর         | ৩ লাইন |

Settings পেজে **লাইভ প্রিভিউ** আছে — মোড বদলালেই দেখতে পাবেন AI ঠিক কী লিখবে।

> **নোট:** `thumb_use_top` চালু থাকলে কীওয়ার্ড মোডে `TOP ` প্রিফিক্স যোগ হয় (যেমন `TOP TEA CUP SET`)।

### ১.৪ সেটিংসে যা আছে

`web_app/settings.json`-এ `thumbnail_method` কী-টি আছে। বর্তমান মান:

```
thumbnail_method = "avatar_canvas"
```

Settings পেজে **Thumbnail Studio** ট্যাবে ড্রপডাউনে ৪টি অপশন:

| অপশন                   | মান               | বর্ণনা                                    |
| ---------------------- | ----------------- | ----------------------------------------- |
| High-CTR Brush & Badge | `brush_badge`     | PIL-ভিত্তিক, হলুদ ব্রাশ ব্যানার           |
| Avatar Canvas          | `avatar_canvas`   | PIL-ভিত্তিক, অ্যাভাটার + প্রোডাক্ট কাটআউট |
| Standard Canvas        | `standard`        | PIL-ভিত্তিক, সাধারণ                       |
| **Google Labs AI**     | **`google_labs`** | **Playwright ব্রাউজার অটোমেশন**           |

### ১.৫ পাইপলাইনে সংযোগ

`amazon_video_maker.py` এর `_generate_landscape_thumbnail_asset()` ফাংশনে (লাইন ~2767):

```python
elif THUMBNAIL_METHOD == "google_labs":
    print("[THUMBNAIL] Using Google Labs Playwright AI generator method...")
    try:
        import google_labs_thumbnail
        thumb_generated = google_labs_thumbnail.generate_google_labs_thumbnail(
            keyword_folder_path=base_dir,
            output_path=thumb_path,
            title_text=formatted_thumb_title
        )
    except Exception as gl_e:
        print(f"[WARNING] Google Labs Playwright generation failed: {gl_e}. ...")
```

**গুরুত্বপূর্ণ:** ব্যর্থ হলে এটি স্বয়ংক্রিয়ভাবে **Standard Canvas**-এ ফলব্যাক করে। অর্থাৎ ভিডিও তৈরির কাজ কখনো আটকে যাবে না — শুধু থাম্বনেইলটি AI-এর বদলে সাধারণ হবে।

---

## ২. সেটআপের বর্তমান অবস্থা

> **সর্বশেষ আপডেট:** ১১ নভেম্বর ২০২৬ — Playwright ইনস্টল সম্পন্ন হয়েছে।

### ✅ সম্পন্ন (আমার দিক থেকে)

| #   | কাজ                                                | অবস্থা                        |
| --- | -------------------------------------------------- | ----------------------------- |
| ১   | Playwright 1.65.0 ইনস্টল                           | ✅ `PLAYWRIGHT_OK`            |
| ২   | Chromium 1254 + Headless Shell ডাউনলোড             | ✅ `PLAYWRIGHT_FULLY_WORKING` |
| ৩   | `requirements_web.txt`-এ Playwright যোগ            | ✅                            |
| ৪   | `app_files/google_labs_login.py` লগইন হেল্পার তৈরি | ✅                            |
| ৫   | `google_labs_login.bat` ডাবল-ক্লিক লঞ্চার তৈরি     | ✅                            |

### ❌ বাকি (আপনার দিক থেকে)

| #   | কাজ                                 | কেন                                                                                                   |
| --- | ----------------------------------- | ----------------------------------------------------------------------------------------------------- |
| ১   | **Google লগইন**                     | সেশন মেয়াদোত্তীর্ণ — যাচাই করা হয়েছে, `labs.google` থেকে `flow.google.com/about`-এ রিডাইরেক্ট হচ্ছে |
| ২   | **Settings-এ Google Labs নির্বাচন** | `thumbnail_method` এখনো `avatar_canvas`                                                               |

### ⚠️ সীমাবদ্ধতা: শুধু ল্যান্ডস্কেপ (16:9) — Shorts (9:16) নয়

`google_labs` পদ্ধতি **শুধুমাত্র 1280×720 ল্যান্ডস্কেপ** থাম্বনেইলের জন্য কাজ করে। Shorts মোডে 1080×1920 থাম্বনেইল এখনো `thumbnail_generator.py`-এর নিজস্ব জেনারেটর দিয়েই তৈরি হবে।

---

## ৩. আপনার দিক থেকে যা করতে হবে (ধাপে ধাপে)

### ধাপ ১ — Google অ্যাকাউন্টে লগইন করুন (একবারই)

**সবচেয়ে সহজ উপায়:** প্রজেক্ট ফোল্ডারে `google_labs_login.bat` ফাইলটি **ডাবল-ক্লিক** করুন।

অথবা টার্মিনাল থেকে:

```bat
cd "F:\Amazon Tools\Amz_Tube_Pro_v6.7_Customize"
.\python-3.13.11-embed\python.exe app_files\google_labs_login.py
```

একটি Chrome উইন্ডো খুলবে। সেখানে:

1. আপনার **Google Pro অ্যাকাউন্ট** দিয়ে সাইন ইন করুন
2. কোনো consent স্ক্রিন এলে **Allow** দিন
3. Google Labs লোড হওয়া পর্যন্ত অপেক্ষা করুন

স্ক্রিপ্ট নিজেই সেশন যাচাই করে উইন্ডো বন্ধ করবে এবং জানাবে:

```
==============================================================
 RESULT: Session saved successfully!
 Cookies stored in: ...\app_files\playwright_user_data
==============================================================
```

> ⚠️ **সতর্কতা:** লগইনের সময় `app_files/playwright_user_data` ফোল্ডারটি অন্য কোনো Chrome উইন্ডোতে খোলা রাখবেন না।

### ধাপ ২ — Settings-এ Google Labs নির্বাচন করুন

এটি **একবার** করতে হবে। এরপর সেশন `playwright_user_data/` ফোল্ডারে সেভ থাকবে।

**পদ্ধতি A — স্ক্রিপ্ট দিয়ে (সহজ):**

একটি ছোট টেস্ট স্ক্রিপ্ট তৈরি করুন `app_files/_google_login.py`:

**বিকল্প পদ্ধতি — সরাসরি Chrome প্রোফাইল দিয়ে:**

```bat
"C:\Program Files\Google\Chrome\Application\chrome.exe" ^
  --user-data-dir="F:\Amazon Tools\Amz_Tube_Pro_v6.7_Customize\app_files\playwright_user_data" ^
  https://labs.google/fx/tools/flow
```

লগইন করে উইন্ডো বন্ধ করুন।

> ⚠️ **সতর্কতা:** এই প্রোফাইল ফোল্ডারটি একই সাথে অন্য কোনো Chrome উইন্ডোতে খোলা রাখবেন না — Playwright লঞ্চ করতে পারবে না।

### ধাপ ২ — Settings-এ Google Labs নির্বাচন করুন

1. `http://127.0.0.1:7503/settings` খুলুন
2. **Thumbnail Studio** ট্যাবে যান
3. **YouTube Thumbnail Method** ড্রপডাউনে **"Google Labs AI Generator (Playwright Browser)"** বেছে নিন
4. **Save Changes** ক্লিক করুন

### ধাপ ৩ — একটি টেস্ট ভিডিও তৈরি করুন

Creator পেজে একটি কীওয়ার্ড + ASIN দিন এবং **Start AI Video Creation** চাপুন।

লগে দেখবেন:

```
[THUMBNAIL] Using Google Labs Playwright AI generator method...
[GOOGLE LABS THUMB] Extracted Title for Prompt: 'TOP 5 BEST TEA CUP SET'
[GOOGLE LABS THUMB] Launching Playwright Chromium persistent context...
[GOOGLE LABS THUMB] Session active! User is authenticated on Google Labs.
[GOOGLE LABS THUMB] Inserting complete prompt into Google Labs FX as a single message...
[GOOGLE LABS THUMB] Submitted prompt! Polling generation progress (up to 90s)...
[GOOGLE LABS THUMB] Image generation complete! (1 rendered image card(s) detected in 42s)
[GOOGLE LABS THUMB] Successfully downloaded 1K thumbnail to files_created\...\Tea_Cup_Set.jpg
```

---

## ৪. থাম্বনেইল কি র‍্যান্ডম হবে?

**হ্যাঁ, প্রতিবার আলাদা হবে — কিন্তু সম্পূর্ণ র‍্যান্ডম নয়।**

### যা স্থির থাকবে (ধারাবাহিকতা)

`thumbnail_prompt.txt`-এ কঠোরভাবে বাঁধা দেওয়া আছে:

| দিক                      | স্থির মান                              |
| ------------------------ | -------------------------------------- |
| রেজোলিউশন                | 1920×1080 (16:9)                       |
| লেআউট                    | বাম ৪৫% টাইটেল / ডান ৫৫% প্রোডাক্ট     |
| টেক্সট লাইন              | ঠিক ৩ লাইন                             |
| ফন্ট স্টাইল              | bold condensed premium sans-serif      |
| প্রোডাক্ট সংখ্যা         | ঠিক ১টি                                |
| নিষিদ্ধ উপাদান           | লোগো, ব্যাজ, ওয়াটারমার্ক, তারকা, রিবন |
| ব্যাকগ্রাউন্ড prominence | ২০–৩৫%                                 |
| ভিজ্যুয়াল হায়ারার্কি   | টাইটেল → প্রোডাক্ট → ব্যাকগ্রাউন্ড     |

**অর্থাৎ:** প্রতিটি থাম্বনেইল একই "পরিবার"ভুক্ত দেখাবে — একই ব্র্যান্ডের মতো। দর্শক আপনার চ্যানেলের থাম্বনেইল দেখেই চিনতে পারবে।

### যা প্রতিবার বদলাবে (বৈচিত্র্য)

| দিক                                 | কেন বদলাবে                                                                                                                             |
| ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **ব্যাকগ্রাউন্ড দৃশ্য**             | প্রম্পট বলে "টাইটেল কীওয়ার্ড অনুযায়ী immersive environment" — তাই "Tea Cup Set" হলে চায়ের টেবিল, "Running Shoes" হলে পাহাড়ি ট্রেইল |
| **প্রোডাক্টের ভঙ্গি/অ্যাঙ্গেল**     | AI প্রতিবার নতুন করে আঁকে                                                                                                              |
| **টাইটেলের ৩টি রঙ**                 | প্রম্পটে নির্দিষ্ট রঙ দেওয়া নেই, শুধু "three vibrant colors" — তাই AI বেছে নেয়                                                       |
| **আলোর দিক ও মুড**                  | cinematic lighting প্রতিবার ভিন্নভাবে ব্যাখ্যা হয়                                                                                     |
| **নেতিবাচক স্থান (negative space)** | কম্পোজিশন প্রতিবার সামান্য আলাদা                                                                                                       |

### ধারাবাহিকতা বাড়ানোর উপায়

আপনি চাইলে `thumbnail_prompt.txt` সম্পাদনা করে **আরও কঠোর** করতে পারেন। উদাহরণ:

```
Text:
• Use EXACTLY these three colors, one per line, in this order:
  Line 1: #FFD400 (golden yellow)
  Line 2: #FFFFFF (pure white)
  Line 3: #00E5FF (cyan)
```

এতে প্রতিটি থাম্বনেইলে টাইটেলের রঙ একই থাকবে — ব্র্যান্ড পরিচিতি আরও বাড়বে।

---

## ৫. ডিজাইনের ধারাবাহিকতা — বিস্তারিত

### বর্তমান অবস্থা: "নিয়ন্ত্রিত বৈচিত্র্য"

```
        স্থির (৮০%)                    পরিবর্তনশীল (২০%)
┌──────────────────────────┐   ┌──────────────────────────┐
│ • 16:9 অনুপাত            │   │ • ব্যাকগ্রাউন্ড দৃশ্য     │
│ • বাম-ডান লেআউট          │   │ • প্রোডাক্টের অ্যাঙ্গেল    │
│ • ৩ লাইন টেক্সট          │   │ • টাইটেলের রঙ            │
│ • ১টি প্রোডাক্ট          │   │ • আলোর মুড               │
│ • কোনো ব্যাজ/লোগো নেই    │   │ • নেতিবাচক স্থান          │
│ • ফন্ট স্টাইল            │   │                          │
└──────────────────────────┘   └──────────────────────────┘
```

এটি ইচ্ছাকৃতভাবে এমনভাবে ডিজাইন করা — YouTube-এ **একই রকম কিন্তু একঘেয়ে নয়** এমন থাম্বনেইল সবচেয়ে ভালো CTR দেয়।

### যদি সম্পূর্ণ একই রকম চান

`thumbnail_prompt.txt`-এ যোগ করুন:

```
Consistency Rules:
• Always place the product at the exact same position (right-center, 55% width).
• Always use a dark gradient background with the same vignette.
• Always use the same three title colors: #FFD400, #FFFFFF, #00E5FF.
• Always use the same lighting direction: key light from upper-left.
```

### যদি আরও বৈচিত্র্য চান

প্রম্পট থেকে "Layout" সেকশনের কঠোর নিয়মগুলো শিথিল করুন, অথবা `thumbnail_prompt.txt`-এ একাধিক ভ্যারিয়েন্ট রাখুন এবং স্ক্রিপ্টে র‍্যান্ডমভাবে একটি বেছে নিন।

---

## ৬. আরও কিছু সেটআপ লাগবে কি?

### বাধ্যতামূলক (Must have)

| #   | বিষয়                            | অবস্থা           | কাজ                           |
| --- | -------------------------------- | ---------------- | ----------------------------- |
| ১   | Playwright প্যাকেজ               | ❌ নেই           | `pip install playwright`      |
| ২   | Chromium বাইনারি                 | ❓ অজানা         | `playwright install chromium` |
| ৩   | Google লগইন সেশন                 | ❌ পুরনো         | একবার ম্যানুয়াল লগইন         |
| ৪   | `thumbnail_method = google_labs` | ❌ avatar_canvas | Settings থেকে বদলান           |

### ঐচ্ছিক (Nice to have)

| #   | বিষয়                            | কেন দরকার                              |
| --- | -------------------------------- | -------------------------------------- |
| ৫   | Google AI Pro/Ultra সাবস্ক্রিপশন | Flow-এ বেশি জেনারেশন ও ভালো মডেল       |
| ৬   | ইন্টারনেট সংযোগ                  | প্রতিটি থাম্বনেইলে ~৪০–৯০ সেকেন্ড লাগে |
| ৭   | `thumbnail_prompt.txt` কাস্টমাইজ | ব্র্যান্ড ধারাবাহিকতা বাড়াতে          |

### যা লাগবে না

- ❌ কোনো API key (Google Labs-এ পাবলিক API নেই — ব্রাউজার অটোমেশনই একমাত্র উপায়)
- ❌ আলাদা Google Cloud প্রজেক্ট
- ❌ OAuth client secret
- ❌ বিলিং সেটআপ

---

## ৭. গুরুত্বপূর্ণ সীমাবদ্ধতা ও ঝুঁকি

### ⏱️ সময়

| পদ্ধতি              | প্রতি থাম্বনেইল   |
| ------------------- | ----------------- |
| Avatar Canvas (PIL) | ২–৫ সেকেন্ড       |
| **Google Labs AI**  | **৪০–৯০ সেকেন্ড** |

১০টি ভিডিও বানালে ৭–১৫ মিনিট শুধু থাম্বনেইলে যাবে।

### 🔒 Google-এর শর্তাবলি

Google Labs-এর কোনো অফিসিয়াল API নেই। এই স্ক্রিপ্ট **ব্রাউজার অটোমেশন** ব্যবহার করে, যা:

- Google-এর Terms of Service-এর সাথে সাংঘর্ষিক হতে পারে
- ভবিষ্যতে Google UI পরিবর্তন করলে ভেঙে যেতে পারে
- অ্যাকাউন্টে rate-limit বা সতর্কতা আসতে পারে

**পরামর্শ:** ব্যক্তিগত ব্যবহারে সীমিত রাখুন, খুব দ্রুত পরপর অনেক ভিডিও বানাবেন না।

### 🖥️ হেডলেস মোড

স্ক্রিপ্টে `headless=False` ডিফল্ট। হেডলেস (`True`) করলে:

- ✅ দ্রুত, কোনো উইন্ডো খোলে না
- ❌ লগইন করা যায় না (প্রথমবার)
- ❌ Google bot-detection সহজে ধরে ফেলে

**পরামর্শ:** লগইন হয়ে গেলে `headless=True` চেষ্টা করতে পারেন, কিন্তু সমস্যা হলে `False`-এ ফিরে যান।

### 🎯 ব্যর্থতার সম্ভাবনা

Google Labs-এর UI প্রায়ই বদলায়। স্ক্রিপ্টে ৪ স্তরের fallback আছে, তবুও ব্যর্থ হতে পারে। ব্যর্থ হলে:

1. `debug_google_labs_state.png` ফাইল তৈরি হবে (স্ক্রিনশট)
2. লগে `[WARNING] Google Labs Playwright generation failed` দেখাবে
3. স্বয়ংক্রিয়ভাবে Standard Canvas থাম্বনেইল তৈরি হবে

---

## ৮. দ্রুত শুরু করার চেকলিস্ট

```
[x] ১. pip install playwright                    ← সম্পন্ন
[x] ২. playwright install chromium               ← সম্পন্ন
[x] ৩. import playwright দিয়ে যাচাই              ← সম্পন্ন
[x] ৪. লগইন হেল্পার স্ক্রিপ্ট তৈরি                ← সম্পন্ন
[ ] ৫. google_labs_login.bat চালিয়ে Google-এ লগইন   ← আপনার কাজ
[ ] ৬. Settings → Thumbnail Studio → Google Labs নির্বাচন  ← আপনার কাজ
[ ] ৭. Save Changes
[ ] ৮. একটি টেস্ট ভিডিও তৈরি
[ ] ৯. লগে "[GOOGLE LABS THUMB] Successfully downloaded" দেখুন
[ ] ১০. files_created/<Keyword>/<Keyword>.jpg চেক করুন
```

---

## ৯. সমস্যা সমাধান (Troubleshooting)

| সমস্যা                                            | কারণ                          | সমাধান                                      |
| ------------------------------------------------- | ----------------------------- | ------------------------------------------- |
| `ModuleNotFoundError: playwright`                 | ইনস্টল নেই                    | `pip install playwright`                    |
| `Executable doesn't exist`                        | Chromium ডাউনলোড হয়নি        | `playwright install chromium`               |
| `User is not logged into Google account`          | সেশন নেই/মেয়াদোত্তীর্ণ       | `google_labs_login.bat` চালান               |
| `Prompt input element not found`                  | Google UI বদলেছে              | `debug_google_labs_state.png` দেখুন         |
| `Target page, context or browser has been closed` | প্রোফাইল অন্য Chrome-এ খোলা   | সব Chrome বন্ধ করে আবার চেষ্টা করুন         |
| থাম্বনেইল তৈরি হচ্ছে না, কিন্তু ভিডিও হচ্ছে       | Google Labs ব্যর্থ → fallback | লগে `[WARNING]` খুঁজুন                      |
| প্রতিবার একই থাম্বনেইল                            | প্রম্পট খুব কঠোর              | `thumbnail_prompt.txt`-এ বৈচিত্র্য যোগ করুন |

---

## ১০. ফাইল রেফারেন্স

| ফাইল                                 | ভূমিকা                                |
| ------------------------------------ | ------------------------------------- |
| `app_files/google_labs_thumbnail.py` | মূল অটোমেশন স্ক্রিপ্ট (৫৩০+ লাইন)     |
| `app_files/google_labs_login.py`     | **নতুন** — একবার লগইন করার হেল্পার    |
| `google_labs_login.bat`              | **নতুন** — ডাবল-ক্লিক লঞ্চার          |
| `app_files/thumbnail_prompt.txt`     | AI প্রম্পট টেমপ্লেট (সম্পাদনাযোগ্য)   |
| `app_files/playwright_user_data/`    | Google লগইন সেশন (স্বয়ংক্রিয় তৈরি)  |
| `app_files/amazon_video_maker.py`    | পাইপলাইন সংযোগ (লাইন ~2767)           |
| `web_app/settings.json`              | `thumbnail_method`, `thumb_text_mode` |
| `web_app/templates/settings.html`    | ড্রপডাউন UI + লাইভ প্রিভিউ            |
| `web_app/requirements_web.txt`       | Playwright যোগ করা হয়েছে             |

---

## সারসংক্ষেপ

**সেটআপ ৮০% সম্পন্ন।** Playwright ও Chromium ইনস্টল হয়ে গেছে এবং যাচাই করা হয়েছে।

### আপনার হাতে মাত্র ২টি কাজ

1. **`google_labs_login.bat` ডাবল-ক্লিক করে Google-এ লগইন** (একবারই)
2. **Settings → Thumbnail Studio → Google Labs নির্বাচন → Save**

এরপর প্রতিটি ভিডিওর জন্য AI একটি ইউনিক কিন্তু ব্র্যান্ড-সামঞ্জস্যপূর্ণ থাম্বনেইল তৈরি করবে — প্রায় ৪০–৯০ সেকেন্ডে।

**ডিজাইন:** ৮০% স্থির (লেআউট, ফন্ট, ৩-লাইন টেক্সট, ১টি প্রোডাক্ট) + ২০% পরিবর্তনশীল (ব্যাকগ্রাউন্ড, রঙ, আলো) = চেনা যায় কিন্তু একঘেয়ে নয়।

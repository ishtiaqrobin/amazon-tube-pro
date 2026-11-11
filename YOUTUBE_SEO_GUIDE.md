# YouTube SEO অপ্টিমাইজেশন গাইড — Amazon Affiliate ভিডিওর জন্য

> **উদ্দেশ্য:** অর্গানিক ভিউয়ার পাওয়া ও YouTube সার্চে র‍্যাংক করা
> **ফাইল:** `YOUTUBE_SEO_GUIDE.md`
> **বর্তমান সিস্টেম:** DeepSeek / River AI (কাস্টম প্রোভাইডার)

---

## ১. আপনার বর্তমান সমস্যা — বিশ্লেষণ

### ১.১ টাইটেল প্যাটার্ন

```
Top 2 Best Panoramic Rear View Mirror 2026 | Wide-Angle Rearview Mirror
Top 5 Best Wearable Cameras 2026 | Body Cameras
Top 3 Best Air Fryers 2026 | Kitchen Appliances
```

**সমস্যা:**

| সমস্যা                     | ব্যাখ্যা                                                                   |
| -------------------------- | -------------------------------------------------------------------------- |
| 🔴 **সব একই প্যাটার্ন**    | "Top N Best ... 2026 \| ..." — YouTube এটাকে **template spam** হিসেবে দেখে |
| 🔴 **প্রথম ৩-৪ শব্দ নষ্ট** | "Top 5 Best" — কেউ এটা সার্চ করে না। মূল কীওয়ার্ড পিছিয়ে যায়            |
| 🟡 **Year সব ভিডিওতে**     | ২০২৭ সালে সব ভিডিও পুরোনো দেখাবে                                           |
| 🟡 **Alt keyword দুর্বল**  | AI শুধু "catchy keyword" দেয়, সার্চ ভলিউম দেখে না                         |

**গুরুত্বপূর্ণ:** YouTube সার্চে **প্রথম ৫০-৬০ অক্ষর** সবচেয়ে বেশি ওজন পায়। আপনার ক্ষেত্রে ওই জায়গাটা "Top 5 Best" দিয়ে নষ্ট হচ্ছে।

### ১.২ ডেসক্রিপশন

বর্তমানে ১৫০ শব্দের AI প্যারাগ্রাফ। সমস্যা:

- প্রথম ১৫০ অক্ষর (যা সার্চে দেখায়) অপ্টিমাইজ করা নয়
- কীওয়ার্ড স্বাভাবিকভাবে বসানো নয়
- Chapter/timestamp-এ কীওয়ার্ড নেই

### ১.৩ ট্যাগ

১৫টি ট্যাগ, কিন্তু:

- YouTube **ট্যাগকে খুব কম ওজন দেয়** (২০১৫ সালের পর থেকে)
- শুধু বানান ভুল ও প্রতিশব্দ ধরার জন্য কাজে লাগে
- ৫০০ অক্ষরের সীমা — অপচয় হচ্ছে

---

## ২. টাইটেল অপ্টিমাইজেশন — সবচেয়ে গুরুত্বপূর্ণ

### ২.১ নতুন ফর্মুলা

```
[মূল কীওয়ার্ড] + [সংখ্যা/বছর] + [ইমোশন/সুবিধা] + [ব্র্যান্ড/বিকল্প]
```

**নিয়ম:**

1. **প্রথম ৩ শব্দে মূল কীওয়ার্ড** — এটাই সবচেয়ে বড় পরিবর্তন
2. "Top N Best" সরিয়ে শুধু **সংখ্যা** রাখুন
3. প্রতিটি ভিডিওতে **ভিন্ন প্যাটার্ন** — ৫-৬টি টেমপ্লেট ঘুরিয়ে ব্যবহার করুন

### ২.২ ৬টি টাইটেল টেমপ্লেট (র‍্যান্ডম)

| #   | টেমপ্লেট                                      | উদাহরণ                                             |
| --- | --------------------------------------------- | -------------------------------------------------- |
| 1   | `{Keyword} — {N} Best Picks for {Year}`       | Panoramic Rear View Mirror — 2 Best Picks for 2026 |
| 2   | `{N} {Keyword} That Actually Work ({Year})`   | 2 Panoramic Rear View Mirrors That Actually Work   |
| 3   | `Best {Keyword} {Year}: {N} Tested & Ranked`  | Best Panoramic Rear View Mirror 2026: 2 Tested     |
| 4   | `{Keyword} Review: Top {N} Compared`          | Panoramic Rear View Mirror Review: Top 2 Compared  |
| 5   | `Don't Buy {Keyword} Until You See These {N}` | Don't Buy a Rear View Mirror Until You See These 2 |
| 6   | `{N} {Keyword} Worth Your Money in {Year}`    | 2 Panoramic Mirrors Worth Your Money in 2026       |

> 💡 **কেন কাজ করে:** প্রতিটি টাইটেল আলাদা শুরু হয়, তাই একই চ্যানেলের ভিডিওগুলো একে অপরের সাথে প্রতিযোগিতা করে না।

### ২.৩ AI প্রম্পট (উন্নত)

```
You are a YouTube SEO expert. Generate 5 title options for a video about "{keyword}".

Rules:
- The main keyword MUST appear within the first 3 words
- Length: 50-65 characters (YouTube truncates at ~70)
- Include the number {N} naturally
- Each title must use a DIFFERENT structure (question, number, benefit, warning, comparison)
- No clickbait lies, no ALL CAPS except 1-2 words max
- American English only
- Do NOT start any title with "Top"

Output: one title per line, no numbering, no quotes.
```

**তারপর:** ৫টি থেকে **সবচেয়ে ছোট ও কীওয়ার্ড-প্রথম** টাইটেলটি বেছে নিন (কোডে অটো করা যাবে)।

### ২.৪ কীওয়ার্ড গবেষণা (AI দিয়ে)

```
List 10 real search queries people type on YouTube for "{keyword}".
Focus on long-tail queries with buying intent (best, review, vs, worth it, under $X).
Output only the queries, one per line.
```

**ফলাফল ব্যবহার:** সবচেয়ে বেশি "buying intent" থাকা কুয়েরিটি টাইটেলে, বাকিগুলো ট্যাগে।

---

## ৩. ডেসক্রিপশন অপ্টিমাইজেশন

### ৩.১ কাঠামো (গুরুত্বের ক্রমে)

```
[লাইন ১-২: ১৫০ অক্ষরের হুক — কীওয়ার্ড সহ]     ← সার্চে দেখা যায়
[লাইন ৩-৫: কী শিখবেন — বুলেট]                  ← engagement
[অ্যাফিলিয়েট লিংক]
[Chapters/Timestamps — কীওয়ার্ড সহ]
[বিস্তারিত বর্ণনা ২০০-৩০০ শব্দ]
[Related Videos]
[Keywords]
[Hashtags]
[Disclaimer]
```

### ৩.২ প্রথম ১৫০ অক্ষর — সবচেয়ে গুরুত্বপূর্ণ

**খারাপ:**

```
The Panoramic Rear View Mirror is a top-tier choice designed to deliver outstanding performance...
```

**ভালো:**

```
Looking for the best panoramic rear view mirror? We compared 2 top-rated clip-on mirrors for blind spots, wide-angle clarity, and fit — here's which one wins in 2026.
```

**পার্থক্য:** কীওয়ার্ড প্রথম বাক্যেই, সাথে সার্চ কুয়েরি ("best panoramic rear view mirror") হুবহু ব্যবহৃত।

### ৩.৩ AI প্রম্পট

```
Write a YouTube description for a video about "{keyword}" featuring these products:
{product_list}

Structure:
1. First 150 characters: a hook that naturally contains the exact phrase "{keyword}" and the word "best". This is what shows in search results.
2. Then 3 bullet points (•) summarizing what viewers will learn.
3. Then a 200-word paragraph covering the products, key features, and who each is for.
4. Use "{keyword}" naturally 3-4 times total — no keyword stuffing.
5. American English, no markdown, no links, no hashtags.

Output only the description text.
```

### ৩.৪ Chapters (Timestamps) — SEO-তে বড় ভূমিকা

বর্তমানে: `0:00 Intro`, `1:44 Outro` — এগুলো কোনো কীওয়ার্ড দেয় না।

**উন্নত:**

```
0:00 Intro — Best Panoramic Rear View Mirror 2026
0:15 JOYTUTUS 12-Inch Mirror Review
1:10 Universal Convex Mirror Review
1:44 Which Panoramic Mirror Should You Buy?
```

**নিয়ম:**

- প্রথম chapter অবশ্যই `0:00` হতে হবে
- কমপক্ষে ৩টি chapter
- প্রতিটিতে কীওয়ার্ড বা প্রোডাক্টের নাম
- প্রতিটি কমপক্ষে ১০ সেকেন্ড

> 💡 YouTube এই chapter-গুলো **আলাদা সার্চ রেজাল্টে** দেখায় — বিনামূল্যে অতিরিক্ত ট্রাফিক।

---

## ৪. ট্যাগ ও হ্যাশট্যাগ

### ৪.১ ট্যাগ — বাস্তবতা

YouTube ট্যাগের ওজন **খুব কম**। তবে কাজে লাগে:

- বানান ভুল ধরতে (`rearview` vs `rear view`)
- প্রতিশব্দ (`mirror`, `rearview mirror`, `car mirror`)

**সেরা অনুশীলন:**

- ১০-১৫টি ট্যাগই যথেষ্ট (৫০০ অক্ষরের পুরোটা ভরার দরকার নেই)
- প্রথম ট্যাগ = **হুবহু মূল কীওয়ার্ড**
- বাকিগুলো: long-tail + প্রতিশব্দ + ব্র্যান্ড

**AI প্রম্পট:**

```
Generate 12 YouTube tags for "{keyword}".
Include: the exact keyword, 3 close variants, 3 long-tail phrases, 2 brand names from the product list, 3 broad category terms.
Comma-separated, lowercase, no hashtags, no quotes.
```

### ৪.২ হ্যাশট্যাগ — সীমা

**গুরুত্বপূর্ণ:** YouTube **প্রথম ৩টি হ্যাশট্যাগ** টাইটেলের উপরে দেখায়। ১৫টির বেশি দিলে YouTube **সবগুলো উপেক্ষা করে**।

**সেরা অনুশীলন:**

- ঠিক **৩-৫টি** হ্যাশট্যাগ
- প্রথমটি = মূল কীওয়ার্ড (`#PanoramicRearViewMirror`)
- বাকিগুলো = ব্রড ক্যাটাগরি (`#CarAccessories`, `#AmazonFinds`)

---

## ৫. থাম্বনেইল — CTR-এর মূল চাবিকাঠি

YouTube-এ র‍্যাংকিংয়ে **CTR (Click-Through Rate)** সবচেয়ে বড় সিগন্যাল।

| বিষয়     | সুপারিশ                              |
| --------- | ------------------------------------ |
| টেক্সট    | সর্বোচ্চ **৩-৪ শব্দ**                |
| ফন্ট      | বড়, মোটা, মোবাইলে পড়া যায়         |
| মুখ       | মানুষের মুখ থাকলে CTR ~৩০% বেশি      |
| রঙ        | উচ্চ কনট্রাস্ট (হলুদ/সাদা কালোর উপর) |
| প্রোডাক্ট | স্পষ্ট দেখা যায়                     |

> আপনার সিস্টেমে ইতিমধ্যে `avatar_canvas` ও `brush_badge` মেথড আছে — এগুলো ঠিক পথে।

---

## ৬. ভিডিও কনটেন্ট — র‍্যাংকিংয়ের আসল চালিকাশক্তি

### ৬.১ Watch Time সবচেয়ে গুরুত্বপূর্ণ

YouTube র‍্যাংকিংয়ে **watch time** ও **retention** সবচেয়ে বড় ওজন।

| মেট্রিক                   | লক্ষ্য |
| ------------------------- | ------ |
| Average View Duration     | >৫০%   |
| Average Percentage Viewed | >৪০%   |
| Click-Through Rate        | >৪-৬%  |

### ৬.২ প্রথম ১৫ সেকেন্ড

- সরাসরি মূল বিষয়ে আসুন — "Welcome to my channel" নয়
- প্রোডাক্ট দেখান, কী পাবেন বলুন
- **Hook:** "These 2 mirrors eliminated my blind spot — here's why."

### ৬.৩ ভিডিওর দৈর্ঘ্য

| ধরন             | আদর্শ দৈর্ঘ্য |
| --------------- | ------------- |
| Product roundup | ৫-৮ মিনিট     |
| Single review   | ৪-৬ মিনিট     |
| Shorts          | ৩০-৬০ সেকেন্ড |

---

## ৭. উন্নত কৌশল

### ৭.১ Playlist তৈরি করুন

প্রতিটি নিশের জন্য playlist:

- `Best Car Accessories 2026`
- `Kitchen Gadgets Reviewed`

**কেন:** Playlist একসাথে অনেক ভিডিও দেখায় → watch time বাড়ে → র‍্যাংকিং বাড়ে।

### ৭.২ End Screen ও Cards

- শেষ ২০ সেকেন্ডে **২টি ভিডিও** সাজেস্ট করুন
- মাঝে **Card** দিয়ে সম্পর্কিত ভিডিও লিংক

### ৭.৩ Community Tab

প্রতি সপ্তাহে একটি পোস্ট — engagement বাড়ায়।

### ৭.৪ আপলোডের সময়

আপনার অডিয়েন্স কখন দেখে তা YouTube Analytics-এ দেখুন। সাধারণত:

- **সকাল ৯-১১টা** বা **সন্ধ্যা ৬-৮টা** (US time)

### ৭.৫ ধারাবাহিকতা

- সপ্তাহে **২-৩টি** ভিডিও (প্রতি চ্যানেলে)
- একই সময়ে আপলোড
- হঠাৎ ১০টি একসাথে নয়

---

## ৮. প্রস্তাবিত কোড পরিবর্তন

### ৮.১ টাইটেল — ৬টি টেমপ্লেট

```python
TITLE_TEMPLATES = [
    "{kw} — {n} Best Picks for {year}",
    "{n} {kw} That Actually Work ({year})",
    "Best {kw} {year}: {n} Tested & Ranked",
    "{kw} Review: Top {n} Compared",
    "Don't Buy {kw} Until You See These {n}",
    "{n} {kw} Worth Your Money in {year}",
]
# seed = hash(keyword) → একই কীওয়ার্ডে একই টাইটেল
```

### ৮.২ ডেসক্রিপশন — প্রথম ১৫০ অক্ষর আলাদা প্রম্পট

```python
hook_prompt = (
    f"Write ONE sentence (max 150 characters) for a YouTube description "
    f"about '{keyword}'. It must contain the exact phrase '{keyword}' and "
    f"the word 'best'. Make it a compelling hook. American English only."
)
```

### ৮.৩ Chapters — প্রোডাক্ট নাম সহ

```python
# বর্তমান: "0:00 Intro"
# উন্নত:  "0:00 Intro — Best {keyword} {year}"
```

### ৮.৪ হ্যাশট্যাগ — ৩-৫টিতে সীমিত

```python
hashtags = hashtags.split()[:5]   # YouTube ১৫টির বেশি উপেক্ষা করে
```

---

## ৯. চেকলিস্ট

প্রতিটি ভিডিওর জন্য:

- [ ] টাইটেলের প্রথম ৩ শব্দে মূল কীওয়ার্ড
- [ ] টাইটেল ৫০-৬৫ অক্ষর
- [ ] টাইটেল প্যাটার্ন আগের ভিডিওর থেকে আলাদা
- [ ] ডেসক্রিপশনের প্রথম ১৫০ অক্ষরে কীওয়ার্ড
- [ ] কমপক্ষে ৩টি chapter, কীওয়ার্ড সহ
- [ ] ১০-১৫টি ট্যাগ, প্রথমটি হুবহু কীওয়ার্ড
- [ ] ৩-৫টি হ্যাশট্যাগ
- [ ] থাম্বনেইলে সর্বোচ্চ ৪ শব্দ
- [ ] Playlist-এ যোগ করা
- [ ] End screen সেট করা

---

## ১০. যা করবেন না

| ❌ করবেন না                     | কারণ                          |
| ------------------------------- | ----------------------------- |
| সব ভিডিওতে একই টাইটেল প্যাটার্ন | Template spam সিগন্যাল        |
| একই ডেসক্রিপশন কপি              | Duplicate content             |
| ১৫+ হ্যাশট্যাগ                  | YouTube সব উপেক্ষা করে        |
| কীওয়ার্ড ঠেসে দেওয়া           | Spam সিগন্যাল                 |
| ক্লিকবেইট মিথ্যা প্রতিশ্রুতি    | Retention কমে, র‍্যাংকিং পড়ে |
| একই ভিডিও দুই চ্যানেলে          | Duplicate content penalty     |
| হঠাৎ ১০+ ভিডিও একদিনে           | Spam সন্দেহ                   |

---

## ১১. সংক্ষিপ্ত সারমর্ম

**সবচেয়ে বড় ৩টি পরিবর্তন:**

1. **টাইটেল:** "Top N Best" সরান → মূল কীওয়ার্ড প্রথমে রাখুন → ৬টি টেমপ্লেট ঘুরিয়ে ব্যবহার করুন
2. **ডেসক্রিপশন:** প্রথম ১৫০ অক্ষরে কীওয়ার্ড সহ হুক লিখুন (আলাদা AI প্রম্পট)
3. **Chapters:** প্রোডাক্টের নাম ও কীওয়ার্ড সহ timestamps

**মনে রাখবেন:** টাইটেল ও ডেসক্রিপশন শুধু **CTR** বাড়ায়। আসল র‍্যাংকিং আসে **watch time** ও **retention** থেকে। ভালো কনটেন্ট ছাড়া কোনো SEO কাজ করবে না।

**পরবর্তী ধাপ:** উপরের কোড পরিবর্তনগুলো বাস্তবায়ন করতে চাইলে জানান — আমি `metadata_generator.py`-এ যোগ করে দেব।

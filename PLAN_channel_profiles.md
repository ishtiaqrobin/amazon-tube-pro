# চ্যানেল প্রোফাইল সিস্টেম — পরামর্শ ও বাস্তবায়ন পরিকল্পনা

> **স্ট্যাটাস:** পরামর্শমূলক (এখনো কোনো কোড পরিবর্তন করা হয়নি)
> **ফাইল:** `PLAN_channel_profiles.md`

---

## ১. আপনার ধারণা — আমার মতামত

**আপনার ধারণা সঠিক এবং এটাই সেরা পদ্ধতি।** 👍

আপনি যা প্রস্তাব করেছেন:

- **হোম পেজে** সুইচ → ভিডিও তৈরির আগে প্রোফাইল বেছে নেওয়া
- **Settings-এ** বিস্তারিত কনফিগ

এটাই **industry standard** পদ্ধতি। কারণ:

| কারণ                               | ব্যাখ্যা                                          |
| ---------------------------------- | ------------------------------------------------- |
| ✅ **একবার কনফিগ, বারবার ব্যবহার** | প্রতিবার ট্যাগ/লোগো টাইপ করতে হবে না              |
| ✅ **ভুলের সম্ভাবনা কম**           | ভুল চ্যানেলের ট্যাগ দিয়ে ভিডিও বানানোর ঝুঁকি নেই |
| ✅ **দ্রুত**                       | শুধু একটি ড্রপডাউন বেছে নিলেই হবে                 |
| ✅ **স্কেলযোগ্য**                  | ভবিষ্যতে ৩য়, ৪র্থ চ্যানেল যোগ করা সহজ            |

**তবে একটি গুরুত্বপূর্ণ সংযোজন আমার আছে** — নিচে দেখুন।

---

## ২. বর্তমান অবস্থা (কোড পরীক্ষা করে)

### ২.১ যা এখন আছে

| উপাদান            | বর্তমান মান                 | কোথায়                     |
| ----------------- | --------------------------- | -------------------------- |
| `partner_tag`     | `smartpicks36-20`           | settings.json              |
| `channel_url`     | `@SmartPicks36`             | settings.json              |
| `youtube_api_key` | `AIzaSy...`                 | settings.json              |
| `logo_text`       | `Smart Picks`               | settings.json              |
| Intro clip        | `intro_clip.mp4` (হার্ডকোড) | amazon_video_maker.py:2963 |

### ২.২ সমস্যা

```python
# amazon_video_maker.py — লাইন 2963
intro_clip_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "intro_clip.mp4")
```

**Intro clip-এর নাম হার্ডকোড করা** — তাই `neat_habitat_intro.mp4` কখনো ব্যবহার হয় না।

### ২.৩ আপনার ফাইল

```
app_files/intro_clip.mp4              ← Smart Picks
app_files/neat_habitat_intro.mp4      ← Neat Habitat
```

দুটোই আছে, কিন্তু দ্বিতীয়টি ব্যবহার হচ্ছে না।

---

## ৩. প্রস্তাবিত সমাধান — Channel Profiles

### ৩.১ ধারণা

প্রতিটি YouTube চ্যানেলের জন্য একটি **প্রোফাইল** থাকবে। প্রোফাইলে থাকবে:

```json
{
  "id": "smart_picks",
  "name": "Smart Picks",
  "partner_tag": "smartpicks36-20",
  "channel_url": "https://www.youtube.com/@SmartPicks36",
  "youtube_api_key": "AIzaSy...",
  "logo_text": "Smart Picks",
  "intro_clip": "intro_clip.mp4",
  "website_url": "https://kitchenexpertpro.com/",
  "channel_index": 1
}
```

### ৩.২ হোম পেজে সুইচ

```
┌─────────────────────────────────────────────┐
│  Creating for:  [ Smart Picks        ▼ ]    │
│                 ├─ Smart Picks              │
│                 └─ Neat Habitat             │
└─────────────────────────────────────────────┘
```

**নির্বাচিত প্রোফাইল অনুযায়ী স্বয়ংক্রিয়ভাবে:**

- Intro clip বদলাবে
- Partner tag লিংকে বসবে
- Logo text ভিডিওতে দেখাবে
- Channel URL related videos-এ ব্যবহার হবে

### ৩.৩ Settings-এ ম্যানেজমেন্ট

```
┌──────────────────────────────────────────────┐
│  Channel Profiles                            │
├──────────────────────────────────────────────┤
│  ● Smart Picks          [Edit] [Delete]      │
│    smartpicks36-20 · intro_clip.mp4          │
│                                              │
│  ● Neat Habitat         [Edit] [Delete]      │
│    neathabitat-20 · neat_habitat_intro.mp4   │
│                                              │
│  [+ Add Profile]                             │
└──────────────────────────────────────────────┘
```

---

## ৪. আমার সংযোজন — যা আপনার প্রস্তাবে নেই

### ৪.১ 🔴 সবচেয়ে গুরুত্বপূর্ণ: চ্যানেলের সাথে লিংক

আপনার প্রস্তাবে প্রোফাইল আলাদা, আর YouTube চ্যানেল আলাদা। **এগুলো লিংক করা দরকার।**

**কেন:** আপনি যদি "Neat Habitat" প্রোফাইল বেছে নিয়ে ভিডিও বানান, তারপর Studio-তে ভুল করে "Smart Picks" চ্যানেল সিলেক্ট করে আপলোড দেন — তাহলে Neat Habitat-এর ট্যাগ ও লোগো সহ ভিডিও Smart Picks-এ চলে যাবে।

**সমাধান:** প্রোফাইলে `channel_index` রাখুন। আপলোডের সময় যাচাই করুন:

```
⚠️ Profile "Neat Habitat" is selected, but you are uploading to "Smart Picks".
   Continue anyway?
```

### ৪.২ প্রোফাইল-ভিত্তিক আউটপুট ফোল্ডার

বর্তমানে সব ভিডিও `files_created/<keyword>/` এ যায়। প্রোফাইল আলাদা করলে:

```
files_created/
  smart_picks/
    Tea_Cup_Set/
  neat_habitat/
    Tea_Cup_Set/
```

**সুবিধা:** একই কীওয়ার্ড দুই চ্যানেলের জন্য আলাদাভাবে বানানো যাবে, একটার উপর আরেকটা লিখবে না।

> ⚠️ **সতর্কতা:** এটা পুরোনো ফোল্ডার স্ট্রাকচার ভাঙবে। তাই **ঐচ্ছিক** রাখা ভালো — ডিফল্টে বন্ধ।

### ৪.৩ প্রোফাইল কপি

একটি প্রোফাইল থেকে কপি করে নতুন বানানো — বেশিরভাগ সেটিংস একই থাকে, শুধু কয়েকটা বদলাতে হয়।

### ৪.৪ প্রোফাইল-ভিত্তিক রঙ

Logo-র রঙ, intro title color ইত্যাদি চ্যানেল অনুযায়ী আলাদা হতে পারে। তবে এটা **ফেজ ২**-এ রাখা ভালো — প্রথমে মূল কাজটা হোক।

---

## ৫. বাস্তবায়ন পরিকল্পনা

### ফেজ ১ — কোর (সবচেয়ে জরুরি)

**Settings:**

- [ ] `channel_profiles` অ্যারে settings.json-এ
- [ ] Settings পেজে "Channel Profiles" কার্ড (add/edit/delete)
- [ ] প্রতিটি প্রোফাইলে: name, partner_tag, channel_url, youtube_api_key, logo_text, intro_clip, website_url, channel_index

**হোম পেজ:**

- [ ] "Creating for: [dropdown]" — প্রোফাইল বেছে নেওয়া
- [ ] নির্বাচন localStorage-এ সংরক্ষণ (পরেরবার মনে থাকবে)

**পাইপলাইন:**

- [ ] `--profile <id>` CLI আর্গুমেন্ট
- [ ] প্রোফাইল লোড করে PARTNER_TAG, LOGO_TEXT, CHANNEL_URL ওভাররাইড
- [ ] **Intro clip ডাইনামিক** — হার্ডকোড বাদ

### ফেজ ২ — নিরাপত্তা

- [ ] আপলোডে প্রোফাইল ↔ চ্যানেল মিলিয়ে দেখা
- [ ] অসামঞ্জস্য হলে সতর্কবার্তা

### ফেজ ৩ — ঐচ্ছিক

- [ ] প্রোফাইল-ভিত্তিক আউটপুট ফোল্ডার
- [ ] প্রোফাইল কপি
- [ ] প্রোফাইল-ভিত্তিক রঙ

---

## ৬. ডেটা স্ট্রাকচার

```json
{
  "channel_profiles": [
    {
      "id": "smart_picks",
      "name": "Smart Picks",
      "partner_tag": "smartpicks36-20",
      "channel_url": "https://www.youtube.com/@SmartPicks36",
      "youtube_api_key": "AIzaSy...",
      "logo_text": "Smart Picks",
      "intro_clip": "intro_clip.mp4",
      "website_url": "https://kitchenexpertpro.com/",
      "channel_index": 0,
      "enabled": true
    },
    {
      "id": "neat_habitat",
      "name": "Neat Habitat",
      "partner_tag": "neathabitat-20",
      "channel_url": "https://www.youtube.com/@NeatHabitat",
      "youtube_api_key": "",
      "logo_text": "Neat Habitat",
      "intro_clip": "neat_habitat_intro.mp4",
      "website_url": "",
      "channel_index": 1,
      "enabled": true
    }
  ],
  "active_profile": "smart_picks"
}
```

---

## ৭. পাইপলাইনে কীভাবে কাজ করবে

```
হোম পেজ: প্রোফাইল = "Neat Habitat"
    ↓
POST /generate  { profile: "neat_habitat" }
    ↓
subprocess: amazon_video_maker.py --profile neat_habitat
    ↓
load_settings() → প্রোফাইল লোড
    ↓
PARTNER_TAG = "neathabitat-20"
LOGO_TEXT = "Neat Habitat"
CHANNEL_URL = "@NeatHabitat"
INTRO_CLIP = "neat_habitat_intro.mp4"
    ↓
ভিডিও তৈরি (সঠিক লোগো, সঠিক intro, সঠিক লিংক)
```

---

## ৮. ঝুঁকি ও প্রতিকার

| ঝুঁকি                       | প্রতিকার                                                    |
| --------------------------- | ----------------------------------------------------------- |
| পুরোনো settings ভেঙে যাওয়া | প্রোফাইল না থাকলে বর্তমান মান ব্যবহার (backward compatible) |
| ভুল প্রোফাইলে ভিডিও         | ফেজ ২-এ চ্যানেল যাচাই                                       |
| Intro clip ফাইল না পাওয়া   | ফাইল না থাকলে clip বাদ, সতর্কবার্তা                         |
| একই কীওয়ার্ড দুই প্রোফাইলে | ফেজ ৩-এ আলাদা ফোল্ডার (ঐচ্ছিক)                              |

---

## ৯. সংক্ষিপ্ত সারমর্ম

**আপনার ধারণা সঠিক** — হোম পেজে সুইচ, Settings-এ কনফিগ। এটাই সেরা পদ্ধতি।

**আমার ২টি সংযোজন:**

1. **প্রোফাইল ↔ চ্যানেল লিংক** — ভুল চ্যানেলে আপলোড প্রতিরোধ (সবচেয়ে জরুরি)
2. **Intro clip ডাইনামিক করা** — এখন হার্ডকোড, তাই `neat_habitat_intro.mp4` ব্যবহার হচ্ছে না

**অনুমোদন পেলে ফেজ ১ দিয়ে শুরু করব।**

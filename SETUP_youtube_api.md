# YouTube API সেটআপ গাইড — একাধিক চ্যানেলের জন্য

> **উদ্দেশ্য:** প্রতিটি YouTube চ্যানেলের জন্য আলাদা Google Cloud প্রজেক্ট তৈরি করে আলাদা API কোটা পাওয়া।
> **সময়:** প্রতি চ্যানেলে ~১৫-২০ মিনিট
> **ফাইল:** `SETUP_youtube_api.md`

---

## ০. কেন আলাদা প্রজেক্ট দরকার

| বিষয়        | একই প্রজেক্টে ৪ চ্যানেল | আলাদা প্রজেক্টে ৪ চ্যানেল |
| ------------ | ----------------------- | ------------------------- |
| দৈনিক কোটা   | ১০,০০০ (শেয়ার)         | ১০,০০০ × ৪ = ৪০,০০০       |
| দৈনিক আপলোড  | ~৬টি (মোট)              | ~৬টি × ৪ = ~২৪টি          |
| কোটা শেষ হলে | সব চ্যানেল বন্ধ         | শুধু একটি বন্ধ            |

**একটি ভিডিও আপলোড = ~১,৬০০ ইউনিট** (upload + thumbnail + playlist)

> ⚠️ **গুরুত্বপূর্ণ:** একই Google অ্যাকাউন্টে একাধিক প্রজেক্ট তৈরি করা সম্পূর্ণ বৈধ। প্রতিটি প্রজেক্টের নিজস্ব কোটা।

---

## ১. প্রস্তুতি

### ১.১ যা যা লাগবে

- [ ] একটি Google অ্যাকাউন্ট (যেটি দিয়ে সব চ্যানেল ম্যানেজ করেন)
- [ ] প্রতিটি YouTube চ্যানেলের অ্যাক্সেস
- [ ] একটি ব্রাউজার (Chrome recommended)

### ১.২ চ্যানেলের সংখ্যা ঠিক করুন

**পরামর্শ:** প্রথমে **২টি** দিয়ে শুরু করুন। প্রতিটির জন্য আলাদা প্রজেক্ট।

আমরা ধরে নিচ্ছি:

- **চ্যানেল A** → প্রজেক্ট `amz-tube-a`
- **চ্যানেল B** → প্রজেক্ট `amz-tube-b`

---

## ২. Google Cloud প্রজেক্ট তৈরি (প্রতি চ্যানেলের জন্য)

### ধাপ ২.১ — প্রজেক্ট তৈরি

1. যান → **https://console.cloud.google.com/**
2. উপরের বারে প্রজেক্ট সিলেক্টরে ক্লিক করুন
3. **"New Project"** ক্লিক করুন
4. **Project name:** `amz-tube-a` (বা আপনার পছন্দ)
5. **Location:** `No organization` (ব্যক্তিগত অ্যাকাউন্টে এটাই থাকে)
6. **Create** ক্লিক করুন
7. ~৩০ সেকেন্ড অপেক্ষা করুন, তারপর প্রজেক্ট সিলেক্ট করুন

> 💡 **টিপ:** প্রজেক্টের নাম মনে রাখুন — পরে `client_secrets_1.json` কোন চ্যানেলের তা বুঝতে কাজে লাগবে।

### ধাপ ২.২ — YouTube Data API v3 চালু করুন

1. বাম মেনু → **APIs & Services** → **Library**
2. সার্চ বক্সে লিখুন: `YouTube Data API v3`
3. ফলাফলে ক্লিক করুন
4. **Enable** বাটনে ক্লিক করুন
5. অপেক্ষা করুন — "API enabled" দেখাবে

> ⚠️ **ভুল করবেন না:** `YouTube Analytics API` বা `YouTube Reporting API` নয় — শুধু **YouTube Data API v3**।

### ধাপ ২.৩ — OAuth Consent Screen কনফিগার

1. বাম মেনু → **APIs & Services** → **OAuth consent screen**
2. **User Type** নির্বাচন করুন:
   - **External** (সবচেয়ে সাধারণ — ব্যক্তিগত Gmail)
   - Internal শুধু Google Workspace-এ কাজ করে
3. **Create** ক্লিক করুন

**App information পূরণ করুন:**

| ফিল্ড                   | মান            |
| ----------------------- | -------------- |
| App name                | `Amz Tube Pro` |
| User support email      | আপনার ইমেইল    |
| Developer contact email | আপনার ইমেইল    |

4. **Save and Continue**

**Scopes স্ক্রিন:** 5. **Add or Remove Scopes** ক্লিক করুন 6. সার্চে লিখুন `youtube` এবং এই দুটি টিক দিন:

- `https://www.googleapis.com/auth/youtube`
- `https://www.googleapis.com/auth/youtube.upload`

7. **Update** → **Save and Continue**

**Test users স্ক্রিন:** 8. **Add Users** ক্লিক করুন 9. আপনার Google অ্যাকাউন্টের ইমেইল দিন 10. **Save and Continue**

### ধাপ ২.৪ — 🔴 সবচেয়ে গুরুত্বপূর্ণ: App Publish করুন

**এটা না করলে টোকেন ৭ দিনে মেয়াদোত্তীর্ণ হবে এবং বারবার লগইন করতে হবে।**

1. **OAuth consent screen** পেজে ফিরে যান
2. **Publishing status** দেখুন — সম্ভবত "Testing"
3. **Publish App** বাটনে ক্লিক করুন
4. নিশ্চিত করুন

**Publishing status এখন "In production" হবে।**

> ℹ️ **Verification লাগবে কি?** শুধু `youtube.upload` scope ব্যবহার করলে সাধারণত verification ছাড়াই কাজ করে, তবে Google একটি সতর্কবার্তা দেখাতে পারে ("unverified app")। **Advanced → Go to (unsafe)** ক্লিক করে এগিয়ে যান — এটি আপনার নিজের অ্যাকাউন্ট, তাই নিরাপদ।
>
> যদি Google verification দাবি করে, তাহলে ২-৩ সপ্তাহ লাগতে পারে। ততদিন Testing মোডে চালাতে পারেন, কিন্তু **প্রতি ৭ দিনে** টোকেন রিফ্রেশ করতে হবে।

### ধাপ ২.৫ — OAuth Client ID তৈরি

1. বাম মেনু → **APIs & Services** → **Credentials**
2. উপরে **+ CREATE CREDENTIALS** → **OAuth client ID**
3. **Application type:** `Desktop app`
4. **Name:** `Amz Tube Pro Desktop`
5. **Create** ক্লিক করুন
6. একটি পপআপ আসবে — **DOWNLOAD JSON** ক্লিক করুন

**ফাইলটি সেভ করুন:**

```
F:\Amazon Tools\Amz_Tube_Pro_v6.7_Customize\app_files\client_secrets_1.json
```

> ⚠️ **ফাইলের নাম বদলাবেন না।** ডাউনলোড করা ফাইলের নাম সাধারণত `client_secret_xxxxx.json` হয় — সেটি **`client_secrets_1.json`** নামে সেভ করুন।

---

## ৩. দ্বিতীয় চ্যানেলের জন্য পুনরাবৃত্তি

**চ্যানেল B-এর জন্য:**

1. **নতুন প্রজেক্ট** তৈরি করুন (`amz-tube-b`)
2. YouTube Data API v3 **Enable** করুন
3. OAuth consent screen কনফিগার করুন
4. **Publish App** করুন
5. OAuth Client ID তৈরি করুন
6. ফাইল সেভ করুন → **`client_secrets_2.json`**

**চ্যানেল C, D-এর জন্য:** একইভাবে `client_secrets_3.json`, `client_secrets_4.json`

---

## ৪. ফাইল ম্যাপিং

| চ্যানেল | Client Secret                     | Token (অটো তৈরি হবে)   |
| ------- | --------------------------------- | ---------------------- |
| A       | `app_files/client_secrets_1.json` | `web_app/token_1.json` |
| B       | `app_files/client_secrets_2.json` | `web_app/token_2.json` |
| C       | `app_files/client_secrets_3.json` | `web_app/token_3.json` |
| D       | `app_files/client_secrets_4.json` | `web_app/token_4.json` |

> 💡 **Token ফাইল নিজে বানাতে হবে না** — অ্যাপ প্রথমবার লগইন করার সময় নিজেই তৈরি করবে।

---

## ৫. অ্যাপে চ্যানেল সংযুক্ত করা

### ধাপ ৫.১ — অ্যাপ চালু করুন

```
run_gui.bat
```

### ধাপ ৫.২ — Studio পেজে যান

ব্রাউজারে → **http://127.0.0.1:7503/upload**

### ধাপ ৫.৩ — প্রতিটি চ্যানেল আলাদাভাবে সংযুক্ত করুন

1. **"Connect Channel"** বা **"Authenticate"** বাটনে ক্লিক করুন
2. ব্রাউজার উইন্ডো খুলবে → **সঠিক Google অ্যাকাউন্ট** সিলেক্ট করুন
3. **সঠিক YouTube চ্যানেল** সিলেক্ট করুন (একই অ্যাকাউন্টে একাধিক চ্যানেল থাকলে)
4. Permission স্ক্রিনে **Continue** ক্লিক করুন
5. "unverified app" সতর্কতা এলে → **Advanced** → **Go to Amz Tube Pro (unsafe)**
6. সফল হলে অ্যাপে ফিরে আসবে

**চ্যানেল B-এর জন্য পুনরাবৃত্তি করুন** — কিন্তু এবার **অন্য Google অ্যাকাউন্ট** বা **অন্য চ্যানেল** সিলেক্ট করুন।

> ⚠️ **সবচেয়ে গুরুত্বপূর্ণ:** প্রতিটি চ্যানেল সংযুক্ত করার সময় **সঠিক চ্যানেলটি** বেছে নিন। ভুল চ্যানেল সিলেক্ট হলে ভিডিও ভুল জায়গায় যাবে।

### ধাপ ৫.৪ — যাচাই করুন

Studio পেজে চ্যানেল লিস্ট দেখুন:

```
● Account 1 — Smart Picks 36        [Connected]
● Account 2 — Kitchen Expert Pro    [Connected]
○ Account 3 — Not connected
○ Account 4 — Not connected
```

প্রতিটির পাশে **সঠিক চ্যানেলের নাম** দেখাচ্ছে কিনা নিশ্চিত করুন।

---

## ৬. আপলোড করা

### বাল্ক আপলোড (আপনার মূল কাজ)

1. Studio পেজে **চ্যানেল ড্রপডাউন** থেকে চ্যানেল বেছে নিন
2. ভিডিওগুলো সিলেক্ট করুন
3. **Upload Selected** ক্লিক করুন

সব ভিডিও **শুধু সেই চ্যানেলেই** যাবে।

### চ্যানেল বদলানো

1. ড্রপডাউন থেকে অন্য চ্যানেল বেছে নিন
2. **কোনো লগআউট/লগইন লাগবে না**
3. পরের ভিডিওগুলো নতুন চ্যানেলে যাবে

---

## ৭. কোটা ব্যবস্থাপনা

### ৭.১ দৈনিক সীমা

| প্রজেক্ট | দৈনিক কোটা | আপলোড |
| -------- | ---------- | ----- |
| ১টি      | ১০,০০০     | ~৬টি  |
| ২টি      | ২০,০০০     | ~১২টি |
| ৪টি      | ৪০,০০০     | ~২৪টি |

### ৭.২ কোটা কখন রিসেট হয়

প্রতিদিন **মধ্যরাত Pacific Time** (বাংলাদেশ সময় সকাল ~১১:০০-১২:০০)

### ৭.৩ কোটা শেষ হলে

অ্যাপ স্পষ্ট error দেখাবে:

```
Account 1 has reached its daily upload quota.
Try again after midnight Pacific Time, or use a different channel.
```

**কোনো ভিডিও ভুল চ্যানেলে যাবে না।**

### ৭.৪ কোটা চেক করা

Google Cloud Console → **APIs & Services** → **Dashboard** → YouTube Data API v3 → **Quotas**

---

## ৮. সমস্যা সমাধান

| সমস্যা                                   | কারণ                  | সমাধান                                       |
| ---------------------------------------- | --------------------- | -------------------------------------------- |
| `redirect_uri_mismatch`                  | OAuth client type ভুল | **Desktop app** টাইপ হতে হবে                 |
| `access_denied`                          | Test user-এ ইমেইল নেই | OAuth consent screen → Test users-এ যোগ করুন |
| `invalid_grant`                          | টোকেন মেয়াদোত্তীর্ণ  | চ্যানেলটি আবার connect করুন                  |
| `quotaExceeded`                          | দৈনিক সীমা শেষ        | পরদিন অপেক্ষা করুন বা অন্য চ্যানেল           |
| `The request is missing a valid API key` | API enable হয়নি      | Library → YouTube Data API v3 → Enable       |
| টোকেন ৭ দিনে শেষ                         | App Testing মোডে      | **Publish App** করুন                         |
| `SSL: WRONG_VERSION_NUMBER`              | VPN/Proxy             | VPN বন্ধ করুন                                |
| চ্যানেলের নাম দেখাচ্ছে না                | টোকেন পুরোনো          | Disconnect → আবার Connect                    |

---

## ৯. নিরাপত্তা

### ৯.১ ফাইল সুরক্ষা

`client_secrets_*.json` ও `token_*.json` ফাইলগুলো **কখনো শেয়ার করবেন না**। এগুলো দিয়ে আপনার চ্যানেলে আপলোড করা যায়।

### ৯.২ Git-এ কমিট করবেন না

`.gitignore`-এ যোগ করুন:

```
app_files/client_secrets_*.json
web_app/token_*.json
web_app/.secret_key
```

### ৯.৩ নিয়মিত ব্যাকআপ

```
bac_secrets/ ফোল্ডারে কপি রাখুন
```

---

## ১০. চেকলিস্ট

প্রতিটি চ্যানেলের জন্য:

- [ ] Google Cloud প্রজেক্ট তৈরি
- [ ] YouTube Data API v3 Enable
- [ ] OAuth consent screen কনফিগার
- [ ] **App Publish করা হয়েছে** (৭ দিনের সমস্যা এড়াতে)
- [ ] OAuth Client ID (Desktop app) তৈরি
- [ ] `client_secrets_N.json` সঠিক নামে সেভ
- [ ] অ্যাপে Connect করা
- [ ] **সঠিক চ্যানেলের নাম যাচাই করা**
- [ ] একটি টেস্ট ভিডিও (unlisted) দিয়ে পরীক্ষা

---

## ১১. সংক্ষিপ্ত সারমর্ম

1. **প্রতি চ্যানেলে আলাদা Google Cloud প্রজেক্ট** → আলাদা কোটা
2. **App Publish করুন** → টোকেন আর ৭ দিনে শেষ হবে না
3. **প্রতিটি চ্যানেল আলাদাভাবে Connect করুন** → একবারই, তারপর লগইন লাগবে না
4. **আপলোডে চ্যানেল বেছে নিন** → ভিডিও সঠিক জায়গায় যাবে
5. **কোটা শেষ হলে error আসবে** → ভুল চ্যানেলে যাবে না

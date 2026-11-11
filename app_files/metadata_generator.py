import os
import requests
import json
import re
import time

# Configuration for LLM (Matching amazon_video_maker.py)
LLM_SERVICE = "longcat"
LONGCAT_API_KEYS = [""]
LONGCAT_ENDPOINT = "https://api.longcat.chat/openai/v1/chat/completions"
LONGCAT_MODEL = "LongCat-Flash-Chat"

GEMINI_API_KEYS = []
GEMINI_MODEL = "gemini-2.1-flash"

OPENROUTER_API_KEYS = []
OPENROUTER_MODEL = "google/gemini-2.0-flash-exp:free"

OPENAI_API_KEYS = []
OPENAI_MODEL = "gpt-4o-mini"

DEEPSEEK_API_KEYS = []
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_ENDPOINT = "https://api.deepseek.com/chat/completions"

USE_YEAR = True
USE_BEST = True
YEAR = "2026"

SHOW_AFFILIATE = True
SHOW_DESCRIPTION = True
SHOW_KEYWORDS = True
SHOW_HASHTAGS = True
SHOW_DISCLAIMER = True
WEBSITE_URL = ""
CHANNEL_URL = ""
YOUTUBE_API_KEY = ""

# Channel-profile overrides. ``load_settings()`` re-reads settings.json and
# would otherwise clobber these values, so they are stored here and re-applied
# at the end of every load. ``None`` means "no override for this key".
_PROFILE_OVERRIDES = {
    'website_url': None,
    'channel_url': None,
    'youtube_api_key': None,
}

# --- SEO Optimisation Settings ---
# Rotating title templates. A fixed "Top N Best ..." prefix wastes the first
# 50-60 characters (the highest-weighted part of a YouTube title) and makes
# every upload look like template spam. Each template puts the keyword first.
SEO_TITLE_TEMPLATES = True
SEO_TITLE_MAX_LEN = 65
SEO_HOOK_DESCRIPTION = True
SEO_KEYWORD_CHAPTERS = True
SEO_MAX_HASHTAGS = 5
SEO_MAX_TAGS = 15
SEO_TITLE_SALT = ""

TITLE_TEMPLATES = [
    "{kw} — {n} Best Picks for {year}",
    "{n} {kw} That Actually Work ({year})",
    "Best {kw} {year}: {n} Tested & Ranked",
    "{kw} Review: Top {n} Compared",
    "Don't Buy {kw} Until You See These {n}",
    "{n} {kw} Worth Your Money in {year}",
]

def load_settings():
    global LONGCAT_API_KEYS, LONGCAT_ENDPOINT, LONGCAT_MODEL, USE_YEAR, USE_BEST, YEAR
    global LLM_SERVICE, GEMINI_API_KEYS, GEMINI_MODEL, OPENROUTER_API_KEYS, OPENROUTER_MODEL, OPENAI_API_KEYS, OPENAI_MODEL, DEEPSEEK_API_KEYS, DEEPSEEK_MODEL, DEEPSEEK_ENDPOINT
    global SHOW_AFFILIATE, SHOW_DESCRIPTION, SHOW_KEYWORDS, SHOW_HASHTAGS, SHOW_DISCLAIMER, WEBSITE_URL, CHANNEL_URL, YOUTUBE_API_KEY
    global SEO_TITLE_TEMPLATES, SEO_TITLE_MAX_LEN, SEO_HOOK_DESCRIPTION, SEO_KEYWORD_CHAPTERS
    global SEO_MAX_HASHTAGS, SEO_MAX_TAGS, SEO_TITLE_SALT
    
    settings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web_app', 'settings.json')
    if os.path.exists(settings_path):
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                s = json.load(f)
                LLM_SERVICE = s.get('llm_service', LLM_SERVICE)
                
                lk = s.get('longcat_api_key', "")
                if lk:
                    LONGCAT_API_KEYS = [k.strip() for k in lk.split('\n') if k.strip()]
                LONGCAT_ENDPOINT = s.get('longcat_endpoint', LONGCAT_ENDPOINT)
                LONGCAT_MODEL = s.get('longcat_model', LONGCAT_MODEL)
                
                gk = s.get('gemini_api_key', "")
                if gk:
                    GEMINI_API_KEYS = [k.strip() for k in gk.split('\n') if k.strip()]
                GEMINI_MODEL = s.get('gemini_model', GEMINI_MODEL)
                
                ork = s.get('openrouter_api_key', "")
                if ork:
                    OPENROUTER_API_KEYS = [k.strip() for k in ork.split('\n') if k.strip()]
                OPENROUTER_MODEL = s.get('openrouter_model', OPENROUTER_MODEL)
                
                oai_k = s.get('openai_api_key', "")
                if oai_k:
                    OPENAI_API_KEYS = [k.strip() for k in oai_k.split('\n') if k.strip()]
                OPENAI_MODEL = s.get('openai_model', OPENAI_MODEL)

                dk = s.get('deepseek_api_key', "")
                if dk:
                    DEEPSEEK_API_KEYS = [k.strip() for k in dk.split('\n') if k.strip()]
                DEEPSEEK_MODEL = s.get('deepseek_model', DEEPSEEK_MODEL)
                DEEPSEEK_ENDPOINT = s.get('deepseek_endpoint', DEEPSEEK_ENDPOINT)
                
                USE_YEAR = s.get('use_year', USE_YEAR)
                USE_BEST = s.get('use_best', USE_BEST)
                YEAR = str(s.get('year', YEAR))
                
                # Toggles
                SHOW_AFFILIATE = s.get('show_affiliate', True)
                SHOW_DESCRIPTION = s.get('show_description', True)
                SHOW_KEYWORDS = s.get('show_keywords', True)
                SHOW_HASHTAGS = s.get('show_hashtags', True)
                SHOW_DISCLAIMER = s.get('show_disclaimer', True)
                
                WEBSITE_URL = s.get('website_url', "")
                CHANNEL_URL = s.get('channel_url', "")
                YOUTUBE_API_KEY = s.get('youtube_api_key', "")

                # SEO optimisation toggles
                SEO_TITLE_TEMPLATES = s.get('seo_title_templates', SEO_TITLE_TEMPLATES)
                SEO_TITLE_MAX_LEN = int(s.get('seo_title_max_len', SEO_TITLE_MAX_LEN))
                SEO_HOOK_DESCRIPTION = s.get('seo_hook_description', SEO_HOOK_DESCRIPTION)
                SEO_KEYWORD_CHAPTERS = s.get('seo_keyword_chapters', SEO_KEYWORD_CHAPTERS)
                SEO_MAX_HASHTAGS = int(s.get('seo_max_hashtags', SEO_MAX_HASHTAGS))
                SEO_MAX_TAGS = int(s.get('seo_max_tags', SEO_MAX_TAGS))
                SEO_TITLE_SALT = s.get('seo_title_salt', SEO_TITLE_SALT)
        except Exception as e:
            print(f"Error loading settings: {e}")

    # Re-apply any channel-profile overrides so a reload does not wipe them.
    _apply_stored_overrides()


def _apply_stored_overrides():
    """Re-applies the stored channel-profile overrides to the module globals."""
    global WEBSITE_URL, CHANNEL_URL, YOUTUBE_API_KEY
    if _PROFILE_OVERRIDES['website_url'] is not None:
        WEBSITE_URL = _PROFILE_OVERRIDES['website_url']
    if _PROFILE_OVERRIDES['channel_url'] is not None:
        CHANNEL_URL = _PROFILE_OVERRIDES['channel_url']
    if _PROFILE_OVERRIDES['youtube_api_key'] is not None:
        YOUTUBE_API_KEY = _PROFILE_OVERRIDES['youtube_api_key']

load_settings()

def apply_profile_overrides(overrides):
    """Applies channel-profile values on top of the loaded settings.

    ``load_settings()`` reads the global settings.json, but a channel profile
    may override the affiliate tag, channel URL, API key or website. The
    pipeline calls this right after loading so the description and related
    videos use the selected channel's values.

    Values are stored in ``_PROFILE_OVERRIDES`` so that a later
    ``load_settings()`` call (e.g. from ``generate_youtube_metadata``) does not
    silently revert them.
    """
    global WEBSITE_URL, CHANNEL_URL, YOUTUBE_API_KEY
    if not isinstance(overrides, dict):
        return
    if 'website_url' in overrides and overrides['website_url'] is not None:
        _PROFILE_OVERRIDES['website_url'] = overrides['website_url']
        WEBSITE_URL = overrides['website_url']
    if overrides.get('channel_url'):
        _PROFILE_OVERRIDES['channel_url'] = overrides['channel_url']
        CHANNEL_URL = overrides['channel_url']
    if overrides.get('youtube_api_key'):
        _PROFILE_OVERRIDES['youtube_api_key'] = overrides['youtube_api_key']
        YOUTUBE_API_KEY = overrides['youtube_api_key']


def get_related_videos(channel_url, keyword):
    """Fetch up to 5 recent videos from a YouTube channel using YouTube Data API v3.

    Quota note: ``search.list`` costs 100 units per call and the free daily
    allowance is only 10,000 units, so a handful of videos exhausts it. This
    uses ``channels.list`` (1 unit) to resolve the handle and read the uploads
    playlist id, then ``playlistItems.list`` (1 unit) to list the videos — a
    total of 2 units instead of 200.
    """
    if not CHANNEL_URL or not YOUTUBE_API_KEY:
        return []

    # Extract handle/channel ID
    handle = ""
    if "/@" in CHANNEL_URL:
        handle = CHANNEL_URL.split("/@")[-1].split("/")[0].split("?")[0]
    elif "/channel/" in CHANNEL_URL:
        handle = CHANNEL_URL.split("/channel/")[-1].split("/")[0].split("?")[0]

    if not handle:
        return []

    try:
        channel_id = ""
        uploads_playlist = ""

        # 1. Resolve the channel (1 quota unit). ``forHandle`` works for @handles
        #    and ``id`` works when the URL already contains a channel id.
        if "/channel/" in CHANNEL_URL:
            ch_url = (f"https://www.googleapis.com/youtube/v3/channels"
                      f"?part=id,contentDetails&id={handle}&key={YOUTUBE_API_KEY}")
        else:
            ch_url = (f"https://www.googleapis.com/youtube/v3/channels"
                      f"?part=id,contentDetails&forHandle={handle}&key={YOUTUBE_API_KEY}")

        ch_res = requests.get(ch_url, timeout=10).json()
        if 'error' in ch_res:
            print(f"[RELATED] channels.list error: {ch_res['error'].get('message', '')[:160]}")
            return []

        items = ch_res.get('items') or []
        if not items:
            print(f"[RELATED] No channel found for handle '{handle}'")
            return []

        channel_id = items[0].get('id', '')
        uploads_playlist = (items[0].get('contentDetails', {})
                            .get('relatedPlaylists', {})
                            .get('uploads', ''))

        if not uploads_playlist:
            print(f"[RELATED] Channel '{handle}' has no uploads playlist")
            return []

        # 2. List the most recent uploads (1 quota unit).
        pl_url = (f"https://www.googleapis.com/youtube/v3/playlistItems"
                  f"?part=snippet,contentDetails&playlistId={uploads_playlist}"
                  f"&maxResults=5&key={YOUTUBE_API_KEY}")
        pl_res = requests.get(pl_url, timeout=10).json()
        if 'error' in pl_res:
            print(f"[RELATED] playlistItems.list error: {pl_res['error'].get('message', '')[:160]}")
            return []

        related = []
        for item in (pl_res.get('items') or [])[:5]:
            snippet = item.get('snippet') or {}
            video_id = (snippet.get('resourceId') or {}).get('videoId', '')
            title = snippet.get('title', '')
            # Skip private/deleted placeholders YouTube sometimes returns.
            if not video_id or title in ('Private video', 'Deleted video'):
                continue
            related.append({
                "title": title,
                "url": f"https://www.youtube.com/watch?v={video_id}"
            })

        if related:
            print(f"[RELATED] Found {len(related)} related video(s) for '{handle}'")
        else:
            print(f"[RELATED] Channel '{handle}' has no public videos yet")
        return related[:5]

    except Exception as e:
        print(f"Error fetching related videos: {e}")
        return []

def call_gemini(prompt):
    if not GEMINI_API_KEYS:
        return ""
    for key in GEMINI_API_KEYS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
        headers = {'Content-Type': 'application/json'}
        data = {"contents": [{"parts": [{"text": prompt}]}]}
        for attempt in range(3):
            try:
                response = requests.post(url, headers=headers, json=data, timeout=30)
                if response.status_code == 429:
                    time.sleep(2 * (attempt + 1))
                    continue
                response.raise_for_status()
                res_json = response.json()
                return res_json['candidates'][0]['content']['parts'][0]['text'].strip()
            except:
                time.sleep(1)
                continue
    return ""

def call_longcat(prompt):
    if not LONGCAT_API_KEYS:
        return ""
    for key in LONGCAT_API_KEYS:
        headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
        data = {'model': LONGCAT_MODEL, 'messages': [{'role': 'user', 'content': prompt}]}
        for attempt in range(3):
            try:
                response = requests.post(LONGCAT_ENDPOINT, headers=headers, json=data, timeout=30)
                if response.status_code == 429:
                    time.sleep(2 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response.json()['choices'][0]['message']['content'].strip()
            except:
                time.sleep(1)
                continue
    return ""

def call_openrouter(prompt):
    if not OPENROUTER_API_KEYS:
        return ""
    for key in OPENROUTER_API_KEYS:
        headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
        data = {'model': OPENROUTER_MODEL, 'messages': [{'role': 'user', 'content': prompt}]}
        for attempt in range(3):
            try:
                response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=30)
                if response.status_code == 429:
                    time.sleep(2 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response.json()['choices'][0]['message']['content'].strip()
            except:
                time.sleep(1)
                continue
    return ""

def call_openai(prompt):
    if not OPENAI_API_KEYS:
        return ""
    for key in OPENAI_API_KEYS:
        headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
        data = {'model': OPENAI_MODEL, 'messages': [{'role': 'user', 'content': prompt}]}
        for attempt in range(3):
            try:
                response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=data, timeout=30)
                if response.status_code == 429:
                    time.sleep(2 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response.json()['choices'][0]['message']['content'].strip()
            except:
                time.sleep(1)
                continue
    return ""

def call_deepseek(prompt):
    if not DEEPSEEK_API_KEYS:
        return ""
    for key in DEEPSEEK_API_KEYS:
        headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
        data = {'model': DEEPSEEK_MODEL, 'messages': [{'role': 'user', 'content': prompt}]}
        endpoint = DEEPSEEK_ENDPOINT if DEEPSEEK_ENDPOINT else "https://api.deepseek.com/chat/completions"
        for attempt in range(3):
            try:
                response = requests.post(endpoint, headers=headers, json=data, timeout=30)
                if response.status_code == 429:
                    time.sleep(2 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response.json()['choices'][0]['message']['content'].strip()
            except:
                time.sleep(1)
                continue
    return ""

def _seo_seed(keyword):
    """Deterministic seed so a keyword always gets the same title template."""
    import hashlib
    basis = f"{keyword}|{SEO_TITLE_SALT}".lower()
    return int(hashlib.md5(basis.encode('utf-8')).hexdigest()[:8], 16)


def _pick_title_template(keyword):
    """Chooses a title template, stable per keyword but varied across keywords."""
    if not SEO_TITLE_TEMPLATES:
        return None
    return TITLE_TEMPLATES[_seo_seed(keyword) % len(TITLE_TEMPLATES)]


def _pluralize(phrase):
    """Naive pluraliser so "2 Tea Cup Set" reads as "2 Tea Cup Sets".

    Only the head noun is pluralised, and words that are already plural or
    uncountable are left alone ("Wearable Cameras", "LED Strip Lights").
    """
    words = phrase.split()
    if not words:
        return phrase
    last = words[-1]
    low = last.lower()

    # Already plural / uncountable — leave as-is.
    if low.endswith('s') or low.endswith('x') or low.endswith('z'):
        return phrase
    if low.endswith(('ch', 'sh')):
        words[-1] = last + 'es'
    elif low.endswith('y') and len(last) > 1 and last[-2].lower() not in 'aeiou':
        words[-1] = last[:-1] + 'ies'
    else:
        words[-1] = last + 's'
    return ' '.join(words)


def _build_seo_title(keyword, count, alt_keyword=""):
    """Builds a keyword-first title that fits YouTube's display width.

    Falls back to the legacy "Top N Best ..." format when template mode is off.
    """
    kw = (keyword or "").strip()
    kw_title = kw.title()
    year = YEAR if USE_YEAR else ""
    # Plural form reads naturally after a number ("2 Tea Cup Sets").
    kw_plural = _pluralize(kw_title) if count != 1 else kw_title

    template = _pick_title_template(kw)
    if not template:
        best_str = " Best" if USE_BEST else ""
        year_str = f" {year}" if year else ""
        if count == 1:
            return kw_title[:100]
        return f"Top {count}{best_str} {kw_title}{year_str} | {alt_keyword.title()}"[:100]

    # A single product reads badly with a count ("1 Tea Cup Set Worth Your
    # Money"), so use review-style templates instead.
    if count == 1:
        single_templates = [
            "{kw} Review: Is It Worth It in {year}?",
            "{kw} Review — Honest Look Before You Buy",
            "Is the {kw} Worth It? Full Review ({year})",
            "{kw} Review: What You Need to Know",
        ]
        template = single_templates[_seo_seed(kw) % len(single_templates)]

    title = template.format(kw=kw_plural, n=count, year=year).strip()
    # Collapse artefacts such as "()" or a trailing "—" when the year is off.
    title = re.sub(r'\(\s*\)', '', title)
    title = re.sub(r'\s*[—\-|:]\s*$', '', title).strip()
    title = re.sub(r'\s{2,}', ' ', title)

    # Templates that already start with the keyword can end up repeating it
    # ("Tea Cup Set — 2 Tea Cup Set Worth Your Money"). Drop the duplicate.
    if title.lower().startswith(kw.lower()):
        rest = title[len(kw):].lstrip(' —-|:')
        if rest.lower().startswith(kw.lower()):
            rest = rest[len(kw):].lstrip(' —-|:')
            title = f"{kw_title} — {rest}" if rest else kw_title

    # Keep the keyword at the front: if the template pushed it back, prepend it.
    if not title.lower().startswith(kw.lower()):
        candidate = f"{kw_title} — {title}"
        if len(candidate) <= SEO_TITLE_MAX_LEN:
            title = candidate

    if len(title) > SEO_TITLE_MAX_LEN:
        # Trim at a word boundary rather than cutting mid-word.
        cut = title[:SEO_TITLE_MAX_LEN]
        if ' ' in cut:
            cut = cut[:cut.rfind(' ')]
        title = cut.rstrip(' ,-—|:')

    return title[:100]


def _build_hook(keyword, count):
    """Writes the first 150 characters — the part shown in search results."""
    kw = (keyword or "").strip()
    prompt = (
        f"Write ONE sentence (maximum 150 characters) that opens a YouTube description "
        f"for a video about '{kw}'. It MUST contain the exact phrase '{kw}' and the word "
        f"'best'. Make it a compelling hook that tells viewers what they will get. "
        f"American English only. Output only the sentence, no quotes."
    )
    hook = call_llm(prompt).replace("*", "").replace("`", "").strip().strip('"')
    hook = re.sub(r'\s+', ' ', hook)

    # Guarantee the keyword is present even if the model ignored the instruction.
    if kw.lower() not in hook.lower():
        hook = f"Looking for the best {kw}? We compared the top {count} options — here is which one wins."
    if len(hook) > 150:
        cut = hook[:150]
        if ' ' in cut:
            cut = cut[:cut.rfind(' ')]
        hook = cut.rstrip(' ,-—') + "."
    return hook


def _build_chapters(keyword, products, timestamps):
    """Turns plain timestamps into keyword-rich chapters.

    ``timestamps`` is a list of "M:SS Label" strings produced by the pipeline.
    Chapters with product names and the main keyword surface as separate
    YouTube search results, which is free extra traffic.
    """
    if not timestamps:
        return timestamps
    if not SEO_KEYWORD_CHAPTERS:
        return timestamps

    kw = (keyword or "").strip().title()
    out = []
    for i, entry in enumerate(timestamps):
        parts = entry.split(' ', 1)
        if len(parts) != 2:
            out.append(entry)
            continue
        stamp, label = parts[0], parts[1].strip()
        low = label.lower()

        if 'intro' in low:
            new_label = f"Intro — Best {kw} {YEAR}".strip()
        elif 'outro' in low or 'conclusion' in low:
            new_label = f"Which {kw} Should You Buy?"
        else:
            # Rank segments look like "- 1 Product Name"; strip the leading
            # dash/number so the chapter reads as a clean product review.
            cleaned = re.sub(r'^[-–—]\s*\d+\s*', '', label).strip()
            if not cleaned:
                cleaned = label
            if len(cleaned) > 55:
                cleaned = cleaned[:55].rsplit(' ', 1)[0]
            new_label = f"{cleaned} Review" if not cleaned.lower().endswith('review') else cleaned
        out.append(f"{stamp} {new_label}")
    return out


def call_llm(prompt):
    """Dispatches to the configured provider.

    Custom providers are delegated to ``amazon_video_maker`` so both modules
    share one implementation. Without this, a custom provider id fell through
    to LongCat and returned an empty string, which silently produced empty
    Keywords/Hashtags in every generated description.
    """
    if LLM_SERVICE == "gemini": return call_gemini(prompt)
    if LLM_SERVICE == "openrouter": return call_openrouter(prompt)
    if LLM_SERVICE == "openai": return call_openai(prompt)
    if LLM_SERVICE == "deepseek": return call_deepseek(prompt)
    if LLM_SERVICE == "longcat": return call_longcat(prompt)

    # Anything else is a user-defined custom provider.
    try:
        import amazon_video_maker as _avm
        provider = _avm.get_custom_provider(LLM_SERVICE)
        if provider:
            return _avm.call_custom_provider(provider, prompt)
        print(f"[WARNING] Unknown LLM service '{LLM_SERVICE}'; no provider matched.")
    except Exception as e:
        print(f"[WARNING] Custom provider call failed for '{LLM_SERVICE}': {e}")
    return ""

def generate_youtube_metadata(keyword, products, partner_tag="", timestamps=None):
    """Generates YouTube Title, Description, and Tags with strict toggle respect.

    ``timestamps`` is optional; when supplied, chapters are rewritten to include
    the main keyword and product names for extra search visibility.
    """
    load_settings()
    
    # 1. SEO Title
    prompt = f"Generate one catchy alternative SEO keyword for '{keyword}'. No year. Output ONLY keyword."
    alt_keyword = call_llm(prompt).strip('\"').strip().replace("`", "")
    for y in ["2024", "2025", "2026"]: alt_keyword = alt_keyword.replace(y, "").strip()
    if not alt_keyword: alt_keyword = f"Best {keyword.title()}"

    title = _build_seo_title(keyword, len(products), alt_keyword)
    title = re.sub(r'[<>]', '', title)[:100].strip()
    
    description_parts = []
    
    # Order: Title, Hook, Affiliate, Website, Timestamps, Global Desc, Related, Keywords, Hashtags, Disclaimer
    description_parts.append(f"{title}\n")

    # 2. Hook — the first 150 characters are what YouTube shows in search.
    if SEO_HOOK_DESCRIPTION:
        hook = _build_hook(keyword, len(products))
        if hook:
            description_parts.append(f"\n{hook}\n")
    
    if SHOW_AFFILIATE:
        for i, p in enumerate(products):
            asin = p.get('asin', '')
            p_title = p.get('title', 'Product')
            link = f"https://www.amazon.com/dp/{asin}?tag={partner_tag}" if partner_tag else f"https://www.amazon.com/dp/{asin}"
            description_parts.append(f"✅ {i+1}. {p_title}\n👉 {link}\n")
    
    if WEBSITE_URL:
        site_url = WEBSITE_URL if WEBSITE_URL.startswith("http") else f"https://{WEBSITE_URL}"
        description_parts.append(f"\n🌐 Visit our website for more details: {site_url}\n")

    # 3. Chapters — keyword-rich when timestamps are available.
    if timestamps:
        chapters = _build_chapters(keyword, products, timestamps)
        description_parts.append("\nChapters:\n" + "\n".join(chapters) + "\n")
    else:
        description_parts.append("\n[TIMESTAMPS_HERE]\n")
    
    if SHOW_DESCRIPTION:
        if len(products) == 1:
            d_prompt = f"Write a 450-word comprehensive YouTube description for '{keyword}'. This is for a single-product review. Mention all key features and specs of the product. No links/tags/markdown/intro. OUTPUT MUST BE ENTIRELY IN AMERICAN ENGLISH (US)."
        else:
            d_prompt = f"Write a 150-word YouTube description for '{keyword}'. Mention top {len(products)} products. No links/tags/markdown/intro. OUTPUT MUST BE ENTIRELY IN AMERICAN ENGLISH (US)."
        
        desc = call_llm(d_prompt).replace("*", "").replace("`", "").strip()
        if ":" in desc[:50] and ("description" in desc.lower()[:50] or "here" in desc.lower()[:50]):
            desc = desc.split(":", 1) [-1].strip()
        for y in ["2024", "2025", "2026"]: desc = desc.replace(y, YEAR)
        description_parts.append(f"\n{desc}\n")
    
    related = get_related_videos(CHANNEL_URL, keyword)
    if related:
        description_parts.append("\n📺 Related Videos You Might Like:\n")
        for v in related:
            description_parts.append(f"✅ {v['title']}\n🔗 {v['url']}\n")
            
    tags_prompt = (
        f"Generate {SEO_MAX_TAGS} YouTube tags for '{keyword}'. "
        f"Include: the exact keyword first, 3 close variants, 3 long-tail phrases, "
        f"2 brand names from these products ({', '.join((p.get('title') or '')[:40] for p in products[:3])}), "
        f"and 3 broad category terms. Comma-separated, lowercase, no hashtags, no quotes."
    )
    raw_tags = call_llm(tags_prompt).replace("\n", ", ").replace("*", "").strip()
    t_list = [t.strip() for t in re.split(r'[,\n]', raw_tags) if t.strip()]
    final_tags = []
    seen = set()
    total_len = 0

    # The exact keyword must always be the first tag.
    first = re.sub(r'[^a-zA-Z0-9\s.-]', '', keyword).strip()
    if first:
        final_tags.append(first)
        seen.add(first.lower())
        total_len += len(first)

    for t in t_list:
        if len(final_tags) >= SEO_MAX_TAGS:
            break
        t = re.sub(r'[^a-zA-Z0-9\s.-]', '', t).strip()
        # Reject fragments: a single character or a bare number is noise.
        if not t or len(t) < 3 or t.isdigit():
            continue
        if t.lower() in seen:
            continue
        if total_len + len(t) < 450:
            final_tags.append(t)
            seen.add(t.lower())
            total_len += len(t)

    # Never ship an empty keyword list: fall back to the keyword itself plus
    # the product titles, which are always available.
    if len(final_tags) <= 1:
        print("[WARNING] LLM returned no tags; using keyword/product fallback.")
        fallback_terms = [keyword]
        for p in products:
            p_title = (p.get('title') or '').strip()
            if p_title:
                fallback_terms.append(p_title)
        for t in fallback_terms:
            if len(final_tags) >= SEO_MAX_TAGS:
                break
            t = re.sub(r'[^a-zA-Z0-9\s.-]', '', t).strip()
            if t and t.lower() not in seen and total_len + len(t) < 450:
                final_tags.append(t)
                seen.add(t.lower())
                total_len += len(t)

    tags_str = ", ".join(final_tags)
    
    if SHOW_KEYWORDS:
        description_parts.append(f"\nKeywords: {tags_str}\n")
        
    h_prompt = (
        f"Generate {SEO_MAX_HASHTAGS} American English hashtags for '{keyword}'. "
        f"The first must be the keyword with no spaces. Output ONLY hashtags separated by spaces."
    )
    hashtags = call_llm(h_prompt).replace("*", "").replace("\n", " ").strip()

    # Same guarantee for hashtags: derive them from the keyword when the LLM
    # gives nothing back, so the section is never blank.
    if not hashtags:
        print("[WARNING] LLM returned no hashtags; using keyword fallback.")
        words = [w for w in re.findall(r'[A-Za-z0-9]+', keyword) if len(w) > 2]
        derived = ["#" + "".join(w.capitalize() for w in words)] if words else []
        derived.append("#AmazonFinds")
        derived.append("#ProductReview")
        hashtags = " ".join(dict.fromkeys(derived))
    elif not hashtags.lstrip().startswith("#"):
        # Some models return bare words; normalise them into hashtags.
        parts = [p for p in re.split(r'[\s,]+', hashtags) if p]
        hashtags = " ".join(p if p.startswith("#") else "#" + p.lstrip("#") for p in parts)

    # YouTube only displays the first 3 hashtags above the title, and ignores
    # ALL of them when more than 15 are present. Cap at a safe number.
    ht_list = list(dict.fromkeys(h for h in hashtags.split() if h.startswith('#')))
    hashtags = " ".join(ht_list[:SEO_MAX_HASHTAGS])

    if SHOW_HASHTAGS:
        description_parts.append(f"\nHashtags: {hashtags}\n")
    
    if SHOW_DISCLAIMER:
        disclaimer = """
This video description contains Amazon affiliate links. As an Amazon Associate, I earn from qualifying purchases. I did not personally test or use these products. These product types, and others mentioned, are shared for informational purposes only.

Disclaimer: This video and description are for informational purposes only. Product listings are AI-generated and automatically collected. Always verify details directly with the manufacturer or seller before purchasing.
"""
        description_parts.append(disclaimer)
    
    full_desc = "".join(description_parts)
    full_desc = re.sub(r'[<>]', '', full_desc).strip()
    
    return {
        'title': title,
        'description': full_desc[:5000],
        'tags': tags_str,
        'hashtags': hashtags
    }

if __name__ == "__main__":
    print("Metadata Generator Loaded.")

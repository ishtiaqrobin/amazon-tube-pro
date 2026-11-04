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

def load_settings():
    global LONGCAT_API_KEYS, LONGCAT_ENDPOINT, LONGCAT_MODEL, USE_YEAR, USE_BEST, YEAR
    global LLM_SERVICE, GEMINI_API_KEYS, GEMINI_MODEL, OPENROUTER_API_KEYS, OPENROUTER_MODEL, OPENAI_API_KEYS, OPENAI_MODEL, DEEPSEEK_API_KEYS, DEEPSEEK_MODEL, DEEPSEEK_ENDPOINT
    global SHOW_AFFILIATE, SHOW_DESCRIPTION, SHOW_KEYWORDS, SHOW_HASHTAGS, SHOW_DISCLAIMER, WEBSITE_URL, CHANNEL_URL, YOUTUBE_API_KEY
    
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
        except Exception as e:
            print(f"Error loading settings: {e}")

load_settings()

def get_related_videos(channel_url, keyword):
    """Fetch 5 most recent related videos from a YouTube channel using YouTube Data API v3"""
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
        # 1. Resolve handle to channelId if needed
        if "/channel/" in CHANNEL_URL:
            channel_id = handle
        else:
            # Search for the channel by handle
            id_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={handle}&type=channel&key={YOUTUBE_API_KEY}"
            id_res = requests.get(id_url, timeout=10).json()
            if 'items' in id_res and len(id_res['items']) > 0:
                channel_id = id_res['items'][0]['id']['channelId']
        
        if not channel_id:
            return []

        # 2. Fetch up to 5 most recent videos
        v_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&channelId={channel_id}&maxResults=5&order=date&type=video&key={YOUTUBE_API_KEY}"
        v_res = requests.get(v_url, timeout=10).json()
        
        related = []
        if 'items' in v_res:
            for item in v_res['items'][:5]:
                if 'snippet' in item and 'id' in item and isinstance(item['id'], dict) and 'videoId' in item['id']:
                    v_title = item['snippet']['title']
                    v_id = item['id']['videoId']
                    related.append({
                        "title": v_title,
                        "url": f"https://www.youtube.com/watch?v={v_id}"
                    })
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

def generate_youtube_metadata(keyword, products, partner_tag=""):
    """Generates YouTube Title, Description, and Tags with strict toggle respect."""
    load_settings()
    
    # 1. SEO Title
    prompt = f"Generate one catchy alternative SEO keyword for '{keyword}'. No year. Output ONLY keyword."
    alt_keyword = call_llm(prompt).strip('\"').strip().replace("`", "")
    for y in ["2024", "2025", "2026"]: alt_keyword = alt_keyword.replace(y, "").strip()
    if not alt_keyword: alt_keyword = f"Best {keyword.title()}"
    
    best_str = " Best" if USE_BEST else ""
    year_str = f" {YEAR}" if USE_YEAR else ""
    if len(products) == 1:
        title = keyword.title()
    else:
        title = f"Top {len(products)}{best_str} {keyword.title()}{year_str} | {alt_keyword.title()}"
    
    title = re.sub(r'[<>]', '', title)[:100].strip()
    
    description_parts = []
    
    # Order: Title, Affiliate, Website, Timestamps, Global Desc, Related, Keywords, Hashtags, Disclaimer
    description_parts.append(f"{title}\n")
    
    if SHOW_AFFILIATE:
        for i, p in enumerate(products):
            asin = p.get('asin', '')
            p_title = p.get('title', 'Product')
            link = f"https://www.amazon.com/dp/{asin}?tag={partner_tag}" if partner_tag else f"https://www.amazon.com/dp/{asin}"
            description_parts.append(f"✅ {i+1}. {p_title}\n👉 {link}\n")
    
    if WEBSITE_URL:
        site_url = WEBSITE_URL if WEBSITE_URL.startswith("http") else f"https://{WEBSITE_URL}"
        description_parts.append(f"\n🌐 Visit our website for more details: {site_url}\n")
        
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
            
    tags_prompt = f"Generate 15 comma-separated American English (US) tags for {keyword}. Output ONLY tags."
    raw_tags = call_llm(tags_prompt).replace("\n", ", ").replace("*", "").strip()
    t_list = [t.strip() for t in re.split(r'[,\n]', raw_tags) if t.strip()]
    final_tags = []
    seen = set()
    total_len = 0
    for t in t_list:
        t = re.sub(r'[^a-zA-Z0-9\s.-]', '', t).strip()
        if not t or t.lower() in seen: continue
        if total_len + len(t) < 450:
            final_tags.append(t)
            seen.add(t.lower())
            total_len += len(t)

    # Never ship an empty keyword list: fall back to the keyword itself plus
    # the product titles, which are always available.
    if not final_tags:
        print("[WARNING] LLM returned no tags; using keyword/product fallback.")
        fallback_terms = [keyword]
        for p in products:
            p_title = (p.get('title') or '').strip()
            if p_title:
                fallback_terms.append(p_title)
        for t in fallback_terms:
            t = re.sub(r'[^a-zA-Z0-9\s.-]', '', t).strip()
            if t and t.lower() not in seen and total_len + len(t) < 450:
                final_tags.append(t)
                seen.add(t.lower())
                total_len += len(t)

    tags_str = ", ".join(final_tags)
    
    if SHOW_KEYWORDS:
        description_parts.append(f"\nKeywords: {tags_str}\n")
        
    h_prompt = f"Generate 5 American English (US) hashtags for {keyword}. Output ONLY hashtags."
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

import requests
import re
import os
import json
import html
import sys
import csv
import io
import time
import threading
from datetime import datetime

# Fix for Windows Unicode printing errors
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        # Fallback for older python or specific environments
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add current folder to path so it can find metadata_generator and thumbnail_generator
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import subprocess
import glob
from concurrent.futures import ThreadPoolExecutor
# Not importing moviepy to keep it fast and dependency-free for rendering
# We still need edge_tts
import edge_tts
import shutil
import random
import metadata_generator
import thumbnail_generator
from PIL import Image

# Custom print that flushes immediately for real-time web logs
def print(*args, **kwargs):
    if 'flush' not in kwargs:
        kwargs['flush'] = True
    
    # Add timestamp [HH:MM:SS] to the beginning of the message
    timestamp = datetime.now().strftime("[%H:%M:%S]")
    if args:
        args = (f"{timestamp} {args[0]}",) + args[1:]
    else:
        args = (f"{timestamp}",)
        
    import builtins
    builtins.print(*args, **kwargs)

# Configuration for AI
LLM_SERVICE = "longcat" # "longcat", "gemini", or "openai"
LONGCAT_API_KEYS = []
LONGCAT_ENDPOINT = "https://api.longcat.chat/v1/chat/completions"
LONGCAT_MODEL = "longcat-flash"
GEMINI_API_KEYS = []
GEMINI_MODEL = "gemini-1.5-flash"
OPENAI_API_KEYS = []
OPENAI_MODEL = "gpt-4o-mini"
OPENROUTER_API_KEYS = []
OPENROUTER_MODEL = "google/gemini-2.0-flash-exp:free"
DEEPSEEK_API_KEYS = []
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_ENDPOINT = "https://api.deepseek.com/chat/completions"

# --- Custom LLM Providers -------------------------------------------------
# User-defined providers (any OpenAI-compatible or Gemini-style endpoint).
# Each entry is a dict:
#   {
#     "id": "river_ai",              # unique slug, used as llm_service value
#     "name": "River AI",            # display name
#     "api_type": "chat-completions",# chat-completions | gemini
#     "base_url": "https://api.river.ai/v1",
#     "api_keys": ["sk-..."],        # rotation list
#     "model": "deepseek-ai/DeepSeek-V4.1-Flash-1017",
#     "models": ["..."],             # optional list for the UI
#     "headers": {},                 # optional extra headers
#     "enabled": True,
#   }
CUSTOM_PROVIDERS = []

PARTNER_TAG = "your-tag-20"
# Channel-level settings. These are overridden per run by a channel profile
# (see apply_channel_profile) so each YouTube channel can have its own
# affiliate tag, channel URL, API key and website.
CHANNEL_URL = ""
YOUTUBE_API_KEY = ""
WEBSITE_URL = ""
USE_YEAR = True
USE_BEST = True
YEAR = "2026"

# TTS Configuration
TTS_SERVICE = "edge" # "edge", "elevenlabs", or "cartesia"
ELEVENLABS_API_KEY = ""
ELEVENLABS_VOICE_ID = "21m00Tcm4TlvDq8ikWAM" # Default Rachel (Stable ID)
AI33PRO_API_KEY = ""
AI33PRO_VOICE_ID = "Xb7hH8MSUJpSbSDYk0k2"
AI33PRO_MODEL_ID = "eleven_multilingual_v2"
CARTESIA_API_KEY = ""
CARTESIA_VOICE_ID = "a0e9987c-56f7-4141-9fa0-81932f79c20b"
CARTESIA_MODEL_ID = "sonic-english"
EDGE_VOICE = "en-US-AndrewNeural"
EDGE_RATE = "+0%"
EDGE_PITCH = "+0Hz"

# --- TTS Reliability Settings ---
# Microsoft's Edge TTS service intermittently closes a synthesis turn without
# sending any audio ("No audio was received"). This happens randomly, even for
# valid short inputs, and usually clears up within a minute or two. To keep
# videos from ending up with silent segments we retry with backoff and rotate
# voices, while pacing requests globally so parallel products do not hammer
# the service.
TTS_MAX_ATTEMPTS = 12           # Total synthesis attempts per segment
TTS_RETRY_BASE_DELAY = 1.2      # Seconds (exponential backoff base)
TTS_RETRY_MAX_DELAY = 12.0      # Max backoff between fast retries
TTS_RETRY_COOLDOWN_DELAY = 15.0 # Longer pause after repeated failures
TTS_MIN_REQUEST_INTERVAL = 0.30 # Global seconds between Edge TTS connections
TTS_MIN_VALID_BYTES = 1024      # Anything smaller is treated as a failed render
TTS_ATTEMPT_TIMEOUT_BASE = 45.0 # Seconds allowed for a very short line
TTS_ATTEMPT_TIMEOUT_PER_CHAR = 0.45  # Extra allowance per character of text
TTS_ATTEMPT_TIMEOUT_MAX = 240.0 # Hard ceiling for one synthesis attempt
TTS_VOICE_ROTATE_AFTER = 4      # Attempt number after which fallback voices are used
TTS_EDGE_FALLBACK_VOICES = [
    "en-US-EmmaNeural",
    # "en-US-AriaNeural",
    # "en-US-GuyNeural",
    # "en-US-AndrewNeural",
    # "en-US-JennyNeural",
    # "en-US-AvaNeural",
    # "en-US-BrianNeural",
]
# When every online attempt fails (service outage / 403 throttling) we still
# synthesise the line locally with the Windows speech engine so a video is
# never rendered with a missing voice-over.
TTS_OFFLINE_FALLBACK = True

# Branding/Visual Defaults (Can be overridden via settings.json)
LOGO_TEXT = "Top Picks"
INTRO_TEXT = "Discover the best products for your lifestyle. We've curated the top selections just for you."
OUTRO_TEXT = "Thanks for watching! Check the links in description to find these products on Amazon."
COLOR_INTRO_TITLE = "#FFFFFF"
COLOR_INTRO_BG = "#000000"
VAL_INTRO_BG_OPACITY = 0.5
ENABLE_INTRO_BG = True

COLOR_OUTRO_TITLE = "#FFFFFF"
COLOR_OUTRO_BG = "#000000"
VAL_OUTRO_BG_OPACITY = 0.5
ENABLE_OUTRO_BG = True

COLOR_PRODUCT_TITLE = "#FFFFFF"
COLOR_PRODUCT_BG = "#000000"
VAL_PRODUCT_BG_OPACITY = 0.8

COLOR_INTRO_OVERLAY_BG = "#000000"
VAL_INTRO_OVERLAY_OPACITY = 0.7
COLOR_OUTRO_OVERLAY_BG = "#000000"
VAL_OUTRO_OVERLAY_OPACITY = 0.7

COLOR_BLUEBAR = "#007bff"
COLOR_RANK_BG = "#FFD700"
COLOR_RANK_TEXT = "#000000"
ENABLE_RANK_SLIDE = True
ENABLE_RANK_BADGE = True
COLOR_LOGO_TEXT = "#000000"
COLOR_LOGO_BG = "#FFFFFF"
VAL_LOGO_BG_OPACITY = 0.6
COLOR_LINK_CHECK_TEXT = "#000000"
COLOR_LINK_CHECK_BG = "#FFFFFF"
INTRO_FONT = "Roboto-Regular.ttf"
OUTRO_FONT = "Roboto-Regular.ttf"

# Thumbnail Defaults
COLOR_THUMB_TEXT_TOP = "#facc15"
COLOR_THUMB_TEXT_BOT = "#FFFFFF"
COLOR_THUMB_TEXT_BG = "#000000"
VAL_THUMB_TEXT_BG_OPACITY = 0.9
THUMB_FONT = "Roboto-Bold.ttf"
THUMBNAIL_METHOD = "standard"
THUMB_USE_TOP = True
THUMB_USE_YEAR = True
COLOR_THUMB_YEAR_BG = "#16a34a"
COLOR_THUMB_YEAR_TEXT = "#ffffff"

# Thumbnail Overlay & Glow
COLOR_THUMB_OVERLAY = "#000000"
VAL_THUMB_OVERLAY_OPACITY = 0.4
VAL_THUMB_BG_BLUR = 15.0
COLOR_THUMB_GLOW = "#FFFFFF"
VAL_THUMB_GLOW_RADIUS = 1.0
VAL_THUMB_GLOW_OPACITY = 0.8
REMBG_MODEL = "birefnet-general"

# --- Shorts / Reels (9:16) Thumbnail Defaults ---
# Completely separate from the landscape thumb_* settings above so that
# Shorts tuning can never regress the 1280x720 thumbnail design.
SHORTS_THUMB_ENABLED = True
SHORTS_THUMB_TEMPLATE = "auto"          # auto | hero | split | grid | spotlight
SHORTS_THUMB_BG_FOLDER = "shorts_bg_img"
SHORTS_THUMB_USE_AVATAR = True          # on/off toggle in Settings
SHORTS_THUMB_SHOW_YEAR = True
SHORTS_THUMB_ACCENT_MODE = "auto"       # auto | fixed
SHORTS_THUMB_ACCENT_COLOR = "#007bff"
SHORTS_THUMB_TEXT_PRIMARY = "#ffffff"
SHORTS_THUMB_TEXT_HIGHLIGHT = "#fbff00"
SHORTS_THUMB_TEXT_BG = "#000000"
SHORTS_THUMB_TEXT_BG_OPACITY = 0.0      # 0 = modern outlined text (no boxes)
SHORTS_THUMB_TEXT_OUTLINE = 10
SHORTS_THUMB_OVERLAY_OPACITY = 0.35
SHORTS_THUMB_BG_BLUR = 12.0
SHORTS_THUMB_GLOW_COLOR = "#ffffff"
SHORTS_THUMB_GLOW_RADIUS = 1.0
SHORTS_THUMB_GLOW_OPACITY = 0.35
SHORTS_THUMB_FONT = "Roboto_Condensed-Black.ttf"
SHORTS_THUMB_MAX_WORDS = 6
SHORTS_THUMB_VARIATION_SALT = ""
SHORTS_THUMB_DUAL_16X9 = True
# Which engine builds the 9:16 thumbnail: "canvas" (PIL, fast) or
# "google_labs" (AI via Playwright, slower but far more striking).
SHORTS_THUMB_METHOD = "canvas"

ACTIVE_TRANSITIONS = ["fade", "wipeleft", "wiperight", "wipeup", "wipedown", "slideleft", "slideright", "slideup", "slidedown", "circlecrop", "rectcrop", "distance", "fadeblack", "fadewhite", "radial", "smoothleft", "smoothright", "smoothup", "smoothdown", "circleopen", "circleclose", "vertopen", "vertclose", "horzopen", "horzclose", "dissolve", "pixelize", "diagtl", "diagtr", "diagbl", "diagbr", "hlslice"]
SHORTS_MODE = False

# --- Shorts media pacing --------------------------------------------------
# Shorts uses fewer, longer shots than the landscape video so the viewer can
# actually see each product. With 8 images at 5s each the slideshow flashed
# past; these values give every shot a comfortable dwell time.
SHORTS_MAX_IMAGES = 3          # images downloaded/used per product
SHORTS_IMAGE_DURATION = 3.2    # seconds each image stays on screen
SHORTS_VIDEO_SEGMENT = 4.5     # seconds per video clip slice
SHORTS_TRANSITION = 0.6        # cross-fade length between shots

# --- Channel Profiles -----------------------------------------------------
# Each profile carries the branding for one YouTube channel: partner tag,
# channel URL, logo, intro clip and every colour/font used by the intro,
# product, outro and branding slides. Selecting a profile overrides the
# global defaults below, so one installation can serve several channels.
CHANNEL_PROFILES = []
ACTIVE_PROFILE = ""
INTRO_CLIP_FILE = "intro_clip.mp4"

# Keys a profile may override. Anything not listed here stays global.
PROFILE_STYLE_KEYS = [
    "logo_text", "intro_text", "outro_text",
    "intro_title_color", "intro_title_bg_color", "intro_title_bg_opacity",
    "intro_title_bg_enable", "intro_overlay_bg_color", "intro_overlay_opacity",
    "intro_font",
    "outro_title_color", "outro_title_bg_color", "outro_title_bg_opacity",
    "outro_title_bg_enable", "outro_overlay_bg_color", "outro_overlay_opacity",
    "outro_font",
    "product_title_color", "product_bg_color", "product_bg_opacity",
    "bluebar_color", "rank_bg_color", "rank_text_color",
    "enable_rank_slide", "enable_rank_badge",
    "logo_text_color", "logo_bg_color", "logo_bg_opacity",
    "link_check_text_color", "link_check_bg_color",
]


def get_channel_profile(profile_id):
    """Returns the profile dict for ``profile_id`` (or None)."""
    if not profile_id:
        return None
    for prof in CHANNEL_PROFILES:
        if str(prof.get('id', '')).strip().lower() == str(profile_id).strip().lower():
            return prof
    return None


def apply_channel_profile(profile_id):
    """Overrides the global branding variables with a profile's values.

    Returns the profile dict that was applied, or None when the id is unknown.
    Unknown or missing keys keep their global value, so a partial profile is
    always safe.
    """
    global PARTNER_TAG, CHANNEL_URL, YOUTUBE_API_KEY, WEBSITE_URL
    global LOGO_TEXT, INTRO_TEXT, OUTRO_TEXT
    global COLOR_INTRO_TITLE, COLOR_INTRO_BG, VAL_INTRO_BG_OPACITY, ENABLE_INTRO_BG
    global COLOR_INTRO_OVERLAY_BG, VAL_INTRO_OVERLAY_OPACITY, INTRO_FONT
    global COLOR_OUTRO_TITLE, COLOR_OUTRO_BG, VAL_OUTRO_BG_OPACITY, ENABLE_OUTRO_BG
    global COLOR_OUTRO_OVERLAY_BG, VAL_OUTRO_OVERLAY_OPACITY, OUTRO_FONT
    global COLOR_PRODUCT_TITLE, COLOR_PRODUCT_BG, VAL_PRODUCT_BG_OPACITY
    global COLOR_BLUEBAR, COLOR_RANK_BG, COLOR_RANK_TEXT
    global ENABLE_RANK_SLIDE, ENABLE_RANK_BADGE
    global COLOR_LOGO_TEXT, COLOR_LOGO_BG, VAL_LOGO_BG_OPACITY
    global COLOR_LINK_CHECK_TEXT, COLOR_LINK_CHECK_BG
    global INTRO_CLIP_FILE, ACTIVE_PROFILE

    prof = get_channel_profile(profile_id)
    if not prof:
        return None

    ACTIVE_PROFILE = prof.get('id', '')

    # Simple string fields
    if prof.get('partner_tag'):
        PARTNER_TAG = prof['partner_tag']
    if prof.get('channel_url'):
        CHANNEL_URL = prof['channel_url']
    if prof.get('youtube_api_key'):
        YOUTUBE_API_KEY = prof['youtube_api_key']
    if prof.get('website_url') is not None:
        WEBSITE_URL = prof['website_url']
    if prof.get('intro_clip'):
        INTRO_CLIP_FILE = prof['intro_clip']

    # Style overrides (colours, fonts, toggles)
    style = prof.get('style') or {}
    for key in PROFILE_STYLE_KEYS:
        if key not in style:
            continue
        val = style[key]
        if key == 'logo_text':
            LOGO_TEXT = val
        elif key == 'intro_text':
            INTRO_TEXT = val
        elif key == 'outro_text':
            OUTRO_TEXT = val
        elif key == 'intro_title_color':
            COLOR_INTRO_TITLE = val
        elif key == 'intro_title_bg_color':
            COLOR_INTRO_BG = val
        elif key == 'intro_title_bg_opacity':
            VAL_INTRO_BG_OPACITY = float(val)
        elif key == 'intro_title_bg_enable':
            ENABLE_INTRO_BG = bool(val)
        elif key == 'intro_overlay_bg_color':
            COLOR_INTRO_OVERLAY_BG = val
        elif key == 'intro_overlay_opacity':
            VAL_INTRO_OVERLAY_OPACITY = float(val)
        elif key == 'intro_font':
            INTRO_FONT = val
        elif key == 'outro_title_color':
            COLOR_OUTRO_TITLE = val
        elif key == 'outro_title_bg_color':
            COLOR_OUTRO_BG = val
        elif key == 'outro_title_bg_opacity':
            VAL_OUTRO_BG_OPACITY = float(val)
        elif key == 'outro_title_bg_enable':
            ENABLE_OUTRO_BG = bool(val)
        elif key == 'outro_overlay_bg_color':
            COLOR_OUTRO_OVERLAY_BG = val
        elif key == 'outro_overlay_opacity':
            VAL_OUTRO_OVERLAY_OPACITY = float(val)
        elif key == 'outro_font':
            OUTRO_FONT = val
        elif key == 'product_title_color':
            COLOR_PRODUCT_TITLE = val
        elif key == 'product_bg_color':
            COLOR_PRODUCT_BG = val
        elif key == 'product_bg_opacity':
            VAL_PRODUCT_BG_OPACITY = float(val)
        elif key == 'bluebar_color':
            COLOR_BLUEBAR = val
        elif key == 'rank_bg_color':
            COLOR_RANK_BG = val
        elif key == 'rank_text_color':
            COLOR_RANK_TEXT = val
        elif key == 'enable_rank_slide':
            ENABLE_RANK_SLIDE = bool(val)
        elif key == 'enable_rank_badge':
            ENABLE_RANK_BADGE = bool(val)
        elif key == 'logo_text_color':
            COLOR_LOGO_TEXT = val
        elif key == 'logo_bg_color':
            COLOR_LOGO_BG = val
        elif key == 'logo_bg_opacity':
            VAL_LOGO_BG_OPACITY = float(val)
        elif key == 'link_check_text_color':
            COLOR_LINK_CHECK_TEXT = val
        elif key == 'link_check_bg_color':
            COLOR_LINK_CHECK_BG = val

    print(f"[PROFILE] Applied channel profile '{prof.get('name', ACTIVE_PROFILE)}'")
    return prof


def load_settings_from_external():
    """Loads configuration from web_app/settings.json if it exists."""
    global LLM_SERVICE, LONGCAT_API_KEYS, LONGCAT_ENDPOINT, LONGCAT_MODEL, PARTNER_TAG
    global CHANNEL_URL, YOUTUBE_API_KEY, WEBSITE_URL
    global GEMINI_API_KEYS, GEMINI_MODEL, OPENAI_API_KEYS, OPENAI_MODEL, OPENROUTER_API_KEYS, OPENROUTER_MODEL, DEEPSEEK_API_KEYS, DEEPSEEK_MODEL, DEEPSEEK_ENDPOINT
    global CUSTOM_PROVIDERS
    global USE_YEAR, USE_BEST, YEAR
    global TTS_SERVICE, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, AI33PRO_API_KEY, AI33PRO_VOICE_ID, AI33PRO_MODEL_ID, CARTESIA_API_KEY, CARTESIA_VOICE_ID, CARTESIA_MODEL_ID, EDGE_VOICE, EDGE_RATE, EDGE_PITCH
    global LOGO_TEXT, INTRO_TEXT, OUTRO_TEXT, COLOR_INTRO_TITLE, COLOR_INTRO_BG, VAL_INTRO_BG_OPACITY, ENABLE_INTRO_BG, COLOR_OUTRO_TITLE, COLOR_OUTRO_BG, VAL_OUTRO_BG_OPACITY, ENABLE_OUTRO_BG, COLOR_PRODUCT_TITLE
    global COLOR_PRODUCT_BG, VAL_PRODUCT_BG_OPACITY
    global COLOR_INTRO_OVERLAY_BG, VAL_INTRO_OVERLAY_OPACITY, COLOR_OUTRO_OVERLAY_BG, VAL_OUTRO_OVERLAY_OPACITY, COLOR_BLUEBAR, COLOR_RANK_BG, COLOR_RANK_TEXT, ENABLE_RANK_SLIDE, ENABLE_RANK_BADGE
    global COLOR_LOGO_TEXT, COLOR_LOGO_BG, VAL_LOGO_BG_OPACITY, COLOR_LINK_CHECK_TEXT, COLOR_LINK_CHECK_BG
    global INTRO_FONT, OUTRO_FONT
    global COLOR_THUMB_TEXT_TOP, COLOR_THUMB_TEXT_BOT, COLOR_THUMB_TEXT_BG, VAL_THUMB_TEXT_BG_OPACITY, THUMB_FONT, THUMBNAIL_METHOD, THUMB_USE_TOP, THUMB_USE_YEAR, COLOR_THUMB_YEAR_BG, COLOR_THUMB_YEAR_TEXT
    global COLOR_THUMB_OVERLAY, VAL_THUMB_OVERLAY_OPACITY, VAL_THUMB_BG_BLUR, COLOR_THUMB_GLOW, VAL_THUMB_GLOW_RADIUS, VAL_THUMB_GLOW_OPACITY, REMBG_MODEL
    global SHORTS_THUMB_ENABLED, SHORTS_THUMB_TEMPLATE, SHORTS_THUMB_BG_FOLDER, SHORTS_THUMB_USE_AVATAR
    global SHORTS_THUMB_SHOW_YEAR, SHORTS_THUMB_ACCENT_MODE, SHORTS_THUMB_ACCENT_COLOR
    global SHORTS_THUMB_TEXT_PRIMARY, SHORTS_THUMB_TEXT_HIGHLIGHT, SHORTS_THUMB_TEXT_BG
    global SHORTS_THUMB_TEXT_BG_OPACITY, SHORTS_THUMB_OVERLAY_OPACITY, SHORTS_THUMB_BG_BLUR
    global SHORTS_THUMB_TEXT_OUTLINE
    global SHORTS_THUMB_GLOW_COLOR, SHORTS_THUMB_GLOW_RADIUS, SHORTS_THUMB_GLOW_OPACITY
    global SHORTS_THUMB_FONT, SHORTS_THUMB_MAX_WORDS, SHORTS_THUMB_VARIATION_SALT, SHORTS_THUMB_DUAL_16X9
    global SHORTS_THUMB_METHOD
    global CHANNEL_PROFILES, ACTIVE_PROFILE, INTRO_CLIP_FILE
    global ACTIVE_TRANSITIONS, SHORTS_MODE
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    settings_path = os.path.join(project_root, 'web_app', 'settings.json')
    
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

                ok = s.get('openai_api_key', "")
                if ok:
                    OPENAI_API_KEYS = [k.strip() for k in ok.split('\n') if k.strip()]
                OPENAI_MODEL = s.get('openai_model', OPENAI_MODEL)

                ork = s.get('openrouter_api_key', "")
                if ork:
                    OPENROUTER_API_KEYS = [k.strip() for k in ork.split('\n') if k.strip()]
                OPENROUTER_MODEL = s.get('openrouter_model', OPENROUTER_MODEL)

                dk = s.get('deepseek_api_key', "")
                if dk:
                    DEEPSEEK_API_KEYS = [k.strip() for k in dk.split('\n') if k.strip()]
                DEEPSEEK_MODEL = s.get('deepseek_model', DEEPSEEK_MODEL)
                DEEPSEEK_ENDPOINT = s.get('deepseek_endpoint', DEEPSEEK_ENDPOINT)

                # Custom providers (user-defined, any OpenAI-compatible API)
                raw_providers = s.get('custom_providers', [])
                if isinstance(raw_providers, list):
                    CUSTOM_PROVIDERS = [p for p in raw_providers if isinstance(p, dict)]
                    enabled = [p for p in CUSTOM_PROVIDERS if p.get('enabled', True)]
                    if CUSTOM_PROVIDERS:
                        print(f"[SYSTEM] Loaded {len(CUSTOM_PROVIDERS)} custom provider(s) "
                              f"({len(enabled)} enabled)")

                PARTNER_TAG = s.get('partner_tag', PARTNER_TAG)
                CHANNEL_URL = s.get('channel_url', CHANNEL_URL)
                YOUTUBE_API_KEY = s.get('youtube_api_key', YOUTUBE_API_KEY)
                WEBSITE_URL = s.get('website_url', WEBSITE_URL)
                USE_YEAR = s.get('use_year', USE_YEAR)
                USE_BEST = s.get('use_best', USE_BEST)
                YEAR = str(s.get('year', YEAR))
                
                # TTS
                TTS_SERVICE = s.get('tts_service', TTS_SERVICE)
                ELEVENLABS_API_KEY = s.get('elevenlabs_api_key', ELEVENLABS_API_KEY)
                ELEVENLABS_VOICE_ID = s.get('elevenlabs_voice_id', ELEVENLABS_VOICE_ID)
                AI33PRO_API_KEY = s.get('ai33pro_api_key', AI33PRO_API_KEY)
                AI33PRO_VOICE_ID = s.get('ai33pro_voice_id', AI33PRO_VOICE_ID)
                AI33PRO_MODEL_ID = s.get('ai33pro_model_id', AI33PRO_MODEL_ID)
                CARTESIA_API_KEY = s.get('cartesia_api_key', CARTESIA_API_KEY)
                CARTESIA_VOICE_ID = s.get('cartesia_voice_id', CARTESIA_VOICE_ID)
                CARTESIA_MODEL_ID = s.get('cartesia_model_id', CARTESIA_MODEL_ID)
                EDGE_VOICE = s.get('edge_voice', EDGE_VOICE)
                EDGE_RATE = s.get('edge_rate', EDGE_RATE)
                EDGE_PITCH = s.get('edge_pitch', EDGE_PITCH)

                LOGO_TEXT = s.get('logo_text', LOGO_TEXT)
                INTRO_TEXT = s.get('intro_text', INTRO_TEXT)
                OUTRO_TEXT = s.get('outro_text', OUTRO_TEXT)
                
                # Visuals
                COLOR_INTRO_TITLE = s.get('intro_title_color', COLOR_INTRO_TITLE)
                COLOR_INTRO_BG = s.get('intro_title_bg_color', COLOR_INTRO_BG)
                VAL_INTRO_BG_OPACITY = float(s.get('intro_title_bg_opacity', VAL_INTRO_BG_OPACITY))
                ENABLE_INTRO_BG = s.get('intro_title_bg_enable', ENABLE_INTRO_BG)
                
                COLOR_OUTRO_TITLE = s.get('outro_title_color', COLOR_OUTRO_TITLE)
                COLOR_OUTRO_BG = s.get('outro_title_bg_color', COLOR_OUTRO_BG)
                VAL_OUTRO_BG_OPACITY = float(s.get('outro_title_bg_opacity', VAL_OUTRO_BG_OPACITY))
                ENABLE_OUTRO_BG = s.get('outro_title_bg_enable', ENABLE_OUTRO_BG)

                COLOR_PRODUCT_TITLE = s.get('product_title_color', COLOR_PRODUCT_TITLE)
                COLOR_PRODUCT_BG = s.get('product_bg_color', COLOR_PRODUCT_BG)
                VAL_PRODUCT_BG_OPACITY = float(s.get('product_bg_opacity', VAL_PRODUCT_BG_OPACITY))
                COLOR_INTRO_OVERLAY_BG = s.get('intro_overlay_bg_color', COLOR_INTRO_OVERLAY_BG)
                VAL_INTRO_OVERLAY_OPACITY = float(s.get('intro_overlay_opacity', VAL_INTRO_OVERLAY_OPACITY))
                COLOR_OUTRO_OVERLAY_BG = s.get('outro_overlay_bg_color', COLOR_OUTRO_OVERLAY_BG)
                VAL_OUTRO_OVERLAY_OPACITY = float(s.get('outro_overlay_opacity', VAL_OUTRO_OVERLAY_OPACITY))
                COLOR_BLUEBAR = s.get('bluebar_color', COLOR_BLUEBAR)
                COLOR_RANK_BG = s.get('rank_bg_color', COLOR_RANK_BG)
                COLOR_RANK_TEXT = s.get('rank_text_color', COLOR_RANK_TEXT)
                ENABLE_RANK_SLIDE = s.get('enable_rank_slide', True)
                ENABLE_RANK_BADGE = s.get('enable_rank_badge', True)
                COLOR_LOGO_TEXT = s.get('logo_text_color', COLOR_LOGO_TEXT)
                COLOR_LOGO_BG = s.get('logo_bg_color', COLOR_LOGO_BG)
                VAL_LOGO_BG_OPACITY = float(s.get('logo_bg_opacity', VAL_LOGO_BG_OPACITY))
                COLOR_LINK_CHECK_TEXT = s.get('link_check_text_color', COLOR_LINK_CHECK_TEXT)
                COLOR_LINK_CHECK_BG = s.get('link_check_bg_color', COLOR_LINK_CHECK_BG)
                INTRO_FONT = s.get('intro_font', INTRO_FONT)
                OUTRO_FONT = s.get('outro_font', OUTRO_FONT)

                # Thumbnail Style Loading
                COLOR_THUMB_TEXT_TOP = s.get('thumb_text_top', COLOR_THUMB_TEXT_TOP)
                COLOR_THUMB_TEXT_BOT = s.get('thumb_text_bot', COLOR_THUMB_TEXT_BOT)
                COLOR_THUMB_TEXT_BG = s.get('thumb_text_bg_color', COLOR_THUMB_TEXT_BG)
                VAL_THUMB_TEXT_BG_OPACITY = float(s.get('thumb_text_bg_opacity', VAL_THUMB_TEXT_BG_OPACITY))
                THUMB_FONT = s.get('thumb_font', THUMB_FONT)

                # Thumbnail Overlay & Glow Loading
                COLOR_THUMB_OVERLAY = s.get('thumb_overlay_color', COLOR_THUMB_OVERLAY)
                VAL_THUMB_OVERLAY_OPACITY = float(s.get('thumb_overlay_opacity', VAL_THUMB_OVERLAY_OPACITY))
                VAL_THUMB_BG_BLUR = float(s.get('thumb_bg_blur', VAL_THUMB_BG_BLUR))
                COLOR_THUMB_GLOW = s.get('thumb_glow_color', COLOR_THUMB_GLOW)
                VAL_THUMB_GLOW_RADIUS = float(s.get('thumb_glow_radius', VAL_THUMB_GLOW_RADIUS))
                VAL_THUMB_GLOW_OPACITY = float(s.get('thumb_glow_opacity', VAL_THUMB_GLOW_OPACITY))
                REMBG_MODEL = s.get('rembg_model', REMBG_MODEL)
                SHORTS_MODE = s.get('shorts_mode', False)
                THUMBNAIL_METHOD = s.get('thumbnail_method', THUMBNAIL_METHOD)
                THUMB_USE_TOP = s.get('thumb_use_top', True)
                THUMB_USE_YEAR = s.get('thumb_use_year', True)
                COLOR_THUMB_YEAR_BG = s.get('thumb_year_bg_color', COLOR_THUMB_YEAR_BG)
                COLOR_THUMB_YEAR_TEXT = s.get('thumb_year_text_color', COLOR_THUMB_YEAR_TEXT)

                # Shorts / Reels (9:16) thumbnail settings (separate namespace)
                SHORTS_THUMB_ENABLED = s.get('shorts_thumb_enabled', SHORTS_THUMB_ENABLED)
                SHORTS_THUMB_TEMPLATE = s.get('shorts_thumb_template', SHORTS_THUMB_TEMPLATE)
                SHORTS_THUMB_BG_FOLDER = s.get('shorts_thumb_bg_folder', SHORTS_THUMB_BG_FOLDER)
                SHORTS_THUMB_USE_AVATAR = s.get('shorts_thumb_use_avatar', SHORTS_THUMB_USE_AVATAR)
                SHORTS_THUMB_SHOW_YEAR = s.get('shorts_thumb_show_year', SHORTS_THUMB_SHOW_YEAR)
                SHORTS_THUMB_ACCENT_MODE = s.get('shorts_thumb_accent_mode', SHORTS_THUMB_ACCENT_MODE)
                SHORTS_THUMB_ACCENT_COLOR = s.get('shorts_thumb_accent_color', SHORTS_THUMB_ACCENT_COLOR)
                SHORTS_THUMB_TEXT_PRIMARY = s.get('shorts_thumb_text_primary', SHORTS_THUMB_TEXT_PRIMARY)
                SHORTS_THUMB_TEXT_HIGHLIGHT = s.get('shorts_thumb_text_highlight', SHORTS_THUMB_TEXT_HIGHLIGHT)
                SHORTS_THUMB_TEXT_BG = s.get('shorts_thumb_text_bg', SHORTS_THUMB_TEXT_BG)
                SHORTS_THUMB_TEXT_BG_OPACITY = float(s.get('shorts_thumb_text_bg_opacity', SHORTS_THUMB_TEXT_BG_OPACITY))
                SHORTS_THUMB_TEXT_OUTLINE = int(s.get('shorts_thumb_text_outline', SHORTS_THUMB_TEXT_OUTLINE))
                SHORTS_THUMB_OVERLAY_OPACITY = float(s.get('shorts_thumb_overlay_opacity', SHORTS_THUMB_OVERLAY_OPACITY))
                SHORTS_THUMB_BG_BLUR = float(s.get('shorts_thumb_bg_blur', SHORTS_THUMB_BG_BLUR))
                SHORTS_THUMB_GLOW_COLOR = s.get('shorts_thumb_glow_color', SHORTS_THUMB_GLOW_COLOR)
                SHORTS_THUMB_GLOW_RADIUS = float(s.get('shorts_thumb_glow_radius', SHORTS_THUMB_GLOW_RADIUS))
                SHORTS_THUMB_GLOW_OPACITY = float(s.get('shorts_thumb_glow_opacity', SHORTS_THUMB_GLOW_OPACITY))
                SHORTS_THUMB_FONT = s.get('shorts_thumb_font', SHORTS_THUMB_FONT)
                SHORTS_THUMB_MAX_WORDS = int(s.get('shorts_thumb_max_words', SHORTS_THUMB_MAX_WORDS))
                SHORTS_THUMB_VARIATION_SALT = s.get('shorts_thumb_variation_salt', SHORTS_THUMB_VARIATION_SALT)
                SHORTS_THUMB_DUAL_16X9 = s.get('shorts_thumb_dual_16x9', SHORTS_THUMB_DUAL_16X9)
                SHORTS_THUMB_METHOD = s.get('shorts_thumb_method', SHORTS_THUMB_METHOD)

                # Channel profiles (per-channel branding)
                raw_profiles = s.get('channel_profiles', [])
                if isinstance(raw_profiles, list):
                    CHANNEL_PROFILES = [p for p in raw_profiles if isinstance(p, dict) and p.get('id')]
                    if CHANNEL_PROFILES:
                        print(f"[SYSTEM] Loaded {len(CHANNEL_PROFILES)} channel profile(s)")
                
                at = s.get('active_transitions', [])
                if at and isinstance(at, list):
                    ACTIVE_TRANSITIONS = at
                
                print(f"[SYSTEM] Settings loaded successfully from {settings_path}")
                print(f"[DEBUG] Thumb Style - Overlay: {COLOR_THUMB_OVERLAY}, Glow: {COLOR_THUMB_GLOW}, Font: {THUMB_FONT}")
                print(f"[DEBUG] Intro Title Color: {COLOR_INTRO_TITLE}, Font: {INTRO_FONT}")
                print(f"[DEBUG] Intro Overlay Color: {COLOR_INTRO_OVERLAY_BG}, Box BG: {COLOR_INTRO_BG}")
        except Exception as e:
            print(f"Error loading settings.json: {e}")

# Call immediately
load_settings_from_external()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

import shutil

# --- FFmpeg Helpers ---

import shutil
import glob
import textwrap

def setup_font(font_type="regular", bold=None):
    """Ensures font is available in app_files. font_type can be 'intro', 'outro', 'rank', 'regular', 'bold'"""
    global INTRO_FONT, OUTRO_FONT
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Backward compatibility for bold parameter
    if bold is not None:
        font_type = "bold" if bold else "regular"
    
    # Check custom fonts first (only for intro/outro)
    if font_type == "intro" and INTRO_FONT:
        f_name = str(INTRO_FONT).strip()
        font_path = os.path.join(script_dir, f_name)
        if os.path.exists(font_path):
            return font_path
    elif font_type == "outro" and OUTRO_FONT:
        f_name = str(OUTRO_FONT).strip()
        font_path = os.path.join(script_dir, f_name)
        if os.path.exists(font_path):
            return font_path
    
    # Default fonts
    if font_type in ["intro", "outro", "rank", "bold"]:
        font_name = "Roboto-Bold.ttf"
    else:
        font_name = "Roboto-Regular.ttf"
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    font_target_path = os.path.join(script_dir, font_name)
    
    if not os.path.exists(font_target_path):
        # Roboto is usually not a system font on Windows, so we'll try to find it 
        # but fallback to Arial if not found
        source_font = "Roboto-Bold.ttf" if font_type in ["intro", "outro", "rank", "bold"] else "Roboto-Regular.ttf"
        fallback_font = "arialbd.ttf" if font_type in ["intro", "outro", "rank", "bold"] else "arial.ttf"
        
        # Try local first, then user fonts, then system fonts
        user_fonts = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts')
        system_fonts = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
        
        possible_paths = [
            os.path.join(user_fonts, source_font),
            os.path.join(system_fonts, source_font),
            os.path.join(system_fonts, fallback_font)
        ]
        for p in possible_paths:
            if os.path.exists(p):
                try:
                    shutil.copy(p, font_target_path)
                    break
                except: pass
    
    return font_target_path if os.path.exists(font_target_path) else "arial"



def get_audio_duration(file_path):
    """Get duration of audio file using ffprobe."""
    if not os.path.exists(file_path):
        return 0
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration", 
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return float(result.stdout.strip())
    except:
        return 3.0 # Default fallback

def check_video_is_landscape(file_path):
    """Checks if video dimensions are landscape (width >= height). Returns (is_landscape, width, height)."""
    if not os.path.exists(file_path):
        return True, 0, 0
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=s=x:p=0", file_path
    ]
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
        out = result.stdout.strip()
        if out and 'x' in out:
            parts = out.split('x')
            w = int(parts[0])
            h = int(parts[1])
            return (w >= h), w, h
    except Exception as e:
        print(f"[VIDEO PROBE] Warning: {e}")
    return True, 0, 0

def format_timestamp(seconds):
    """Formats seconds into M:SS or H:MM:SS."""
    seconds = int(seconds)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"

def run_ffmpeg(cmd_args):
    """Run an ffmpeg command."""
    # print("Running:", " ".join(cmd_args))
    try:
        # Use errors='replace' and handle potential encoding issues on Windows
        subprocess.run(cmd_args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg Error: {e.stderr}")
        raise e

def apply_seo_metadata(file_path, keyword, tags_str, title_str):
    """Applies SEO metadata to a file (video or image) for Windows Properties."""
    if not os.path.exists(file_path):
        return
    
    # Process tags: keyword + 5-6 relevant tags
    tags_list = [t.strip() for t in tags_str.split(',') if t.strip()]
    keyword_tags = [keyword] + tags_list[:6]
    # Windows Explorer prefers semicolon-separated tags for the "Tags" field
    final_tags = "; ".join(keyword_tags)

    if file_path.lower().endswith('.mp4'):
        # MP4 Metadata mapping for Windows properties using FFmpeg
        # Title -> title
        # Subtitle -> subject
        # Rating -> rating (100 = 5 stars)
        # Tags -> genre / tags
        # Comments -> comment
        temp_output = file_path + "_meta.mp4"
        cmd = [
            "ffmpeg", "-y", "-i", file_path,
            "-metadata", f"title={keyword}",         # Windows: Title
            "-metadata", f"subject={keyword}",       # Windows: Subtitle
            "-metadata", f"description={keyword}",   # Windows: Subtitle fallback
            "-metadata", f"comment={title_str}",     # Windows: Comments
            "-metadata", f"genre={final_tags}",      # Windows: Tags
            "-metadata", f"tags={final_tags}",       # Windows: Tags fallback
            "-metadata", "rating=100",               # Windows: Rating (5 stars)
            "-c", "copy",
            temp_output
        ]
        try:
            run_ffmpeg(cmd)
            if os.path.exists(temp_output):
                time.sleep(1) # Wait for file lock release
                os.replace(temp_output, file_path)
                print(f"[SEO] Applied video metadata to {os.path.basename(file_path)}")
        except Exception as e:
            print(f"[SEO] Video Metadata Error: {e}")
            if os.path.exists(temp_output):
                try: os.remove(temp_output)
                except: pass
                
    elif file_path.lower().endswith(('.jpg', '.jpeg')):
        # JPEG Metadata for Windows Properties using PIL (Exif XP Tags)
        try:
            # We use a temporary path because PIL can't save to the same file while open
            temp_img_path = file_path + "_temp.jpg"
            with Image.open(file_path) as img:
                exif = img.getexif()
                # Windows-specific EXIF tags (XPTitle, XPSubject, XPKeywords, XPComment)
                # These must be encoded as UTF-16LE.
                exif[0x9c9b] = keyword.encode('utf-16le')    # XPTitle -> Title
                exif[0x9c9f] = keyword.encode('utf-16le')    # XPSubject -> Subject/Subtitle
                exif[0x9c9e] = final_tags.encode('utf-16le') # XPKeywords -> Tags
                exif[0x9c9c] = title_str.encode('utf-16le')  # XPComment -> Comments
                exif[0x4746] = 5                             # Rating -> 5 Stars
                
                # Save with metadata
                img.save(temp_img_path, exif=exif, quality=95, subsampling=0)
            
            time.sleep(0.5)
            os.replace(temp_img_path, file_path)
            print(f"[SEO] Applied thumbnail metadata to {os.path.basename(file_path)}")
        except Exception as e:
            print(f"[SEO] Thumbnail Metadata Error: {e}")
            if os.path.exists(temp_img_path):
                try: os.remove(temp_img_path)
                except: pass

def sanitize_text(text):
    """Sanitize text for FFmpeg drawtext."""
    if not text: return ""
    # Remove chars that crash FFmpeg drawtext or file paths
    # We remove ' and : and replace \ with space
    text = text.replace("'", "").replace('"', '').replace(":", " ").replace("\\", " ")
    # Escape % for FFmpeg
    text = text.replace("%", "%%")
    # Escape for filter strings (double escaping for backslashes if any remain)
    text = text.replace(":", "\\:").replace("'", "")
    return text.strip()

def escape_path(path):
    """Escape path for FFmpeg filter values (like fontfile) on Windows."""
    if not path: return ""
    # Ensure absolute path with forward slashes
    path = os.path.abspath(path).replace('\\', '/')
    # FFmpeg drawtext on Windows needs colon escaped
    path = path.replace(':', '\\:')
    # Escape single quotes
    path = path.replace("'", "\\'")
    return path

def title_case(text):
    """Capitalize words except for common prepositions and conjunctions."""
    exceptions = ["of", "in", "and", "for", "with", "without", "at", "on", "to", "by", "a", "an", "the", "from"]
    words = text.split()
    result = []
    for i, word in enumerate(words):
        # Always capitalize the first word, otherwise check exceptions
        if i == 0 or word.lower() not in exceptions:
            result.append(word.capitalize())
        else:
            result.append(word.lower())
    return " ".join(result)

def fit_and_pad_filter(w=1280, h=720):
    if SHORTS_MODE:
        w, h = 720, 1280
    return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1"

def create_text_slide_ffmpeg(text, audio_path, output_path, bg_path=None, is_intro=False, is_rank=False, branding_filters=None):
    """Creates a text slide using FFmpeg with image or video background."""
    audio_dur = get_audio_duration(audio_path)
    # Ensure the slide is visible for at least 3 seconds so it doesn't skip/jump
    # Increased min_dur for rank slides to make them stay longer
    extra_time = 0.1 if is_rank else 1.0
    min_dur = 0.6 if is_rank else 2.2
    duration = max(audio_dur + extra_time, min_dur)
    
    clean_text = sanitize_text(text)
    if is_intro:
        clean_text = clean_text.upper()
    
    # Wrap text for non-rank slides (Intro/Outro) to prevent overflow
    if not is_rank:
        # Wrap for aspect ratio: tighter for 9:16 Shorts, slightly more for 16:9 Normal
        # Reduce wrap width to avoid overflowing screen edges
        wrap_w = 25 if SHORTS_MODE else 45
        # NEW: Handle multi-line headers without speech
        # If the text is a known header, we ensure it looks clean
        is_h = any(h.lower() in text.lower() for h in ["Key Features", "Performance", "Pros & Cons", "Final Verdict"])
        if is_h:
             clean_text = text.strip().upper()
             wrap_w = 35 # Force tighter wrap for headers to look more like a title
        
        wrapped = textwrap.wrap(clean_text, width=wrap_w)
        clean_text = "\\\n".join(wrapped)
    
    # Determine font type
    if is_rank:
        font_type = "rank"
    elif is_intro:
        font_type = "intro"
    else:
        font_type = "outro"
    
    font_raw_path = setup_font(font_type)
    font_path = escape_path(font_raw_path)
    
    inputs = []
    is_video = False
    
    if bg_path and os.path.exists(bg_path):
        if bg_path.lower().endswith(('.mp4', '.mov', '.avi', '.mkv')):
            inputs.extend(["-stream_loop", "-1", "-i", bg_path])
            is_video = True
            filter_base = f"[0:v]{fit_and_pad_filter()}"
        else:
            inputs.extend(["-loop", "1", "-i", bg_path])
            filter_base = f"[0:v]{fit_and_pad_filter()}"
        
        # Apply the main background overlay (dimming effect) using global settings
        # This uses Intro or Outro specific settings
        # This is the FULL SCREEN darken/overlay, not the text box background.
        if is_intro:
            main_ov_color = COLOR_INTRO_OVERLAY_BG if str(COLOR_INTRO_OVERLAY_BG).startswith('#') else "black"
            main_ov_opacity = VAL_INTRO_OVERLAY_OPACITY
        else:
            main_ov_color = COLOR_OUTRO_OVERLAY_BG if str(COLOR_OUTRO_OVERLAY_BG).startswith('#') else "black"
            main_ov_opacity = VAL_OUTRO_OVERLAY_OPACITY
            
        filter_chain = f"{filter_base},drawbox=t=fill:c={main_ov_color}@{main_ov_opacity}"
    else:
        # Generate solid color background if no background asset exists
        # In this case, we use the respective Title BG color as the whole background
        if is_intro:
            bg_solid_color = COLOR_INTRO_BG
        else:
            bg_solid_color = COLOR_OUTRO_BG
            
        if str(bg_solid_color).startswith('#'):
            bg_solid_color = bg_solid_color.replace('#', '0x')
        inputs.extend(["-f", "lavfi", "-i", f"color=c={bg_solid_color}:s=1280x720:r=25:d={duration}"])
        filter_chain = "[0:v]null"

    
    # Audio input
    if audio_path and os.path.exists(audio_path):
        inputs.extend(["-i", audio_path])
        audio_map_args = ["-map", "1:a"]
    else:
        # Silent audio
        inputs.extend(["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100:d={duration}"])
        audio_map_args = ["-map", "1:a"]

    # Draw text
    if is_rank:
        # Using a very large filled circle character and forcing it to be solid
        circle_draw = (
            f"drawtext=fontfile='{font_path}':text='●':fontcolor={COLOR_RANK_BG}:"
            f"fontsize=750:x=(w-text_w)/2:y=(h-text_h)/2-15:enable='gt(t,0.3)'"
        )
        number_draw = (
            f"drawtext=fontfile='{font_path}':text='{clean_text}':fontcolor=black:"
            f"fontsize=280:x=(w-text_w)/2:y=(h-text_h)/2:enable='gt(t,0.3)'"
        )
        drawtext = f"{circle_draw},{number_draw}"
    else:
        # Helper to fix color for FFmpeg - 0xRRGGBB format is most reliable
        def fix_color_ffmpeg(c):
            if isinstance(c, str) and c.startswith('#'):
                return "0x" + c[1:]
            return c

        # Determine colors based on slide type
        if is_intro:
            text_color = fix_color_ffmpeg(COLOR_INTRO_TITLE)
            box_color = fix_color_ffmpeg(COLOR_INTRO_BG)
            opacity = VAL_INTRO_BG_OPACITY
            use_box = 1 if ENABLE_INTRO_BG else 0
            print(f"[DEBUG] Intro Slide: Font={INTRO_FONT}, TextColor={COLOR_INTRO_TITLE}, BoxColor={COLOR_INTRO_BG}, Opacity={opacity}, UseBox={use_box}")
        else:
            # Using Outro specific settings
            text_color = fix_color_ffmpeg(COLOR_OUTRO_TITLE)
            box_color = fix_color_ffmpeg(COLOR_OUTRO_BG)
            opacity = VAL_OUTRO_BG_OPACITY
            use_box = 1 if ENABLE_OUTRO_BG else 0
            print(f"[DEBUG] Outro Slide: Font={OUTRO_FONT}, TextColor={COLOR_OUTRO_TITLE}, BoxColor={COLOR_OUTRO_BG}, Opacity={opacity}, UseBox={use_box}")

        # Visibility fallback for empty background
        if not bg_path and (str(text_color).lower() in ["white", "0xffffff"]):
            text_color = "black"
        
        # Determine font size for intro/outro text
        # If text is long, shrink font size to prevent overflow
        if SHORTS_MODE:
            # Task: Increase font size for BOTH Intro and Outro in SHORTS mode
            f_size = 50
            if not is_intro:
                f_size += 5 # Increase more 5 for outro font size of Shorts mode
            if len(clean_text) > 80: f_size -= 10
            if len(clean_text) > 120: f_size -= 5
        else:
            # Default logic for Normal mode
            f_size = 50
            if len(clean_text) > 80: f_size = 40
            if len(clean_text) > 120: f_size = 35
        
        # Build drawtext command - fontfile and text use single quotes, colors do not
        # Padding adjustments:
        if SHORTS_MODE:
            box_p_val = 40
        else: 
            box_p_val = 70
        
        # x='(w-text_w)/2' and y='(h-text_h)/2' are used to center.
        # Fixed potential sub-pixel coordinate jitter by using floor/round with trunc() if needed, 
        # but usually fixed integer mapping is better.
        drawtext = (
            f"drawtext=fontfile='{font_path}':text='{clean_text}':fontcolor={text_color}:"
            f"fontsize={f_size}:x=((w-text_w)/2):y=((h-text_h)/2):fix_bounds=1:line_spacing=20:text_align=center:"
            f"box={use_box}:boxcolor={box_color}@{opacity}:boxborderw={box_p_val}"
        )
    
    filter_complex = f"{filter_chain},{drawtext}"
    if branding_filters:
        filter_complex += "," + ",".join(branding_filters)
    filter_complex += "[v]"
    
    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[v]"] + audio_map_args + [
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2",
        "-r", "25",
        "-t", str(duration),
        output_path
    ]
    
    try:
        run_ffmpeg(cmd)
        return output_path
    except Exception as e:
        print(f"Error creating slide {text}: {e}")
        return None

def create_header_slide_ffmpeg(header_text, bg_path, duration, output_path, branding_filters=None):
    """Creates a full-screen silent slide with a Navy Blue box in the middle containing the header text."""
    h_clean = sanitize_text(header_text).upper()
    h_bg = "0x000080" # Navy Blue
    h_fsize = 50 # Larger font for full slide
    
    font_path = escape_path(setup_font("bold"))
    
    # Simple image input
    inputs = ["-loop", "1", "-t", str(duration), "-i", bg_path]
    
    # Filter: Scale background, then draw a centered navy box with text
    # x=(w-text_w)/2, y=(h-text_h)/2 for centering
    # Using 'w' and 'h' as they are available in filter_complex context
    filter_chain = f"{fit_and_pad_filter()},setsar=1/1"
    drawtext = (
        f"drawtext=fontfile='{font_path}':text='{h_clean}':fontsize={h_fsize}:fontcolor=white:"
        f"box=1:boxcolor={h_bg}@0.9:boxborderw=25:x=(w-text_w)/2:y=(h-text_h)/2:fix_bounds=1:text_align=center"
    )
    
    filter_complex = f"{filter_chain},{drawtext}"
    if branding_filters:
        filter_complex += "," + ",".join(branding_filters)
    filter_complex += "[v]"
    
    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-r", "25", "-t", str(duration),
        output_path
    ]
    
    try:
        run_ffmpeg(cmd)
        return output_path
    except Exception as e:
        print(f"Error creating header slide {header_text}: {e}")
        return None

def create_product_segment_ffmpeg(video_path, image_paths, audio_paths, title, output_path, branding_filters=None, header_text=None, rank=None):
    """Creates a product segment (video or slideshow) with audio, title overlay, and serial number badge."""
    global COLOR_PRODUCT_TITLE, COLOR_PRODUCT_BG, VAL_PRODUCT_BG_OPACITY, COLOR_BLUEBAR
    global COLOR_LINK_CHECK_TEXT, COLOR_LINK_CHECK_BG, COLOR_RANK_BG, COLOR_RANK_TEXT, ENABLE_RANK_BADGE
    
    # Determine total audio duration - unique name to avoid conflicts
    concat_audio = os.path.abspath(f"{output_path}_audio.mp3").replace("\\", "/")
    
    # 1. Concatenate Audio Files
    # Check for file existence and valid size (> 100 bytes is a safe bet for a minimal MP3)
    valid_audios = [a for a in audio_paths if a and os.path.exists(a) and os.path.getsize(a) > 100]
    
    if not valid_audios:
        # If no valid audio, generate 5s of silence
        duration = 5.0
        try:
            run_ffmpeg(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-t", str(duration), concat_audio])
        except: return None
    else:
        # Create a temporary list file for audio concat
        audio_list_file = os.path.abspath(f"{output_path}_audiolist.txt").replace("\\", "/")
        with open(audio_list_file, "w", encoding='utf-8') as f:
            for a in valid_audios:
                # Escape single quotes in path if they exist
                clean_path = os.path.abspath(a).replace("\\", "/").replace("'", "'\\''")
                f.write(f"file '{clean_path}'\n")
                
        try:
            run_ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", audio_list_file, "-c", "copy", concat_audio])
        except:
            if os.path.exists(audio_list_file): os.remove(audio_list_file)
            # Try re-encoding if copy fails (e.g. sample rate mismatch)
            try:
                run_ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", audio_list_file, "-c:a", "libmp3lame", concat_audio])
            except:
                return None
        
        duration = get_audio_duration(concat_audio)
        if os.path.exists(audio_list_file): os.remove(audio_list_file)

    font_path = escape_path(setup_font())
    clean_title = sanitize_text(title) if title else ""
    
    # 2. Prepare Video Stream
    cmd = ["ffmpeg", "-y"]

    # --- Shorts: mix video clips with images ------------------------------
    # When a product video exists it is interleaved with the product photos,
    # exactly like the landscape video. Only when there is no usable video
    # does Shorts fall back to an images-only slideshow.
    if SHORTS_MODE:
        if video_path and os.path.exists(video_path):
            print("[SHORTS] Video available — mixing video clips with images.")
        elif image_paths:
            print("[SHORTS] No video — using an images-only slideshow.")

    if video_path and os.path.exists(video_path):
        v_dur = get_audio_duration(video_path)
        # Shorts product clips are often only 5-9s long, so the landscape
        # threshold of 10s would push them into the images-only branch.
        min_video_for_mix = 4.0 if SHORTS_MODE else 10.0
        if v_dur >= min_video_for_mix and image_paths:
            # INTERSPERSED MODE: Video -> Image -> Video -> Image ...
            # To avoid copyright, insert product images between video slices.
            # Shorts uses longer, calmer shots so each product is actually
            # visible; the landscape video keeps its faster 7s/5s rhythm.
            if SHORTS_MODE:
                trans_dur = SHORTS_TRANSITION
                vid_seg_dur = SHORTS_VIDEO_SEGMENT
                img_seg_dur = SHORTS_IMAGE_DURATION
            else:
                trans_dur = 1.0
                vid_seg_dur = 7.0
                img_seg_dur = 5.0
            num_imgs = len(image_paths)
            
            cmd.extend(["-stream_loop", "-1", "-i", video_path]) # Index 0
            for img in image_paths:
                cmd.extend(["-loop", "1", "-i", img]) # Indices 1 to N
            
            sequence = []
            curr_v_time = 0
            est_total = 0
            img_ptr = 0
            
            # Generate segments to cover the required duration
            while est_total < duration + trans_dur:
                # Video segment
                if SHORTS_MODE:
                    # Steady slices read better on a phone than jumpy cuts.
                    v_part_dur = vid_seg_dur
                else:
                    # Randomize video segment duration from the suggested jumpy values
                    v_part_dur = random.choice([5.0, 5.3, 5.7, 6.0, 6.5, 6.9])
                sequence.append({'type': 'v', 'start': curr_v_time, 'dur': v_part_dur})
                est_total += v_part_dur - (trans_dur if len(sequence) > 1 else 0)
                curr_v_time += v_part_dur
                if est_total >= duration + trans_dur: break
                
                # Image segment
                sequence.append({'type': 'i', 'idx': (img_ptr % num_imgs) + 1, 'dur': img_seg_dur})
                est_total += img_seg_dur - trans_dur
                img_ptr += 1

            filter_parts = []
            for i, seg in enumerate(sequence):
                if seg['type'] == 'v':
                    filter_parts.append(f"[{0 if SHORTS_MODE else 0}:v]{fit_and_pad_filter()},fps=25,trim={seg['start']}:{seg['start']+seg['dur']},setpts=PTS-STARTPTS[p{i}]")
                else:
                    frames = int(seg['dur'] * 25) + 25
                    # Zoom filter: Fit to screen first (decrease) then zoom
                    res_w, res_h = (720, 1280) if SHORTS_MODE else (1280, 720)
                    zoom_target_w, zoom_target_h = (1440, 2560) if SHORTS_MODE else (2560, 1440)
                    zoom_filter = (
                        f"scale={zoom_target_w}:{zoom_target_h}:force_original_aspect_ratio=decrease,pad={zoom_target_w}:{zoom_target_h}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1,"
                        f"zoompan=z=''zoom+0.0004'':x=''iw/2-(iw/zoom/2)'':y=''ih/2-(ih/zoom/2)'':d={frames}:s={res_w}x{res_h}:fps=25,"
                        f"setsar=1"
                    )
                    filter_parts.append(f"[{seg['idx']}:v]{zoom_filter},trim=0:{seg['dur']},setpts=PTS-STARTPTS[p{i}]")
            
            # Chain segments with xfade
            if len(sequence) > 1:
                current_chain = "[p0]"
                running_dur = sequence[0]['dur']
                transitions = ACTIVE_TRANSITIONS if ACTIVE_TRANSITIONS else ["fade"]
                for i in range(1, len(sequence)):
                    offset = running_dur - trans_dur
                    out_label = f"[vchain{i}]" if i < len(sequence) - 1 else "[bg]"
                    trans_type = random.choice(transitions)
                    filter_parts.append(f"{current_chain}[p{i}]xfade=transition={trans_type}:duration={trans_dur}:offset={offset:.3f}{out_label}")
                    current_chain = out_label
                    running_dur = running_dur + sequence[i]['dur'] - trans_dur
            else:
                filter_parts.append("[p0]null[bg]")
            
            cmd.extend(["-i", concat_audio])
            audio_idx = num_imgs + 1
            filter_base = "; ".join(filter_parts)

        elif v_dur < min_video_for_mix and image_paths:
            # OLD MIXED MODE: Video -> Slideshow -> Video Loop
            num_imgs = len(image_paths)
            trans_dur = SHORTS_TRANSITION if SHORTS_MODE else 1.0
            
            v1_t = min(v_dur, duration)
            rem = duration - v1_t
            
            if rem > 2.0:
                slide_t = min(rem * 0.6, 12.0)
                v2_t = rem - slide_t
                
                cmd.extend(["-stream_loop", "-1", "-i", video_path])
                
                filter_parts = []
                filter_parts.append(f"[0:v]{fit_and_pad_filter()},trim=0:{v1_t},setpts=PTS-STARTPTS[vseg1]")
                
                img_dur = (slide_t + (num_imgs - 1) * trans_dur) / num_imgs if num_imgs > 1 else slide_t
                # Shorts renders 9:16; the landscape video keeps 16:9.
                mix_res_w, mix_res_h = (720, 1280) if SHORTS_MODE else (1280, 720)
                mix_zoom_w, mix_zoom_h = (1440, 2560) if SHORTS_MODE else (2560, 1440)
                for i, img in enumerate(image_paths):
                    cmd.extend(["-loop", "1", "-t", f"{img_dur:.3f}", "-i", img])
                    frames = int(img_dur * 25) + 25
                    zoom_filter = (
                        f"scale={mix_zoom_w}:{mix_zoom_h}:force_original_aspect_ratio=decrease,pad={mix_zoom_w}:{mix_zoom_h}:(ow-iw)/2:(oh-ih)/2:white,setsar=1,"
                        f"zoompan=z='zoom+0.0004':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={mix_res_w}x{mix_res_h}:fps=25,"
                        f"setsar=1"
                    )
                    filter_parts.append(f"[{i+1}:v]{zoom_filter}[vimg{i}]")
                
                current_img = "[vimg0]"
                transitions = ACTIVE_TRANSITIONS if ACTIVE_TRANSITIONS else ["fade"]
                if num_imgs > 1:
                    for i in range(1, num_imgs):
                        offset = i * (img_dur - trans_dur)
                        out_img = f"[vims{i}]" if i < num_imgs - 1 else "[vslide_final]"
                        trans_type = random.choice(transitions)
                        filter_parts.append(f"{current_img}[vimg{i}]xfade=transition={trans_type}:duration={trans_dur}:offset={offset:.3f}{out_img}")
                        current_img = out_img
                else:
                    filter_parts.append("[vimg0]null[vslide_final]")
                
                filter_parts.append(f"[0:v]{fit_and_pad_filter()},trim={v1_t}:{v1_t+v2_t},setpts=PTS-STARTPTS[vseg2]")
                filter_parts.append(f"[vseg1][vslide_final][vseg2]concat=n=3:v=1:a=0[bg]")
                
                cmd.extend(["-i", concat_audio])
                audio_idx = num_imgs + 1
                filter_base = "; ".join(filter_parts)
            else:
                cmd.extend(["-stream_loop", "-1", "-i", video_path]) 
                cmd.extend(["-i", concat_audio])
                filter_base = f"[0:v]{fit_and_pad_filter()}[bg]"
                audio_idx = 1
        else:
            cmd.extend(["-stream_loop", "-1", "-i", video_path]) 
            cmd.extend(["-i", concat_audio])
            filter_base = f"[0:v]{fit_and_pad_filter()}[bg]"
            audio_idx = 1
    elif image_paths:
        num_imgs = len(image_paths)
        # Shorts uses a shorter cross-fade so each photo is on screen longer.
        trans_dur = SHORTS_TRANSITION if SHORTS_MODE else 1.0
        # Adjust per-image duration to account for transitions
        # Total duration = (img_dur * num_imgs) - (trans_dur * (num_imgs - 1))
        # So img_dur = (total_duration + (num_imgs - 1) * trans_dur) / num_imgs
        img_dur = (duration + (num_imgs - 1) * trans_dur) / num_imgs if num_imgs > 1 else duration

        # Shorts: never flash through the photos. If the audio is long enough,
        # cap the number of images so each one gets a comfortable dwell time.
        if SHORTS_MODE and num_imgs > 1:
            min_dwell = SHORTS_IMAGE_DURATION
            max_by_dwell = max(1, int(duration / min_dwell))
            if num_imgs > max_by_dwell:
                print(f"[SHORTS] Limiting slideshow to {max_by_dwell} image(s) "
                      f"so each stays ~{min_dwell:.1f}s (had {num_imgs}).")
                image_paths = image_paths[:max_by_dwell]
                num_imgs = len(image_paths)
                img_dur = (duration + (num_imgs - 1) * trans_dur) / num_imgs if num_imgs > 1 else duration

        filter_parts = []
        for i, img in enumerate(image_paths):
            # STABLE ZOOM: Higher res input + slower zoom speed + fixed size
            frames = int(img_dur * 25) + 25 # buffer frames
            res_w, res_h = (720, 1280) if SHORTS_MODE else (1280, 720)
            zoom_target_w, zoom_target_h = (1440, 2560) if SHORTS_MODE else (2560, 1440)
            zoom_filter = (
                f"scale={zoom_target_w}:{zoom_target_h}:force_original_aspect_ratio=decrease,pad={zoom_target_w}:{zoom_target_h}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1,"
                f"zoompan=z='zoom+0.0004':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={res_w}x{res_h}:fps=25,"
                f"setsar=1"
            )
            cmd.extend(["-loop", "1", "-t", f"{img_dur:.3f}", "-i", img])
            filter_parts.append(f"[{i}:v]{zoom_filter}[v{i}]")
        
        # Cross-fade transitions (xfade)
        transitions = ACTIVE_TRANSITIONS if ACTIVE_TRANSITIONS else ["fade"]
        if num_imgs > 1:
            current_node = "[v0]"
            for i in range(1, num_imgs):
                offset = i * (img_dur - trans_dur)
                next_node = f"[v{i}]"
                out_node = f"[bg{i}]" if i < num_imgs - 1 else "[bg]"
                trans_type = random.choice(transitions)
                filter_parts.append(f"{current_node}{next_node}xfade=transition={trans_type}:duration={trans_dur}:offset={offset:.3f}{out_node}")
                current_node = out_node
        else:
            filter_parts.append("[v0]setsar=1[bg]")
        
        cmd.extend(["-i", concat_audio]) 
        filter_base = "; ".join(filter_parts)
        audio_idx = num_imgs
    else:
        color_s = "720x1280" if SHORTS_MODE else "1280x720"
        cmd.extend(["-f", "lavfi", "-i", f"color=c=white:s={color_s}", "-i", concat_audio])
        filter_base = "[0:v]null[bg]"
        audio_idx = 1

    # Helper to fix color for FFmpeg - 0xRRGGBB format is most reliable
    def fix_color_ffmpeg(c):
        if isinstance(c, str) and c.startswith('#'):
            return "0x" + c[1:]
        return c

    # 3. Add Title Overlay (News Style)
    if clean_title:
        if SHORTS_MODE:
            # Vertical mode overlay: wider wrapping to keep long text in single line (if possible)
            wrapped_lines = textwrap.wrap(clean_title, width=35)
        else:
            # Horizontal mode: wider wrapping for long text
            wrapped_lines = textwrap.wrap(clean_title, width=75)
        
        # FFmpeg drawtext needs special escaping for newlines
        wrapped_title = "\\\n".join(wrapped_lines) 
        line_count = len(wrapped_lines)
        
        # Dynamic height calculation for the blue bar to match the black box exactly
        # Each line of text is approx 36 pixels with fontsize 35
        # Total height of black box = (line_count * 36) + (2 * box_p)
        box_p = 20
        line_h = 36
        overlay_h = (line_count * line_h) + (box_p * 2) - 4
        
        # Shorts mode: Pin to top with 0 margin after intro
        # Normal mode: Bottom news style
        y_pos = 180 if SHORTS_MODE else 160 
        
        # Entrance/Exit timings
        bg_in_s, bg_in_e = 0.5, 1.0
        txt_in_s, txt_in_e = 0.8, 1.3
        txt_out_s = max(duration - 1.5, txt_in_e + 0.1)
        bg_out_s = max(duration - 1.0, bg_in_e + 0.1)
        
        # Call-to-Action (CTA) Settings
        cta_text = "Check the Links in Description for Best Prices"
        cta_dur = 7.0 
        cta_in_s = max(duration - cta_dur, txt_in_e + 0.1)
        
        # Wrap x_pos and y_pos in logic for Shorts Mode
        if SHORTS_MODE:
            # News style at bottom, but slightly higher (180px margin)
            y_coord = f"H-{y_pos}"
            # Reduced margin to 15px for wider text space (720 - 45 - 15 = 660)
            layer_w = 660
            blue_x_base = 30
            txt_layer_x = 45
        else:
            # Reduced margin to 25px for wider text space (1280 - 65 - 25 = 1190)
            y_coord = f"H-{y_pos}"
            layer_w = 1190
            blue_x_base = 50
            txt_layer_x = 65

        # News style sliding reveal logic:
        blue_x_expr = f"if(lt(t, {bg_in_e}), {blue_x_base-65}+(t-{bg_in_s})*130, if(lt(t, {bg_out_s}), {blue_x_base}, {blue_x_base}-(t-{bg_out_s})*130))"
        txt_rel_x = f"if(lt(t, {txt_in_e}), -text_w+(t-{txt_in_s})*2*text_w, if(lt(t, {txt_out_s}), 15, 15-(t-{txt_out_s})*2*text_w))"

        # CTA Slide Up Logic 
        if SHORTS_MODE:
            # Inline under the box with 0 gap between BOXES
            # Increased gap from -8 to -14 to move it down slightly
            cta_y_expr = f"if(lt(t, {cta_in_s}+0.5), H, H-{y_pos-overlay_h-14})"
            # Added horizontal offset (padding) of 15px for Shorts Mode
            cta_x_pos = 60
            cta_box_p = 16 # Increased padding for CTA box in Shorts
        else:
            # Fixed gap for normal mode: H - (H-160) + overlay_h + 4 = 160 + overlay_h + 4
            # Using -4 to align it perfectly with the bottom of the title box
            cta_y_expr = f"if(lt(t, {cta_in_s}+0.5), H, H-{y_pos-overlay_h-8})"
            cta_x_pos = 72
            cta_box_p = 8 # Default padding for Normal Mode
            
        # Sink logic: moves down/up when title moves
        cta_final_y = f"if(gt(t, {bg_out_s}), {cta_y_expr}+(t-{bg_out_s})*130, {cta_y_expr})"

        prod_title_color = fix_color_ffmpeg(COLOR_PRODUCT_TITLE)
        prod_box_color = fix_color_ffmpeg(COLOR_PRODUCT_BG)
        blue_bar_color = fix_color_ffmpeg(COLOR_BLUEBAR)
        cta_txt_color = fix_color_ffmpeg(COLOR_LINK_CHECK_TEXT)
        cta_bg_color = fix_color_ffmpeg(COLOR_LINK_CHECK_BG)

        # New overlay design using a separate layer for clipping the reveal effect
        blue_bar_gen = f"color=c={blue_bar_color}:s=15x{overlay_h}:r=25[bluebar]"
        blue_bar_ovl = f"[bg][bluebar]overlay=x='{blue_x_expr}':y={y_coord}:enable='between(t,{bg_in_s},{duration})'[with_blue]"
        
        # Transparent layer for text reveal 
        # Restrict width to layer_w to ensure it doesn't touch the frame
        text_layer_gen = f"color=c=black@0:s={layer_w}x{overlay_h}:r=25[txt_layer]"
        # Text box background color using PRODUCT specific settings
        # Removed boxw=2000 to keep the box bounded by the layer
        text_draw = (
            f"[txt_layer]drawtext=fontfile='{font_path}':text='{sanitize_text(wrapped_title)}':fontsize=35:fontcolor={prod_title_color}:"
            f"box=1:boxcolor={prod_box_color}@{VAL_PRODUCT_BG_OPACITY}:boxborderw={box_p}:y={box_p}:x='{txt_rel_x}'[txt_segment]"
        )
        text_ovl = f"[with_blue][txt_segment]overlay=x={txt_layer_x}:y={y_coord}:enable='between(t,{txt_in_s},{duration})'[v_title]"

        # Add the CTA (Call to Action) text
        cta_draw = (
            f"[v_title]drawtext=fontfile='{font_path}':text='{cta_text}':fontsize=22:fontcolor={cta_txt_color}:"
            f"box=1:boxcolor={cta_bg_color}@{VAL_INTRO_OVERLAY_OPACITY}:boxborderw={cta_box_p}:x={cta_x_pos}:y='{cta_final_y}':enable='between(t,{cta_in_s},{duration})'[v_cta]"
        )

        # 4. Add Section Header (Introduction, Key Features, etc.) above the title box
        if header_text:
            # Shift right by 10px to align exactly inline with the Blue Bar's text/shape
            # Positioned at y={y_coord}-42 for zero gap
            # Colored Purple (0x800080)
            # Sliding animation (matching the title box sync)
            header_x = f"if(lt(t,{bg_in_s}+0.5),-1000+({blue_x_base}+10+1000)*((t-{bg_in_s})/0.5),if(gt(t,{bg_out_s}-0.5),{blue_x_base}+10-({blue_x_base}+10+1000)*((t-({bg_out_s}-0.5))/0.5),{blue_x_base}+10))"
            
            header_draw = (
                f"[v_cta]drawtext=fontfile='{font_path}':text='{sanitize_text(header_text).upper()}':fontsize=22:fontcolor=white:"
                f"box=1:boxcolor=0x800080@1.0:boxborderw=10:x='{header_x}':y={y_coord}-42:enable='between(t,{bg_in_s},{bg_out_s})'[v_branded]"
            )
            filter_complex = f"{filter_base}; {blue_bar_gen}; {blue_bar_ovl}; {text_layer_gen}; {text_draw}; {text_ovl}; {cta_draw}; {header_draw}"
        else:
            filter_complex = f"{filter_base}; {blue_bar_gen}; {blue_bar_ovl}; {text_layer_gen}; {text_draw}; {text_ovl}; {cta_draw}; [v_cta]null[v_branded]"
        
        current_v = "v_branded"
    else:
        # If no title, use [bg] as base
        filter_complex = filter_base
        current_v = "bg"

    # 4. Add Serial Number / Rank Badge (Smooth sliding background followed immediately by smooth sliding number)
    if rank is not None and ENABLE_RANK_BADGE:
        rank_str = f"#{rank}"
        rank_bg_col = fix_color_ffmpeg(COLOR_RANK_BG)
        badge_fsize = 28 if SHORTS_MODE else 34
        badge_w = 95 if SHORTS_MODE else 115
        badge_h = 44 if SHORTS_MODE else 52
        badge_x_base = 35 if SHORTS_MODE else 50
        badge_y_base = 80 if SHORTS_MODE else 50

        rbg_in_s, rbg_in_e = 0.2, 0.6
        rtxt_in_s, rtxt_in_e = 0.55, 0.9
        rbg_out_s = max(duration - 1.0, rbg_in_e + 0.5)
        rtxt_out_s = max(duration - 1.2, rtxt_in_e + 0.5)

        # Smooth slide expressions: Background slides in first, then text immediately follows
        badge_bg_x_expr = (
            f"if(lt(t,{rbg_in_e}), -{badge_w}+({badge_x_base}+{badge_w})*((t-{rbg_in_s})/({rbg_in_e}-{rbg_in_s})), "
            f"if(gt(t,{rbg_out_s}), {badge_x_base}-({badge_x_base}+{badge_w})*((t-{rbg_out_s})/0.4), {badge_x_base}))"
        )
        badge_txt_x_expr = (
            f"if(lt(t,{rtxt_in_e}), -{badge_w}+({badge_x_base}+{badge_w})*((t-{rtxt_in_s})/({rtxt_in_e}-{rtxt_in_s})), "
            f"if(gt(t,{rtxt_out_s}), {badge_x_base}-({badge_x_base}+{badge_w})*((t-{rtxt_out_s})/0.4), {badge_x_base}))"
        )

        rank_bg_gen = f"color=c={rank_bg_col}:s={badge_w}x{badge_h}:r=25[rbg]"
        rank_bg_ovl = f"[{current_v}][rbg]overlay=x='{badge_bg_x_expr}':y={badge_y_base}:enable='between(t,{rbg_in_s},{duration})'[with_rbg]"
        
        rank_txt_col = fix_color_ffmpeg(COLOR_RANK_TEXT)
        rank_txt_gen = f"color=c=black@0:s={badge_w}x{badge_h}:r=25[rtxt_layer]"
        rank_txt_draw = (
            f"[rtxt_layer]drawtext=fontfile='{font_path}':text='{rank_str}':fontsize={badge_fsize}:fontcolor={rank_txt_col}:"
            f"x=(w-text_w)/2:y=(h-text_h)/2[rtxt]"
        )
        rank_txt_ovl = f"[with_rbg][rtxt]overlay=x='{badge_txt_x_expr}':y={badge_y_base}:enable='between(t,{rtxt_in_s},{duration})'[with_rank]"
        
        filter_complex += f"; {rank_bg_gen}; {rank_bg_ovl}; {rank_txt_gen}; {rank_txt_draw}; {rank_txt_ovl}"
        current_v = "with_rank"

    # Append branding filters if any
    if branding_filters:
        filter_complex += f"; [{current_v}]" + ",".join(branding_filters) + "[v]"
    else:
        filter_complex += f"; [{current_v}]null[v]"

    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2",
        "-r", "25",
        "-t", str(duration), 
        output_path
    ])

    try:
        run_ffmpeg(cmd)
        if os.path.exists(concat_audio): os.remove(concat_audio)
        return output_path
    except Exception as e:
        print(f"Error creating product segment: {e}")
        if os.path.exists(concat_audio): os.remove(concat_audio)
        return None

# --- Original Functions (Unchanged) ---

def _looks_like_page_junk(text):
    """True when an extracted "title" is really page markup, not a product name.

    Amazon sometimes serves an interstitial/blocked page; a naive <title>
    fallback then captures inline CSS or JS (e.g. '#nav-flyout-fresh{width:...')
    which used to become the product title and, later, the voice-over text.
    """
    if not text:
        return True
    candidate = text.strip()
    junk_markers = (
        "Robot Check", "CAPTCHA", "nav-flyout", "a-color-base", "padding:",
        "width:", "margin:", "@media", "function(", "window.", "var ",
        "undefined", "<?xml", "<!", "amazon.com/errors",
    )
    lowered = candidate.lower()
    if any(marker.lower() in lowered for marker in junk_markers):
        return True
    # Product titles are mostly alphanumeric words; reject brace/paren soup.
    if candidate.count("{") or candidate.count("}") or candidate.count(";") > 2:
        return True
    letters = sum(ch.isalnum() or ch.isspace() for ch in candidate)
    if len(candidate) > 0 and letters / len(candidate) < 0.7:
        return True
    return False


def _page_has_product_media(content):
    """True when the fetched page actually contains product images or video.

    Amazon sometimes serves a stripped-down page (a few hundred KB of CSS/JS
    with no product data). Such a page passes the "length > 5000" check but
    yields zero images, which used to end in a placeholder card. Treating it
    as a failed fetch makes the retry loop try again.
    """
    if not content:
        return False

    # Real product photos live under images/I/ with a size suffix.
    if re.search(r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._[A-Za-z0-9_,]+_\.jpg', content):
        return True
    # colorImages JSON block (the richest source).
    if "colorImages" in content:
        return True
    # Product video artefacts.
    if "vse-vms-transcoding-artifact" in content or '"videoURL"' in content:
        return True
    return False


def _fetch_amazon_page(asin, max_rounds=3, require_media=True):
    """Fetches an Amazon product page, retrying across routes and user agents.

    A single pass often fails because Amazon rate-limits bursts of requests.
    This retries the whole route/UA matrix several times with a growing pause
    between rounds, which recovers most transient blocks.

    ``require_media`` rejects pages that contain no product imagery at all —
    Amazon occasionally returns a stripped page that would otherwise be
    accepted and then produce a placeholder thumbnail.
    """
    urls_to_try = [
        f"https://www.amazon.com/dp/{asin}",
        f"https://www.amazon.com/gp/product/{asin}",
        f"https://m.amazon.com/dp/{asin}",
        f"https://www.amazon.com/dp/{asin}?th=1&psc=1",
        f"https://www.amazon.com/s?k={asin}",
    ]

    best_content = ""

    for round_idx in range(max_rounds):
        if round_idx > 0:
            pause = 2.0 * round_idx
            print(f"[RETRY] Page fetch round {round_idx + 1}/{max_rounds} "
                  f"for {asin} after {pause:.0f}s pause...")
            time.sleep(pause)

        for url_idx, url in enumerate(urls_to_try):
            for i, ua in enumerate(USER_AGENTS):
                headers = {
                    "User-Agent": ua,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Referer": "https://www.google.com/",
                    "Sec-Fetch-Dest": "document",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Site": "cross-site",
                    "Device-Memory": "8",
                    "Viewport-Width": "1920",
                }
                try:
                    response = requests.get(url, headers=headers, timeout=15)
                    if response.status_code == 200 and len(response.text) > 5000:
                        text_lower = response.text.lower()
                        if ("api-services-support@amazon.com" not in text_lower
                                and "enter the characters you see below" not in text_lower):
                            decoded = html.unescape(response.text)

                            # A stripped page has no product imagery. Keep it as
                            # a fallback but keep trying for a complete one.
                            if require_media and not _page_has_product_media(decoded):
                                if len(decoded) > len(best_content):
                                    best_content = decoded
                                print(f"Route {url_idx+1} UA {i+1} returned a page "
                                      f"without product media ({len(decoded)//1024} KB); retrying...")
                                continue

                            print(f"Successfully fetched page with Route {url_idx+1}, "
                                  f"User-Agent {i+1} (round {round_idx+1})")
                            return decoded
                        print(f"Route {url_idx+1} UA {i+1} returned CAPTCHA block.")
                except Exception as e:
                    print(f"Error on Route {url_idx+1} UA {i+1}: {e}")
                    continue

    if best_content:
        print(f"[RETRY] No page with product media found; using the largest "
              f"response ({len(best_content)//1024} KB) as a last resort.")
    return best_content


def download_assets(asin, base_dir="files_created"):
    content = ""
    print(f"Fetching page for ASIN: {asin}...")

    content = _fetch_amazon_page(asin)

    if not content:
        print(f"Warning: All User-Agent & Route attempts failed for ASIN: {asin}. Trying fallback local page...")
        if os.path.exists("page.html"):
            print("Reading from local page.html as fallback...")
            with open("page.html", "r", encoding="utf-8") as f:
                content = f.read()

    print(f"Content length: {len(content) if content else 0}")
    
    # 0. Extract Title (Multi-Selector Fallback)
    title = ""
    if content:
        title_patterns = [
            r'<span id="productTitle"[^>]*>\s*(.*?)\s*</span>',
            r'<h1 id="title"[^>]*>\s*(.*?)\s*</h1>',
            r'<h1 class="a-size-large[^"]*"[^>]*>\s*(.*?)\s*</h1>',
            r'<meta property="og:title" content="([^"]+)"',
            r'<meta name="title" content="([^"]+)"',
            r'"title"\s*:\s*"([^"]{10,250})"',
            r'<title>(.*?)</title>'
        ]
        for pat in title_patterns:
            m = re.search(pat, content, re.DOTALL | re.IGNORECASE)
            if m:
                extracted = html.unescape(m.group(1)).strip()
                extracted = re.sub(r'<[^>]+>', '', extracted).strip()
                extracted = re.sub(r'(?i)\s*:?\s*Amazon\.com.*$', '', extracted).strip()
                extracted = re.sub(r'(?i)^\s*Amazon\.com\s*:?\s*', '', extracted).strip()
                if len(extracted) > 3 and not _looks_like_page_junk(extracted):
                    title = extracted
                    print(f"Title found: {title[:50]}...")
                    break

    # If title is still empty (e.g. Amazon CAPTCHA on all direct routes), perform DuckDuckGo / Search lookup
    if not title:
        try:
            print(f"[SYSTEM] Direct HTML title missing for ASIN {asin}, trying DuckDuckGo search fallback...")
            search_url = f"https://html.duckduckgo.com/html/?q=site:amazon.com+{asin}"
            s_resp = requests.get(search_url, headers={"User-Agent": USER_AGENTS[0]}, timeout=6)
            if s_resp.status_code == 200:
                s_match = re.search(r'<a class="result__snippet"[^>]*>\s*(.*?)\s*</a>', s_resp.text, re.DOTALL)
                if not s_match:
                    s_match = re.search(r'<a class="result__title"[^>]*>\s*(.*?)\s*</a>', s_resp.text, re.DOTALL)
                if s_match:
                    title = html.unescape(re.sub(r'<[^>]+>', '', s_match.group(1))).strip()
                    title = re.sub(r'(?i)\s*:?\s*Amazon\.com.*$', '', title).strip()
                    print(f"Title retrieved from search lookup: {title[:50]}...")
        except Exception as e:
            print(f"Search lookup error: {e}")

    # Ultimate Safety Fallback: Never leave title empty or None
    if not title or len(title.strip()) < 3:
        title = f"Amazon Product {asin}"

    # Extract bullet points/features (Multi-Method Search)
    print("Searching for product features (Aggressive Mode)...")
    features = []
    
    if content:
        # Method 1: Standard bullet point spans
        bullet_matches = re.findall(r'<span class="a-list-item">\s*(.*?)\s*</span>', content, re.DOTALL)
        for bm in bullet_matches:
            bm_clean = re.sub(r'<[^>]+>', '', html.unescape(bm)).strip()
            if (len(bm_clean) > 20 and len(bm_clean.split()) >= 3 and 
                not bm_clean.startswith(('{', 'if(', '.', 'function', 'var', 'window')) and
                "Check to see" not in bm_clean and "About this item" not in bm_clean and
                bm_clean not in features):
                features.append(bm_clean)

        # Method 2: Look for 'About this item' text block position
        if len(features) < 3:
            about_mark = "About this item"
            pos = content.find(about_mark)
            if pos == -1:
                m = re.search(r'(About this item|About|Features|Technical Details)', content, re.IGNORECASE)
                if m: pos = m.start()
            
            if pos != -1:
                chunk = content[pos : pos + 30000]
                potential_points = re.findall(r'>(?:\s*)([^<>]{20,1000})(?:\s*)<', chunk, re.DOTALL)
                for p in potential_points:
                    p_clean = html.unescape(p).strip()
                    if (len(p_clean) > 20 and 
                        not p_clean.startswith(('{', 'if(', '.', 'function', 'var', 'window')) and
                        "Check to see" not in p_clean and
                        "About this item" not in p_clean and
                        p_clean not in features):
                        if len(p_clean.split()) >= 3:
                            features.append(p_clean)

        features = features[:10]

    if not features:
        features = ["High quality design and materials", "Reliable performance for daily use", "Great value and top user ratings"]

    print(f"Features found: {len(features)}")

    # 1. Extract Videos
    potential_videos = []
    ib_matches = re.findall(r'jQuery\.parseJSON\(\'(.*?)\'\);', content, re.DOTALL)
    print(f"Found {len(ib_matches)} jQuery.parseJSON blocks")
    for ib_match in ib_matches:
        try:
            decoded_ib = ib_match.encode().decode('unicode_escape')
            data = json.loads(decoded_ib)
            if 'videos' in data:
                for v in data['videos']:
                    v_url = v.get('url')
                    v_title = v.get('title', 'product_video').replace(' ', '_')
                    if v_url:
                        potential_videos.append({'url': v_url, 'title': v_title})
        except:
            continue

    metadata_matches = re.findall(r'"videoURL"\s*:\s*"([^"]+)"', content)
    metadata_matches += re.findall(r'"url"\s*:\s*"([^"]+\.mp4)"', content)
    for m_url in metadata_matches:
        m_url = m_url.split('"')[0].split('&')[0]
        potential_videos.append({'url': m_url, 'title': 'video'})

    final_videos = []
    seen_urls = set()
    for item in potential_videos:
        v_url = item['url']
        if v_url in seen_urls: continue
        seen_urls.add(v_url)
        if v_url.endswith('.m3u8'):
            # Try to guess MP4 URLs for different resolutions
            for res in ['720', '1080', '480']:
                patterns = [
                    ('default.jobtemplate.hls.m3u8', f'default.jobtemplate.mp4.{res}.mp4'),
                    ('default.vertical.jobtemplate.hls.m3u8', f'default.vertical.jobtemplate.mp4.{res}.mp4'),
                    ('.hls.m3u8', f'.mp4.{res}.mp4'),
                    ('.m3u8', f'_{res}p.mp4'),
                    ('.m3u8', f'.{res}.mp4')
                ]
                for old, new in patterns:
                    if old in v_url:
                        guess = v_url.replace(old, new)
                        final_videos.append({'url': guess, 'title': f"{item['title']}_{res}p"})
                        # For this resolution, if we found one pattern that matches, we move to next resolution
                        break 
        elif v_url.endswith('.mp4'):
            final_videos.append({'url': v_url, 'title': item['title']})

    # 2. Extract Images
    # Search for colorImages JSON - more robustly
    print("Searching for images...")
    image_blocks = re.findall(r"'colorImages':\s*({.*?'originalColorImages')", content, re.DOTALL)
    if not image_blocks:
        image_blocks = re.findall(r'colorImages":\s*({.*?"originalColorImages")', content, re.DOTALL)
    
    potential_images = []
    for block in image_blocks:
        # Extract everything that looks like a hiRes URL
        found_urls = re.findall(r'"hiRes"\s*:\s*"([^"]+)"', block)
        potential_images.extend(found_urls)
        # Some listings only expose "large" instead of "hiRes".
        if not found_urls:
            potential_images.extend(re.findall(r'"large"\s*:\s*"([^"]+)"', block))
    
    # Fallback image search - look for any product image on the page.
    # Amazon uses many size suffixes (_AC_SL1500_, _AC_UL1500_, _SL1000_,
    # _AC_SX679_, ...), so match the base image id and keep whatever suffix
    # is present instead of hard-coding one variant.
    if not potential_images:
        print("Using fallback image search...")
        # Prefer the largest variants first so the slideshow stays sharp.
        for pattern in (
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_SL\d+_\.jpg',
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_UL\d+_\.jpg',
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._SL\d+_\.jpg',
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_SX\d+_\.jpg',
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_SY\d+_\.jpg',
            r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\.jpg',
        ):
            found = re.findall(pattern, content)
            if found:
                potential_images.extend(found)
            # Enough candidates already; no need to fall through to smaller ones.
            if len(potential_images) >= 8:
                break

    # Normalise every URL to the largest available variant. Amazon serves the
    # same image id at any size, so swapping the suffix upgrades a thumbnail
    # to a full-resolution photo.
    normalised = []
    for url in potential_images:
        base = re.sub(r'\._[A-Za-z0-9_,]+_\.(jpg|jpeg|png)$', r'.\1', url, flags=re.IGNORECASE)
        normalised.append(base)
    potential_images = normalised

    # Unique images only
    potential_images = list(dict.fromkeys(potential_images))
    print(f"Found {len(potential_images)} unique images.")

    if not os.path.exists(base_dir):
        os.makedirs(base_dir)

    # Download first video.
    # In landscape mode only landscape clips are usable, so vertical ones are
    # skipped. In Shorts mode the opposite is true: a vertical clip is the
    # natural fit, and a landscape clip is still accepted (it gets cropped to
    # 9:16) rather than leaving the segment with no footage at all.
    downloaded_video = None
    
    # Priority: 720p is preferred, then 1080p, then 480p, finally anything else.
    def video_priority(v):
        score = 0
        v_url = v.get('url', '').lower()
        v_title = v.get('title', '').lower()
        is_vertical = ('vertical' in v_url or 'vertical' in v_title
                       or 'portrait' in v_url or 'portrait' in v_title)

        if SHORTS_MODE:
            # Shorts prefers vertical footage.
            if is_vertical:
                score += 500
        else:
            # Landscape mode cannot use vertical footage.
            if is_vertical:
                score -= 500

        # Check for resolution markers in title or URL
        if '720p' in v_title or '720' in v_url:
            score += 100
        elif '1080p' in v_title or '1080' in v_url:
            score += 90
        elif '480p' in v_title or '480' in v_url:
            score += 80
        elif 'video' in v_title:
            score += 50
            
        # Heavily penalize previews
        if 'preview' in v_url:
            score -= 200
        return score

    final_videos.sort(key=video_priority, reverse=True)

    # --- Image download helper (defined early so it can be reused) --------
    def download_img(idx_url):
        idx, img_url = idx_url
        # Retry a couple of times: Amazon occasionally drops a connection and
        # a single failure used to leave the segment with no imagery at all.
        for attempt in range(3):
            try:
                r = requests.get(img_url, stream=True, timeout=15,
                                 headers={"User-Agent": USER_AGENTS[attempt % len(USER_AGENTS)]})
                if r.status_code == 200:
                    fpath = os.path.join(base_dir, f"{asin}_img_{idx}.jpg")
                    with open(fpath, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=1024*1024):
                            f.write(chunk)
                    # Reject truncated / error pages saved as .jpg
                    if os.path.getsize(fpath) > 3000:
                        return fpath
                    try: os.remove(fpath)
                    except: pass
            except Exception:
                pass
        return None

    def download_images(candidates, limit=8):
        """Downloads up to ``limit`` images, with a sequential retry pass."""
        if not candidates:
            return []
        with ThreadPoolExecutor(max_workers=limit) as img_ex:
            results = list(img_ex.map(download_img, enumerate(candidates[:limit])))
        got = [p for p in results if p]

        # A burst of parallel requests is the usual cause of failures, so
        # retry the misses one at a time before giving up.
        if len(got) < min(3, len(candidates)):
            print(f"[RETRY] Only {len(got)} image(s) downloaded; retrying sequentially...")
            for idx, url in enumerate(candidates[:limit]):
                if len(got) >= 3:
                    break
                fpath = os.path.join(base_dir, f"{asin}_img_{idx}.jpg")
                if os.path.exists(fpath):
                    continue
                got_one = download_img((idx, url))
                if got_one:
                    got.append(got_one)
            print(f"[RETRY] Sequential retry recovered {len(got)} image(s) total.")
        return got

    # --- Shorts prefers images; landscape prefers video -------------------
    downloaded_images = []
    downloaded_video = None

    # Shorts shows fewer, longer shots, so it only needs a handful of photos.
    image_limit = SHORTS_MAX_IMAGES if SHORTS_MODE else 8

    if SHORTS_MODE:
        # Images first: they crop cleanly to 9:16 and never look stretched.
        print(f"Found {len(potential_images)} images. Downloading top {image_limit} in parallel...")
        downloaded_images = download_images(potential_images, image_limit)
        print(f"Downloaded {len(downloaded_images)} images.")

    # --- Video download ---------------------------------------------------
    print(f"Checking {len(final_videos)} potential video URLs...")
    for v in final_videos:
        v_url = v['url']
        v_title = re.sub(r'[\\/*?:"<>|]', "", v['title'])
        is_vertical_url = 'vertical' in v_url.lower() or 'portrait' in v_url.lower()

        # Landscape mode cannot use vertical footage; Shorts mode can use both.
        if is_vertical_url and not SHORTS_MODE:
            print(f"[VIDEO SKIP] Skipping vertical URL pattern: {v_url}")
            continue
        try:
            head = requests.head(v_url, timeout=8)
            if head.status_code == 200:
                print(f"Downloading Video: {v_title}...")
                r = requests.get(v_url, stream=True, timeout=30)
                filepath = os.path.join(base_dir, f"{asin}_{v_title}.mp4")
                with open(filepath, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=1024*1024):
                        f.write(chunk)

                # Reject empty / truncated downloads.
                if os.path.getsize(filepath) < 20000:
                    print(f"[VIDEO SKIP] Download too small: {filepath}")
                    try: os.remove(filepath)
                    except: pass
                    continue

                # Check orientation
                is_land, vw, vh = check_video_is_landscape(filepath)
                if not SHORTS_MODE and not is_land:
                    # Landscape mode needs landscape footage.
                    print(f"[VIDEO SKIP] Skipped portrait video {filepath} ({vw}x{vh})")
                    try: os.remove(filepath)
                    except: pass
                    continue

                downloaded_video = filepath
                orientation = "Landscape" if is_land else "Portrait"
                print(f"Saved {orientation} Video: {filepath} ({vw}x{vh})")
                break # Only need the first valid video
        except Exception as vid_err:
            print(f"[VIDEO SKIP] {v_title}: {str(vid_err)[:80]}")
            continue

    # --- Landscape mode downloads images after the video ------------------
    if not SHORTS_MODE:
        print(f"Found {len(potential_images)} images. Downloading top {image_limit} in parallel...")
        downloaded_images = download_images(potential_images, image_limit)
        print(f"Downloaded {len(downloaded_images)} images.")

    # --- Recovery pass: re-fetch the page when media is missing -----------
    if not downloaded_images and not downloaded_video:
        print(f"[RETRY] No media found for {asin}; re-fetching the page...")
        retry_content = _fetch_amazon_page(asin, max_rounds=2)
        if retry_content:
            retry_images = []
            for block in re.findall(r"'colorImages':\s*({.*?'originalColorImages')", retry_content, re.DOTALL):
                retry_images.extend(re.findall(r'"hiRes"\s*:\s*"([^"]+)"', block))
            if not retry_images:
                for pattern in (
                    r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_SL\d+_\.jpg',
                    r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._AC_UL\d+_\.jpg',
                    r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\._SL\d+_\.jpg',
                    r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9%+\-_]+\.jpg',
                ):
                    retry_images.extend(re.findall(pattern, retry_content))
                    if len(retry_images) >= 8:
                        break

            retry_images = list(dict.fromkeys(
                re.sub(r'\._[A-Za-z0-9_,]+_\.(jpg|jpeg|png)$', r'.\1', u, flags=re.IGNORECASE)
                for u in retry_images
            ))
            if retry_images:
                print(f"[RETRY] Found {len(retry_images)} image(s) on the retry fetch.")
                downloaded_images = download_images(retry_images, image_limit)
                print(f"[RETRY] Recovered {len(downloaded_images)} image(s).")

    # Check video duration if exists
    video_dur = 0
    if downloaded_video:
        video_dur = get_audio_duration(downloaded_video)
        print(f"Product video duration: {video_dur:.2f}s")

    return downloaded_video, downloaded_images, title, features

def get_custom_provider(provider_id):
    """Returns the custom provider dict for ``provider_id`` (or None)."""
    if not provider_id:
        return None
    for prov in CUSTOM_PROVIDERS:
        if str(prov.get('id', '')).strip().lower() == str(provider_id).strip().lower():
            return prov
    return None


def _normalize_chat_url(base_url):
    """Turns a base URL into a chat-completions endpoint.

    Accepts any of these and produces a working endpoint:
      https://api.river.ai/v1
      https://api.river.ai/v1/
      https://api.river.ai/v1/chat/completions
      https://api.river.ai
    """
    url = (base_url or '').strip()
    if not url:
        return ''
    url = url.rstrip('/')
    if url.endswith('/chat/completions'):
        return url
    if url.endswith('/v1') or url.endswith('/v1beta') or url.endswith('/openai'):
        return url + '/chat/completions'
    return url + '/v1/chat/completions'


def _normalize_gemini_url(base_url, model, key):
    """Builds a Gemini generateContent URL from a base URL."""
    url = (base_url or 'https://generativelanguage.googleapis.com').strip().rstrip('/')
    if 'generateContent' in url:
        sep = '&' if '?' in url else '?'
        return f"{url}{sep}key={key}"
    if '/v1beta' not in url and '/v1' not in url:
        url += '/v1beta'
    return f"{url}/models/{model}:generateContent?key={key}"


def _extract_chat_text(payload):
    """Pulls the assistant text out of an OpenAI-compatible response."""
    try:
        choice = payload['choices'][0]
        message = choice.get('message') or {}
        content = message.get('content')
        if isinstance(content, list):
            # Some providers return content parts instead of a plain string.
            parts = []
            for part in content:
                if isinstance(part, dict) and part.get('text'):
                    parts.append(part['text'])
                elif isinstance(part, str):
                    parts.append(part)
            content = ''.join(parts)
        if content:
            return str(content).strip()
        # Fall back to the legacy completion field.
        if choice.get('text'):
            return str(choice['text']).strip()
    except (KeyError, IndexError, TypeError):
        pass
    return ''


def call_custom_provider(provider, prompt, max_retries=3):
    """Calls a user-defined provider with key rotation and 429 backoff."""
    if not provider:
        return ""
    name = provider.get('name') or provider.get('id') or 'Custom'
    api_type = (provider.get('api_type') or 'chat-completions').strip().lower()
    keys = provider.get('api_keys') or []
    if isinstance(keys, str):
        keys = [k.strip() for k in keys.split('\n') if k.strip()]
    keys = [k for k in keys if k]
    if not keys:
        print(f"Error: No API keys configured for custom provider '{name}'.")
        return ""

    model = (provider.get('model') or '').strip()
    if not model:
        models = provider.get('models') or []
        model = models[0] if models else ''
    if not model:
        print(f"Error: No model configured for custom provider '{name}'.")
        return ""

    extra_headers = provider.get('headers') or {}
    if not isinstance(extra_headers, dict):
        extra_headers = {}

    for key in keys:
        if api_type == 'gemini':
            url = _normalize_gemini_url(provider.get('base_url'), model, key)
            headers = {'Content-Type': 'application/json', **extra_headers}
            data = {"contents": [{"parts": [{"text": prompt}]}]}
        else:
            url = _normalize_chat_url(provider.get('base_url'))
            if not url:
                print(f"Error: No base URL configured for custom provider '{name}'.")
                return ""
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                **extra_headers,
            }
            data = {"model": model, "messages": [{"role": "user", "content": prompt}]}

        for attempt in range(max_retries):
            try:
                r = requests.post(url, headers=headers, json=data, timeout=60)
                if r.status_code == 429:
                    wait_time = 2 * (attempt + 1)
                    print(f"[RETRY] {name} key {key[:6]}... rate limit (429), "
                          f"waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                    time.sleep(wait_time)
                    continue
                if r.status_code >= 400:
                    # Surface the provider's own error text: it is usually the
                    # fastest way to spot a wrong model id or base URL.
                    print(f"[ERROR] {name} HTTP {r.status_code}: {r.text[:300]}")
                    r.raise_for_status()
                payload = r.json()
                if api_type == 'gemini':
                    text = payload['candidates'][0]['content']['parts'][0]['text'].strip()
                else:
                    text = _extract_chat_text(payload)
                if text:
                    return text
                print(f"[WARNING] {name} returned an empty response.")
            except Exception as e:
                print(f"Error calling {name} with key {key[:6]}... "
                      f"(attempt {attempt+1}/{max_retries}): {e}")
                time.sleep(1)
                continue
    return ""


def call_llm_local(prompt):
    """Bridge to call LLM based on service selection with key rotation and rate limit retry support."""
    max_retries = 3

    # Custom providers are resolved first so a user-defined id can never be
    # shadowed by a built-in name.
    custom = get_custom_provider(LLM_SERVICE)
    if custom:
        return call_custom_provider(custom, prompt, max_retries=max_retries)

    if LLM_SERVICE == "gemini":
        if not GEMINI_API_KEYS:
            print("Error: No Gemini API keys found.")
            return ""
        for key in GEMINI_API_KEYS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
            headers = {'Content-Type': 'application/json'}
            data = {"contents": [{"parts": [{"text": prompt}]}]}
            for attempt in range(max_retries):
                try:
                    r = requests.post(url, headers=headers, json=data, timeout=30)
                    if r.status_code == 429: # Rate limit
                        wait_time = 2 * (attempt + 1)
                        print(f"[RETRY] Gemini Key {key[:6]}... rate limit (429), waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue
                    r.raise_for_status()
                    res_json = r.json()
                    return res_json['candidates'][0]['content']['parts'][0]['text'].strip()
                except Exception as e:
                    print(f"Error calling Gemini with key {key[:6]}... (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
    elif LLM_SERVICE == "openrouter":
        if not OPENROUTER_API_KEYS:
            print("Error: No OpenRouter API keys found.")
            return ""
        for key in OPENROUTER_API_KEYS:
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            data = {
                "model": OPENROUTER_MODEL,
                "messages": [{"role": "user", "content": prompt}]
            }
            for attempt in range(max_retries):
                try:
                    r = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=30)
                    if r.status_code == 429: # Rate limit
                        wait_time = 2 * (attempt + 1)
                        print(f"[RETRY] OpenRouter Key {key[:6]}... rate limit (429), waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue
                    r.raise_for_status()
                    return r.json()['choices'][0]['message']['content'].strip()
                except Exception as e:
                    print(f"Error calling OpenRouter with key {key[:6]}... (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
    elif LLM_SERVICE == "openai":
        if not OPENAI_API_KEYS:
            print("Error: No OpenAI API keys found.")
            return ""
        for key in OPENAI_API_KEYS:
            if key.startswith("sk-or-"):
                print(f"[FIX] Detected OpenRouter key in OpenAI field for key {key[:8]}... Redirecting to OpenRouter.")
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                data = {"model": OPENROUTER_MODEL, "messages": [{"role": "user", "content": prompt}]}
                api_url = "https://openrouter.ai/api/v1/chat/completions"
            else:
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                data = {"model": OPENAI_MODEL, "messages": [{"role": "user", "content": prompt}]}
                api_url = "https://api.openai.com/v1/chat/completions"

            for attempt in range(max_retries):
                try:
                    r = requests.post(api_url, headers=headers, json=data, timeout=30)
                    if r.status_code == 429: # Rate limit
                        wait_time = 2 * (attempt + 1)
                        print(f"[RETRY] Key {key[:6]}... rate limit (429), waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue
                    r.raise_for_status()
                    return r.json()['choices'][0]['message']['content'].strip()
                except Exception as e:
                    print(f"Error calling LLM with key {key[:6]}... (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
    elif LLM_SERVICE == "deepseek":
        if not DEEPSEEK_API_KEYS:
            print("Error: No DeepSeek API keys found.")
            return ""
        for key in DEEPSEEK_API_KEYS:
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            data = {
                "model": DEEPSEEK_MODEL,
                "messages": [{"role": "user", "content": prompt}]
            }
            endpoint = DEEPSEEK_ENDPOINT if DEEPSEEK_ENDPOINT else "https://api.deepseek.com/chat/completions"
            for attempt in range(max_retries):
                try:
                    r = requests.post(endpoint, headers=headers, json=data, timeout=30)
                    if r.status_code == 429: # Rate limit
                        wait_time = 2 * (attempt + 1)
                        print(f"[RETRY] DeepSeek Key {key[:6]}... rate limit (429), waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue
                    r.raise_for_status()
                    return r.json()['choices'][0]['message']['content'].strip()
                except Exception as e:
                    print(f"Error calling DeepSeek with key {key[:6]}... (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
    else:
        if not LONGCAT_API_KEYS:
            print("Error: No LongCat API keys found.")
            return ""
        for key in LONGCAT_API_KEYS:
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            data = {
                "model": LONGCAT_MODEL,
                "messages": [{"role": "user", "content": prompt}]
            }
            for attempt in range(max_retries):
                try:
                    r = requests.post(LONGCAT_ENDPOINT, headers=headers, json=data, timeout=30)
                    if r.status_code == 429: # Rate limit
                        wait_time = 2 * (attempt + 1)
                        print(f"[RETRY] LongCat Key {key[:6]}... rate limit (429), waiting {wait_time}s (attempt {attempt+1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue
                    r.raise_for_status()
                    return r.json()['choices'][0]['message']['content'].strip()
                except Exception as e:
                    print(f"Error calling LongCat with key {key[:6]}... (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
    return ""

def generate_smart_fallback_description(title, features, is_single_asin=False):
    """Generates a detailed, multi-sentence product description fallback using scraped title and features."""
    clean_title = (title or "Featured Product").strip()
    clean_title = re.sub(r'(?i)\b(Amazon|Buy|Sale|Discount|Online|Official)\b', '', clean_title).strip()
    clean_title = re.sub(r'[\s\-:_]+', ' ', clean_title).strip()

    valid_feats = []
    if features:
        for f in features:
            f_clean = re.sub(r'<[^>]+>', '', str(f)).strip()
            f_clean = f_clean.rstrip('.')
            if (len(f_clean) > 10 and 
                not any(skip in f_clean.lower() for skip in ['check to see', 'about this item', 'javascript', 'var ', 'function', 'click here'])):
                valid_feats.append(f_clean)

    if valid_feats:
        feat_summary = ". ".join(valid_feats[:4]) + "."
    else:
        feat_summary = "Engineered for high performance, maximum comfort, and long-lasting durability during daily use."

    if SHORTS_MODE and not is_single_asin:
        return (
            f"The {clean_title} offers amazing comfort and quality. {feat_summary} "
            f"A perfect lightweight performance shoe built for everyday wear and workouts."
        )

    return (
        f"The {clean_title} is a top-tier choice designed to deliver outstanding performance and comfort. "
        f"Key features include: {feat_summary} "
        f"Built with premium materials and ergonomic support, these shoes ensure a secure fit whether you are hitting the gym, running errands, or tackling daily workouts. "
        f"With superior traction, breathable construction, and a stylish aesthetic, the {clean_title} is an absolute must-have for your everyday footwear collection."
    )

def rewrite_content_with_ai(original_title, features, is_single_asin=False):
    original_title = (original_title or "").strip() or "Amazon Product Review"
    features = features or ["High quality design and materials", "Reliable performance for daily use"]
    print(f"Rewriting content with {LLM_SERVICE.upper()} {'(Single ASIN Mode)' if is_single_asin else ''}...")
    
    title_prompt = (
        f"TASK: Rewrite this Amazon product title into a professional English (US) title.\n"
        f"CRITICAL REQUIREMENTS:\n"
        f"1. OUTPUT MUST BE ENTIRELY IN AMERICAN ENGLISH (US) REGARDLESS OF THE INPUT LANGUAGE.\n"
        f"2. Short (under 10 words)\n"
        f"3. Catchy and Professional\n"
        f"4. MUST include the BRAND and MODEL name\n"
        f"5. Output ONLY the rewritten title, no quotes, no markdown, no explanation.\n\n"
        f"ORIGINAL TITLE: {original_title}"
    )
    
    # Adjust length based on single or multi-ASIN mode
    is_truly_single = is_single_asin
    
    # FORCED SHORTS MODE LOGIC
    if SHORTS_MODE:
        if is_truly_single:
            word_count = "between 110 and 120 words"
            instruction = "Provide a detailed review."
        else:
            word_count = "EXACTLY 7 to 10 words. BE EXTREMELY BRIEF."
            instruction = "Write ONLY 1 very short sentence. Focus ONLY on the single best benefit. Target 8 words."
    else:
        # Normal YouTube Mode
        if is_truly_single:
            word_count = "between 400 and 500 words"
            instruction = """Provide an extremely detailed, comprehensive long-form product review. 
CRITICAL STRUCTURE: You MUST start each section with its EXACT header on a new line. 
REQUIRED HEADERS:
Key Features
Performance
Pros & Cons
Final Verdict

Example:
Key Features
[Your detailed text here]

Performance
[Your detailed text here]

Do NOT use markdown bolding (like **Key Features**) or leading hashtags (like # Key Features). Just the plain header text."""
        else:
            word_count = "between 130 and 150 words"
            instruction = "Provide a standard review."
            
    desc_prompt_template = f"""TASK: Write a YouTube product review script for voice-over in American English (US).
PRODUCT: [TITLE]
FEATURES: [FEATURES]

LENGTH REQUIREMENT: {word_count}
STYLE: {instruction}

CRITICAL RULES:
1. OUTPUT MUST BE ENTIRELY IN AMERICAN ENGLISH (US) REGARDLESS OF THE INPUT LANGUAGE.
2. DO NOT exceed the word count.
3. Tone: professional and energetic.
4. No intro/outro mentions, just the product content.
5. Output ONLY the script text in plain US English.
"""

    # Parallelize LLM calls for title and description with minor staggering to avoid rate limit spikes
    with ThreadPoolExecutor(max_workers=2) as executor:
        f_title = executor.submit(call_llm_local, title_prompt)
        time.sleep(0.3) # Minor stagger to avoid simultaneous HTTP hit
        desc_prompt_parallel = desc_prompt_template.replace("[TITLE]", original_title).replace("[FEATURES]", ", ".join(features or []))
        f_desc = executor.submit(call_llm_local, desc_prompt_parallel)
        
        # Wait for both to complete
        raw_title = f_title.result()
        raw_desc = f_desc.result()

    new_title = raw_title.strip('"').strip('*').strip() or original_title
    print(f"AI Title Generated: {new_title}")

    new_desc = raw_desc.replace("*", "").strip()
    
    # NEW FIX: Aggressively remove "Introduction" header if it starts the script
    new_desc = re.sub(r'^(Introduction|Intro|Review|Description|Product Review|Summary)[\s\d\.\-:]*\n?', '', new_desc, flags=re.IGNORECASE).strip()
    
    # Also catch cases where it's a very short first sentence like "Introduction. This is a..."
    first_sentence_match = re.search(r'^Introduction[\s\.\-:]+', new_desc, flags=re.IGNORECASE)
    if first_sentence_match:
        new_desc = new_desc[first_sentence_match.end():].strip()

    new_desc = re.sub(r'^#[^#\n]+\n', '', new_desc).strip() # Remove markdown H1 if present
    
    # CHECK FOR MISSING / STUB / GENERIC DESCRIPTION ("Check out this product!") AND GENERATE SMART FALLBACK
    is_stub_desc = (
        not new_desc or 
        len(new_desc.split()) < (5 if (SHORTS_MODE and not is_single_asin) else 15) or 
        "check out this product" in new_desc.lower() or 
        new_desc.strip().rstrip("!.") in ["Check out this product", "Check out this item", "Product Description"]
    )
    if is_stub_desc:
        print(f"[FALLBACK] AI description was missing or stub ({len(new_desc.split())} words). Generating smart fallback description...")
        new_desc = generate_smart_fallback_description(original_title, features, is_single_asin=is_single_asin)

    # SMART TRUNCATION FOR SHORTS MULTI-ASIN
    # If the AI fails to follow the word limit, we trim to the last full sentence within 12 words
    if SHORTS_MODE and not is_single_asin:
        words = new_desc.split()
        if len(words) > 12:
            print(f"[FIX] AI Over-generated ({len(words)} words). Truncating at the last full sentence near 10 words.")
            truncated_raw = " ".join(words[:12])
            sentences = re.split(r'(?<=[.!?])\s+', truncated_raw)
            if len(sentences) > 1:
                new_desc = " ".join(sentences[:-1])
                if len(new_desc.split()) < 4:
                    new_desc = " ".join(words[:10]) + "."
            else:
                new_desc = " ".join(words[:10]) + "."
            
    print(f"AI Description Generated ({len(new_desc.split())} words)")

    return new_title, new_desc

import unicodedata

# Cross-thread pacing state (products are processed in separate threads, each
# with its own asyncio event loop, so an asyncio primitive cannot be shared).
_tts_pace_lock = threading.Lock()
_tts_next_request_time = 0.0

# Segments that failed every attempt; retried once more right before rendering.
_tts_pending_failures = []
_tts_pending_lock = threading.Lock()


def sanitize_tts_text(text):
    """Sanitizes text for TTS by converting non-ASCII symbols/accents into clean US English ASCII text to prevent Edge-TTS language switching."""
    if not text:
        return ""
    # Normalize unicode characters
    text = unicodedata.normalize('NFKD', text)
    replacements = {
        '’': "'", '‘': "'", '`': "'",
        '“': '"', '”': '"',
        '–': '-', '—': '-',
        '™': '', '®': '', '©': '',
        '\xa0': ' ', '\t': ' '
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # Strip any non-ASCII characters that confuse TTS language detectors
    text = text.encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'\s+', ' ', text).strip()
    return text

async def _pace_tts_request():
    """Space out Edge TTS connections across all threads/event loops.

    The underlying service drops requests that arrive too quickly, so we keep a
    global (thread-safe) minimum interval between connection attempts.
    """
    global _tts_next_request_time
    with _tts_pace_lock:
        now = time.monotonic()
        start_at = max(now, _tts_next_request_time)
        # Add a little jitter so retries do not resynchronise into bursts.
        _tts_next_request_time = start_at + TTS_MIN_REQUEST_INTERVAL + random.uniform(0, 0.08)
    wait_for = start_at - time.monotonic()
    if wait_for > 0:
        await asyncio.sleep(wait_for)


def _tts_retry_delay(attempt):
    """Exponential backoff with jitter, followed by a longer cooldown."""
    if attempt <= 6:
        delay = TTS_RETRY_BASE_DELAY * (1.6 ** (attempt - 1))
        delay = min(TTS_RETRY_MAX_DELAY, delay)
    else:
        delay = TTS_RETRY_COOLDOWN_DELAY
    return delay + random.uniform(0, 0.7)


def _tts_attempt_timeout(text):
    """Generous per-attempt budget: long descriptions stream more slowly."""
    budget = TTS_ATTEMPT_TIMEOUT_BASE + TTS_ATTEMPT_TIMEOUT_PER_CHAR * len(text or "")
    return max(TTS_ATTEMPT_TIMEOUT_BASE, min(TTS_ATTEMPT_TIMEOUT_MAX, budget))


def _is_edge_voice_name(name):
    """Edge voices look like 'en-US-EmmaNeural'; provider voice IDs do not."""
    return bool(name) and bool(re.match(r"^[a-z]{2,3}-[A-Za-z]{2,4}-.+Neural$", name.strip()))


def _edge_voice_for_attempt(base_voice, attempt):
    """Use the configured voice first, rotate through fallbacks only if it keeps failing."""
    base = (base_voice or "").strip()
    # Never pass an ElevenLabs/Cartesia voice ID to Edge TTS.
    if not _is_edge_voice_name(base):
        base = EDGE_VOICE
    if attempt <= TTS_VOICE_ROTATE_AFTER:
        return base
    rotation = [v for v in TTS_EDGE_FALLBACK_VOICES if v.lower() != base.lower()]
    if not rotation:
        return base
    return rotation[(attempt - TTS_VOICE_ROTATE_AFTER - 1) % len(rotation)]


def _tts_file_is_valid(path):
    try:
        return os.path.exists(path) and os.path.getsize(path) >= TTS_MIN_VALID_BYTES
    except OSError:
        return False


def _clean_tts_output(path):
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _tts_service_available(service):
    if service == "elevenlabs":
        return bool(ELEVENLABS_API_KEY)
    if service == "ai33pro":
        return bool(AI33PRO_API_KEY)
    if service == "cartesia":
        return bool(CARTESIA_API_KEY)
    return False


async def _synthesize_edge(text, output_path, voice, attempt):
    await _pace_tts_request()
    v_id = _edge_voice_for_attempt(voice, attempt)
    configured = _edge_voice_for_attempt(voice, 1)
    if attempt > TTS_VOICE_ROTATE_AFTER and v_id != configured:
        print(f"[TTS] Trying fallback voice {v_id} for '{text[:30]}...'")
    communicate = edge_tts.Communicate(text, v_id, rate=EDGE_RATE, pitch=EDGE_PITCH)
    await communicate.save(output_path)


def _synthesize_elevenlabs(text, output_path, voice):
    v_id = voice or ELEVENLABS_VOICE_ID
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{v_id}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY
    }
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
    }
    resp = requests.post(url, json=data, headers=headers, timeout=90)
    if resp.status_code != 200:
        raise RuntimeError(f"ElevenLabs HTTP {resp.status_code}: {resp.text[:200]}")
    with open(output_path, "wb") as f:
        f.write(resp.content)


def _synthesize_ai33pro(text, output_path, voice):
    v_id = voice or AI33PRO_VOICE_ID
    url = f"https://api.ai33.pro/v1/text-to-speech/{v_id}"
    headers = {
        "Content-Type": "application/json",
        "xi-api-key": AI33PRO_API_KEY
    }
    data = {
        "text": text,
        "model_id": AI33PRO_MODEL_ID,
        "with_transcript": False
    }
    resp = requests.post(url, json=data, headers=headers, timeout=20)
    if resp.status_code != 200:
        raise RuntimeError(f"AI33Pro HTTP {resp.status_code}: {resp.text[:200]}")
    res_json = resp.json()
    if not res_json.get("success"):
        raise RuntimeError(f"AI33Pro error: {res_json.get('message')}")
    task_id = res_json.get("task_id")
    check_url = f"https://api.ai33.pro/v1/task/{task_id}"
    for _ in range(120):
        c_resp = requests.get(check_url, headers={"xi-api-key": AI33PRO_API_KEY}, timeout=10)
        if c_resp.status_code == 200:
            c_data = c_resp.json()
            status = c_data.get("status")
            if status == "done":
                audio_url = c_data.get("metadata", {}).get("audio_url")
                if audio_url:
                    a_resp = requests.get(audio_url, timeout=60)
                    if a_resp.status_code == 200:
                        with open(output_path, "wb") as f:
                            f.write(a_resp.content)
                        return
                raise RuntimeError("AI33Pro finished without an audio URL")
            if status in ("failed", "error"):
                raise RuntimeError(f"AI33Pro task failed: {c_data.get('error_message')}")
        time.sleep(1)
    raise RuntimeError("AI33Pro task timed out")


def _synthesize_offline(text, output_path):
    """Last-resort offline synthesis via the built-in Windows speech engine.

    Used only when every online attempt failed, so the render still gets a
    real voice-over instead of a silent segment. Requires ffmpeg (already a
    hard dependency of this project) to convert the generated WAV to MP3.
    """
    if os.name != "nt":
        raise RuntimeError("offline speech fallback is only available on Windows")

    wav_path = output_path + ".offline.wav"
    txt_path = output_path + ".offline.txt"
    with open(txt_path, "w", encoding="utf-8-sig") as f:
        f.write(text)

    ps_script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$s.Rate = 0;"
        "$s.Volume = 100;"
        "$s.SetOutputToWaveFile($env:SAPI_OUT_FILE);"
        "$s.Speak([System.IO.File]::ReadAllText($env:SAPI_TEXT_FILE));"
        "$s.Dispose();"
    )
    import subprocess as _sp
    env = dict(os.environ)
    env["SAPI_TEXT_FILE"] = os.path.abspath(txt_path)
    env["SAPI_OUT_FILE"] = os.path.abspath(wav_path)
    try:
        _sp.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=True, capture_output=True, text=True, timeout=300, env=env,
        )
        if not _tts_file_is_valid(wav_path):
            raise RuntimeError("offline speech engine produced no audio")
        run_ffmpeg([
            "ffmpeg", "-y", "-i", wav_path,
            "-ar", "44100", "-ac", "2", "-ab", "128k", output_path,
        ])
    finally:
        for tmp in (wav_path, txt_path):
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def _synthesize_cartesia(text, output_path, voice):
    v_id = voice or CARTESIA_VOICE_ID
    url = "https://api.cartesia.ai/tts/bytes"
    headers = {
        "X-API-Key": CARTESIA_API_KEY,
        "Cartesia-Version": "2024-06-10",
        "Content-Type": "application/json"
    }
    payload = {
        "model_id": CARTESIA_MODEL_ID,
        "transcript": text,
        "voice": {
            "mode": "id",
            "id": v_id
        },
        "output_format": {
            "container": "mp3",
            "bit_rate": 128000,
            "sample_rate": 44100
        }
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=90)
    if resp.status_code != 200:
        raise RuntimeError(f"Cartesia HTTP {resp.status_code}: {resp.text[:200]}")
    with open(output_path, "wb") as f:
        f.write(resp.content)


async def _synthesize_once(service, text, output_path, voice, attempt):
    """Runs a single synthesis attempt. Raises on failure."""
    if service == "elevenlabs":
        await asyncio.to_thread(_synthesize_elevenlabs, text, output_path, voice)
    elif service == "ai33pro":
        await asyncio.to_thread(_synthesize_ai33pro, text, output_path, voice)
    elif service == "cartesia":
        await asyncio.to_thread(_synthesize_cartesia, text, output_path, voice)
    else:
        await _synthesize_edge(text, output_path, voice, attempt)


async def generate_tts(text, output_path, voice=None, track_failures=True, allow_offline=None):
    """Generates TTS audio with pacing, retries and validation.

    Edge TTS intermittently returns an empty synthesis turn ("No audio was
    received"). Those failures are transient, so each segment is retried with
    exponential backoff (rotating voices later on) instead of silently
    producing a silent video segment.

    Segments that still fail are queued and retried in a later recovery pass,
    which can finally fall back to a local offline voice so no segment is ever
    left silent.
    """
    if not text or not text.strip():
        return None
    text = sanitize_tts_text(text)
    if not text:
        return None

    # Prefer the natural online voice first: the offline voice is only used by
    # the recovery pass, after the service has had time to recover.
    use_offline = (not track_failures) if allow_offline is None else allow_offline

    primary_service = TTS_SERVICE if _tts_service_available(TTS_SERVICE) else "edge"
    last_error = None

    for attempt in range(1, TTS_MAX_ATTEMPTS + 1):
        # Stick to the configured provider for the first attempts, then fall
        # back to Edge TTS (free) if the paid provider keeps failing.
        service = primary_service
        if service != "edge" and attempt > 2:
            if attempt == 3:
                print(f"[TTS] {primary_service} kept failing; falling back to Edge TTS for this segment")
            service = "edge"

        _clean_tts_output(output_path)
        try:
            await asyncio.wait_for(
                _synthesize_once(service, text, output_path, voice, attempt),
                timeout=_tts_attempt_timeout(text),
            )
            if _tts_file_is_valid(output_path):
                if track_failures:
                    with _tts_pending_lock:
                        _tts_pending_failures[:] = [
                            item for item in _tts_pending_failures if item[1] != output_path
                        ]
                if attempt > 1:
                    print(f"[TTS] Recovered '{text[:32]}...' on attempt {attempt}/{TTS_MAX_ATTEMPTS}")
                return output_path
            raise RuntimeError("empty or invalid audio file")
        except Exception as e:
            last_error = e
            _clean_tts_output(output_path)
            if attempt < TTS_MAX_ATTEMPTS:
                delay = _tts_retry_delay(attempt)
                print(
                    f"[TTS RETRY {attempt}/{TTS_MAX_ATTEMPTS}] "
                    f"'{text[:32]}...' failed ({type(e).__name__}: {e}); "
                    f"retrying in {delay:.1f}s"
                )
                await asyncio.sleep(delay)

    # Last resort: generate the line locally so the segment is never silent.
    if TTS_OFFLINE_FALLBACK and use_offline:
        try:
            await asyncio.to_thread(_synthesize_offline, text, output_path)
            if _tts_file_is_valid(output_path):
                print(
                    f"[TTS] Offline fallback voice used for '{text[:40]}...' "
                    f"(online service unavailable)"
                )
                if track_failures:
                    with _tts_pending_lock:
                        _tts_pending_failures[:] = [
                            item for item in _tts_pending_failures if item[1] != output_path
                        ]
                return output_path
            raise RuntimeError("offline fallback produced an invalid file")
        except Exception as offline_error:
            print(f"[TTS] Offline fallback failed: {type(offline_error).__name__}: {offline_error}")
            _clean_tts_output(output_path)

    if track_failures:
        # Do not render silence: keep the text queued for the recovery pass,
        # which retries online and finally falls back to the offline voice.
        print(
            f"[TTS DELAYED] '{text[:40]}...' failed {TTS_MAX_ATTEMPTS} attempts "
            f"({type(last_error).__name__}: {last_error}). Queued for the recovery pass."
        )
        _clean_tts_output(output_path)
        with _tts_pending_lock:
            _tts_pending_failures[:] = [
                item for item in _tts_pending_failures if item[1] != output_path
            ]
            _tts_pending_failures.append((text, output_path, voice))
        return None

    print(
        f"[TTS FAILED] '{text[:40]}...' after {TTS_MAX_ATTEMPTS} attempts "
        f"({type(last_error).__name__}: {last_error}). Segment will be silent."
    )
    _clean_tts_output(output_path)
    return None


async def retry_pending_tts(pause_seconds=8.0):
    """Second-chance pass for segments that failed earlier in the run.

    Runs right before rendering, giving the TTS service a bit more time to
    recover instead of leaving silent segments in the final video.
    """
    with _tts_pending_lock:
        pending = list(_tts_pending_failures)
        _tts_pending_failures.clear()
    if not pending:
        return 0

    print(f"[TTS] Retrying {len(pending)} segment(s) that failed earlier...")
    if pause_seconds > 0:
        await asyncio.sleep(pause_seconds)

    results = await asyncio.gather(
        *(generate_tts(t, p, v, track_failures=False, allow_offline=True) for t, p, v in pending)
    )
    recovered = sum(1 for r in results if r)
    print(f"[TTS] Recovery pass: {recovered}/{len(pending)} segment(s) generated")
    return recovered

def process_single_asin(asin, keyword, keyword_dir, is_single_asin=False):
    if not asin: return None
    print(f"Processing {asin}...")
    asin_dir = os.path.join(keyword_dir, asin)
    if not os.path.exists(asin_dir): os.makedirs(asin_dir)

    vid, imgs, title, feats = download_assets(asin, base_dir=asin_dir)
    
    new_title, desc = rewrite_content_with_ai(title, feats, is_single_asin=is_single_asin)
    
    t_aud = os.path.join(asin_dir, "title.mp3")
    
    # Run TTS in parallel for both title and description
    async def run_product_tts():
        # NORMAL MODE SINGLE ASIN: Split description by headers and generate separate audio for each paragraph
        if not SHORTS_MODE and is_single_asin:
            import re
            
            # First, sanitize description to remove common artifacts
            desc_clean_total = desc.strip().replace("*", "").replace("#", "")
            
            # Much more flexible split pattern
            # Using capturing group with non-capturing content to ensure we catch 'Key Features' etc properly
            header_pattern = r'(\n(?:Key Features|Performance|Pros & Cons|Pros and Cons|Final Verdict|The Verdict|Conclusion|Introduction|Key Specification|Specification)[\s:*#\-]*(?:\n|$))'
            # We add a fallback split if AI doesn't use newlines but uses bold/hashes
            full_pattern = r'(\n?(?:\*\*|#+ )?(?:Key Features|Performance|Pros & Cons|Pros and Cons|Final Verdict|The Verdict|Conclusion|Introduction|Key Specification|Specification)[\s:*#\-]*(?:\*\*|:)?(?:\n|$))'
            parts = re.split(full_pattern, desc, flags=re.IGNORECASE)
            
            audio_tasks = []
            segment_data = [] 
            
            valid_headers = ["Key Features", "Performance", "Pros & Cons", "Pros and Cons", "Final Verdict", "The Verdict", "Conclusion", "Introduction", "Key Specification", "Specification"]
            
            # Start with INTRODUCTION by default
            last_header_found = "INTRODUCTION"
            has_seen_any_header_yet = False
            
            for p in parts:
                p_text = p.strip()
                if not p_text: continue
                
                # Check if this specific part is a header
                p_clean = p_text.replace("*", "").replace("#", "").strip(": ").strip()
                is_header = any(h.lower() == p_clean.lower() for h in valid_headers)
                
                if is_header:
                    has_seen_any_header_yet = True
                    last_header_found = p_clean.upper()
                    # Headers only change the label, they don't get an audio segment
                    segment_data.append((p_clean.upper(), True, None, last_header_found))
                else:
                    # Normal text paragraph (voiced)
                    idx = len(audio_tasks)
                    path = os.path.join(asin_dir, f"desc_part_{idx}.mp3")
                    audio_tasks.append(generate_tts(p_text, path))
                    # Each text segment gets the 'active' label (defaults to INTRODUCTION at start)
                    segment_data.append((p_text, False, idx, last_header_found))

            # Generate all TTS
            t_res_task = generate_tts(new_title, t_aud)
            d_results = await asyncio.gather(t_res_task, *audio_tasks)
            t_res = d_results[0]
            d_audios_res = d_results[1:]
            
            # Re-encode all audio segments to ensure same sample rate/bitrate for concat
            # This fixes the low/normal volume issues when mixing AI33 and EdgeTTS (if any)
            # or even between segments.
            print(f"[SYSTEM] Normalizing audio for ASIN {asin}...")
            all_audios_to_norm = ([t_res] if (t_res and os.path.exists(t_res)) else []) + d_audios_res
            for res in all_audios_to_norm:
                if res and os.path.exists(res):
                    norm_path = res + "_norm.mp3"
                    try:
                        # Re-encode to standard 44.1kHz, 128k, Stereo
                        run_ffmpeg(["ffmpeg", "-y", "-i", res, "-ar", "44100", "-ac", "2", "-ab", "128k", norm_path])
                        os.replace(norm_path, res)
                    except: pass

            # Re-map correctly and prepend product title narration (t_res)
            final_map = []
            # Always record the expected path: if this segment failed, the
            # recovery pass retries it later and the timeline picks it up.
            final_map.append((t_aud, new_title, False, "INTRODUCTION"))

            for x in segment_data:
                # x struct: (text, is_header, audio_idx, active_label)
                label = x[3]
                is_hdr = x[1]
                
                if is_hdr:
                    # Header rows themselves have no audio file
                    final_map.append((None, x[0], True, label))
                else:
                    # Body text rows get their expected audio path
                    aud_idx = x[2]
                    aud_path = os.path.join(asin_dir, f"desc_part_{aud_idx}.mp3")
                    final_map.append((aud_path, x[0], False, label))
            
            return t_res, final_map
        
        else:
            # Default handling for Multi-ASIN or Shorts
            d_aud = os.path.join(asin_dir, "desc.mp3")
            
            # FORCE AI33PRO for Title/Description if selected
            if TTS_SERVICE == "ai33pro" and AI33PRO_API_KEY:
                t_res, d_res = await asyncio.gather(
                    generate_tts(new_title, t_aud, AI33PRO_VOICE_ID),
                    generate_tts(desc, d_aud, AI33PRO_VOICE_ID)
                )
            else:
                t_res, d_res = await asyncio.gather(
                    generate_tts(new_title, t_aud),
                    generate_tts(desc, d_aud)
                )
            
            # Re-encode for volume/codec consistency if they exist
            for r in [t_res, d_res]:
                if r and os.path.exists(r):
                    norm_path = r + "_norm.mp3"
                    try:
                        run_ffmpeg(["ffmpeg", "-y", "-i", r, "-ar", "44100", "-ac", "2", "-ab", "128k", norm_path])
                        os.replace(norm_path, r)
                    except: pass

            # Prepend the product title narration (t_res) to product slide audio segments
            # Expected paths are recorded even on failure so the recovery pass can fill them in.
            audio_list = []
            audio_list.append((t_aud, new_title, False))
            audio_list.append((d_aud, desc, False))
            
            return t_res, audio_list
    
    t_res, segment_audio_info = asyncio.run(run_product_tts())

    # --- Media safety net -------------------------------------------------
    # A product with no usable footage would render as a blank white screen.
    # Instead of drawing a placeholder card, retry the download once more with
    # a fresh page fetch — the first attempt often hits a stripped response.
    if not vid and not imgs:
        print(f"[RETRY] No media for ASIN {asin}; retrying the download...")
        try:
            vid2, imgs2, _, _ = download_assets(asin, base_dir=asin_dir)
            if vid2:
                vid = vid2
            if imgs2:
                imgs = imgs2
            print(f"[RETRY] Second attempt: video={'yes' if vid else 'no'}, "
                  f"images={len(imgs)}")
        except Exception as retry_err:
            print(f"[RETRY] Second attempt failed: {retry_err}")

    if not vid and not imgs:
        print(f"[WARNING] ASIN {asin} still has no media after retrying. "
              f"The segment will be skipped rather than showing a placeholder.")

    # Structure the product data
    product_data = {
        'asin': asin,
        'video': vid,
        'images': imgs,
        'title': new_title,
        'description': desc,
        'features': feats,
        'audio_segments': segment_audio_info # [(path, text, is_header, label), ...]
    }
    
    return product_data


def _generate_landscape_thumbnail_asset(base_dir, keyword, human_kw, meta, thumb_source_imgs):
    """Original 1280x720 thumbnail flow. Kept byte-for-byte equivalent."""
    thumb_path = os.path.join(base_dir, f"{keyword}.jpg")
    bg_dir = os.path.join(os.path.dirname(__file__), "bg_img")

    formatted_thumb_title = thumbnail_generator.format_thumbnail_title(
        meta.get('title', ''),
        use_top=THUMB_USE_TOP,
        use_year=THUMB_USE_YEAR,
        year=YEAR
    )

    thumb_generated = False
    if THUMBNAIL_METHOD == "brush_badge":
        print("[THUMBNAIL] Using High-CTR Brush & Badge generator method...")
        try:
            thumb_generated = thumbnail_generator.generate_brush_badge_thumbnail(
                product_image_paths=thumb_source_imgs,
                title_text=meta.get('title', ''),
                output_path=thumb_path,
                bg_folder=bg_dir,
                model_name=REMBG_MODEL,
                year=YEAR,
                font_name=THUMB_FONT if THUMB_FONT else "BebasNeue Bold.ttf"
            )
        except Exception as bb_e:
            print(f"[WARNING] High-CTR Brush Badge generation failed: {bb_e}. Falling back to standard canvas generator.")

    elif THUMBNAIL_METHOD == "google_labs":
        print("[THUMBNAIL] Using Google Labs Playwright AI generator method...")
        try:
            import google_labs_thumbnail
            thumb_generated = google_labs_thumbnail.generate_google_labs_thumbnail(
                keyword_folder_path=base_dir,
                output_path=thumb_path,
                title_text=formatted_thumb_title,
                keyword=human_kw,
                product_image_paths=thumb_source_imgs,
            )
            if thumb_generated:
                # The AI does not always honour the safe-area instruction, so
                # shrink the artwork when text bleeds off the left/right edges.
                google_labs_thumbnail.ensure_safe_margins(thumb_path)
        except Exception as gl_e:
            print(f"[WARNING] Google Labs Playwright generation failed: {gl_e}. Falling back to standard canvas generator.")

    elif THUMBNAIL_METHOD == "avatar_canvas":
        print("[THUMBNAIL] Using Avatar Canvas thumbnail generator method...")
        try:
            avatar_dir = os.path.join(os.path.dirname(__file__), "avatars")
            thumb_generated = thumbnail_generator.generate_avatar_thumbnail(
                product_image_paths=thumb_source_imgs,
                title_text=formatted_thumb_title,
                output_path=thumb_path,
                avatar_folder=avatar_dir,
                bg_folder=bg_dir,
                bg_overlay_color=COLOR_THUMB_OVERLAY,
                bg_overlay_opacity=VAL_THUMB_OVERLAY_OPACITY,
                bg_blur=VAL_THUMB_BG_BLUR,
                text_colors=[COLOR_THUMB_TEXT_TOP, COLOR_THUMB_TEXT_BOT],
                text_bg_color=COLOR_THUMB_TEXT_BG,
                text_bg_opacity=VAL_THUMB_TEXT_BG_OPACITY,
                glow_color=COLOR_THUMB_GLOW,
                glow_radius_mult=VAL_THUMB_GLOW_RADIUS,
                glow_opacity=VAL_THUMB_GLOW_OPACITY,
                font_name=THUMB_FONT,
                model_name=REMBG_MODEL,
                show_year_badge=THUMB_USE_YEAR,
                year_text=YEAR,
                year_badge_color=COLOR_THUMB_YEAR_BG,
                year_badge_text_color=COLOR_THUMB_YEAR_TEXT
            )
        except Exception as av_e:
            print(f"[WARNING] Avatar Canvas generation failed: {av_e}. Falling back to standard canvas generator.")

    if not thumb_generated:
        print("[THUMBNAIL] Using standard canvas thumbnail generator...")
        thumbnail_generator.generate_thumbnail(
            thumb_source_imgs[0],
            formatted_thumb_title,
            thumb_path,
            bg_folder=bg_dir,
            bg_overlay_color=COLOR_THUMB_OVERLAY,
            bg_overlay_opacity=VAL_THUMB_OVERLAY_OPACITY,
            bg_blur=VAL_THUMB_BG_BLUR,
            text_colors=[COLOR_THUMB_TEXT_TOP, COLOR_THUMB_TEXT_BOT],
            text_bg_color=COLOR_THUMB_TEXT_BG,
            text_bg_opacity=VAL_THUMB_TEXT_BG_OPACITY,
            glow_color=COLOR_THUMB_GLOW,
            glow_radius_mult=VAL_THUMB_GLOW_RADIUS,
            glow_opacity=VAL_THUMB_GLOW_OPACITY,
            font_name=THUMB_FONT,
            model_name=REMBG_MODEL
        )

    apply_seo_metadata(thumb_path, human_kw, meta['tags'], meta['title'])
    return thumb_path


def _generate_shorts_thumbnail_assets(base_dir, keyword, human_kw, meta, thumb_source_imgs):
    """Creates the 1080x1920 Shorts thumbnail (+ optional 16:9 companion).

    Uses only the ``shorts_thumb_*`` settings namespace, so tuning Shorts can
    never change the landscape thumbnail output.
    """
    if not SHORTS_THUMB_ENABLED:
        print("[THUMBNAIL] Shorts thumbnail disabled in settings; skipping.")
        return None

    thumb_path = os.path.join(base_dir, f"{keyword}_shorts.jpg")
    bg_dir = os.path.join(os.path.dirname(__file__), SHORTS_THUMB_BG_FOLDER)
    if not os.path.exists(bg_dir):
        bg_dir = os.path.join(os.path.dirname(__file__), "shorts_bg_img")
    avatar_dir = os.path.join(os.path.dirname(__file__), "avatars")

    formatted_title = thumbnail_generator.format_thumbnail_title(
        meta.get('title', ''),
        use_top=THUMB_USE_TOP,
        use_year=False,          # year is rendered as a badge instead
        year=YEAR
    )

    # Deterministic seed: same keyword -> same design every run, while
    # different keywords get visibly different layouts/backgrounds/badges.
    seed_basis = f"{keyword}|{SHORTS_THUMB_TEMPLATE}|{SHORTS_THUMB_VARIATION_SALT}"
    seed_value = abs(hash(seed_basis)) % (2 ** 32)

    ok = False

    # --- Google Labs AI path (9:16) -------------------------------------
    if SHORTS_THUMB_METHOD == "google_labs":
        print("[THUMBNAIL] Using Google Labs AI generator for the Shorts (9:16) thumbnail...")
        try:
            import google_labs_thumbnail
            ok = google_labs_thumbnail.generate_google_labs_thumbnail(
                keyword_folder_path=base_dir,
                output_path=thumb_path,
                title_text=formatted_title,
                keyword=human_kw,
                vertical=True,
                product_image_paths=thumb_source_imgs,
            )
            if ok:
                # Keep the untouched AI artwork so the 16:9 companion can be
                # built from every pixel the model generated, not from the
                # already-cropped 9:16 version.
                original_path = os.path.join(base_dir, f"{keyword}_shorts_original.jpg")
                # Google Labs may return a square image; force exact 9:16.
                google_labs_thumbnail.normalize_to_shorts(
                    thumb_path, 1080, 1920, keep_original=original_path
                )
                # Report (but never alter) any text that bleeds off the edges.
                google_labs_thumbnail.ensure_safe_margins(thumb_path)
        except Exception as gl_err:
            print(f"[WARNING] Google Labs Shorts thumbnail failed: {gl_err}")
            ok = False

        if not ok:
            print("[THUMBNAIL] Falling back to the canvas Shorts generator...")

    # --- Canvas (PIL) path ----------------------------------------------
    if not ok:
        try:
            ok = thumbnail_generator.generate_shorts_thumbnail(
                product_image_paths=thumb_source_imgs,
                title_text=formatted_title,
                output_path=thumb_path,
                bg_folder=bg_dir,
                avatar_folder=avatar_dir,
                use_avatar=SHORTS_THUMB_USE_AVATAR,
                template=SHORTS_THUMB_TEMPLATE,
                accent_mode=SHORTS_THUMB_ACCENT_MODE,
                fallback_accent=SHORTS_THUMB_ACCENT_COLOR,
                text_primary=SHORTS_THUMB_TEXT_PRIMARY,
                text_highlight=SHORTS_THUMB_TEXT_HIGHLIGHT,
                text_bg_color=SHORTS_THUMB_TEXT_BG,
                text_bg_opacity=SHORTS_THUMB_TEXT_BG_OPACITY,
                text_outline=SHORTS_THUMB_TEXT_OUTLINE,
                overlay_opacity=SHORTS_THUMB_OVERLAY_OPACITY,
                bg_blur=SHORTS_THUMB_BG_BLUR,
                glow_color=SHORTS_THUMB_GLOW_COLOR,
                glow_radius_mult=SHORTS_THUMB_GLOW_RADIUS,
                glow_opacity=SHORTS_THUMB_GLOW_OPACITY,
                font_name=SHORTS_THUMB_FONT,
                model_name=REMBG_MODEL,
                show_year_badge=SHORTS_THUMB_SHOW_YEAR,
                year_text=YEAR,
                year_badge_color=COLOR_THUMB_YEAR_BG,
                year_badge_text_color=COLOR_THUMB_YEAR_TEXT,
                max_words=SHORTS_THUMB_MAX_WORDS,
                seed=seed_value,
            )
        except Exception as shorts_err:
            print(f"[WARNING] Shorts thumbnail generation failed: {shorts_err}")
            ok = False

    if not ok or not os.path.exists(thumb_path):
        print("[WARNING] Shorts thumbnail could not be generated.")
        return None

    apply_seo_metadata(thumb_path, human_kw, meta['tags'], meta['title'])

    if SHORTS_THUMB_DUAL_16X9:
        companion_path = os.path.join(base_dir, f"{keyword}_shorts_16x9.jpg")
        # Prefer the untouched AI artwork: cropping the 9:16 version to 16:9
        # would cut off the title. The original still contains everything.
        original_path = os.path.join(base_dir, f"{keyword}_shorts_original.jpg")
        source_for_companion = original_path if os.path.exists(original_path) else thumb_path
        if thumbnail_generator.make_16x9_from_shorts(source_for_companion, companion_path):
            apply_seo_metadata(companion_path, human_kw, meta['tags'], meta['title'])

    return thumb_path


async def main_pipeline():
    print(">>> Starting Amazon Video Maker Pipeline <<<")
    
    # --- Quota Check ---
    quota = "unlimited"
    used_count_arg = 0
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--quota", help="Video creation quota", default="unlimited")
    parser.add_argument("--used", help="Current used count", type=int, default=0)
    parser.add_argument("--shorts", action="store_true", help="Enable 9:16 Shorts Mode")
    parser.add_argument("--profile", help="Channel profile id to apply", default="")
    args, unknown = parser.parse_known_args()
    quota = args.quota
    used_count_arg = args.used
    global SHORTS_MODE
    if args.shorts:
        SHORTS_MODE = True
        print("[SYSTEM] Shorts Mode (9:16) Enabled by CLI!")
    else:
        # Explicitly set to False if not passed via CLI to ensure global availability
        SHORTS_MODE = SHORTS_MODE if 'SHORTS_MODE' in globals() else False

    # Apply the selected channel profile (branding, tag, intro clip, colours).
    if args.profile:
        applied = apply_channel_profile(args.profile)
        if not applied:
            print(f"[WARNING] Channel profile '{args.profile}' not found; using global settings.")
    else:
        print("[SYSTEM] No channel profile selected; using global settings.")
    
    # Track count internally instead of using mykota.dat
    internal_used_count = used_count_arg

    def get_current_count():
        return internal_used_count

    # File is now located in the same directory as this script (app_files)
    file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyword-asin.txt")
    
    if not os.path.exists(file_path):
        # Fallback to root for backward compatibility
        root_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "keyword-asin.txt")
        if os.path.exists(root_path):
            file_path = root_path
    
    if not os.path.exists(file_path):
        print(f"[ERROR] {file_path} not found!")
        return
        
    with open(file_path, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]

    for line in lines:
        parts = [p.strip() for p in line.split(",")]
        # Sanitize keyword for folder naming to avoid Windows invalid characters (like quotes)
        keyword_raw = parts[0].replace(" ", "_")
        keyword = re.sub(r'[\\/*?:"<>|]', "", keyword_raw)
        asins = parts[1:]
        
        # Check quota before processing
        current_count = get_current_count()
        print(f"[DEBUG] Quota Check: Current={current_count}, Limit={quota}")
        base_dir = os.path.join("files_created", keyword)
        
        # We always check quota here, even if folder exists, to ensure we don't exceed limit
        if quota != "unlimited":
            try:
                q_val = int(quota)
                if current_count >= q_val:
                    print(f"\n[QUOTA REACHED] Cannot create more than {q_val} videos. Skipping: {keyword}")
                    # Special signal for web app to terminate the stream early
                    print("__TERMINATE_NOW__")
                    break # Stop processing all remaining keywords
            except: pass

        print(f"\n--- Keyword: {keyword} ---")
        if not os.path.exists(base_dir): os.makedirs(base_dir)

        processed = []
        process_start = time.time()
        is_single = len([a for a in asins if a]) == 1
        # Increased max_workers to 10 for faster parallel processing of ASINs
        with ThreadPoolExecutor(max_workers=10) as ex:
            futures = [ex.submit(process_single_asin, a, keyword, base_dir, is_single_asin=is_single) for a in asins if a]
            for f in futures:
                res = f.result()
                if res: processed.append(res)

        # --- Drop products that ended up with no media --------------------
        # A product without images or video would render as a blank white
        # segment, so it is excluded from the video entirely.
        no_media = [p for p in processed if not p.get('video') and not p.get('images')]
        if no_media:
            print(f"[WARNING] Skipping {len(no_media)} product(s) with no media: "
                  f"{[p.get('asin') for p in no_media]}")
            processed = [p for p in processed if p.get('video') or p.get('images')]

        # --- Restore the original ASIN order ------------------------------
        # ThreadPoolExecutor returns results in COMPLETION order, not the order
        # the ASINs were submitted. That made "Number 1" point at whichever
        # product happened to finish first, so the rank voiceover and the
        # product shown on screen could belong to different items.
        asin_order = [a for a in asins if a]
        processed.sort(key=lambda p: asin_order.index(p['asin'])
                       if p.get('asin') in asin_order else 999)
        print(f"[SYSTEM] Product order restored to the ASIN list order: "
              f"{[p.get('asin') for p in processed]}")
        
        process_end = time.time()
        if processed:
            print(f"[SUCCESS] Processed {len(processed)} products (Scraping + AI + TTS) in {process_end - process_start:.2f}s")
        
        if not processed: continue

        human_kw = title_case(keyword.replace("_", " "))
        
        # --- YouTube Meta & Thumbnail Generation (Move it up to use the title) ---
        print("\n--- Generating YouTube Metadata ---")
        meta = None
        try:
            # Push the active channel profile's channel-level values into the
            # metadata module so the description, website link and related
            # videos match the selected channel.
            metadata_generator.apply_profile_overrides({
                'website_url': WEBSITE_URL,
                'channel_url': CHANNEL_URL,
                'youtube_api_key': YOUTUBE_API_KEY,
            })
            meta = metadata_generator.generate_youtube_metadata(human_kw, processed, partner_tag=PARTNER_TAG)
        except Exception as e:
            print(f"[ERROR] Failed to generate YouTube metadata: {e}")
            if is_single:
                meta = {'title': f"{human_kw}", 'description': '', 'tags': ''}
            else:
                best_prefix = " Best" if USE_BEST else ""
                year_suffix = f" {YEAR}" if USE_YEAR else ""
                meta = {'title': f"Top {len(processed)}{best_prefix} {human_kw}{year_suffix}", 'description': '', 'tags': ''}

        # Use the first part of the SEO title for the Intro Slide text
        display_title = meta['title'].split('|')[0].strip()
        
        # Intro / Outro content
        count = len(processed)
        is_single = len(processed) == 1
        if SHORTS_MODE:
            # Shorts: Use the full SEO title for intro to include important keywords
            intro_txt = f"{display_title}"
            # Outro: Explicit CTA to check description
            if is_single:
                outro_txt = f"Check the link in description to get {human_kw}!"
            else:
                outro_txt = f"Check the links in description for the best prices."
        else:
            if is_single:
                # Normal mode Single ASIN: only use the title in the intro voice-over
                intro_txt = f"{display_title}"
                # Normal mode Single ASIN: Use settings outro directly with keyword+Review addition
                base_outro = OUTRO_TEXT.replace("{keyword}", human_kw) if "{keyword}" in OUTRO_TEXT else OUTRO_TEXT
                outro_txt = base_outro.replace("Thanks for watching!", f"Thanks for watching {human_kw} Review!")
                if "Thanks for watching" in outro_txt and f"{human_kw} Review" not in outro_txt:
                    outro_txt = outro_txt.replace("Thanks for watching", f"Thanks for watching {human_kw} Review")
            else:
                intro_txt = f"{display_title}. {INTRO_TEXT}"
                outro_txt = OUTRO_TEXT.replace("Thanks for watching!", f"Thanks for watching {human_kw}!")
                if "{keyword}" in outro_txt:
                    outro_txt = outro_txt.replace("{keyword}", human_kw)
        
        intro_aud = os.path.join(base_dir, "intro.mp3")
        outro_aud = os.path.join(base_dir, "outro.mp3")
        
        # Parallel TTS Generation
        # Add voice ID if AI33Pro is selected
        if TTS_SERVICE == "ai33pro" and AI33PRO_API_KEY:
            tts_tasks = [(intro_txt, intro_aud, AI33PRO_VOICE_ID), (outro_txt, outro_aud, AI33PRO_VOICE_ID)]
        else:
            tts_tasks = [(intro_txt, intro_aud), (outro_txt, outro_aud)]
            
        # is_single = len(processed) == 1  <-- Removed as we moved it up
        for i in range(len(processed)):
            rank = i + 1
            if not is_single:
                rank_txt = f"Number {rank}"
                rank_path = os.path.join(base_dir, f"rank_{rank}.mp3")
                
                # FORCE AI33PRO for Rank segments if selected
                if TTS_SERVICE == "ai33pro" and AI33PRO_API_KEY:
                    print(f"[DEBUG] Forcing AI33PRO for Rank {rank}")
                    tts_tasks.append((rank_txt, rank_path, AI33PRO_VOICE_ID))
                else:
                    tts_tasks.append((rank_txt, rank_path))
            else:
                # Still create the file path but with empty text or skip logic
                # To prevent errors in timeline_segments, we will skip adding it to timeline later
                pass
        
        print(f"[SYSTEM] Generating {len(tts_tasks)} TTS files in parallel...")
        # Unpack tasks correctly (could be 2 or 3 elements)
        await asyncio.gather(*(generate_tts(*task) for task in tts_tasks))

        # Re-encode global TTS (intro/outro/rank) for consistency
        for _, path, *rest in tts_tasks:
            if path and os.path.exists(path):
                norm_p = path + "_norm.mp3"
                try:
                    run_ffmpeg(["ffmpeg", "-y", "-i", path, "-ar", "44100", "-ac", "2", "-ab", "128k", norm_p])
                    os.replace(norm_p, path)
                except: pass

        # Save all generated descriptions to a text file
        try:
            desc_file_path = os.path.join(base_dir, "all_descriptions.txt")
            with open(desc_file_path, "w", encoding="utf-8") as df:
                for p in processed:
                    df.write(f"Product Title: {p['title']}\n")
                    df.write(f"Description:\n{p.get('description', '')}\n")
                    df.write("-" * 50 + "\n\n")
            print(f"[SYSTEM] All descriptions saved to: {desc_file_path}")
        except Exception as e:
            print(f"[ERROR] Could not save all_descriptions.txt: {e}")

        # --- TTS RECOVERY PASS ---
        # Any segment that still failed (service hiccup) gets one more chance
        # before we build the timeline and render the video.
        try:
            await retry_pending_tts()
        except Exception as e:
            print(f"[TTS] Recovery pass error: {e}")

        # --- PRE-CALCULATE TIMELINE FOR BRANDING ---
        timeline_segments = []
        current_time_total = 0.0
        
        # Background check
        bg_asset = None
        if processed[0]['video'] and os.path.exists(processed[0]['video']):
            bg_asset = processed[0]['video']
        else:
            for p_fallback in processed:
                if p_fallback['video'] and os.path.exists(p_fallback['video']):
                    bg_asset = p_fallback['video']
                    break
        if not bg_asset and processed[0]['images']:
            bg_asset = processed[0]['images'][0]

        # 1. Intro
        i_dur = max(get_audio_duration(intro_aud) + 1.0, 2.2)
        timeline_segments.append({'type': 'intro', 'start': current_time_total, 'dur': i_dur, 'data': (display_title, intro_aud, bg_asset)})
        current_time_total += i_dur
        
        # 2. Intro Clip (Skip in Shorts Mode)
        # For Single ASIN Normal Mode: If Intro Clip exists, it plays after the Intro text slide.
        # We will keep this as is.
        if not SHORTS_MODE:
            # The clip name comes from the active channel profile, so each
            # channel can have its own intro video.
            intro_clip_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), INTRO_CLIP_FILE)
            if not os.path.exists(intro_clip_src):
                print(f"[WARNING] Intro clip not found: {INTRO_CLIP_FILE}; skipping intro clip.")
            if os.path.exists(intro_clip_src):
                intro_clip_dest = os.path.join(base_dir, "segment_0_clip.mp4")
                res_w, res_h = (720, 1280) if SHORTS_MODE else (1280, 720)
                normalize_cmd = [
                    "ffmpeg", "-y", "-i", intro_clip_src,
                    "-vf", f"scale={res_w}:{res_h}:force_original_aspect_ratio=decrease,pad={res_w}:{res_h}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1",
                    "-r", "25", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-af", "aresample=async=1",
                    "-fflags", "+genpts", "-avoid_negative_ts", "make_zero",
                    intro_clip_dest
                ]
                try:
                    run_ffmpeg(normalize_cmd)
                    c_dur = get_audio_duration(intro_clip_dest)
                    timeline_segments.append({'type': 'clip', 'start': current_time_total, 'dur': c_dur, 'path': intro_clip_dest})
                    current_time_total += c_dur
                except: pass
            
        # 3. Products
        is_single = len(processed) == 1
        for i in range(len(processed)-1, -1, -1):
            p = processed[i]
            rank = i + 1
            r_aud = os.path.join(base_dir, f"rank_{rank}.mp3")
            if not is_single and ENABLE_RANK_SLIDE:
                r_dur = max(get_audio_duration(r_aud) + 0.2, 1.0)
                timeline_segments.append({'type': 'rank', 'start': current_time_total, 'dur': r_dur, 'rank': rank, 'audio': r_aud, 'product': p})
                current_time_total += r_dur
            
            # FOR SINGLE ASIN NOR"INTRODUCTION" # Default for first partMODE (Handling sections on-the-fly)
            if not SHORTS_MODE and is_single:
                current_header = None
                for a_info in p['audio_segments']:
                    audio_path, text, is_header = a_info[0], a_info[1], a_info[2]
                    forced_label = a_info[3] if len(a_info) > 3 else None
                    
                    if is_header:
                        # Update the current section name (Key Features, etc.)
                        current_header = text
                        continue
                    
                    # Normal product review part
                    if audio_path and os.path.exists(audio_path):
                        label_to_show = forced_label if forced_label else current_header
                        # Add 1s buffer for cinematic transition
                        part_dur = get_audio_duration(audio_path) + 1.0
                        timeline_segments.append({
                            'type': 'product_part', 
                            'start': current_time_total, 
                            'dur': part_dur, 
                            'rank': rank, 
                            'product': p, 
                            'audio': audio_path,
                            'header': label_to_show # Pass the section label (forced or current)
                        })
                        current_time_total += part_dur
            else:
                # DEFAULT MULTI-ASIN / SHORTS
                # Re-integrate from p['audio_segments']
                valid_audios = [seg[0] for seg in p['audio_segments'] if seg[0] and os.path.exists(seg[0])]
                
                # If rank slide is disabled in multi-product mode, prepend rank voiceover directly with zero time gap
                if not is_single and not ENABLE_RANK_SLIDE and os.path.exists(r_aud):
                    audios_to_play = [r_aud] + valid_audios
                else:
                    audios_to_play = valid_audios
                
                p_dur = sum(get_audio_duration(a) for a in audios_to_play) or 5.0
                timeline_segments.append({'type': 'product', 'start': current_time_total, 'dur': p_dur, 'rank': rank, 'product': p, 'audios': audios_to_play})
                current_time_total += p_dur
            
        # 4. Outro
        display_outro_text = OUTRO_TEXT if OUTRO_TEXT else "Thanks for Watching!"
        # Adjusted duration for single ASIN to 4-5 seconds
        if is_single:
            o_dur = min(max(get_audio_duration(outro_aud) + 0.3, 4.0), 5.0)
        else:
            # Reduced extra time for outro to make it faster (from 1.0 to 0.4)
            o_dur = max(get_audio_duration(outro_aud) + 0.4, 1.8)
        timeline_segments.append({'type': 'outro', 'start': current_time_total, 'dur': o_dur, 'data': (display_outro_text, outro_aud, bg_asset)})
        current_time_total += o_dur
        
        # --- CALCULATE BRANDING FILTERS ---
        total_dur = current_time_total
        num_times = max(1, int(total_dur / 60))
        branding_font = escape_path(setup_font(bold=True))
        all_branding = []
        
        # Persistent Video Title for Shorts Mode at Top (y=0)
        # Removed for single ASIN mode
        if SHORTS_MODE and not is_single:
            all_branding.append({
                'start': 1.5, # Start after intro starts
                'end': total_dur - 1.5, # End before outro ends
                'text': sanitize_text(display_title).upper(), 
                'type': 'sticky_title'
            })

        for i in range(num_times):
            pct = (i + 0.5) / num_times
            start_t = max(2.0, total_dur * pct - 6) 
            if start_t + 12 > total_dur: start_t = total_dur - 13
            all_branding.append({'start': start_t, 'end': start_t + 5.0, 'text': LOGO_TEXT.upper(), 'type': 'logo'})
            all_branding.append({'start': start_t + 5.5, 'end': start_t + 10.5, 'text': 'SUBSCRIBE', 'type': 'sub'})

        def get_branding_for_seg(s_start, s_dur):
            filters = []
            for b in all_branding:
                if b['start'] < s_start + s_dur and b['end'] > s_start:
                    r_s = max(0.0, b['start'] - s_start)
                    r_e = min(s_dur, b['end'] - s_start)
                    if r_e - r_s < 0.5: continue
                    
                    if b['type'] == 'sticky_title':
                        # Sticky title at top:15 (Increased from 4px to 15px for better visibility)
                        # Reduced font size from 32 to 24-28 to prevent overflow on long keywords
                        b_fsize = 28 if len(b['text']) < 40 else 24
                        filters.append(
                            f"drawtext=fontfile='{branding_font}':text='{b['text']}':fontcolor=white:fontsize={b_fsize}:"
                            f"box=1:boxcolor=black@0.6:boxborderw=15:x=(w-text_w)/2:y=15:enable='between(t,{r_s},{r_e})'"
                        )
                    else:
                        x_expr = f"if(lt(t,{r_s+0.5}),W-(t-{r_s})*(tw+60)*2,if(lt(t,{r_e-0.5}),W-tw-60,(W-tw-60)+(t-({r_e-0.5}))*(tw+60)*2))"
                        col = COLOR_LOGO_TEXT if b['type'] == 'logo' else 'white'
                        bg_col = f"{COLOR_LOGO_BG}@{VAL_LOGO_BG_OPACITY}" if b['type'] == 'logo' else 'red@0.8'
                        filters.append(f"drawtext=fontfile='{branding_font}':text='{b['text']}':fontcolor={col}:fontsize=40:box=1:boxcolor={bg_col}:boxborderw=10:x='{x_expr}':y=100:enable='between(t,{r_s},{r_e})'")
            return filters

        # --- RENDER SEGMENTS IN PARALLEL ---
        print(f"[SYSTEM] Rendering {len(timeline_segments)} segments in parallel...")
        segment_files = [None] * len(timeline_segments)
        render_start = time.time()
        
        def render_task(idx, seg):
            try:
                b_filters = get_branding_for_seg(seg['start'], seg['dur'])
                if seg['type'] == 'intro':
                    return create_text_slide_ffmpeg(seg['data'][0], seg['data'][1], os.path.join(base_dir, "segment_0_intro.mp4"), bg_path=seg['data'][2], is_intro=True, branding_filters=b_filters)
                elif seg['type'] == 'clip':
                    if b_filters:
                        branded_clip = seg['path'].replace(".mp4", "_branded.mp4")
                        run_ffmpeg(["ffmpeg", "-y", "-i", seg['path'], "-vf", ",".join(b_filters), "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "copy", "-pix_fmt", "yuv420p", branded_clip])
                        return branded_clip
                    return seg['path']
                elif seg['type'] == 'rank':
                    p = seg['product']
                    r_bg = p['video'] if p['video'] and os.path.exists(p['video']) else (p['images'][0] if p['images'] else None)
                    return create_text_slide_ffmpeg(str(seg['rank']), seg['audio'], os.path.join(base_dir, f"segment_{seg['rank']}_rank.mp4"), bg_path=r_bg, is_rank=True, branding_filters=b_filters)
                elif seg['type'] == 'product':
                    p = seg['product']
                    seg_rank = seg.get('rank') if (not ENABLE_RANK_SLIDE and ENABLE_RANK_BADGE and not is_single) else None
                    return create_product_segment_ffmpeg(p['video'], p['images'], seg['audios'], p['title'], os.path.join(base_dir, f"segment_{seg['rank']}_product.mp4"), branding_filters=b_filters, rank=seg_rank)
                elif seg['type'] == 'header_slide':
                    # Full slide for headers (silent)
                    h_path = os.path.join(base_dir, f"header_{idx}.mp4")
                    return create_header_slide_ffmpeg(seg['text'], seg['bg'], seg['dur'], h_path, branding_filters=b_filters)
                elif seg['type'] == 'product_part':
                    p = seg['product']
                    # Render a specific part of the product review with current section header
                    # Pass the 'header' from the segment data
                    seg_rank = seg.get('rank') if (not ENABLE_RANK_SLIDE and ENABLE_RANK_BADGE and not is_single) else None
                    return create_product_segment_ffmpeg(p['video'], p['images'], [seg['audio']], p['title'], os.path.join(base_dir, f"segment_{seg['rank']}_part_{idx}.mp4"), branding_filters=b_filters, header_text=seg.get('header'), rank=seg_rank)
                elif seg['type'] == 'outro':
                    return create_text_slide_ffmpeg(seg['data'][0], seg['data'][1], os.path.join(base_dir, "segment_final_outro.mp4"), bg_path=seg['data'][2], branding_filters=b_filters)
            except Exception as e:
                print(f"[ERROR] Task {idx} failed: {e}")
                return None

        with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() // 2 if os.cpu_count() else 2)) as executor:
            idx_map = {executor.submit(render_task, i, seg): i for i, seg in enumerate(timeline_segments)}
            for future in idx_map:
                segment_files[idx_map[future]] = future.result()
        
        render_end = time.time()
        print(f"[SUCCESS] Parallel rendering completed in {render_end - render_start:.2f}s")
                
        segment_files = [s for s in segment_files if s]
        timestamps = []
        for seg in timeline_segments:
            if seg['type'] == 'intro':
                timestamps.append(f"{format_timestamp(seg['start'])} Intro")
            elif seg['type'] == 'rank':
                timestamps.append(f"{format_timestamp(seg['start'])} - {seg['rank']} {seg['product']['title']}")
            elif seg['type'] == 'product':
                # Single-ASIN / product segments also deserve a chapter so the
                # product name appears in the description.
                p_title = (seg.get('product') or {}).get('title') or ''
                if p_title:
                    timestamps.append(f"{format_timestamp(seg['start'])} {p_title}")
            elif seg['type'] == 'outro':
                timestamps.append(f"{format_timestamp(seg['start'])} Outro")

        # Final Concatenation
        final_list_txt = os.path.join(base_dir, "final_files.txt")
        # Use filter_complex for smooth transitions if it's Single ASIN Normal mode
        if not SHORTS_MODE and is_single:
            print("Applying smooth xfade transitions for Single ASIN Normal mode...")
            # We'll use a filter_complex concat for smooth transitions
            inputs = []
            filter_parts = []
            current_chain = "[v0][a0]"
            trans_dur = 1.0
            
            # Prepare inputs
            for i, s in enumerate(segment_files):
                inputs.extend(["-i", s])
            
            # Chain with xfade
            # Segment 0 is intro
            running_t = timeline_segments[0]['dur']
            for i in range(1, len(segment_files)):
                # Random transition from the list
                t_type = random.choice(ACTIVE_TRANSITIONS)
                offset = running_t - trans_dur
                
                v_out = f"[v_tr{i}]"
                a_out = f"[a_tr{i}]"
                
                filter_parts.append(
                    f"{current_chain}[{i}:v][{i}:a] "
                    f"xfade=transition={t_type}:duration={trans_dur}:offset={offset:.3f}, "
                    f"acrossfade=d={trans_dur}:c1=tri:c2=tri {v_out}{a_out}"
                )
                current_chain = f"{v_out}{a_out}"
                running_t = running_t + timeline_segments[i]['dur'] - trans_dur
            
            final_ovl = current_chain
            final_output = os.path.join(base_dir, "video_branded.mp4")
            
            cmd = ["ffmpeg", "-y"] + inputs + [
                "-filter_complex", "".join(filter_parts)[:-1].strip(), # Remove last space
                "-map", v_out, "-map", a_out,
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2",
                final_output
            ]
            # Since the filter string can be huge, we'll try to stick to the list method if possible
            # or use a complex concat. Let's stick with the simple list for now but add xfade logic 
            # to the SEGMENTS instead if this is too complex.
            # RETHINK: Simple concat is better for speed. Let's just use the list for now.
            
            with open(final_list_txt, "w", encoding='utf-8') as f:
                for s in segment_files:
                    clean_path = os.path.abspath(s).replace("\\", "/").replace("'", "'\\''")
                    f.write(f"file '{clean_path}'\n")

            final_output = os.path.join(base_dir, "video_branded.mp4")
            run_ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", os.path.normpath(final_list_txt), "-c", "copy", final_output])
        else:
            with open(final_list_txt, "w", encoding='utf-8') as f:
                for s in segment_files:
                    clean_path = os.path.abspath(s).replace("\\", "/").replace("'", "'\\''")
                    f.write(f"file '{clean_path}'\n")

            final_output = os.path.join(base_dir, "video_branded.mp4")
            print(f"Concatenating segments...")
            run_ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", os.path.normpath(final_list_txt), "-c", "copy", final_output])
        
        # --- Background Music Check ---
        music_path = os.path.join(os.path.dirname(__file__), "background_music.mp3") 
        if os.path.exists(music_path):
            print("Adding background music...")
            final_with_music = os.path.join(base_dir, f"{keyword}.mp4")
            filter_complex_audio = "[1:a]volume=0.1[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[a]"
            
            cmd = [
                "ffmpeg", "-y", 
                "-i", final_output,
                "-stream_loop", "-1", "-i", music_path,
                "-filter_complex", filter_complex_audio,
                "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac",
                final_with_music
            ]
            try:
                run_ffmpeg(cmd)
                print(f"Background music added. Final video: {final_with_music}")
                if os.path.exists(final_output): os.remove(final_output)
            except Exception as e:
                print(f"Error adding music: {e}")
        else:
            # If no music, rename the final_output to the final name
            clean_final = os.path.join(base_dir, f"{keyword}.mp4")
            if os.path.exists(clean_final): os.remove(clean_final)
            os.rename(final_output, clean_final)
            print(f"Done! Video saved to: {clean_final}")

        # --- Saving YouTube Meta & Thumbnail (Data was generated earlier) ---
        print("\n--- Saving YouTube Metadata & Thumbnail ---")
        try:
            # Add Timestamps to description
            if timestamps:
                # Rewrite chapters so they carry the keyword and product names —
                # keyword-rich chapters surface as separate YouTube search results.
                try:
                    chapters = metadata_generator._build_chapters(human_kw, processed, timestamps)
                except Exception as ch_err:
                    print(f"[WARNING] Chapter optimisation skipped: {ch_err}")
                    chapters = timestamps
                ts_text = "Chapters:\n" + "\n".join(chapters)
                # Replace [TIMESTAMPS_HERE] if present
                if "[TIMESTAMPS_HERE]" in meta['description']:
                    meta['description'] = meta['description'].replace("[TIMESTAMPS_HERE]", ts_text)
                else:
                    # Place after product links section as fallback
                    desc = meta['description']
                    last_link_idx = desc.rfind("amazon.com/dp/")
                    if last_link_idx != -1:
                        # Find end of that line
                        eol = desc.find("\n", last_link_idx)
                        if eol == -1: eol = len(desc)
                        meta['description'] = desc[:eol] + "\n\n" + ts_text + desc[eol:]
                    else:
                        # Fallback to beginning if no links found
                        meta['description'] = f"{ts_text}\n\n{meta['description']}"

            # 1. Save metadata as JSON for the web app and text files for manual use
            # Record which channel profile produced this video so the upload page
            # can filter by channel and refuse to publish to the wrong account.
            if ACTIVE_PROFILE:
                prof = get_channel_profile(ACTIVE_PROFILE) or {}
                meta['channel_profile'] = ACTIVE_PROFILE
                meta['channel_name'] = prof.get('name') or ACTIVE_PROFILE
                if prof.get('channel_index') is not None:
                    meta['channel_index'] = prof.get('channel_index')
                print(f"[PROFILE] Tagged metadata with channel profile '{ACTIVE_PROFILE}'")
            else:
                meta['channel_profile'] = ''
                meta['channel_name'] = ''

            with open(os.path.join(base_dir, "metadata.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=4, ensure_ascii=False)

            with open(os.path.join(base_dir, "yt_title.txt"), "w", encoding="utf-8") as f:
                f.write(meta['title'])
            with open(os.path.join(base_dir, "yt_description.txt"), "w", encoding="utf-8") as f:
                f.write(meta['description'])
            with open(os.path.join(base_dir, "yt_tags.txt"), "w", encoding="utf-8") as f:
                f.write(meta['tags'])
            
            # 2. Thumbnail
            # Landscape keeps the original Avatar Canvas design untouched.
            # Shorts gets its own 9:16 generator and its own filename so the
            # two modes never overwrite or influence each other.
            # Use any product that actually has images: a single failed scrape
            # should not prevent the thumbnail from being created.
            thumb_source_imgs = [p['images'][0] for p in processed if p.get('images')]
            if thumb_source_imgs:
                if SHORTS_MODE:
                    _generate_shorts_thumbnail_assets(
                        base_dir=base_dir,
                        keyword=keyword,
                        human_kw=human_kw,
                        meta=meta,
                        thumb_source_imgs=thumb_source_imgs,
                    )
                else:
                    _generate_landscape_thumbnail_asset(
                        base_dir=base_dir,
                        keyword=keyword,
                        human_kw=human_kw,
                        meta=meta,
                        thumb_source_imgs=thumb_source_imgs,
                    )

            # 3. Apply SEO Metadata to Video
            final_video_path = os.path.join(base_dir, f"{keyword}.mp4")
            if os.path.exists(final_video_path):
                apply_seo_metadata(final_video_path, human_kw, meta['tags'], meta['title'])
            
            print(f"[SUCCESS] YouTube Assets saved in: {base_dir}")
        except Exception as e:
            print(f"[ERROR] Failed to save YouTube assets: {e}")

        # --- Cleanup System ---
        print("Cleaning up temporary segments...")
        # 1. Delete segment files
        for s in segment_files:
            if s and os.path.exists(s):
                try: os.remove(s)
                except: pass
        
        # 2. Delete other temp files
        temp_files = [final_list_txt, intro_aud, outro_aud, "arial.ttf"]
        # Add rank audios and product specific audios
        for p in processed:
            if 'audio_segments' in p:
                for a_info in p['audio_segments']:
                    # Handle varying numbers of elements in the tuple
                    a_path = a_info[0]
                    if a_path: temp_files.append(a_path)
            elif 'audio' in p:
                temp_files.extend(p['audio'])
            
            rank_file = os.path.join(base_dir, f"rank_{processed.index(p)+1}.mp3")
            if rank_file not in temp_files: temp_files.append(rank_file)
            
        for f in temp_files:
            if f and os.path.exists(f):
                try: os.remove(f)
                except: pass
        
        # 3. Remove .mp4_audio.mp3 and _audiolist.txt files
        for f in glob.glob(os.path.join(base_dir, "*_audio.mp3")): os.remove(f)
        for f in glob.glob(os.path.join(base_dir, "*_audiolist.txt")): os.remove(f)
        
        print("Cleanup complete!")
        
        # --- Internal Quota Increment ---
        internal_used_count += 1
        print(f"[SUCCESS] Video creation process finished for: {keyword}")

if __name__ == "__main__":
    asyncio.run(main_pipeline())


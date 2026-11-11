"""Verifies the channel profile system (Phases 1 + 2)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "app_files"))
import amazon_video_maker as avm
import metadata_generator as mg

results = []


def check(label, cond, detail=""):
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {label}" + (f"  [{detail}]" if detail else ""))


# --- 1. Profiles loaded from settings ---
check("profiles loaded", len(avm.CHANNEL_PROFILES) >= 2, len(avm.CHANNEL_PROFILES))
check("smart_picks exists", avm.get_channel_profile('smart_picks') is not None)
check("neat_habitat exists", avm.get_channel_profile('neat_habitat') is not None)
check("lookup is case-insensitive", avm.get_channel_profile('NEAT_HABITAT') is not None)
check("unknown id returns None", avm.get_channel_profile('nope') is None)

# --- 2. Applying a profile overrides branding ---
avm.apply_channel_profile('smart_picks')
sp_tag = avm.PARTNER_TAG
sp_logo = avm.LOGO_TEXT
sp_clip = avm.INTRO_CLIP_FILE
sp_url = avm.CHANNEL_URL
sp_blue = avm.COLOR_BLUEBAR

check("smart_picks tag applied", sp_tag == 'smartpicks36-20', sp_tag)
check("smart_picks logo applied", sp_logo == 'Smart Picks', sp_logo)
check("smart_picks intro clip applied", sp_clip == 'intro_clip.mp4', sp_clip)
check("smart_picks channel url applied", 'SmartPicks36' in sp_url, sp_url)

avm.apply_channel_profile('neat_habitat')
check("neat_habitat logo applied", avm.LOGO_TEXT == 'Neat Habitat', avm.LOGO_TEXT)
check("neat_habitat intro clip applied",
      avm.INTRO_CLIP_FILE == 'neat_habitat_intro.mp4', avm.INTRO_CLIP_FILE)
check("neat_habitat keeps tag when empty", avm.PARTNER_TAG == sp_tag, avm.PARTNER_TAG)

# --- 3. Switching back restores the first profile ---
avm.apply_channel_profile('smart_picks')
check("switch back restores logo", avm.LOGO_TEXT == sp_logo, avm.LOGO_TEXT)
check("switch back restores clip", avm.INTRO_CLIP_FILE == sp_clip, avm.INTRO_CLIP_FILE)

# --- 4. Unknown profile is a safe no-op ---
before = (avm.PARTNER_TAG, avm.LOGO_TEXT, avm.INTRO_CLIP_FILE)
r = avm.apply_channel_profile('does_not_exist')
after = (avm.PARTNER_TAG, avm.LOGO_TEXT, avm.INTRO_CLIP_FILE)
check("unknown profile returns None", r is None)
check("unknown profile changes nothing", before == after, f"{before} vs {after}")

# --- 5. Style overrides reach the render variables ---
prof = avm.get_channel_profile('smart_picks')
style = prof.get('style') or {}
if 'bluebar_color' in style:
    check("bluebar from profile", avm.COLOR_BLUEBAR == style['bluebar_color'],
          f"{avm.COLOR_BLUEBAR} vs {style['bluebar_color']}")
if 'intro_title_color' in style:
    check("intro title color from profile", avm.COLOR_INTRO_TITLE == style['intro_title_color'],
          f"{avm.COLOR_INTRO_TITLE} vs {style['intro_title_color']}")
if 'intro_font' in style:
    check("intro font from profile", avm.INTRO_FONT == style['intro_font'],
          f"{avm.INTRO_FONT} vs {style['intro_font']}")

# --- 6. Metadata module receives profile overrides ---
mg.load_settings()
mg.apply_profile_overrides({
    'website_url': 'https://neat-habitat.test/',
    'channel_url': 'https://www.youtube.com/@NeatHabitat',
    'youtube_api_key': 'TESTKEY',
})
check("metadata website override", mg.WEBSITE_URL == 'https://neat-habitat.test/', mg.WEBSITE_URL)
check("metadata channel override", 'NeatHabitat' in mg.CHANNEL_URL, mg.CHANNEL_URL)
check("metadata api key override", mg.YOUTUBE_API_KEY == 'TESTKEY', mg.YOUTUBE_API_KEY)

# Empty values must not wipe existing settings.
mg.apply_profile_overrides({'website_url': '', 'channel_url': '', 'youtube_api_key': ''})
check("empty website override applied", mg.WEBSITE_URL == '', mg.WEBSITE_URL)
check("empty channel override ignored", 'NeatHabitat' in mg.CHANNEL_URL, mg.CHANNEL_URL)

# --- 7. Intro clip file actually exists ---
for pid in ('smart_picks', 'neat_habitat'):
    p = avm.get_channel_profile(pid)
    clip = p.get('intro_clip')
    if clip:
        path = os.path.join(os.getcwd(), 'app_files', clip)
        check(f"{pid} intro clip exists on disk", os.path.exists(path), clip)

# --- 8. Web API ---
sys.path.insert(0, os.path.join(os.getcwd(), 'web_app'))
import app as webapp
client = webapp.app.test_client()
resp = client.get('/channel_profiles')
data = resp.get_json()
check("GET /channel_profiles ok", resp.status_code == 200)
check("API returns profiles", len(data.get('profiles', [])) >= 2, len(data.get('profiles', [])))
check("API returns active_profile", 'active_profile' in data)

print()
print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)

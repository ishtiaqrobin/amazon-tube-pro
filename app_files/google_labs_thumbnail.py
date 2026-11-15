import os
import re
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


# ---------------------------------------------------------------------------
# Thumbnail text building
# ---------------------------------------------------------------------------
# The AI generator used to receive the full YouTube title, which is 40-50
# characters long. The prompt forces the text into exactly 3 lines at one
# uniform font size, so long titles shrink the type until it is unreadable on
# mobile. These helpers build a short, punchy thumbnail text instead.
#
# Three modes are supported (selectable in Settings):
#   keyword  -> just the product keyword, e.g. "TEA CUP SET"
#   title    -> the legacy behaviour (full YouTube title)
#   hybrid   -> keyword on top, a short hook line underneath
#
# The number of lines adapts to the text length so short keywords stay on one
# line instead of being split into "TEA / CUP / SET".

THUMB_TEXT_MODES = ("keyword", "title", "hybrid")

# Words that carry no search value on a thumbnail.
_STOPWORDS = {
    "a", "an", "the", "for", "and", "or", "of", "to", "in", "on", "with",
    "best", "top", "review", "reviews", "buy", "guide", "vs", "you", "your",
    "dont", "don't", "doesnt", "doesn't", "until", "these", "this", "that",
    "see", "worth", "money", "actually", "work", "works", "compared",
    "tested", "ranked", "picks", "pick", "new", "get", "make", "makes",
}


def _load_thumb_settings():
    """Reads the thumbnail-related keys from web_app/settings.json."""
    defaults = {
        "thumb_text_mode": "keyword",
        "thumb_use_top": True,
        "thumb_use_year": True,
        "year": "2026",
    }
    try:
        import json
        settings_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "web_app", "settings.json",
        )
        if os.path.exists(settings_path):
            with open(settings_path, "r", encoding="utf-8") as f:
                s = json.load(f)
            defaults["thumb_text_mode"] = s.get("thumb_text_mode", defaults["thumb_text_mode"])
            defaults["thumb_use_top"] = s.get("thumb_use_top", defaults["thumb_use_top"])
            defaults["thumb_use_year"] = s.get("thumb_use_year", defaults["thumb_use_year"])
            defaults["year"] = str(s.get("year", defaults["year"]))
    except Exception:
        pass
    return defaults


def _clean_keyword(keyword):
    """Normalises a keyword: underscores to spaces, collapse whitespace."""
    if not keyword:
        return ""
    text = str(keyword).replace("_", " ").replace("-", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---------------------------------------------------------------------------
# Product brightness analysis
# ---------------------------------------------------------------------------
# A light product on a light background disappears; a dark product on a dark
# background does the same. The background is therefore chosen to CONTRAST
# with the product, and the text colour follows the background.

def analyze_product_brightness(image_paths):
    """Estimates how bright the product is, from its own photos.

    Returns a dict:
        ``mean``      - average luminance 0-255 of the product pixels
        ``tone``      - "light" | "medium" | "dark"
        ``saturation``- average colourfulness 0-1
        ``background``- recommended background tone ("light" | "dark" | "medium")
        ``text``      - recommended text treatment ("dark_text" | "light_text")

    The product is isolated by ignoring near-white pixels (typical studio
    backdrops) so a white-background product photo does not read as "light".
    """
    result = {
        "mean": 128.0,
        "tone": "medium",
        "saturation": 0.3,
        "background": "medium",
        "text": "light_text",
    }

    try:
        from PIL import Image, ImageStat
    except ImportError:
        return result

    samples = []
    for path in (image_paths or [])[:3]:
        try:
            if not path or not os.path.exists(path):
                continue
            with Image.open(path) as im:
                im = im.convert("RGB")
                # Downscale for speed; the average is unaffected.
                im.thumbnail((256, 256))

                gray = im.convert("L")
                pixels = list(gray.getdata())
                if not pixels:
                    continue

                # Ignore near-white studio backdrop pixels so a product shot
                # on a white background is not judged "light".
                product_pixels = [p for p in pixels if p < 240]
                if len(product_pixels) < len(pixels) * 0.05:
                    product_pixels = pixels

                mean = sum(product_pixels) / float(len(product_pixels))

                # Colourfulness: mean of (max-min) per pixel, normalised.
                hsv = im.convert("HSV")
                sat_stat = ImageStat.Stat(hsv.split()[1])
                saturation = sat_stat.mean[0] / 255.0

                samples.append((mean, saturation))
        except Exception:
            continue

    if not samples:
        return result

    mean = sum(s[0] for s in samples) / len(samples)
    saturation = sum(s[1] for s in samples) / len(samples)

    if mean >= 165:
        tone = "light"
        background = "dark"        # light product -> darker backdrop
        text = "light_text"
    elif mean <= 95:
        tone = "dark"
        background = "light"       # dark product -> light backdrop
        text = "dark_text"
    else:
        tone = "medium"
        # Mid-tone products read best on a soft, slightly deeper background.
        background = "medium"
        text = "light_text"

    result.update({
        "mean": round(mean, 1),
        "tone": tone,
        "saturation": round(saturation, 3),
        "background": background,
        "text": text,
    })
    return result


def build_background_instruction(analysis):
    """Turns a brightness analysis into concrete prompt instructions."""
    bg = analysis.get("background", "medium")
    tone = analysis.get("tone", "medium")
    text = analysis.get("text", "light_text")

    if bg == "dark":
        bg_block = (
            "BACKGROUND — DARKER, RICHER TONE (the product is LIGHT coloured):\n"
            "• The product is light/bright, so the background MUST be a deeper, richer tone "
            "so the product stands out clearly.\n"
            "• Use a warm dark wood, deep charcoal, rich navy, dark stone or a softly "
            "shadowed interior — still a REAL room, not a black void.\n"
            "• Target background luminance around 25–40% (clearly darker than the product).\n"
            "• Keep the scene believable: real surfaces, real depth, soft natural shadows.\n"
            "• Do NOT use a pure black background, and do NOT use a bright white background."
        )
        text_block = (
            "TEXT COLOUR (background is darker):\n"
            "• Use clean WHITE for the main words and a warm accent (golden yellow #FFC107 "
            "or warm orange #FF6B35) for the KEY word.\n"
            "• Add a thin dark outline and a soft shadow so the text separates from the scene."
        )
    elif bg == "light":
        bg_block = (
            "BACKGROUND — LIGHT, AIRY TONE (the product is DARK coloured):\n"
            "• The product is dark, so the background MUST be light and airy so the product "
            "stands out clearly.\n"
            "• Use soft white, warm cream, pale marble, light oak or a bright sunlit interior.\n"
            "• Target background luminance around 70–85% (clearly lighter than the product).\n"
            "• Keep the scene believable: real surfaces, real depth, soft natural shadows.\n"
            "• Do NOT use a dark or moody background."
        )
        text_block = (
            "TEXT COLOUR (background is light):\n"
            "• Use a DEEP, rich colour for the main words (near-black #1A1A1A or deep navy "
            "#12263A) and a warm accent (golden yellow #FFC107 or warm orange #FF6B35) "
            "for the KEY word.\n"
            "• Add a thin light outline and a soft shadow so the text separates from the scene."
        )
    else:
        bg_block = (
            "BACKGROUND — MEDIUM, BALANCED TONE (the product is mid-toned):\n"
            "• Use a soft, slightly deeper background so the mid-toned product still separates.\n"
            "• Warm wood, muted sage, soft taupe, brushed concrete or a gently shadowed interior.\n"
            "• Target background luminance around 40–55%.\n"
            "• Keep the scene believable: real surfaces, real depth, soft natural shadows.\n"
            "• Avoid both pure white and pure black backgrounds."
        )
        text_block = (
            "TEXT COLOUR (background is mid-toned):\n"
            "• Use clean WHITE for the main words and a warm accent (golden yellow #FFC107 "
            "or warm orange #FF6B35) for the KEY word.\n"
            "• Add a thin dark outline and a soft shadow so the text separates from the scene."
        )

    return bg_block, text_block


def _strip_noise(text):
    """Removes years, pipes and dangling punctuation from a title fragment."""
    if not text:
        return ""
    text = text.split("|")[0]
    text = re.sub(r"\b20\d{2}\b|\b203\d\b", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^[-:,\s]+|[-:,\s]+$", "", text).strip()
    return text


def _split_into_lines(text, max_lines=3):
    """Splits text into at most ``max_lines`` balanced lines on word boundaries."""
    words = text.split()
    if not words:
        return []
    if len(words) <= max_lines:
        return words

    # Greedy balance: aim for an even character count per line.
    total = sum(len(w) for w in words) + len(words) - 1
    target = total / max_lines
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        remaining_lines = max_lines - len(lines)
        remaining_words = len(words) - sum(len(l.split()) for l in lines)
        if current and len(candidate) > target and remaining_lines > 1 and remaining_words >= remaining_lines:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines[:max_lines]


def _line_count_for(text):
    """Picks 1, 2 or 3 lines based on how long the text is."""
    length = len(text)
    if length <= 14:
        return 1
    if length <= 30:
        return 2
    return 3


def build_thumbnail_text(keyword, title_text="", mode=None, settings=None):
    """Builds the text that will be rendered on the thumbnail.

    Returns a dict with:
        ``text``   - the full string handed to the AI prompt
        ``lines``  - list of lines (1-3) the prompt should use
        ``mode``   - the mode that produced it
    """
    cfg = settings or _load_thumb_settings()
    mode = (mode or cfg.get("thumb_text_mode") or "keyword").strip().lower()
    if mode not in THUMB_TEXT_MODES:
        mode = "keyword"

    clean_kw = _clean_keyword(keyword)
    clean_title = _strip_noise(title_text)

    if mode == "title":
        text = clean_title or clean_kw
    elif mode == "hybrid":
        # Keyword on top, short hook underneath. The hook must add information
        # the keyword does not already carry, otherwise it just repeats it.
        hook = ""
        if clean_title:
            m = re.search(r"\b(\d+)\s+(?:best|top)\b", clean_title, re.IGNORECASE)
            if m:
                hook = f"{m.group(1)} BEST PICKS"
            else:
                # Drop words that already appear in the keyword, plus filler.
                kw_words = {w.lower() for w in clean_kw.split()}
                words = [
                    re.sub(r"[^A-Za-z0-9']", "", w)
                    for w in clean_title.split()
                    if w.lower() not in _STOPWORDS and w.lower() not in kw_words
                ]
                words = [w for w in words if w]
                if words:
                    hook = " ".join(words[:3]).upper()
        # Only keep the hook when it is genuinely different from the keyword
        # and carries enough information to be worth a second line.
        if hook:
            hook_clean = hook.strip().upper()
            if hook_clean == clean_kw.upper() or len(hook_clean) < 6:
                hook = ""
        text = f"{clean_kw}\n{hook}".strip() if hook else clean_kw
    else:  # keyword
        text = clean_kw

    if not text:
        text = "BEST PRODUCT"

    # Optional "TOP N" prefix for the keyword modes.
    if mode in ("keyword", "hybrid") and cfg.get("thumb_use_top"):
        if not re.match(r"^\s*top\s*\d+", text, re.IGNORECASE):
            text = f"TOP {text}"

    text = text.upper()

    # Line count: hybrid already has an explicit break.
    if "\n" in text:
        lines = [l.strip() for l in text.split("\n") if l.strip()]
    else:
        lines = _split_into_lines(text, _line_count_for(text))

    return {"text": text, "lines": lines, "mode": mode}


def extract_title_for_prompt(title_text):
    """
    Extracts title before vertical slash '|' and formats according to thumbnail settings (use_top and use_year).
    """
    if not title_text:
        return ""
    try:
        import thumbnail_generator
        settings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web_app', 'settings.json')
        use_top = True
        use_year = True
        year = "2026"
        if os.path.exists(settings_path):
            import json
            with open(settings_path, 'r', encoding='utf-8') as f:
                s = json.load(f)
                use_top = s.get('thumb_use_top', True)
                use_year = s.get('thumb_use_year', True)
                year = str(s.get('year', '2026'))
        return thumbnail_generator.format_thumbnail_title(title_text, use_top=use_top, use_year=use_year, year=year)
    except Exception:
        title_part = title_text.split('|')[0].strip()
        return title_part

async def _focus_prompt(page, prompt_el):
    """Focuses the prompt editor without being blocked by overlays.

    A plain ``click()`` fails when any overlay (settings popup, tooltip, toast)
    sits on top of the editor — Playwright reports "subtree intercepts pointer
    events" and retries until it times out. This tries progressively more
    forceful approaches and always ends with the element focused.
    """
    # 1. Normal click with a short timeout.
    try:
        await prompt_el.click(timeout=4000)
        return True
    except Exception:
        pass

    # 2. Force the click, bypassing the actionability checks.
    try:
        await prompt_el.click(force=True, timeout=4000)
        print("[GOOGLE LABS THUMB] Prompt focused with a forced click.")
        return True
    except Exception:
        pass

    # 3. Focus directly through the DOM — immune to overlays.
    try:
        await prompt_el.evaluate("el => el.focus()")
        print("[GOOGLE LABS THUMB] Prompt focused via DOM focus().")
        return True
    except Exception:
        pass

    # 4. Last resort: click the editor's bounding box centre with the mouse.
    try:
        box = await prompt_el.bounding_box()
        if box:
            await page.mouse.click(box["x"] + box["width"] / 2,
                                   box["y"] + box["height"] / 2)
            print("[GOOGLE LABS THUMB] Prompt focused via mouse coordinates.")
            return True
    except Exception:
        pass

    print("[GOOGLE LABS THUMB] WARNING: could not focus the prompt editor.")
    return False


async def _close_flow_settings(page):
    """Closes the Flow settings popup so it stops covering the prompt box.

    The popup is an overlay: while it is open, clicks on the prompt editor are
    intercepted ("subtree intercepts pointer events") and the prompt is never
    typed. Escape closes it; clicking an empty area is the fallback.
    """
    try:
        # Only bother when the popup is actually open.
        popup_open = await page.locator(
            'mat-button-toggle:has-text("crop_9_16")'
        ).first.is_visible(timeout=400)
    except Exception:
        popup_open = False

    if not popup_open:
        return True

    # Escape is the cleanest way to dismiss an Angular Material overlay.
    try:
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(500)
        if not await page.locator('mat-button-toggle:has-text("crop_9_16")').first.is_visible(timeout=400):
            print("[GOOGLE LABS THUMB] Settings popup closed (Escape).")
            return True
    except Exception:
        pass

    # Fallback: click a neutral area far from the popup and the prompt box.
    try:
        await page.mouse.click(20, 20)
        await page.wait_for_timeout(500)
        if not await page.locator('mat-button-toggle:has-text("crop_9_16")').first.is_visible(timeout=400):
            print("[GOOGLE LABS THUMB] Settings popup closed (outside click).")
            return True
    except Exception:
        pass

    print("[GOOGLE LABS THUMB] WARNING: settings popup may still be open.")
    return False


async def _open_flow_settings(page):
    """Opens the Flow settings popup that holds the ratio and count toggles.

    The aspect-ratio and image-count controls live in a popup that only appears
    after clicking the model chip (e.g. "Nano Banana 2.1  x2") next to the
    prompt box. Returns True when the popup looks open.
    """
    # Already open?
    try:
        if await page.locator('mat-button-toggle:has-text("crop_9_16")').first.is_visible(timeout=600):
            return True
    except Exception:
        pass

    chip_selectors = [
        'button:has-text("Nano Banana")',
        'button:has-text("Imagen")',
        'button:has-text("Veo")',
        'button:has-text("x2")',
        'button:has-text("x1")',
        'button:has-text("x3")',
        'button:has-text("x4")',
    ]
    for sel in chip_selectors:
        try:
            chip = page.locator(sel).first
            if await chip.is_visible(timeout=1200):
                await chip.click()
                await page.wait_for_timeout(1200)
                print(f"[GOOGLE LABS THUMB] Opened settings popup via '{sel}'.")
                return True
        except Exception:
            pass

    print("[GOOGLE LABS THUMB] Could not open the Flow settings popup.")
    return False


async def _click_toggle(page, icon_name, label):
    """Clicks a ``mat-button-toggle`` identified by its Material icon name.

    Flow renders each toggle as ``<mat-button-toggle>`` containing a
    ``button.mat-button-toggle-button`` whose text starts with the Material
    icon name, e.g. ``crop_9_16 9:16`` or ``x1``. Matching on the icon name is
    far more reliable than matching the visible label alone.
    """
    selectors = [
        f'mat-button-toggle:has-text("{icon_name}") button.mat-button-toggle-button',
        f'mat-button-toggle:has-text("{icon_name}")',
        f'button.mat-button-toggle-button:has-text("{icon_name}")',
    ]

    for sel in selectors:
        try:
            toggle = page.locator(sel).first
            if not await toggle.is_visible(timeout=1200):
                continue

            # Already selected?
            try:
                is_checked = await toggle.evaluate(
                    """el => {
                        const host = el.closest('mat-button-toggle');
                        if (host && host.classList.contains('mat-button-toggle-checked')) return true;
                        return el.getAttribute('aria-pressed') === 'true';
                    }"""
                )
                if is_checked:
                    print(f"[GOOGLE LABS THUMB] {label} already selected.")
                    return True
            except Exception:
                pass

            await toggle.click()
            await page.wait_for_timeout(600)

            try:
                now_checked = await toggle.evaluate(
                    """el => {
                        const host = el.closest('mat-button-toggle');
                        if (host && host.classList.contains('mat-button-toggle-checked')) return true;
                        return el.getAttribute('aria-pressed') === 'true';
                    }"""
                )
            except Exception:
                now_checked = True

            if now_checked:
                print(f"[GOOGLE LABS THUMB] {label} selected.")
                return True
            print(f"[GOOGLE LABS THUMB] Clicked {label} but it did not become selected.")
        except Exception:
            pass

    return False


async def _set_aspect_ratio(page, vertical):
    """Selects the output aspect ratio in the Google Flow editor.

    Google Flow defaults to landscape (16:9) and generates two images per
    request. For Shorts we need portrait (9:16), otherwise the returned pair is
    landscape and the thumbnail has to be cropped heavily.

    The control is an Angular Material ``mat-button-toggle-group`` inside a
    popup. Each option's text starts with its Material icon name:

        16:9 -> "crop_16_9 16:9"
        4:3  -> "crop_landscape 4:3"
        1:1  -> "crop_square 1:1"
        3:4  -> "crop_portrait 3:4"
        9:16 -> "crop_9_16 9:16"

    Every failure is non-fatal — the prompt still asks for a vertical image and
    the portrait-preference scoring picks the right one from the pair.
    """
    icon = "crop_9_16" if vertical else "crop_16_9"
    target_ratio = "9:16" if vertical else "16:9"
    print(f"[GOOGLE LABS THUMB] Setting aspect ratio to {target_ratio}...")

    await _open_flow_settings(page)

    if await _click_toggle(page, icon, f"Aspect ratio {target_ratio}"):
        return True

    # Fallback: match the visible label anywhere on the page.
    for sel in [
        f'button:has-text("{target_ratio}")',
        f'[role="radio"]:has-text("{target_ratio}")',
        f'[aria-label*="{target_ratio}"]',
    ]:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible(timeout=1000):
                await btn.click()
                await page.wait_for_timeout(600)
                print(f"[GOOGLE LABS THUMB] Aspect ratio set via '{sel}'.")
                return True
        except Exception:
            pass

    print(f"[GOOGLE LABS THUMB] Could not find an aspect-ratio control; "
          f"relying on the prompt (and portrait-image selection) instead.")
    return False


async def _set_image_count(page, count=1):
    """Sets how many images Flow generates per request.

    The editor shows an ``x1 / x2 / x3 / x4`` toggle group and defaults to
    ``x2``. Generating two images doubles the wait and the credit cost, and
    only one is ever used, so the pipeline asks for a single image.

    Returns True when the control was found and set.
    """
    label = f"x{count}"
    print(f"[GOOGLE LABS THUMB] Setting image count to {label}...")

    await _open_flow_settings(page)

    if await _click_toggle(page, label, f"Image count {label}"):
        return True

    print(f"[GOOGLE LABS THUMB] Could not find the image-count control; "
          f"Flow will use its default (usually x2).")
    return False
    return False


async def generate_google_labs_thumbnail_async(
    keyword_folder_path=None,
    output_path=None,
    title_text=None,
    prompt_template_path=None,
    user_data_dir=None,
    headless=False,
    timeout=60000,
    keyword=None,
    text_mode=None,
    vertical=False,
    product_image_paths=None
):
    """
    Asynchronously generates a YouTube thumbnail using Playwright on Google Labs FX (Flow).

    ``keyword``   - the product keyword (e.g. "Tea Cup Set"). Used as the
                    thumbnail text when ``text_mode`` is "keyword" or "hybrid".
    ``text_mode`` - "keyword" | "title" | "hybrid". Falls back to the value
                    stored in settings.json (``thumb_text_mode``).
    ``vertical``  - when True, builds a 1080x1920 (9:16) Shorts thumbnail and
                    uses ``thumbnail_prompt_shorts.txt`` instead of the
                    landscape template.
    ``product_image_paths`` - the product photos. Their brightness decides
                    whether the background should be light or dark so the
                    product always stands out.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("[GOOGLE LABS THUMB] Playwright module not found. Please run 'pip install playwright'.")
        return False

    script_dir = os.path.dirname(os.path.abspath(__file__))
    aspect_label = "9:16 vertical" if vertical else "16:9 landscape"
    print(f"[GOOGLE LABS THUMB] Aspect: {aspect_label}")

    # 1. Resolve the raw title (used by the "title" and "hybrid" modes)
    raw_title = ""
    if title_text:
        raw_title = title_text
    elif keyword_folder_path and os.path.exists(keyword_folder_path):
        title_file = os.path.join(keyword_folder_path, "yt_title.txt")
        if os.path.exists(title_file):
            try:
                with open(title_file, "r", encoding="utf-8") as f:
                    raw_title = f.read().strip()
            except Exception as e:
                print(f"[GOOGLE LABS THUMB] Error reading yt_title.txt: {e}")

    # 2. Resolve the keyword (used by the "keyword" and "hybrid" modes)
    raw_keyword = keyword or ""
    if not raw_keyword and keyword_folder_path:
        raw_keyword = os.path.basename(keyword_folder_path)

    # 3. Build the on-thumbnail text according to the selected mode
    built = build_thumbnail_text(raw_keyword, raw_title, mode=text_mode)
    clean_title = built["text"]
    thumb_lines = built["lines"]

    if not clean_title:
        clean_title = "BEST PRODUCT REVIEW"
        thumb_lines = ["BEST", "PRODUCT", "REVIEW"]

    print(f"[GOOGLE LABS THUMB] Text mode: '{built['mode']}'")
    print(f"[GOOGLE LABS THUMB] Thumbnail text ({len(thumb_lines)} line(s)): {thumb_lines}")

    # 4. Read Prompt Template (vertical uses its own template)
    if not prompt_template_path:
        template_name = "thumbnail_prompt_shorts.txt" if vertical else "thumbnail_prompt.txt"
        prompt_template_path = os.path.join(script_dir, template_name)
        # Fall back to the landscape template if the vertical one is missing.
        if vertical and not os.path.exists(prompt_template_path):
            print(f"[GOOGLE LABS THUMB] Vertical template missing; using landscape template.")
            prompt_template_path = os.path.join(script_dir, "thumbnail_prompt.txt")

    prompt_template = ""
    if os.path.exists(prompt_template_path):
        with open(prompt_template_path, "r", encoding="utf-8") as f:
            prompt_template = f.read()
    else:
        print(f"[GOOGLE LABS THUMB] Prompt template not found at {prompt_template_path}, using default template.")
        if vertical:
            prompt_template = "Create ONE high-CTR YouTube Shorts thumbnail in 9:16 aspect ratio.\nTITLE: [TITLE]"
        else:
            prompt_template = "Create ONE high-CTR YouTube thumbnail in 16:9 aspect ratio.\nTITLE: [TITLE]"

    full_prompt = prompt_template.replace("[TITLE]", clean_title)
    # Tell the model exactly how many lines to use so short keywords are not
    # chopped into "TEA / CUP / SET".
    full_prompt = full_prompt.replace("[LINE_COUNT]", str(len(thumb_lines)))
    full_prompt = full_prompt.replace("[LINES]", " / ".join(thumb_lines))

    # --- Contrast-aware background -------------------------------------
    # A light product on a light background disappears, and vice versa. The
    # product photos are measured and the background tone is chosen to
    # contrast with them.
    analysis = analyze_product_brightness(product_image_paths)
    bg_block, text_block = build_background_instruction(analysis)
    print(f"[GOOGLE LABS THUMB] Product tone: {analysis['tone']} "
          f"(luminance {analysis['mean']}/255) -> background: {analysis['background']}")

    full_prompt = full_prompt.replace("[BACKGROUND_BLOCK]", bg_block)
    full_prompt = full_prompt.replace("[TEXT_COLOR_BLOCK]", text_block)

    # 3. Setup Directories
    if not user_data_dir:
        user_data_dir = os.path.join(script_dir, "playwright_user_data")
    os.makedirs(user_data_dir, exist_ok=True)

    if not output_path:
        if keyword_folder_path:
            kw_name = os.path.basename(keyword_folder_path)
            output_path = os.path.join(keyword_folder_path, f"{kw_name}.jpg")
        else:
            output_path = os.path.join(script_dir, "thumbnail.jpg")

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    print(f"[GOOGLE LABS THUMB] Launching Playwright Chromium persistent context at '{user_data_dir}'...")

    # 4. Playwright Async Automation
    async with async_playwright() as p:
        context = None
        try:
            context = await p.chromium.launch_persistent_context(
                user_data_dir,
                headless=headless,
                channel="chrome",
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars",
                    "--ignore-certificate-errors"
                ],
                viewport={"width": 1280, "height": 850},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        except Exception as e:
            print(f"[GOOGLE LABS THUMB] Chrome channel launch note ({e}); falling back to standard Chromium...")
            context = await p.chromium.launch_persistent_context(
                user_data_dir,
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars"
                ],
                viewport={"width": 1280, "height": 850},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )

        page = context.pages[0] if context.pages else await context.new_page()

        # Disable navigator.webdriver flag
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        # Ensure user is authenticated before attempting any prompt input (matching ezpin_v4 pattern)
        print("[GOOGLE LABS THUMB] Verifying Google Labs authentication state...")
        await page.goto("https://labs.google/fx/tools/flow", wait_until="domcontentloaded", timeout=timeout)
        await page.wait_for_timeout(2000)

        # Look for 'Try Google Flow' or 'Get started' button to trigger session check / OAuth flow
        try:
            try_flow_btn = page.locator('button:has-text("Try Google Flow"), a:has-text("Try Google Flow"), button:has-text("Get started")').first
            if await try_flow_btn.is_visible(timeout=3000):
                print("[GOOGLE LABS THUMB] Clicking 'Try Google Flow' / 'Get started'...")
                await try_flow_btn.click()
                await page.wait_for_timeout(3000)
        except Exception:
            pass

        # Check if redirected to Google sign-in page or OAuth consent
        curr_url = page.url
        if "accounts.google.com" in curr_url or "signin" in curr_url or "oauth" in curr_url:
            print("\n======================================================")
            print(" ACTION REQUIRED: Please sign in to your Google account")
            print(" in the opened browser window and approve OAuth consent.")
            print(" Once signed in, wait until redirected back to Google Labs.")
            print("======================================================\n")
            
            if headless:
                await context.close()
                raise Exception("User is not logged into Google account. Please run non-headless once to authenticate.")
            
            # Wait for page to navigate away from signin/oauth back to labs.google
            def is_authenticated_labs_url(url_str):
                return "labs.google" in url_str and "accounts.google.com" not in url_str and "signin" not in url_str

            await page.wait_for_url(is_authenticated_labs_url, timeout=300000)
            await page.wait_for_timeout(3000)
            print("[GOOGLE LABS THUMB] Successfully authenticated and returned to Google Labs!")
        else:
            print("[GOOGLE LABS THUMB] Session active! User is authenticated on Google Labs.")

        # Ensure project workspace editor is loaded
        if "/project" not in page.url:
            try:
                new_btn = page.locator('button:has-text("Try Google Flow"), a:has-text("Try Google Flow"), button:has-text("New project"), button:has-text("Get started")').first
                if await new_btn.is_visible(timeout=4000):
                    await new_btn.click()
                    await page.wait_for_timeout(3000)
            except Exception:
                pass

        # Wait until workspace canvas finishes loading (up to 15 seconds)
        print("[GOOGLE LABS THUMB] Waiting for Google Flow editor canvas to finish loading...")
        try:
            await page.wait_for_function("""() => {
                const text = document.body ? (document.body.innerText || '') : '';
                const hasPromptInput = Boolean(document.querySelector('textarea, div[contenteditable="true"]'));
                return (!text.includes('Loading...') && hasPromptInput) || hasPromptInput;
            }""", timeout=15000)
        except Exception:
            pass

        await page.wait_for_timeout(2000)

        # Flexible selector list matching ezpin_v4 (no input fields to prevent sign-in conflict)
        prompt_selectors = [
            'textarea[placeholder*="Describe"]',
            'textarea[placeholder*="prompt"]',
            'textarea[aria-label*="Prompt"]',
            'textarea[aria-label*="prompt"]',
            'div[contenteditable="true"]',
            'textarea'
        ]

        prompt_el = None
        for attempt in range(3):
            for sel in prompt_selectors:
                try:
                    el = page.locator(sel).first
                    if await el.is_visible(timeout=3000):
                        prompt_el = el
                        print(f"[GOOGLE LABS THUMB] Found prompt input field with selector: '{sel}'")
                        break
                except Exception:
                    pass
            if prompt_el:
                break
            
            try:
                np_btn = page.locator('button:has-text("New project"), button:has-text("Create"), button[aria-label*="New project"]').first
                if await np_btn.is_visible(timeout=2000):
                    print("[GOOGLE LABS THUMB] Clicking 'New project' button...")
                    await np_btn.click()
                    await page.wait_for_timeout(3000)
            except Exception:
                await page.wait_for_timeout(2000)

        if not prompt_el:
            debug_img = os.path.join(os.path.dirname(os.path.abspath(output_path)), "debug_google_labs_state.png")
            await page.screenshot(path=debug_img)
            print(f"[GOOGLE LABS THUMB] Saved debug page state to {debug_img}")
            await context.close()
            raise Exception("Prompt input element not found on Google Labs page.")

        # Force the output aspect ratio BEFORE submitting. Google Flow defaults
        # to landscape and generates two images per request, so without this the
        # Shorts thumbnail often came back as a 16:9 pair.
        await _set_aspect_ratio(page, vertical)
        # Ask for a single image: halves the wait and the credit cost, and only
        # one image is ever used.
        await _set_image_count(page, 1)
        # The settings popup is an overlay — leaving it open makes every click on
        # the prompt box fail with "subtree intercepts pointer events".
        await _close_flow_settings(page)

        # Input full prompt atomically (avoid type() which triggers Enter keypresses on newlines)
        print("[GOOGLE LABS THUMB] Inserting complete prompt into Google Labs FX as a single message...")
        await _focus_prompt(page, prompt_el)
        await page.wait_for_timeout(500)

        # Atomic injection: try fill(), fallback to JS element injection
        try:
            await prompt_el.fill(full_prompt)
        except Exception:
            pass

        # Verify element content; if empty or contenteditable div, set innerText / value via JS
        current_val = await page.evaluate("(el) => el.tagName === 'TEXTAREA' || el.tagName === 'INPUT' ? el.value : el.innerText", await prompt_el.element_handle())
        if not current_val or len(current_val.strip()) < 10:
            await page.evaluate("""([el, text]) => {
                el.focus();
                if (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT') {
                    el.value = text;
                } else {
                    el.innerText = text;
                }
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            }""", [await prompt_el.element_handle(), full_prompt])

        await page.wait_for_timeout(1000)

        # Confirm the prompt really landed in the editor. Without this check a
        # silent failure would submit an empty prompt and waste a generation.
        try:
            final_val = await page.evaluate(
                "(el) => el.tagName === 'TEXTAREA' || el.tagName === 'INPUT' ? el.value : el.innerText",
                await prompt_el.element_handle()
            )
        except Exception:
            final_val = ""

        if not final_val or len(final_val.strip()) < 10:
            debug_img = os.path.join(os.path.dirname(os.path.abspath(output_path)), "debug_google_labs_prompt.png")
            try:
                await page.screenshot(path=debug_img)
                print(f"[GOOGLE LABS THUMB] Saved debug screenshot to {debug_img}")
            except Exception:
                pass
            await context.close()
            raise Exception(
                "Prompt text did not reach the Google Flow editor "
                f"(editor content length: {len((final_val or '').strip())})."
            )

        print(f"[GOOGLE LABS THUMB] Prompt inserted into Google Labs FX successfully "
              f"({len(final_val.strip())} chars).")

        captured_images = []
        async def on_response(response):
            try:
                url = response.url
                c_type = response.headers.get("content-type", "")
                # Flow serves generated images from flow.google.com/asb/... so
                # match on the content type rather than a specific host.
                if "image/" in c_type and "svg" not in c_type:
                    body = await response.body()
                    if body and len(body) > 50000:
                        captured_images.append(body)
            except Exception:
                pass
        page.on("response", on_response)

        send_selectors = [
            'button:has-text("Create")',
            'button:has-text("arrow_forward")',
            'button[aria-label*="Send"]',
            'button[aria-label*="send"]',
            'button[aria-label*="Submit"]',
            'button[aria-label*="Generate"]',
            'button[type="submit"]'
        ]

        send_btn = None
        for sel in send_selectors:
            try:
                btn = page.locator(sel).last
                if await btn.is_visible(timeout=1000):
                    send_btn = btn
                    print(f"[GOOGLE LABS THUMB] Located submit button with selector: '{sel}'")
                    break
            except Exception:
                pass

        if send_btn:
            print("[GOOGLE LABS THUMB] Clicking prompt submit button...")
            try:
                await send_btn.click(timeout=5000)
            except Exception:
                # Overlay may still intercept; force it.
                await send_btn.click(force=True, timeout=5000)
        else:
            print("[GOOGLE LABS THUMB] Pressing Enter to submit prompt...")
            await prompt_el.press("Enter")

        # Confirm the editor cleared — Flow empties the box once it accepts the
        # prompt. If the text is still there, the submit did not register.
        await page.wait_for_timeout(1500)
        try:
            after_submit = await page.evaluate(
                "(el) => el.tagName === 'TEXTAREA' || el.tagName === 'INPUT' ? el.value : el.innerText",
                await prompt_el.element_handle()
            )
        except Exception:
            after_submit = ""

        if after_submit and len(after_submit.strip()) > 20:
            print("[GOOGLE LABS THUMB] Prompt still in the editor; retrying submit with Enter...")
            try:
                await prompt_el.press("Enter")
                await page.wait_for_timeout(1500)
            except Exception:
                pass

        print("[GOOGLE LABS THUMB] Submitted prompt! Polling generation progress (up to 120s)...")

        # --- Wait for the generated image -----------------------------------
        # Flow shows a progress indicator while generating. The reliable signal
        # is a *new* large image appearing in the canvas, so the baseline is
        # captured before submitting and compared afterwards.
        start_time = time.time()
        is_generating = True
        last_count = 0
        stable_rounds = 0

        while is_generating and (time.time() - start_time < 120):
            await page.wait_for_timeout(1000)
            elapsed = int(time.time() - start_time)

            # Is a stop/cancel control visible? That means generation is running.
            stop_btn = page.locator(
                'button:has-text("stop"), button[aria-label*="stop"], '
                'button[aria-label*="Stop"], button svg path[d*="M6 6h12v12H6z"]'
            ).first
            is_stop_visible = False
            try:
                is_stop_visible = await stop_btn.is_visible(timeout=300)
            except Exception:
                pass

            # Count rendered images anywhere on the page. Flow serves generated
            # images from flow.google.com/asb/... (NOT googleusercontent), so
            # filtering on the host rejected every result.
            loaded_count = await page.evaluate("""() => {
                const imgs = Array.from(document.querySelectorAll('img'));
                return imgs.filter(img => {
                    if (!img.src) return false;
                    if (img.src.startsWith('data:image/svg')) return false;
                    const w = img.naturalWidth || 0;
                    const h = img.naturalHeight || 0;
                    // Generated artwork is at least 512px on its short side.
                    return w >= 512 && h >= 512;
                }).length;
            }""")

            if loaded_count > 0 and not is_stop_visible:
                # Image present and generation stopped. Require two consecutive
                # stable readings so a half-rendered card is not grabbed.
                if loaded_count == last_count:
                    stable_rounds += 1
                else:
                    stable_rounds = 0
                last_count = loaded_count

                if stable_rounds >= 2 and elapsed >= 3:
                    print(f"[GOOGLE LABS THUMB] Image generation complete! "
                          f"({loaded_count} rendered image card(s) detected in {elapsed}s)")
                    is_generating = False
                    break
            else:
                last_count = loaded_count
                stable_rounds = 0

            if elapsed % 5 == 0:
                print(f"[GOOGLE LABS THUMB] [{elapsed}s] Generation in progress "
                      f"(images: {loaded_count}, stop button: {is_stop_visible})...")

        if is_generating:
            print("[GOOGLE LABS THUMB] WARNING: generation did not report completion "
                  "within 120s; attempting to save whatever is on screen.")

        # Give the final image a moment to finish decoding.
        await page.wait_for_timeout(1500)
        saved = False

        # --- Extraction helper ----------------------------------------------
        async def extract_img_from_dom():
            """Pulls the best matching image straight out of the DOM.

            This is the most reliable path: it does not depend on hover menus,
            which are fragile and often hidden until the card is hovered.
            """
            try:
                want_portrait = bool(vertical)
                base64_data = await page.evaluate("""(wantPortrait) => {
                    const imgs = Array.from(document.querySelectorAll('img')).filter(img => {
                        if (!img.src) return false;
                        if (img.src.startsWith('data:image/svg')) return false;
                        const w = img.naturalWidth || 0;
                        const h = img.naturalHeight || 0;
                        // Generated artwork is at least 512px on its short side.
                        return w >= 512 && h >= 512;
                    });
                    if (!imgs.length) return null;

                    const scored = imgs.map(img => {
                        const w = img.naturalWidth || 0;
                        const h = img.naturalHeight || 0;
                        const isPortrait = h > w;
                        const orientationMatch = (wantPortrait === isPortrait) ? 1 : 0;
                        // Prefer the requested orientation, then the largest
                        // natural resolution (the real image, not the preview).
                        return { img, score: orientationMatch * 1e9 + w * h };
                    }).sort((a, b) => b.score - a.score);

                    const target = scored[0].img;

                    return (async () => {
                        try {
                            const resp = await fetch(target.src);
                            const blob = await resp.blob();
                            return await new Promise((resolve) => {
                                const reader = new FileReader();
                                reader.onloadend = () => resolve(reader.result);
                                reader.readAsDataURL(blob);
                            });
                        } catch(e) {
                            const canvas = document.createElement('canvas');
                            canvas.width = target.naturalWidth || 1920;
                            canvas.height = target.naturalHeight || 1080;
                            const ctx = canvas.getContext('2d');
                            ctx.drawImage(target, 0, 0);
                            return canvas.toDataURL('image/jpeg', 0.95);
                        }
                    })();
                }""", want_portrait)
                if base64_data and 'base64,' in base64_data:
                    import base64
                    img_bytes = base64.b64decode(base64_data.split('base64,')[1])
                    if len(img_bytes) < 5000:
                        print(f"[GOOGLE LABS THUMB] DOM image too small ({len(img_bytes)} bytes); skipping.")
                        return False
                    with open(output_path, 'wb') as f:
                        f.write(img_bytes)
                    print(f"[GOOGLE LABS THUMB] Extracted image from DOM "
                          f"({len(img_bytes) // 1024} KB) -> {output_path}")
                    return True
            except Exception as e:
                print(f"[GOOGLE LABS THUMB] DOM extraction notice: {e}")
            return False

        # --- Attempt 1: DOM extraction (most reliable) ----------------------
        saved = await extract_img_from_dom()

        # --- Attempt 2: 3-dot menu -> Download -> 1K ------------------------
        if not saved:
            try:
                # Hover the best-matching card so its toolbar becomes visible.
                img_els = await page.locator('img').all()
                best_img = None
                best_score = -1
                for img in img_els:
                    try:
                        dims = await img.evaluate(
                            "el => [el.naturalWidth || 0, el.naturalHeight || 0]"
                        )
                    except Exception:
                        continue
                    w, h = dims[0], dims[1]
                    if w < 512 or h < 512:
                        continue
                    is_portrait = h > w
                    orientation_match = 1 if (bool(vertical) == is_portrait) else 0
                    score = orientation_match * 1e9 + w * h
                    if score > best_score:
                        best_score = score
                        best_img = img

                if best_img is not None:
                    await best_img.hover()
                    await page.wait_for_timeout(800)

                # Only consider 3-dot buttons that are actually visible.
                all_three_dots = await page.locator(
                    'button:has-text("more_vert"), button[aria-label*="options"], '
                    'button[aria-label*="More"], button[aria-label*="more"]'
                ).all()
                card_three_dot = None
                for btn in all_three_dots:
                    try:
                        if not await btn.is_visible(timeout=300):
                            continue
                        box = await btn.bounding_box()
                        if box:
                            card_three_dot = btn
                            break
                    except Exception:
                        continue

                if card_three_dot:
                    print("[GOOGLE LABS THUMB] Opening 3-dot options menu...")
                    try:
                        await card_three_dot.click(timeout=5000)
                    except Exception:
                        await card_three_dot.click(force=True, timeout=5000)
                    await page.wait_for_timeout(800)

                    # Find the "Download" entry.
                    dl_menu_item = None
                    for el in await page.locator('[role="menuitem"], li, button').all():
                        try:
                            txt = (await el.inner_text()).strip()
                            if txt.startswith("Download"):
                                dl_menu_item = el
                                print(f"[GOOGLE LABS THUMB] Found Download menu item: '{txt}'")
                                break
                        except Exception:
                            continue

                    if dl_menu_item:
                        await dl_menu_item.hover()
                        await page.wait_for_timeout(600)

                        one_k_opt = None
                        for sel in ['li:has-text("1K")', 'button:has-text("1K")',
                                    '[role="menuitem"]:has-text("1K")',
                                    '*:has-text("Original size")']:
                            try:
                                opt = page.locator(sel).last
                                if await opt.is_visible(timeout=800):
                                    one_k_opt = opt
                                    break
                            except Exception:
                                continue

                        target_opt = one_k_opt or dl_menu_item
                        try:
                            async with page.expect_download(timeout=10000) as download_info:
                                await target_opt.click()
                            download = await download_info.value
                            await download.save_as(output_path)
                            saved = True
                            print(f"[GOOGLE LABS THUMB] Downloaded via menu -> {output_path}")
                        except Exception as dl_err:
                            print(f"[GOOGLE LABS THUMB] Menu download failed ({str(dl_err)[:80]}); "
                                  f"retrying DOM extraction...")
                            saved = await extract_img_from_dom()
            except Exception as err:
                print(f"[GOOGLE LABS THUMB] 3-dot menu notice: {str(err)[:120]}")

        # --- Attempt 3: network buffer --------------------------------------
        if not saved and captured_images:
            chosen = captured_images[0]
            if vertical:
                for buf in captured_images:
                    try:
                        from PIL import Image as _Img
                        import io as _io
                        with _Img.open(_io.BytesIO(buf)) as _im:
                            if _im.height > _im.width:
                                chosen = buf
                                break
                    except Exception:
                        continue
            with open(output_path, "wb") as f:
                f.write(chosen)
            saved = True
            print(f"[GOOGLE LABS THUMB] Saved captured network image buffer -> {output_path}")

        # --- Attempt 4: element screenshot ----------------------------------
        if not saved:
            try:
                best_el = None
                best_score = -1
                for img_el in await page.locator('img').all():
                    try:
                        dims = await img_el.evaluate(
                            "el => [el.naturalWidth || 0, el.naturalHeight || 0]"
                        )
                    except Exception:
                        continue
                    w, h = dims[0], dims[1]
                    if w < 512 or h < 512:
                        continue
                    is_portrait = h > w
                    orientation_match = 1 if (bool(vertical) == is_portrait) else 0
                    score = orientation_match * 1e9 + w * h
                    if score > best_score:
                        best_score = score
                        best_el = img_el
                if best_el is not None:
                    await best_el.screenshot(path=output_path)
                    saved = True
                    print(f"[GOOGLE LABS THUMB] Saved element screenshot -> {output_path}")
            except Exception as err:
                print(f"[GOOGLE LABS THUMB] Screenshot notice: {str(err)[:120]}")

        # --- Attempt 5: full-page screenshot for debugging -------------------
        if not saved:
            try:
                debug_img = os.path.join(
                    os.path.dirname(os.path.abspath(output_path)),
                    "debug_google_labs_no_image.png"
                )
                await page.screenshot(path=debug_img)
                print(f"[GOOGLE LABS THUMB] No image could be extracted. "
                      f"Debug screenshot: {debug_img}")
            except Exception:
                pass

        await page.wait_for_timeout(500)
        await context.close()

        # Final orientation check: warn when a landscape image was saved for a
        # Shorts thumbnail so the cause is obvious in the log.
        if saved and vertical:
            try:
                from PIL import Image as _Img
                with _Img.open(output_path) as _im:
                    if _im.width > _im.height:
                        print(f"[GOOGLE LABS THUMB] WARNING: saved a landscape image "
                              f"({_im.width}x{_im.height}) for a Shorts thumbnail. "
                              f"Google Flow ignored the 9:16 request; the image will be "
                              f"cropped to 1080x1920.")
            except Exception:
                pass

        return saved

    return False

def generate_google_labs_thumbnail(*args, **kwargs):
    """
    Synchronous wrapper for generate_google_labs_thumbnail_async.
    Handles active asyncio running loop gracefully by executing in a worker thread.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        def _run_in_new_loop():
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            try:
                return new_loop.run_until_complete(generate_google_labs_thumbnail_async(*args, **kwargs))
            finally:
                new_loop.close()

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_run_in_new_loop)
            return future.result()
    else:
        return asyncio.run(generate_google_labs_thumbnail_async(*args, **kwargs))


def normalize_to_shorts(image_path, target_w=1080, target_h=1920, keep_original=None):
    """Fits an AI-generated image into an exact 1080x1920 Shorts canvas.

    Google Labs may return a square or slightly off-ratio image. YouTube
    requires the Shorts thumbnail to be 9:16, so the image is scaled to cover
    the canvas and centre-cropped. The frame stays full-bleed — no padding,
    no blurred border.

    ``keep_original`` - optional path. When given, the untouched source image
    is copied there first so a 16:9 companion can be built from the full
    artwork instead of the already-cropped 9:16 version.

    Returns True on success.
    """
    try:
        from PIL import Image
    except ImportError:
        print("[GOOGLE LABS THUMB] Pillow not available; skipping 9:16 normalisation.")
        return False

    try:
        with Image.open(image_path) as im:
            im = im.convert("RGB")

            # Preserve the full artwork before cropping, so the 16:9 companion
            # can use every pixel the model generated.
            if keep_original:
                try:
                    im.save(keep_original, "JPEG", quality=95, optimize=True)
                except Exception as copy_err:
                    print(f"[GOOGLE LABS THUMB] Could not save original copy: {copy_err}")

            src_w, src_h = im.size
            if src_w == target_w and src_h == target_h:
                return True

            # Scale so the image covers the target box, then centre-crop.
            scale = max(target_w / src_w, target_h / src_h)
            new_w = max(1, int(round(src_w * scale)))
            new_h = max(1, int(round(src_h * scale)))
            resized = im.resize((new_w, new_h), Image.LANCZOS)

            left = (new_w - target_w) // 2
            top = (new_h - target_h) // 2
            cropped = resized.crop((left, top, left + target_w, top + target_h))
            cropped.save(image_path, "JPEG", quality=95, optimize=True)

        print(f"[GOOGLE LABS THUMB] Normalised to {target_w}x{target_h} (9:16, full-bleed)")
        return True
    except Exception as e:
        print(f"[GOOGLE LABS THUMB] 9:16 normalisation failed: {e}")
        return False


def _edge_ink_ratio(im, band_px, threshold=200):
    """Fraction of pixels in an edge band that are bright (likely text).

    Text on these thumbnails is white/yellow on a darker background, so a high
    ratio of bright pixels along an edge is a strong signal that the artwork
    bleeds off the canvas.
    """
    from PIL import Image

    w, h = im.size
    band_px = max(1, min(band_px, w // 4, h // 4))
    gray = im.convert("L")

    bands = [
        gray.crop((0, 0, band_px, h)),            # left
        gray.crop((w - band_px, 0, w, h)),        # right
        gray.crop((0, 0, w, band_px)),            # top
        gray.crop((0, h - band_px, w, h)),        # bottom
    ]

    ratios = []
    for band in bands:
        pixels = list(band.getdata())
        if not pixels:
            ratios.append(0.0)
            continue
        bright = sum(1 for p in pixels if p >= threshold)
        ratios.append(bright / float(len(pixels)))
    return ratios


def ensure_safe_margins(image_path, margin_pct=0.06, threshold=200,
                        bleed_threshold=0.025):
    """Detects text bleeding off the canvas edges and reports it.

    Google Labs does not always honour the "safe area" instruction in the
    prompt. This function measures how much bright (text) content touches each
    edge so the problem is visible in the log.

    It deliberately does NOT modify the image. Cropping or padding cannot
    recover text the model never drew inside the frame — cropping makes the
    cut worse and padding introduces the blurred border the user rejected.
    The only real fix is the prompt, which instructs the model to size the
    text so it fits inside the safe area.

    Returns True when bleed was detected (image left untouched).
    """
    try:
        from PIL import Image
    except ImportError:
        return False

    try:
        with Image.open(image_path) as src:
            src = src.convert("RGB")
            w, h = src.size
            band = max(4, int(round(min(w, h) * margin_pct)))

            ratios = _edge_ink_ratio(src, band, threshold)
            worst = max(ratios)

            if worst < bleed_threshold:
                print(f"[SAFE MARGIN] Edges clear (max ink {worst:.1%}).")
                return False

            print(f"[SAFE MARGIN] WARNING: text touches the edge "
                  f"(max ink {worst:.1%}). Image left untouched — "
                  f"the prompt should keep text inside the safe area.")
            return True
    except Exception as e:
        print(f"[SAFE MARGIN] Check failed: {e}")
        return False

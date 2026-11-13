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

async def generate_google_labs_thumbnail_async(
    keyword_folder_path=None,
    output_path=None,
    title_text=None,
    prompt_template_path=None,
    user_data_dir=None,
    headless=False,
    timeout=60000,
    keyword=None,
    text_mode=None
):
    """
    Asynchronously generates a YouTube thumbnail using Playwright on Google Labs FX (Flow).

    ``keyword``   - the product keyword (e.g. "Tea Cup Set"). Used as the
                    thumbnail text when ``text_mode`` is "keyword" or "hybrid".
    ``text_mode`` - "keyword" | "title" | "hybrid". Falls back to the value
                    stored in settings.json (``thumb_text_mode``).
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("[GOOGLE LABS THUMB] Playwright module not found. Please run 'pip install playwright'.")
        return False

    script_dir = os.path.dirname(os.path.abspath(__file__))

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

    # 4. Read Prompt Template
    if not prompt_template_path:
        prompt_template_path = os.path.join(script_dir, "thumbnail_prompt.txt")

    prompt_template = ""
    if os.path.exists(prompt_template_path):
        with open(prompt_template_path, "r", encoding="utf-8") as f:
            prompt_template = f.read()
    else:
        print(f"[GOOGLE LABS THUMB] Prompt template not found at {prompt_template_path}, using default template.")
        prompt_template = "Create ONE high-CTR YouTube thumbnail in 16:9 aspect ratio.\nTITLE: [TITLE]"

    full_prompt = prompt_template.replace("[TITLE]", clean_title)
    # Tell the model exactly how many lines to use so short keywords are not
    # chopped into "TEA / CUP / SET".
    full_prompt = full_prompt.replace("[LINE_COUNT]", str(len(thumb_lines)))
    full_prompt = full_prompt.replace("[LINES]", " / ".join(thumb_lines))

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

        # Input full prompt atomically (avoid type() which triggers Enter keypresses on newlines)
        print("[GOOGLE LABS THUMB] Inserting complete prompt into Google Labs FX as a single message...")
        await prompt_el.click()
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
        print("[GOOGLE LABS THUMB] Prompt inserted into Google Labs FX successfully.")

        captured_images = []
        async def on_response(response):
            try:
                url = response.url
                c_type = response.headers.get("content-type", "")
                if "image/" in c_type and ("googleusercontent" in url or "blob:" in url or "fx" in url):
                    body = await response.body()
                    if body and len(body) > 25000:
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
            await send_btn.click()
        else:
            print("[GOOGLE LABS THUMB] Pressing Enter to submit prompt...")
            await prompt_el.press("Enter")

        print("[GOOGLE LABS THUMB] Submitted prompt! Polling generation progress (up to 90s)...")

        start_time = time.time()
        is_generating = True
        while is_generating and (time.time() - start_time < 90):
            await page.wait_for_timeout(800)
            elapsed = int(time.time() - start_time)

            # Check if stop button or generation spinner is active
            stop_btn = page.locator('button:has-text("stop"), button[aria-label*="stop"], button svg path[d*="M6 6h12v12H6z"]').first
            is_stop_visible = False
            try:
                is_stop_visible = await stop_btn.is_visible(timeout=300)
            except Exception:
                pass

            # Check for rendered high-res image cards in the editor canvas (y > 60)
            loaded_count = await page.evaluate("""() => {
                const imgs = Array.from(document.querySelectorAll('img'));
                return imgs.filter(img => {
                    if (!img.src || (!img.src.includes('googleusercontent') && !img.src.startsWith('blob:'))) return false;
                    const rect = img.getBoundingClientRect();
                    return rect.width > 150 && rect.height > 150 && rect.top > 60;
                }).length;
            }""")

            if not is_stop_visible and loaded_count > 0 and elapsed >= 3:
                print(f"[GOOGLE LABS THUMB] Image generation complete! ({loaded_count} rendered image card(s) detected in {elapsed}s)")
                is_generating = False
                break
            else:
                if elapsed % 4 == 0:
                    print(f"[GOOGLE LABS THUMB] [{elapsed}s] Generation in progress...")

        await page.wait_for_timeout(300)
        saved = False

        # Helper to extract high-res image directly from DOM canvas/fetch if menu download fails
        async def extract_img_from_dom():
            try:
                base64_data = await page.evaluate("""async () => {
                    const imgs = Array.from(document.querySelectorAll('img'));
                    const target = imgs.find(img => {
                        if (!img.src) return false;
                        const rect = img.getBoundingClientRect();
                        return rect.width > 150 && rect.height > 150 && rect.top > 60;
                    });
                    if (!target) return null;
                    
                    try {
                        const resp = await fetch(target.src);
                        const blob = await resp.blob();
                        return new Promise((resolve) => {
                            const reader = new FileReader();
                            reader.onloadend = () => resolve(reader.result);
                            reader.readAsDataURL(blob);
                        });
                    } catch(e) {
                        const canvas = document.createElement('canvas');
                        canvas.width = target.naturalWidth || target.clientWidth || 1920;
                        canvas.height = target.naturalHeight || target.clientHeight || 1080;
                        const ctx = canvas.getContext('2d');
                        ctx.drawImage(target, 0, 0);
                        return canvas.toDataURL('image/jpeg', 0.95);
                    }
                }""")
                if base64_data and 'base64,' in base64_data:
                    import base64
                    img_bytes = base64.b64decode(base64_data.split('base64,')[1])
                    with open(output_path, 'wb') as f:
                        f.write(img_bytes)
                    print(f"[GOOGLE LABS THUMB] Successfully extracted high-res DOM thumbnail to {output_path}")
                    return True
            except Exception as e:
                print(f"[GOOGLE LABS THUMB] DOM fetch extract notice: {e}")
            return False

        # Attempt 1: 3-dot card -> Download -> 1K Submenu
        try:
            img_els = await page.locator('img').all()
            for img in img_els:
                box = await img.bounding_box()
                if box and box['width'] > 150 and box['height'] > 150 and box['y'] > 60:
                    await img.hover()
                    await page.wait_for_timeout(500)
                    break

            all_three_dots = await page.locator('button:has-text("more_vert"), button[aria-label*="options"], button[aria-label*="More"]').all()
            card_three_dot = None
            for btn in all_three_dots:
                box = await btn.bounding_box()
                if box and box['y'] > 60:
                    card_three_dot = btn
                    break

            if card_three_dot:
                print("[GOOGLE LABS THUMB] Opening 3-dot options menu on generated image card...")
                await card_three_dot.click()
                await page.wait_for_timeout(600)

                # Locate the exact "Download" item by checking leaf item innerText
                menu_elements = await page.locator('[role="menuitem"], li, button').all()
                dl_menu_item = None
                for el in menu_elements:
                    try:
                        txt = (await el.inner_text()).strip()
                        if txt.startswith("Download"):
                            dl_menu_item = el
                            print(f"[GOOGLE LABS THUMB] Found Download menu item: '{txt}'")
                            break
                    except Exception:
                        pass

                if dl_menu_item:
                    print("[GOOGLE LABS THUMB] Hovering over 'Download' menu item...")
                    await dl_menu_item.hover()
                    await page.wait_for_timeout(500)

                    # Locate "1K" (Original size) in the open resolution submenu
                    one_k_selectors = [
                        'li:has-text("1K")',
                        'button:has-text("1K")',
                        '[role="menuitem"]:has-text("1K")',
                        'div:has-text("1K")',
                        'span:has-text("1K")',
                        '*:has-text("Original size")'
                    ]

                    one_k_opt = None
                    for sel in one_k_selectors:
                        try:
                            opt = page.locator(sel).last
                            if await opt.is_visible(timeout=1000):
                                one_k_opt = opt
                                break
                        except Exception:
                            pass

                    if one_k_opt:
                        print("[GOOGLE LABS THUMB] Clicking '1K (Original size)' in resolution submenu...")
                        try:
                            async with page.expect_download(timeout=8000) as download_info:
                                await one_k_opt.click()
                            download = await download_info.value
                            await download.save_as(output_path)
                            saved = True
                            print(f"[GOOGLE LABS THUMB] Successfully downloaded 1K thumbnail to {output_path}")
                        except Exception as dl_err:
                            print(f"[GOOGLE LABS THUMB] Download event notice ({dl_err}); using DOM image extraction...")
                            saved = await extract_img_from_dom()
                    else:
                        print("[GOOGLE LABS THUMB] 1K submenu option not found, attempting click on Download item...")
                        try:
                            async with page.expect_download(timeout=8000) as download_info:
                                await dl_menu_item.click()
                            download = await download_info.value
                            await download.save_as(output_path)
                            saved = True
                            print(f"[GOOGLE LABS THUMB] Downloaded image to {output_path}")
                        except Exception:
                            saved = await extract_img_from_dom()
        except Exception as err:
            print(f"[GOOGLE LABS THUMB] 3-dot download menu notice: {err}")

        # Fallback 1: Extract direct DOM img element
        if not saved:
            saved = await extract_img_from_dom()

        # Fallback 2: High-res image captured from network response
        if not saved and captured_images:
            with open(output_path, "wb") as f:
                f.write(captured_images[0])
            saved = True
            print(f"[GOOGLE LABS THUMB] Saved captured network image buffer to {output_path}")

        # Fallback 3: DOM element screenshot of image card
        if not saved:
            try:
                img_els = await page.locator('img').all()
                for img_el in img_els:
                    box = await img_el.bounding_box()
                    if box and box['width'] > 200 and box['height'] > 200 and box['y'] > 60:
                        await img_el.screenshot(path=output_path)
                        saved = True
                        print(f"[GOOGLE LABS THUMB] Saved DOM screenshot of thumbnail card to {output_path}")
                        break
            except Exception as err:
                print(f"[GOOGLE LABS THUMB] DOM screenshot notice: {err}")

        await page.wait_for_timeout(1000)
        await context.close()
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

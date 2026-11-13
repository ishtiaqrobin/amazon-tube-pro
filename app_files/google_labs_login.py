"""
Google Labs login helper.

Run this ONCE to sign in to your Google account inside the Playwright profile
that the thumbnail generator uses. After a successful login the session is
stored in ``app_files/playwright_user_data`` and reused automatically.

Usage (from the project root):

    .\\python-3.13.11-embed\\python.exe app_files\\google_labs_login.py

A Chrome window opens. Sign in with the Google account that has the Pro
subscription, approve any consent screen, then wait until you land back on
Google Labs. The script closes the browser automatically once it detects a
valid session.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

USER_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playwright_user_data")
LABS_URL = "https://labs.google/fx/tools/flow"


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[ERROR] Playwright is not installed.")
        print("        Run: .\\python-3.13.11-embed\\python.exe -m pip install playwright")
        print("        Then: .\\python-3.13.11-embed\\python.exe -m playwright install chromium")
        return 1

    os.makedirs(USER_DATA_DIR, exist_ok=True)

    print("=" * 62)
    print(" Google Labs Login Helper")
    print("=" * 62)
    print(f" Profile folder : {USER_DATA_DIR}")
    print(f" Target page    : {LABS_URL}")
    print()
    print(" A Chrome window will open now.")
    print(" 1. Sign in with your Google account (the one with Google AI Pro).")
    print(" 2. Approve any consent screen.")
    print(" 3. Wait until Google Labs loads.")
    print()
    print(" The window closes by itself once the session is detected.")
    print("=" * 62)
    print()

    with sync_playwright() as p:
        context = None
        try:
            context = p.chromium.launch_persistent_context(
                USER_DATA_DIR,
                headless=False,
                channel="chrome",
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars",
                    "--ignore-certificate-errors",
                ],
                viewport={"width": 1280, "height": 850},
            )
            print("[LOGIN] Launched system Chrome.")
        except Exception as e:
            print(f"[LOGIN] System Chrome unavailable ({e}); using bundled Chromium...")
            context = p.chromium.launch_persistent_context(
                USER_DATA_DIR,
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars",
                ],
                viewport={"width": 1280, "height": 850},
            )
            print("[LOGIN] Launched bundled Chromium.")

        page = context.pages[0] if context.pages else context.new_page()
        page.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        print("[LOGIN] Opening Google Labs...")
        page.goto(LABS_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)

        # Nudge the OAuth flow if a landing button is present.
        try:
            btn = page.locator(
                'button:has-text("Try Google Flow"), a:has-text("Try Google Flow"), '
                'button:has-text("Get started"), a:has-text("Sign in")'
            ).first
            if btn.is_visible(timeout=3000):
                print("[LOGIN] Clicking the sign-in / get-started button...")
                btn.click()
                page.wait_for_timeout(3000)
        except Exception:
            pass

        url = page.url
        if "accounts.google.com" in url or "signin" in url or "oauth" in url:
            print()
            print("=" * 62)
            print(" ACTION REQUIRED")
            print(" Sign in to your Google account in the Chrome window.")
            print(" Waiting up to 5 minutes...")
            print("=" * 62)
            print()

            def is_back_on_labs(u):
                return (
                    "labs.google" in u
                    and "accounts.google.com" not in u
                    and "signin" not in u
                )

            try:
                page.wait_for_url(is_back_on_labs, timeout=300000)
                page.wait_for_timeout(3000)
            except Exception:
                print("[LOGIN] Timed out waiting for sign-in.")
                print("        Re-run this script and complete the sign-in.")
                context.close()
                return 1

        # Final verification: does the Labs page look authenticated?
        page.wait_for_timeout(2000)
        body_text = ""
        try:
            body_text = page.inner_text("body")[:4000]
        except Exception:
            pass

        signed_out_markers = ("Sign in", "Get started", "Try Google Flow")
        looks_signed_out = any(m in body_text for m in signed_out_markers) and not any(
            m in body_text for m in ("New project", "Create", "Flow")
        )

        print()
        print("=" * 62)
        if looks_signed_out:
            print(" RESULT: Still looks signed out.")
            print(" Please re-run and complete the Google sign-in.")
        else:
            print(" RESULT: Session saved successfully!")
            print(f" Cookies stored in: {USER_DATA_DIR}")
            print()
            print(" Next step: Settings -> Thumbnail Studio ->")
            print("            'Google Labs AI Generator' -> Save Changes")
        print("=" * 62)

        context.close()
        return 0 if not looks_signed_out else 1


if __name__ == "__main__":
    sys.exit(main())

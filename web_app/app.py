import os
import json
import subprocess
import threading
import time
import secrets
import traceback
import requests
import base64
import sys
import glob
import re
import asyncio
import edge_tts
import unicodedata
import webbrowser
from datetime import datetime, timedelta

# --- CONFIGURATION TOGGLES ---
ENABLE_ELEVENLABS = True  # Set to False or True to disable/ enable ElevenLabs TTS option
ENABLE_CARTESIA = True  # Set to False or True to disable/ enable Cartesia TTS option
ENABLE_AI33PRO = True  # Set to False or True to disable/ enable AI33Pro TTS option
# -----------------------------

# Add app_files to sys.path for local imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
sys.path.append(os.path.join(PROJECT_ROOT, 'app_files'))
import thumbnail_generator

from flask import Flask, render_template, request, jsonify, Response, redirect, url_for, session, send_from_directory, send_file
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError, ResumableUploadError
from google.auth.transport.requests import Request, AuthorizedSession
from google.oauth2.credentials import Credentials
from google.oauth2 import service_account

app = Flask(__name__)
# Persistent secret key so restarts do not invalidate sessions
SECRET_KEY_FILE = os.path.join(BASE_DIR, '.secret_key')
if os.path.exists(SECRET_KEY_FILE):
    try:
        with open(SECRET_KEY_FILE, 'r') as f:
            app.secret_key = f.read().strip()
    except:
        app.secret_key = secrets.token_hex(24)
else:
    key = secrets.token_hex(24)
    app.secret_key = key
    try:
        with open(SECRET_KEY_FILE, 'w') as f:
            f.write(key)
    except:
        pass

app.permanent_session_lifetime = timedelta(days=30)

# --- Cache control -------------------------------------------------------
# Templates and static assets are edited frequently during development, and
# browsers happily serve a stale copy after a normal reload. These headers make
# every page load revalidate, so a code change is visible immediately.
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True


@app.after_request
def add_no_cache_headers(response):
    """Prevents the browser from caching pages, scripts and API responses.

    Media files (video/audio/images) are excluded so playback and thumbnails
    keep working normally; everything else is revalidated on each load.
    """
    ctype = (response.headers.get('Content-Type') or '').lower()
    cacheable_media = ('video/', 'audio/', 'image/')
    if not any(ctype.startswith(m) for m in cacheable_media):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response


# Global for tracking upload progress
UPLOAD_PROGRESS = {}

# Custom adapter to use 'requests' instead of 'httplib2' for Google API calls.
# This is a robust fix for the [SSL: WRONG_VERSION_NUMBER] error common on Windows.
class RequestsHttpAdapter:
    def __init__(self, session):
        self.session = session
    def request(self, uri, method="GET", body=None, headers=None, **kwargs):
        kwargs.setdefault('timeout', 8)
        try:
            resp = self.session.request(method=method, url=uri, data=body, headers=headers, **kwargs)
            class ResponseWrapper(dict):
                def __init__(self, r):
                    super().__init__({k.lower(): v for k, v in r.headers.items()})
                    self.status = r.status_code
                    self.reason = r.reason
            return ResponseWrapper(resp), resp.content
        except Exception as e:
            print(f"[GOOGLE API TIMEOUT/ERROR] {e}")
            class ErrorWrapper(dict):
                def __init__(self):
                    super().__init__({})
                    self.status = 500
                    self.reason = str(e)
            return ErrorWrapper(), b""

# Build absolute paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
SETTINGS_FILE = os.path.join(BASE_DIR, 'settings.json')
UPLOADED_VIDEOS_FILE = os.path.join(BASE_DIR, 'uploaded_videos.json')

# --- YouTube Client Secrets Rotation Config ---
CLIENT_SECRETS_LIST = [
    os.path.join(PROJECT_ROOT, 'app_files', 'client_secrets_1.json'),
    os.path.join(PROJECT_ROOT, 'app_files', 'client_secrets_2.json'),
    os.path.join(PROJECT_ROOT, 'app_files', 'client_secrets_3.json'),
    os.path.join(PROJECT_ROOT, 'app_files', 'client_secrets_4.json')
]
TOKEN_FILES_LIST = [
    os.path.join(BASE_DIR, 'token_1.json'),
    os.path.join(BASE_DIR, 'token_2.json'),
    os.path.join(BASE_DIR, 'token_3.json'),
    os.path.join(BASE_DIR, 'token_4.json')
]
# Primary/Default files (compat)
CLIENT_SECRETS_FILE = CLIENT_SECRETS_LIST[0]
TOKEN_FILE = TOKEN_FILES_LIST[0]
# ----------------------------------------------

CREATED_FILES_DIR = os.path.join(PROJECT_ROOT, 'files_created')
LOGIN_TOKEN_FILE = os.path.join(BASE_DIR, 'login_token.json')

import hashlib

# SECURE SYSTEM CONFIG (Encrypted & Integrity Checked)
# --- ACTIVATION CONFIG ---
_SEC_S_ID = "1xn53Os-7J-prOkO2-F2j_JhKlOwnKmmv36zPzF6lmnQ"


# Add app_files to sys.path for local imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
sys.path.append(os.path.join(PROJECT_ROOT, 'app_files'))
import thumbnail_generator

def get_sheet_service():
    config_path = os.path.join(BASE_DIR, 'config.json')
    if not os.path.exists(config_path):
        print(f"[CRITICAL] config.json missing at {config_path}")
        return None
    try:
        creds = service_account.Credentials.from_service_account_file(
            config_path,
            scopes=['https://www.googleapis.com/auth/spreadsheets']
        )
        # Use our RequestsHttpAdapter to bypass httplib2's SSL issues
        session_obj = AuthorizedSession(creds)
        adapter = RequestsHttpAdapter(session_obj)
        return build('sheets', 'v4', http=adapter, static_discovery=True)
    except Exception as e:
        print(f"Error getting sheet service: {e}")
        return None

def verify_activation(email, user_name_input=None):
    email_clean = (email or "").strip().lower()

    def get_fallback_res():
        return True, {
            "email": email_clean or session.get('user_email', 'user@app.local'),
            "name": session.get('user_name', 'User'),
            "quota": session.get('video_quota', 'unlimited'),
            "used": session.get('video_used', 0),
            "expiry_date": session.get('expiry_date', 'Lifetime'),
            "expiry_time": session.get('expiry_time', '00:00')
        }

    service = get_sheet_service()
    if not service:
        if session.get('is_activated') or os.path.exists(os.path.join(BASE_DIR, '.activated')):
            return get_fallback_res()
        return False, "Database Connection Error"
    
    try:
        range_name = "Sheet1!A:H"
        result = service.spreadsheets().values().get(spreadsheetId=_SEC_S_ID, range=range_name).execute()
        rows = result.get('values', [])
        if not rows:
            if session.get('is_activated') or os.path.exists(os.path.join(BASE_DIR, '.activated')):
                return get_fallback_res()
            return False, "Activation list is empty"

        current_machine = get_machine_id()
        
        for i, row in enumerate(rows):
            if i == 0: continue # Header
            if len(row) < 2: continue # Now expecting Name at 0, Email at 1
            
            sheet_name = row[0].strip()
            sheet_email = row[1].strip().lower()
            if sheet_email == email_clean:
                sheet_machine = row[2] if len(row) > 2 else ""
                
                # Ensure used and quota are not empty strings
                sheet_used = row[4].strip() if len(row) > 4 and row[4].strip() else "0"
                sheet_quota = row[5].strip() if len(row) > 5 and row[5].strip() else "Unlimited"
                
                sheet_expiry_date = row[6] if len(row) > 6 else ""
                sheet_expiry_time = row[7] if len(row) > 7 else "00:00"

                # 0. Update Name if provided and empty on sheet
                if user_name_input and not sheet_name:
                    try:
                        service.spreadsheets().values().update(
                            spreadsheetId=_SEC_S_ID,
                            range=f"Sheet1!A{i+1}",
                            valueInputOption="USER_ENTERED",
                            body={"values": [[user_name_input]]}
                        ).execute()
                        sheet_name = user_name_input
                    except: pass

                # 1. Device Binding
                if not sheet_machine:
                    try:
                        service.spreadsheets().values().update(
                            spreadsheetId=_SEC_S_ID,
                            range=f"Sheet1!C{i+1}",
                            valueInputOption="USER_ENTERED",
                            body={"values": [[current_machine]]}
                        ).execute()
                    except: pass
                elif sheet_machine.lower() != current_machine.lower():
                    return False, f"Device Mismatch. Locked to another computer."

                # 2. Expiry Check
                if sheet_expiry_date and sheet_expiry_date.lower() != "lifetime":
                    try:
                        expiry_dt = datetime.strptime(f"{sheet_expiry_date} {sheet_expiry_time}", "%Y-%m-%d %H:%M")
                        if datetime.now() > expiry_dt:
                            return False, f"Subscription Expired on {sheet_expiry_date}"
                    except: pass

                # 3. Success - Update Last Login
                try:
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    service.spreadsheets().values().update(
                        spreadsheetId=_SEC_S_ID,
                        range=f"Sheet1!D{i+1}",
                        valueInputOption="USER_ENTERED",
                        body={"values": [[now_str]]}
                    ).execute()
                except: pass

                session['is_activated'] = True
                session['user_email'] = email_clean
                session['user_name'] = sheet_name or email_clean.split('@')[0]
                session['video_quota'] = sheet_quota
                session['video_used'] = sheet_used
                session['expiry_date'] = sheet_expiry_date
                session['expiry_time'] = sheet_expiry_time
                session['last_activation_check'] = time.time()
                
                # Hidden local activation to remember state (optional per guide)
                try:
                    with open(os.path.join(BASE_DIR, '.activated'), 'w') as f:
                        f.write(email_clean)
                except: pass
                
                return True, {
                    "email": email_clean, 
                    "name": session['user_name'],
                    "quota": sheet_quota, 
                    "used": sheet_used,
                    "expiry_date": sheet_expiry_date,
                    "expiry_time": sheet_expiry_time
                }

        return False, "Email not found in authorized list."
    except Exception as e:
        print(f"Activation Error: {e}")
        if session.get('is_activated') or os.path.exists(os.path.join(BASE_DIR, '.activated')):
            return get_fallback_res()
        return False, f"System Error: {str(e)}"

def update_usage_on_sheet(email, count):
    service = get_sheet_service()
    if not service: return
    try:
        range_name = "Sheet1!A:H"
        result = service.spreadsheets().values().get(spreadsheetId=_SEC_S_ID, range=range_name).execute()
        rows = result.get('values', [])
        email_clean = email.strip().lower()
        for i, row in enumerate(rows):
            if i == 0: continue
            if len(row) > 1 and row[1].strip().lower() == email_clean:
                service.spreadsheets().values().update(
                    spreadsheetId=_SEC_S_ID,
                    range=f"Sheet1!E{i+1}",
                    valueInputOption="USER_ENTERED",
                    body={"values": [[count]]}
                ).execute()
                break
    except Exception as e:
        print(f"Update usage error: {e}")


SCOPES = [
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile',
    'openid'
]

def get_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_settings(data):
    current = get_settings()
    current.update(data)
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(current, f, indent=4)

def get_uploaded_videos():
    if os.path.exists(UPLOADED_VIDEOS_FILE):
        try:
            with open(UPLOADED_VIDEOS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def mark_video_uploaded(keyword, video_id):
    uploaded = get_uploaded_videos()
    uploaded[keyword] = {
        "video_id": video_id,
        "timestamp": time.time()
    }
    with open(UPLOADED_VIDEOS_FILE, 'w', encoding='utf-8') as f:
        json.dump(uploaded, f, indent=4)


def _profile_for_channel_index(channel_index):
    """Returns the channel profile id linked to a YouTube account slot.

    Profiles store ``channel_index`` (0-based slot). When the caller does not
    send an explicit profile we use this mapping so the guard still works for
    older clients.
    """
    if channel_index is None:
        return ''
    try:
        idx = int(channel_index)
    except (TypeError, ValueError):
        return ''
    settings = get_settings()
    for prof in (settings.get('channel_profiles') or []):
        if not isinstance(prof, dict):
            continue
        try:
            if int(prof.get('channel_index')) == idx:
                return (prof.get('id') or '').strip()
        except (TypeError, ValueError):
            continue
    return ''


def _wait_for_video_processing(service, video_id, timeout=180, interval=5):
    """Blocks until YouTube finishes processing a freshly uploaded video.

    YouTube only applies a custom thumbnail to a **Short** once the video has
    finished processing. Calling ``thumbnails().set`` earlier returns success
    but the thumbnail is silently discarded, which is why Shorts appeared to
    have no thumbnail while regular videos worked.

    Returns True when processing succeeded, False on timeout or error. The
    caller still attempts the thumbnail upload either way, so a slow video
    never blocks the whole upload.
    """
    if not video_id:
        return False

    deadline = time.time() + timeout
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        try:
            resp = service.videos().list(
                part='processingDetails,status',
                id=video_id
            ).execute()
            items = resp.get('items') or []
            if not items:
                print(f"[PROCESSING] {video_id}: video not visible yet (attempt {attempt})")
            else:
                details = items[0].get('processingDetails') or {}
                status = details.get('processingStatus', '')
                upload_status = (items[0].get('status') or {}).get('uploadStatus', '')
                print(f"[PROCESSING] {video_id}: {status or upload_status or 'unknown'} (attempt {attempt})")

                if status == 'succeeded':
                    return True
                if status in ('failed', 'terminated'):
                    print(f"[PROCESSING] {video_id}: processing {status}")
                    return False
                # Some uploads report uploadStatus=processed without details.
                if not status and upload_status == 'processed':
                    return True
        except Exception as e:
            print(f"[PROCESSING] {video_id}: check failed ({str(e)[:120]})")

        time.sleep(interval)

    print(f"[PROCESSING] {video_id}: timed out after {timeout}s; uploading thumbnail anyway")
    return False


def get_machine_id():
    """পিসির ইউনিক হার্ডওয়্যার আইডি বের করে (Windows এ একাধিক পদ্ধতিতে চেষ্টা করবে)"""
    try:
        import subprocess
        if os.name == 'nt': # Windows
            # প্রথম চেষ্টা: WMIC UUID
            try:
                cmd = 'wmic csproduct get uuid'
                uuid_str = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().split('\n')
                if len(uuid_str) > 1 and uuid_str[1].strip():
                    return uuid_str[1].strip()
            except: pass

            # দ্বিতীয় চেষ্টা: Registry MachineGuid (খুবই নির্ভরযোগ্য)
            try:
                import winreg
                registry = winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE)
                key = winreg.OpenKey(registry, r"SOFTWARE\Microsoft\Cryptography")
                value, _ = winreg.QueryValueEx(key, "MachineGuid")
                winreg.CloseKey(key)
                return value
            except: pass

            # তৃতীয় চেষ্টা: Disk Serial
            try:
                cmd = 'wmic diskdrive get serialnumber'
                serial = subprocess.check_output(cmd, shell=True).decode().split('\n')[1].strip()
                if serial: return f"DISK-{serial}"
            except: pass

        # Fallback for all OS
        import uuid
        return f"GEN-{str(uuid.getnode())}"
    except:
        return "ID-NOT-FOUND"

def check_user_license():
    """ইউজার এবং মেশিন অনুমোদিত কিনা তা চেক করে"""
    if session.get('is_activated'):
        last_check = session.get('last_activation_check', 0)
        # Fetch fresh data if more than 10 seconds have passed (allows fresh data on reload)
        if time.time() - last_check < 10: 
            return True, {
                "email": session.get('user_email'), 
                "quota": session.get('video_quota'),
                "used": session.get('video_used', 0),
                "expiry_date": session.get('expiry_date', ''),
                "expiry_time": session.get('expiry_time', '00:00')
            }
        else:
            success, res = verify_activation(session.get('user_email'))
            return success, res
            
    # সেশনে না থাকলে লোকাল ডট ফাইল চেক করা
    act_file = os.path.join(BASE_DIR, '.activated')
    if os.path.exists(act_file):
        try:
            with open(act_file, 'r') as f:
                saved_email = f.read().strip()
                if saved_email:
                    success, res = verify_activation(saved_email)
                    return success, res
        except: pass
        
    return False, "Not activated"

@app.route('/')
def index():
    authorized, result = check_user_license()
    if not authorized:
        return redirect(url_for('activate'))
    
    email = result['email']
    quota = result['quota']
    
    # Robust integer conversion for 'used'
    used_raw = result.get('used', 0)
    try:
        used = int(used_raw) if used_raw and str(used_raw).strip() else 0
    except (ValueError, TypeError):
        used = 0

    expiry_date = result.get('expiry_date', 'Lifetime')
    expiry_time = result.get('expiry_time', '')
    user_name = session.get('user_name', email.split('@')[0])
    
    return render_template('index.html', 
                         user_email=email, 
                         user_name=user_name,
                         video_quota=quota,
                         current_videos=used,
                         expiry_date=expiry_date,
                         expiry_time=expiry_time)


@app.route('/activate', methods=['GET', 'POST'])
def activate():
    if request.method == 'POST':
        try:
            data = request.get_json()
            email = data.get('email')
            user_name = data.get('name')
            remember = data.get('remember', False)
            if not email:
                return jsonify({"success": False, "error": "Email is required"})
            
            success, res = verify_activation(email, user_name)
            if success:
                if remember:
                    session.permanent = True
                return jsonify({"success": True})
            else:
                return jsonify({"success": False, "error": str(res)})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})

    # GET
    if session.get('is_activated'):
        return redirect(url_for('index'))
    return render_template('activation.html')


@app.route('/upload')
def upload_page():
    authorized, message = check_user_license()
    if not authorized:
        return redirect(url_for('index'))
    return render_template('upload.html')

@app.route('/logout')
def logout():
    """Clear session and remove local activation file"""
    session.clear()
    act_file = os.path.join(BASE_DIR, '.activated')
    if os.path.exists(act_file):
        try:
            os.remove(act_file)
        except: pass
    return redirect(url_for('activate'))

@app.route('/settings')
def settings_page():
    authorized, message = check_user_license()
    if not authorized:
        return redirect(url_for('index'))
    return render_template('settings.html', 
                           enable_elevenlabs=ENABLE_ELEVENLABS, 
                           enable_cartesia=ENABLE_CARTESIA,
                           enable_ai33pro=ENABLE_AI33PRO)

@app.route('/get_settings')
def get_settings_route():
    return jsonify(get_settings())

@app.route('/save_settings', methods=['POST'])
def save_settings_route():
    data = request.json
    save_settings(data)
    # Update keyword-asin.txt if keywords are provided
    if 'keywords_asin' in data:
        kw_file = os.path.join(PROJECT_ROOT, 'app_files', 'keyword-asin.txt')
        with open(kw_file, 'w', encoding='utf-8') as f:
            f.write(data['keywords_asin'])
    return jsonify({"success": True})


@app.route('/test_custom_provider', methods=['POST'])
def test_custom_provider_route():
    """Sends a tiny prompt to a custom provider so the user can verify it.

    Accepts the provider object straight from the settings form, so a provider
    can be tested before it is saved.
    """
    try:
        provider = request.json or {}
        if not provider.get('base_url'):
            return jsonify({"success": False, "error": "Base URL is required."}), 400
        if not provider.get('model'):
            return jsonify({"success": False, "error": "Model ID is required."}), 400

        keys = provider.get('api_keys') or []
        if isinstance(keys, str):
            keys = [k.strip() for k in keys.split('\n') if k.strip()]
        if not keys:
            return jsonify({"success": False, "error": "At least one API key is required."}), 400

        # Imported lazily: the pipeline module loads settings and heavy deps.
        import sys as _sys
        _app_dir = os.path.join(PROJECT_ROOT, 'app_files')
        if _app_dir not in _sys.path:
            _sys.path.insert(0, _app_dir)
        import amazon_video_maker

        started = time.time()
        reply = amazon_video_maker.call_custom_provider(
            provider, "Reply with exactly: OK", max_retries=1)
        elapsed = round(time.time() - started, 2)

        if reply:
            return jsonify({
                "success": True,
                "reply": reply[:300],
                "elapsed": elapsed,
                "endpoint": amazon_video_maker._normalize_chat_url(provider.get('base_url'))
                if (provider.get('api_type') or 'chat-completions') != 'gemini'
                else amazon_video_maker._normalize_gemini_url(
                    provider.get('base_url'), provider.get('model'), '***'),
            })
        return jsonify({
            "success": False,
            "error": "No response received. Check the API key, model ID and base URL "
                     "(see the terminal for the provider's error message).",
        }), 502
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# Active video generation subprocess reference
CURRENT_GENERATION_PROCESS = None

def kill_current_process():
    global CURRENT_GENERATION_PROCESS
    if CURRENT_GENERATION_PROCESS and CURRENT_GENERATION_PROCESS.poll() is None:
        try:
            pid = CURRENT_GENERATION_PROCESS.pid
            # On Windows, taskkill /F /T kills process and all its children (ffmpeg, edge-tts, etc.)
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
        except Exception as e:
            try:
                CURRENT_GENERATION_PROCESS.kill()
            except:
                pass
        CURRENT_GENERATION_PROCESS = None
        return True
    CURRENT_GENERATION_PROCESS = None
    return False

@app.route('/stop_process', methods=['POST'])
def stop_process_route():
    stopped = kill_current_process()
    return jsonify({"success": True, "stopped": stopped})

@app.route('/run_process')
def run_process():
    # বাটন ক্লিক করার সাথে সাথে রিকোয়েস্ট কনটেক্সটের ভেতরেই লাইসেন্স এবং কোটা রিড করছি
    authorized, result = check_user_license()
    quota = result.get('quota', 'unlimited') if isinstance(result, dict) else 'unlimited'
    
    # Capture user info for the final sync
    user_email = result.get('email') if isinstance(result, dict) else session.get('user_email')
    user_name = session.get('user_name', 'User')
    machine_id = get_machine_id()
    
    # Get initial used count from Google Sheet result - DONT USE SESSION AS IT MAY BE STALE
    # We force a fresh check via check_user_license which should have fresh data if 10s passed
    used_raw = result.get('used', 0) if isinstance(result, dict) else 0
    try:
        initial_used = int(used_raw) if used_raw and str(used_raw).strip() else 0
    except (ValueError, TypeError):
        initial_used = 0

    # IMPORTANT: read everything that needs the request context HERE.
    # The generator below runs lazily while the response is being streamed,
    # at which point Flask's request context is already gone. Touching
    # ``request`` inside it raises "Working outside of request context" and
    # kills the stream before the subprocess ever starts.
    settings = get_settings()
    shorts_mode = bool(settings.get('shorts_mode', False))
    profile_id = (request.args.get('profile') or settings.get('active_profile') or '').strip()

    def generate(is_auth, email, name, m_id, q, start_count, profile, shorts):
        global CURRENT_GENERATION_PROCESS
        session_video_count = 0 
        try:
            if not is_auth:
                yield f"data: [ERROR] Unauthorized access\n\n"
                return

            current_used = start_count
            if q != "unlimited":
                try:
                    if current_used >= int(q):
                        yield f"data: [QUOTA REACHED] You have reached your limit of {q} videos.\n\n"
                        yield f"data: __SESSION_COUNT__:{session_video_count}\n\n"
                        return
                except: pass

            yield f"data: [SYSTEM] License verified for {email}\n\n"
            yield f"data: [SYSTEM] Total Videos Created: {current_used}\n\n"
            yield f"data: [SYSTEM] Allowed Quota (Personal): {q}\n\n"
            yield "data: [SYSTEM] Connecting to backend...\n\n"
            
            # ভিডিও জেনারেশন প্রসেস শুরু
            import sys
            python_exe = sys.executable
            script_path = os.path.join(PROJECT_ROOT, 'app_files', 'amazon_video_maker.py')
            
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            
            shorts_arg = ["--shorts"] if shorts else []

            # Channel profile chosen on the home page (falls back to the saved one).
            profile_arg = ["--profile", profile] if profile else []
            if profile:
                print(f"[GENERATE] Using channel profile: {profile}")
            
            kill_current_process()
            process = subprocess.Popen(
                [python_exe, script_path, "--quota", str(q), "--used", str(current_used)]
                + shorts_arg + profile_arg,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1, 
                universal_newlines=True,
                encoding='utf-8',
                errors='replace',
                env=env
            )
            CURRENT_GENERATION_PROCESS = process
            print(f"[GENERATE] Subprocess started pid={process.pid} cmd={python_exe} {script_path}")
            
            for line in iter(process.stdout.readline, ''):
                if line:
                    if "__TERMINATE_NOW__" in line:
                        yield f"data: __SESSION_COUNT__:{session_video_count}\n\n"
                        break
                    yield f"data: {line.strip()}\n\n"
                    # Real-time Quota Update check: Look for success markers in script output
                    if "process finished for:" in line.lower():
                        try:
                            # Increment used count and update sheet immediately
                            current_used += 1
                            session_video_count += 1
                            update_usage_on_sheet(email, current_used)
                            
                            # Notify UI of the new count so it can update the progress bars
                            yield f"data: __SYNC_QUOTA__:{current_used}\n\n"
                            yield f"data: __SESSION_COUNT__:{session_video_count}\n\n"
                            
                            # NOTE: do not touch ``session`` here — the request
                            # context is gone while streaming. The client keeps
                            # its own copy via __SYNC_QUOTA__ and the next
                            # license check refreshes the server-side value.
                        except Exception as e:
                            print(f"Real-time sync error: {e}")
            
            process.stdout.close()
            process.wait()

        except Exception as e:
            print(f"[GENERATE] EXCEPTION: {e}")
            traceback.print_exc()
            yield f"data: [ERROR] {e}\n\n"
        finally:
            CURRENT_GENERATION_PROCESS = None
            yield "data: __DONE__\n\n"


    res = Response(generate(authorized, user_email, user_name, machine_id, quota, initial_used, profile_id, shorts_mode), mimetype='text/event-stream')
    res.headers['Cache-Control'] = 'no-cache'
    res.headers['X-Accel-Buffering'] = 'no'
    return res


@app.route('/preview_tts', methods=['POST'])
def preview_tts():
    # Optional: license check to be safe
    # authorized, result = check_user_license()
    # if not authorized: return jsonify({"success": False, "error": "Unauthorized"})

    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400
            
        service = data.get('service', 'edge')
        text = data.get('text', "Welcome to Amazon Tube pro. This is how I sound. Do you like it?")
        
        # Create a temporary file for the preview
        preview_dir = os.path.join(BASE_DIR, 'static', 'previews')
        if not os.path.exists(preview_dir):
            try:
                os.makedirs(preview_dir, exist_ok=True)
            except Exception as e:
                print(f"Error creating preview dir: {e}")
                return jsonify({"success": False, "error": f"Dir creation failed: {e}"})
            
        # Clear old previews
        for f in glob.glob(os.path.join(preview_dir, "*.mp3")):
            try:
                if time.time() - os.path.getmtime(f) > 300: # Remove files older than 5 mins
                    os.remove(f)
            except: pass

        filename = f"preview_{secrets.token_hex(4)}.mp3"
        output_path = os.path.join(preview_dir, filename)
        
        if service == 'edge':
            voice = data.get('voice', 'en-US-AndrewNeural')
            rate = data.get('edge_rate', '+0%')
            pitch = data.get('edge_pitch', '+0Hz')
            
            # Sanitize text
            text_clean = unicodedata.normalize('NFKD', text)
            for old, new in [('’', "'"), ('‘', "'"), ('`', "'"), ('“', '"'), ('”', '"'), ('–', '-'), ('—', '-'), ('™', ''), ('®', ''), ('©', ''), ('\xa0', ' ')]:
                text_clean = text_clean.replace(old, new)
            text_clean = text_clean.encode('ascii', 'ignore').decode('ascii').strip()
            
            async def run_tts_task():
                communicate = edge_tts.Communicate(text_clean or text, voice, rate=rate, pitch=pitch)
                await communicate.save(output_path)
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(run_tts_task())
                loop.close()
            except Exception as e:
                print(f"Async TTS Error: {e}")
                return jsonify({"success": False, "error": f"TTS task failed: {e}"})
        
        elif service == 'elevenlabs':
            api_key = data.get('elevenlabs_api_key')
            voice_id = data.get('elevenlabs_voice_id', 'pNInz6obpgnuMvYJZZ7t')
            if not api_key:
                return jsonify({"success": False, "error": "ElevenLabs API Key is required"})
            
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": api_key
            }
            payload = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
            }
            resp = requests.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(resp.content)
            else:
                return jsonify({"success": False, "error": f"ElevenLabs Error: {resp.text}"})

        elif service == 'cartesia':
            api_key = data.get('cartesia_api_key')
            voice_id = data.get('cartesia_voice_id', 'a0e9987c-56f7-4141-9fa0-81932f79c20b')
            model_id = data.get('cartesia_model_id', 'sonic-english')
            if not api_key:
                return jsonify({"success": False, "error": "Cartesia API Key is required"})

            url = "https://api.cartesia.ai/tts/bytes"
            headers = {
                "X-API-Key": api_key,
                "Cartesia-Version": "2024-06-10",
                "Content-Type": "application/json"
            }
            payload = {
                "model_id": model_id,
                "transcript": text,
                "voice": {
                    "mode": "id",
                    "id": voice_id
                },
                "output_format": {
                    "container": "mp3",
                    "bit_rate": 128000,
                    "sample_rate": 44100
                }
            }
            resp = requests.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(resp.content)
            else:
                return jsonify({"success": False, "error": f"Cartesia Error: {resp.text}"})

        elif service == 'ai33pro':
            api_key = data.get('ai33pro_api_key')
            voice_id = data.get('ai33pro_voice_id', 'Xb7hH8MSUJpSbSDYk0k2')
            model_id = data.get('ai33pro_model_id', 'eleven_multilingual_v2')
            if not api_key:
                return jsonify({"success": False, "error": "AI33Pro API Key is required"})
            
            url = f"https://api.ai33.pro/v1/text-to-speech/{voice_id}"
            headers = {
                "Content-Type": "application/json",
                "xi-api-key": api_key
            }
            payload = {
                "text": text,
                "model_id": model_id,
                "with_transcript": False
            }
            print(f"[DEBUG] AI33Pro Requesting: {url} with model {model_id}")
            resp = requests.post(url, json=payload, headers=headers)
            print(f"[DEBUG] AI33Pro Response Status: {resp.status_code}")
            print(f"[DEBUG] AI33Pro Response Body: {resp.text}")
            if resp.status_code == 200:
                res_data = resp.json()
                if res_data.get("success"):
                    task_id = res_data.get("task_id")
                    print(f"[DEBUG] AI33Pro Task ID: {task_id}")
                    # Poll for completion
                    check_url = f"https://api.ai33.pro/v1/task/{task_id}"
                    for i in range(120): # Increased to 120 seconds
                        c_resp = requests.get(check_url, headers={"xi-api-key": api_key})
                        if c_resp.status_code == 200:
                            c_data = c_resp.json()
                            status = c_data.get('status')
                            print(f"[DEBUG] AI33Pro Polling {i}: {status}")
                            if status == "done":
                                audio_url = c_data.get("metadata", {}).get("audio_url")
                                print(f"[DEBUG] AI33Pro Audio URL: {audio_url}")
                                if audio_url:
                                    a_resp = requests.get(audio_url)
                                    if a_resp.status_code == 200:
                                        with open(output_path, "wb") as f:
                                            f.write(a_resp.content)
                                        print(f"[DEBUG] AI33Pro Saved to {output_path}")
                                        break
                            elif status == "failed" or status == "error":
                                return jsonify({"success": False, "error": f"AI33Pro Task Failed: {c_data.get('error_message')}"})
                        time.sleep(1)
                else:
                    return jsonify({"success": False, "error": f"AI33Pro Error: {res_data.get('message')}"})
            else:
                return jsonify({"success": False, "error": f"AI33Pro HTTP Error: {resp.text}"})
        
        if not os.path.exists(output_path):
            return jsonify({"success": False, "error": "Audio file not generated"})
            
        return jsonify({"success": True, "audio_url": f"/static/previews/{filename}"})
    except Exception as e:
        print(f"Preview TTS Global Error: {e}")
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/static/previews/<path:filename>')
def serve_preview(filename):
    preview_dir = os.path.join(BASE_DIR, 'static', 'previews')
    return send_from_directory(preview_dir, filename)

# --- YouTube Logic ---

# Global variable for cached service
YOUTUBE_SERVICE_CACHE = {} # Cache per account index {index: service_object}
CURRENT_AUTH_INDEX = 0

def get_youtube_service(allow_manual_auth=True, index=None):
    global YOUTUBE_SERVICE_CACHE, CURRENT_AUTH_INDEX
    
    # Use specified index or current global index
    idx = index if index is not None else CURRENT_AUTH_INDEX
    
    # Ensure index is within range [0, 1, 2, 3]
    idx = max(0, min(idx, len(CLIENT_SECRETS_LIST) - 1))
    
    token_path = TOKEN_FILES_LIST[idx]
    secrets_path = CLIENT_SECRETS_LIST[idx]
    
    creds = None
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception as e:
            print(f"[AUTH ERROR] Account {idx+1} token error: {e}")
            creds = None
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"[AUTH ERROR] Account {idx+1} refresh failed: {e}")
                creds = None
                # A revoked/expired refresh token can never recover. Remove the
                # dead token so the UI offers a fresh sign-in instead of
                # retrying a slot that will always fail.
                if "invalid_grant" in str(e).lower() or "token has been expired" in str(e).lower():
                    try:
                        if os.path.exists(token_path):
                            os.remove(token_path)
                            print(f"[AUTH] Removed expired token for Account {idx+1}")
                    except Exception:
                        pass
                    YOUTUBE_SERVICE_CACHE.pop(idx, None)
        else:
            if not allow_manual_auth:
                return None
            
            if not os.path.exists(secrets_path):
                print(f"[CRITICAL] Account {idx+1} client secret missing: {secrets_path}")
                return None
            
            try:
                print(f"[AUTH] Starting flow for Account {idx+1} using {os.path.basename(secrets_path)}...")
                flow = InstalledAppFlow.from_client_secrets_file(secrets_path, SCOPES)
                creds = flow.run_local_server(port=0)
            except Exception as e:
                print(f"[AUTH ERROR] Account {idx+1} setup failed: {e}")
                return None
            
        if creds:
            with open(token_path, 'w') as token:
                token.write(creds.to_json())
        
        # Invalidate cache for this index if we re-authed or refreshed
        if idx in YOUTUBE_SERVICE_CACHE:
            del YOUTUBE_SERVICE_CACHE[idx]

    # A failed refresh leaves creds as None. Building a service from it used to
    # produce a broken client that failed later with
    # "'NoneType' object has no attribute 'before_request'".
    if not creds:
        YOUTUBE_SERVICE_CACHE.pop(idx, None)
        return None

    if idx not in YOUTUBE_SERVICE_CACHE:
        try:
            session_obj = AuthorizedSession(creds)
            adapter = RequestsHttpAdapter(session_obj)
            YOUTUBE_SERVICE_CACHE[idx] = build('youtube', 'v3', http=adapter, static_discovery=True)
            CURRENT_AUTH_INDEX = idx # Update global current index on success
        except Exception as e:
            print(f"[AUTH ERROR] YT Service Build Error (Idx {idx}): {e}")
            return None
    
    return YOUTUBE_SERVICE_CACHE[idx]

@app.route('/logout_youtube')
def logout_youtube():
    """Disconnects ONE channel (or all, when index is omitted).

    Previously this always deleted every token file, so switching accounts
    forced the user to re-authenticate every channel. Pass ?index=N to
    disconnect a single channel; omit it to disconnect all.
    """
    global YOUTUBE_SERVICE_CACHE

    raw_index = request.args.get('index')
    if raw_index is None:
        targets = list(range(len(TOKEN_FILES_LIST)))
    else:
        try:
            idx = int(raw_index)
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "Invalid index"}), 400
        if idx < 0 or idx >= len(TOKEN_FILES_LIST):
            return jsonify({"success": False, "error": "Index out of range"}), 400
        targets = [idx]

    removed = []
    for idx in targets:
        token_path = TOKEN_FILES_LIST[idx]
        if os.path.exists(token_path):
            try:
                os.remove(token_path)
                removed.append(idx + 1)
            except Exception as e:
                print(f"Error deleting token file: {e}")
        YOUTUBE_SERVICE_CACHE.pop(idx, None)

    print(f"[AUTH] Disconnected account(s): {removed or 'none'}")
    return jsonify({"success": True, "disconnected": removed})

@app.route('/channel_profiles')
def list_channel_profiles():
    """Returns the saved channel profiles plus the active one."""
    settings = get_settings()
    profiles = settings.get('channel_profiles') or []
    if not isinstance(profiles, list):
        profiles = []
    return jsonify({
        "profiles": [p for p in profiles if isinstance(p, dict) and p.get('id')],
        "active_profile": settings.get('active_profile', ''),
    })


@app.route('/set_active_profile', methods=['POST'])
def set_active_profile():
    """Remembers which profile the home page should use next time."""
    data = request.json or {}
    profile_id = (data.get('profile') or '').strip()
    save_settings({'active_profile': profile_id})
    return jsonify({"success": True, "active_profile": profile_id})


@app.route('/channels')
def list_channels():
    """Lists every configured channel slot and whether it is connected."""
    channels = []
    for idx in range(len(CLIENT_SECRETS_LIST)):
        token_path = TOKEN_FILES_LIST[idx]
        connected = os.path.exists(token_path)
        name = None
        channel_id = None
        needs_reauth = False

        if connected:
            try:
                service = get_youtube_service(allow_manual_auth=False, index=idx)
                if service:
                    resp = service.channels().list(part='snippet', mine=True).execute()
                    items = resp.get('items') or []
                    if items:
                        name = items[0]['snippet']['title']
                        channel_id = items[0]['id']
                else:
                    # The token exists but could not be used.
                    needs_reauth = True
            except Exception as e:
                msg = str(e).lower()
                print(f"[CHANNELS] Could not read channel {idx + 1}: {str(e)[:120]}")
                # A revoked/expired refresh token can never recover — remove it
                # so the UI offers a fresh sign-in instead of a dead slot.
                if "invalid_grant" in msg or "token has been expired" in msg:
                    try:
                        if os.path.exists(token_path):
                            os.remove(token_path)
                    except Exception:
                        pass
                    YOUTUBE_SERVICE_CACHE.pop(idx, None)
                    connected = False
                    needs_reauth = True

        channels.append({
            "index": idx,
            "label": f"Account {idx + 1}",
            "connected": connected,
            "name": name,
            "channel_id": channel_id,
            "has_secret": os.path.exists(CLIENT_SECRETS_LIST[idx]),
            "needs_reauth": needs_reauth,
        })

    return jsonify({
        "channels": channels,
        "current_index": CURRENT_AUTH_INDEX,
    })


@app.route('/set_channel', methods=['POST'])
def set_channel():
    """Selects the active channel without logging out of the others."""
    global CURRENT_AUTH_INDEX
    data = request.json or {}
    try:
        idx = int(data.get('index'))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid index"}), 400

    if idx < 0 or idx >= len(CLIENT_SECRETS_LIST):
        return jsonify({"success": False, "error": "Index out of range"}), 400

    service = get_youtube_service(allow_manual_auth=False, index=idx)
    if not service:
        return jsonify({
            "success": False,
            "error": f"Account {idx + 1} is not connected yet."
        }), 400

    CURRENT_AUTH_INDEX = idx
    print(f"[AUTH] Active channel switched to Account {idx + 1}")
    return jsonify({"success": True, "current_index": idx})


@app.route('/check_auth')
def check_auth():
    """Reports the ACTIVE channel's auth state (not always slot 1).

    This endpoint must never raise: the upload page calls it on every load, so
    an expired token used to produce an unhandled 500 and the page never
    finished loading. Any failure is reported as a normal JSON response.
    """
    idx = CURRENT_AUTH_INDEX
    token_path = TOKEN_FILES_LIST[idx]
    auth_exists = os.path.exists(token_path)
    channel_name = "Auth Needed"
    error_msg = None

    if auth_exists:
        try:
            # Pass False to avoid opening browser during a background check
            service = get_youtube_service(allow_manual_auth=False, index=idx)
            if service:
                response = service.channels().list(part='snippet', mine=True).execute()
                items = response.get('items') or []
                channel_name = items[0]['snippet']['title'] if items else "Channel Not Found"
            else:
                auth_exists = False
        except Exception as e:
            error_msg = str(e)
            lowered = error_msg.lower()
            print(f"Auth Check Error: {error_msg[:160]}")

            # A revoked/expired refresh token can never recover — drop it so the
            # UI offers a fresh sign-in instead of retrying forever.
            if "invalid_grant" in lowered or "token has been expired" in lowered:
                try:
                    if os.path.exists(token_path):
                        os.remove(token_path)
                except Exception:
                    pass
                auth_exists = False
                channel_name = "Auth Needed"
            elif "wrong_version_number" in lowered or "ssl" in lowered:
                # Network problem: keep the token, surface the specific error.
                channel_name = "Network/SSL Error"
            else:
                auth_exists = False
                channel_name = "Auth Needed"

    return jsonify({
        "authenticated": auth_exists,
        "channel_name": channel_name,
        "error": error_msg,
        "index": idx,
    })

@app.route('/get_playlists')
def get_playlists():
    try:
        service = get_youtube_service()
        if not service:
            return jsonify([{"id": "", "title": "-- None --"}])
        request_pl = service.playlists().list(part='snippet', mine=True, maxResults=50)
        response = request_pl.execute()
        playlists = [{"id": "", "title": "-- None --"}]
        for item in response.get('items', []):
            playlists.append({"id": item['id'], "title": item['snippet']['title']})
        return jsonify(playlists)
    except Exception as e:
        print(f"[PLAYLISTS] Could not load playlists: {str(e)[:120]}")
        return jsonify([{"id": "", "title": "-- None --"}])

@app.route('/login')
def login():
    if not os.path.exists(CLIENT_SECRETS_FILE):
        return jsonify({"error": "client_secrets.json missing"}), 404
    
    try:
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        
        with open(LOGIN_TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
            
        # Clear session to force re-fetch user info and sync to WP
        session.pop('user_email', None)
        session.pop('user_name', None)
        session.pop('wp_synced', None)
        
        return jsonify({"authenticated": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/authenticate')
def authenticate():
    """Authenticates a specific channel slot.

    Pass ?index=N to connect slot N (0-based). Without it, the first slot that
    is not yet connected is used, so repeated logins fill slots 1, 2, 3, 4 in
    order instead of overwriting slot 1 every time.
    """
    global CURRENT_AUTH_INDEX

    raw_index = request.args.get('index')
    if raw_index is not None:
        try:
            idx = int(raw_index)
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid index"}), 400
        if idx < 0 or idx >= len(CLIENT_SECRETS_LIST):
            return jsonify({"error": "Index out of range"}), 400
    else:
        # First free slot, falling back to the current one when all are taken.
        idx = next((i for i, t in enumerate(TOKEN_FILES_LIST) if not os.path.exists(t)),
                   CURRENT_AUTH_INDEX)

    secrets_path = CLIENT_SECRETS_LIST[idx]
    token_path = TOKEN_FILES_LIST[idx]

    if not os.path.exists(secrets_path):
        return jsonify({"error": f"client_secrets_{idx + 1}.json missing"}), 404

    try:
        # Clear this slot's token to force a fresh login for this channel only.
        if os.path.exists(token_path):
            try: os.remove(token_path)
            except: pass
        YOUTUBE_SERVICE_CACHE.pop(idx, None)

        print(f"[AUTH] Starting login for Account {idx + 1} "
              f"({os.path.basename(secrets_path)})")

        # Explicitly allow manual auth for this specific slot.
        service = get_youtube_service(allow_manual_auth=True, index=idx)
        if service:
            try:
                resp = service.channels().list(part='snippet', mine=True).execute()
                items = resp.get('items') or []
                name = items[0]['snippet']['title'] if items else "Unknown"
                CURRENT_AUTH_INDEX = idx
                print(f"[AUTH] Account {idx + 1} connected as '{name}'")
                return jsonify({
                    "authenticated": True,
                    "index": idx,
                    "channel_name": name,
                })
            except Exception as ve:
                print(f"Post-auth verification failed: {ve}")
                return jsonify({"error": f"Auth completed but verification failed: {str(ve)}"}), 401

        return jsonify({"error": "Auth failed. Could not initialize YouTube service."}), 401
    except Exception as e:
        print(f"Auth Route Error: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500

@app.route('/list_videos')
def list_videos():
    folders = []
    uploaded_data = get_uploaded_videos()

    # Optional channel filter. ``?profile=smart_picks`` returns only the videos
    # that were generated for that channel profile. ``?profile=__unassigned__``
    # returns videos with no channel tag (older generations).
    profile_filter = (request.args.get('profile') or '').strip()
    show_unassigned = profile_filter == '__unassigned__'

    # Load the duration cache once per request instead of shelling out to
    # ffprobe for every video (that was the main cause of the slow page).
    duration_cache = _load_duration_cache()
    cache_dirty = False

    if os.path.exists(CREATED_FILES_DIR):
        for keyword_dir in os.listdir(CREATED_FILES_DIR):
            k_path = os.path.join(CREATED_FILES_DIR, keyword_dir)
            if os.path.isdir(k_path):
                # Search for video, metadata, and thumb
                video_files = [f for f in os.listdir(k_path) if f.endswith('.mp4') and 'final' in f]
                if not video_files: # Fallback to any mp4 if 'final' not in name
                    video_files = [f for f in os.listdir(k_path) if f.endswith('.mp4')]
                
                has_video = len(video_files) > 0
                has_metadata = os.path.exists(os.path.join(k_path, 'metadata.json')) or os.path.exists(os.path.join(k_path, 'yt_title.txt'))
                # Landscape ({keyword}.jpg / thumbnail.jpg) or Shorts ({keyword}_shorts.jpg)
                short_thumb_name = f'{keyword_dir}_shorts.jpg'
                has_thumb = (os.path.exists(os.path.join(k_path, 'thumbnail.jpg'))
                             or os.path.exists(os.path.join(k_path, f'{keyword_dir}.jpg'))
                             or os.path.exists(os.path.join(k_path, short_thumb_name)))
                is_shorts = os.path.exists(os.path.join(k_path, short_thumb_name))
                
                yt_title = keyword_dir # Fallback
                file_size = "0 MB"
                duration = "00:00"
                v_name = ""

                if has_video:
                    v_filename = video_files[0]
                    v_name = v_filename
                    full_v_path = os.path.join(k_path, v_filename)
                    # Size
                    size_bytes = os.path.getsize(full_v_path)
                    file_size = f"{size_bytes / (1024*1024):.1f} MB"

                    # Duration — served from the cache when the file is unchanged.
                    cached = duration_cache.get(keyword_dir)
                    if cached and cached.get('mtime') == size_bytes:
                        duration = cached.get('duration', '00:00')
                    else:
                        duration = _probe_duration(full_v_path)
                        duration_cache[keyword_dir] = {
                            'mtime': size_bytes,
                            'duration': duration,
                        }
                        cache_dirty = True

                # Read metadata.json once and reuse it for the title and the
                # channel tag (it used to be opened twice per video).
                meta_file = os.path.join(k_path, 'metadata.json')
                meta_data = {}
                if os.path.exists(meta_file):
                    try:
                        with open(meta_file, 'r', encoding='utf-8') as f:
                            meta_data = json.load(f)
                    except Exception:
                        meta_data = {}

                if has_metadata:
                    if meta_data:
                        yt_title = meta_data.get('title', keyword_dir)
                    else:
                        try:
                            with open(os.path.join(k_path, 'yt_title.txt'), 'r', encoding='utf-8') as f:
                                yt_title = f.read().strip()
                        except Exception:
                            pass

                # Channel tag written by the generator.
                video_profile = (meta_data.get('channel_profile') or '').strip()
                video_channel_name = (meta_data.get('channel_name') or '').strip()

                # Apply the channel filter.
                if profile_filter:
                    if show_unassigned:
                        if video_profile:
                            continue
                    elif video_profile != profile_filter:
                        continue

                folders.append({
                    "keyword": keyword_dir,
                    "yt_title": yt_title,
                    "has_video": has_video,
                    "has_metadata": has_metadata,
                    "has_thumb": has_thumb,
                    "is_shorts": is_shorts,
                    "has_custom_bg": os.path.exists(os.path.join(k_path, 'custom_bg.png')),
                    "has_custom_prod": os.path.exists(os.path.join(k_path, 'custom_prod.png')),
                    "video_path": video_files[0] if has_video else "",
                    "video_name": v_name,
                    "file_size": file_size,
                    "duration": duration,
                    "is_uploaded": keyword_dir in uploaded_data,
                    "channel_profile": video_profile,
                    "channel_name": video_channel_name,
                })

    # Persist any newly probed durations so the next load is instant.
    if cache_dirty:
        _save_duration_cache(duration_cache)

    return jsonify(folders)


# --- Duration cache -------------------------------------------------------
# Probing every video with ffprobe on each page load took several seconds for
# a large library. Durations are cached by keyword and invalidated when the
# video file size changes.
DURATION_CACHE_FILE = os.path.join(BASE_DIR, 'duration_cache.json')
_duration_cache_lock = threading.Lock()


def _load_duration_cache():
    """Reads the duration cache from disk (empty dict when missing/corrupt)."""
    try:
        if os.path.exists(DURATION_CACHE_FILE):
            with open(DURATION_CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception as e:
        print(f"[CACHE] Could not read duration cache: {e}")
    return {}


def _save_duration_cache(cache):
    """Writes the duration cache to disk."""
    try:
        with _duration_cache_lock:
            with open(DURATION_CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cache, f, indent=2)
    except Exception as e:
        print(f"[CACHE] Could not write duration cache: {e}")


def _probe_duration(video_path):
    """Returns the video duration as MM:SS, or 'N/A' when it cannot be read."""
    try:
        import subprocess
        ffprobe_bin = "/opt/homebrew/bin/ffprobe" if os.path.exists("/opt/homebrew/bin/ffprobe") else "ffprobe"
        cmd = [ffprobe_bin, "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", video_path]
        dur_sec = float(subprocess.check_output(cmd, timeout=10).decode().strip())
        mins = int(dur_sec // 60)
        secs = int(dur_sec % 60)
        return f"{mins:02d}:{secs:02d}"
    except Exception:
        return "N/A"

@app.route('/thumbnail/<keyword>')
def get_thumbnail(keyword):
    """ভিডিও থাম্বনেইল সার্ভ করে (Shorts হলে 9:16 ভার্সন আগে)"""
    k_path = os.path.join(CREATED_FILES_DIR, keyword)

    # Shorts thumbnails take priority when they exist
    shorts_thumb = f"{keyword}_shorts.jpg"
    if os.path.exists(os.path.join(k_path, shorts_thumb)):
        return send_from_directory(k_path, shorts_thumb)

    # Try {keyword}.jpg first, then fallback to thumbnail.jpg
    named_thumb = f"{keyword}.jpg"
    thumb_path = os.path.join(k_path, named_thumb)
    
    if os.path.exists(thumb_path):
        return send_from_directory(k_path, named_thumb)
    
    fallback_thumb = 'thumbnail.jpg'
    if os.path.exists(os.path.join(k_path, fallback_thumb)):
        return send_from_directory(k_path, fallback_thumb)
        
    return "Not Found", 404

@app.route('/video/<keyword>')
def get_video(keyword):
    """ভিডিও ফাইল স্ট্রিম/প্লে করার জন্য সার্ভ করে"""
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    if not os.path.exists(k_path):
        return "Not Found", 404
    video_files = [f for f in os.listdir(k_path) if f.lower().endswith(('.mp4', '.mkv', '.mov', '.webm'))]
    if not video_files:
        return "Video Not Found", 404
    exact_name = f"{keyword}.mp4"
    selected_video = exact_name if exact_name in video_files else video_files[0]
    return send_from_directory(k_path, selected_video)

@app.route('/get_metadata')
def get_metadata():
    keyword = request.args.get('keyword')
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    meta_path = os.path.join(k_path, 'metadata.json')
    if os.path.exists(meta_path):
        with open(meta_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            data['success'] = True
            return jsonify(data)
    
    # Try individual files if json missing
    if os.path.exists(k_path):
        try:
            with open(os.path.join(k_path, "yt_title.txt"), "r", encoding="utf-8") as f: t = f.read().strip()
            with open(os.path.join(k_path, "yt_description.txt"), "r", encoding="utf-8") as f: d = f.read().strip()
            with open(os.path.join(k_path, "yt_tags.txt"), "r", encoding="utf-8") as f: ts = f.read().strip()
            return jsonify({"success": True, "title": t, "description": d, "tags": ts})
        except: pass
        
    return jsonify({"success": True, "title": keyword, "description": "", "tags": ""})

@app.route('/bg_list')
def get_bg_list():
    bg_dir = os.path.join(PROJECT_ROOT, 'app_files', 'bg_img')
    files = []
    if os.path.exists(bg_dir):
        files = [f for f in os.listdir(bg_dir) if f.lower().endswith(('.jpg', '.png', '.jpeg'))]
    return jsonify(files)

@app.route('/bg_image/<filename>')
def serve_bg_image(filename):
    bg_dir = os.path.join(PROJECT_ROOT, 'app_files', 'bg_img')
    return send_from_directory(bg_dir, filename)

@app.route('/save_metadata', methods=['POST'])
def save_metadata():
    data = request.json
    keyword = data.get('keyword')
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    meta_path = os.path.join(k_path, 'metadata.json')
    
    if os.path.exists(k_path):
        meta = {}
        if os.path.exists(meta_path):
            with open(meta_path, 'r', encoding='utf-8') as f: meta = json.load(f)
        
        meta['title'] = data.get('title', meta.get('title', ''))
        meta['description'] = data.get('description', meta.get('description', ''))
        meta['tags'] = data.get('tags', meta.get('tags', ''))
        
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=4, ensure_ascii=False)
            
        with open(os.path.join(k_path, "yt_title.txt"), "w", encoding="utf-8") as f: f.write(meta['title'])
        with open(os.path.join(k_path, "yt_description.txt"), "w", encoding="utf-8") as f: f.write(meta['description'])
        with open(os.path.join(k_path, "yt_tags.txt"), "w", encoding="utf-8") as f: f.write(meta['tags'])
            
        return jsonify({"success": True})
    return jsonify({"success": False, "error": "Folder not found"})

@app.route('/remove_custom_bg', methods=['POST'])
def remove_custom_bg():
    data = request.json or request.form
    keyword = data.get('keyword')
    if not keyword:
        return jsonify({"success": False, "error": "Folder keyword required"}), 400
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    cb = os.path.join(k_path, 'custom_bg.png')
    if os.path.exists(cb):
        try:
            os.remove(cb)
            return jsonify({"success": True, "removed": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
    return jsonify({"success": True, "removed": False})

@app.route('/remove_custom_prod', methods=['POST'])
def remove_custom_prod():
    data = request.json or request.form
    keyword = data.get('keyword')
    if not keyword:
        return jsonify({"success": False, "error": "Folder keyword required"}), 400
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    cp = os.path.join(k_path, 'custom_prod.png')
    if os.path.exists(cp):
        try:
            os.remove(cp)
            return jsonify({"success": True, "removed": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
    return jsonify({"success": True, "removed": False})

@app.route('/edit_thumbnail', methods=['POST'])
def edit_thumbnail():
    data = request.form
    keyword = data.get('keyword')
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    if not os.path.exists(k_path): return "Folder not found", 404

    remove_custom = data.get('remove_custom_bg') == 'true'
    cb = os.path.join(k_path, 'custom_bg.png')
    if remove_custom and os.path.exists(cb):
        try:
            os.remove(cb)
        except Exception as e:
            print(f"Error removing custom_bg: {e}")

    remove_prod = data.get('remove_custom_prod') == 'true'
    cp = os.path.join(k_path, 'custom_prod.png')
    if remove_prod and os.path.exists(cp):
        try:
            os.remove(cp)
        except Exception as e:
            print(f"Error removing custom_prod: {e}")

    bg_path = None
    if 'bg_file' in request.files and request.files['bg_file'].filename != '':
        bg_path = cb
        request.files['bg_file'].save(bg_path)
    
    # Check for selected background from gallery
    selected_bg = data.get('selected_bg')
    if not bg_path and selected_bg:
        bg_path = os.path.join(PROJECT_ROOT, 'app_files', 'bg_img', selected_bg)

    prod_path = None
    if 'prod_file' in request.files and request.files['prod_file'].filename != '':
        prod_path = cp
        request.files['prod_file'].save(prod_path)
        
        # Check if background removal is requested (default off)
        rmbg = data.get('rmbg') == 'true'
        if rmbg:
            try:
                from rembg import remove, new_session
                # Get selected model from settings or fallback to 'birefnet-general'
                settings = get_settings()
                selected_model = settings.get('rembg_model', 'birefnet-general')
                session = new_session(selected_model)
                with open(prod_path, 'rb') as i: 
                    input_data = i.read()
                    # Disabling alpha_matting or tuning it significantly to avoid trimming subject edges
                    output_data = remove(
                        input_data, 
                        session=session,
                        alpha_matting=False
                    )
                with open(prod_path, 'wb') as o: 
                    o.write(output_data)
            except Exception as e:
                print(f"Rembg error: {e}")
    
    if not bg_path:
        cb = os.path.join(k_path, 'custom_bg.png')
        bg_path = cb if os.path.exists(cb) else os.path.join(PROJECT_ROOT, 'app_files', 'bg_img', 'bg.jpg')
    if not prod_path:
        cp = os.path.join(k_path, 'custom_prod.png')
        if os.path.exists(cp): prod_path = cp
        else:
            img_files = glob.glob(os.path.join(k_path, "*.jpg")) + glob.glob(os.path.join(k_path, "*.png"))
            # Exclude both thumbnail.jpg and {keyword}.jpg from being picked as product image
            prod_path = next((f for f in img_files if 'thumbnail' not in f and f'{keyword}.jpg' not in os.path.basename(f) and 'custom_bg' not in f), None)

    settings = get_settings()
    try:
        import json
        params = {
            "bg_overlay_color": data.get('bg_overlay_color', settings.get('thumb_overlay_color', '#000000')),
            "bg_overlay_opacity": float(data.get('bg_overlay_opacity', settings.get('thumb_overlay_opacity', 0.4))),
            "bg_blur": float(data.get('bg_blur', settings.get('thumb_bg_blur', 15))),
            "text_colors": json.loads(data.get('text_colors', json.dumps([
                settings.get('thumb_text_top', '#facc15'),
                settings.get('thumb_text_bot', '#FFFFFF')
            ]))),
            "text_bg_color": data.get('text_bg_color', settings.get('thumb_text_bg_color', '#1e293b')),
            "text_bg_opacity": float(data.get('text_bg_opacity', settings.get('thumb_text_bg_opacity', 0.9))),
            "glow_color": data.get('glow_color', settings.get('thumb_glow_color', '#FFFFFF')),
            "glow_radius_mult": float(data.get('glow_radius_mult', settings.get('thumb_glow_radius', 1.0))),
            "glow_opacity": float(data.get('glow_opacity', settings.get('thumb_glow_opacity', 0.8))),
            "product_x_offset": float(data.get('product_x_offset', 0)),
            "product_y_offset": float(data.get('product_y_offset', 0)),
            "product_scale_mult": float(data.get('product_scale_mult', 1.0)),
            "font_name": data.get('font_name', settings.get('thumb_font', 'Roboto-Bold.ttf'))
        }
    except Exception as e:
        print(f"Params error: {e}")
        return f"Invalid params: {str(e)}", 400

    temp_thumb = os.path.join(k_path, 'temp_thumb_preview.png')
    # Remove old temp if exists to ensure we see a fresh one
    if os.path.exists(temp_thumb):
        try: os.remove(temp_thumb)
        except: pass
    
    # Text source priority: custom_title > yt_title.txt > keyword
    title = data.get('custom_title')
    if not title:
        t_file = os.path.join(k_path, 'yt_title.txt')
        if os.path.exists(t_file):
            with open(t_file, 'r', encoding='utf-8') as f: title = f.read().strip()
        else:
            title = keyword

    try:
        settings_data = get_settings()
        thumb_method = settings_data.get('thumbnail_method', 'standard')
        
        # Format title based on thumb_use_top and thumb_use_year
        formatted_title = thumbnail_generator.format_thumbnail_title(
            title,
            use_top=settings_data.get('thumb_use_top', True),
            use_year=settings_data.get('thumb_use_year', True),
            year=str(settings_data.get('year', '2026'))
        )
        
        generated = False
        if thumb_method == 'brush_badge':
            print("[THUMBNAIL] Using High-CTR Brush & Badge generator for edit_thumbnail...")
            try:
                bg_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app_files', 'bg_img')
                generated = thumbnail_generator.generate_brush_badge_thumbnail(
                    product_image_paths=prod_path,
                    title_text=title,
                    output_path=temp_thumb,
                    bg_folder=bg_dir,
                    bg_path=bg_path,
                    model_name=settings_data.get('rembg_model', 'birefnet-general'),
                    year=str(settings_data.get('year', '2026')),
                    font_name=params.get('font_name', 'BebasNeue Bold.ttf')
                )
            except Exception as bb_err:
                print(f"[WARNING] High-CTR Brush Badge edit_thumbnail failed: {bb_err}. Falling back to standard canvas generator.")

        elif thumb_method == 'google_labs':
            print("[THUMBNAIL] Using Google Labs Playwright generator for edit_thumbnail...")
            try:
                import google_labs_thumbnail
                generated = google_labs_thumbnail.generate_google_labs_thumbnail(
                    keyword_folder_path=k_path,
                    output_path=temp_thumb,
                    title_text=formatted_title
                )
            except Exception as gl_err:
                print(f"[WARNING] Google Labs edit_thumbnail failed: {gl_err}. Falling back to standard canvas generator.")

        elif thumb_method == 'avatar_canvas':
            print("[THUMBNAIL] Using Avatar Canvas generator for edit_thumbnail...")
            try:
                prod_imgs = [prod_path] if prod_path and os.path.exists(prod_path) else []
                if os.path.exists(k_path):
                    for f in sorted(os.listdir(k_path)):
                        full_f = os.path.join(k_path, f)
                        if f.lower().endswith(('.jpg', '.png', '.jpeg', '.webp')) and not f.startswith('temp_') and not f.startswith(f'{keyword}.') and full_f != prod_path:
                            prod_imgs.append(full_f)
                
                avatar_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app_files', 'avatars')
                bg_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app_files', 'bg_img')

                generated = thumbnail_generator.generate_avatar_thumbnail(
                    product_image_paths=prod_imgs,
                    title_text=formatted_title,
                    output_path=temp_thumb,
                    avatar_folder=avatar_dir,
                    bg_folder=bg_dir,
                    bg_path=bg_path,
                    bg_overlay_color=params.get('bg_overlay_color', '#000000'),
                    bg_overlay_opacity=params.get('bg_overlay_opacity', 0.35),
                    bg_blur=params.get('bg_blur', 15),
                    text_colors=[params.get('text_color_top', '#FFFFFF'), params.get('text_color_bot', '#FFFFFF')],
                    text_bg_color=params.get('text_bg_color', '#000000'),
                    text_bg_opacity=params.get('text_bg_opacity', 0.85),
                    glow_color=params.get('glow_color', '#77bef0'),
                    glow_radius_mult=params.get('glow_radius_mult', 1.0),
                    glow_opacity=params.get('glow_opacity', 0.6),
                    font_name=params.get('font_name', 'Roboto_Condensed-Bold.ttf'),
                    model_name=settings_data.get('rembg_model', 'birefnet-general'),
                    show_year_badge=settings_data.get('thumb_use_year', True),
                    year_text=settings_data.get('year', '2026'),
                    year_badge_color=settings_data.get('thumb_year_bg_color', '#16a34a'),
                    year_badge_text_color=settings_data.get('thumb_year_text_color', '#ffffff')
                )
            except Exception as av_err:
                print(f"[WARNING] Avatar Canvas edit_thumbnail failed: {av_err}. Falling back to standard canvas generator.")

        if not generated:
            thumbnail_generator.generate_thumbnail(
                product_image_path=prod_path,
                title_text=formatted_title,
                output_path=temp_thumb,
                bg_path=bg_path,
                remove_bg=data.get('rmbg') == 'true' if 'prod_file' in request.files else True,
                **params
            )
        if os.path.exists(temp_thumb):
            return send_file(temp_thumb, mimetype='image/png')
        else:
            return "Thumbnail file not generated", 500
    except Exception as e:
        print(f"Generation error: {e}")
        return f"Generation failed: {str(e)}", 500

@app.route('/save_thumbnail', methods=['POST'])
def save_thumbnail():
    data = request.json
    keyword = data.get('keyword')
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    temp_thumb = os.path.join(k_path, 'temp_thumb_preview.png')
    final_thumb = os.path.join(k_path, f'{keyword}.jpg') # Use {keyword}.jpg as new standard
    
    if os.path.exists(temp_thumb):
        from PIL import Image
        img = Image.open(temp_thumb).convert('RGB')
        img.save(final_thumb, 'JPEG', quality=95)
        # Also sync to files_created root if needed, but usually it's in kw folder
        # The display logic uses /thumbnail/<keyword> which we already updated
        return jsonify({"success": True})
    return jsonify({"success": False, "error": "Preview missing"})

@app.route('/upload_progress/<keyword>')
def get_upload_progress(keyword):
    return jsonify({"progress": UPLOAD_PROGRESS.get(keyword, 0)})

import glob
@app.route('/upload_video', methods=['POST'])
def upload_video():
    authorized, message = check_user_license()
    if not authorized:
        return jsonify({"error": "License required"}), 403

    data = request.json
    keyword = data.get('keyword')
    privacy = data.get('privacy', 'unlisted')
    playlist_id = data.get('playlist_id', '')
    publish_at = data.get('publish_at', '') # ISO format
    
    try:
        k_path = os.path.join(CREATED_FILES_DIR, keyword)
        if not os.path.exists(k_path):
            return jsonify({"error": f"Folder not found: {keyword}"}), 404

        # Find Video
        video_files = [f for f in os.listdir(k_path) if f.endswith('.mp4')]
        video_file = next((f for f in video_files if 'final' in f), None)
        if not video_file and video_files:
            video_file = video_files[0]
            
        if not video_file: return jsonify({"error": "Video file not found"}), 404
        
        # Read Metadata
        meta_file = os.path.join(k_path, 'metadata.json')
        meta = {}
        if os.path.exists(meta_file):
            try:
                with open(meta_file, 'r', encoding='utf-8') as f:
                    meta = json.load(f)
            except: pass
        
        if not meta:
            # Fallback to text files
            try:
                title_f = os.path.join(k_path, 'yt_title.txt')
                desc_f = os.path.join(k_path, 'yt_description.txt')
                tags_f = os.path.join(k_path, 'yt_tags.txt')
                
                if os.path.exists(title_f):
                    with open(title_f, 'r', encoding='utf-8') as f: meta['title'] = f.read().strip()
                if os.path.exists(desc_f):
                    with open(desc_f, 'r', encoding='utf-8') as f: meta['description'] = f.read().strip()
                if os.path.exists(tags_f):
                    with open(tags_f, 'r', encoding='utf-8') as f: meta['tags'] = f.read().strip()
            except: pass

        # Prepare Body
        title = meta.get('title') or keyword
        description = meta.get('description') or ""
        raw_tags = meta.get('tags') or ""

        # --- Channel guard -------------------------------------------------
        # A video generated for one channel must never be published to another.
        # The check is a single dict lookup on metadata we already loaded, so it
        # costs nothing measurable compared to the upload itself.
        video_profile = (meta.get('channel_profile') or '').strip()
        if video_profile:
            requested_profile = (data.get('profile') or '').strip()
            if not requested_profile:
                # Fall back to the profile linked to the target channel slot.
                requested_profile = _profile_for_channel_index(data.get('channel_index'))

            if requested_profile and requested_profile != video_profile:
                video_channel = meta.get('channel_name') or video_profile
                settings = get_settings()
                profiles = settings.get('channel_profiles') or []
                target = next((p for p in profiles if p.get('id') == requested_profile), None)
                target_name = (target or {}).get('name') or requested_profile
                print(f"[UPLOAD BLOCKED] '{keyword}' belongs to '{video_channel}' "
                      f"but upload was requested for '{target_name}'")
                return jsonify({
                    "success": False,
                    "error": (
                        f"This video was created for the '{video_channel}' channel. "
                        f"Switch to that channel before uploading, or regenerate it "
                        f"for '{target_name}'."
                    ),
                    "video_channel": video_channel,
                    "video_profile": video_profile,
                    "requested_profile": requested_profile,
                }), 409

        if isinstance(raw_tags, str):
            # Split by comma, newline, or semicolon
            tags_list = [t.strip() for t in re.split(r'[,\n;]', raw_tags) if t.strip()]
        elif isinstance(raw_tags, list):
            tags_list = [str(t).strip() for t in raw_tags if str(t).strip()]
        else:
            tags_list = []

        # Sanitize and limit tags (YouTube 500 char limit total)
        tags = []
        total_len = 0
        seen_tags = set()
        for t in tags_list:
            # YouTube tags cannot have < or >
            t = re.sub(r'[<>\n\r\t]', '', t)
            # Remove any characters that aren't letters, numbers, spaces, or dots/dashes
            t = re.sub(r'[^a-zA-Z0-9\s\.\-]', ' ', t)
            t = " ".join(t.split()) # Clean double spaces
            
            if not t: continue
            if not any(c.isalnum() for c in t): continue # Must have at least one letter/number
            if t.lower() in seen_tags: continue
            if len(t) > 100: t = t[:100].strip()
            
            # YouTube API 500 characters limit includes all tags and commas joining them
            if total_len + len(t) + len(tags) <= 470 and len(tags) < 45: 
                tags.append(t)
                total_len += len(t)
                seen_tags.add(t.lower())
            else:
                break

        print(f"[UPLOAD] Keyword: {keyword} | Tags Count: {len(tags)} | Total Tags Length: {total_len + max(0, len(tags)-1)}")

        # Final sanitization for Title/Description (YouTube rejects < >)
        title = re.sub(r'[<>]', '', title)
        description = re.sub(r'[<>]', '', description)

        body = {
            'snippet': {
                'title': title[:100], 
                'description': description[:5000],
                'tags': tags,
                'categoryId': '22'
            },
            'status': {
                'privacyStatus': privacy,
                'selfDeclaredMadeForKids': False
            }
        }

        if privacy == 'private' and publish_at:
            body['status']['publishAt'] = publish_at
        
        # --- Upload to the SELECTED channel only ---
        # Previously this looped through every account and silently moved to the
        # next one when quota ran out, which could upload a video to the wrong
        # channel. Uploads now target exactly one channel and fail loudly.
        success = False
        response = None
        last_error = ""

        target_index = data.get('channel_index')
        if target_index is None:
            target_index = CURRENT_AUTH_INDEX
        try:
            target_index = int(target_index)
        except (TypeError, ValueError):
            target_index = CURRENT_AUTH_INDEX
        target_index = max(0, min(target_index, len(CLIENT_SECRETS_LIST) - 1))

        print(f"[UPLOAD] Target channel: Account {target_index + 1}")
        service = get_youtube_service(allow_manual_auth=False, index=target_index)

        if not service:
            UPLOAD_PROGRESS.pop(keyword, None)
            return jsonify({
                "error": f"Account {target_index + 1} is not connected. "
                         f"Connect it in Settings → YouTube Channels."
            }), 400

        try:
            media = MediaFileUpload(os.path.join(k_path, video_file), mimetype='video/mp4', chunksize=1024*1024, resumable=True)
            request_upload = service.videos().insert(part='snippet,status', body=body, media_body=media)

            UPLOAD_PROGRESS[keyword] = 0
            chunk_response = None
            while chunk_response is None:
                status, chunk_response = request_upload.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    UPLOAD_PROGRESS[keyword] = progress

            response = chunk_response
            success = True
            print(f"[UPLOAD] Upload successful with Account {target_index + 1}!")

        except ResumableUploadError as e:
            error_content = str(e.content) if e.content else ""
            if e.resp.status == 403 or "quotaExceeded" in error_content:
                last_error = (f"Account {target_index + 1} has reached its daily upload quota. "
                              f"Try again after midnight Pacific Time, or use a different channel.")
                print(f"[UPLOAD] Account {target_index + 1} quota exceeded.")
            elif e.resp.status in [200, 201]:
                success = True
                try: response = json.loads(e.content)
                except: response = {'id': 'uploaded'}
            else:
                print(f"[UPLOAD ERROR] Account {target_index + 1} failed: {str(e)}")
                last_error = str(e)
        except Exception as e:
            print(f"[UPLOAD ERROR] Account {target_index + 1} exception: {str(e)}")
            last_error = str(e)

        if not success:
            UPLOAD_PROGRESS.pop(keyword, None)
            return jsonify({"error": last_error or "Upload failed"}), 500

        video_id = response.get('id') if response else None
        UPLOAD_PROGRESS[keyword] = 100 
        
        # 1. Thumbnail (Don't stop if fails - often due to 'Advanced Features' not enabled)
        # YouTube's thumbnail endpoint expects a 16:9 image, so for Shorts we
        # prefer the generated 16:9 companion, then the landscape file.
        thumb_candidates = [
            os.path.join(k_path, f'{keyword}_shorts_16x9.jpg'),
            os.path.join(k_path, f'{keyword}.jpg'),
            os.path.join(k_path, 'thumbnail.jpg'),
        ]
        thumb_path = next((p for p in thumb_candidates if os.path.exists(p)), thumb_candidates[-1])

        if video_id and os.path.exists(thumb_path):
            # YouTube only applies a custom thumbnail to a Short once the video
            # has finished processing. Uploading too early silently succeeds but
            # the thumbnail never appears. Wait for processingStatus=succeeded.
            _wait_for_video_processing(service, video_id, timeout=180)

            try:
                # Use a small chunksize for thumbnail upload too
                thumb_media = MediaFileUpload(thumb_path, mimetype='image/jpeg')
                service.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
                print(f"[SUCCESS] Thumbnail uploaded for {video_id}")
            except Exception as te:
                print(f"[WARNING] Thumbnail upload skipped/failed: {str(te)}")
                # This ensures video upload succeeds even if user doesn't have custom thumbnails enabled
            
        # 2. Playlist
        if video_id and playlist_id:
            try:
                service.playlistItems().insert(
                    part='snippet',
                    body={
                        'snippet': {
                            'playlistId': playlist_id,
                            'resourceId': {'kind': 'youtube#video', 'videoId': video_id}
                        }
                    }
                ).execute()
                print(f"[SUCCESS] Added to playlist {playlist_id}")
            except Exception as pe:
                print(f"[WARNING] Playlist addition skipped/failed: {str(pe)}")

        mark_video_uploaded(keyword, video_id)
        return jsonify({"success": True, "videoId": video_id})
    except Exception as e:
        print(f"UPLOAD ERROR: {str(e)}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/delete_folder', methods=['POST'])
def delete_folder():
    data = request.json
    keyword = data.get('keyword')
    if not keyword: return jsonify({"error": "No keyword"}), 400
    
    import shutil
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    if os.path.exists(k_path):
        try:
            shutil.rmtree(k_path)
            
            # Remove from uploaded_videos.json if exists
            uploaded = get_uploaded_videos()
            if keyword in uploaded:
                del uploaded[keyword]
                with open(UPLOADED_VIDEOS_FILE, 'w', encoding='utf-8') as f:
                    json.dump(uploaded, f, indent=4)
                    
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    return jsonify({"error": "Folder not found"}), 404

@app.route('/update_title', methods=['POST'])
def update_title():
    data = request.json
    keyword = data.get('keyword')
    new_title = data.get('title')
    if not keyword or not new_title:
        return jsonify({"error": "Missing data"}), 400
    
    k_path = os.path.join(CREATED_FILES_DIR, keyword)
    if not os.path.exists(k_path):
        return jsonify({"error": "Folder not found"}), 404
    
    try:
        # Update metadata.json if it exists
        meta_file = os.path.join(k_path, 'metadata.json')
        if os.path.exists(meta_file):
            with open(meta_file, 'r', encoding='utf-8') as f:
                meta = json.load(f)
            meta['title'] = new_title
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump(meta, f, indent=4, ensure_ascii=False)
        
        # Also always update yt_title.txt for consistency
        with open(os.path.join(k_path, 'yt_title.txt'), 'w', encoding='utf-8') as f:
            f.write(new_title)
            
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/upload_all', methods=['POST'])
def upload_all_route():
    data = request.json
    privacy = data.get('privacy', 'unlisted')
    playlist_id = data.get('playlist_id', '')
    
    # The frontend is already doing a loop in uploadAll() so this route is less critical
    return jsonify({"success": True})

def open_browser():
    url = "http://127.0.0.1:7503"
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe"),
    ]
    for cp in chrome_paths:
        if cp and os.path.exists(cp):
            try:
                subprocess.Popen([cp, url])
                return
            except Exception:
                pass
    try:
        webbrowser.open(url, new=2)
    except Exception as e:
        print(f"Could not open browser automatically: {e}")

if __name__ == '__main__':
    threading.Timer(1.2, open_browser).start()

    print("=" * 60)
    print("Amazon Video Maker (Amz Tube Pro v6.7)")
    print("Starting server...")
    print("Open your browser to: http://127.0.0.1:7503")
    print("=" * 60)

    app.run(host='127.0.0.1', port=7503, debug=False)

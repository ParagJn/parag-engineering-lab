#!/usr/bin/env python3
"""
GoPro Downloader - local web app (Python standard library only; nothing to install).

Copies every video captured on one day from your GoPro cloud library to a local
folder / external drive, or streams it straight to Google Drive (no local disk).

Runs only on this computer: http://127.0.0.1:8100

NOTE: GoPro has no official public API. This uses the same endpoints the gopro.com
media library uses, so it may break if GoPro changes them.

Security model (see README.md):
  * listens on 127.0.0.1 only; Host / Origin / Sec-Fetch-Site checks + a per-launch
    app token on every /api call (blocks other websites and DNS rebinding)
  * strict CSP and other security headers, no inline script/style
  * GoPro token is kept in memory for the running job only - never written to disk
  * Google OAuth uses PKCE + one-time state; tokens are stored with mode 600
  * bearer tokens are never forwarded on redirects; download URLs must be https
  * errors shown in the browser / terminal are redacted (no tokens, no signed URLs)
  * every file is size-verified (exact byte count) before it is reported as done
"""

import base64
import datetime as dt
import hashlib
import html
import ipaddress
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_VERSION = "1.1"
HOST = "127.0.0.1"
HERE = os.path.dirname(os.path.abspath(__file__))


def _load_dotenv():
    """Load KEY=VALUE pairs from .env (does not override real environment variables)."""
    env_path = os.path.join(HERE, ".env")
    if not os.path.isfile(env_path):
        return
    try:
        if os.stat(env_path).st_mode & 0o077:  # holds the Google client secret: owner-only
            os.chmod(env_path, 0o600)
    except OSError:
        pass
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

PORT = int(os.environ.get("GOPRO_APP_PORT", "8100"))
DEFAULT_DEST = os.environ.get("GOPRO_DEFAULT_DEST", "/Volumes/iCloud-Backups/GoPro-Videos")
DEFAULT_DRIVE_DEST = os.environ.get("GOPRO_DEFAULT_DRIVE_DEST", "GoPro-Videos")
DEFAULT_UPLOAD_DEST = os.environ.get("GOPRO_DEFAULT_UPLOAD_DEST", "Uploads")
DEFAULT_WORKERS = 3          # files transferred at the same time
MAX_WORKERS = 8
MAX_BODY = 1024 * 1024       # largest JSON request we accept (1 MiB)
MAX_ITEMS = 5000
MAX_CONNECTIONS = 48
RETRY_STEP = 5               # seconds of back-off per failed attempt (tests set 0)
RETRIES = 8
RETRYABLE = {408, 425, 429, 500, 502, 503, 504}
MAX_UPLOAD_FILES = 20000     # most files one upload job may contain
MAX_SOURCES = 200            # most files/folders that can be picked at once
MAX_LIST_ENTRIES = 3000      # most entries the folder browser returns for one folder
MAX_PROGRESS_ROWS = 300      # rows sent to the UI per poll (totals always cover every file)

GOPRO_API = "https://api.gopro.com"
GOPRO_ACCEPT = "application/vnd.gopro.jk.media+json; version=2.0.0"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
CHUNK = 1024 * 1024                 # 1 MiB read size
DRIVE_CHUNK = 8 * 1024 * 1024       # 8 MiB (must be a multiple of 256 KiB for Drive)

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
DRIVE_FILES_URL = "https://www.googleapis.com/drive/v3/files"
DRIVE_UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
GDRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"   # only files this app creates
GDRIVE_CLIENT_FILE = os.path.join(HERE, "client_secret.json")
GDRIVE_TOKEN_FILE = os.path.join(HERE, ".gdrive_token.json")

# Optional: restrict download hosts, e.g. GOPRO_DL_HOST_SUFFIXES=".gopro.com,.cloudfront.net"
DL_HOST_SUFFIXES = tuple(s.strip().lower() for s in os.environ.get("GOPRO_DL_HOST_SUFFIXES", "").split(",") if s.strip())

APP_TOKEN = secrets.token_urlsafe(32)   # new every launch; embedded in the page we serve
MEDIA_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._~+/=%-]{20,8192}$")
DENIED_ROOTS = ("/System", "/usr", "/bin", "/sbin", "/etc", "/private/etc", "/dev", "/Library", "/Applications", "/var/root")

CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


# ------------------------------------------------------------------ logging / errors
_URL_RE = re.compile(r"https?://[^\s'\"<>]+")
_LONG_RE = re.compile(r"[A-Za-z0-9_\-.+/=]{32,}")


def redact(value, limit=300):
    """Remove anything that could be a token or a signed URL from text we show or log."""
    s = str(value)
    s = _URL_RE.sub(lambda m: (urllib.parse.urlparse(m.group(0)).hostname or "url") + "/...", s)
    s = _LONG_RE.sub("[redacted]", s)
    return s[:limit]


def log(msg):
    print(time.strftime("%H:%M:%S"), redact(msg, 500), file=sys.stderr, flush=True)


def friendly(e):
    """Short, safe description of an exception for the UI."""
    if isinstance(e, urllib.error.HTTPError):
        names = {400: "Bad request", 401: "Not authorised", 403: "Forbidden", 404: "Not found", 429: "Rate limited"}
        return f"{names.get(e.code, 'HTTP error')} (HTTP {e.code})"
    if isinstance(e, urllib.error.URLError):
        return "Network error: " + redact(e.reason, 100)
    if isinstance(e, TimeoutError):
        return "Timed out"
    if isinstance(e, PermissionError):
        return "Permission denied. macOS may need Files and Folders / Full Disk Access allowed for Python (System Settings > Privacy & Security)"
    if isinstance(e, FileNotFoundError):
        return "The file no longer exists"
    if isinstance(e, OSError) and e.strerror:
        return redact(e.strerror, 120)
    return redact(e, 160) or e.__class__.__name__


class HttpError(Exception):
    def __init__(self, code, message, errcode=None):
        super().__init__(message)
        self.code, self.message, self.errcode = code, message, errcode


class DriveError(RuntimeError):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code

    @property
    def retryable(self):
        return self.code in RETRYABLE or (self.code == 403 and "rate" in str(self).lower())


def drive_http_error(e):
    msg = ""
    try:
        data = json.loads(e.read().decode("utf-8", "replace"))
        err = data.get("error")
        if isinstance(err, dict):
            msg = err.get("message") or ""
        elif isinstance(err, str):
            msg = err + (" - " + data["error_description"] if data.get("error_description") else "")
    except Exception:
        pass
    return DriveError(f"Google Drive: {redact(msg or e.reason, 160)} (HTTP {e.code})", e.code)


# ---------------------------------------------------------------- URL safety / openers
def check_url(url):
    """Download URLs must be https on a public host (and, if configured, an allowed suffix)."""
    p = urllib.parse.urlparse(url)
    host = (p.hostname or "").lower()
    if p.scheme != "https" or not host:
        raise ValueError("Refusing a non-https download URL")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Refusing a local download URL")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and not ip.is_global:
        raise ValueError("Refusing a private-network download URL")
    if DL_HOST_SUFFIXES and not host.endswith(DL_HOST_SUFFIXES):
        raise ValueError("Download host is not in GOPRO_DL_HOST_SUFFIXES")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: urllib would forward our Authorization header to the new host."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _HttpsRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


NOREDIR = urllib.request.build_opener(_NoRedirect)       # for calls that carry a bearer token
DLOPENER = urllib.request.build_opener(_HttpsRedirect)   # for media downloads (no credentials)


def dl_open(url, headers=None, timeout=60):
    check_url(url)
    h = {"User-Agent": UA}
    h.update(headers or {})
    return DLOPENER.open(urllib.request.Request(url, headers=h), timeout=timeout)


# --------------------------------------------------------------------------- GoPro
def validate_gopro_token(token):
    """Return an error message, or None if the token looks like a complete gp_access_token."""
    if not token:
        return "Paste your GoPro access token first."
    if "…" in token or "..." in token:
        return ("Your GoPro token was truncated. In Chrome DevTools double-click the Value cell "
                "(or copy from the Cookie Value pane at the bottom) to get the full gp_access_token.")
    if not TOKEN_RE.match(token):
        return "That doesn't look like a gp_access_token (unexpected characters or length). Copy the full value again."
    return None


def api_get(path, token, params=None):
    url = GOPRO_API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}", "Accept": GOPRO_ACCEPT, "User-Agent": UA, "Origin": "https://gopro.com"})
    with NOREDIR.open(req, timeout=60) as r:
        return json.load(r)


def is_video(m):
    t = (m.get("type") or m.get("content_type") or "").lower()
    name = (m.get("filename") or "").lower()
    if t == "multiclipedit" or not name:  # GoPro-generated edits have no real source file
        return False
    return "video" in t or name.endswith((".mp4", ".mov", ".lrv")) or t in ("burst", "timelapse")


def test_token(token):
    """Cheapest authenticated call: ask for one library item. Returns total items in the library."""
    data = api_get("/media/search", token, {"per_page": 1, "page": 1, "fields": "id,captured_at"})
    return int((data.get("_pages") or {}).get("total_items") or 0)


def search_media(token, day):
    """Videos captured on local date `day` (datetime.date), oldest first."""
    start = dt.datetime.combine(day - dt.timedelta(days=1), dt.time.min)
    end = dt.datetime.combine(day + dt.timedelta(days=1), dt.time.max)
    fmt = "%Y-%m-%dT%H:%M:%S.000Z"
    items, page = [], 1
    while page <= 200:
        data = api_get("/media/search", token, {
            "processing_states": "rendering,pretranscoding,transcoding,ready",
            "order_by": "captured_at", "per_page": 100, "page": page,
            "captured_range": f"{start.strftime(fmt)},{end.strftime(fmt)}",
            "fields": "captured_at,file_size,filename,id,type,content_type",
        })
        batch = data.get("_embedded", {}).get("media", [])
        items.extend(batch)
        pages = data.get("_pages", {}).get("total_pages", 1) or 1
        if page >= pages or not batch:
            break
        page += 1

    out = []
    for m in items:
        if not m.get("captured_at") or not is_video(m) or not MEDIA_ID_RE.match(str(m.get("id", ""))):
            continue
        utc = dt.datetime.strptime(m["captured_at"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
        local = utc.astimezone()
        if local.date() == day:
            out.append({"id": m["id"], "filename": str(m.get("filename") or m["id"])[:255],
                        "size": int(m.get("file_size") or 0), "time": local.strftime("%H:%M:%S"), "_sort": local})
    out.sort(key=lambda x: x["_sort"])
    for o in out:
        del o["_sort"]
    return out


def get_download_urls(token, media_id):
    """[(filename, url)] for the original/source file(s) of an item."""
    if not MEDIA_ID_RE.match(media_id):
        raise ValueError("Invalid media id")
    d = api_get(f"/media/{media_id}/download", token)
    emb = d.get("_embedded", {})
    out = []
    for v in emb.get("variations", []):
        if v.get("label") == "source" and v.get("url"):
            out.append((str(d.get("filename") or f"{media_id}.mp4"), v["url"]))
    if out:
        return out
    base, ext = os.path.splitext(str(d.get("filename") or f"{media_id}.mp4"))
    files = emb.get("files", [])
    for f in files:
        if f.get("url"):
            n = f.get("item_number", len(out) + 1)
            out.append((f"{base}_{int(n):03d}{ext}" if len(files) > 1 else f"{base}{ext}", f["url"]))
    return out


def probe_size(url):
    """Exact size of the remote file in bytes (one tiny ranged request), or None."""
    with dl_open(url, {"Range": "bytes=0-0"}, timeout=30) as r:
        cr = r.headers.get("Content-Range") or ""
        if "/" in cr and cr.rsplit("/", 1)[1].isdigit():
            return int(cr.rsplit("/", 1)[1])
        cl = r.headers.get("Content-Length") or ""
        if r.status == 200 and cl.isdigit():
            return int(cl)
    return None


# ------------------------------------------------------------------- Google Drive
GDRIVE_LOCK = threading.Lock()
OAUTH_STATE = {}   # state -> {"ts": float, "verifier": str}


def _write_secret_json(path, data):
    """Atomic write that is owner-only from the first byte."""
    tmp = path + ".tmp"
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def _read_json_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def gdrive_client_config():
    """(client_id, client_secret) from env/.env, client_secret.json, or a legacy token file."""
    cid = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    csec = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    if cid and csec:
        return cid, csec
    raw = _read_json_file(GDRIVE_CLIENT_FILE)
    if isinstance(raw, dict):
        cfg = raw.get("installed") or raw.get("web") or raw
        if cfg.get("client_id") and cfg.get("client_secret"):
            return cfg["client_id"], cfg["client_secret"]
    tok = _read_json_file(GDRIVE_TOKEN_FILE)
    if isinstance(tok, dict) and tok.get("client_id") and tok.get("client_secret"):
        return tok["client_id"], tok["client_secret"]
    return None, None


def gdrive_save_client_json(raw_obj):
    if not isinstance(raw_obj, dict):
        raise ValueError("Invalid OAuth client JSON.")
    cfg = raw_obj.get("installed") or raw_obj.get("web") or raw_obj
    if not (isinstance(cfg, dict) and cfg.get("client_id") and cfg.get("client_secret")):
        raise ValueError("Invalid OAuth client JSON: missing client_id or client_secret.")
    _write_secret_json(GDRIVE_CLIENT_FILE, raw_obj)


def gdrive_status():
    cid, _ = gdrive_client_config()
    tok = _read_json_file(GDRIVE_TOKEN_FILE)
    return {"hasClient": bool(cid), "connected": bool(isinstance(tok, dict) and tok.get("refresh_token"))}


def gdrive_disconnect():
    tok = _read_json_file(GDRIVE_TOKEN_FILE)
    if isinstance(tok, dict) and tok.get("refresh_token"):   # best effort: revoke at Google too
        try:
            body = urllib.parse.urlencode({"token": tok["refresh_token"]}).encode()
            urllib.request.urlopen(urllib.request.Request(GOOGLE_REVOKE_URL, data=body, headers={
                "Content-Type": "application/x-www-form-urlencoded"}), timeout=15).close()
        except Exception:
            pass
    try:
        os.remove(GDRIVE_TOKEN_FILE)
    except FileNotFoundError:
        pass


def _redirect_uri(port):
    return f"http://127.0.0.1:{port}/oauth/callback"


def gdrive_auth_url(port):
    cid, _ = gdrive_client_config()
    if not cid:
        raise ValueError("Load your OAuth client JSON first.")
    now = time.time()
    with GDRIVE_LOCK:
        for k in [k for k, v in OAUTH_STATE.items() if now - v["ts"] > 600]:
            OAUTH_STATE.pop(k, None)
        state = secrets.token_urlsafe(24)
        verifier = secrets.token_urlsafe(64)
        OAUTH_STATE[state] = {"ts": now, "verifier": verifier}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return GOOGLE_AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": _redirect_uri(port), "response_type": "code",
        "scope": GDRIVE_SCOPE, "access_type": "offline", "prompt": "consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})


def _post_form(url, fields):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with NOREDIR.open(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise drive_http_error(e)


def gdrive_exchange_code(code, state, port):
    with GDRIVE_LOCK:
        entry = OAUTH_STATE.pop(state, None)
    if not entry or time.time() - entry["ts"] > 600:
        raise ValueError("Invalid or expired sign-in attempt. Start again from the app.")
    if not code:
        raise ValueError("Google did not return an authorisation code.")
    cid, csec = gdrive_client_config()
    if not (cid and csec):
        raise ValueError("Missing OAuth client configuration.")
    tok = _post_form(GOOGLE_TOKEN_URL, {
        "code": code, "client_id": cid, "client_secret": csec, "redirect_uri": _redirect_uri(port),
        "grant_type": "authorization_code", "code_verifier": entry["verifier"]})
    refresh = tok.get("refresh_token") or (_read_json_file(GDRIVE_TOKEN_FILE) or {}).get("refresh_token")
    if not refresh:
        raise ValueError("Google did not return a refresh token. Remove the app at myaccount.google.com/permissions and try again.")
    _write_secret_json(GDRIVE_TOKEN_FILE, {
        "refresh_token": refresh, "access_token": tok.get("access_token", ""),
        "expires_at": time.time() + int(tok.get("expires_in", 3600))})


def gdrive_access_token(force_refresh=False):
    with GDRIVE_LOCK:
        tok = _read_json_file(GDRIVE_TOKEN_FILE)
        if not (isinstance(tok, dict) and tok.get("refresh_token")):
            raise DriveError("Google Drive is not connected.")
        if not force_refresh and tok.get("access_token") and time.time() < tok.get("expires_at", 0) - 60:
            return tok["access_token"]
        cid, csec = gdrive_client_config()
        if not (cid and csec):
            raise DriveError("Missing Google OAuth client configuration.")
        try:
            refreshed = _post_form(GOOGLE_TOKEN_URL, {
                "client_id": cid, "client_secret": csec, "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"})
        except DriveError as e:
            if "invalid_grant" in str(e):
                raise DriveError("Google Drive access expired or was revoked - click Disconnect, then connect again.", 401)
            raise
        tok["access_token"] = refreshed["access_token"]
        tok["expires_at"] = time.time() + int(refreshed.get("expires_in", 3600))
        _write_secret_json(GDRIVE_TOKEN_FILE, {k: tok[k] for k in ("refresh_token", "access_token", "expires_at")})
        return tok["access_token"]


def gdrive_request(method, url, json_body=None, headers=None, raw_body=None, timeout=30, retry=True):
    """Authenticated Drive call. Returns (parsed_json, response_headers).
    Retries 401 (token refresh) and, when retry=True, 429/5xx. Non-idempotent creates pass retry=False."""
    force = False
    for attempt in range(4):
        h = {"Authorization": f"Bearer {gdrive_access_token(force_refresh=force)}"}
        h.update(headers or {})
        data = None
        if json_body is not None:
            data = json.dumps(json_body).encode()
            h["Content-Type"] = "application/json; charset=UTF-8"
        elif raw_body is not None:
            data = raw_body
        req = urllib.request.Request(url, data=data, headers=h, method=method)
        try:
            with NOREDIR.open(req, timeout=timeout) as r:
                raw = r.read()
                return (json.loads(raw) if raw else {}), r.headers
        except urllib.error.HTTPError as e:
            if e.code == 401 and not force:
                force = True
                continue
            err = drive_http_error(e)
            if retry and err.retryable and attempt < 3:
                time.sleep(min(2 ** attempt, 8) if RETRY_STEP else 0)
                continue
            raise err
    raise DriveError("Google Drive request failed.")


def _q_esc(s):
    return s.replace("\\", "\\\\").replace("'", "\\'")


def gdrive_ensure_folder(path_str, day):
    """Find or create <path_str>/<day> in Drive and return its folder id."""
    parts = [p for p in path_str.split("/") if p] + ([day] if day else [])
    parent_id = "root"
    for seg in parts:
        q = (f"name = '{_q_esc(seg)}' and '{parent_id}' in parents and "
             f"mimeType = 'application/vnd.google-apps.folder' and trashed = false")
        data, _ = gdrive_request("GET", DRIVE_FILES_URL + "?" + urllib.parse.urlencode(
            {"q": q, "fields": "files(id,name)", "spaces": "drive"}))
        files = data.get("files", [])
        if files:
            parent_id = files[0]["id"]
        else:
            created, _ = gdrive_request("POST", DRIVE_FILES_URL, {
                "name": seg, "mimeType": "application/vnd.google-apps.folder", "parents": [parent_id]})
            parent_id = created["id"]
    return parent_id


def gdrive_existing_file(folder_id, name):
    """(id, size) of a file already in the folder, else None."""
    q = f"name = '{_q_esc(name)}' and '{folder_id}' in parents and trashed = false"
    data, _ = gdrive_request("GET", DRIVE_FILES_URL + "?" + urllib.parse.urlencode(
        {"q": q, "fields": "files(id,size)", "spaces": "drive"}))
    files = data.get("files", [])
    return (files[0]["id"], int(files[0].get("size") or 0)) if files else None


def gdrive_file_info(file_id):
    """What Drive actually stored: {id, size, md5Checksum}. (Folders/Docs have no size.)"""
    data, _ = gdrive_request("GET", f"{DRIVE_FILES_URL}/{urllib.parse.quote(file_id, safe='')}?fields=id,size,md5Checksum")
    return data


def gdrive_list_children(folder_id):
    """Everything directly inside a folder (files and sub-folders), paged. One call per ~1000 items."""
    out, token = [], None
    while True:
        params = {"q": f"'{_q_esc(folder_id)}' in parents and trashed = false", "pageSize": 1000, "spaces": "drive",
                  "fields": "nextPageToken,files(id,name,mimeType,size,md5Checksum,modifiedTime)"}
        if token:
            params["pageToken"] = token
        data, _ = gdrive_request("GET", DRIVE_FILES_URL + "?" + urllib.parse.urlencode(params))
        out.extend(data.get("files", []))
        token = data.get("nextPageToken")
        if not token:
            return out


def gdrive_start_resumable(folder_id, name, total, meta=None, update_id=None, fields=None):
    """Open a resumable upload session (create, or replace the content of update_id). -> session URL"""
    body = dict(meta or {})
    if update_id:
        method, url = "PATCH", f"{DRIVE_UPLOAD_URL}/{urllib.parse.quote(update_id, safe='')}?uploadType=resumable"
    else:
        body.update({"name": name, "parents": [folder_id]})
        method, url = "POST", DRIVE_UPLOAD_URL + "?uploadType=resumable"
    if fields:
        url += "&fields=" + urllib.parse.quote(fields, safe=",")
    hdrs_in = {"X-Upload-Content-Length": str(total)}
    if body.get("mimeType"):
        hdrs_in["X-Upload-Content-Type"] = body["mimeType"]
    _, hdrs = gdrive_request(method, url, body, hdrs_in)
    loc = hdrs.get("Location")
    if not loc:
        raise DriveError("Google Drive did not return an upload session URL.")
    check_url(loc)
    return loc


def _received(range_header):
    """Bytes Drive holds, from a 'Range: bytes=0-N' header (absent = nothing yet)."""
    m = re.match(r"bytes=0-(\d+)$", (range_header or "").strip())
    return int(m.group(1)) + 1 if m else 0


def gdrive_put_chunk(session_uri, data, content_range):
    req = urllib.request.Request(session_uri, data=data, method="PUT",
                                 headers={"Content-Range": content_range, "Content-Length": str(len(data))})
    try:
        with NOREDIR.open(req, timeout=120) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 308:
            return 308, e.headers, b""
        raise


def gdrive_query_status(session_uri, total):
    """Ask Drive what it really has. ('complete', file_json) or ('incomplete', bytes_received)."""
    status, hdrs, body = gdrive_put_chunk(session_uri, b"", f"bytes */{total}")
    if status in (200, 201):
        return "complete", (json.loads(body) if body else {})
    return "incomplete", _received(hdrs.get("Range"))


# ------------------------------------------------------------------ transfer job
LOCK = threading.RLock()
STATE = {"running": False, "cancel": False, "folder": "", "files": [], "message": "", "finished": False,
         "mode": "local", "kind": "gopro", "phase": "", "last": None}


class _Restart(Exception):
    pass


class Cancelled(Exception):
    """The user pressed Cancel while a long local operation (hashing) was running."""


class FileChanged(Exception):
    """A local file changed (size / modified time) after it was selected."""


def safe(name):
    s = re.sub(r"[^\w.\- ]", "_", str(name)).strip(" .")[:200]
    return s or "file"


def new_entry(name, item_id="", total=0):
    return {"id": item_id, "name": name, "status": "pending", "bytes": 0, "total": int(total or 0),
            "speed": 0, "error": "", "verified": False, "check": "size"}


def wait(seconds):
    """Back-off sleep that still reacts to Cancel."""
    for _ in range(int(seconds)):
        if STATE["cancel"]:
            return
        time.sleep(1)


def finalize_local(part, dest_path, entry, remote):
    os.replace(part, dest_path)
    if os.path.getsize(dest_path) != remote:
        entry.update(status="failed", error=f"Size check failed: {os.path.getsize(dest_path)} of {remote} bytes")
        return "failed"
    entry.update(status="done", bytes=remote, total=remote, speed=0, verified=True)
    return "ok"


def download(url, dest_path, entry, remote):
    """Resumable download to dest_path via dest_path + '.part'. -> ok | expired | cancelled | failed"""
    part = dest_path + ".part"
    attempt = 0
    while True:
        if STATE["cancel"]:
            return "cancelled"
        start = os.path.getsize(part) if os.path.exists(part) else 0
        if start > remote:
            os.remove(part)
            start = 0
        if start == remote:
            return finalize_local(part, dest_path, entry, remote)
        have = start
        try:
            try:
                r = dl_open(url, {"Range": f"bytes={have}-"} if have else None)
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    return "expired"
                if e.code == 416:           # our partial file no longer matches the remote file
                    os.remove(part)
                    continue
                raise
            with r:
                if have and r.status != 206:  # server ignored Range -> restart from zero
                    have = 0
                entry.update(status="downloading", total=remote, bytes=have, error="")
                t0, b0, last = time.time(), have, time.time()
                with open(part, "ab" if have else "wb") as f:
                    while True:
                        if STATE["cancel"]:
                            return "cancelled"
                        chunk = r.read(CHUNK)
                        if not chunk:
                            break
                        f.write(chunk)
                        have += len(chunk)
                        entry["bytes"] = have
                        now = time.time()
                        if now - last > 0.5:
                            entry["speed"] = (have - b0) / max(now - t0, 0.001)
                            last = now
                    f.flush()
                    os.fsync(f.fileno())
            if have != remote:
                raise IOError("connection closed early")
            return finalize_local(part, dest_path, entry, remote)
        except urllib.error.HTTPError as e:
            entry["error"] = friendly(e)
            if e.code not in RETRYABLE:
                return "failed"
        except Exception as e:
            entry["error"] = friendly(e)
        if have > start:
            attempt = 0                       # made progress: do not burn retries
        attempt += 1
        if attempt > RETRIES:
            return "failed"
        entry.update(status="retrying", speed=0)
        wait(min(RETRY_STEP * attempt, 30))


# ------------------------------------------------------------------ upload sources
class SourceExpired(Exception):
    """The source (a signed URL) refused us: fetch a fresh link and try again."""


class UrlSource:
    """Bytes come from an https URL that supports Range requests (GoPro's signed links)."""
    track_md5 = False
    short_read = "connection closed early"

    def __init__(self, url):
        self.url = url

    def open(self, offset):
        try:
            r = dl_open(self.url, {"Range": f"bytes={offset}-"} if offset else None)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SourceExpired()
            raise
        return (r, 0) if (offset and r.status != 206) else (r, offset)   # server ignored Range: restarts at 0

    def unchanged(self):
        return True

    def md5(self, entry):
        return None


class LocalSource:
    """Bytes come from a regular file on this computer. Any change after it was selected is detected."""
    track_md5 = True
    short_read = "the file ended early (it changed while uploading)"

    def __init__(self, path, size, mtime_ns):
        self.path, self.size, self.mtime_ns = path, size, mtime_ns

    def open(self, offset):
        f = open(self.path, "rb")
        try:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size != self.size or st.st_mtime_ns != self.mtime_ns:
                raise FileChanged()
            f.seek(offset)
        except BaseException:
            f.close()
            raise
        return f, offset

    def unchanged(self):
        st = os.stat(self.path)
        return stat.S_ISREG(st.st_mode) and st.st_size == self.size and st.st_mtime_ns == self.mtime_ns

    def md5(self, entry):
        return file_md5(self.path, entry)


def new_md5():
    try:
        return hashlib.md5(usedforsecurity=False)     # Drive's checksum is MD5; used for integrity only
    except TypeError:
        return hashlib.md5()


def file_md5(path, entry=None):
    """MD5 of a local file, cancellable, reporting progress on `entry` as status 'checking'."""
    h, done = new_md5(), 0
    with open(path, "rb") as f:
        while True:
            if STATE["cancel"]:
                raise Cancelled()
            block = f.read(DRIVE_CHUNK)
            if not block:
                return h.hexdigest()
            h.update(block)
            done += len(block)
            if entry is not None:
                entry.update(status="checking", bytes=done)


def drive_upload(src, folder_id, name, entry, total, meta=None, update_id=None):
    """Resumable upload of `total` bytes from `src` into Drive. Drive is asked how much it really holds
    after any hiccup, so a dropped connection can never leave a corrupt file behind.
    -> ("ok" | "failed" | "cancelled" | "expired", local_md5 or None)"""
    sess = {"uri": None, "offset": 0}
    fields = "id,name,size,md5Checksum" if src.track_md5 else None
    h = new_md5() if src.track_md5 else None
    h_off = 0                                   # bytes hashed so far; the running hash is only valid if linear
    attempt = 0
    final = None
    while True:
        if STATE["cancel"]:
            return "cancelled", None
        start_offset = sess["offset"]
        err = None
        try:
            if sess["uri"] is None:
                sess["uri"], sess["offset"] = gdrive_start_resumable(folder_id, name, total, meta, update_id, fields), 0
            offset = sess["offset"]
            if offset >= total:                     # Drive may already have everything
                kind, val = gdrive_query_status(sess["uri"], total)
                if kind == "complete":
                    final = val
                    break
                sess["offset"] = offset = val
                if offset >= total:
                    raise _Restart()
            r, actual = src.open(offset)
            rewound = False
            with r:
                if actual != offset:                # source can't resume mid-file -> start over
                    sess.update(uri=None, offset=0)
                    raise _Restart()
                entry.update(status="downloading", total=total, bytes=offset, error="")
                t0, b0, last = time.time(), offset, time.time()
                while offset < total:
                    want = min(DRIVE_CHUNK, total - offset)
                    buf = bytearray()
                    while len(buf) < want:
                        if STATE["cancel"]:
                            return "cancelled", None
                        piece = r.read(min(CHUNK, want - len(buf)))
                        if not piece:
                            raise IOError(src.short_read)
                        buf.extend(piece)
                        entry["bytes"] = offset + len(buf)
                        now = time.time()
                        if now - last > 0.5:
                            entry["speed"] = (offset + len(buf) - b0) / max(now - t0, 0.001)
                            last = now
                    if h is not None:
                        if offset == h_off:
                            h.update(buf)
                            h_off += len(buf)
                        else:
                            h = None                # we re-read earlier bytes: fall back to a full pass at the end
                    status, hdrs, body = gdrive_put_chunk(sess["uri"], bytes(buf), f"bytes {offset}-{offset + len(buf) - 1}/{total}")
                    if status in (200, 201):
                        final = json.loads(body) if body else {}
                        break
                    got = _received(hdrs.get("Range"))
                    sess["offset"] = got
                    if got != offset + len(buf):    # Drive holds a different amount than we sent
                        entry["bytes"] = got
                        rewound = True
                        break
                    offset = got
                    entry["bytes"] = offset
            if final is not None:
                break
            err = "Drive held less data than sent; resyncing" if rewound else "Upload ended without confirmation"
        except SourceExpired:
            return "expired", None
        except FileChanged:
            entry["error"] = "The file changed while it was being uploaded. Run again to upload the new version."
            return "failed", None
        except _Restart:
            err = "Restarting upload"
        except DriveError as e:
            if not e.retryable:
                entry["error"] = str(e)
                return "failed", None
            err = str(e)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):               # upload session expired
                sess.update(uri=None, offset=0)
                err = "Upload session expired; restarting"
            else:
                de = drive_http_error(e)
                if not de.retryable:
                    entry["error"] = str(de)
                    return "failed", None
                err = str(de)
        except Exception as e:
            err = friendly(e)

        entry["error"] = err
        if sess["uri"]:                              # ask Drive where we really are
            try:
                kind, val = gdrive_query_status(sess["uri"], total)
                if kind == "complete":
                    final = val
                    break
                sess["offset"] = val
            except urllib.error.HTTPError as qe:
                if qe.code in (404, 410):
                    sess.update(uri=None, offset=0)
            except Exception:
                pass
        if sess["offset"] > start_offset:
            attempt = 0
        attempt += 1
        if attempt > RETRIES:
            return "failed", None
        entry.update(status="retrying", speed=0)
        log(f"[drive] {name}: retry {attempt}: {err}")
        wait(min(RETRY_STEP * attempt, 30))

    # Verify what Drive actually stored before calling it done.
    try:
        info = final if (src.track_md5 and final.get("size") is not None) else (gdrive_file_info(final["id"]) if final.get("id") else {})
        size = int(info["size"]) if info.get("size") is not None else None
    except Exception as e:
        entry.update(status="failed", error="Uploaded, but could not verify: " + friendly(e))
        return "failed", None
    if size != total:
        entry.update(status="failed", error=f"Verification failed: Drive has {size} of {total} bytes")
        return "failed", None
    local_md5 = None
    if src.track_md5:
        try:
            if not src.unchanged():
                raise FileChanged()
            remote_md5 = (info.get("md5Checksum") or "").lower()
            if remote_md5:
                local_md5 = h.hexdigest() if (h is not None and h_off == total) else src.md5(entry)
                if local_md5 != remote_md5:
                    entry.update(status="failed", error="Verification failed: the checksum in Drive does not match this file")
                    return "failed", None
        except Cancelled:
            return "cancelled", None
        except FileChanged:
            entry.update(status="failed", error="The file changed while it was being uploaded. Run again to upload the new version.")
            return "failed", None
        except OSError as e:
            entry.update(status="failed", error="Uploaded, but could not verify: " + friendly(e))
            return "failed", None
    entry.update(status="done", bytes=total, total=total, speed=0, verified=True, error="", check="md5" if local_md5 else "size")
    return "ok", local_md5


def upload_to_drive(url, folder_id, name, entry, total):
    """Stream a GoPro file straight into Google Drive. -> "ok" | "failed" | "cancelled" | "expired" """
    return drive_upload(UrlSource(url), folder_id, name, entry, total)[0]


class Ctx:
    def __init__(self, token, mode, target):
        self.token, self.mode, self.target = token, mode, target
        self._names, self._lock = set(), threading.Lock()

    def unique(self, sname, item_id):
        with self._lock:
            if sname.lower() in self._names:
                stem, ext = os.path.splitext(sname)
                sname = f"{stem}_{item_id[:8]}{ext}"
            self._names.add(sname.lower())
            return sname


def transfer_one(ctx, cur, item, url, sname, single):
    try:
        remote = probe_size(url)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return "expired"
        cur["error"] = friendly(e)
        return "failed"
    except Exception as e:
        cur["error"] = friendly(e)
        return "failed"
    if remote is None and single and item.get("size"):
        remote = int(item["size"])
    if not remote:
        cur["error"] = "Could not determine the file size"
        return "failed"
    cur["total"] = remote

    if ctx.mode == "gdrive":
        try:
            existing = gdrive_existing_file(ctx.target, sname)
        except Exception as e:
            cur["error"] = friendly(e)
            return "failed"
        if existing:
            if existing[1] == remote:
                cur.update(status="skipped", bytes=remote, verified=True)
                return "ok"
            cur["error"] = (f"A file named {sname} with a different size is already in this Drive folder "
                            f"({existing[1]} vs {remote} bytes). Rename or delete it, then Run again.")
            return "failed"
        return upload_to_drive(url, ctx.target, sname, cur, remote)

    path = os.path.join(ctx.target, sname)
    real_folder = os.path.realpath(ctx.target)
    if os.path.dirname(os.path.realpath(path + ".part")) != real_folder:
        cur["error"] = "Refusing to write outside the target folder"
        return "failed"
    if os.path.exists(path) and os.path.getsize(path) == remote:
        cur.update(status="skipped", bytes=remote, verified=True)
        return "ok"
    return download(url, path, cur, remote)


def process_item(ctx, entry, item):
    """Transfer one library item (runs in a worker thread)."""
    if STATE["cancel"]:
        entry.update(status="cancelled")
        return
    try:
        files = get_download_urls(ctx.token, item["id"])
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            entry.update(status="failed", error="GoPro token expired or was rejected - paste a fresh token and click Run again")
        else:
            entry.update(status="failed", error="Could not get a download link: " + friendly(e))
        return
    except Exception as e:
        entry.update(status="failed", error="Could not get a download link: " + friendly(e))
        return
    if not files:
        entry.update(status="failed", error="No downloadable file found")
        return

    for k, (name, url) in enumerate(files):    # chaptered items expand to several files
        if k == 0:
            cur = entry
        else:
            cur = new_entry(name, item["id"])
            with LOCK:
                STATE["files"].insert(STATE["files"].index(entry) + k, cur)
        cur["name"] = name
        sname = ctx.unique(safe(name), item["id"])
        single = len(files) == 1
        try:
            result = transfer_one(ctx, cur, item, url, sname, single)
            if result == "expired":                 # signed link expired: fetch a fresh one once
                fresh = dict(get_download_urls(ctx.token, item["id"]))
                result = transfer_one(ctx, cur, item, fresh.get(name, url), sname, single)
        except Exception as e:
            cur["error"] = friendly(e)
            result = "failed"
        if result == "cancelled":
            cur.update(status="cancelled", speed=0)
        elif result == "expired":
            cur.update(status="failed", speed=0, error="Download link was refused - paste a fresh GoPro token and Run again")
        elif result != "ok" and cur["status"] != "failed":
            cur.update(status="failed", speed=0)
        elif result == "failed":
            cur["speed"] = 0


def run_job(token, day, dest, items, workers, mode):
    entries = list(STATE["files"])
    ok = fail = 0
    try:
        if mode == "gdrive":
            target = gdrive_ensure_folder(dest, day)
        else:
            target = os.path.join(dest, day)
            os.makedirs(target, exist_ok=True)
        ctx = Ctx(token, mode, target)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [(e, pool.submit(process_item, ctx, e, it)) for e, it in zip(entries, items)]
            for e, fut in futures:
                try:
                    fut.result()
                except Exception as exc:    # one file must never take the whole job down
                    log(f"[job] unexpected error: {exc!r}")
                    e.update(status="failed", speed=0, error=friendly(exc))
        with LOCK:
            files = list(STATE["files"])
        ok = sum(1 for f in files if f["status"] in ("done", "skipped"))
        fail = sum(1 for f in files if f["status"] == "failed")
        if STATE["cancel"]:
            STATE["message"] = "Cancelled. Finished files are kept; partial files resume on the next run."
        elif fail:
            STATE["message"] = f"Finished with {fail} failed file(s)."
        else:
            STATE["message"] = "Finished. Every file was size-verified."
    except Exception as e:
        log(f"[job] error: {e!r}")
        STATE["message"] = "Error: " + friendly(e)
        for en in entries:
            if en["status"] == "pending":
                en.update(status="failed", error="Not started")
    finally:
        log(f"[job] {day} {mode}: {ok} ok, {fail} failed")
        STATE["running"] = False
        STATE["finished"] = True


# ------------------------------------------------------- upload from this computer
FOLDER_MIME = "application/vnd.google-apps.folder"
HOME = os.path.realpath(os.path.expanduser("~"))
MAX_DEPTH = 64
JUNK_NAMES = {".DS_Store", ".localized", "Thumbs.db", "desktop.ini", ".Spotlight-V100", ".Trashes", ".fseventsd",
              ".TemporaryItems", ".DocumentRevisions-V100", ".VolumeIcon.icns", ".apdisk", ".AppleDouble"}
# Never uploaded, even if you pick a parent folder that contains them (credentials, keys, history, app data).
PROTECTED_HOME = (".ssh", ".gnupg", ".aws", ".azure", ".kube", ".docker", ".config/gcloud", "Library", ".Trash",
                  ".npmrc", ".netrc", ".git-credentials", ".zsh_history", ".bash_history", ".claude")
PROTECTED_ABS = tuple(os.path.join(HOME, p) for p in PROTECTED_HOME)
PROTECTED_NAME_RE = re.compile(
    r"^(\.env(\..*)?|\.gdrive_token\.json|client_secret.*\.json|id_(rsa|dsa|ecdsa|ed25519)|.*\.(pem|p12|pfx|keychain|keychain-db|kdbx))$",
    re.I)
SKIP_KEYS = ("hidden", "links", "protected", "junk", "special", "unreadable")


def is_protected(full, name):
    if PROTECTED_NAME_RE.match(name):
        return True
    return any(full == p or full.startswith(p + os.sep) for p in PROTECTED_ABS)


def resolve_source(raw):
    """Validate one picked path. -> (real_path, is_dir). Raises ValueError with a message for the UI."""
    p = os.path.expanduser(str(raw or "").strip())
    if not p or not os.path.isabs(p) or "\x00" in p or "\n" in p:
        raise ValueError("Enter the full path of a file or folder, e.g. /Users/you/Movies/Trip")
    real = os.path.realpath(p)
    for root in DENIED_ROOTS + ("/",):
        if real == root or (root != "/" and real.startswith(root + "/")):
            raise ValueError(f"{os.path.basename(real) or real} is a protected system location.")
    if is_protected(real, os.path.basename(real)):
        raise ValueError(f"{os.path.basename(real)} holds credentials or app data and is never uploaded.")
    try:
        st = os.stat(real)
    except FileNotFoundError:
        raise ValueError(f"Not found: {os.path.basename(real)}")
    except PermissionError:
        raise ValueError(f"Permission denied for {os.path.basename(real)}. Allow Terminal under System Settings > Privacy & Security > Files and Folders.")
    except OSError as e:
        raise ValueError(f"Can't read {os.path.basename(real)}: {redact(e.strerror or e, 80)}")
    if stat.S_ISDIR(st.st_mode):
        return real, True
    if stat.S_ISREG(st.st_mode):
        return real, False
    raise ValueError(f"{os.path.basename(real)} is not a regular file or folder.")


def scan_local(raw_paths, include_hidden=False):
    """Walk the picked files/folders. Symlinks are never followed; hidden, junk, protected and special files
    are skipped and counted. -> {"files": [...], "roots": [...], "skipped": {...}, "folders": n, "bytes": n}"""
    if not isinstance(raw_paths, list) or not raw_paths:
        raise ValueError("Choose at least one file or folder.")
    skipped = dict.fromkeys(SKIP_KEYS, 0)
    files, roots, seen_roots, seen_files = [], [], set(), set()
    totals = {"folders": 0, "bytes": 0}

    def add(full, rel, st):
        if full in seen_files:
            return
        if len(files) >= MAX_UPLOAD_FILES:
            raise ValueError(f"More than {MAX_UPLOAD_FILES:,} files. Choose a smaller folder or zip it first.")
        seen_files.add(full)
        files.append({"path": full, "rel": rel, "size": st.st_size, "mtime_ns": st.st_mtime_ns})
        totals["bytes"] += st.st_size

    for raw in raw_paths[:MAX_SOURCES]:
        real, is_dir = resolve_source(raw)
        if real in seen_roots:
            continue
        seen_roots.add(real)
        base = os.path.basename(real) or real.strip("/") or "root"
        n0, b0 = len(files), totals["bytes"]
        if not is_dir:
            add(real, base, os.stat(real))
        else:
            stack = [(real, base, 0)]
            while stack:
                dirpath, rel, depth = stack.pop()
                totals["folders"] += 1
                try:
                    with os.scandir(dirpath) as it:
                        entries = sorted(it, key=lambda e: e.name)
                except OSError:
                    skipped["unreadable"] += 1
                    continue
                for e in entries:
                    name, full = e.name, os.path.join(dirpath, e.name)
                    if name in JUNK_NAMES or name.startswith("._"):
                        skipped["junk"] += 1
                    elif is_protected(full, name):          # checked before "hidden": .env is protected, not merely hidden
                        skipped["protected"] += 1
                    elif name.startswith(".") and not include_hidden:
                        skipped["hidden"] += 1
                    else:
                        try:
                            if e.is_symlink():
                                skipped["links"] += 1
                            elif e.is_dir(follow_symlinks=False):
                                if depth >= MAX_DEPTH:
                                    skipped["unreadable"] += 1
                                else:
                                    stack.append((full, rel + "/" + name, depth + 1))
                            elif e.is_file(follow_symlinks=False):
                                add(full, rel + "/" + name, e.stat(follow_symlinks=False))
                            else:
                                skipped["special"] += 1
                        except OSError:
                            skipped["unreadable"] += 1
        roots.append({"path": real, "name": base, "dir": is_dir, "files": len(files) - n0, "bytes": totals["bytes"] - b0})

    files.sort(key=lambda f: f["rel"])
    used = set()                     # two picked sources can produce the same name: keep both, rename the second
    for f in files:
        key = f["rel"].lower()
        if key in used:
            stem, ext = os.path.splitext(f["rel"])
            n = 2
            while f"{stem} ({n}){ext}".lower() in used:
                n += 1
            f["rel"] = f"{stem} ({n}){ext}"
            key = f["rel"].lower()
        used.add(key)
    return {"files": files, "roots": roots, "skipped": skipped, "folders": totals["folders"], "bytes": totals["bytes"]}


PICKER_LOCK = threading.Lock()


def native_pick(kind):
    """Open the macOS Finder chooser (multi-select) and return the chosen absolute paths ([] if cancelled)."""
    if sys.platform != "darwin" or not shutil.which("osascript"):
        raise ValueError("The file chooser needs macOS. Paste a path instead.")
    if not PICKER_LOCK.acquire(blocking=False):
        raise ValueError("A chooser window is already open.")
    verb = "folder" if kind == "folders" else "file"
    script = (
        'tell application "System Events"\n'
        "  activate\n"
        f'  set theItems to choose {verb} with prompt "Choose what to upload to Google Drive" with multiple selections allowed\n'
        "end tell\n"
        "set out to {}\n"
        "repeat with i in theItems\n"
        "  set end of out to POSIX path of i\n"
        "end repeat\n"
        "set AppleScript's text item delimiters to linefeed\n"
        "return out as text\n")
    try:
        r = subprocess.run(["osascript", "-"], input=script, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return []
    finally:
        PICKER_LOCK.release()
    if r.returncode != 0:
        if "-128" in (r.stderr or "") or "canceled" in (r.stderr or "").lower():
            return []
        raise ValueError("The chooser could not be opened: " + redact(r.stderr or "unknown error", 120))
    paths = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if line.startswith("/"):
            paths.append(line.rstrip("/") if len(line) > 1 else line)
    return paths[:MAX_SOURCES]


class DriveTree:
    """Finds or creates Drive folders for relative paths and remembers what each folder already contains,
    so a big folder tree costs one listing call per directory (not one call per file)."""

    def __init__(self, root_id):
        self._lock = threading.RLock()
        self._dirs = {"": (root_id, None)}      # relative path -> (folder id, {name: [items]} or None = not listed yet)

    def _children(self, rel):
        fid, kids = self._dirs[rel]
        if kids is None:
            kids = {}
            for it in gdrive_list_children(fid):
                kids.setdefault(it.get("name", ""), []).append(it)
            self._dirs[rel] = (fid, kids)
        return kids

    def folder(self, rel):
        """(folder_id, children_by_name) for a relative directory, creating folders as needed."""
        with self._lock:
            if rel in self._dirs:
                return self._dirs[rel][0], self._children(rel)
            parent_rel, _, name = rel.rpartition("/")
            parent_id, parent_kids = self.folder(parent_rel)
            hit = next((i for i in parent_kids.get(name, []) if i.get("mimeType") == FOLDER_MIME), None)
            if hit:
                fid, kids = hit["id"], None
            else:
                created, _ = gdrive_request("POST", DRIVE_FILES_URL, {"name": name, "mimeType": FOLDER_MIME, "parents": [parent_id]})
                fid, kids = created["id"], {}
                parent_kids.setdefault(name, []).append({"id": fid, "name": name, "mimeType": FOLDER_MIME})
            self._dirs[rel] = (fid, kids)
            return fid, self._children(rel)


class UploadCtx:
    def __init__(self, tree, policy):
        self.tree, self.policy = tree, policy


def _iso_mtime(ns):
    try:
        return dt.datetime.fromtimestamp(ns / 1e9, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    except (OverflowError, OSError, ValueError):
        return None


CHANGED_MSG = "The file changed after it was selected. Run again to upload the new version."


def upload_local_file(ctx, entry, f):
    """Upload one local file into its Drive folder (runs in a worker thread)."""
    if STATE["cancel"]:
        entry.update(status="cancelled")
        return
    rel, size = f["rel"], f["size"]
    name = rel.rsplit("/", 1)[-1]
    entry["total"] = size
    src = LocalSource(f["path"], size, f["mtime_ns"])
    try:
        if not src.unchanged():
            raise FileChanged()
        folder_id, kids = ctx.tree.folder(rel.rpartition("/")[0])
    except FileChanged:
        entry.update(status="failed", error=CHANGED_MSG)
        return
    except Exception as e:
        entry.update(status="failed", error=("Could not prepare the Drive folder: " if isinstance(e, (DriveError, urllib.error.URLError)) else "") + friendly(e))
        return

    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    meta = {"mimeType": mime}
    if _iso_mtime(f["mtime_ns"]):
        meta["modifiedTime"] = _iso_mtime(f["mtime_ns"])
    existing = [c for c in kids.get(name, [])
                if c.get("mimeType") != FOLDER_MIME and not str(c.get("mimeType", "")).startswith("application/vnd.google-apps.")]
    update_id = None
    if existing:
        same_size = next((c for c in existing if c.get("size") is not None and int(c["size"]) == size), None)
        if same_size:
            try:
                local = file_md5(f["path"], entry)
            except Cancelled:
                entry.update(status="cancelled", speed=0)
                return
            except OSError as e:
                entry.update(status="failed", error=friendly(e))
                return
            remote = (same_size.get("md5Checksum") or "").lower()
            if not remote or local == remote:
                entry.update(status="skipped", bytes=size, total=size, speed=0, verified=True, error="", check="md5" if remote else "size")
                return
        if ctx.policy != "replace":
            entry.update(status="failed", error="A different version is already in Drive (kept as it is). Choose “Replace changed files” to update it.")
            return
        update_id = (same_size or existing[0])["id"]

    if size == 0:                                   # nothing to stream: create (or empty) the file directly
        try:
            if update_id:
                info, _ = gdrive_request("PATCH", f"{DRIVE_UPLOAD_URL}/{urllib.parse.quote(update_id, safe='')}?uploadType=media&fields=id,size",
                                         raw_body=b"", headers={"Content-Type": mime})
            else:
                info, _ = gdrive_request("POST", DRIVE_FILES_URL + "?fields=id,size", {"name": name, "parents": [folder_id], **meta})
            if int(info.get("size") or 0) != 0:
                raise DriveError("Drive reports a non-empty file")
        except Exception as e:
            entry.update(status="failed", error=friendly(e))
            return
        entry.update(status="done", bytes=0, total=0, speed=0, verified=True, error="", check="size")
        return

    result, _ = drive_upload(src, folder_id, name, entry, size, meta=meta, update_id=update_id)
    if result == "cancelled":
        entry.update(status="cancelled", speed=0)
    elif result != "ok" and entry["status"] != "failed":
        entry.update(status="failed", speed=0)
    elif result == "failed":
        entry["speed"] = 0


def run_upload_job(files, dest, policy, workers):
    entries = list(STATE["files"])
    ok = fail = 0
    try:
        STATE["phase"] = "Preparing Google Drive folders…"
        root_id = gdrive_ensure_folder(dest, "")
        ctx = UploadCtx(DriveTree(root_id), policy)
        STATE["phase"] = ""
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [(e, pool.submit(upload_local_file, ctx, e, f)) for e, f in zip(entries, files)]
            for e, fut in futures:
                try:
                    fut.result()
                except Exception as exc:        # one file must never take the whole job down
                    log(f"[upload] unexpected error: {exc!r}")
                    e.update(status="failed", speed=0, error=friendly(exc))
        with LOCK:
            snapshot = list(STATE["files"])
        ok = sum(1 for x in snapshot if x["status"] in ("done", "skipped"))
        fail = sum(1 for x in snapshot if x["status"] == "failed")
        if STATE["cancel"]:
            STATE["message"] = "Cancelled. Finished files are kept in Drive; run again to upload the rest."
        elif fail:
            STATE["message"] = f"Finished with {fail} failed file(s)."
        else:
            STATE["message"] = "Finished. Every file was verified against Google Drive."
    except Exception as e:
        log(f"[upload] error: {e!r}")
        STATE["message"] = "Error: " + friendly(e)
        for en in entries:
            if en["status"] == "pending":
                en.update(status="failed", error="Not started")
    finally:
        log(f"[upload] {dest}: {ok} ok, {fail} failed")
        STATE["phase"] = ""
        STATE["running"] = False
        STATE["finished"] = True


def progress_snapshot():
    """Totals over every file, plus at most MAX_PROGRESS_ROWS rows (active and failed ones first)."""
    with LOCK:
        files = STATE["files"]
        t = {"count": len(files), "bytes": 0, "got": 0, "done": 0, "skipped": 0, "verified": 0, "failed": 0, "active": 0, "pending": 0, "speed": 0.0}
        hot, rest = [], []
        for f in files:
            total = f["total"] or 0
            t["bytes"] += total
            t["got"] += min(f["bytes"], total) if total else f["bytes"]
            s = f["status"]
            if s in ("done", "skipped"):
                t["done"] += 1
                t["skipped"] += 1 if s == "skipped" else 0
                t["verified"] += 1 if f["verified"] else 0
            elif s == "failed":
                t["failed"] += 1
            elif s in ("downloading", "checking"):
                t["active"] += 1
                t["speed"] += f["speed"] if s == "downloading" else 0
            elif s == "pending":
                t["pending"] += 1
            (hot if s in ("downloading", "checking", "retrying", "failed") else rest).append(f)
        rows = files if len(files) <= MAX_PROGRESS_ROWS else (hot + rest)
        rows = [dict(f) for f in rows[:MAX_PROGRESS_ROWS]]
        return t, rows, len(files) - len(rows)


# ----------------------------------------------------------------- input validation
def clean_items(raw):
    out, seen = [], set()
    if not isinstance(raw, list):
        return out
    for i in raw[:MAX_ITEMS]:
        if not isinstance(i, dict):
            continue
        iid = str(i.get("id") or "")
        if not MEDIA_ID_RE.match(iid) or iid in seen:
            continue
        seen.add(iid)
        try:
            size = max(0, min(int(i.get("size") or 0), 10 ** 13))
        except (TypeError, ValueError):
            size = 0
        out.append({"id": iid, "size": size, "filename": str(i.get("filename") or iid)[:255]})
    return out


def resolve_local_dest(raw):
    dest = os.path.expanduser(str(raw or "").strip())
    if not dest or not os.path.isabs(dest):
        raise ValueError("Enter the full path of the target folder, e.g. /Volumes/MyDrive/GoPro")
    if "\x00" in dest:
        raise ValueError("Invalid folder path.")
    dest = os.path.normpath(dest)
    real = os.path.realpath(dest)
    for root in DENIED_ROOTS + ("/",):
        if real == root or (root != "/" and real.startswith(root + "/")):
            raise ValueError("That folder is a protected system location. Choose a folder in your home folder or on a drive.")
    if real.startswith("/Volumes/"):
        vol = "/".join(real.split("/")[:3])
        if not os.path.isdir(vol):
            raise ValueError(f"Drive not found: {vol}")
    probe = real
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    if not os.access(probe, os.W_OK):
        raise ValueError("You don't have permission to write to that folder.")
    return real


def clean_drive_path(raw):
    parts = [p.strip() for p in str(raw or "").split("/") if p.strip()]
    if len(parts) > 8:
        raise ValueError("Drive folder path is too deep.")
    for p in parts:
        if p in (".", "..") or len(p) > 200 or any(ord(c) < 32 for c in p):
            raise ValueError("Drive folder name contains invalid characters.")
    return "/".join(parts)


def free_space_problem(dest, day, items):
    """Message if the selected files clearly won't fit, else None."""
    folder = os.path.join(dest, day)
    need = 0
    for it in items:
        size = it["size"]
        p = os.path.join(folder, safe(it["filename"]))
        if os.path.exists(p) and os.path.getsize(p) == size:
            continue
        if os.path.exists(p + ".part"):
            size = max(0, size - os.path.getsize(p + ".part"))
        need += size
    probe = dest
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    st = os.statvfs(probe)
    free = st.f_bavail * st.f_frsize
    if need > free:
        return f"Not enough free space on that drive: need about {need / 1e9:.1f} GB, only {free / 1e9:.1f} GB free."
    return None


def volumes():
    try:
        return sorted(v for v in os.listdir("/Volumes") if v not in ("Macintosh HD", "Recovery") and not v.startswith("."))
    except OSError:
        return []


# -------------------------------------------------------------------------- HTTP
WEB = os.path.join(HERE, "web")   # built React UI (frontend/ -> npm run build)
MIME = {
    ".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".woff2": "font/woff2",
    ".json": "application/json", ".txt": "text/plain; charset=utf-8",
}
NOT_BUILT = ("The web UI has not been built yet. In a terminal run:  cd frontend && npm install && npm run build  "
             "(see README.md), then reload this page.")


def static_file(url_path):
    """(bytes, content-type) for a file inside web/, or None. Cannot escape the web/ folder."""
    rel = urllib.parse.unquote(url_path).lstrip("/")
    if not rel or "\x00" in rel:
        return None
    root = os.path.realpath(WEB)
    full = os.path.realpath(os.path.join(root, rel))
    ctype = MIME.get(os.path.splitext(full)[1].lower())
    if ctype is None or not full.startswith(root + os.sep) or not os.path.isfile(full):
        return None
    with open(full, "rb") as f:
        return f.read(), ctype


class Handler(BaseHTTPRequestHandler):
    server_version = "GoProDownloader"
    sys_version = ""
    timeout = 30   # drop stalled connections (slowloris)

    def version_string(self):
        return self.server_version

    def log_message(self, *a):
        pass

    # --- responses
    def _send(self, code, body, ctype, csp=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", csp or CSP)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _page(self, title, message, code=200):
        body = ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                f"<title>{html.escape(title)}</title><body style='font-family:system-ui,sans-serif;max-width:34rem;margin:3rem auto;padding:0 1rem'>"
                f"<h2>{html.escape(title)}</h2><p>{html.escape(message)}</p></body></html>").encode()
        self._send(code, body, "text/html; charset=utf-8", csp="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")

    # --- request checks
    def _guard(self, api):
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            raise HttpError(403, "forbidden")
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            raise HttpError(403, "forbidden")
        if api:
            if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
                raise HttpError(403, "forbidden")
            tok = (self.headers.get("X-App-Token") or "").encode("latin-1", "replace")
            if not secrets.compare_digest(tok, APP_TOKEN.encode()):
                raise HttpError(403, "This page is out of date - reload it.", "stale")

    def _read_json(self):
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            raise HttpError(415, "Expected JSON")
        try:
            n = int(self.headers.get("Content-Length") or "")
        except ValueError:
            raise HttpError(411, "Content-Length required")
        if n < 0 or n > MAX_BODY:
            raise HttpError(413, "Request too large")
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            raise HttpError(400, "Bad request")
        if not isinstance(data, dict):
            raise HttpError(400, "Bad request")
        return data

    def _dispatch(self, fn):
        try:
            fn()
        except HttpError as e:
            self._json({"error": e.message, **({"code": e.errcode} if e.errcode else {})}, e.code)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            log(f"[server] {self.command} {self.path.split('?')[0]}: {e!r}")
            try:
                self._json({"error": "Internal error - see the terminal for details."}, 500)
            except Exception:
                pass

    def do_GET(self):
        self._dispatch(self._get)

    def do_POST(self):
        self._dispatch(self._post)

    # --- GET
    def _get(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        port = self.server.server_address[1]

        if path == "/oauth/callback":
            self._guard(api=False)
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("error"):
                return self._page("Google Drive sign-in cancelled", "Google reported: " + qs["error"][0][:100], 400)
            try:
                gdrive_exchange_code((qs.get("code") or [""])[0], (qs.get("state") or [""])[0], port)
            except Exception as e:
                msg = str(e) if isinstance(e, (ValueError, DriveError)) else "Unexpected error - see the terminal."
                log(f"[oauth] {e!r}")
                return self._page("Google Drive sign-in failed", msg, 400)
            return self._page("Connected to Google Drive", "You can close this tab and return to GoPro Downloader.")

        if not path.startswith("/api/"):
            self._guard(api=False)
            if path in ("/", "/index.html"):
                try:
                    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
                        page = f.read().replace("__APP_TOKEN__", APP_TOKEN)
                except OSError:
                    return self._page("GoPro Downloader", NOT_BUILT, 503)
                return self._send(200, page.encode(), "text/html; charset=utf-8")
            hit = static_file(path)
            if hit:
                return self._send(200, hit[0], hit[1])
            raise HttpError(404, "not found")

        if path.startswith("/api/"):
            self._guard(api=True)
            if path == "/api/info":
                return self._json({"version": APP_VERSION, "defaultDest": DEFAULT_DEST, "defaultDriveDest": DEFAULT_DRIVE_DEST,
                                   "volumes": volumes(), "gdrive": gdrive_status(),
                                   "defaultWorkers": DEFAULT_WORKERS, "maxWorkers": MAX_WORKERS,
                                   "defaultUploadDest": DEFAULT_UPLOAD_DEST, "home": HOME,
                                   "canPick": sys.platform == "darwin" and bool(shutil.which("osascript")),
                                   "maxUploadFiles": MAX_UPLOAD_FILES})
            if path == "/api/gdrive/auth":
                try:
                    return self._json({"url": gdrive_auth_url(port)})
                except ValueError as e:
                    raise HttpError(400, str(e))
            if path == "/api/progress":
                totals, rows, hidden = progress_snapshot()
                return self._json({"running": STATE["running"], "finished": STATE["finished"], "folder": STATE["folder"],
                                   "message": STATE["message"], "cancel": STATE["cancel"], "mode": STATE["mode"],
                                   "kind": STATE["kind"], "phase": STATE["phase"], "totals": totals,
                                   "hiddenRows": hidden, "files": rows})
        raise HttpError(404, "not found")

    def _scan_response(self, scan):
        """What the UI needs to show the picked files. Full paths stay on the server side of the trust line
        only as far as the UI needs them to start the upload."""
        shown = scan["files"][:2000]
        return {"roots": scan["roots"], "skipped": scan["skipped"], "folders": scan["folders"], "bytes": scan["bytes"],
                "count": len(scan["files"]), "truncated": len(scan["files"]) > len(shown),
                "sample": [{"rel": f["rel"], "size": f["size"]} for f in shown[:200]]}

    def _start_upload(self, req):
        last = STATE.get("last") or {}
        if req.get("rerun"):                      # repeat the previous upload (rescans, so edits are picked up)
            if last.get("kind") != "upload":
                raise HttpError(400, "There is no previous upload to run again.")
            paths, dest, policy, workers = last["paths"], last["dest"], last["policy"], last["workers"]
            include_hidden = last.get("includeHidden", False)
        else:
            paths = req.get("paths")
            policy = "replace" if req.get("policy") == "replace" else "skip"
            include_hidden = bool(req.get("includeHidden"))
            try:
                workers = max(1, min(MAX_WORKERS, int(req.get("workers") or DEFAULT_WORKERS)))
            except (TypeError, ValueError):
                workers = DEFAULT_WORKERS
            try:
                dest = clean_drive_path(req.get("dest") or DEFAULT_UPLOAD_DEST)
            except ValueError as e:
                raise HttpError(400, str(e))
        try:
            scan = scan_local(paths, include_hidden)
        except ValueError as e:
            raise HttpError(400, str(e))
        if not scan["files"]:
            raise HttpError(400, "There is nothing to upload in that selection.")
        if not gdrive_status()["connected"]:
            raise HttpError(400, "Connect your Google Drive account first.")
        files = scan["files"]
        label = "Google Drive: " + (dest or "My Drive")
        with LOCK:
            if STATE["running"]:
                raise HttpError(409, "A transfer is already running.")
            STATE.update(running=True, cancel=False, finished=False, message="", folder=label, mode="gdrive", kind="upload",
                         phase="", last={"kind": "upload", "paths": list(paths), "dest": dest, "policy": policy,
                                         "workers": workers, "includeHidden": include_hidden},
                         files=[new_entry(f["rel"], "", f["size"]) for f in files])
        threading.Thread(target=run_upload_job, args=(files, dest, policy, workers), daemon=True).start()
        return self._json({"ok": True, "count": len(files), "bytes": scan["bytes"]})

    # --- POST
    def _post(self):
        path = self.path.split("?")[0]
        if not path.startswith("/api/"):
            raise HttpError(404, "not found")
        self._guard(api=True)
        req = self._read_json()

        if path == "/api/cancel":
            STATE["cancel"] = True
            return self._json({"ok": True})
        if path == "/api/gdrive/client":
            try:
                gdrive_save_client_json(req)
            except ValueError as e:
                raise HttpError(400, str(e))
            return self._json({"ok": True, "gdrive": gdrive_status()})
        if path == "/api/gdrive/disconnect":
            gdrive_disconnect()
            return self._json({"ok": True, "gdrive": gdrive_status()})
        if path == "/api/local/pick":
            kind = "folders" if req.get("kind") == "folders" else "files"
            try:
                return self._json({"paths": native_pick(kind)})
            except ValueError as e:
                raise HttpError(400, str(e))
        if path == "/api/local/scan":
            try:
                return self._json(self._scan_response(scan_local(req.get("paths"), bool(req.get("includeHidden")))))
            except ValueError as e:
                raise HttpError(400, str(e))
        if path == "/api/upload":
            return self._start_upload(req)
        if path not in ("/api/token/test", "/api/search", "/api/download"):
            raise HttpError(404, "not found")

        token = str(req.get("token") or "").strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        problem = validate_gopro_token(token)
        if problem:
            raise HttpError(400, problem)

        if path == "/api/token/test":
            try:
                return self._json({"valid": True, "items": test_token(token)})
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    raise HttpError(401, "GoPro rejected this token - it has expired or is wrong. Copy a fresh one.", "rejected")
                raise HttpError(502, f"GoPro answered with an error ({friendly(e)}).", "gopro")
            except Exception as e:
                raise HttpError(502, "Could not reach GoPro: " + friendly(e), "network")

        rerun = bool(req.get("rerun")) and STATE.get("last")
        if rerun and STATE["last"].get("kind") != "gopro":
            raise HttpError(400, "The last transfer was a computer upload - use the upload page to run it again.")
        if rerun:
            last = STATE["last"]
            day, dest, mode, items, workers = last["day"], last["dest"], last["mode"], last["items"], last["workers"]
        else:
            try:
                day = dt.datetime.strptime(str(req.get("date") or ""), "%Y-%m-%d").date().isoformat()
            except ValueError:
                raise HttpError(400, "Pick a valid date.")

        if path == "/api/search":
            try:
                return self._json({"items": search_media(token, dt.date.fromisoformat(day))})
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    raise HttpError(401, "Token rejected - it has expired or is wrong. Copy a fresh one from your browser.", "rejected")
                raise HttpError(502, f"GoPro API error ({friendly(e)})", "gopro")
            except Exception as e:
                raise HttpError(502, "Could not reach GoPro: " + friendly(e), "network")

        # /api/download
        if not rerun:
            mode = "gdrive" if req.get("mode") == "gdrive" else "local"
            items = clean_items(req.get("items"))
            if not items:
                raise HttpError(400, "Nothing selected to download.")
            try:
                workers = max(1, min(MAX_WORKERS, int(req.get("workers") or DEFAULT_WORKERS)))
            except (TypeError, ValueError):
                workers = DEFAULT_WORKERS
            try:
                dest = clean_drive_path(req.get("dest") or DEFAULT_DRIVE_DEST) if mode == "gdrive" else resolve_local_dest(req.get("dest"))
            except ValueError as e:
                raise HttpError(400, str(e))
        if mode == "gdrive":
            if not gdrive_status()["connected"]:
                raise HttpError(400, "Connect your Google Drive account first.")
            label = "Google Drive: " + ("/".join([p for p in (dest, day) if p]))
        else:
            dest = resolve_local_dest(dest) if rerun else dest
            problem = free_space_problem(dest, day, items)
            if problem:
                raise HttpError(400, problem)
            label = os.path.join(dest, day)

        with LOCK:
            if STATE["running"]:
                raise HttpError(409, "A transfer is already running.")
            STATE.update(running=True, cancel=False, finished=False, message="", folder=label, mode=mode,
                         last={"kind": "gopro", "day": day, "dest": dest, "mode": mode, "items": items, "workers": workers},
                         kind="gopro", phase="",
                         files=[new_entry(i["filename"], i["id"], i["size"]) for i in items])
        threading.Thread(target=run_job, args=(token, day, dest, items, workers, mode), daemon=True).start()
        return self._json({"ok": True})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 32
    _slots = threading.BoundedSemaphore(MAX_CONNECTIONS)

    def verify_request(self, request, client_address):
        return client_address[0] in ("127.0.0.1", "::1")

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):   # too many open connections: refuse
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


def create_server(port=None):
    return Server((HOST, PORT if port is None else port), Handler)


def main():
    try:
        srv = create_server()
    except OSError as e:
        print(f"Could not start on {HOST}:{PORT} ({e.strerror}). Is it already running?", file=sys.stderr)
        sys.exit(1)

    def _stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _stop)
    print(f"GoPro Downloader {APP_VERSION} running at http://{HOST}:{PORT}  (Ctrl+C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...", flush=True)
    finally:
        STATE["cancel"] = True
        srv.server_close()


if __name__ == "__main__":
    main()

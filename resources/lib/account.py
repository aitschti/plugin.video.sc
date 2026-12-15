"""Stripchat online account: session cookie storage and account API calls.

The add-on does not log in itself (the site's login needs a captcha). The user copies the session cookie
stripchat_com_sessionId from a browser where they are logged in, see account_server.py.
The cookie value is never written to the log.
"""
import hashlib
import json
import os
import random
import re
import string
import urllib.error
import urllib.request

import xbmc
import xbmcaddon
import xbmcvfs

try:
    from resources.lib.http_headers import BROWSER_USER_AGENT, ACCEPT_LANGUAGE
except ImportError:
    # RunScript (helperscript.py) runs with resources/lib as source dir
    from http_headers import BROWSER_USER_AGENT, ACCEPT_LANGUAGE

ADDON_NAME = "plugin.video.sc"
ADDON_SHORTNAME = "SC"
ADDON = xbmcaddon.Addon(id=ADDON_NAME)

BASE = "https://stripchat.com"
COOKIE_NAME = "stripchat_com_sessionId"
# Same browser User-Agent as all other requests of the add-on, never Kodi's own
UA = BROWSER_USER_AGENT
ACCOUNT_FILE = xbmcvfs.translatePath("special://profile/addon_data/%s/account.json" % ADDON_NAME)
TIMEOUT = 20


def log(msg, level=xbmc.LOGINFO):
    xbmc.log("%s Account: %s" % (ADDON_SHORTNAME, msg), level)


def parse_cookie_input(text):
    """Session id from what the user pasted: the bare value, 'name=value' or a whole Cookie header.
    Returns the value or None."""
    text = (text or "").strip().strip('"').strip("'")
    if not text:
        return None
    match = re.search(re.escape(COOKIE_NAME) + r"\s*=\s*([^;\s]+)", text)
    value = match.group(1) if match else text
    if "=" in value or ";" in value or " " in value:
        return None
    if not re.fullmatch(r"[A-Za-z0-9_\-.%]{16,256}", value):
        return None
    return value


def load():
    """Stored account dict ({session_id, user_id, username}) or None."""
    try:
        with open(ACCOUNT_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if data.get("session_id") else None
    except (OSError, ValueError):
        return None


def save(session_id, user_id, username):
    xbmcvfs.mkdirs(os.path.dirname(ACCOUNT_FILE))
    with open(ACCOUNT_FILE, "w", encoding="utf-8") as f:
        json.dump({"session_id": session_id, "user_id": user_id, "username": username}, f)


def delete():
    if os.path.exists(ACCOUNT_FILE):
        os.remove(ACCOUNT_FILE)


def expire():
    """The site no longer accepts the stored session: remove it, so the online items disappear."""
    log("session expired, stored cookie removed")
    delete()


def session_key(acc):
    """Short hash of the stored session, to tell a new cookie from the old one without keeping the value."""
    return hashlib.sha256(acc["session_id"].encode()).hexdigest()[:12]


def is_connected():
    return load() is not None


def call(session_id, method, path, body=None, timeout=TIMEOUT):
    """One request to the site with the session cookie. Returns (http status, parsed JSON or None)."""
    headers = {"User-Agent": UA, "Accept": "application/json", "Accept-Language": ACCEPT_LANGUAGE, "Content-Type": "application/json",
               "Origin": BASE, "Referer": BASE + "/",
               # The browser sends the "stay logged in" flag too; with it the site renews the session for 30 days
               "Cookie": "%s=%s; stripchat_com_sessionRemember=1" % (COOKIE_NAME, session_id)}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        res = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        res = e
    except (urllib.error.URLError, OSError) as e:
        log("request failed: %s" % e.__class__.__name__, xbmc.LOGWARNING)
        return 0, None
    text = res.read().decode("utf-8", "replace")
    try:
        return res.status, (json.loads(text) if text else None)
    except ValueError:
        return res.status, None


def session_info(session_id, timeout=TIMEOUT):
    """Account data for a session id: dict with user_id, username and the csrf fields.
    None if the site treats the session as a guest (expired or wrong cookie),
    False if the site could not be asked (network, server error)."""
    status, r = call(session_id, "GET", "/api/front/v3/config/initial-dynamic?requestPath=%2Ffavorites", timeout=timeout)
    if status in (401, 403):
        log("session check: http %s, logged in: no" % status)
        return None
    if status != 200 or not isinstance(r, dict):
        log("session check: http %s, no answer" % status)
        return False
    cfg = r.get("initialDynamic", {})
    user = cfg.get("user") or {}
    if not user.get("id") or cfg.get("isGuest"):
        log("session check: http %s, logged in: no" % status)
        return None
    log("session check: http %s, logged in: yes" % status)
    return {"user_id": user["id"], "username": user.get("username") or str(user["id"]),
            "csrfToken": cfg.get("csrfToken"), "csrfTimestamp": cfg.get("csrfTimestamp"),
            "csrfNotifyTimestamp": cfg.get("csrfNotifyTimestamp")}


def favourite_ids(session_id, user_id):
    """Model ids (int) of the account's favourites, or None if the request fails.
    The list follows changes with a delay of a few seconds."""
    status, r = call(session_id, "GET", "/api/front/users/%s/favorites" % user_id)
    if status != 200 or not isinstance(r, dict) or not isinstance(r.get("modelIds"), list):
        log("favourite ids: http %s" % status)
        return None
    return r["modelIds"]


def offline_favourites(session_id, limit=60, max_pages=50):
    """Model dicts of all favourites that are offline (all pages), or None if a request fails."""
    models = []
    for page in range(max_pages):
        status, r = call(session_id, "GET", "/api/front/models/favorites/offline?offset=%d&sortBy=bestMatch&limit=%d"
                         % (page * limit, limit))
        if status != 200 or not isinstance(r, dict):
            log("offline favourites: http %s" % status)
            return None
        batch = r.get("models") or []
        models += batch
        if len(batch) < limit:
            break
    return models


def set_favourite(session_id, model_id, add):
    """Add or remove one online favourite. Returns True on success, False on an error,
    None if the session is no longer valid. Every write gets a fresh csrf token."""
    info = session_info(session_id)
    if not info:
        return info
    uid = info["user_id"]
    if add:
        status, _ = call(session_id, "PUT", "/api/front/users/%s/favorites/%s" % (uid, model_id), csrf_body(info))
    else:
        status, _ = call(session_id, "DELETE", "/api/front/users/%s/favorites" % uid,
                         csrf_body(info, favoriteIds=[model_id]))
    log("favourite %s: http %s" % ("add" if add else "remove", status))
    return status in (200, 204)


def keep_alive(session_id, info):
    """Send the activity signal the site sends from an open browser tab. The answer renews the session
    for 30 days (measured: Set-Cookie with the same value and a new expiry). Returns True on success."""
    status, _ = call(session_id, "PUT", "/api/front/users/%s/activity" % info["user_id"], csrf_body(info), timeout=5)
    log("activity: http %s" % status)
    return status in (200, 204)


def wait_for_favourite(session_id, user_id, model_id, present, timeout=10):
    """Wait until the id list shows the change (it follows with a delay of a few seconds)."""
    monitor = xbmc.Monitor()
    end = timeout
    while end > 0:
        ids = favourite_ids(session_id, user_id)
        if ids is not None and (model_id in ids) == present:
            return True
        if monitor.waitForAbort(1):
            return False
        end -= 1
    return False


def csrf_body(info, **extra):
    """Body for a write request: csrf fields from session_info() plus a random 'uniq'."""
    body = {k: info[k] for k in ("csrfToken", "csrfTimestamp", "csrfNotifyTimestamp")}
    body["uniq"] = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(16))
    body.update(extra)
    return body

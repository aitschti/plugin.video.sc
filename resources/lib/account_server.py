"""Connect the online account: a small web page in the local network takes the session cookie.

Kodi shows the address and a code. The user opens the page on a PC or phone, pastes the cookie
stripchat_com_sessionId and the code. The server runs only while the Kodi dialog is open.
"""
import html
import random
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import xbmc
import xbmcgui

try:
    from resources.lib import account
    from resources.lib.lang import L
except ImportError:
    # RunScript (helperscript.py) runs with resources/lib as source dir
    import account
    from lang import L

PORTS = (8097, 8096, 8095, 8094)
TIME_LIMIT = 600
MAX_BODY = 8192


# Dark page with a red bar, in the colours of the site
STYLE = (
    "*{box-sizing:border-box}"
    "body{margin:0;background:#000;color:#fff;font-family:Inter,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;"
    "font-size:16px;line-height:1.5}"
    "header{background:#a2252d;padding:.9em 1.25em;display:flex;align-items:center;gap:.75em}"
    "header .logo{font-weight:800;font-size:1.4em;letter-spacing:.02em}"
    "header .sub{color:#f3d3d5;font-size:.95em}"
    "main{max-width:38em;margin:2em auto;padding:0 1em}"
    "h1{font-size:1.6em;font-weight:600;margin:0 0 .75em}"
    ".card{background:#1f1f1f;border-radius:10px;padding:1.25em 1.5em;margin-bottom:1.25em}"
    "ol{margin:0;padding-left:1.25em;color:#ddd}li{margin:.35em 0}"
    "code{background:#333;border-radius:4px;padding:.05em .35em;color:#fff}"
    "label{display:block;color:#bbb;font-size:.9em;margin:.9em 0 .35em}"
    "textarea,input{width:100%;background:#2b2b2b;color:#fff;border:1px solid #444;border-radius:8px;"
    "font:inherit;padding:.6em .75em;outline:none}"
    "textarea:focus,input:focus{border-color:#e0313b}"
    "input[name=code]{max-width:8em;letter-spacing:.2em;font-weight:600}"
    "button{display:block;margin-top:1.5em;background:#d7232d;color:#fff;border:0;border-radius:999px;font:inherit;"
    "font-weight:600;padding:.65em 2em;cursor:pointer}button:hover{background:#ec3a43}"
    ".msg{border-radius:8px;padding:.75em 1em;margin-bottom:1.25em}"
    ".err{background:#3a1215;border-left:4px solid #e0313b}"
    ".ok{background:#12301b;border-left:4px solid #2fbf5b}")


def _page(body_html):
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>SC</title><style>" + STYLE + "</style></head><body>"
            "<header><span class='logo'>SC</span><span class='sub'>%s</span></header><main>"
            % html.escape(L(30800, "Online account")) +
            body_html + "</main></body></html>").encode("utf-8")


def _form(message=""):
    e = html.escape
    return _page(
        "<h1>%s</h1>" % e(L(30816, "Connect SC to your Stripchat account")) +
        (message or "") +
        "<div class='card'><ol><li>%s</li><li>%s</li><li>%s</li></ol></div>" % (
            e(L(30817, "Log in on stripchat.com in a browser.")),
            e(L(30836, "Open the cookies of https://stripchat.com. Chrome, Edge: F12 > Application > Cookies. "
                       "Firefox: Shift+F9 (Storage) > Cookies.")),
            e(L(30837, "Copy the value of {0} and paste it below, together with the code shown in Kodi."))
            .replace("{0}", "<code>stripchat_com_sessionId</code>")) +
        "<form method='post' class='card'><label for='cookie'>%s</label>"
        "<textarea id='cookie' name='cookie' rows='3' autocomplete='off' spellcheck='false'></textarea>"
        % e(L(30818, "Session cookie")) +
        "<label for='code'>%s</label><input id='code' name='code' inputmode='numeric' maxlength='4' autocomplete='off'>"
        % e(L(30819, "Code shown in Kodi")) +
        "<button type='submit'>%s</button></form>" % e(L(30820, "Connect")))


def _done(info=None):
    text = html.escape(L(30821, "Connected. You can close this page."))
    if info:
        text = html.escape(L(30807, "Connected as {0}.").format(info["username"])) + "<br>" + text
    return _page("<div class='msg ok'>%s</div>" % text)


def _local_ip():
    ip = xbmc.getIPAddress()
    if ip and not ip.startswith("127."):
        return ip
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("192.0.2.1", 9))  # no packet is sent, only the route is looked up
        ip = s.getsockname()[0]
        s.close()
    except OSError:
        pass
    return ip or "127.0.0.1"


def _make_handler(code, state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass  # requests may carry the cookie, keep them out of the log

        def _send(self, content, status=200):
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if state.get("result"):
                self._send(_done())
            else:
                self._send(_form())

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self._send(_form(), 413)
                return
            fields = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
            err = lambda text: "<div class='msg err'>%s</div>" % html.escape(text)
            with state["lock"]:
                if state.get("result"):
                    self.do_GET()
                    return
                state["tries"] = state.get("tries", 0) + 1
                if state["tries"] > 10:
                    self._send(_form(err(L(30809, "Wrong code."))), 429)
                    return
                if (fields.get("code") or [""])[0].strip() != code:
                    self._send(_form(err(L(30809, "Wrong code."))), 403)
                    return
                session_id = account.parse_cookie_input((fields.get("cookie") or [""])[0])
                info = account.session_info(session_id) if session_id else None
                if not info:
                    self._send(_form(err(L(30808, "The cookie was not accepted. Check that you are logged in on "
                                                  "stripchat.com and copy it again."))), 400)
                    return
                account.save(session_id, info["user_id"], info["username"])
                state["result"] = info
                self._send(_done(info))

    return Handler


def connect_dialog():
    """Run the connection page while a Kodi dialog shows address and code. Returns the account info or None."""
    title = L(30802, "Connect online account")
    code = "%04d" % random.randint(0, 9999)
    state = {"lock": threading.Lock()}
    server = None
    for port in PORTS:
        try:
            server = ThreadingHTTPServer(("", port), _make_handler(code, state))
            break
        except OSError as e:
            account.log("port %d not available: %s" % (port, e), xbmc.LOGWARNING)
    if server is None:
        xbmcgui.Dialog().ok(title, L(30810, "Could not start the connection page: {0}").format(", ".join(map(str, PORTS))))
        return None
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = "http://%s:%d" % (_local_ip(), server.server_address[1])
    account.log("connection page started on port %d" % server.server_address[1])
    monitor = xbmc.Monitor()
    dlg = xbmcgui.DialogProgress()
    text = L(30804, "Open this address in a browser on your PC or phone (same network):") + "\n[B]%s[/B]\n" % url + \
        L(30805, "Code: {0}").format("[B]%s[/B]" % code)
    dlg.create(title, text)
    start = time.time()
    try:
        while not state.get("result"):
            if dlg.iscanceled() or monitor.waitForAbort(0.5) or time.time() - start > TIME_LIMIT:
                break
            dlg.update(int((time.time() - start) * 100 / TIME_LIMIT), text)
    finally:
        dlg.close()
        server.shutdown()
        server.server_close()
        thread.join(5)
        account.log("connection page stopped")
    info = state.get("result")
    if info:
        xbmcgui.Dialog().ok(title, L(30807, "Connected as {0}.").format(info["username"]))
    return info

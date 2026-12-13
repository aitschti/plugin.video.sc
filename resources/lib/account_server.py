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


def _page(body_html):
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>SC</title><style>body{font-family:sans-serif;max-width:40em;margin:2em auto;padding:0 1em;line-height:1.4}"
            "textarea,input{width:100%;box-sizing:border-box;font-size:1em;padding:.4em}"
            "button{font-size:1em;padding:.5em 1.5em;margin-top:1em}.err{color:#b00}.ok{color:#070}</style></head>"
            "<body>" + body_html + "</body></html>").encode("utf-8")


def _form(message=""):
    e = html.escape
    return _page(
        "<h2>%s</h2>" % e(L(30816, "Connect SC to your Stripchat account")) +
        (message or "") +
        "<p>%s</p>" % e(L(30817, "Log in on stripchat.com in a browser. Chrome, Edge: F12 > Application > Cookies > "
                                 "https://stripchat.com. Firefox: Shift+F9 (Storage) > Cookies > https://stripchat.com. "
                                 "Copy the value of stripchat_com_sessionId.")) +
        "<form method='post'><label>%s<br><textarea name='cookie' rows='3' autocomplete='off'></textarea></label>"
        % e(L(30818, "Session cookie")) +
        "<p><label>%s<br><input name='code' inputmode='numeric' autocomplete='off'></label></p>"
        % e(L(30819, "Code shown in Kodi")) +
        "<button type='submit'>%s</button></form>" % e(L(30820, "Connect")))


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
                self._send(_page("<p class='ok'>%s</p>" % html.escape(L(30821, "Connected. You can close this page."))))
            else:
                self._send(_form())

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self._send(_form(), 413)
                return
            fields = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
            err = lambda text: "<p class='err'>%s</p>" % html.escape(text)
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
                self._send(_page("<p class='ok'>%s</p><p>%s</p>" % (
                    html.escape(L(30807, "Connected as {0}.").format(info["username"])),
                    html.escape(L(30821, "Connected. You can close this page.")))))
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

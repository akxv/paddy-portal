"""Paddy Portal on your own computer.

    python3 run.py            open the portal and keep it up to date (checks every 6 hours)
    python3 run.py --own      collect everything from the websites itself, without the online copy
    python3 run.py --offline  open it without fetching anything

Needs Python 3.8 or newer. Nothing else has to be installed.
"""
import datetime, functools, http.server, io, json, os, re, sys, threading, time, webbrowser, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
PORT, EVERY = 8765, 6 * 3600
busy = threading.Lock()
COPY = "https://codeload.github.com/akxv/paddy-portal/zip/refs/heads/main"
DATA = re.compile(r"^[^/]+/((?:data|docs/data)/(?:[a-z0-9_-]+/)*[a-z0-9_-]+\.json|docs/lib/names\.json)$")


def made():
    """When the data on this computer was built."""
    try:
        with open(os.path.join(ROOT, "docs", "data", "core.json"), encoding="utf8") as f:
            return datetime.datetime.fromisoformat(json.load(f)["at"])
    except (OSError, ValueError, KeyError):
        return None


def copy_online():
    """Take the newest data from the online portal. Only data files are copied, never program files."""
    from paddy.net import fetch
    z = zipfile.ZipFile(io.BytesIO(fetch(COPY, timeout=120, tries=2)))
    files = {}
    for n in z.namelist():
        m = DATA.match(n)
        if m and not m.group(1).endswith("settings.json"):
            files[m.group(1)] = z.read(n)
            json.loads(files[m.group(1)])
    at = datetime.datetime.fromisoformat(json.loads(files["docs/data/core.json"])["at"])
    mine = made()
    if mine and at <= mine:
        return False
    for n, raw in files.items():
        p = os.path.join(ROOT, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "wb") as f:
            f.write(raw)
        os.replace(p + ".tmp", p)
    print("Copied the online data of", at.strftime("%d %B, %H:%M"))
    return True


def refresh(history=2):
    if not busy.acquire(False):
        return False
    try:
        from paddy import update
        update.main(["--history", str(history)])
    except Exception as e:
        print("Update stopped:", e, "\nThe portal keeps showing the last good data.")
    finally:
        busy.release()
    return True


def loop():
    last = 0
    while True:
        if time.time() - last > EVERY:
            last = time.time()
            if "--own" not in sys.argv:
                try:
                    with busy:
                        copy_online()
                except Exception as e:
                    print("The online copy was not reachable:", e)
            t = made()
            if not t or (datetime.datetime.now(t.tzinfo) - t).total_seconds() > 15 * 3600:
                refresh()
        time.sleep(60)


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".js": "text/javascript", ".json": "application/json", ".woff2": "font/woff2"})

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_POST(self):
        local = self.headers.get("Origin") in ("http://localhost:%d" % PORT, "http://127.0.0.1:%d" % PORT)
        if self.path != "/update" or not local:
            return self.send_error(404)
        started = not busy.locked()
        if started:
            threading.Thread(target=refresh, daemon=True).start()
        self.send_response(202)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(dict(started=started)).encode())

    def do_GET(self):
        if self.path == "/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            return self.wfile.write(json.dumps(dict(local=True, busy=busy.locked())).encode())
        super().do_GET()

    def log_message(self, *a):
        pass


def main():
    if "--offline" not in sys.argv:
        threading.Thread(target=loop, daemon=True).start()
    url = "http://localhost:%d/" % PORT
    try:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=os.path.join(ROOT, "docs")))
    except OSError:
        print("The portal is already running:", url)
        return webbrowser.open(url)
    print("Paddy Portal is open at", url, "\nLeave this window open. Press Control and C to stop.")
    if "--quiet" not in sys.argv:
        threading.Timer(.8, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

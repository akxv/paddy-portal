"""Paddy Portal on your own computer.

    python3 run.py            open the portal and keep it up to date (checks every 6 hours)
    python3 run.py --offline  open it without fetching anything

Needs Python 3.8 or newer. Nothing else has to be installed.
"""
import functools, http.server, json, os, sys, threading, time, webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
PORT, EVERY = 8765, 6 * 3600
busy = threading.Lock()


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
    core = os.path.join(ROOT, "docs", "data", "core.json")
    while True:
        if not os.path.exists(core) or time.time() - os.path.getmtime(core) > EVERY:
            refresh()
        time.sleep(300)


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

"""Small HTTP helper. Standard library only, with a curl fallback for Macs without certificates."""
import json, shutil, subprocess, threading, time, urllib.error, urllib.parse, urllib.request

UA = "Mozilla/5.0 (compatible; paddy-portal/1.0; +https://github.com/akxv/paddy-portal)"
_last = {}
_lock = threading.Lock()


class FetchError(Exception):
    pass


def _pace(host, gap):
    with _lock:
        wait = _last.get(host, 0) + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()


def _curl(url, body, headers, timeout):
    if not shutil.which("curl"):
        raise FetchError("no certificate and no curl")
    cmd = ["curl", "-sSL", "--fail", "--max-time", str(timeout), url]
    for k, v in headers.items():
        cmd += ["-H", "%s: %s" % (k, v)]
    if body is not None:
        cmd += ["--data-binary", "@-"]
    p = subprocess.run(cmd, input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise FetchError("curl: " + p.stderr.decode("utf8", "ignore")[:150])
    return p.stdout


def fetch(url, params=None, post=None, tries=3, timeout=60, gap=1.0):
    """Return bytes. `gap` is the least number of seconds between calls to one website."""
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    host = urllib.parse.urlsplit(url).netloc
    headers = {"User-Agent": UA, "Accept": "*/*"}
    body = None
    if post is not None:
        body = json.dumps(post).encode()
        headers["Content-Type"] = "application/json"
    err = ""
    for n in range(tries):
        _pace(host, gap)
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            err = "HTTP %s" % e.code
            if e.code == 429:
                time.sleep(45)
            elif 400 <= e.code < 500:
                break
        except Exception as e:
            err = str(e)[:150] or type(e).__name__
            if "CERTIFICATE" in err.upper():
                return _curl(url, body, headers, timeout)
        time.sleep(3 * (n + 1))
    raise FetchError("%s: %s" % (host, err))


def get_json(url, **k):
    raw = fetch(url, **k)
    try:
        return json.loads(raw)
    except ValueError:
        raise FetchError("%s did not return data" % urllib.parse.urlsplit(url).netloc)


def get_text(url, **k):
    return fetch(url, **k).decode("utf8", "replace")

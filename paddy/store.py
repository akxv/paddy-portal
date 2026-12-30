"""Data on disk: small JSON files, written safely, plus a log of how every source did."""
import datetime as dt, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "docs", "data")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def now():
    return dt.datetime.now(IST)


def load(name, default=None, base=DATA):
    try:
        with open(os.path.join(base, name + ".json"), encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {} if default is None else default


def save(name, obj, base=DATA):
    path = os.path.join(base, name + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(obj, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    os.replace(tmp, path)


class Log:
    """One line per source. A failed source keeps its last good data and says so."""

    def __init__(self):
        self.d = load("sources")

    def run(self, key, title, url, fn, *a, **k):
        r = self.d.setdefault(key, {})
        r.update(title=title, url=url, tried=now().isoformat(timespec="minutes"))
        try:
            note = fn(*a, **k)
            r.update(ok=True, good=r["tried"], note=str(note or ""), error="")
        except Exception as e:
            r.update(ok=False, error=(str(e) or type(e).__name__)[:200])
        print(("ok   " if r["ok"] else "FAIL ") + key, r.get("note") if r["ok"] else r["error"], flush=True)
        save("sources", self.d)
        return r["ok"]


def ym(y, m):
    return "%04d-%02d" % (y, m)


def shift(k, n):
    y, m = int(k[:4]), int(k[5:7])
    t = y * 12 + m - 1 + n
    return ym(t // 12, t % 12 + 1)


def this_month():
    t = now()
    return ym(t.year, t.month)

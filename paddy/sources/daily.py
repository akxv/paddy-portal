"""Daily market prices by variety: data.gov.in with your own free key, else an open GitHub copy of the same feed."""
import csv, gzip, io, json, os, statistics
from collections import defaultdict
from .. import store
from ..net import fetch, get_json, FetchError
from .agmarknet import st, clean

GOV = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
COPY = "https://raw.githubusercontent.com/njtek/india-open-data/data/mandi/raw/%s/%s.csv.gz"
COPY2 = "https://raw.githubusercontent.com/yadulsthiray99/aajkamandi/main/data/daily/%s.json.gz"
NEAR = ("Maharashtra", "Chhattisgarh")       # keep each market and variety here; elsewhere the newest only
KEEP = 150


def crop_of(name):
    n = name.lower()
    if "basmati" in n:
        return None
    return "paddy" if n.startswith("paddy") else "rice" if n == "rice" else None


def key():
    return os.environ.get("DATA_GOV_API_KEY") or store.load("settings").get("data_gov_api_key") or ""


def from_gov(k):
    rows = []
    for c in ("Paddy(Common)", "Rice"):
        off = 0
        while True:
            j = get_json(GOV, params={"api-key": k, "format": "json", "limit": 1000, "offset": off, "filters[commodity]": c}, tries=2, timeout=40)
            r = j.get("records", [])
            rows += r
            off += len(r)
            if len(r) < 1000 or off >= int(j.get("total", 0) or 0):
                break
    out = defaultdict(list)
    for r in rows:
        d, m, y = r["arrival_date"].split("/")
        out["%s-%s-%s" % (y, m, d)].append(r)
    return out


def from_copy(day):
    try:
        raw = fetch(COPY % (day[:4], day), tries=1, gap=.1)
        return list(csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(raw)), encoding="utf8")))
    except FetchError:
        return json.loads(gzip.decompress(fetch(COPY2 % day, tries=1, gap=.1)))


def add(D, day, rows):
    """D: per crop {'dist':{day:{state|district:median}}, 'mkt':{state|district|market|variety:{day:price}}}"""
    g, n = defaultdict(list), 0
    for r in rows:
        c = crop_of(r["commodity"])
        try:
            v = float(r["modal_price"])
        except (TypeError, ValueError):
            continue
        if not c or not clean(c, v):
            continue
        s, d = st(r["state"]), r["district"].strip()
        mk = " ".join(r["market"].replace("APMC", "").split()) or r["market"]
        g[c, s + "|" + d].append(v)
        t = D[c]["mkt"].setdefault("|".join((s, d, mk, " ".join(r["variety"].split()))), {})
        t[day] = round(v)
        n += 1
        if s not in NEAR:
            for x in sorted(t)[:-2]:
                del t[x]
    for (c, k), v in g.items():
        D[c]["dist"].setdefault(day, {})[k] = round(statistics.median(v))
    return n


def update(today=None):
    import datetime as dt
    today = today or store.now().date()
    D = store.load("daily") or {}
    for c in ("paddy", "rice"):
        D.setdefault(c, dict(dist={}, mkt={}))
    n, days, via = 0, set(), set()
    if key():
        try:
            for day, rows in from_gov(key()).items():
                n += add(D, day, rows)
                days.add(day)
                via.add("data.gov.in")
        except Exception as e:
            via.add("key failed: %s" % str(e)[:60])
    have = set(D["paddy"]["dist"]) | set(D["rice"]["dist"])
    for i in range(0, KEEP):
        day = (today - dt.timedelta(days=i)).isoformat()
        if day in days or (i > 4 and day in have):
            continue
        if i > 12 and D.get("_filled"):
            break
        try:
            n += add(D, day, from_copy(day))
            days.add(day)
            via.add("open copy")
        except Exception:
            continue
    if not days:
        raise FetchError("no new daily file")
    D["_filled"] = True
    cut = (today - dt.timedelta(days=KEEP)).isoformat()
    for c in ("paddy", "rice"):
        D[c]["dist"] = {k: v for k, v in D[c]["dist"].items() if k >= cut}
        for k in list(D[c]["mkt"]):
            t = {a: b for a, b in D[c]["mkt"][k].items() if a >= cut}
            if t:
                D[c]["mkt"][k] = t
            else:
                del D[c]["mkt"][k]
    store.save("daily", D)
    return "%d prices, newest day %s (%s)" % (n, max(days), ", ".join(sorted(via)))

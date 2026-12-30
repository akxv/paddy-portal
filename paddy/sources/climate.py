"""Rain (NASA POWER), rain outlook (Open-Meteo) and El Nino (NOAA)."""
import calendar, re
from collections import defaultdict
from .. import store
from ..net import get_json, get_text, FetchError

# One point in the main rice belt of each state, and a rounded share of India's rice output used as its weight.
POINTS = {
    "West Bengal": (23.2, 87.9, 11), "Uttar Pradesh": (26.8, 82.2, 12), "Punjab": (30.9, 75.6, 10), "Telangana": (18.0, 79.3, 12),
    "Odisha": (21.0, 84.2, 6), "Chhattisgarh": (21.2, 81.7, 7), "Bihar": (25.3, 84.3, 6), "Andhra Pradesh": (16.6, 81.5, 6),
    "Tamil Nadu": (10.9, 79.4, 5), "Madhya Pradesh": (22.4, 80.2, 5), "Assam": (26.4, 91.8, 4), "Haryana": (29.7, 76.7, 4),
    "Karnataka": (15.4, 76.6, 3), "Maharashtra": (20.1, 79.65, 3), "Jharkhand": (23.4, 85.4, 2), "Gujarat": (22.6, 72.7, 2),
    "Kerala": (10.7, 76.5, 1), "Uttarakhand": (29.2, 79.5, 1), "Rajasthan": (25.2, 75.9, 1)}
NASA = "https://power.larc.nasa.gov/api/temporal/daily/point"


def rain():
    t = store.load("rain")
    today, n = store.now().date(), 0
    for s, (la, lo, _) in POINTS.items():
        full = s not in t or len(t[s]) < 200
        start = "20010101" if full else "%d0101" % (today.year - (1 if today.month < 3 else 0))
        try:
            j = get_json(NASA, params=dict(parameters="PRECTOTCORR", community="AG", longitude=lo, latitude=la, start=start,
                                           end=today.strftime("%Y%m%d"), format="JSON"), timeout=120, gap=.5)
            v = j["properties"]["parameter"]["PRECTOTCORR"]
        except (FetchError, KeyError):
            continue
        g = defaultdict(list)
        for d, x in v.items():
            if x is not None and x > -90:
                g[d[:4] + "-" + d[4:6]].append(x)
        u = t.setdefault(s, {})
        for k, a in g.items():
            u[k] = [round(sum(a), 1), len(a)]          # mm so far, days with data
        n += 1
    if not n:
        raise FetchError("NASA POWER did not answer")
    store.save("rain", t)
    return "%d of %d states" % (n, len(POINTS))


def outlook():
    la = ",".join(str(p[0]) for p in POINTS.values())
    lo = ",".join(str(p[1]) for p in POINTS.values())
    a = get_json("https://api.open-meteo.com/v1/forecast", params=dict(latitude=la, longitude=lo, daily="precipitation_sum,temperature_2m_max,temperature_2m_min",
                 forecast_days=16, timezone="Asia/Kolkata"))
    b = get_json("https://seasonal-api.open-meteo.com/v1/seasonal", params=dict(latitude=la, longitude=lo, monthly="precipitation_mean,precipitation_anomaly", forecast_days=215))
    o = {}
    for s, x, y in zip(POINTS, a, b):
        m = y["monthly"]
        o[s] = dict(days=x["daily"]["time"], mm=x["daily"]["precipitation_sum"], hi=x["daily"]["temperature_2m_max"], lo=x["daily"]["temperature_2m_min"],
                    months=[k[:7] for k in m["time"]], mean=m["precipitation_mean"], anom=m["precipitation_anomaly"])
    store.save("outlook", dict(at=store.now().isoformat(timespec="minutes"), s=o))
    return "16 days and 6 months ahead for %d states" % len(o)


SEAS = "DJF JFM FMA MAM AMJ MJJ JJA JAS ASO SON OND NDJ".split()


def oni():
    d = {}
    for ln in get_text("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt").splitlines()[1:]:
        p = ln.split()
        if len(p) >= 4 and p[0] in SEAS and int(p[1]) >= 2000:
            d[store.ym(int(p[1]), SEAS.index(p[0]) + 1)] = float(p[3])
    if len(d) < 200:
        raise FetchError("NOAA table looks different")
    E = store.load("enso")
    E["oni"] = d
    store.save("enso", E)
    return "ONI to %s: %.2f" % (max(d), d[max(d)])


MON = {m.upper(): i for i, m in enumerate(calendar.month_abbr) if m}


def read_weekly(t):
    w = {}
    for ln in t.splitlines():
        m = re.match(r"\s*(\d\d)([A-Z]{3})(\d{4})\s+(.*)", ln)
        if m and int(m.group(3)) >= 2023:
            v = re.findall(r"-?\d+\.\d", m.group(4))
            if len(v) >= 6:
                w["%s-%02d-%s" % (m.group(3), MON[m.group(2)], m.group(1))] = float(v[5])
    return w


def weekly():
    w = read_weekly(get_text("https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for"))
    if not w:
        raise FetchError("NOAA weekly table looks different")
    E = store.load("enso")
    E["week"] = w
    store.save("enso", E)
    return "week of %s: %+.1f C" % (max(w), w[max(w)])


def read_chances(h):
    """Rows of season, La Nina, neutral, El Nino from NOAA's table."""
    x = " ".join(re.sub(r"<[^>]+>", " ", h).split())
    r = re.findall(r"\b(%s)\b(?: [A-Z][a-z]{2}){0,3} (\d{1,3}) (\d{1,3}) (\d{1,3})\b" % "|".join(SEAS), x)
    return [(a, int(b), int(c), int(d)) for a, b, c, d in r if 97 <= int(b) + int(c) + int(d) <= 103][:9]


def chances():
    r = read_chances(get_text("https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities/"))
    if len(r) < 5:
        raise FetchError("NOAA probability table not found")
    E = store.load("enso")
    E["prob"] = r                                     # season, La Nina, neutral, El Nino
    E["prob_at"] = store.now().date().isoformat()
    store.save("enso", E)
    return "%s: El Nino %d%%" % (r[0][0], r[0][3])

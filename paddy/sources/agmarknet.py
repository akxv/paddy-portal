"""Agmarknet 2.0 monthly price reports (Ministry of Agriculture). Open, no key, no CAPTCHA.

One call gives a month, the month before and the same month a year earlier, so six calls
cover a year. The running month is month to date.
"""
import time
from .. import store
from ..net import get_json, FetchError

BASE = "https://api.agmarknet.gov.in/v1/price-trend/"
SITE = "https://agmarknet.gov.in"
CROPS = {"paddy": 2, "rice": 3}
MONTHS = "january february march april may june july august september october november december".split()
STATE_FIX = {"Chattisgarh": "Chhattisgarh", "Keralam": "Kerala", "NCT of Delhi": "Delhi",
             "Pondicherry": "Puducherry", "Uttrakhand": "Uttarakhand", "Orissa": "Odisha"}
FIRST = 2001


def st(n):
    n = " ".join(str(n).split())
    return STATE_FIX.get(n, n)


def _cols(row):
    for k, v in row.items():
        if k.startswith("prices_") and v:
            _, m, y = k.split("_")
            try:
                v = float(v)
            except ValueError:
                continue
            if v > 0:
                yield store.ym(int(y), MONTHS.index(m) + 1), round(v, 1)


def report(crop, month, mode, state=None, district=None, variety=False):
    p = dict(report_mode=mode, commodity=CROPS[crop], year=int(month[:4]), month=int(month[5:7]))
    if state:
        p["state"] = state
    if district:
        p["district"] = district
    j = get_json(BASE + ("varietywise" if variety else "wholesale") + "-prices-monthly", params=p, gap=1.1, tries=4)
    if "rows" not in j:
        raise FetchError("Agmarknet: " + str(j.get("message") or j.get("detail") or "no rows")[:120])
    return j["rows"]


def clean(crop, v):
    """Drop typing mistakes: paddy or rice far outside any price ever seen, in Rs per quintal."""
    lo, hi = (150, 9000) if crop == "paddy" else (300, 16000)
    return lo <= v <= hi


def put(tree, path, row, crop):
    for k, v in _cols(row):
        if clean(crop, v):
            t = tree
            for p in path:
                t = t.setdefault(p, {})
            t[k] = v


def filters(crop):
    """States and districts that report this crop."""
    out = {}
    for s in get_json(BASE + "state-filter", params=dict(commodity=CROPS[crop]), gap=1.1)["data"]:
        try:
            d = get_json(BASE + "district-filter", params=dict(commodity=CROPS[crop], state=s["state_id"]), gap=1.1)["data"]
        except FetchError:
            d = []
        out[st(s["state_name"])] = dict(id=s["state_id"], districts={x["district_name"].strip(): x["district_id"] for x in d})
    return out


def ids(crop):
    f = store.load("agm_ids")
    if crop not in f or f.get("_when", "") < store.shift(store.this_month(), -1):
        for c in CROPS:
            f[c] = filters(c)
        f["_when"] = store.this_month()
        store.save("agm_ids", f)
    return f[crop]


def states(crop, month):
    t = store.load("p_state_" + crop)
    rows = report(crop, month, "Statewise")
    for r in rows:
        put(t, [st(r["state"])], r, crop)
    store.save("p_state_" + crop, t)
    return "%d states" % len(rows)


def varieties(crop, month):
    t = store.load("p_var_" + crop)
    rows = report(crop, month, "Statewise", variety=True)
    for r in rows:
        put(t, [st(r["state"]), " ".join(r["variety"].split())], r, crop)
    store.save("p_var_" + crop, t)
    return "%d state and variety pairs" % len(rows)


def districts(crop, month, only=None):
    t = store.load("p_dist_" + crop)
    n = bad = 0
    for s, o in ids(crop).items():
        if only and s not in only:
            continue
        try:
            rows = report(crop, month, "Districtwise", state=o["id"])
        except FetchError:
            bad += 1
            if bad > 4:
                raise
            continue
        for r in rows:
            put(t, [s, r["district"].strip()], r, crop)
            n += 1
    store.save("p_dist_" + crop, t)
    return "%d districts" % n + (", %d states did not answer" % bad if bad else "")


def dvarieties(crop, month, only):
    t = store.load("p_dvar_" + crop)
    n = 0
    for s in only:
        o = ids(crop).get(s)
        if o:
            for r in report(crop, month, "Districtwise", state=o["id"], variety=True):
                put(t, [s, r["district"].strip(), " ".join(r["variety"].split())], r, crop)
                n += 1
    store.save("p_dvar_" + crop, t)
    return "%d district and variety pairs" % n


def markets(crop, month, pairs, budget=600):
    """Market prices, one district a call. `pairs` is a list of (state, district)."""
    t = store.load("p_mkt_" + crop)
    f, n, t0 = ids(crop), 0, time.time()
    done = 0
    for s, d in pairs:
        if time.time() - t0 > budget:
            break
        i = f.get(s, {}).get("districts", {}).get(d)
        if not i:
            continue
        try:
            rows = report(crop, month, "Marketwise", state=f[s]["id"], district=i)
        except FetchError:
            continue
        done += 1
        for r in rows:
            put(t, [s, d, " ".join(str(r["market"]).replace("APMC", "").split()) or r["market"]], r, crop)
            n += 1
    store.save("p_mkt_" + crop, t)
    return "%d markets in %d districts" % (n, done)

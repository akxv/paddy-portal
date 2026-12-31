"""Turns the stored data into the small files the portal page reads."""
import math, os, re, shutil
from . import analysis as an, news, store
from .sources.climate import POINTS
from .stats import mean, ols, dot
from .store import shift

CROPS = ("paddy", "rice")
MIXED = {"Punjab", "Haryana", "Delhi", "Rajasthan", "Uttarakhand", "Chandigarh", "Himachal Pradesh", "Jammu and Kashmir"}   # basmati and common paddy share one average


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def arr(s):
    """{"2001-05": 1, "2001-07": 3} -> ["2001-05", [1, null, 3]]"""
    if not s:
        return None
    a, b, v, k = min(s), max(s), [], min(s)
    while k <= b:
        x = s.get(k)
        v.append(None if x is None else round(x) if abs(x) >= 100 else round(x, 2))
        k = shift(k, 1)
    return [a, v]


def tidy(s):
    """Remove one-month spikes that jump away by more than 60% and come straight back: typing errors."""
    o = dict(s)
    for k in list(s):
        a, b = s.get(shift(k, -1)), s.get(shift(k, 1))
        if a and b and abs(math.log(a / b)) < .25 and abs(math.log(s[k] / math.sqrt(a * b))) > .47:
            del o[k]
    return o


def national(T):
    """All-India price: rice-output weights, chained so a state joining or leaving does not move it."""
    ks = sorted(set(k for s in T for k in T[s]))
    last = max(ks)
    lv = [(T[s][k], POINTS[s][2]) for s in T if s in POINTS for k in [max(T[s])] if k >= shift(last, -2)]
    out = {last: sum(a * b for a, b in lv) / sum(b for _, b in lv)}
    for k in reversed(ks[:-1]):
        n = shift(k, 1)
        if n not in out:
            break
        c = [(math.log(T[s][n] / T[s][k]), POINTS[s][2]) for s in T if s in POINTS and k in T[s] and n in T[s]]
        if len(c) < 3:
            break
        out[k] = out[n] / math.exp(sum(a * b for a, b in c) / sum(b for _, b in c))
    return {k: round(v, 1) for k, v in out.items()}


def rain_years(R):
    """June-September rain by state as % of that state's 2001-2020 average, and a rice-belt index."""
    out, nat = {}, {}
    for s, t in R.items():
        y = {}
        for k in t:
            yr = int(k[:4])
            m = [t.get("%d-%02d" % (yr, i)) for i in (6, 7, 8, 9)]
            if all(m) and sum(x[1] for x in m) >= 115:
                y[yr] = sum(x[0] for x in m)
        n = [y[k] for k in y if 2001 <= k <= 2020]
        if len(n) >= 15:
            out[s] = {k: round(100 * v / mean(n)) for k, v in y.items()}
    for yr in range(2001, 2070):
        v = [(out[s][yr], POINTS[s][2]) for s in out if yr in out[s]]
        if len(v) >= max(8, .8 * len(out)):
            nat[yr] = round(sum(a * b for a, b in v) / sum(b for _, b in v), 1)
    return out, nat


def annual(A, U, nat):
    """Fill the yearly inputs from live sources when the official figure is not in the file yet. Says where each came from."""
    A = {k: (dict(v) if isinstance(v, dict) else v) for k, v in A.items()}
    fill = {}
    for k, u in (("crop", "out"), ("exports", "exp"), ("stocks", "stk")):
        for y, v in U.get(u, {}).items():
            if v and int(y) >= int(max(A[k])):
                if A[k].get(y) != v:
                    A[k][y] = v
                fill[k + y] = "USDA " + U.get("when", "")
    both = [y for y in nat if str(y) in A["monsoon"]]
    fit = None
    if len(both) >= 15:
        b, r2, sd, _ = ols([[nat[y]] for y in both], [A["monsoon"][str(y)] for y in both])
        fit = dict(b=b, r2=round(r2, 2), sd=round(sd, 1))
        for y in nat:
            if str(y) not in A["monsoon"] and y > int(max(A["monsoon"])):
                A["monsoon"][str(y)] = round(dot(b, [nat[y]]))
                fill["monsoon%d" % y] = "Estimated from NASA rain"
    return A, fill, fit


def outside(W, E, FX, A):
    """Signals from outside the mandi. Each is a dict month -> value known in that month."""
    def chg(d, n):
        return {k: 100 * (d[k] / d[shift(k, -n)] - 1) for k in d if d.get(shift(k, -n))}
    lag = lambda d, n: {shift(k, n): v for k, v in d.items()}
    msp = {}
    for y, v in A["msp"].items():
        for i in range(12):
            msp[shift("%s-10" % y, i)] = v
    mon = {}
    for y, v in A["monsoon"].items():
        for i in range(12):
            mon[shift("%s-10" % y, i)] = v
    ys = sorted(int(y) for y in A["crop"])
    crop = {}
    for y in ys:
        if y - 1 in ys:
            for i in range(12):
                crop[shift("%d-11" % y, i)] = 100 * (A["crop"][str(y)] / A["crop"][str(y - 1)] - 1)

    def X(s):
        r = [("level", "Price against support price", "%", {k: 100 * s[k] / msp[k] for k in s if k in msp}),
             ("speed", "Price change in 6 months", "%", chg(s, 6)),
             ("monsoon", "Last monsoon", "% of normal", mon), ("crop", "Change in India's rice crop", "%", crop),
             ("oni", "El Nino index", "C", lag(E.get("oni", {}), 1)),
             ("thai", "Thai rice price, 6-month change", "%", lag(chg(W.get("thai5", {}), 6), 1)),
             ("urea", "World urea price, 6-month change", "%", lag(chg(W.get("urea", {}), 6), 1)),
             ("rupee", "Dollar against rupee, 12-month change", "%", chg(FX.get("m", {}), 12))]
        return r
    return X


def region(s, A, X, crop, deep=True, drivers=False):
    s = tidy(s)
    o = dict(s=arr(s))
    if len(s) < 6:
        return o
    at = max(s)
    r = an.hold(s)
    o.update(hold=r, season=an.season(s))
    if deep and len(s) >= 48:
        T = an.forecast_test(s)
        o["test"] = {str(k): v for k, v in T.items()}
        o["path"] = an.path(s, T)
        o["grid"] = an.grid(s)
        o["replay"] = an.test_verdict(s)
        o["signals"] = an.signals(s, X)
    if drivers and crop == "paddy":
        F = an.pack(s, A)
        if F:
            o["factor"] = F
    n = sum(x["vote"] for x in o.get("signals", []))
    o["tilt_sig"] = round(max(-1.5, min(1.5, .5 * n)), 2)
    return o


def summary(s, o, msp, tilt, mixed=False):
    s = tidy(s)
    if not s:
        return None
    at = max(s)
    P = s[at]
    y, m3 = s.get(shift(at, -12)), s.get(shift(at, -3))
    t = max(-3, min(3, tilt + o.get("tilt_sig", 0)))
    v = an.verdict(o.get("hold", []), t, mixed) if at >= shift(store.this_month(), -3) else dict(v="none")      # no judgment on old prices
    return dict(p=round(P), at=at, yoy=round(100 * (P / y - 1), 1) if y else None, m3=round(100 * (P / m3 - 1), 1) if m3 else None,
                msp=round(100 * (P / msp - 1), 1), v=v["v"], net=v.get("net"), win=v.get("win"), to=v.get("to"), n=len(s))


def run():
    A0, U, W, E, FX = store.load("annual"), store.load("usda"), store.load("world"), store.load("enso"), store.load("fx")
    R, O, N = store.load("rain"), store.load("outlook"), store.load("news", []) or []
    byst, nat = rain_years(R)
    A, fill, fit = annual(A0, U, nat)
    yr = store.now().year if store.now().month >= 6 else store.now().year - 1
    n_, v_ = news.msp_seen(N)
    if n_ >= 3 and str(yr) not in A["msp"] and 1.0 <= v_ / float(A["msp"][max(A["msp"])]) <= 1.15:
        A["msp"][str(yr)] = v_
        fill["msp%d" % yr] = "Reported by %d news outlets" % n_
    msp = A["msp"][max(A["msp"])]
    X = outside(W, E, FX, A)
    NP = news.pressure(N)
    NT = news_test()
    best = max([t["r"] for h, t in (NT or {}).items() if h in ("3", "6")], default=0)
    cap = 1.5 if best >= .2 else .5                       # news earns weight only if old headlines came before price moves
    tilt = round(cap * NP["index"] / 100.0, 2)
    C = an.crop_on_rain(A)
    D = store.load("daily")
    out = os.path.join(store.OUT, "r")
    if os.path.isdir(out):
        shutil.rmtree(out)
    core = dict(at=store.now().isoformat(timespec="minutes"), crops={}, annual=A, fill=fill, rainfit=fit, rainyears=nat, croprain=C, msp=msp,
                enso=E, outlook=O, fx=FX, weights={k: v[2] for k, v in POINTS.items()}, tilt=tilt, cost=an.COST,
                world={k: arr({a: b for a, b in v.items() if a >= "2003-01"}) for k, v in W.items()},
                usda={k: v for k, v in U.items()},
                news=dict(index=NP["index"], topics=NP["topics"], stories=NP["stories"][:60], n=len(N), hist=store.load("news_index")),
                newsold=NT, newscap=cap, sources=store.load("sources"))
    rn = {}
    for s, t in R.items():
        norm = [round(mean([t[k][0] for k in t if int(k[5:7]) == m and 2001 <= int(k[:4]) <= 2020] or [0])) for m in range(1, 13)]
        rn[s] = dict(norm=norm, years=byst.get(s, {}), mm=arr({k: v[0] for k, v in t.items() if k >= "2015-01"}))
    core["rain"] = rn
    index = {}
    for crop in CROPS:
        TS, TD, TM = store.load("p_state_" + crop), store.load("p_dist_" + crop), store.load("p_mkt_" + crop)
        TV, TDV = store.load("p_var_" + crop), store.load("p_dvar_" + crop)
        day = D.get(crop, dict(dist={}, mkt={}))
        if not TS:
            continue
        IN = national({k: tidy(v) for k, v in TS.items()})
        o = region(IN, A, X, crop, True, True)
        c = core["crops"][crop] = dict(india=dict(o, sum=summary(IN, o, msp, tilt)), states={})
        index[crop] = {}
        for s in sorted(TS):
            if len(TS[s]) < 6 or TS[s][max(TS[s])] > 2.2 * IN[max(IN)]:      # a handful of odd reports is not a state price
                continue
            o = region(TS[s], A, X, crop, True, True)
            sm = summary(TS[s], o, msp, tilt, s in MIXED)
            ann = {}
            for k, v in tidy(TS[s]).items():
                ann.setdefault(k[:4], []).append(v)
            c["states"][s] = dict(sm, ann={k: round(mean(v)) for k, v in ann.items()}, f=slug(s))
            F = dict(name=s, state=o, d={}, var={}, mixed=s in MIXED)
            for d in sorted(TD.get(s, {})):
                if len(TD[s][d]) < 2:
                    continue
                x = region(TD[s][d], A, X, crop, True, s in ("Maharashtra", "Chhattisgarh", "Telangana", "Madhya Pradesh"))
                x["sum"] = summary(TD[s][d], x, msp, tilt, s in MIXED)
                x["mk"] = {m: arr(v) for m, v in TM.get(s, {}).get(d, {}).items() if v}
                x["var"] = {m: arr(v) for m, v in TDV.get(s, {}).get(d, {}).items() if v}
                dd = {k: v[s + "|" + d] for k, v in day["dist"].items() if s + "|" + d in v}
                x["day"] = sorted(dd.items())[-90:]
                now = []
                for k, v in day["mkt"].items():
                    p = k.split("|")
                    if p[0] == s and p[1] == d:
                        z = sorted(v.items())
                        now.append([p[2], p[3], z[-1][0], z[-1][1], z[-2][1] if len(z) > 1 else None])
                x["now"] = sorted(now, key=lambda q: (q[2], q[3]), reverse=True)[:60]
                F["d"][d] = x
            F["var"] = {k: arr(v) for k, v in TV.get(s, {}).items() if len(v) >= 2 and max(v) >= shift(max(TS[s]), -11)}
            store.save("r/%s/%s" % (crop, slug(s)), F, store.OUT)
            index[crop][s] = {d: F["d"][d].get("sum") for d in F["d"]}
        dist = [z for q in index[crop].values() for z in q.values() if z]
        c["count"] = dict(states=len(c["states"]), districts=len(dist), markets=len(set(k.rsplit("|", 1)[0] for k in day["mkt"])), prices=sum(len(v) for s in TD.values() for v in s.values()))
        c["days"] = sorted(day["dist"])[-1:] or None
    core["index"] = {c: {s: {d: v and [v["p"], v["yoy"], v["msp"], v["v"], v["net"], v["at"], v["win"], v["to"]] for d, v in ds.items()} for s, ds in index[c].items()} for c in index}
    core["replay"] = replay_all(core)
    core["trust"] = {c: {k: r["avg"] > 0 for k, r in t.items() if k != "sell" and r["n"] >= 100} for c, t in core["replay"].items()}
    for c, o in core["crops"].items():                      # advice that lost money across the country is withdrawn for that crop
        T = core["trust"].get(c, {})
        for sm in [o["india"]["sum"]] + list(o["states"].values()):
            sm["v"] = an.allow(sm["v"], T)
        for ds in core["index"][c].values():
            for a in ds.values():
                if a:
                    a[3] = an.allow(a[3], T)
        for ds in index[c].values():
            for a in ds.values():
                if a:
                    a["v"] = an.allow(a["v"], T)
    core["record"], core["changes"] = record(core, index)
    store.save("core", core, store.OUT)
    return core


def record(core, index):
    """Save each month's forecasts for all states, mark the old ones, and note judgments that changed."""
    L, C = {k: v for k, v in store.load("record").items() if k >= "2026-12"}, store.load("changes", []) or []
    seen = store.load("verdicts")
    d = []
    for crop, c in core["crops"].items():
        reg = dict(c["states"].items())
        for s, sm in reg.items():
            f = store.load("r/%s/%s" % (crop, sm["f"]), base=store.OUT)["state"]
            now = an_open(f["s"])
            at = max(now)
            if f.get("path") and at >= shift(store.this_month(), -1) and at >= "2026-12":
                L.setdefault(at, {})[crop + "|" + s] = dict(p=now[at], f=f["path"][:6])
            for m, t in L.items():
                r = t.get(crop + "|" + s)
                for k, mid, lo, hi in (r["f"] if r else []):
                    if k in now and k < at:                # only finished months
                        d.append((abs(mid / now[k] - 1), abs(r["p"] / now[k] - 1), lo <= now[k] <= hi))
        for s, ds in index.get(crop, {}).items():
            for n, v in [(s, c["states"][s])] + ([(x + ", " + s, y) for x, y in ds.items()] if s in ("Maharashtra", "Chhattisgarh") else []):
                if v:
                    k = crop + "|" + n
                    if k in seen and seen[k] != v["v"] and "none" not in (seen[k], v["v"]):
                        C.insert(0, dict(d=store.now().date().isoformat(), crop=crop, place=n, **{"from": seen[k], "to": v["v"]}))
                    seen[k] = v["v"]
    store.save("record", L)
    store.save("verdicts", seen)
    store.save("changes", C[:80])
    out = dict(since=min(L) if L else None, open=sum(len(r["f"]) for t in L.values() for r in t.values()) - len(d))
    if d:
        out["done"] = dict(n=len(d), miss=round(100 * mean([x[0] for x in d]), 1), same=round(100 * mean([x[1] for x in d]), 1), inside=round(100 * mean([x[2] for x in d])))
    return out, C[:20]


def replay_all(core):
    """How the sell or store rule did in every district and state, leaving out places that mix basmati."""
    out = {}
    for crop, c in core["crops"].items():
        t = {}
        for s, sm in c["states"].items():
            if s in MIXED:
                continue
            F = store.load("r/%s/%s" % (crop, sm["f"]), base=store.OUT)
            for o in F["d"].values():
                for v, r in (o.get("replay") or {}).items():
                    a = t.setdefault(v, [0, 0.0, 0.0, 0])
                    a[0] += r["n"]
                    a[1] += r["n"] * r["avg"]
                    a[2] += r["n"] * r["right"]
                    a[3] += 1
        out[crop] = {v: dict(n=a[0], avg=round(a[1] / a[0], 1), right=round(a[2] / a[0]), places=a[3]) for v, a in t.items()}
    return out


def an_open(a):
    k, o = a[0], {}
    for v in a[1]:
        if v is not None:
            o[k] = v
        k = shift(k, 1)
    return o


def news_test():
    """Did months with 'up' headlines come before price rises beyond the season? Uses old headlines, all-India paddy."""
    H, T = store.load("news_old"), store.load("p_state_paddy")
    if len(H) < 60 or not T:
        return None
    s = national({k: tidy(v) for k, v in T.items()})
    out = {}
    for h in (1, 3, 6):
        ex = {}
        for m in range(1, 13):
            c = an.changes(s, m, h, back=40)
            for y, v in c.items():
                rest = [z for yy, z in c.items() if yy != y]
                if len(rest) >= 5:
                    ex["%d-%02d" % (y, m)] = v - an.median(rest)
        p = [(H[k]["s"] / max(5, H[k]["n"]), ex[k]) for k in H if k in ex and H[k]["n"] >= 5]
        if len(p) < 48:
            continue
        mx, my = mean([a for a, _ in p]), mean([b for _, b in p])
        sxy = sum((a - mx) * (b - my) for a, b in p)
        r = sxy / math.sqrt(sum((a - mx) ** 2 for a, _ in p) * sum((b - my) ** 2 for _, b in p))
        p.sort()
        t = len(p) // 3
        out[str(h)] = dict(n=len(p), r=round(r, 2), low=round(100 * mean([b for _, b in p[:t]]), 1), high=round(100 * mean([b for _, b in p[-t:]]), 1))
    return out

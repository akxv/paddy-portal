"""Everything that is worked out from a price series: season, forecast, blind tests, verdicts and drivers.

A "series" is a dict {"YYYY-MM": Rs per quintal}. Nothing here is told what the answer should be:
all odds and ranges come from the series' own past, and every rule is tested on years it had not seen.
"""
import math, random
from .stats import mean, median, q, ols, dot
from .store import shift

H = 8                                        # longest holding period, months
COST = dict(store=8.0, interest=12.0, loss=0.5, trade=1.5)   # Rs/quintal/month, % a year, % weight a month, % on a round trip


def changes(s, month, h, before=None, back=20):
    """Log changes from calendar `month` to h months later, one for each past year. `before`: only outcomes known by then."""
    out = {}
    for k, v in s.items():
        if int(k[5:7]) == month:
            e = shift(k, h)
            if e in s and (before is None or e <= before):
                out[int(k[:4])] = math.log(s[e] / v)
    ys = sorted(out)[-back:]
    return {y: out[y] for y in ys}


def centre(v):
    """Middle of the past changes, pulled toward zero when there are few years."""
    return median(v) * len(v) / (len(v) + 3.0) if v else 0.0


def net(price, chg, h, cost=COST):
    """Gain from holding h months, % of today's price, after rent, interest and weight loss."""
    end = price * math.exp(chg) * (1 - cost["loss"] / 100) ** h
    return 100 * (end - price * (1 + cost["interest"] / 1200) ** h - cost["store"] * h) / price


def hold(s, at=None, cost=COST, known=None):
    """What holding from month `at` has done in past years, for 1..H months."""
    at = at or max(s)
    P, m, rows = s[at], int(at[5:7]), []
    for h in range(1, H + 1):
        c = list(changes(s, m, h, known or at).values())
        if len(c) < 3:
            continue
        g = centre(c)
        rows.append(dict(h=h, to=shift(at, h), n=len(c), mid=round(P * math.exp(g)), lo=round(P * math.exp(min(g, q(c, .15)))), hi=round(P * math.exp(max(g, q(c, .85)))),
                         net=round(net(P, g, h, cost), 1), win=round(100 * sum(net(P, x, h, cost) > 0 for x in c) / len(c))))
    return rows


def verdict(rows, tilt=0.0, mixed=False):
    """STORE, SPLIT or SELL. `tilt` is a small nudge in % from news and signals (never more than 3).

    `mixed`: mandis that sell basmati and common paddy together. Their average rises when common paddy
    stops arriving, which is not a gain for someone holding stock, so STORE is never given there."""
    r = [x for x in rows if x["n"] >= 5]
    if not r:
        return dict(v="none", why="Fewer than 5 past years of prices")
    b = max(r, key=lambda x: (x["net"] + tilt * min(1, x["h"] / 3.0)) * (x["win"] / 100.0 if x["net"] > 0 else 1))
    g = b["net"] + tilt * min(1, b["h"] / 3.0)
    v = "store" if g >= 4 and b["win"] >= 65 else "sell" if g <= 1 or b["win"] < 50 else "split"
    if mixed and v == "store":
        v = "split"
    return dict(v=v, h=b["h"], to=b["to"], net=round(g, 1), win=b["win"], n=b["n"])


def allow(v, trust):
    """Take back advice that lost money in the replay: STORE falls to SPLIT, and SPLIT to SELL."""
    if v == "store" and not trust.get("store", True):
        v = "split"
    if v == "split" and not trust.get("split", True):
        v = "sell"
    return v


def test_verdict(s, months=(10, 11, 12, 1)):
    """Replay the rule on past harvest months, using only what was known on that date."""
    out = []
    for k in sorted(s):
        if int(k[5:7]) in months:
            d = verdict(hold(s, k))
            if d["v"] == "none":
                continue
            e = shift(k, d["h"])
            if e in s:
                out.append(dict(k=k, v=d["v"], h=d["h"], got=round(net(s[k], math.log(s[e] / s[k]), d["h"]), 1)))
    r = {}
    for v in ("store", "split", "sell"):
        g = [x["got"] for x in out if x["v"] == v]
        if g:
            r[v] = dict(n=len(g), years=len(set(x["k"][:4] for x in out if x["v"] == v)), avg=round(mean(g), 1), right=round(100 * sum((x > 0) == (v != "sell") for x in g) / len(g)))
    return r


def forecast_test(s, hs=(1, 3, 6, 12)):
    """Blind test of the season rule against 'price stays the same', month by month."""
    out = {}
    for h in hs:
        a = []
        for k in sorted(s):
            e = shift(k, h)
            if e in s:
                c = list(changes(s, int(k[5:7]), h, k).values())
                if len(c) >= 5:
                    a.append((abs(math.exp(centre(c)) * s[k] / s[e] - 1), abs(s[k] / s[e] - 1), math.log(s[e] / s[k]) - centre(c), k))
        if len(a) >= 24:
            out[h] = dict(season=round(100 * mean([x[0] for x in a]), 1), same=round(100 * mean([x[1] for x in a]), 1), n=len(a), years=len(set(x[3][:4] for x in a)),
                          lo=round(q([x[2] for x in a], .1), 4), hi=round(q([x[2] for x in a], .9), 4))
    return out


def path(s, test, n=12):
    """Price path for the next 12 months with a range that held 8 times in 10 in the blind test."""
    at, P = max(s), s[max(s)]
    out = []
    ks = sorted(test)
    for h in range(1, n + 1):
        c = list(changes(s, int(at[5:7]), h).values())
        if len(c) < 5 or not ks:
            break
        better = min(ks, key=lambda k: abs(k - h))
        g = centre(c) if test[better]["season"] <= test[better]["same"] else 0.5 * centre(c)
        a = max([k for k in ks if k <= h], default=ks[0])
        b = min([k for k in ks if k >= h], default=ks[-1])
        w = 0 if a == b else (h - a) / float(b - a)
        lo, hi = ((1 - w) * test[a][z] + w * test[b][z] for z in ("lo", "hi"))
        out.append([shift(at, h), round(P * math.exp(g)), round(P * math.exp(g + lo)), round(P * math.exp(g + hi))])
    return out


def season(s, back=12):
    """Average level of each calendar month against its own year (centred 12-month mean), %."""
    r = {m: [] for m in range(1, 13)}
    for k, v in s.items():
        w = [s.get(shift(k, i)) for i in range(-6, 6)]
        if None not in w:
            r[int(k[5:7])].append((k, 100 * v / mean(w) - 100))
    return [[round(median([x for _, x in sorted(r[m])[-back:]]), 1), len(r[m][-back:])] if len(r[m]) >= 3 else None for m in range(1, 13)]


def grid(s, cost=COST, years=15):
    """Trader's table: buy in month a, sell h months later. Middle net result % and share of years in profit."""
    out = []
    for m in range(1, 13):
        row = []
        for h in range(1, H + 1):
            c = [x for x in changes(s, m, h, back=years).values()]
            if len(c) < 5:
                row.append(None)
                continue
            g = [net(1000 * s[max(s)] / s[max(s)], x, h, dict(cost, store=cost["store"] * 1000 / s[max(s)])) - cost["trade"] for x in c]
            row.append([round(median(g), 1), round(100 * sum(x > 0 for x in g) / len(g)), len(g)])
        out.append(row)
    return out


# ---- what moves the price from one harvest to the next -----------------------------------------

def half(s, y, first, need=4):
    v = [s[k] for k in ("%d-%02d" % (y, m) for m in range(first, first + 6)) if k in s]
    return mean(v) if len(v) >= need else None


def factor_rows(s, A):
    """Yearly change of the Jul-Dec price against crop size, support price and last year's price level."""
    crop, msp = {int(k): v for k, v in A["crop"].items()}, {int(k): v for k, v in A["msp"].items()}
    R = []
    for y in range(2003, 2060):
        a, b = half(s, y - 1, 7), half(s, y, 7, 5)
        if a and b and y in crop and y - 1 in crop and y in msp and y - 1 in msp:
            R.append((y, [math.log(crop[y] / crop[y - 1]), math.log(msp[y] / msp[y - 1]), math.log(a / msp[y - 1])], math.log(b / a)))
    return R


def factor(s, A):
    """Fit, explain and blind-test the three-driver model. None when there are fewer than 12 years."""
    R = factor_rows(s, A)
    if len(R) < 12:
        return None
    X, Y = [r[1] for r in R], [r[2] for r in R]
    try:
        b, r2, sd, e = ols(X, Y)
        loo = []
        for i in range(len(R)):
            bb = ols(X[:i] + X[i + 1:], Y[:i] + Y[i + 1:])[0]
            loo.append(Y[i] - dot(bb, X[i]))
        blind = []
        for i in range(8, len(R)):
            bb = ols(X[:i], Y[:i])[0]
            blind.append((R[i][0], dot(bb, X[i]), Y[i], mean(Y[:i])))
    except ValueError:
        return None
    mx = [mean([x[j] for x in X]) for j in range(3)]
    con = [[r[0]] + [round(100 * b[j + 1] * (r[1][j] - mx[j]), 1) for j in range(3)] + [round(100 * z, 1), round(100 * r[2], 1)] for r, z in zip(R, e)]
    miss = mean([abs(p - a) for _, p, a, _ in blind])
    base = mean([abs(m - a) for _, _, a, m in blind])
    return dict(b=[round(x, 4) for x in b], r2=round(r2, 2), sd=round(sd, 4), loo=[round(x, 4) for x in loo], n=len(R), avg=round(100 * mean(Y), 1), con=con,
                blind=[[y, round(100 * p, 1), round(100 * a, 1)] for y, p, a, _ in blind], right=sum((p > 0) == (a > 0) for _, p, a, _ in blind),
                miss=round(100 * miss, 1), base=round(100 * base, 1), good=miss < base and r2 >= .35)


def crop_on_rain(A):
    M, C = {int(k): v for k, v in A["monsoon"].items()}, {int(k): v for k, v in A["crop"].items()}
    ys = [y for y in C if y - 1 in C and y in M and y - 1 in M]
    b, r2, sd, _ = ols([[(M[y] - M[y - 1]) / 10.0] for y in ys], [math.log(C[y] / C[y - 1]) for y in ys])
    return dict(b=[round(x, 5) for x in b], sd=round(sd, 4), r2=round(r2, 2), n=len(ys))


def pack(s, A):
    """Numbers the scenario simulator needs. The same simulation runs in Python (tests) and in the page (sliders)."""
    F = factor(s, A)
    if not F:
        return None
    msp = {int(k): v for k, v in A["msp"].items()}
    last = max(s)
    y0 = int(last[:4]) if int(last[5:7]) == 12 else int(last[:4]) - 1
    h2, dec = half(s, y0, 7), s.get("%d-12" % y0)
    if not h2 or not dec or y0 not in msp:
        return None
    w, w1 = [], []
    for y in range(y0 - 22, y0 + 1):
        a = half(s, y, 1)
        if a and "%d-12" % (y - 1) in s:
            w.append(round(math.log(a / s["%d-12" % (y - 1)]), 4))
        if a and half(s, y - 1, 7):
            w1.append(round(math.log(a / half(s, y - 1, 7)), 4))
    F.update(y0=y0, h2=round(h2, 1), dec=dec, msp0=msp[y0], w=w, w1=w1)
    return F


def simulate(F, C, mons, mon0, msp_g=.03, curb=0.0, n=4000, seed=7):
    """Three years ahead. `mons`: function(rng, year index) giving monsoon %, `curb`: % change from an export curb in year 1."""
    r = random.Random(seed)
    out = [dict(h1=[], h2=[], yr=[]) for _ in range(3)]
    for _ in range(n):
        H2, msp, pm = F["h2"], float(F["msp0"]), mon0
        for i in range(3):
            H1 = F["dec"] * math.exp(r.choice(F["w"])) if i == 0 else H2 * math.exp(r.choice(F["w1"]))
            m = mons(r, i)
            g = C["b"][0] + C["b"][1] * (m - pm) / 10.0 + r.gauss(0, C["sd"])
            x = dot(F["b"], [g, math.log(1 + msp_g), math.log(H2 / msp)]) + r.choice(F["loo"]) + (math.log(1 + curb) if i == 0 else 0)
            H2, msp, pm = H2 * math.exp(x), msp * (1 + msp_g), m
            out[i]["h1"].append(H1)
            out[i]["h2"].append(H2)
            out[i]["yr"].append((H1 + H2) / 2)
    return [{k: [round(q(v, p)) for p in (.1, .5, .9)] for k, v in o.items()} for o in out]


# ---- signal board --------------------------------------------------------------------------------

def signals(s, X, h=6):
    """For each outside signal: today's reading, and what the price did in the next h months after similar readings.

    'Similar' means the same third of that signal's own history. The result is the change beyond the normal season.
    """
    at, out = max(s), []
    base = {}
    for k in s:
        e = shift(k, h)
        if e in s:
            base.setdefault(int(k[5:7]), []).append((k, math.log(s[e] / s[k])))
    ex = {}
    for m, v in base.items():
        if len(v) >= 5:
            for k, c in v:
                ex[k] = c - median([z for kk, z in v if kk != k])
    for key, name, unit, d in X(s):
        k0 = max((k for k in d if k <= at), default=None)
        hist = sorted(d[k] for k in d if k in ex)
        if k0 is None or len(hist) < 48 or shift(k0, 5) < at:
            continue
        lo, hi, now = q(hist, 1 / 3.), q(hist, 2 / 3.), d[k0]
        b = 0 if now <= lo else 2 if now >= hi else 1
        same = [ex[k] for k in ex if k in d and (0 if d[k] <= lo else 2 if d[k] >= hi else 1) == b]
        yrs = len(set(k[:4] for k in ex if k in d and (0 if d[k] <= lo else 2 if d[k] >= hi else 1) == b))
        if len(same) < 12:
            continue
        up = sum(x > 0 for x in same) / float(len(same))
        out.append(dict(key=key, name=name, unit=unit, now=round(now, 2), band=["low", "middle", "high"][b], at=k0, after=round(100 * (math.exp(median(same)) - 1), 1),
                        up=round(100 * up), n=len(same), years=yrs, vote=0 if yrs < 6 or .4 < up < .6 else 1 if up >= .6 else -1))
    return out

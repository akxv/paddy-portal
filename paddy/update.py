"""Collect, analyse, publish. `python3 -m paddy.update` does a normal update; `--history` also fills the past."""
import argparse, time
from . import build, news, store
from .sources import agmarknet as ag, climate, daily, world

LOCAL = ["Maharashtra", "Chhattisgarh"]
VID = [("Maharashtra", d) for d in ("Chandrapur", "Gadchiroli", "Gondiya", "Bhandara", "Nagpur")]


def all_pairs(crop):
    return [(s, d) for s, o in ag.ids(crop).items() for d in o["districts"]]


def collect(L, slow=True):
    m = store.this_month()
    A = ag.SITE
    for c in ag.CROPS:
        L.run("agm_state_" + c, "Agmarknet, %s by state" % c, A, ag.states, c, m)
        L.run("agm_dist_" + c, "Agmarknet, %s by district" % c, A, ag.districts, c, m)
    L.run("agm_var", "Agmarknet, paddy by variety", A, ag.varieties, "paddy", m)
    L.run("agm_dvar", "Agmarknet, variety by district", A, ag.dvarieties, "paddy", m, LOCAL)
    turn = store.load("turn", dict(i=0))
    P = all_pairs("paddy")
    i = turn["i"] % max(1, len(P))
    part = VID + [p for p in (P + P)[i:i + 80] if p not in VID]
    if L.run("agm_mkt", "Agmarknet, paddy by market", A, ag.markets, "paddy", m, part):
        store.save("turn", dict(i=i + 80))
    L.run("daily", "Daily mandi prices", "https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi", daily.update)
    L.run("rain", "NASA POWER rainfall", "https://power.larc.nasa.gov", climate.rain)
    L.run("outlook", "Open-Meteo rain outlook", "https://open-meteo.com", climate.outlook)
    L.run("oni", "NOAA El Nino index", "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", climate.oni)
    L.run("week", "NOAA weekly sea temperature", "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for", climate.weekly)
    L.run("prob", "NOAA El Nino chances", "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities.php", climate.chances)
    L.run("world", "World Bank commodity prices", "https://www.worldbank.org/en/research/commodity-markets", world.pink)
    L.run("usda", "USDA rice balance", "https://apps.fas.usda.gov/psdonline", world.usda)
    L.run("fx", "Rupee rate", "https://frankfurter.dev", world.fx)
    L.run("news", "Google News, English, Marathi and Hindi", "https://news.google.com", news.update)


def history(budget):
    """Fill the past, newest years first. Stops at the time limit and carries on in the next run."""
    t0 = time.time()
    H = store.load("history")
    year = int(store.this_month()[:4])
    jobs = []
    for y in range(year, ag.FIRST - 1, -1):
        for m in (12, 10, 8, 6, 4, 2):
            jobs += [("state", c, y, m, None) for c in ag.CROPS]
    for y in range(year, 2009, -1):
        jobs += [("var", "paddy", y, m, None) for m in (12, 10, 8, 6, 4, 2)]
    first = ["Maharashtra", "Chhattisgarh", "Telangana", "Madhya Pradesh"]
    order = first + sorted(s for s in ag.ids("paddy") if s not in first)
    for c in ag.CROPS:
        S = [s for s in order if s in ag.ids(c)]
        for grp in (first, S[:]):
            for y in range(year, 2003, -1):
                for m in (12, 10, 8, 6, 4, 2):
                    jobs += [("dist", c, y, m, s) for s in grp if s in S]
    for y in range(year, 2017, -1):
        jobs += [("dvar", "paddy", y, m, s) for m in (12, 10, 8, 6, 4, 2) for s in LOCAL]
        jobs += [("mkt", "paddy", y, m, "|".join(p)) for m in (12, 10, 8, 6, 4, 2) for p in VID]
    todo, seen = [], set()
    for j in jobs:
        k = "|".join(str(x) for x in j if x is not None)
        if k not in H and k not in seen:
            seen.add(k)
            todo.append((k, j))
    T, n, bad = {}, 0, 0

    def tree(kind, c):
        name = {"state": "p_state_", "var": "p_var_", "dist": "p_dist_", "dvar": "p_dvar_", "mkt": "p_mkt_"}[kind] + c
        if name not in T:
            T[name] = store.load(name)
        return T[name]

    def flush():
        for k, v in T.items():
            store.save(k, v)
        store.save("history", H)

    for k, (kind, c, y, m, w) in todo:
        if time.time() - t0 > budget:
            break
        mon = store.ym(y, m)
        if mon > store.this_month():
            mon = store.this_month()
        f = ag.ids(c)
        try:
            if kind == "state":
                for r in ag.report(c, mon, "Statewise"):
                    ag.put(tree(kind, c), [ag.st(r["state"])], r, c)
            elif kind == "var":
                for r in ag.report(c, mon, "Statewise", variety=True):
                    ag.put(tree(kind, c), [ag.st(r["state"]), " ".join(r["variety"].split())], r, c)
            elif kind in ("dist", "dvar"):
                for r in ag.report(c, mon, "Districtwise", state=f[w]["id"], variety=kind == "dvar"):
                    p = [w, r["district"].strip()] + ([" ".join(r["variety"].split())] if kind == "dvar" else [])
                    ag.put(tree(kind, c), p, r, c)
            else:
                s, d = w.split("|")
                for r in ag.report(c, mon, "Marketwise", state=f[s]["id"], district=f[s]["districts"][d]):
                    ag.put(tree(kind, c), [s, d, " ".join(str(r["market"]).replace("APMC", "").split()) or r["market"]], r, c)
            H[k] = 1
            bad = 0
        except KeyError:
            H[k] = 0
        except Exception as e:
            bad += 1
            print("skip", k, str(e)[:100], flush=True)
            if bad >= 8:
                flush()
                return "stopped: Agmarknet is not answering"
        n += 1
        if n % 100 == 0:
            flush()
            print("history", n, "of", len(todo), round(time.time() - t0), "s", flush=True)
    flush()
    return "%d of %d older reports read, %d left" % (n, len(todo), len(todo) - n)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--history", type=float, default=4, help="minutes to spend filling older months")
    p.add_argument("--oldnews", type=float, default=0, help="minutes to spend reading old headlines")
    p.add_argument("--build", action="store_true", help="only rebuild the page data")
    a = p.parse_args(argv)
    if not a.build:
        L = store.Log()
        collect(L)
        if a.history:
            print(history(a.history * 60), flush=True)
        if a.oldnews:
            print(news.backfill(budget=a.oldnews * 60), flush=True)
    c = build.run()
    print("built", {k: v["count"] for k, v in c["crops"].items()})


if __name__ == "__main__":
    main()

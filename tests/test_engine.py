"""Checks the rules: no peeking at later prices, the page agrees with Python, and known answers come out right."""
import json, math, os, random, shutil, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from paddy import analysis as an, build, store
from paddy.store import shift


def series(seed=1, years=18):
    r, s, k, v = random.Random(seed), {}, "2008-01", 1000.0
    for _ in range(years * 12):
        v *= math.exp(.004 + .03 * math.sin(2 * math.pi * int(k[5:7]) / 12) + r.gauss(0, .025))
        s[k] = round(v)
        k = shift(k, 1)
    return s


class Rules(unittest.TestCase):
    def test_no_peeking(self):
        s = series()
        for k in ("2016-11", "2019-12", "2022-01"):
            cut = {a: b for a, b in s.items() if a <= k}
            self.assertEqual(an.hold(s, k), an.hold(cut, k))
            self.assertEqual(an.verdict(an.hold(s, k)), an.verdict(an.hold(cut, k)))

    def test_known_answers(self):
        up = {("%d-%02d" % (y, m)): 1000 * 1.05 ** (m - 1) for y in range(2005, 2021) for m in range(1, 13)}
        up = {k: v for k, v in up.items() if k <= "2020-01"}           # rises 5% a month within each year
        d = an.verdict(an.hold(up))
        self.assertEqual((d["v"], d["win"]), ("store", 100))
        flat = {k: 1000 for k in up}
        self.assertEqual(an.verdict(an.hold(flat))["v"], "sell")
        self.assertEqual(an.verdict(an.hold({k: v for k, v in flat.items() if k >= "2017-01"}))["v"], "none")
        self.assertAlmostEqual(an.net(1000, math.log(1.1), 1, dict(store=10, interest=12, loss=0)), 8.0, 6)

    def test_failed_advice_is_withdrawn(self):
        self.assertEqual([an.allow(v, {"store": False, "split": False}) for v in ("store", "split", "sell", "none")], ["sell", "sell", "sell", "none"])
        self.assertEqual([an.allow(v, {"store": True, "split": True}) for v in ("store", "split")], ["store", "split"])
        self.assertEqual(an.allow("store", {}), "store")

    def test_least_squares(self):
        from paddy.stats import ols
        r = random.Random(2)
        X = [[r.random(), r.random(), r.random()] for _ in range(30)]
        b, r2, _, _ = ols(X, [2 + 3 * a - 1.5 * c + .5 * d for a, c, d in X])
        for got, want in zip(b, (2, 3, -1.5, .5)):
            self.assertAlmostEqual(got, want, 6)
        self.assertAlmostEqual(r2, 1, 9)

    def test_national_price_ignores_new_states(self):
        a = {k: 1000 + i for i, k in enumerate(sorted(series()))}
        T = {"Punjab": dict(a), "Odisha": dict(a), "Telangana": dict(a), "Bihar": {k: 5000 for k in a if k >= "2020-01"}}
        n = build.national(T)
        self.assertLess(abs(math.log(n["2020-01"] / n["2019-12"])), .01)

    def test_typing_errors_dropped(self):
        s = series()
        s["2015-06"] *= 10
        self.assertNotIn("2015-06", build.tidy(s))
        self.assertGreaterEqual(len(build.tidy(s)), len(s) - 1)

    def test_noaa_tables(self):
        from paddy.sources import climate
        h = """<tr><th scope="row"><abbr>AMJ <span class="tooltip" role="tooltip">Apr May Jun</span></abbr></th><td>1</td><td>58</td><td>41</td></tr>
               <tr><th scope="row"><abbr>JAS <span class="tooltip" role="tooltip">Jul Aug Sep</span></abbr></th><td>51</td><td>44</td><td>5</td></tr>"""
        self.assertEqual(climate.read_chances(h), [("AMJ", 1, 58, 41), ("JAS", 51, 44, 5)])
        t = " Week          SST SSTA     SST SSTA     SST SSTA     SST SSTA\n 02SEP2026     20.6-0.1     24.8-0.1     26.5-0.2     28.3-0.3\n 23DEC2026     28.4 5.2     30.1 4.9     30.2 3.6     29.7 1.4\n"
        self.assertEqual(climate.read_weekly(t), {"2026-09-02": -.2, "2026-12-23": 3.6})

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_page_agrees(self):
        s = series(5)
        A = store.load("annual")
        F, C = an.pack({shift(k, 12): v for k, v in s.items()}, A), an.crop_on_rain(A)
        js = """import {hold,verdict,simulate} from '%s';const d=JSON.parse(process.argv[1]);const h=hold(d.s);console.log(JSON.stringify({h:h.map(({past,...r})=>r),v:verdict(h,.7),m:simulate(d.F,d.C,(r,i)=>i?100:95,87,.03,0,20000)}))""" % ("file://" + os.path.join(ROOT, "docs", "app", "engine.js"))
        o = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", js, json.dumps(dict(s=s, F=F, C=C))]))
        py = an.hold(s)
        self.assertEqual(len(o["h"]), len(py))
        for a, b in zip(o["h"], py):
            for k in b:
                if isinstance(b[k], str):
                    self.assertEqual(a[k], b[k])
                else:
                    self.assertLessEqual(abs(a[k] - b[k]), 1.01 if k in ("mid", "lo", "hi", "win") else .11, k)
        v = an.verdict(py, .7)
        self.assertEqual((o["v"]["v"], o["v"]["h"]), (v["v"], v["h"]))
        p = an.simulate(F, C, lambda r, i: 100 if i else 95, 87, n=20000)
        for a, b in zip(o["m"], p):
            for k in b:
                for x, y in zip(a[k], b[k]):
                    self.assertLess(abs(x / y - 1), .02)


if __name__ == "__main__":
    unittest.main()

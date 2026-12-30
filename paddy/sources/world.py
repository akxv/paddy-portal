"""World prices (World Bank), India's rice balance (USDA) and the rupee (ECB rates through Frankfurter)."""
import csv, io, re, zipfile
import xml.etree.ElementTree as ET
from .. import store
from ..net import fetch, get_json, get_text, FetchError

WANT = {"Rice, Thai 5%": "thai5", "Rice, Thai 25%": "thai25", "Rice, Viet Namese 5%": "viet5", "Wheat, US HRW": "wheat", "Maize": "maize",
        "Urea": "urea", "DAP": "dap", "Crude oil, average": "crude"}
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def read_sheet(raw, name):
    z = zipfile.ZipFile(io.BytesIO(raw))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rid = [s.get(RID) for s in wb.iter("{%s}sheet" % NS["m"]) if s.get("name") == name][0]
    rel = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    path = [r.get("Target") for r in rel if r.get("Id") == rid][0].lstrip("/")
    path = path if path.startswith("xl/") else "xl/" + path
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = ["".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    for row in ET.fromstring(z.read(path)).iter("{%s}row" % NS["m"]):
        o = {}
        for c in row:
            v = c.find("m:v", NS)
            col = re.match(r"[A-Z]+", c.get("r")).group()
            if v is not None:
                o[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
            elif c.get("t") == "inlineStr":
                o[col] = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))
        yield o


def pink():
    page = get_text("https://www.worldbank.org/en/research/commodity-markets")
    m = re.search(r'https?://[^"\']+CMO-Historical-Data-Monthly\.xlsx', page)
    if not m:
        raise FetchError("World Bank link not found")
    cols, W = {}, {k: {} for k in WANT.values()}
    for r in read_sheet(fetch(m.group(), timeout=120), "Monthly Prices"):
        if not cols:
            for c, t in r.items():
                n = str(t).replace("*", "").strip()
                if n in WANT:
                    cols[c] = WANT[n]
            if len(cols) < 4:
                cols = {}
            continue
        t = re.match(r"(\d{4})M(\d\d)$", str(r.get("A", "")))
        if t and int(t.group(1)) >= 2001:
            for c, n in cols.items():
                try:
                    W[n]["%s-%s" % t.groups()] = round(float(r[c]), 1)
                except (KeyError, ValueError):
                    pass
    if len(W["thai5"]) < 200:
        raise FetchError("World Bank sheet looks different")
    for k in ("2011-02", "2011-03", "2011-04", "2011-05"):
        W["urea"].pop(k, None)                          # the source repeats 2010 figures in these months
        W["dap"].pop(k, None)
    store.save("world", W)
    return "to %s, Thai 5%% rice $%.0f" % (max(W["thai5"]), W["thai5"][max(W["thai5"])])


def usda():
    raw = fetch("https://apps.fas.usda.gov/psdonline/downloads/psd_grains_pulses_csv.zip", timeout=180, tries=2)
    z = zipfile.ZipFile(io.BytesIO(raw))
    want = {"Production": "out", "Exports": "exp", "Ending Stocks": "stk", "Domestic Consumption": "use", "Area Harvested": "area"}
    U = {v: {} for v in want.values()}
    when = ""
    with z.open(z.namelist()[0]) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, "utf8", "replace")):
            if r["Commodity_Description"].startswith("Rice") and r["Country_Name"] == "India" and int(r["Market_Year"]) >= 2000:
                k = want.get(r["Attribute_Description"].strip())
                if k:
                    U[k][r["Market_Year"]] = round(float(r["Value"]) / 1000, 3)
                    when = max(when, "%s-%02d" % (r["Calendar_Year"], int(r["Month"])))
    if len(U["out"]) < 20:
        raise FetchError("USDA file looks different")
    U["when"] = when
    store.save("usda", U)
    y = max(U["out"])
    return "%s-%02d crop %.1f Mt, exports %.1f Mt" % (y, (int(y) + 1) % 100, U["out"][y], U["exp"][y])


def fx():
    j = get_json("https://api.frankfurter.dev/v1/2004-01-01..", params=dict(base="USD", symbols="INR"), timeout=90)
    g = {}
    for d, v in j["rates"].items():
        g.setdefault(d[:7], []).append(v["INR"])
    store.save("fx", dict(m={k: round(sum(v) / len(v), 2) for k, v in g.items()}, last=[max(j["rates"]), j["rates"][max(j["rates"])]["INR"]]))
    return "Rs %.2f on %s" % (j["rates"][max(j["rates"])]["INR"], max(j["rates"]))

"""News desk. Reads headlines and scores them with written rules: no AI model is used.

Every headline gets a topic, a direction for the farm price of paddy (+ up, - down), a strength,
and the exact words that decided it, so any score can be checked by eye.
"""
import datetime as dt, email.utils, hashlib, html, math, re
import xml.etree.ElementTree as ET
from collections import defaultdict
from . import store
from .net import fetch, FetchError

GN = "https://news.google.com/rss/search"
QUERIES = [
    ("en", "paddy price India"), ("en", "rice export India duty OR ban OR floor price"), ("en", "paddy MSP OR bonus OR procurement"),
    ("en", "FCI rice stocks OR open market sale OR ethanol"), ("en", "monsoon forecast India IMD rainfall"), ("en", "El Nino 2027 monsoon India"),
    ("en", "rice prices Thailand Vietnam India exporters"), ("en", "kharif rice production OR acreage India"),
    ("en", "Vidarbha OR Chandrapur OR Gadchiroli OR Gondia OR Bhandara paddy"), ("en", "Chhattisgarh paddy procurement"),
    ("en", "urea OR DAP fertiliser price India shortage"), ("mr", "धान भाव विदर्भ"), ("mr", "धान खरेदी बोनस"), ("hi", "धान खरीदी भाव"),
]
LANG = {"en": ("en-IN", "IN:en"), "mr": ("mr", "IN:mr"), "hi": ("hi", "IN:hi")}

UP = r"\b(?:rise|rises|rising|rose|up|jump\w*|surg(?:e|es|ed|ing)|soar\w*|gain\w*|climb\w*|firm\w*|higher|high|increas\w*|hike\w*|rais\w*|record|spik\w*|strong\w*|rally|rallies|boost\w*|expand\w*|double\w*|grow\w*|peak\w*)\b"
DN = r"\b(?:fall|falls|falling|fell|down|drop\w*|slump\w*|crash\w*|declin\w*|dip|dips|dipped|lower\w*|low|eas(?:e|es|ed|ing)|weak\w*|cut|cuts|reduc\w*|shrink\w*|slip\w*|slid\w*|plung\w*|tumbl\w*|soft\w*|subdued|sluggish|halv\w*|trail\w*|lag\w*|short\w*|less)\b"
STOP = r"\b(?:lift\w*|remov\w*|scrap\w*|withdr\w*|revok\w*|relax\w*|end|ends|ended|eas(?:e|es|ed|ing)|resum\w*|allow\w*|free[ds]?|exempt\w*|waiv\w*|abolish\w*)\b"
START = r"\b(?:ban\w*|impos\w*|restrict\w*|curb\w*|prohibit\w*|halt\w*|stop\w*|suspend\w*|tax|taxes|(?<!zero-)(?<!zero )(?<!no )dut(?:y|ies)(?!-free)|levy|floor price|minimum export price|mep)\b"
RICE = r"(?:rice|paddy|dhan|basmati|धान|तांदूळ|तांदळ\w*|चावल|भात)"

WORLD = r"\b(?:export|thai\w*|viet\w*|global|world|asia\w*|futures|fob|cbot|pakistan|bangladesh)\b"

# topic, plain name, direction, strength 1-3, all of these patterns must be found
RULES = [
    ("export_curb", "Export curb removed", +1, 2.5, [RICE + r".*export|export.*" + RICE, STOP + r"\W+(?:\w+\W+){0,6}?(?:ban|curb|curbs|dut(?:y|ies)|restriction\w*|tax|floor price|mep|minimum export price)|(?:ban|curb|curbs|dut(?:y|ies)|restriction\w*|floor price|mep)\W+(?:\w+\W+){0,4}?" + STOP]),
    ("export_curb", "Export curb imposed", -1, 2.5, [RICE + r".*export|export.*" + RICE, START + r"\W+(?:\w+\W+){0,8}?exports?\b|exports?\W+(?:\w+\W+){0,3}?" + START]),
    ("world_price", "Export or world rice price rising", +1, 1.55, [RICE, WORLD, r"(?:price|prices|rate|rates|quotes|futures)\W+(?:\w+\W+){0,5}?" + UP + r"|(?:push\w*|lift\w*|driv\w*) prices"]),
    ("world_price", "Export or world rice price falling", -1, 1.55, [RICE, WORLD, r"(?:price|prices|rate|rates|quotes|futures)\W+(?:\w+\W+){0,5}?" + DN]),
    ("export_demand", "Exports growing", +1, 1.5, [RICE + r".*(?:export|shipment)s?\b|(?:export|shipment)s?\b.*" + RICE, r"(?:export|shipment)s?\W+(?:\w+\W+){0,5}?" + UP + r"|" + UP + r"\W+(?:\w+\W+){0,3}?(?:export|shipment)s?\b"]),
    ("export_demand", "Exports slowing", -1, 1.5, [RICE + r".*(?:export|shipment)s?\b|(?:export|shipment)s?\b.*" + RICE, r"(?:export|shipment)s?\W+(?:\w+\W+){0,5}?(?:" + DN + r"|halt\w*|stuck|stall\w*|stop\w*)|" + DN + r"\W+(?:\w+\W+){0,3}?(?:export|shipment)s?\b"]),
    ("export_demand", "New buyers for Indian rice", +1, 1.2, [RICE, r"(?:tender|import\w*|buy|buys|deal|order\w*).*(?:bangladesh|philippines|indonesia|sri lanka|africa|nepal|iran|iraq|saudi)|(?:bangladesh|philippines|indonesia|sri lanka|africa|nepal|iran|iraq|saudi).*(?:tender|import\w*|buy|buys|deal|order\w*)"]),
    ("support", "Support price or bonus raised", +1, 2.0, [r"(?:hike\w*|rais\w*|increas\w*|approv\w*|announc\w*|declar\w*|new)\W+(?:\w+\W+){0,5}?(?:msp|support price|bonus)\b|\b(?:msp|support price|bonus)\W+(?:\w+\W+){0,4}?(?:hike\w*|rais\w*|increas\w*|approv\w*|announc\w*|declar\w*)|(?:हमीभाव|हमी भाव|बोनस|समर्थन मूल्य|एमएसपी).*(?:जाहीर|वाढ|मंजूर|घोषणा|बढ़)"]),
    ("support", "Selling below support price", -1, 1.5, [r"below (?:the )?(?:msp|support price)|under msp|distress (?:sale|selling)|(?:हमीभावा|एमएसपी)पेक्षा कमी"]),
    ("procurement", "Government buying strong", +1, 1.2, [r"procure\w*|purchase cent\w*|खरेदी|खरीदी", UP + r"|begin\w*|start\w*|commenc\w*|gains momentum|extend\w*|deadline extended|exceed\w*|target|सुरू|मुदतवाढ|शुरू|रिकॉर्ड"]),
    ("procurement", "Government buying slow or stopped", -1, 1.4, [r"procure\w*|purchase cent\w*|खरेदी|खरीदी", DN + r"|slow\w*|stop\w*|halt\w*|stall\w*|suspend\w*|delay\w*|yet to|closed|glut|unsold|lifting|बंद|ठप्प|रखडल\w*|ठप"]),
    ("stocks", "Government releasing or holding large stocks", -1, 1.4, [RICE + r"|foodgrain|fci", r"open market|omss|e-?auction|offload\w*|release\w* .*stock|stock limit|surplus|overflow\w*|stocks?\W+(?:\w+\W+){0,5}?record|record stock|stocks? (?:at|hit|touch)\w* .*(?:record|high)|glut"]),
    ("ethanol", "More rice for ethanol", +1, 0.9, [r"ethanol", RICE + r"|fci", r"alloc\w*|allow\w*|supply|" + UP]),
    ("crop_down", "Crop damaged or smaller", +1, 2.0, [RICE + r"|crop|kharif|farmers|पीक|फसल", r"(?:crop|paddy|rice|harvest)\W+(?:\w+\W+){0,4}?(?:damage\w*|loss\w*|destroy\w*|submerg\w*|wilt\w*|fail\w*)|(?:damage\w*|destroy\w*|submerg\w*)\W+(?:\w+\W+){0,4}?(?:crop\w*|paddy|rice)|अतिवृष्टी|नुकसान"]),
    ("crop_down", "Output or area falling", +1, 2.0, [r"उत्पादन\w*.*घट|उत्पादन में (?:कमी|गिरावट)"]),
    ("crop_down", "Output or area falling", +1, 2.0, [RICE + r"|kharif|foodgrain", r"(?:weaker|smaller|poorer|poor|lower|shrinking)\W+(?:\w+\W+){0,2}?(?:crop|harvest|output|production|acreage)|(?:output|production|acreage|area|sowing|planting|transplant\w*)\W+(?:\w+\W+){0,6}?" + DN + r"|" + DN + r"\W+(?:\w+\W+){0,4}?(?:output|production|acreage|area|sowing|planting)"]),
    ("crop_up", "Output or area rising", -1, 2.0, [RICE + r"|kharif|foodgrain", r"(?:output|production|acreage|area|sowing|planting|harvest|crop)\W+(?:\w+\W+){0,6}?" + UP + r"|(?:record|bumper|higher)\W+(?:\w+\W+){0,3}?(?:output|production|crop|harvest|sowing)"]),
    ("monsoon_bad", "Weak monsoon or drought", +1, 2.0, [r"monsoon|rain\w*|drought|dry spell|पाऊस|दुष्काळ|मानसून|सूखा", r"deficit|deficien\w*|below[- ]normal|drought|dry spell|weak(?!en)\w*|scanty|delay\w*|withdraw\w* early|दुष्काळ|सूखा|कमी"]),
    ("monsoon_good", "Good monsoon", -1, 2.1, [r"monsoon|rainfall", r"hopes? for|lifts?\W+(?:\w+\W+){0,3}?monsoon outlook|good rains|strong(?:er)? monsoon|above[- ]normal|normal monsoon|good monsoon|surplus rain|bountiful|ample|on time|early onset|revive\w*|covers entire"]),
    ("enso", "El Nino building", +1, 1.5, [r"el ni[nñ]o", r"develop\w*|strengthen\w*|likely|return\w*|threat\w*|emerg\w*|persist\w*|fear\w*|strong|risk|warn\w*|declare\w*|continu\w*"]),
    ("enso", "El Nino fading or La Nina", -1, 1.6, [r"el ni[nñ]o|la ni[nñ]a", r"la ni[nñ]a|fades?|fading|easing|weaken\w*|neutral|\bend(?:s|ed|ing)?\b(?!er)|dissipat\w*"]),
    ("price", "Farm price rising", +1, 1.0, [r"(?:paddy|rice|dhan)\W+(?:\w+\W+){0,4}?(?:price|prices|rate|rates)|(?:price|prices|rate|rates)\W+(?:\w+\W+){0,4}?(?:paddy|rice|dhan)|धान\w* .*(?:भाव|दर)", UP + r"|वाढ\w*|तेजी|उच्चांक"]),
    ("price", "Farm price falling", -1, 1.0, [r"(?:paddy|rice|dhan)\W+(?:\w+\W+){0,4}?(?:price|prices|rate|rates)|(?:price|prices|rate|rates)\W+(?:\w+\W+){0,4}?(?:paddy|rice|dhan)|धान\w* .*(?:भाव|दर)", DN + r"|घसर\w*|गिरावट|मंदी"]),
    ("input_cost", "Fertiliser dearer or short", +1, 0.6, [r"fertili[sz]er\w*|urea|\bdap\b|खत|खाद", r"(?:price|prices|rate|rates|cost|costs)\W+(?:\w+\W+){0,4}?" + UP + r"|" + UP + r"\W+(?:\w+\W+){0,3}?(?:price|prices|cost|costs)|shortage|scarcity|black market\w*|crisis|टंचाई|किल्लत"]),
]
RULES = [(a, b, c, d, [re.compile(x, re.I) for x in p]) for a, b, c, d, p in RULES]
NEG = re.compile(r"\b(?:no|not|never|won't|isn't|denies|denied|rules out|ruled out|unlikely|without)\b", re.I)
AUDIT = re.compile(r"\bcag\b|audit|probe|scam|fraud|irregularit\w*|bogus|fake|suspicious|scanner|alleg\w*|lapses", re.I)
STEADY = re.compile(r"\b(?:steady|stable|unchanged|flat|little changed)\b", re.I)
SOFT = re.compile(r"\b(?:may(?! 20\d\d)|might|could|likely|mulls?|weighs?|risk|consider\w*|propos\w*|demand\w*|seek\w*|urge\w*|plans?|expected|hopes?|fears?)\b|\?", re.I)
FOREIGN = r"\baman\b|\bboro\b|upazila|\btaka\b|dhaka|bangladesh|nepal|pakistan|sindh|magura|jhalakathi|philippine|sri lanka"
CITY = re.compile(r"chennai|mumbai|bengaluru|hyderabad|kolkata|delhi-ncr|showers", re.I)
LOCAL = ("procurement", "support", "price", "stocks", "crop_up", "crop_down", "input_cost", "monsoon_bad", "monsoon_good")
NEAR = [(1.6, re.compile(r"vidarbha|chandrapur|gadchiroli|gondia|bhandara|nagpur|विदर्भ|चंद्रपूर|गडचिरोली|गोंदिया|भंडारा|तुमसर|ब्रह्मपुरी|नागभीड|सिंदेवाही|वडसा", re.I)),
        (1.3, re.compile(r"maharashtra|महाराष्ट्र|राज्य सरकार", re.I)),
        (1.0, re.compile(r"\bindia\w*|centre|\bimd\b|\bfci\b|dgft|cabinet|modi\b|new delhi", re.I)),
        (0.7, re.compile(r"chhattisgarh|telangana|odisha|madhya pradesh|छत्तीसगढ़", re.I)),
        (0.5, re.compile(r"punjab|haryana|bengal|bihar|uttar pradesh|tamil nadu|andhra|karnataka|kerala|assam|jharkhand", re.I)),
        (0.4, re.compile(FOREIGN + r"|thai\w*|vietnam\w*|pakistan|bangladesh|philippines|indonesia|china|japan|myanmar|world|global", re.I))]
ABOUT = re.compile(RICE + r"|monsoon|el ni[nñ]o|la ni[nñ]a|fertili[sz]er|\burea\b|foodgrain|kharif|\bimd\b|मानसून|पाऊस", re.I)
NOISE = re.compile(r"recipe|biryani|fried rice|restaurant|cooker|weight loss|horoscope|anne rice|declan|condoleezza|jerry rice|\bnfl\b|revenue|earnings|net profit|\bipo\b|\bnifty\b|sensex|market size|billion by|share sale|rice water|university|football|cricket|movie|film|stocks? to (?:buy|watch)|share price|diabet\w*|skin|hair", re.I)
MSP = re.compile(r"(?:paddy|धान)[^.]{0,80}?(?:msp|support price)[^.]{0,60}?(?:rs\.?|₹|inr)\s?(\d[,\d]{3,5})|(?:msp|support price)[^.]{0,60}?paddy[^.]{0,60}?(?:rs\.?|₹|inr)\s?(\d[,\d]{3,5})", re.I)


def score(text):
    """Return dict(topic, label, dir, s, why) for one headline."""
    if NOISE.search(text) or not ABOUT.search(text):
        return None
    full, text = text, re.split(r"\b(?:despite|even as|even though)\b", text, flags=re.I)[0] or text      # judge the main clause
    if len(text) < 15:
        text = full
    text = re.sub(r"\brais\w*\W+((?:\w+\W+){0,3}?(?:concern|hope|fear|question|doubt|alarm)\w*)", r"\1", text, flags=re.I)
    if AUDIT.search(full):
        return dict(topic="other", label="No clear price effect", dir=0, s=0.0, why=[], near=0.7)
    best = None
    for topic, label, d, w, pats in RULES:
        ms = [p.search(text) for p in pats]
        if all(ms):
            if best is None or w > best[3]:
                best = (topic, label, d, w, ms)
    near = 0.7
    for f, p in NEAR:
        if p.search(full):
            near = f
            break
    if not best:
        return dict(topic="other", label="No clear price effect", dir=0, s=0.0, why=[], near=near)
    topic, label, d, w, ms = best
    why = []
    for m in ms:
        t = re.sub(r"\s+", " ", m.group()).strip()
        why.append(t if len(t) < 60 else t[:28] + " ... " + t[-28:])
    f = 1.0
    if NEG.search(text):
        f = -0.4 if re.search(r"rules? out|ruled out|den(?:y|ies|ied)|no plan", text, re.I) else 0.3
        why.append("softened: " + NEG.search(text).group())
    elif STEADY.search(text) and topic in ("price", "world_price"):
        f = 0.25
        why.append("softened: " + STEADY.search(text).group())
    elif SOFT.search(text):
        f = 0.55
        why.append("not settled: " + SOFT.search(text).group())
    if topic in LOCAL and near == 0.4:                       # another country's own market says little about ours
        f *= 0.25
        why.append("another country")
    if topic in ("monsoon_bad", "monsoon_good") and CITY.search(text) and not re.search(r"crop|farm|kharif|paddy", text, re.I):
        f *= 0.15
        why.append("city weather")
    s = d * w * f * near
    return dict(topic=topic, label=label, dir=(s > 0) - (s < 0), s=round(s, 2), why=why, near=near)


def _words(t):
    return set(w for w in re.findall(r"\w{4,}", t.lower()))


def parse(raw, lang):
    out = []
    for it in ET.fromstring(raw).iter("item"):
        g = lambda k: html.unescape(it.findtext(k) or "").strip()
        title, src = g("title"), g("source")
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        try:
            when = email.utils.parsedate_to_datetime(g("pubDate")).astimezone(store.IST)
        except Exception:
            continue
        out.append(dict(t=title, src=src, u=g("link"), d=when.isoformat(timespec="minutes"), l=lang))
    return out


def google(q, lang="en", when="30d"):
    hl, ce = LANG[lang]
    return parse(fetch(GN, params=dict(q=q + (" when:" + when if when else ""), hl=hl, gl="IN", ceid=ce), gap=1.5, tries=2, timeout=40), lang)


def update():
    L = {x["id"]: x for x in store.load("news", []) or []}
    got = fails = 0
    cut = (store.now() - dt.timedelta(days=45)).isoformat()
    for lang, q in QUERIES:
        try:
            items = google(q, lang)
        except (FetchError, ET.ParseError):
            fails += 1
            continue
        for x in items:
            if x["d"] < cut:
                continue
            r = score(x["t"])
            if r is None:
                continue
            x.update(r)
            x["id"] = hashlib.md5(x["t"].lower().encode()).hexdigest()[:12]
            got += x["id"] not in L
            L[x["id"]] = x
    if fails > len(QUERIES) / 2:
        raise FetchError("Google News did not answer")
    keep = sorted((x for x in L.values() if x["d"] >= cut), key=lambda x: x["d"], reverse=True)
    for x in keep:                                      # rules may have improved since the headline was stored
        x.update(score(x["t"]) or dict(topic="other", label="No clear price effect", dir=0, s=0.0, why=[], near=.7))
    store.save("news", keep[:900])
    p = pressure(keep)
    H = store.load("news_index")
    H[store.now().date().isoformat()] = p["index"]
    store.save("news_index", H)
    return "%d new headlines, %d kept, news index %+d" % (got, len(keep[:900]), p["index"])


THEMES = [(3.5, ("enso", "monsoon_bad", "monsoon_good", "crop_down", "crop_up")), (4, ("export_curb", "export_demand", "world_price")),
          (4, ("support", "procurement", "stocks", "ethanol")), (2, ("price",)), (1, ("input_cost",))]


def group(items):
    """Join copies of one story, so ten reprints do not count ten times."""
    G = []
    for x in items:
        w = _words(x["t"])
        for g in G:
            if g["topic"] == x["topic"] and g["dir"] == x["dir"] and len(w & g["_w"]) >= 0.5 * max(1, min(len(w), len(g["_w"]))):
                g["n"] += 1
                break
        else:
            G.append(dict(x, n=1, _w=w))
    return G


def pressure(items, today=None, half=10.0):
    """Index from -100 (news points to lower prices) to +100 (higher). News loses half its weight every 10 days."""
    today = today or store.now()
    G, by = group([x for x in items if x.get("dir")]), defaultdict(float)
    for g in G:
        age = max(0, (today - dt.datetime.fromisoformat(g["d"])).total_seconds() / 86400)
        g["now"] = g["s"] * (1 + 0.35 * math.log(g["n"])) * 0.5 ** (age / half)
        by[g["topic"]] += g["now"]
    topics = {t: round(4 * math.tanh(v / 4), 2) for t, v in by.items()}
    tot = 0.0
    for cap, names in THEMES:                          # El Nino, weak rain and a small crop are one story, so they share one limit
        tot += cap * math.tanh(sum(topics.get(t, 0) for t in names) / cap)
    G.sort(key=lambda g: -abs(g["now"]))
    top = [dict((k, v) for k, v in g.items() if k != "_w") for g in G]
    return dict(index=round(100 * math.tanh(tot / 9)), topics=topics, stories=top)


def msp_seen(items):
    """A new paddy support price reported by at least three outlets. Used only until the official input is filled in."""
    c = defaultdict(set)
    for x in items:
        for m in MSP.finditer(x["t"]):
            v = int((m.group(1) or m.group(2)).replace(",", ""))
            if 2000 <= v <= 5000:
                c[v].add(x["src"])
    return max(((len(s), v) for v, s in c.items()), default=(0, 0))


VER = 2                                                # raise this when the rules change, so old months are read again


def backfill(first="2010-01", budget=1500):
    """Old headlines month by month, to test whether the news score ever helped."""
    import time
    t0, H = time.time(), {k: v for k, v in store.load("news_old").items() if v.get("v") == VER}
    k, end = first, store.shift(store.this_month(), -1)
    while k <= end:
        if k not in H and time.time() - t0 < budget:
            nx = store.shift(k, 1)
            s = []
            try:
                for q in ("paddy price OR rice export India", "monsoon OR kharif rice crop India"):
                    s += google("%s after:%s-01 before:%s-01" % (q, k, nx), "en", None)
            except (FetchError, ET.ParseError):
                k = nx
                continue
            r = [z for z in (score(x["t"]) for x in s) if z]
            H[k] = dict(v=VER, n=len(r), s=round(sum(z["s"] for z in r), 1), up=sum(z["dir"] > 0 for z in r), dn=sum(z["dir"] < 0 for z in r))
        k = store.shift(k, 1)
    if len(H) >= 60:
        store.save("news_old", H)
    return "%d months of old headlines" % len(H)

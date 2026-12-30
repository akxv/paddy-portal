"""Fetch the page's libraries once: three.js, the Anek font and the district map. python3 tools/vendor.py

They are stored in docs/lib, so the portal itself never loads code from another website.
"""
import io, json, os, sys, tarfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from paddy.net import fetch

LIB = os.path.join(ROOT, "docs", "lib")
NPM = "https://registry.npmjs.org/"
MAP = "https://raw.githubusercontent.com/udit-001/india-maps-data/main/topojson/india.json"
PACK = [
    ("three/-/three-0.170.0.tgz", {"package/build/three.module.min.js": "three.js", "package/examples/jsm/controls/OrbitControls.js": "OrbitControls.js", "package/LICENSE": "three-LICENSE.txt"}),
    ("@fontsource-variable/anek-devanagari/-/anek-devanagari-%s.tgz", {"package/files/anek-devanagari-latin-standard-normal.woff2": "anek-latin.woff2",
     "package/files/anek-devanagari-devanagari-wght-normal.woff2": "anek-deva.woff2", "package/LICENSE": "anek-LICENSE.txt"}),
]


def main():
    os.makedirs(LIB, exist_ok=True)
    for url, files in PACK:
        if all(os.path.exists(os.path.join(LIB, f)) for f in files.values()):
            continue
        if "%s" in url:
            url = url % json.loads(fetch(NPM + "@fontsource-variable%2fanek-devanagari/latest"))["version"]
        with tarfile.open(fileobj=io.BytesIO(fetch(NPM + url, timeout=180)), mode="r:gz") as t:
            for a, b in files.items():
                with open(os.path.join(LIB, b), "wb") as f:
                    f.write(t.extractfile(a).read())
                print("saved", b)
    path = os.path.join(LIB, "india.json")
    if not os.path.exists(path):
        t = json.loads(fetch(MAP, timeout=120))
        arcs = lambda g: g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        T, O = t["transform"], t["objects"]
        o = dict(k=[round(x, 8) for x in T["scale"]], o=[round(x, 6) for x in T["translate"]], a=t["arcs"],
                 d=[[g["properties"]["district"], g["properties"]["st_nm"], arcs(g)] for g in O["districts"]["geometries"] if g.get("arcs")],
                 s=[[g["properties"]["st_nm"], arcs(g)] for g in O["states"]["geometries"] if g.get("arcs")])
        with open(path, "w", encoding="utf8") as f:
            json.dump(o, f, separators=(",", ":"), ensure_ascii=False)
        print("saved india.json")


if __name__ == "__main__":
    main()

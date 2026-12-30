"""Match Agmarknet's district names to the map. Run again if Agmarknet adds districts: python3 tools/names.py"""
import difflib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paddy import store

HAND = {"Gujarat|Kachchh": "Kutch", "Haryana|Mewat": "Nuh", "Chhattisgarh|Dantewada": "Dakshin Bastar Dantewada", "Chhattisgarh|Kanker": "Uttar Bastar Kanker",
        "Tamil Nadu|Tuticorin": "Thoothukkudi", "Punjab|Mohali": "S.A.S. Nagar", "Punjab|Muktsar": "Sri Muktsar Sahib", "Punjab|Nawanshahr": "Shahid Bhagat Singh Nagar",
        "Odisha|Sonepur": "Subarnapur", "Uttarakhand|Chamoli (Gopeshwar)": "Chamoli", "Uttarakhand|Garhwal (Pauri)": "Pauri Garhwal", "Tripura|West District": "West Tripura",
        "Telangana|Asifabad": "Komaram Bheem", "Telangana|Hanumakonda": "Warangal Urban", "Telangana|Warangal": "Warangal Rural", "West Bengal|Medinipur(W)": "Paschim Medinipur",
        "Uttar Pradesh|Bhadohi(Sant Ravi Nagar)": "Bhadohi", "Uttar Pradesh|Kanpur": "Kanpur Nagar", "Uttar Pradesh|Mau(Maunathbhanjan)": "Mau", "Madhya Pradesh|Narmadapuram": "Hoshangabad",
        "Bihar|Chhapra": "Saran", "Maharashtra|Chattrapati Sambhajinagar": "Aurangabad", "Maharashtra|Dharashiv": "Osmanabad", "Karnataka|Bengaluru South": "Ramanagara", "Tamil Nadu|Thiruvellore": "Thiruvallur",
        "Gujarat|The Dangs": "Dang", "Gujarat|Vadodara(Baroda)": "Vadodara", "Haryana|Gurgaon": "Gurugram", "Karnataka|Bellary": "Ballari", "Tamil Nadu|Nagercoil (Kannyiakumari)": "Kanyakumari",
        "Telangana|Bhupalapally": "Jayashankar Bhupalapally", "Uttar Pradesh|Khiri (Lakhimpur)": "Lakhimpur Kheri", "Bihar|Luckeesarai": "Lakhisarai"}
NEW = {"Andhra Pradesh|Markapuram", "Andhra Pradesh|NTR", "Tamil Nadu|Mayiladuthurai", "Rajasthan|Balotra", "Rajasthan|Beawar", "Rajasthan|Phalodi", "Karnataka|Vijayanagara",
       "Madhya Pradesh|Maihar", "Madhya Pradesh|Pandhurna", "Telangana|Mulugu"}
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())


def main():
    g = json.load(open(os.path.join(store.ROOT, "docs", "lib", "india.json"), encoding="utf8"))
    geo, names, out, left = {}, {}, {}, []
    for d, s, _ in g["d"]:
        geo.setdefault(s, []).append(d)
    for c, t in store.load("agm_ids").items():
        if isinstance(t, dict):
            for s, o in t.items():
                names.setdefault(s, set()).update(o["districts"])
    for c in ("paddy", "rice"):
        for day in store.load("daily").get(c, {}).get("dist", {}).values():
            for k in day:
                s, d = k.split("|")
                names.setdefault(s, set()).add(d)
    for s in names:
        G = {norm(d): d for d in geo.get(s, [])}
        for d in sorted(names[s]):
            k = s + "|" + d
            h = HAND.get(k)
            if h and h not in geo[s]:
                m = difflib.get_close_matches(norm(h), list(G), 1, .55)
                h = G[m[0]] if m else None
                print("hand match", k, "->", h)
            if not h and k not in NEW:
                m = [norm(d)] if norm(d) in G else difflib.get_close_matches(norm(d), list(G), 1, .74)
                h = G[m[0]] if m else None
            if h:
                out.setdefault(s, {})[d] = h
            else:
                left.append(k)
    json.dump(out, open(os.path.join(store.ROOT, "docs", "lib", "names.json"), "w", encoding="utf8"), separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    print(sum(len(v) for v in out.values()), "matched;", len(left), "newer than the map:", left)


if __name__ == "__main__":
    main()

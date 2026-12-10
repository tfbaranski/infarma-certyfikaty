#!/usr/bin/env python3
"""Buduje site/data.json z data/raw/*.json (+ data/text, data/archive.json)."""
import collections, datetime as dt, glob, json, os, re, sys, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tags as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://certyfikacja.infarma.pl"
CERT = BASE + "/assets/components/ocenawydarzen/connector.php?ctx=Certyfikacja&action=getcertificate&id="
VIEW = BASE + "/baza-wydarzen/#!/view/"

STATUS = {
 "compliant": ("tak", "Spełnia standardy INFARMY"),
 "compliant_location": ("tak", "Spełnia standardy INFARMY / ryzyko lokalizacji"),
 "not_compliant": ("nie", "Nie spełnia standardów INFARMY"),
 "insufficent": ("brak", "Brak oceny / niewystarczające informacje"),
 "rejected": ("brak", "Nie podlega certyfikacji"),
 "not_reviewed": ("brak", "Oczekuje na certyfikację"),
 "moderation": ("brak", "W trakcie certyfikacji"),
 "withdrawn": ("brak", "Wycofany"),
}
TYPES = {"kongres_konferencja": "Kongres, konferencja", "cykliczne": "Wydarzenie cykliczne", "warsztat": "Warsztat",
         "sympozjum": "Sympozjum", "inne_wydarzenie": "Inne wydarzenie"}
AUD = {"lekarze": "Lekarze", "pielegniarki": "Pielęgniarki", "farmaceuci": "Farmaceuci", "studenci": "Studenci",
       "ratownicy": "Ratownicy medyczni", "inne_osoby": "Inne osoby"}
PART = {"do_50_uczestnikow": "< 50", "50_99_uczestnikow": "50–99", "100_399_uczestnikow": "100–399",
        "400_999_uczestnikow": "400–999", "1000_1999_uczestnikow": "1000–1999", "powyzej_2000": "> 2000"}
RANGE = {"lokalny": "Lokalny", "krajowy": "Krajowy", "miedzynarodowy": "Międzynarodowy"}
EDIT = {"pierwszy_raz": "Pierwsza edycja", "mniej_jak_3": "Do 3 edycji", "wiecej_niz_3": "Ponad 3 edycje"}

def fold(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("ł", "l").replace("Ł", "L"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")

def titlecase(w):
    if w.isupper() and len(w) > 3:
        return "-".join(p.capitalize() for p in w.lower().split("-"))
    return w

ONLINE_WORDS = re.compile(r"\b(online|on-line|hybryd\w*|wydarzenie|webinar|transmisja|dzie[nń]|i{1,3}|oraz|i)\b", re.I)

def split_city(raw, is_web, hybrid):
    """→ (miasto, okolice/uwaga, format)"""
    s = (raw or "").strip()
    low = fold(s)
    fmt = "stacjonarne"
    if is_web:
        fmt = "hybrydowe" if hybrid else "online"
    if "hybryd" in low: fmt = "hybrydowe"
    elif "online" in low or "on-line" in low:
        fmt = "online" if re.fullmatch(r"\W*(wydarzenie\s+)?on-?line\W*", low) else "hybrydowe"
    # kod pocztowy: "ul. X 1, 22-400 Zamość" → Zamość
    s = re.sub(r"\bk\s*[./]\s*", "k. ", s)          # "k/Kielc" → "k. Kielc"
    m = re.search(r"\d{2}-\d{3}\s+([^\d,/;]+)", s)
    if m: s = m.group(1)
    s = re.split(r"\s*[/+;]\s*|,\s*", s)
    parts = [ONLINE_WORDS.sub(" ", p).strip(" .-") for p in s]
    parts = [p for p in parts if p and not re.fullmatch(r"[\W\d]*", p)]
    if not parts:
        return "", "", fmt
    city = re.sub(r"\s+", " ", parts[0])
    near = ""
    m = re.match(r"(.+?)\s+k\.\s*(.+)", city)
    if m:
        city, near = m.group(1).strip(), "k. " + m.group(2).strip()
    city = re.sub(r"\s+\d+\s*\w?$", "", city)  # "Cedzyna 44 C"
    city = " ".join(titlecase(w) for w in city.split())
    if city.islower(): city = city.title()
    return city, near, fmt

def org_list(v, keys):
    return [v[k].strip() for k in keys if (v.get(k) or "").strip()]

def file_url(u):
    return BASE + u if u else ""

COMPILED = {k: (lbl, [re.compile(p) for p in pats]) for k, (lbl, pats) in T.AREAS.items()}

def classify(strong_text, prog_text):
    strong = [k for k, (_, ps) in COMPILED.items() if any(p.search(strong_text) for p in ps)]
    hits = {}
    for k, (_, ps) in COMPILED.items():
        n = sum(len(p.findall(prog_text)) for p in ps)
        if n: hits[k] = n
    weak = []
    if hits:
        top = max(hits.values())
        cand = sorted((k for k, n in hits.items() if n >= T.TEXT_MIN_HITS and n >= T.TEXT_REL * top and k not in strong),
                      key=lambda k: -hits[k])
        weak = cand[:T.TEXT_MAX_AREAS]
    return strong, weak

def main():
    arch = {}
    ap = os.path.join(ROOT, "data", "archive.json")
    if os.path.exists(ap): arch = json.load(open(ap, encoding="utf-8"))
    rows, cities = [], collections.Counter()
    today = dt.date.today().isoformat()
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*.json"))):
        v = json.load(open(f, encoding="utf-8"))
        eid = v["id"]; lst = v.get("_list") or {}
        tp = os.path.join(ROOT, "data", "text", f"{eid}.txt")
        prog = fold(open(tp, encoding="utf-8").read()) if os.path.exists(tp) else ""
        log = org_list(v, ("organiser_1", "organiser_2"))
        mer = org_list(v, ("organiser_3", "organiser_4", "organiser_5"))
        name = (v.get("event_name") or "").strip()
        strong, weak = classify(fold(name + " | " + " | ".join(log + mer)), prog)
        cs = v.get("certification_status") or ""
        std, stlabel = STATUS.get(cs, ("brak", cs or "—"))
        aud = v.get("target_audience") or []
        if isinstance(aud, str): aud = [a for a in aud.split(",") if a]
        locs = v.get("locations") or [{"date_start": lst.get("date_start"), "date_end": lst.get("date_end"),
                                       "date": lst.get("date"), "location": lst.get("location"), "city": lst.get("city")}]
        has_cert = cs in ("compliant", "compliant_location") and v.get("certificate_no")
        a = arch.get(str(eid), {})
        files = []
        for key, label in (("file_final_programme", "Program naukowy (ostateczny)"), ("file_programme", "Program naukowy"),
                           ("file_final_hospitality", "Program pozamerytoryczny (ostateczny)"), ("file_hospitality", "Program pozamerytoryczny")):
            if v.get(key + "_url"):
                files.append({"k": key, "l": label, "u": file_url(v[key + "_url"]), "ext": v[key].rsplit(".", 1)[-1].lower(),
                              "a": a.get(key, {}).get("url", "")})
        base = {
            "id": eid, "n": name, "type": TYPES.get(v.get("event_type"), v.get("event_type") or ""),
            "aud": [AUD.get(x, x) for x in aud], "std": std, "st": stlabel, "cs": cs,
            "cert": v.get("certificate_no") or None,
            "certUrl": (CERT + str(eid)) if has_cert else "", "certArch": a.get("certificate", {}).get("url", ""),
            "url": (v.get("url") or "").strip(), "src": VIEW + str(eid),
            "log": log, "mer": mer, "files": files,
            "part": PART.get(v.get("participants"), ""), "range": RANGE.get(v.get("range"), ""),
            "ed": EDIT.get(v.get("editions"), ""),
            "areas": strong + weak, "areasProg": weak,
            "created": (v.get("created_on") or "")[:10], "approved": (v.get("approved_on") or "")[:10],
            "nLoc": len(locs),
        }
        for i, l in enumerate(sorted(locs, key=lambda l: (l.get("date_start") or "", l.get("city") or ""))):
            city, near, fmt = split_city(l.get("city"), v.get("is_webinar"), v.get("webinar_hybrid"))
            r = dict(base)
            r.update({"key": f"{eid}-{i}", "ds": l.get("date_start") or "", "de": l.get("date_end") or l.get("date_start") or "",
                      "dl": l.get("date") or "", "city": city, "near": near, "cityRaw": l.get("city") or "",
                      "venue": (l.get("location") or "").strip(), "fmt": fmt, "iLoc": i + 1})
            tagset = set(r["areas"])
            tagset.add(slug(fmt))
            tagset.add(slug(r["type"]).split("-")[0])
            for x in r["aud"]: tagset.add(slug(x).split("-")[0])
            if city: tagset.add(slug(city))
            tagset.add({"tak": "spelnia", "nie": "nie-spelnia", "brak": "bez-oceny"}[std])
            r["tags"] = sorted(t for t in tagset if t)
            rows.append(r)
            if city: cities[city] += 1
    rows.sort(key=lambda r: (r["ds"], r["n"]))
    out = {
        "meta": {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "events": len({r["id"] for r in rows}),
                 "rows": len(rows), "from": os.environ.get("FROM_DATE", "2026-01-01"), "source": BASE + "/baza-wydarzen/#!/list"},
        "areas": {k: lbl for k, (lbl, _) in T.AREAS.items()},
        "rows": rows,
    }
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "site", "data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    ac = collections.Counter(a for r in rows if r["iLoc"] == 1 for a in r["areas"])
    print(f"{out['meta']['events']} wydarzeń, {len(rows)} terminów, {len(cities)} miast; bez obszaru: "
          f"{sum(1 for r in rows if r['iLoc']==1 and not r['areas'])}", file=sys.stderr)
    print("obszary:", ac.most_common(), file=sys.stderr)

if __name__ == "__main__":
    main()

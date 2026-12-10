#!/usr/bin/env python3
"""Pobiera z certyfikacja.infarma.pl wszystkie wydarzenia od FROM_DATE (domyślnie 2026-01-01).

Zapisuje:
  data/raw/<id>.json   – pełny rekord z akcji `view` (+ pole _list z rekordu listy)
  data/text/<id>.txt   – tekst programu (PDF/DOCX), do tagowania
Rekordy szczegółów są odświeżane, gdy są nowe, zmieniły się na liście albo wydarzenie
kończy się nie wcześniej niż REFRESH_DAYS dni temu.
"""
import concurrent.futures as cf, datetime as dt, io, json, os, re, subprocess, sys, tempfile, time, urllib.parse
import requests

BASE = "https://certyfikacja.infarma.pl"
API = BASE + "/assets/components/ocenawydarzen/connector.php?ctx=Certyfikacja&action="
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
TXT = os.path.join(ROOT, "data", "text")
FROM_DATE = os.environ.get("FROM_DATE", "2026-01-01")
REFRESH_DAYS = int(os.environ.get("REFRESH_DAYS", "45"))
UA = {"User-Agent": "Mozilla/5.0 (infarma-certyfikaty; przegladarka bazy wydarzen)"}

S = requests.Session(); S.headers.update(UA)

def req(method, url, **kw):
    for i in range(5):
        try:
            r = S.request(method, url, timeout=60, **kw)
            if r.status_code == 200:
                return r
            err = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            err = str(e)
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url}: {err}")

def get_list():
    out, start, total = [], 0, None
    while total is None or start < total:
        r = req("POST", API + "getlist", json={"date_start": FROM_DATE, "date_end": "2040-12-31",
                                                 "sort": "date_start", "sortdir": "asc", "start": start, "limit": 20}).json()
        total = r["total"]; res = r["results"]
        if not res: break
        out += res; start += len(res)
    uniq = {e["id"]: e for e in out}
    print(f"lista: {len(uniq)} wydarzeń (total {total})", file=sys.stderr)
    return list(uniq.values())

def get_view(eid):
    j = req("GET", API + f"view&id={eid}").json()
    return j.get("object") or {}

def extract_text(url):
    r = req("GET", BASE + url)
    data, ct = r.content, r.headers.get("content-type", "")
    low = url.lower()
    try:
        if low.endswith(".pdf") or "pdf" in ct:
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(data); f.flush()
                return subprocess.run(["pdftotext", "-q", "-layout", f.name, "-"], capture_output=True, text=True, timeout=120).stdout
        if low.endswith(".xlsx"):
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            return "\n".join(" ".join(str(c) for c in row if c is not None) for ws in wb.worksheets for row in ws.iter_rows(values_only=True))
        if low.endswith(".docx"):
            import docx
            d = docx.Document(io.BytesIO(data))
            parts = [p.text for p in d.paragraphs]
            for t in d.tables:
                for row in t.rows:
                    parts.append(" ".join(c.text for c in row.cells))
            return "\n".join(parts)
    except Exception as e:
        print(f"  tekst {url}: {e}", file=sys.stderr)
    return ""

def main():
    os.makedirs(RAW, exist_ok=True); os.makedirs(TXT, exist_ok=True)
    lst = get_list()
    today = dt.date.today()
    todo = []
    for e in lst:
        p = os.path.join(RAW, f"{e['id']}.json")
        old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
        recent = (e.get("date_end") or e.get("date_start") or "9999") >= (today - dt.timedelta(days=REFRESH_DAYS)).isoformat()
        if old is None or recent or old.get("_list") != e:
            todo.append(e)
    print(f"szczegóły do pobrania: {len(todo)}", file=sys.stderr)

    def work(e):
        v = get_view(e["id"]); v["_list"] = e
        tp = os.path.join(TXT, f"{e['id']}.txt")
        src = v.get("file_final_programme_url") or v.get("file_programme_url") or ""
        key = f"#src: {src}\n"
        have = open(tp, encoding="utf-8").readline() if os.path.exists(tp) else ""
        if src and have != key:
            t = extract_text(src)
            t = re.sub(r"[ \t]+", " ", t); t = re.sub(r"\n\s*\n+", "\n", t)
            open(tp, "w", encoding="utf-8").write(key + t[:60000])
        json.dump(v, open(os.path.join(RAW, f"{e['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        return e["id"]

    done = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for f in cf.as_completed([ex.submit(work, e) for e in todo]):
            try:
                f.result(); done += 1
                if done % 200 == 0: print(f"  {done}/{len(todo)}", file=sys.stderr)
            except Exception as err:
                print(f"  błąd: {err}", file=sys.stderr)
    # usuń rekordy, które zniknęły z bazy (wycofane)
    ids = {str(e["id"]) for e in lst}
    for fn in os.listdir(RAW):
        if fn.endswith(".json") and fn[:-5] not in ids:
            os.remove(os.path.join(RAW, fn))
            tp = os.path.join(TXT, fn[:-5] + ".txt")
            if os.path.exists(tp): os.remove(tp)
    print(f"gotowe: {done}/{len(todo)}", file=sys.stderr)

if __name__ == "__main__":
    main()

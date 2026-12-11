#!/usr/bin/env python3
"""Zapytania e-mailem przez Resend (bez Google).

Co kilka minut (GitHub Actions, mail.yml) pobiera nowe maile odebrane przez Resend Inbound
(GET /emails/receiving), traktuje TEMAT jako zapytanie (jak wyszukiwarka dashboardu) i odsyła
nadawcy pełne rekordy przez Resend API (POST /emails). Odpowiada tylko adresom z MAIL_ALLOWED.

Zmienne (sekrety/zmienne repozytorium):
  RESEND_API_KEY  – klucz API Resend (sekret)
  MAIL_FROM       – nadawca odpowiedzi, z domeny zweryfikowanej w Resend, np. "Wyszukiwarka wydarzeń <szukaj@programylekowe.info.pl>"
  MAIL_TO         – adres odbiorczy (np. szukaj@xxxx.resend.app); maile na inne adresy są pomijane (puste = wszystkie)
  MAIL_ALLOWED    – dozwoleni nadawcy, po przecinku, małymi literami
  STATE           – plik ze stanem (przetworzone id), domyślnie .mailstate/seen.json
"""
import base64, datetime as dt, html, json, os, re, sys, unicodedata, urllib.parse
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.resend.com"
KEY = os.environ.get("RESEND_API_KEY", "")
FROM = os.environ.get("MAIL_FROM", "")
TO = {a.strip().lower() for a in os.environ.get("MAIL_TO", "").split(",") if a.strip()}
ALLOWED = {a.strip().lower() for a in os.environ.get("MAIL_ALLOWED", "").split(",") if a.strip()}
STATE = os.environ.get("STATE", os.path.join(ROOT, ".mailstate", "seen.json"))
DASH = "https://programylekowe.info.pl/certyfikaty/"
MAX_RES, MAX_ATT = 25, 0  # bez załączników PDF, tylko linki
H = {"Authorization": f"Bearer {KEY}", "User-Agent": "infarma-certyfikaty-mail"}

def fold(s):
    s = unicodedata.normalize("NFKD", str(s or "").replace("ł", "l").replace("Ł", "L"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()
esc = lambda s: html.escape(str(s if s is not None else ""))
addr = lambda s: (re.search(r"<([^>]+)>", s or "") or re.search(r"(\S+@\S+)", s or "") or [None, ""])[1].strip().lower()

def search(q, data):
    tags, words, neg = [], [], []
    for m in re.finditer(r'(-?)"([^"]+)"|(\S+)', q):
        if m.group(2):
            (neg if m.group(1) else words).append(fold(m.group(2))); continue
        t, n = m.group(3), False
        if t.startswith("-") and len(t) > 1: n, t = True, t[1:]
        if t.startswith("#") and len(t) > 1: tags.append((fold(t[1:]), n))
        else: (neg if n else words).append(fold(t))
    by = {}
    for r in data["rows"]:
        hay = fold(" | ".join(map(str, [r["n"], r["city"], r["near"], r["cityRaw"], r["venue"], r["type"], r["fmt"], " ".join(r["aud"]), r["st"],
              r["cert"] or "", r["id"], " ".join(r["log"]), " ".join(r["mer"]), " ".join(data["areas"].get(a, a) for a in r["areas"]),
              r["url"], " ".join(r["tags"]), r["dl"]])))
        if any(any(x == t or x.startswith(t) for x in r["tags"]) == n for t, n in tags): continue
        if any(w not in hay for w in words) or any(w in hay for w in neg): continue
        by.setdefault(r["id"], []).append(r)
    today = dt.date.today().isoformat()
    up = sorted((v for v in by.values() if v[-1]["de"] >= today), key=lambda v: v[0]["ds"])
    past = sorted((v for v in by.values() if v[-1]["de"] < today), key=lambda v: v[0]["ds"], reverse=True)
    return up + past

def record(locs, data):
    r = locs[0]
    row = lambda k, v: f'<tr><td style="color:#6a655d;padding:3px 12px 3px 0;vertical-align:top;white-space:nowrap">{k}</td><td style="padding:3px 0">{v}</td></tr>' if v else ""
    cert = r["certArch"] or r["certUrl"]
    terms = "<br>".join(f'{esc(l["dl"] or l["ds"])}: <b>{esc(l["city"] or l["cityRaw"] or "online")}</b>{", " + esc(l["venue"]) if l["venue"] else ""} ({esc(l["fmt"])})' for l in locs)
    files = "<br>".join(f'<a href="{esc(f["a"] or f["u"])}">{esc(f["l"])} ({esc(f["ext"].upper())})</a>' for f in r["files"])
    return f'''<div style="border:1px solid #dcd8d0;border-radius:8px;padding:12px 14px;margin:0 0 12px">
<div style="font-size:16px;font-weight:600;margin-bottom:6px">{esc(r["n"])}</div><table style="font-size:14px;border-collapse:collapse">
{row("Termin / miejsce", terms)}{row("Standard INFARMY", esc(r["st"]))}
{row("Nr certyfikatu", (f'<a href="{esc(cert)}">{r["cert"]} (PDF)</a>' if cert else esc(r["cert"])) if r["cert"] else "—")}
{row("Org. logistyczny", esc(", ".join(r["log"])) or "—")}{row("Org. merytoryczny", esc(", ".join(r["mer"])) or "—")}
{row("Rodzaj", esc(r["type"]))}{row("Dla kogo", esc(", ".join(r["aud"])))}{row("Obszary", esc(", ".join(data["areas"].get(a, a) for a in r["areas"])))}
{row("Uczestnicy / zasięg", esc(" · ".join(x for x in (r["part"], r["range"], r["ed"]) if x)))}{row("Program", files)}
{row("Strona wydarzenia", f'<a href="{esc(r["url"])}">{esc(r["url"])}</a>' if r["url"] else "")}
{row("Rekord INFARMA", f'<a href="{esc(r["src"])}">{esc(r["src"])}</a>')}</table></div>'''

def answer(q, data):
    head = '<div style="font-family:Arial,sans-serif;color:#24221f;max-width:760px">'
    help_ = ("<p>W temacie maila wpisz zapytanie, np.:</p><ul><li><b>#kardiologia warszawa</b>: tag obszaru i słowo</li>"
             "<li><b>Forum Polskiej Onkologii</b>: nazwa lub jej fragment</li><li><b>11860</b>: numer certyfikatu</li>"
             "<li><b>#onkologia #online -webinar</b>: kilka warunków, „-” wyklucza</li></ul><p>Tagi obszarów: "
             + ", ".join("#" + k for k in data["areas"]) + ".</p>")
    if not q or re.fullmatch(r"(pomoc|help|\?)", q, re.I):
        return head + help_ + "</div>", []
    res = search(q, data)
    link = DASH + "#when=all&q=" + urllib.parse.quote(q)
    out = head + f"<p>Zapytanie: <b>{esc(q)}</b>. Znaleziono wydarzeń: <b>{len(res)}</b>"
    out += (f', poniżej pierwsze {MAX_RES} (najpierw nadchodzące). <a href="{link}">Wszystkie w przeglądarce</a>.' if len(res) > MAX_RES else ".") + "</p>"
    if not res: out += help_
    out += "".join(record(l, data) for l in res[:MAX_RES])
    out += f'<p style="color:#6a655d;font-size:12px">Dane z certyfikacja.infarma.pl, stan na {esc(data["meta"]["generated"])}. <a href="{link}">Otwórz w przeglądarce</a>.</p></div>'
    att = []
    if 0 < len(res) <= MAX_ATT:
        for l in res:
            c = l[0]["certArch"] or l[0]["certUrl"]
            if not c: continue
            try:
                b = requests.get(c, timeout=60)
                if b.ok and b.content[:4] == b"%PDF":
                    att.append({"filename": f"INFARMA_Certyfikat_{l[0]['cert']}.pdf", "content": base64.b64encode(b.content).decode()})
            except requests.RequestException: pass
    return out, att

def main():
    if not KEY or not FROM:
        print("Brak RESEND_API_KEY lub MAIL_FROM – pomijam.", file=sys.stderr); return
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    seen = json.load(open(STATE)) if os.path.exists(STATE) else {"ids": []}
    first_run = not seen["ids"]
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = requests.get(API + "/emails/receiving", headers=H, params={"limit": 100, "start_date": since}, timeout=60)
    r.raise_for_status()
    mails = sorted(r.json().get("data", []), key=lambda m: m.get("created_at", ""))
    data = None
    for m in mails:
        if m["id"] in seen["ids"]: continue
        seen["ids"].append(m["id"])
        if first_run and m.get("created_at", "") < (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).isoformat():
            continue                      # przy pierwszym uruchomieniu nie odpowiadaj na stare maile
        sender = addr(m.get("from"))
        to = {addr(x) for x in m.get("to") or []}
        if TO and not (TO & to): continue
        if ALLOWED and sender not in ALLOWED:
            print(f"pomijam nadawcę spoza listy: {sender}", file=sys.stderr); continue
        q = re.sub(r"^\s*((re|fw|fwd|odp|pd)\s*:\s*)+", "", m.get("subject") or "", flags=re.I).strip()
        if data is None: data = json.load(open(os.path.join(ROOT, "site", "data.json"), encoding="utf-8"))
        body, att = answer(q, data)
        payload = {"from": FROM, "to": [sender], "subject": f"Re: {m.get('subject') or 'INFARMA'}", "html": body}
        if att: payload["attachments"] = att
        if m.get("message_id"): payload["headers"] = {"In-Reply-To": m["message_id"], "References": m["message_id"]}
        s = requests.post(API + "/emails", headers=H, json=payload, timeout=60)
        print(f"odpowiedź do {sender} na „{q}”: HTTP {s.status_code} {s.text[:200] if not s.ok else ''}", file=sys.stderr)
    seen["ids"] = seen["ids"][-500:]
    json.dump(seen, open(STATE, "w"))

if __name__ == "__main__":
    main()

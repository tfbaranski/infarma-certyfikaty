#!/usr/bin/env python3
"""Archiwizuje pliki (certyfikat PDF, program, program pozamerytoryczny) wydarzeń zaczynających się
od ARCHIVE_FROM jako załączniki GitHub Releases (jedno wydanie na miesiąc rozpoczęcia: archiwum-RRRR-MM).
Wymaga `gh` z tokenem (GH_TOKEN) i zmiennej GITHUB_REPOSITORY. Stan w data/archive.json."""
import glob, hashlib, json, os, re, subprocess, sys, tempfile, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://certyfikacja.infarma.pl"
CERT = BASE + "/assets/components/ocenawydarzen/connector.php?ctx=Certyfikacja&action=getcertificate&id="
ARCHIVE_FROM = os.environ.get("ARCHIVE_FROM", "2026-12-10")
REPO = os.environ.get("GITHUB_REPOSITORY", "tfbaranski/infarma-certyfikaty")
MAX = int(os.environ.get("ARCHIVE_MAX", "1500"))
AP = os.path.join(ROOT, "data", "archive.json")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (infarma-certyfikaty; archiwum)"

def gh(*a, check=True):
    return subprocess.run(["gh", *a], capture_output=True, text=True, check=check)

releases = set()
def ensure_release(tag):
    if tag in releases: return
    if gh("release", "view", tag, "-R", REPO, check=False).returncode != 0:
        gh("release", "create", tag, "-R", REPO, "--title", f"Archiwum plików – wydarzenia {tag[-7:]}",
           "--notes", "Kopie certyfikatów INFARMY i programów wydarzeń (pobierane automatycznie).")
    releases.add(tag)

def download(url):
    for i in range(4):
        try:
            r = S.get(url, timeout=120)
            if r.status_code == 200 and r.content: return r
        except requests.RequestException: pass
        time.sleep(3 * (i + 1))
    return None

def main():
    arch = json.load(open(AP, encoding="utf-8")) if os.path.exists(AP) else {}
    done = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*.json"))):
        v = json.load(open(f, encoding="utf-8"))
        locs = v.get("locations") or [v.get("_list") or {}]
        ds = min((l.get("date_start") or "9999") for l in locs)
        if ds < ARCHIVE_FROM: continue
        eid = str(v["id"]); a = arch.setdefault(eid, {})
        tag = "archiwum-" + ds[:7]
        jobs = []
        if v.get("certification_status") in ("compliant", "compliant_location") and v.get("certificate_no"):
            src = f"cert:{v['certificate_no']}"
            if a.get("certificate", {}).get("src") != src:
                jobs.append(("certificate", CERT + eid, f"{eid}-certyfikat-{v['certificate_no']}.pdf", src))
        for key in ("file_programme", "file_final_programme", "file_hospitality", "file_final_hospitality"):
            fn, url = v.get(key), v.get(key + "_url")
            if not fn or not url: continue
            if a.get(key, {}).get("src") == fn: continue
            ext = re.sub(r"[^a-z0-9]", "", fn.rsplit(".", 1)[-1].lower())[:5] or "bin"
            h = hashlib.sha1(fn.encode()).hexdigest()[:8]
            jobs.append((key, BASE + url, f"{eid}-{key.replace('file_', '').replace('_', '-')}-{h}.{ext}", fn))
        for key, url, name, src in jobs:
            if done >= MAX: break
            r = download(url)
            if not r:
                print(f"  nie pobrano {url}", file=sys.stderr); continue
            if key == "certificate" and "pdf" not in r.headers.get("content-type", ""):
                print(f"  certyfikat {eid}: nie PDF ({r.headers.get('content-type')})", file=sys.stderr); continue
            ensure_release(tag)
            with tempfile.TemporaryDirectory() as td:
                p = os.path.join(td, name); open(p, "wb").write(r.content)
                res = gh("release", "upload", tag, p, "--clobber", "-R", REPO, check=False)
            if res.returncode != 0:
                print(f"  upload {name}: {res.stderr.strip()[:200]}", file=sys.stderr); continue
            a[key] = {"src": src, "url": f"https://github.com/{REPO}/releases/download/{tag}/{name}", "bytes": len(r.content)}
            done += 1
        if not a: arch.pop(eid, None)
        if done >= MAX: break
    json.dump(arch, open(AP, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(f"archiwum: dodano {done} plików, wydarzeń w archiwum {len(arch)}", file=sys.stderr)

if __name__ == "__main__":
    main()

"use strict";
const $ = s => document.querySelector(s);
const fold = s => (s || "").toString().replace(/ł/g, "l").replace(/Ł/g, "L").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
const esc = s => (s ?? "").toString().replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const MONTHS = ["sty","lut","mar","kwi","maj","cze","lip","sie","wrz","paź","lis","gru"];
const PAGE = 100;
let D, ROWS = [], view = [], shown = 0, sortKey = "ds", sortDir = -1, TAGS = [];   // domyślnie: od najnowszej daty
const today = new Date().toISOString().slice(0, 10);
const STDL = {tak: "Spełnia", nie: "Nie spełnia", brak: "Bez oceny"};
const TAGLABEL = {};

function fmtDate(r) {
  const a = r.ds, b = r.de;
  if (!a) return "—";
  const [y1, m1, d1] = a.split("-").map(Number), [y2, m2, d2] = (b || a).split("-").map(Number);
  if (a === b || !b) return `${d1} ${MONTHS[m1 - 1]} ${y1}`;
  if (y1 === y2 && m1 === m2) return `${d1}–${d2} ${MONTHS[m1 - 1]} ${y1}`;
  if (y1 === y2) return `${d1} ${MONTHS[m1 - 1]} – ${d2} ${MONTHS[m2 - 1]} ${y1}`;
  return `${d1} ${MONTHS[m1 - 1]} ${y1} – ${d2} ${MONTHS[m2 - 1]} ${y2}`;
}
const certHref = r => r.certArch || r.certUrl;
const progFile = r => r.files.find(f => f.k === "file_final_programme") || r.files.find(f => f.k === "file_programme");

async function init() {
  D = await fetch("data.json", {cache: "no-cache"}).then(r => r.json());
  ROWS = D.rows;
  for (const [k, v] of Object.entries(D.areas)) TAGLABEL[k] = v;
  const tc = {};
  for (const r of ROWS) {
    r._hay = fold([r.n, r.city, r.near, r.cityRaw, r.venue, r.type, r.fmt, r.aud.join(" "), r.st, r.cert, r.log.join(" "), r.mer.join(" "),
      r.areas.map(a => D.areas[a]).join(" "), r.url, r.part, r.range, r.ed, r.tags.join(" "), r.dl].join(" | "));
    for (const t of r.tags) tc[t] = (tc[t] || 0) + 1;
  }
  TAGS = Object.entries(tc).sort((a, b) => b[1] - a[1]);
  const ev = D.meta.events, upc = new Set(ROWS.filter(r => r.de >= today).map(r => r.id)).size;
  $("#lead").innerHTML = `${ev.toLocaleString("pl")} wydarzeń od ${D.meta.from.slice(0, 4)} r. (${upc.toLocaleString("pl")} nadchodzących), dane z <a href="${esc(D.meta.source)}" target="_blank" rel="noopener">bazy INFARMY</a>, aktualizacja ${new Date(D.meta.generated).toLocaleString("pl", {dateStyle: "medium", timeStyle: "short"})}.`;
  fillSelect("#f-city", count(r => r.city).filter(([k]) => k), "Wszystkie miasta");
  fillSelect("#f-area", Object.keys(D.areas).map(k => [k, ROWS.filter(r => r.iLoc === 1 && r.areas.includes(k)).length]).filter(x => x[1]).sort((a, b) => fold(D.areas[a[0]]).localeCompare(fold(D.areas[b[0]]))), "Wszystkie obszary", k => D.areas[k]);
  fillSelect("#f-type", count(r => r.type), "Wszystkie");
  fillSelect("#f-aud", count(r => r.aud, true), "Wszyscy");
  const areaCounts = Object.keys(D.areas).map(k => [k, ROWS.filter(r => r.de >= today && r.areas.includes(k)).length]).sort((a, b) => b[1] - a[1]).slice(0, 14);
  $("#chips").innerHTML = areaCounts.map(([k]) => `<button class="chip" data-tag="${k}">#${k}</button>`).join("");
  readHash();
  bind();
  apply();
}

function count(fn, multi) {
  const c = {};
  for (const r of ROWS) { if (r.iLoc !== 1 && !multi) {} const v = fn(r); for (const x of (Array.isArray(v) ? v : [v])) c[x] = (c[x] || 0) + 1; }
  return Object.entries(c).sort((a, b) => fold(a[0]).localeCompare(fold(b[0])));
}
function fillSelect(sel, entries, all, label = k => k) {
  $(sel).innerHTML = `<option value="">${all}</option>` + entries.map(([k, n]) => `<option value="${esc(k)}">${esc(label(k))} (${n})</option>`).join("");
}

function parseQuery(q) {
  const out = {tags: [], words: [], neg: [], phrases: []};
  const re = /(-?)"([^"]+)"|(\S+)/g; let m;
  while ((m = re.exec(q))) {
    if (m[2]) { (m[1] ? out.neg : out.phrases).push(fold(m[2])); continue; }
    let t = m[3];
    let neg = false;
    if (t.startsWith("-") && t.length > 1) { neg = true; t = t.slice(1); }
    if (t.startsWith("#") && t.length > 1) { out.tags.push({t: fold(t.slice(1)), neg}); continue; }
    (neg ? out.neg : out.words).push(fold(t));
  }
  return out;
}
const tagMatch = (r, t) => r.tags.some(x => x === t || x.startsWith(t));

function apply(keepShown) {
  const q = parseQuery($("#q").value);
  const f = {when: $("#f-when").value, from: $("#f-from").value, to: $("#f-to").value, city: $("#f-city").value, area: $("#f-area").value,
    std: $("#f-std").value, type: $("#f-type").value, fmt: $("#f-fmt").value, aud: $("#f-aud").value};
  view = ROWS.filter(r => {
    if (f.when === "up" && r.de < today) return false;
    if (f.when === "past" && r.de >= today) return false;
    if (f.from && r.de < f.from) return false;
    if (f.to && r.ds > f.to) return false;
    if (f.city && r.city !== f.city) return false;
    if (f.area && !r.areas.includes(f.area)) return false;
    if (f.std && r.std !== f.std) return false;
    if (f.type && r.type !== f.type) return false;
    if (f.fmt && r.fmt !== f.fmt) return false;
    if (f.aud && !r.aud.includes(f.aud)) return false;
    for (const {t, neg} of q.tags) if (tagMatch(r, t) === neg) return false;
    for (const w of q.words) if (!r._hay.includes(w)) return false;
    for (const w of q.phrases) if (!r._hay.includes(w)) return false;
    for (const w of q.neg) if (r._hay.includes(w)) return false;
    return true;
  });
  const k = sortKey;
  const val = r => k === "ds" ? r.ds + "|" + r.de : fold(r[k]);
  view.sort((a, b) => { const x = val(a), y = val(b); return (x < y ? -1 : x > y ? 1 : 0) * sortDir || a.n.localeCompare(b.n, "pl") || a.iLoc - b.iLoc; });
  document.querySelectorAll("th[data-sort]").forEach(th => th.dataset.dir = th.dataset.sort === k ? (sortDir < 0 ? "↓" : "↑") : "");
  shown = keepShown ? Math.max(shown, PAGE) : PAGE;
  const ev = new Set(view.map(r => r.id)).size;
  $("#count").innerHTML = `<b>${ev.toLocaleString("pl")}</b> wydarzeń` + (ev !== view.length ? ` · ${view.length.toLocaleString("pl")} terminów` : "");
  $("#clr").style.display = $("#q").value ? "block" : "none";
  const active = new Set(q.tags.filter(t => !t.neg).map(t => t.t));
  document.querySelectorAll(".chip").forEach(c => c.classList.toggle("on", active.has(c.dataset.tag)));
  window.__hl = [...q.words, ...q.phrases].filter(w => w.length > 1);
  render();
  writeHash();
}

function hl(s) {
  s = s || "";
  if (!window.__hl || !window.__hl.length) return esc(s);
  const f = fold(s); const marks = [];
  for (const w of window.__hl) { let i = 0; while ((i = f.indexOf(w, i)) !== -1) { marks.push([i, i + w.length]); i += w.length; } }
  if (!marks.length) return esc(s);
  marks.sort((a, b) => a[0] - b[0]);
  let out = "", p = 0;
  for (const [a, b] of marks) { if (a < p) continue; out += esc(s.slice(p, a)) + "<mark>" + esc(s.slice(a, b)) + "</mark>"; p = b; }
  return out + esc(s.slice(p));
}

function rowHTML(r) {
  const pf = progFile(r);
  const c = certHref(r);
  const orgs = [r.log.length ? `<b>Logistyczny:</b> ${hl(r.log.join(", "))}` : "", r.mer.length ? `<b>Merytoryczny:</b> ${hl(r.mer.join(", "))}` : ""].filter(Boolean).join("<br>");
  return `<tr data-key="${r.key}" class="${r.de < today ? "past" : ""}">
  <td class="c-date date">${fmtDate(r)}${r.nLoc > 1 ? `<small>termin ${r.iLoc} z ${r.nLoc}</small>` : ""}</td>
  <td class="c-name"><div class="name">${hl(r.n)}</div>${orgs ? `<div class="org">${orgs}</div>` : ""}
    <div class="tags">${r.areas.map(a => `<button class="tag${r.areasProg.includes(a) ? " w" : ""}" data-tag="${a}" title="${r.areasProg.includes(a) ? "rozpoznane w programie" : "rozpoznane w nazwie / organizatorze"}">#${a}</button>`).join("")}</div></td>
  <td class="c-city city"><b>${hl(r.city || (r.fmt === "online" ? "Online" : "—"))}</b>${r.near ? ` <span class="fmt">${esc(r.near)}</span>` : ""}<small>${hl(r.venue)}</small><span class="fmt">${esc(r.fmt)}</span></td>
  <td class="c-std"><span class="std ${r.std}" title="${esc(r.st)}">${STDL[r.std]}</span></td>
  <td class="c-acts"><div class="acts">
    ${c ? `<a class="btn sm pri" href="${esc(c)}" target="_blank" rel="noopener" title="Certyfikat INFARMY (PDF)">Cert. nr ${r.cert}</a>` : (r.cert ? `<span class="fmt">nr ${r.cert} (bez certyfikatu)</span>` : `<span class="fmt">brak certyfikatu</span>`)}
    ${pf ? `<a class="btn sm" href="${esc(pf.a || pf.u)}" target="_blank" rel="noopener">Program (${esc(pf.ext.toUpperCase())})</a>` : ""}
    ${r.url ? `<a class="btn sm" href="${esc(r.url)}" target="_blank" rel="noopener">Strona wydarzenia ↗</a>` : ""}
  </div></td></tr>`;
}

function render() {
  $("#rows").innerHTML = view.slice(0, shown).map(rowHTML).join("");
  $("#empty").hidden = view.length > 0;
  shown = Math.min(shown, Math.max(view.length, PAGE));
  $("#more").hidden = shown >= view.length;
  $("#more").textContent = `Pokaż kolejne (${Math.min(PAGE, view.length - shown)} z ${view.length - shown})`;
}

function detail(key) {
  const r = ROWS.find(x => x.key === key); if (!r) return;
  const sib = ROWS.filter(x => x.id === r.id);
  const li = a => a.length ? `<ul>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "—";
  const c = certHref(r);
  $("#dlgc").innerHTML = `<button class="x" aria-label="Zamknij" onclick="dlg.close()">×</button>
  <h2>${esc(r.n)}</h2><span class="std ${r.std}">${esc(r.st)}</span>
  <dl class="dl">
   <dt>Termin${sib.length > 1 ? "y" : ""}</dt><dd>${sib.length > 1 ? `<ul>${sib.map(s => `<li>${fmtDate(s)}: ${esc(s.city || s.cityRaw)}${s.venue ? ", " + esc(s.venue) : ""}</li>`).join("")}</ul>` : fmtDate(r)}</dd>
   ${sib.length > 1 ? "" : `<dt>Miasto</dt><dd>${esc(r.city || "—")} ${r.near ? esc(r.near) : ""} <span class="fmt">(w bazie: „${esc(r.cityRaw)}”)</span></dd><dt>Miejsce</dt><dd>${esc(r.venue || "—")}</dd>`}
   <dt>Forma</dt><dd>${esc(r.fmt)}</dd>
   <dt>Rodzaj</dt><dd>${esc(r.type)}</dd>
   <dt>Dla kogo</dt><dd>${esc(r.aud.join(", ") || "—")}</dd>
   <dt>Nr certyfikatu</dt><dd>${r.cert ?? "—"}</dd>
   <dt>Organizator logistyczny</dt><dd>${li(r.log)}</dd>
   <dt>Organizator merytoryczny</dt><dd>${li(r.mer)}</dd>
   <dt>Obszary terapeutyczne</dt><dd>${r.areas.map(a => esc(D.areas[a])).join(", ") || "—"}</dd>
   <dt>Liczba uczestników</dt><dd>${esc(r.part || "—")}</dd>
   <dt>Zasięg</dt><dd>${esc(r.range || "—")}${r.ed ? " · " + esc(r.ed) : ""}</dd>
   <dt>Zgłoszono / zatwierdzono</dt><dd>${esc(r.created || "—")} / ${esc(r.approved || "—")}</dd>
   <dt>Tagi</dt><dd>${r.tags.map(t => "#" + t).join(" ")}</dd>
  </dl>
  <div class="dacts">
   ${c ? `<a class="btn pri" href="${esc(c)}" target="_blank" rel="noopener">Certyfikat nr ${r.cert} (PDF)</a>` : ""}
   ${r.files.map(f => `<a class="btn" href="${esc(f.a || f.u)}" target="_blank" rel="noopener">${esc(f.l)} (${esc(f.ext.toUpperCase())})</a>`).join("")}
   ${r.url ? `<a class="btn" href="${esc(r.url)}" target="_blank" rel="noopener">Strona wydarzenia ↗</a>` : ""}
   <a class="btn" href="${esc(r.src)}" target="_blank" rel="noopener">Rekord w bazie INFARMY ↗</a>
  </div>
  <p class="note">${r.certArch || r.files.some(f => f.a) ? "Pliki oznaczone jako zarchiwizowane pochodzą z kopii w repozytorium. " : ""}Obszary terapeutyczne są przypisywane automatycznie (słownik słów kluczowych: nazwa i organizatorzy, a także treść programu, oznaczona na liście jaśniejszym tagiem).</p>`;
  dlg.showModal();
}

function csv() {
  const H = ["Data od", "Data do", "Nazwa", "Miasto", "Miejsce", "Forma", "Rodzaj", "Dla kogo", "Standard INFARMY", "Status", "Nr certyfikatu", "Certyfikat (PDF)",
    "Organizator logistyczny", "Organizator merytoryczny", "Program", "Strona wydarzenia", "Obszary", "Rekord INFARMA"];
  const q = v => `"${(v ?? "").toString().replace(/"/g, '""')}"`;
  const lines = [H.map(q).join(";")].concat(view.map(r => [r.ds, r.de, r.n, r.city, r.venue, r.fmt, r.type, r.aud.join(", "), STDL[r.std], r.st, r.cert,
    certHref(r), r.log.join(", "), r.mer.join(", "), (progFile(r) || {}).u, r.url, r.areas.map(a => D.areas[a]).join(", "), r.src].map(q).join(";")));
  const blob = new Blob(["﻿" + lines.join("\r\n")], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `infarma-wydarzenia-${today}.csv`; a.click();
}

const FIELDS = ["q", "when", "from", "to", "city", "area", "std", "type", "fmt", "aud"];
const el = k => k === "q" ? $("#q") : $("#f-" + k);
function writeHash() {
  const p = new URLSearchParams();
  for (const k of FIELDS) { const v = el(k).value; if (v && !(k === "when" && v === "up")) p.set(k, v); }
  if (sortKey !== "ds" || sortDir !== -1) p.set("sort", (sortDir < 0 ? "-" : "") + sortKey);
  history.replaceState(null, "", p.toString() ? "#" + p.toString() : location.pathname);
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  for (const k of FIELDS) if (p.has(k)) el(k).value = p.get(k);
  if (p.has("sort")) { const s = p.get("sort"); sortDir = s.startsWith("-") ? -1 : 1; sortKey = s.replace("-", ""); }
}

function toggleTag(t) {
  const qv = $("#q").value; const re = new RegExp(`(^|\\s)#${t}(?=\\s|$)`, "i");
  $("#q").value = re.test(qv) ? qv.replace(re, " ").replace(/\s+/g, " ").trim() : (qv.trim() + " #" + t).trim();
  apply();
}

let sIdx = -1;
function suggest() {
  const inp = $("#q"), v = inp.value, pos = inp.selectionStart;
  const m = /(^|\s)(-?#)([^\s#]*)$/.exec(v.slice(0, pos));
  const box = $("#sugg");
  if (!m) { box.style.display = "none"; return; }
  const pre = fold(m[3]);
  const list = TAGS.filter(([t]) => t.startsWith(pre) || (TAGLABEL[t] && fold(TAGLABEL[t]).includes(pre))).slice(0, 12);
  if (!list.length) { box.style.display = "none"; return; }
  sIdx = -1;
  box.innerHTML = list.map(([t, n]) => `<button type="button" data-t="${t}">#${t}${TAGLABEL[t] ? ` <small>${esc(TAGLABEL[t])}</small>` : ""}<small>${n}</small></button>`).join("");
  box.style.display = "block";
  box.querySelectorAll("button").forEach(b => b.onmousedown = e => { e.preventDefault(); pick(b.dataset.t); });
}
function pick(t) {
  const inp = $("#q"), pos = inp.selectionStart, v = inp.value;
  const before = v.slice(0, pos).replace(/(-?#)[^\s#]*$/, "$1" + t + " ");
  inp.value = before + v.slice(pos); $("#sugg").style.display = "none"; inp.focus(); apply();
}

function bind() {
  let t;
  $("#q").addEventListener("input", () => { suggest(); clearTimeout(t); t = setTimeout(apply, 150); });
  $("#q").addEventListener("keydown", e => {
    const items = [...document.querySelectorAll("#sugg button")];
    if ($("#sugg").style.display !== "block" || !items.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sIdx = (sIdx + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length; items.forEach((b, i) => b.classList.toggle("on", i === sIdx)); }
    else if ((e.key === "Enter" || e.key === "Tab") && sIdx >= 0) { e.preventDefault(); pick(items[sIdx].dataset.t); }
    else if (e.key === "Escape") $("#sugg").style.display = "none";
  });
  $("#q").addEventListener("blur", () => setTimeout(() => $("#sugg").style.display = "none", 150));
  $("#clr").onclick = () => { $("#q").value = ""; apply(); $("#q").focus(); };
  FIELDS.slice(1).forEach(k => el(k).addEventListener("change", () => apply()));
  $("#reset").onclick = () => { FIELDS.forEach(k => el(k).value = ""); $("#f-when").value = "up"; sortKey = "ds"; sortDir = -1; apply(); };
  $("#more").onclick = () => { shown += PAGE; render(); };
  $("#csv").onclick = csv;
  $("#share").onclick = async () => { try { await navigator.clipboard.writeText(location.href); $("#share").textContent = "Skopiowano ✓"; setTimeout(() => $("#share").textContent = "Kopiuj link do widoku", 1500); } catch { prompt("Link:", location.href); } };
  document.querySelectorAll("th[data-sort]").forEach(th => th.onclick = () => { const k = th.dataset.sort; sortDir = sortKey === k ? -sortDir : (k === "ds" ? -1 : 1); sortKey = k; apply(true); });
  $("#chips").onclick = e => { const b = e.target.closest(".chip"); if (b) toggleTag(b.dataset.tag); };
  $("#rows").onclick = e => {
    if (e.target.closest("a")) return;
    const tg = e.target.closest(".tag"); if (tg) { toggleTag(tg.dataset.tag); return; }
    const tr = e.target.closest("tr"); if (tr) detail(tr.dataset.key);
  };
  $("#dlg").addEventListener("click", e => { if (e.target.id === "dlg") dlg.close(); });
  $("#foot").innerHTML = `Źródło: <a href="${esc(D.meta.source)}" target="_blank" rel="noopener">certyfikacja.infarma.pl</a>. Narzędzie nieoficjalne; dane pobierane automatycznie codziennie. Certyfikaty i programy otwierają się ze strony INFARMY, a dla nowych wydarzeń także z archiwum kopii.`;
}
const dlg = $("#dlg");
init().catch(e => { $("#lead").textContent = "Nie udało się wczytać danych: " + e; });

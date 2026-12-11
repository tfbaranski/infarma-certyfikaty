/**
 * INFARMA – zapytania e-mailem, natychmiast (Cloudflare Worker + Resend Inbound).
 * Resend wysyła webhook `email.received` → Worker szuka w danych dashboardu → odpowiedź przez Resend API.
 * Zmienne Workera (Settings → Variables and Secrets):
 *   RESEND_API_KEY   (secret)  klucz API Resend
 *   WEBHOOK_SECRET   (secret)  „Signing secret” webhooka z Resend (whsec_…)
 *   MAIL_FROM        np. "Wyszukiwarka wydarzeń <szukaj@programylekowe.info.pl>"
 *   MAIL_ALLOWED     dozwoleni nadawcy, po przecinku, małymi literami; „@domena.pl” = cała domena (wtedy sprawdzany jest DMARC/SPF/DKIM)
 *   MAIL_TO          (opcjonalnie) adresy odbiorcze po przecinku; maile na inne adresy są pomijane
 * Instrukcja: mail/RESEND.md
 */
const CFG = {
  DANE: 'https://raw.githubusercontent.com/tfbaranski/infarma-certyfikaty/main/site/data.json',
  DASHBOARD: 'https://programylekowe.info.pl/certyfikaty/',
  MAX_WYNIKOW: 25,
  MAX_ZALACZNIKOW: 0,    // PDF-y w załączniku: wyłączone (decyzja 11.12.2026) – w mailu są linki
};

export default {
  async fetch(req, env, ctx) {
    if (req.method !== 'POST') return new Response('INFARMA mail bot: OK', {status: 200});
    const body = await req.text();
    if (!(await verify(req.headers, body, env.WEBHOOK_SECRET))) return new Response('bad signature', {status: 401});
    const ev = JSON.parse(body);
    if (ev.type !== 'email.received') return new Response('ignored');
    // odpowiadamy w tle, żeby Resend od razu dostał 200 (i nie ponawiał)
    ctx.waitUntil(handle(ev.data, env).catch(e => console.log('błąd', e && e.stack || e)));
    return new Response('ok');
  },
};

const addr = s => ((String(s || '').match(/<([^>]+)>/) || [, s])[1] || '').trim().toLowerCase();

async function handle(m, env) {
  const sender = addr(m.from);
  const allowed = (env.MAIL_ALLOWED || '').split(',').map(x => x.trim().toLowerCase()).filter(Boolean);
  const to = (m.to || []).map(addr);
  const dest = (env.MAIL_TO || '').split(',').map(x => x.trim().toLowerCase()).filter(Boolean);
  if (dest.length && !to.some(t => dest.includes(t))) return;
  const ok = a => a === sender || (a.startsWith('@') && sender.endsWith(a));
  if (allowed.length && !allowed.some(ok)) { console.log('pomijam nadawcę', sender); return; }
  if (allowed.some(a => a.startsWith('@') && sender.endsWith(a)) && !(await authOk(m.email_id, env))) {
    console.log('pomijam: nadawca nie przeszedł SPF/DKIM/DMARC', sender); return;
  }
  const q = String(m.subject || '').replace(/^\s*((re|fw|fwd|odp|pd)\s*:\s*)+/i, '').trim();
  const data = await fetch(CFG.DANE, {cf: {cacheTtl: 600, cacheEverything: true}}).then(r => r.json());
  const ans = await odpowiedz(q, data);
  const payload = {from: env.MAIL_FROM, to: [sender], subject: /^\s*re\s*:/i.test(m.subject || '') ? m.subject : 'Re: ' + (m.subject || 'INFARMA'), html: ans.html};
  if (ans.att.length) payload.attachments = ans.att;
  if (m.message_id) payload.headers = {'In-Reply-To': m.message_id, 'References': m.message_id};
  const r = await fetch('https://api.resend.com/emails', {method: 'POST',
    headers: {'Authorization': 'Bearer ' + env.RESEND_API_KEY, 'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
  console.log('odpowiedź do', sender, 'na', q, '→', r.status, r.ok ? '' : await r.text());
}

/* Dla nadawców dopuszczonych całą domeną: odrzuć maile, które nie przeszły uwierzytelnienia (podszywanie się).
   Czyta nagłówek Authentication-Results odebranego maila (Resend API). Gdy nie da się go odczytać, przepuszcza. */
async function authOk(id, env) {
  if (!id) return true;
  try {
    const r = await fetch('https://api.resend.com/emails/receiving/' + id, {headers: {'Authorization': 'Bearer ' + env.RESEND_API_KEY}});
    if (!r.ok) { console.log('authOk: brak dostępu do nagłówków', r.status); return true; }
    const j = await r.json();
    const h = j.headers || {};
    const ar = String(Array.isArray(h) ? h.filter(x => /authentication-results/i.test(x.name || '')).map(x => x.value).join(' ')
                                      : Object.entries(h).filter(([k]) => /authentication-results/i.test(k)).map(([, v]) => v).join(' ')).toLowerCase();
    if (!ar) return true;
    if (/dmarc=pass/.test(ar)) return true;
    if (/dmarc=fail/.test(ar)) return false;
    return /dkim=pass|spf=pass/.test(ar);
  } catch (e) { console.log('authOk błąd', e); return true; }
}

async function pdfAttachment(url, cert) {
  const r = await fetch(url);
  if (!r.ok) return null;
  const buf = new Uint8Array(await r.arrayBuffer());
  if (buf[0] !== 0x25 || buf[1] !== 0x50) return null;           // %P(DF)
  let bin = ''; for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
  return {filename: `INFARMA_Certyfikat_${cert}.pdf`, content: btoa(bin)};
}

/* Weryfikacja podpisu webhooka (Svix: svix-id, svix-timestamp, svix-signature). */
async function verify(h, body, secret) {
  if (!secret) return false;
  const id = h.get('svix-id'), ts = h.get('svix-timestamp'), sig = h.get('svix-signature');
  if (!id || !ts || !sig) return false;
  if (Math.abs(Date.now() / 1000 - Number(ts)) > 300) return false;
  const key = Uint8Array.from(atob(secret.replace(/^whsec_/, '')), c => c.charCodeAt(0));
  const k = await crypto.subtle.importKey('raw', key, {name: 'HMAC', hash: 'SHA-256'}, false, ['sign']);
  const mac = new Uint8Array(await crypto.subtle.sign('HMAC', k, new TextEncoder().encode(`${id}.${ts}.${body}`)));
  const expected = btoa(String.fromCharCode(...mac));
  return sig.split(' ').some(s => s.split(',')[1] === expected);
}

/* ---------- wyszukiwanie (ta sama logika co w dashboardzie) ---------- */
function fold(s) { return String(s == null ? '' : s).replace(/ł/g, 'l').replace(/Ł/g, 'L').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase(); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }

function szukaj(q, data) {
  const tags = [], words = [], neg = [];
  const re = /(-?)"([^"]+)"|(\S+)/g; let m;
  while ((m = re.exec(q))) {
    if (m[2]) { (m[1] ? neg : words).push(fold(m[2])); continue; }
    let t = m[3], n = false;
    if (t[0] === '-' && t.length > 1) { n = true; t = t.slice(1); }
    if (t[0] === '#' && t.length > 1) tags.push({t: fold(t.slice(1)), n});
    else (n ? neg : words).push(fold(t));
  }
  const byId = {};
  for (const r of data.rows) {
    const hay = fold([r.n, r.city, r.near, r.cityRaw, r.venue, r.type, r.fmt, r.aud.join(' '), r.st, r.cert, r.id, r.log.join(' '), r.mer.join(' '),
      r.areas.map(a => data.areas[a]).join(' '), r.url, r.tags.join(' '), r.dl].join(' | '));
    if (tags.some(({t, n}) => r.tags.some(x => x === t || x.indexOf(t) === 0) === n)) continue;
    if (words.some(w => hay.indexOf(w) === -1)) continue;
    if (neg.some(w => hay.indexOf(w) !== -1)) continue;
    (byId[r.id] = byId[r.id] || []).push(r);
  }
  const today = new Date().toISOString().slice(0, 10);
  // najpierw nadchodzące (od najbliższego), potem minione (od najnowszego)
  return Object.values(byId).sort((a, b) => {
    const ua = a[a.length - 1].de >= today, ub = b[b.length - 1].de >= today;
    if (ua !== ub) return ua ? -1 : 1;
    return ua ? a[0].ds.localeCompare(b[0].ds) : b[0].ds.localeCompare(a[0].ds);
  });
}

function rekordHtml(locs, data) {
  const r = locs[0];
  const pf = r.files.map(f => `<a href="${esc(f.a || f.u)}">${esc(f.l)} (${esc(f.ext.toUpperCase())})</a>`).join('<br>');
  const cert = r.certArch || r.certUrl;
  const row = (k, v) => v ? `<tr><td style="color:#6a655d;padding:3px 12px 3px 0;vertical-align:top;white-space:nowrap">${k}</td><td style="padding:3px 0">${v}</td></tr>` : '';
  const terminy = locs.map(l => `${esc(l.dl || l.ds)}: <b>${esc(l.city || l.cityRaw || 'online')}</b>${l.venue ? ', ' + esc(l.venue) : ''} (${esc(l.fmt)})`).join('<br>');
  return `<div style="border:1px solid #dcd8d0;border-radius:8px;padding:12px 14px;margin:0 0 12px">
  <div style="font-size:16px;font-weight:600;margin-bottom:6px">${esc(r.n)}</div>
  <table style="font-size:14px;border-collapse:collapse">
   ${row('Termin / miejsce', terminy)}
   ${row('Standard INFARMY', esc(r.st))}
   ${row('Nr certyfikatu', r.cert ? (cert ? `<a href="${esc(cert)}">${r.cert} (PDF)</a>` : String(r.cert)) : '—')}
   ${row('Org. logistyczny', esc(r.log.join(', ')) || '—')}
   ${row('Org. merytoryczny', esc(r.mer.join(', ')) || '—')}
   ${row('Rodzaj', esc(r.type))}
   ${row('Dla kogo', esc(r.aud.join(', ')))}
   ${row('Obszary', esc(r.areas.map(a => data.areas[a]).join(', ')))}
   ${row('Uczestnicy / zasięg', esc([r.part, r.range, r.ed].filter(String).join(' · ')))}
   ${row('Program', pf)}
   ${row('Strona wydarzenia', r.url ? `<a href="${esc(r.url)}">${esc(r.url)}</a>` : '')}
   ${row('Rekord INFARMA', `<a href="${esc(r.src)}">${esc(r.src)}</a>`)}
  </table></div>`;
}

async function odpowiedz(q, data) {
  const head = '<div style="font-family:Arial,sans-serif;color:#24221f;max-width:760px">';
  const pomoc = `<p>W temacie maila wpisz zapytanie, np.:</p><ul>
    <li><b>#kardiologia warszawa</b>: tag obszaru i słowo</li><li><b>Forum Polskiej Onkologii</b>: nazwa (lub jej fragment)</li>
    <li><b>11860</b>: numer certyfikatu</li><li><b>#onkologia #online -webinar</b>: kilka warunków, „-” wyklucza</li></ul>
    <p>Tagi obszarów: ${Object.keys(data.areas).map(k => '#' + k).join(', ')}.</p>`;
  if (!q || /^(pomoc|help|\?)$/i.test(q)) return {html: head + pomoc + '</div>', att: []};
  const res = szukaj(q, data);
  const link = CFG.DASHBOARD + '#' + 'when=all&q=' + encodeURIComponent(q);
  let html = head + `<p>Zapytanie: <b>${esc(q)}</b>. Znaleziono wydarzeń: <b>${res.length}</b>` +
    (res.length > CFG.MAX_WYNIKOW ? `, poniżej pierwsze ${CFG.MAX_WYNIKOW} (najpierw nadchodzące). <a href="${link}">Wszystkie w przeglądarce</a>.` : '.') + '</p>';
  if (!res.length) html += pomoc;
  html += res.slice(0, CFG.MAX_WYNIKOW).map(l => rekordHtml(l, data)).join('');
  html += `<p style="color:#6a655d;font-size:12px">Dane z certyfikacja.infarma.pl, stan na ${esc(data.meta.generated)}. <a href="${link}">Otwórz w przeglądarce</a>.</p></div>`;
  const att = [];
  if (res.length && res.length <= CFG.MAX_ZALACZNIKOW) {
    for (const l of res) {
      const c = l[0].certArch || l[0].certUrl;
      if (!c) continue;
      try { const a = await pdfAttachment(c, l[0].cert); if (a) att.push(a); } catch (e) {}
    }
  }
  return {html, att};
}


# Zapytania e-mailem przez Resend (odpowiedź w kilka sekund)

Piszesz na adres odbiorczy Resend (np. `szukaj@<id>.resend.app`), a w **temacie** wpisujesz zapytanie, tak jak w wyszukiwarce: `#kardiologia warszawa`, nazwę, numer certyfikatu albo `pomoc`. Odpowiedź z pełnymi rekordami przychodzi po kilku sekundach na adres, z którego pisałeś. Przy najwyżej 3 wynikach w załączniku są też PDF-y certyfikatów.

Jak to działa: Resend odbiera maila i od razu wysyła webhook `email.received` do Cloudflare Workera ([`worker.js`](worker.js)). Worker sprawdza podpis i nadawcę, szuka w danych dashboardu (`site/data.json`) i odpowiada przez Resend API. Cloudflare Workers jest darmowy (100 tys. wywołań dziennie) i nie usypia.

## Konfiguracja (ok. 10 minut)

**A. Resend**
1. **Domains → Add domain**: dodaj `programylekowe.info.pl` (albo subdomenę, np. `mail.programylekowe.info.pl`) i wpisz pokazane rekordy DNS u operatora domeny. Tylko z takiej domeny można wysyłać odpowiedzi do dowolnych adresów.
2. **Receiving**: skopiuj gotowy adres `…@<id>.resend.app`, który nie wymaga DNS. Możesz też ustawić MX dla subdomeny, np. `infarma.programylekowe.info.pl`.
3. **API Keys → Create**: klucz z uprawnieniem *Sending access* wystarczy.

**B. Cloudflare Worker** (darmowe konto na dash.cloudflare.com)
1. **Workers & Pages → Create → Worker**, nazwa np. `infarma-mail`, a potem *Deploy*.
2. **Edit code**: usuń przykładowy kod, wklej całą treść [`worker.js`](worker.js) i kliknij *Deploy*. Skopiuj adres Workera (`https://infarma-mail.<konto>.workers.dev`).
3. **Settings → Variables and Secrets**:
   * `RESEND_API_KEY` (typ *Secret*) = klucz z A3,
   * `MAIL_FROM` = np. `INFARMA <szukaj@programylekowe.info.pl>` (adres w domenie z A1),
   * `MAIL_ALLOWED` = Twoje adresy po przecinku, małymi literami,
   * `WEBHOOK_SECRET` (typ *Secret*) uzupełnisz po kroku C.

**C. Webhook w Resend**
1. **Webhooks → Add endpoint**: URL = adres Workera, zdarzenie `email.received`.
2. Skopiuj *Signing secret* (`whsec_…`) i wpisz go w Workerze jako `WEBHOOK_SECRET`.
3. Test: wyślij maila z tematem `pomoc` na adres z A2. Logi zobaczysz w Cloudflare (Worker → *Logs*) i w Resend (*Webhooks*).

## Zapas bez Workera

[`resend_bot.py`](resend_bot.py) + workflow `mail.yml` robią to samo, odpytując Resend co 5–15 minut z GitHub Actions. Włączasz je zmienną repozytorium `MAIL_POLLING=true` (oraz sekret `RESEND_API_KEY`, klucz *Full access*, i zmienne `MAIL_FROM`, `MAIL_TO`, `MAIL_ALLOWED`). Nie włączaj obu naraz, bo przyjdą dwie odpowiedzi.

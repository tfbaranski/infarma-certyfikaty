# Zapytania e-mailem przez Resend (odpowiedź w kilka sekund)

Piszesz na `szukaj@programylekowe.info.pl` (albo zapasowy `szukaj@uuelkeenue.resend.app`), a w **temacie** wpisujesz zapytanie, tak jak w wyszukiwarce: `#kardiologia warszawa`, nazwę, numer certyfikatu albo `pomoc`. Odpowiedź z pełnymi rekordami przychodzi po kilku sekundach na adres, z którego pisałeś. Certyfikaty i programy są w mailu jako linki (bez załączników).

Jak to działa: Resend odbiera maila i od razu wysyła webhook `email.received` do Cloudflare Workera ([`worker.js`](worker.js)). Worker sprawdza podpis i nadawcę, szuka w danych dashboardu (`site/data.json`) i odpowiada przez Resend API. Cloudflare Workers jest darmowy (100 tys. wywołań dziennie) i nie usypia.

## Konfiguracja (ok. 10 minut)

**A. Resend** (domena `programylekowe.info.pl` jest już zweryfikowana, więc nie trzeba dodawać domeny ani DNS do wysyłki)
1. **Receiving**: skopiuj gotowy adres `…@<id>.resend.app`, który nie wymaga DNS. Własny adres jest możliwy tylko na **subdomenie** (np. rekord MX dla `infarma.programylekowe.info.pl`). **Nie zmieniaj MX domeny głównej**, bo przestałaby działać obecna poczta.
2. **API Keys → Create**: utwórz **osobny klucz** dla Workera (np. „infarma-mail”), z uprawnieniem *Sending access*, najlepiej ograniczony do domeny `programylekowe.info.pl`. Nie używaj klucza od aktualizacji stron: osobny klucz możesz w razie czego wyłączyć bez wpływu na resztę.
3. Adres nadawcy (`MAIL_FROM`) może być dowolny w tej domenie, np. `Wyszukiwarka wydarzeń <szukaj@programylekowe.info.pl>`.

**B. Cloudflare Worker** (darmowe konto na dash.cloudflare.com)
1. **Workers & Pages → Create → Worker**, nazwa np. `infarma-mail`, a potem *Deploy*.
2. **Edit code**: usuń przykładowy kod, wklej całą treść [`worker.js`](worker.js) i kliknij *Deploy*. Skopiuj adres Workera (`https://infarma-mail.<konto>.workers.dev`).
3. **Settings → Variables and Secrets**:
   * `RESEND_API_KEY` (typ *Secret*) = klucz z A2,
   * `MAIL_FROM` = np. `Wyszukiwarka wydarzeń <szukaj@programylekowe.info.pl>` (dowolny adres w domenie programylekowe.info.pl),
   * `MAIL_ALLOWED` = Twoje adresy po przecinku, małymi literami; wpis `@medisonpharma.com` dopuszcza całą domenę (wtedy mail musi przejść DMARC/SPF/DKIM),
   * `WEBHOOK_SECRET` (typ *Secret*) uzupełnisz po kroku C.

**C. Webhook w Resend**
1. **Webhooks → Add endpoint**: URL = adres Workera, zdarzenie `email.received`.
2. Skopiuj *Signing secret* (`whsec_…`) i wpisz go w Workerze jako `WEBHOOK_SECRET`.
3. Test: wyślij maila z tematem `pomoc` na adres z A1. Logi zobaczysz w Cloudflare (Worker → *Logs*) i w Resend (*Webhooks*).

## Zapas bez Workera

[`resend_bot.py`](resend_bot.py) + workflow `mail.yml` robią to samo, odpytując Resend co 5–15 minut z GitHub Actions. Włączasz je zmienną repozytorium `MAIL_POLLING=true` (oraz sekret `RESEND_API_KEY`, klucz *Full access*, i zmienne `MAIL_FROM`, `MAIL_TO`, `MAIL_ALLOWED`). Nie włączaj obu naraz, bo przyjdą dwie odpowiedzi.

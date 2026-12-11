# Zapytania e-mailem przez Resend

Piszesz na adres odbiorczy Resend (np. `szukaj@<id>.resend.app` albo `szukaj@infarma.programylekowe.info.pl`). W **temacie** wpisujesz zapytanie, tak jak w wyszukiwarce. Po ok. 5–15 minutach odpowiedź przychodzi z adresu `MAIL_FROM` na adres, z którego pisałeś.

Jak to działa: workflow `.github/workflows/mail.yml` co 5 minut pobiera nowe maile (`GET /emails/receiving`), szuka w `site/data.json` i odsyła wynik przez `POST /emails`. Nie ma serwera ani Google, a za uruchomienia nic się nie płaci (repozytorium jest publiczne).

## Konfiguracja

1. **Resend → Domains → Add domain**: dodaj np. `programylekowe.info.pl` (albo subdomenę `mail.programylekowe.info.pl`). Rekordy DNS (DKIM, SPF/MX dla `send.`) wpisz u operatora domeny. Bez tego Resend wyśle odpowiedź tylko na adres właściciela konta.
2. **Odbieranie (Resend → Receiving)**:
   * najprościej: użyj gotowego adresu `…@<id>.resend.app` (bez DNS),
   * albo własny: rekord MX dla np. `infarma.programylekowe.info.pl`, zgodnie z instrukcją Resend. Nie ustawiaj MX dla samej domeny głównej, jeśli przychodzi na nią inna poczta.
3. **Resend → API Keys**: utwórz klucz z uprawnieniem *Full access* (potrzebny do odczytu odebranych maili).
4. **GitHub → repozytorium → Settings → Secrets and variables → Actions**:
   * *Secrets*: `RESEND_API_KEY` = klucz z kroku 3,
   * *Variables*: `MAIL_FROM` = np. `INFARMA <szukaj@programylekowe.info.pl>`, `MAIL_TO` = adres odbiorczy z kroku 2, `MAIL_ALLOWED` = dozwoleni nadawcy po przecinku (małymi literami).
5. Test: Actions → „Zapytania e-mailem (Resend)” → *Run workflow*, a potem mail z tematem `pomoc`.

Dopóki zmienna `MAIL_FROM` jest pusta, workflow nic nie robi.

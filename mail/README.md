# Zapytania e-mailem (Google Apps Script)

Piszesz maila na swój alias, np. `twojlogin+infarma@gmail.com`, a w **temacie** wpisujesz zapytanie (tak jak w wyszukiwarce: `#kardiologia warszawa`, nazwa wydarzenia, numer certyfikatu albo `pomoc`). W ciągu ok. 5 minut dostajesz odpowiedź z pełnymi rekordami. Gdy wyników jest najwyżej 3, w załączniku są też PDF-y certyfikatów.

Działa na Twoim Gmailu, za darmo, bez serwera. Alias `+infarma` nie wymaga zakładania konta, bo Gmail dostarcza go do Twojej skrzynki.

## Instalacja (ok. 3 minuty)

1. Wejdź na https://script.google.com i kliknij **Nowy projekt**. Nazwij go „INFARMA mail”.
2. Usuń zawartość pliku `Code.gs`, wklej treść [`Code.gs`](Code.gs) z tego katalogu i zapisz.
3. W bloku `CFG` na górze ustaw:
   * `ADRES`: alias, na który będziesz pisać (np. `twojlogin+infarma@gmail.com`),
   * `DOZWOLENI`: adresy, z których wolno pytać (np. prywatny i służbowy), **małymi literami**.
4. Z listy funkcji u góry wybierz **zainstaluj** i kliknij **Uruchom**. Google poprosi o zgodę na dostęp do Gmaila i do połączeń zewnętrznych: zaakceptuj (to Twój własny skrypt).
5. Gotowe. Wyślij próbnego maila z tematem `pomoc` na alias.

Wskazówki:
* Mail wysłany z tego samego konta na własny alias też działa, ale trafia od razu do „Wysłanych”, a nie jako nieprzeczytany. Najwygodniej pisać ze służbowego adresu dopisanego do `DOZWOLENI`.
* Na maile od adresów spoza listy skrypt nie odpowiada (tylko oznacza je jako przeczytane).
* Funkcja `test` pokazuje w Dzienniku przykładową odpowiedź bez wysyłania maila.
* Dane bierze z `site/data.json` w tym repozytorium, więc są zawsze tak aktualne jak dashboard.

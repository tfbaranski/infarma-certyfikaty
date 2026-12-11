# Przeglądarka bazy certyfikatów INFARMA

Nieoficjalne narzędzie do przeglądania [bazy wydarzeń certyfikowanych przez INFARMĘ](https://certyfikacja.infarma.pl/baza-wydarzen/#!/list).
Obejmuje wydarzenia **od 1 stycznia 2026 r.** i nowsze. Dane odświeżają się codziennie.

Na żywo: `https://programylekowe.info.pl/certyfikaty/` (strona ukryta: bez kafelka na stronie głównej, `noindex`).

## Co jest w środku

| Ścieżka | Co robi |
|---|---|
| `scraper/fetch.py` | Pobiera listę (API `connector.php?action=getlist`, po 20 rekordów) i pełne rekordy (`action=view`) do `data/raw/<id>.json`, a tekst programu (PDF/DOCX/XLSX) do `data/text/<id>.txt`, który służy do tagowania. Odświeża nowe rekordy, zmienione i te z ostatnich 45 dni. |
| `scraper/tags.py` | Słownik obszarów terapeutycznych (wyrażenia regularne). **Edytuj tutaj**, a potem uruchom `build.py`. |
| `scraper/build.py` | Normalizuje dane (miasto oddzielone od miejsca, forma: stacjonarne/hybrydowe/online, standard tak/nie/brak, organizator logistyczny = `organiser_1-2`, merytoryczny = `organiser_3-5`) i zapisuje `site/data.json` (jeden wiersz na termin/lokalizację). |
| `scraper/archive.py` | Wydarzenia zaczynające się od 10.12.2026: kopiuje certyfikat PDF i programy do GitHub Releases (`archiwum-RRRR-MM`), a stan zapisuje w `data/archive.json`. Starsze wydarzenia mają tylko linki do źródła. |
| `site/` | Dashboard (statyczny HTML + JS), wczytuje `data.json`. |
| `.github/workflows/update.yml` | Codziennie ok. 4:15: pobranie, archiwum, budowa danych, commit. |
| `mail/` | Zapytania e-mailem (temat = zapytanie, odpowiedź = pełne rekordy): przez Resend + Cloudflare Worker, w kilka sekund (`RESEND.md`, `worker.js`; zapas: `resend_bot.py` + `mail.yml`) albo alternatywnie Google Apps Script (`README.md`, `Code.gs`). |

## Wyszukiwarka

* `#tag` filtruje po tagu (obszar terapeutyczny, forma, rodzaj, odbiorcy, miasto, standard), np. `#kardiologia`, `#online`, `#krakow`, `#nie-spelnia`. Prefiks też działa: `#kardio`.
* Zwykłe słowa szukają we wszystkich polach rekordu (bez względu na wielkość liter i polskie znaki). `"fraza"` szuka dokładnie, `-słowo` wyklucza.
* Filtry: okres, daty, miasto, obszar, standard, rodzaj, forma, odbiorcy. Widok można udostępnić linkiem, a wynik wyeksportować do CSV.

## Lokalnie

```bash
pip install -r scraper/requirements.txt   # + poppler-utils (pdftotext)
python scraper/fetch.py && python scraper/build.py
cd site && python -m http.server
```

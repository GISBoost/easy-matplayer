# Wersja przeglądarkowa: plan (W1, decyzja właściciela 2026-10-26)

Cel: użytkownik wchodzi na stronę, wybiera scenariusz z listy i od razu ogląda nagranie symulacji w przeglądarce, bez instalacji. Ten sam kod klienta co aplikacja desktopowa.

## Decyzje właściciela (2026-10-26)

| Pytanie | Decyzja |
|---|---|
| Priorytet | Przeglądarka na **komputerze**. Telefon i optymalizacja pod telefon są poza zakresem. |
| Kod | **Wspólny**: `viz_player/shell.html`, `engine.js`, `vendor/` i eksport v2 służą obu wersjom. Wersja webowa to ten sam klient bez mostu Pythona (`window.pywebview`). |
| Hosting | **GitHub Pages** (workflow w tym repo, adres `gisboost.github.io/easy-matplayer/`). |
| Wejście z hubu | Karta „symulacja ruchu” w repo `mapy-analizy` (`C:\Users\Michal\Desktop\easy\mapy-analizy`), prowadzi na stronę z listą scenariuszy. Tamto repo ma własne zasady, nie dziedziczy ograniczeń tego. |
| Zakres pierwszej wersji | Scenariusz demo Kutno 25%. Bez panelu zaznaczenia z harmonogramem osoby (osobny, większy krok). |

## Podstawa (zmierzone 2026-10-26)

Statyczny katalog strony zbudowany z demo Kutno 25%: 73 MB (13,6 MB po gzip), 138 plików, porcje czasu do 1,5 MB doczytywane w trakcie odtwarzania. Otwarty zwykłym serwerem plików w przeglądarce: mapa, drogi, panel i 277–280 aut o 06:00, bez błędów rysowania. Python był potrzebny tylko do zbudowania katalogu.

## Układ strony

```
index.html                 lista scenariuszy (z scenarios.json)
player/index.html          klient (shell.html), player/engine.js, player/vendor/
s/<id>/boot.<lang>.json    metadane scenariusza (pl, en)
s/<id>/*.bin               linki i łamane drogi
s/<id>/data/               eksport v2 (manifest, persons, tracks, porcje, budynki)
scenarios.json             lista: id, nazwa, opis, licencja, rozmiar
```

Adres odtwarzacza: `player/?run=<id>`. Bez `?run` klient działa jak w aplikacji (pliki obok strony).

## Różnice web / desktop (jedna baza kodu, warstwa hosta `host` w `shell.html`: flagi `can*` i `host.api()`)

- Ukryte w web: „otwórz run”, plik OSM i własne obrazy z plikiem świata. **Własne WMS / WMTS / XYZ są w web od 2026-11-02** (decyzja właściciela zastąpiła zakaz z 2026-10-26): `viz_player/ogc_web.js`, te same metody `ogc_*` co `Api`, lista w `localStorage`, kafelki prosto z serwera usługi (protokół `ogc://`), tylko EPSG:3857 i 4326, bez przeliczania innych układów (etap 2: proj4js). Historyczne przeszkody: (1) CORS — aplikacja pobiera kafelki i GetCapabilities przez Pythona, a przeglądarka może tylko z serwerów wysyłających `Access-Control-Allow-Origin`, czego nie da się obejść bez pośredniczącego serwera (strona jest statyczna); (2) usługi w innym układzie niż EPSG:3857 (np. 2180) Python przelicza przez pyproj + Pillow, w przeglądarce trzeba by proj4js i canvas; (3) strona na https nie pobierze usługi tylko na http; (4) obrazy z plikiem świata wymagają wyboru pliku i przeliczenia układu. Usługi w EPSG:3857 z CORS (np. WMTS GUGiK, XYZ) dałyby się dodać bez Pythona, bo MapLibre bierze szablon URL kafelka wprost.
- Ekran ładowania (`#loading`) jest tylko w web: tytuł scenariusza, niebieski pasek z liczby pobranych plików i krótkie zdania etapu (sieć, budynki, pojazdy, mapa), które co 2,4 s schodzą w dół i wchodzą od dołu. W aplikacji dane są lokalne i nakładki nie ma (2026-11-02, wygląd paska 2026-11-03).
- Język: przełącznik działa po stronie klienta (`boot.en.json` / `boot.pl.json`, wybór z `localStorage` albo języka przeglądarki).
- Zaznaczone auto: panel z tym, co zna klient (id, klasa, prędkość, typ drogi). Harmonogram osoby (oś czasu) wymaga danych czynności w eksporcie, więc to krok W3.
- Podkład: OpenStreetMap (krycie 60%) i ortofotomapa GUGiK (WMTS od 2026-10-31), z włącznikiem i suwakiem krycia.

## Kroki

- [x] W1. Klient wspólny: tryb web w `shell.html` (prefiks `?run=`, brak mostu, ukryte kontrolki, język po stronie klienta). Testy: istniejące 115 nadal zielone, nowy test trybu web.
- [x] W2. `scripts/web_build.py`: z runów buduje `web/` (strona, scenariusze, `scenarios.json`), bez okna. Test na demo Kutno, otwarcie w przeglądarce z serwera statycznego.
- [ ] W3. (osobno, nie teraz) Panel zaznaczenia w JS: eksport czynności osób i oś czasu.
- [x] W4. (napisany, nie uruchomiony na GitHubie) Workflow `web_pages.yml` (GitHub Pages): ręczny start, pobiera zip demo z wydania, buduje `web/`, publikuje. **Włączenie Pages w ustawieniach repo i push robi właściciel.**
- [x] W5. Karta w `mapy-analizy` (index, README, i18n) z linkiem na `gisboost.github.io/easy-matplayer/`.
- [x] W6. (2026-12-02) Berlin v6.4 1% i Kelheim v3.0 10% w `web/scenarios.json`. `web_pages.yml` pobiera gotowe wyniki z SVN TU Berlin (bez liczenia MATSim), przepakowuje `.xml.gz` do `.zst` i bierze wycinek OSM z Geofabrik (`<run>/osm.pbf`, budynki). Pole `bounds` ustawia widok startowy, bo sieci obejmują kolej dalekobieżną w całych Niemczech. Rozmiary: Berlin 369 MB, Kelheim 249 MB, razem z Kutnem ok. 690 MB (limit Pages 1 GB).

## Ograniczenia i ryzyka

- Do publicznego hostingu tylko dane z prawem redystrybucji (demo Kutno: CC BY / ODbL, po potwierdzeniu właściciela, patrz `LICENSE-DATA.md`). Wiedeń (CC BY-NC) nie trafia na stronę. **Kelheim (CC BY-NC 4.0) jest na stronie z decyzji właściciela z 2026-12-02** (strona jest niekomercyjna, licencja i autor przy karcie). Berlin: CC BY 4.0.
- Pages nie gwarantuje kompresji plików `.bin`. Rozmiar to 73 MB na scenariusz (limit witryny 1 GB), a pobierany jest tylko oglądany fragment. Do zmierzenia po pierwszym wdrożeniu.
- WebGL2 jest wymagany (komunikat jak w aplikacji). Wydajność mierzona tylko na GPU właściciela.
- Pozycje aut są syntetyczne (id osób nie są danymi osobowymi), do potwierdzenia przez właściciela przed publikacją.

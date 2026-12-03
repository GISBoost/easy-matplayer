# Wizualizer easy-matanimation: postęp przebudowy (D26)

Plan i uzasadnienie: `docs/research/wizualizer_architektura_research.md` (sekcja „Aktualizacja 2026-10-22” jest nadrzędna). Gałąź `claude/viz-fundamenty-e093b2`, commity `wizualizer: <co>`, po jednym na krok, bez merge i pushu. Krok jest odhaczony dopiero po uruchomionym teście i dowodzie (liczby, testy, zrzut).

## Liczby bazowe (Kutno 100%, pomiar z badania, 2026-10-22)

| | wartość |
|---|---|
| silnik klatek w Pythonie, szczyt 6–9 (2807 pojazdów) | mediana 13,8 ms, p95 19,3 ms |
| most pywebview, 48 KB JSON | 3,3 ms |
| indeks w RAM | 316 MB |
| klatka w JSON | 108 KB |
| deck.gl 9.4, 200 tys. punktów + 164 tys. budynków 3D, RTX 4070 | limit monitora (~170 FPS) |

Cel: 30 FPS na Kutnie 100%. Łódź tylko 10%. Test tylko na GPU właściciela (RTX 4070). Run referencyjny dla regresji: `output/g5r7b_25pct_s4711` (szczyt klatki 798 o 57 539 s, okno 6–9: 728 o 28 704 s, 24 304 tras, 3 399 518 węzłów).

## Checklista

- [x] 1. Pomiar bazowy (raport badawczy).
- [x] 2. Strona okna po lokalnym HTTP, bez `_push_curves` i limitu strony (commit `3f3a684`).
- [x] 3. Eksport v2: porcje czasowe, `person_id`, tryb, `manifest.json`, origin z bbox sieci. Szczegóły niżej.
- [x] 4. Klient (JS) liczy klatkę, stan tylko po stronie klienta, Python poza pętlą klatek.
- [x] 5. Leaflet → MapLibre 6 + deck.gl, kamera pitch/bearing, komunikat przy braku WebGL2.
- [x] 6. Budynki z preprocessingu (wysokość: tag > levels × 3 m > H0 wg klasy, ±15% z hasha, `h_source`).
- [ ] 7. Nowe tryby, PT, atrybuty osób.
- [ ] 8. (decyzja o wygaszeniu `g6_bake.py` zapisana w D26 2026-10-22; reszta:) test na iGPU (odłożony), przeglądarka opcjonalnie.
- [x] P1. Poprawki okna (plan `wizualizer_plan.md`, zlecenie 2026-10-22): mnożnik ze strzałkami co 1.
- [x] P2. Kolor dróg wg `type` (checkbox, legenda).
- [x] P3. Kolor auta: prędkość / klasa (przełącznik, legenda).
- [x] P4. Znacznik grot + półkole (`IconLayer`), skalowany z zoomem w granicach 0,25–3.
- [x] P5. Własny raster, WMS, otwieranie runu przez wybór folderu (P5a, P5b, P5c niżej).
- [x] P5a. Przycisk „otwórz run…” (wybór folderu, błąd zostawia bieżący run, sukces przeładowuje stronę).
- [x] P5b. Podkłady WMS / WMTS jak w QGIS: „dodaj WMS / WMTS…”, nazwa + adres, lista warstw z GetCapabilities, układ dopasowany automatycznie.
- [x] P5c. Własny raster: kafelki XYZ, obraz z georeferencją (GeoTIFF, plik świata) i obraz bez niej (układanie ręczne albo wpisany zakres).
- [x] W1. Wersja przeglądarkowa na GitHub Pages (`wizualizer_web.md`), wdrożenie z workflow `web_pages.yml`.
- [x] T1. Układ na telefon: mapa, pływający odtwarzacz, arkusz ustawień (2026-10-31), poprawki po teście na telefonie (2026-10-31, niżej).
- [ ] T2. Wydajność na telefonie przy modelach 3D i budynkach (plan w sekcji „Roadmapa”).

Wcześniej zrobione (fundamenty, D24): origin z sieci, `person_id` i klasyfikator, bezstanowa klatka, podział kodu, testy pytest. Patrz PROGRESS 2026-10-22.

## Aplikacja z pulpitu i release (D27, plan: `wizualizer_aplikacja.md`)

- [x] A1. Ścieżki: zasoby do odczytu osobno od danych do zapisu (`paths.py`, `%LOCALAPPDATA%\easy-matanimation`).
- [x] A2. Zachowanie po dwukliku: A2a nazwa, wersja, log do pliku, komunikaty błędów; A2b wybór runu bez argumentu i pełny pasek postępu; A2c własny plik OSM.
- [x] A3. Pierwsza paczka PyInstaller onedir, smoke zbudowanego exe z okrojonym PATH.
- [ ] A4. Test na czystym komputerze / Windows Sandbox.
- [x] A5. Zip z małym runem demo (59 MB, do potwierdzenia przez właściciela: wybór runu i licencje, patrz log A5).
- [x] A6. Licencje, README użytkownika, workflow release (bez pusha), próba w czystym klonie (log A6 niżej; workflow nie był uruchomiony na GitHubie).
- [ ] A7. Przeniesienie do nowego repo (po sygnale właściciela).

## Dziennik kroków

(uzupełniany przy każdym kroku: co, liczby, dowód)

### Krok 3: eksport v2 (2026-10-22)

- `pipeline/viz_export.py`: porcje 15 min, `person_id` i klasa w `tracks.bin`, tryb (dziś tylko `car`), `manifest.json` z wersją, origin z bbox sieci (z `meta.json` indeksu). Cache z kluczem źródła. `Player.write_site` buduje `data/` obok strony, `boot.json` ma pole `data`.
- Liczby: R7b 25% 3 399 518 → 3 460 575 węzłów w porcjach (+1,8%), 130 porcji, 69,7 MB, 1,4 s; Kutno 100% (kopia w katalogu tymczasowym, `output/` oryginalny nietknięty) 13 733 294 → 13 974 338 węzłów, 131 porcji, 281 MB, 4,0 s (indeks 80 s jak wcześniej). Pierwsza wersja (pełne przejazdy w porcji) dawała 2,5× nadmiar (171 MB), dlatego porcja trzyma tylko węzły przedziału i graniczne.
- Dowód: `uv run --group viz pytest viz_player/tests` 45 passed, w tym `test_export.py` (pozycja z porcji = pozycja z `viz_engine.frame` do 1e-7°, nadmiar ≤ 2 węzły na przejazd w porcji, tabele, unieważnianie cache). Klient jeszcze nie czyta porcji (krok 4), więc zachowanie okna bez zmian.

### Krok 4: klient liczy klatkę (2026-10-22)

- `viz_player/engine.js` (bez DOM, działa też pod node): ładowanie porcji, `frame`, łamane OSM, `trail`, `lookup`, `linkNow`. `shell.html` trzyma cały stan, rysuje z `engine.frame`, klika po stronie klienta. Python zostaje tylko jako `describe` (panel, oś czynności, kotwica śledzenia), wołany rzadko (zmiana zaznaczenia, co 250 ms). `Api` ma jedną metodę.
- Liczby (Kutno 100%, szczyt 6–9, 2834 aut): klatka w JS pod node mediana **0,21 ms**, p95 0,39 ms (baza: Python 13,8 ms + most 3,3 ms = ok. 17 ms). Kutno 25%: 717 aut, 0,035 ms. Pętla klatek nie woła Pythona wcale.
- Zgodność: R7b w prawdziwym oknie: 728 aut w oknie 6–9, 452 bez klasy `tlo` (jak przed zmianą), klatka klienta = klatka Pythona (te same przejazdy; pozycja mediana 5 mm, p90 16 cm, max 0,87 m na linku 6 km, nieliniowość lon/lat vs EPSG:2180).
- Dowód: `pytest` 47 passed (w tym `test_client.py` pod node: z łamaną i bez, ślad, `lookup`), `--smoke` na R7b OK (klik w auto, chip, oś, Esc), `accept_r7b` R7b OK.
- Otwarte: RAM Pythona (indeks 316 MB dla 100%) zostaje, bo `describe` czyta czynności z indeksu; wyniesienie tego do eksportu jest kandydatem na krok 7.

### Krok 5: MapLibre 6 + deck.gl (2026-10-22)

- Leaflet usunięty. `vendor/`: MapLibre GL JS 6.0.0 (BSD-3-Clause), deck.gl 9.4.0 (MIT), pobrane z rejestru npm (`npm pack`), licencje obok. Tło mapy to styl z samą warstwą `background` (opcjonalnie raster CARTO z kluczem), drogi/auta/ślad to warstwy deck.gl, kamera pitch/bearing z MapLibre (kontrolka w lewym górnym rogu, prawy przycisk). Brak WebGL2: komunikat zamiast białego ekranu (sprawdzone na stronie z wymuszonym brakiem `webgl2`).
- Liczby (prawdziwe okno WebView2, RTX 4070, pętla klatek przy 1× odtwarzaniu): Kutno 25% (674 aut) 169,8 FPS, Kutno 100% (2746 aut, bez łamanych) 169,8 FPS, czyli limit monitora; cel 30 FPS spełniony z zapasem. Wcześniej (Leaflet + Python) klatka ok. 17 ms bez rysowania.
- Dowód: `--smoke` w prawdziwym oknie na R7b OK (728 aut w oknie 6–9, 452 bez `tlo`, klatka klienta = klatka Pythona, klik w auto, chip, oś, Esc), pytest 47 passed, widok z pochyleniem 55° i obrotem 30° sprawdzony zrzutem w panelu przeglądarki (drogi i auta zgodne z kamerą).
- Odstępstwa i otwarte: (1) `interleaved: true` nie działa z tą parą wersji (wyjątek w deck.gl), nakładka jest osobną kanwą; dla budynków 3D (krok 6) oznacza to brak sortowania w głębi z autami, do sprawdzenia przy kroku 6 (inna wersja MapLibre 5 albo deck.gl, albo budynki jako deck `SolidPolygonLayer` w tej samej kanwie). (2) Serwer pywebview daje `.mjs` jako `text/plain`; obejście w `window.py`. (3) Biblioteki dodają do repo ok. 3,2 MB.
- Poprawka po drodze: adresy danych eksportu mają `?v=<klucz>` (stary cache WebView2 oddawał porcję sprzed zmiany układu).

### Krok 6: budynki 3D (2026-10-22)

- `pipeline/viz_buildings.py` + `config/viz_buildings.toml` (H0 wg klasy, piętra × 3 m, ±15% z hasha id, flaga źródła tag/piętra/założenie; wartości to ZAŁOŻENIA robocze do potwierdzenia). Statyczna warstwa `SolidPolygonLayer`, przycisk „3D” (pochylenie 55° + budynki), opis z liczbami i „© OpenStreetMap contributors”.
- Liczby R7b (obwiednia sieci, czyli powiat z buforem): 83 617 budynków, z tagu 326, z pięter 52 480, założenie 30 811, mediana 3,3 m, 4,5 MB, skan PBF 36 s jednorazowo (potem cache). Budowa danych warstwy w JS 53 ms, koszt `render()` po stronie CPU z 3D mediana 0,4 ms.
- Dowód: pytest 52 passed (w tym budynki z małego PBF utworzonego w teście: kolejność tag/piętra/klasa, hash, cache, obwiednia), `--smoke` w prawdziwym oknie: 83 617 budynków, pochylenie >50° po włączeniu i <5° po wyłączeniu, zrzut w panelu przeglądarki pokazuje bryły.
- **Nie zmierzone:** FPS z włączonym 3D w prawdziwym oknie (próby pomiaru zawiesił błąd skryptu pomiarowego, nie aplikacja). Do zrobienia osobno.
- Ograniczenia: tylko zamknięte linie (bez relacji multipolygon), obrys zewnętrzny, bez dachów.

### Poprawki po teście właściciela (2026-10-22)

- Stutter przy „3D”: warstwa budynków jest tworzona od pierwszej klatki jako ukryta (`visible: threeD`), więc triangulacja 83 tys. wielokątów nie blokuje kliknięcia. Zgłoszone przez właściciela po teście na R7b; nowych funkcji (kształt pojazdu itd.) jeszcze nie ruszamy.
- Budynki nie pojawiały się w worktree bez `data/raw`: PBF jest szukany też w głównym repo.

### P1: mnożnik ze strzałkami (2026-10-22)

- `shell.html`: ◀ / bieżący mnożnik / ▶ między pauzą a presetami, skok 1, zakres 1–300, strzałka na granicy nic nie zmienia. Preset świeci tylko, gdy jest równy mnożnikowi (po `10×` → `9×` nie świeci żaden). Klawisze ←/→ dalej ±60 s.
- Dowód: smoke w prawdziwym oknie sprawdza sekwencję `1×, ◀ → 1×, ▶ → 2×, 10× i ◀ → 9×`, zero podświetlonych presetów; 52 testy; smoke OK n=728, budynki 83 617.

### P2: kolor dróg wg `type` (2026-10-22)

- Checkbox „kolor dróg OSM” w panelu (domyślnie wyłączony = dawna szara paleta). Tabela kolorów z planu, `*_link` bierze kolor klasy głównej, grubości bez zmian. Legenda (lewy dolny róg, pod rampą prędkości) pokazuje tylko typy z `types` otwartego runu, „inna” gdy jest typ spoza tabeli. Kolor to akcesor `PathLayer` z `updateTriggers`, dane się nie przebudowują.
- Dowód: smoke przełącza checkbox: legenda widoczna, ≥3 wiersze, brak błędu rysowania, po wyłączeniu legenda znika; 52 testy; smoke OK 728 aut. Wygląd ocenia człowiek.

### P3: kolor auta, prędkość / klasa (2026-10-22)

- Przycisk „kolor auta” w panelu przełącza rampę prędkości na kolor klasy (`CLASS_COLOR`: r `#5aa2ff`, c `#3dbe7a`, o `#e0c15a`, t `#a89880`, h `#e15a4a`, inne `#e7e9ee`). W trybie klasy rampa chowa się, a legenda klas (klasy z chipami) staje w tym samym miejscu. Liczba km/h w panelu bez zmian.
- Dowód: smoke przełącza tryb, sprawdza legendę (liczba wierszy = liczba chipów), a bufor kolorów pierwszego auta równy kolorowi jego klasy, i wraca do prędkości; 52 testy; smoke OK 728 aut.

### P4: znacznik grot + półkole (2026-10-22)

- Auto to `IconLayer` z atlasem trzech ikon (wypełnienie, obrys 1 px `#121418`, kontur zaznaczenia `#7eb6ff` 1,5 px). Podstawa 16 px, półkole z tyłu o promieniu 8, grot 32 px przed środkiem podstawy; ciężkie ×22/16. Punkt pojazdu w środku podstawy. Kółko i kreska kierunku usunięte, tolerancja kliku 8 px bez zmian.
- Skalowanie z zoomem: mnożnik `2^(0,5·(zoom−15))`, granice 0,25–3 (`MARKER` w `shell.html`, jedno miejsce do strojenia). Przy zoomie 15 znacznik ma rozmiar z planu; bardzo duże przybliżenie daje 3×, widok całej gminy 0,25×.
- Dowód: smoke (skala 1 przy zoomie 15, granice, rośnie z zoomem, brak błędu rysowania), 52 testy, zrzut `smoke.png` pokazuje znaczniki w widoku całej gminy. Czeka na ocenę wzrokową na kilku zoomach i sprawdzenie kierunku grota względem jazdy (obrót jak dotychczasowa kreska).

### Poprawki po teście właściciela, runda 2 (2026-10-22)

- **Kolor auta „klasa” nie działał:** klucze klas w manifeście to `resident`, `commuter`, `outbound`, `tlo`, `ciezkie`, a tabela `CLASS_COLOR` miała litery `r c o t h`, więc wszystko wpadało w kolor „inne” (biały). Smoke tego nie łapał, bo porównywał bufor z tym samym białym zapasowym kolorem. Tabela ma teraz klucze z manifestu, a smoke wymaga, żeby każda klasa z chipem miała własny kolor i żeby kolor pierwszego auta był kolorem jego klasy, nie zapasowym.
- **Grot krótszy o 15%:** `MARKER.tip` = 1,7 podstawy (było 2), czyli 27 px przy podstawie 16.
- **Grubość dróg w trybie „kolor dróg OSM”:** autostrada 4 px, główna 3, drugorzędna 2,5, trzeciorzędna 2, osiedlowa i bez klasy 1,5, strefa zamieszkania 1,25, zawrotka 0,75, inna 1 (wyłączony checkbox zostawia dawne grubości). Wybrana droga ma o 2 px grubszą nakładkę.
- **Modele 3D pojazdów (checkbox):** bryły z kodu w metrach (osobówka 4,5 × 1,8 m z kabiną, ciężarówka 10 × 2,5 m z kabiną), `SimpleMeshLayer`, kolor jak ikony (prędkość albo klasa). Ikony chowają się od zoomu 16, modele są zawsze. Przy widoku całej gminy modele są mniejsze niż piksel, więc to widać po przybliżeniu (najlepiej z przyciskiem „3D”). Lekcja: binarne atrybuty `getOrientation` i `getTransformMatrix` w `SimpleMeshLayer` deck.gl 9.4 są ignorowane, działają akcesory obiektowe; orientacja `[0, kurs, 0]` (kurs w stopniach, przeciwnie do ruchu wskazówek od wschodu).
- Dowód: smoke w prawdziwym oknie z dwoma zrzutami przy zoomie 18,5 tego samego auta (`smoke_zoom.png` z modelem, `smoke_icon.png` z ikoną): model leży wzdłuż drogi, grot wskazuje kierunek jazdy; 52 testy.
- **Modele za małe (runda 3):** bryła w prawdziwych metrach miała kilka pikseli. Teraz długość modelu na ekranie = długość znacznika (`MODEL_PX` 35 px × mnożnik zoomu znacznika, ciężarówka ×22/16), nigdy mniejsza niż prawdziwy rozmiar; ikony chowają się od zoomu 17 (`MODEL_ICON_ZOOM`), więc model jest przesadzony 2–8×, żeby był czytelny. Smoke sprawdza skalę ≈3 przy zoomie 18,5. Uwaga: zrzut smoke łapie okno po tytule, więc przy otwartej aplikacji właściciela łapie jego okno. Wygląd ocenia właściciel po restarcie aplikacji.
- **Model samochodu Quaternius (runda 4):** za zgodą właściciela pobrany „LowPoly Car pack” (OpenGameArt, 911 KB, CC0). Do repo trafiły `BasicCar.obj`, `CarTexture.png`, `CREDITS.md` i wynik `car_mesh.json` (188 KB, 5604 wierzchołków) w `viz_player/vendor/quaternius/`; `pipeline/viz_models.py` robi konwersję (oś przodu `FRONT_SIGN`, długość 4,5 m, role kolorów z tekstury-palety). Okno ładuje go zamiast bryły osobówki, nadwozie dostaje kolor pojazdu (mnożenie z kolorem modelu działa), reszta ciemna; panel podpisuje „Modele aut: Quaternius (CC0)”. Paczka nie ma ciężarówki, zostaje bryła z kodu. Dowód: zrzut `smoke_zoom.png` z własnego okna smoke (tytuł „easy-matviz smoke”, żeby zrzut nie łapał okna właściciela): auto leży wzdłuż drogi, pół z kabiną z tyłu; test `test_models.py`; 53 testy.
- **Grot pod modelem (runda 5):** przy włączonych modelach ikony (grot) nie są rysowane wcale (wcześniej do zoomu 17 grot jechał pod modelem); `MODEL_ICON_ZOOM` usunięty. Zaznaczenie przy modelach to okrąg wokół modelu zamiast konturu grota. Smoke sprawdza listę warstw: z modelami są `car-models` i brak `cars`/`car-outline`, po wyłączeniu odwrotnie.
- **Auta jechały tyłem (runda 6):** `FRONT_SIGN` w `viz_models.py` ma być `+1` (przód modelu w +z OBJ; moje pierwsze założenie z reflektorów było odwrotne). Zmiana samej stałej nic nie daje, trzeba uruchomić `uv run python pipeline/viz_models.py`, bo okno czyta gotowy `car_mesh.json`. Ciężarówki (bryła z kodu) jechały dobrze.

### Pomiar wydajności (2026-10-22)

- `viz_player/bench.py` (`uv run --group viz python -m viz_player.bench output/<run>`): prawdziwe okno WebView2, RTX 4070, odtwarzanie 1× w szczycie 6–9, po 6 s na wariant (po 2 s rozgrzewki). Mierzy odstępy `requestAnimationFrame` i czas `render()` po stronie CPU. Okno pomiarowe musi być widoczne i niezasłonięte.
- Kutno 100% (`gha_100pct_10it/kutno-r7b-100pct-10it`, 2833 auta, łamane włączone), widok gminy i zbliżenie z zoomem 16,5, ikony / modele 3D, bez i z budynkami 3D (83 617, pochylenie 55°): **wszystkie osiem wariantów 169,5–169,8 FPS** (limit monitora), odstęp klatek p95 6,0 ms, `render()` mediana 0,8–1,0 ms, p95 1,1–2,0 ms. Cel 30 FPS spełniony z zapasem, także dla modeli jako obiektów z akcesorami.
- Ograniczenie: FPS jest przycięty do odświeżania monitora, więc to, ile zapasu jest ponad 170, mówi tylko czas CPU (≈1 ms). GPU zintegrowane (krok 8) nadal nie sprawdzone.
- Po drodze: pomiar wieszał się, bo `evaluate_js` zwracał obiekt mapy (`map.jumpTo(...)`), którego most nie umie zserializować; wyrażenia sterujące kończyć `; 0`. Pierwsze podejście zmarnowało też przebudowa indeksu 100% (80 s) przy pierwszym otwarciu.

### Pomiar bez GPU, render programowy (2026-10-22)

- Komputer właściciela: Ryzen 5 5600X, brak zintegrowanej grafiki, jedyny GPU to RTX 4070. Render na CPU wymusza `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--disable-gpu --enable-unsafe-swiftshader"`; okno raportuje renderer „SwiftShader (Vulkan, CPU)”. To nie jest to samo co prawdziwe iGPU: SwiftShader jest zwykle o rząd wielkości wolniejszy, więc wynik to dolna granica.
- Kutno 100%, 2843 auta, 8 wariantów jak wyżej (6 s na wariant, ~1 klatka na rozgrzewkę): ikony płasko **2,1 FPS** (gmina) i **2,5 FPS** (zoom 16,5); budynki 3D **0,26–0,31 FPS**; modele 3D płasko 0,29 (gmina) i 0,64 (zoom); modele + 3D 0,2 FPS. Czas `render()` po stronie CPU bez zmian (≈1,5–2,3 ms), czyli cały koszt to rasteryzacja w SwiftShader.
- Wniosek: bez GPU 100% jest nieużywalne (cel 30 FPS niespełniony ponad 10×), a 3D i modele dodatkowo go zabijają. Prawdziwe iGPU (krok 8) trzeba sprawdzić na innym komputerze. Opcje na później: tryb „lekki” (bez budynków i modeli, rzadsze klatki, mniej aut), jeśli ktoś ma otwierać to bez GPU.

### P5a: otwórz run (2026-10-22)

- Przycisk „otwórz run…” nad polem id. `Api.pick_run` woła `create_file_dialog(FOLDER)` (start w `output/`), anulowanie nic nie zmienia. `Api.open_path` otwiera run w świeżym `Player`: brak katalogu albo `output_events.xml.zst` / `output_network.xml.zst` daje zdanie pod przyciskiem i bieżący run zostaje; sukces buduje indeks, łamane, eksport i budynki, zapisuje `output/viz_player_state.json` i strona się przeładowuje. Na czas otwierania panel pisze „Run się otwiera…” (nowy indeks 100% to ok. 80 s).
- Okno uruchamiane z konsoli ładuje teraz stronę ze stałego katalogu `output/viz_player_site/`, bo przeładowanie wymaga tego samego adresu, a run się zmienia. Smoke i `--check` dalej piszą do `<run>/viz/site`.
- Dowód: smoke w prawdziwym oknie: zły katalog daje błąd i `boot.run` bez zmiany, potem przełączenie na `g5r6_25pct_s4711` (nowa strona, mapa i rysunek wstają), powrót do R7b; 53 testy. **Nie sprawdzone automatem:** sam systemowy dialog wyboru folderu (klika go człowiek).

### P5b: podkłady WMS / WMTS (2026-10-22)

- Użytkownik: panel „Podkłady WMS / WMTS” → „dodaj WMS / WMTS…” → nazwa i adres → „połącz” (GetCapabilities, typ rozpoznany sam) → lista warstw (z adnotacją o układzie, warstwy nie do narysowania szare z powodem) → „dodaj warstwę”. Każda dodana usługa ma checkbox, suwak przezroczystości i ×. Lista jest globalna (`output/viz_player_services.json`), przeżywa zmianę runu i restart; podkłady leżą pod autami i drogami.
- Kod: `viz_player/ogc.py` (stdlib + pyproj + Pillow, bez nowych zależności), `Api.ogc_*` w `window.py`, dialog i protokół MapLibre `ogc://<id>/{z}/{x}/{y}` w `shell.html`. **Kafelki pobiera Python**, nie przeglądarka (CORS), i oddaje je przez most; do usługi wysyłany jest tylko adres wpisany przez użytkownika, bez kluczy.
- Układ współrzędnych dopasowuje się sam, w kolejności: EPSG:3857 i aliasy (900913, 102100…) wprost z `BBOX` kafelka; stopnie (CRS:84 / EPSG:4326, z poprawną kolejnością osi dla 1.3.0); każdy inny układ rzutowany (np. EPSG:2180) przez pyproj: pobierany jest obraz w tym układzie i przepróbowany na siatkę kafelka. Kolejność osi bbox dla WMS 1.3.0 z definicji układu (EPSG:2180 ma północ pierwszą). WMTS: zestaw kafelków w EPSG:3857, 256 px, poziomy dopasowane po mianowniku skali (identyfikatory macierzy dowolne), tryb KVP i REST.
- Dowód: 9 testów `test_ogc.py` (opis WMS i WMTS, dziedziczenie CRS, wybór układu, bbox, oś, odrzucenie nie-obrazu, przepróbowanie 2180) i smoke w prawdziwym oknie z lokalną atrapą WMS: dialog, połączenie, wybór warstwy, 28 kafelków z poprawnym `CRS`/`LAYERS`/`BBOX`, ukrycie warstwy, przetrwanie przeładowania strony (zmiana runu), usunięcie. Prawdziwe publiczne usługi GUGiK (ortofotomapa WMS i WMTS, dane publiczne, bez klucza): kafelek 3857 vs ten sam kafelek przeliczony z 2180 korelacja 0,96 (średnia różnica 3,9/255), z 4326 korelacja 0,99; zrzut z okna: ortofoto leży zgodnie z siecią drogową (rondo w Kutnie na swoim miejscu).
- Uwagi: publiczne usługi bywają chwilowo niedostępne (zrywane połączenie, losowe 404), więc `_fetch` próbuje 3 razy. Kafelek, który mimo to zawiedzie, zostaje pusty (MapLibre nie ponawia). Pasek na dole nadal pisze „Podkład wyłączony.” (to dawny podkład CARTO, osobna sprawa). Własny raster (P5c) czeka.

### P5c: własny raster (2026-10-22)

- **XYZ:** ten sam dialog „dodaj WMS / WMTS / XYZ…”; adres z `{z}` i `{x}` jest rozpoznany jako szablon kafelków (`{y}`, `{-y}` dla TMS, `{s}` = serwer a). Kafelki idą przez Pythona jak WMS.
- **Obraz z georeferencją:** „dodaj obraz…” (wybór pliku png/jpg/tif/webp). Georeferencja z GeoTIFF (tagi ModelPixelScale/Tiepoint/Transformation, układ z GeoKeys) albo z pliku świata obok (.wld, .pgw, .jgw, .tfw…), układ z `.prj`. Plik świata bez układu: okno pyta o kod EPSG z podpowiedzią policzoną z liczb (stopnie → 4326, zakres Polski → 2180, inaczej 3857).
- **Obraz bez georeferencji** (szkic, skan, zrzut): trafia na środek bieżącego widoku (60% szerokości, proporcje obrazu) w trybie ręcznego układania. Uchwyt środka przesuwa, uchwyt rogu skaluje i obraca wokół przeciwległego rogu (podobieństwo, proporcje zostają, czyli to samo co georeferencja po dwóch punktach). Suwak przezroczystości w panelu pozwala trafić w sieć dróg leżącą pod spodem; „gotowe” kończy układanie, „ustaw” przy obrazie wraca do niego. Alternatywa: „wpisz zakres…” (W, E, S, N w wybranym układzie, domyślnie 4326, przecinek dziesiętny przyjmowany).
- Obraz jest kopiowany do `output/viz_player_rasters/` (poza gitem), zmniejszany do 4096 px po dłuższym boku (limit tekstury słabszych GPU), PNG gdy ma przezroczystość, inaczej JPEG 92. Narożniki (lon/lat) trzymane w `output/viz_player_services.json` razem z podkładami WMS; MapLibre rysuje je źródłem `image` (dowolny czworokąt, więc obrót i skos działają). Usunięcie obrazu kasuje plik.
- Dowód: 12 nowych testów (`test_rasters.py`: plik świata z przesunięciem o pół piksela, .prj → EPSG, GeoTIFF zapisany Pillowem z tagami, brak georeferencji, zakres, ułożenie na środku, zmniejszanie i alfa; XYZ w `test_ogc.py`) i smoke w prawdziwym oknie: obraz bez georeferencji wstaje w trybie ręcznym z 5 uchwytami, przeciągnięcie środka o (120, 40) px przesuwa obraz o tyle, przeciągnięcie rogu skaluje z zachowaniem proporcji i stałym lewym-górnym rogiem, ułożenie zapisuje się w liście usług, wpisany zakres daje dokładne narożniki, plik świata bez układu pyta o EPSG (podpowiedź 2180) i ląduje w Polsce, po zmianie runu (przeładowanie strony) wszystkie trzy podkłady wracają, usunięcie czyści listę i pliki. Zrzut okna: szkic na tle sieci dróg z uchwytami i paskiem podpowiedzi.
- Ograniczenia: bez GeoTIFF-ów ze zwartym kodowaniem, którego Pillow nie czyta (wtedy komunikat „Nie da się wczytać”), bez PixelIsPoint (przesunięcie o pół piksela zaniedbane), obraz w układzie rzutowanym jest rysowany jako czworokąt z czterech narożników (przy dużych zasięgach krzywizny nie ma); edycja rogami działa najlepiej bez pochylenia widoku (pitch 0). Dwa punkty z podglądem obok siebie (pełna georeferencja punktami kontrolnymi jak w QGIS, z trzecim punktem dającym skos) to ewentualny następny krok.

### Przycisk „cały obszar sieci” (2026-10-22)

- Nowy przycisk (cztery narożniki) w lewym górnym rogu pod kompasem (`FitControl` w `shell.html`): `fitBounds` na obwiednię sieci z `boot.bounds`, margines 20 px, animacja 0,6 s; obrót i pochylenie zostają. Dla zgubionego użytkownika.
- Dowód: smoke skacze na zoom 17,5 w róg sieci, klika przycisk i czeka, aż widok obejmie całą obwiednię (zoom < 14); zrzut okna pokazuje przycisk w kontrolkach; 72 testy.

### A1: ścieżki (2026-10-22)

- `viz_player/paths.py`: `locate(frozen, env, meipass, here)` daje `RES` (zasoby do odczytu), `DATA` (zapisy) i `RUNS` (od czego zaczyna się wybór runu). Repo: `RES` = katalog repo, `DATA` = `output/` (bez zmiany dla właściciela). Paczka: `RES` = katalog rozpakowania, `DATA` = `%LOCALAPPDATA%\easy-matanimation`. `EASY_MATPLAYER_DATA` nadpisuje `DATA`.
- Przeniesione na `DATA`: stan (`viz_player_state.json`), usługi WMS i obrazy, profil WebView2, katalog strony, klucz podkładu (`DATA/viz_basemap.local.toml` ma pierwszeństwo przed `config/`). Zapamiętany run względny jest rozwiązywany względem `RES`, nie katalogu roboczego.
- Dowód: 77 testów (5 nowych w `test_paths.py`: tryb repo, tryb zamrożony, nadpisanie zmienną, run względny i bezwzględny, klucz podkładu). Smoke z `EASY_MATPLAYER_DATA` w pustym katalogu tymczasowym przeszedł (`smoke OK n=728`, budynki 3D 83617), a po nim w tym katalogu są tylko `viz_player_state.json` i `viz_player_webview`, czyli zapisy poszły tam, a nie do `output/`.
- Odkryte przy okazji (do M2, M3, M5): (1) budynki 3D i łamane drogi czytają `data/raw/osm/lodzkie-*.osm.pbf` (132 MB, poza gitem, przez `osmium`), a `viz_buildings.build` bez PBF zwraca `None`, nawet gdy cache jest; paczka tego pliku nie ma. (2) `viz_buildings`, `viz_export` i `viz_index` liczą skrót z własnego pliku `.py` (`Path(__file__).read_bytes()`), a w zamrożonej paczce tego pliku nie ma; musi wyjść w smoke exe (M3). (3) `viz_buildings.CONFIG` (`config/viz_buildings.toml`) w paczce wymaga `datas` w `.spec`. Pytanie do właściciela o źródło OSM w aplikacji: `wizualizer_aplikacja.md`.

### A1b: budynki i łamane drogi bez pliku OSM (2026-10-22)

- Decyzja właściciela: domyślnie **A** (sieć z `network` runu, proste odcinki, bez OSM), opcjonalnie **B** (użytkownik wskazuje własny `.osm.pbf` z geometrią dróg i budynków). Bez C (pobieranie z Overpass). Przycisk „wskaż plik OSM” wchodzi w M2.
- Poprawka w `pipeline/viz_buildings.py`: `build` bez PBF zwraca zapisane budynki (`cached`), jeśli leżą w katalogu wyjściowym dla tej samej obwiedni i tego samego origin oraz mają komplet plików. Inna sieć albo niekompletne pliki dają `None` (nie podstawiamy cudzych budynków). Łamane drogi już wcześniej brały cache bez PBF (`curves.read_cache`).
- Dopasowanie dróg przy zmienionych id: łamana jest brana tylko, gdy droga o tym `origid` istnieje w PBF, ma węzły `from` i `to` linku (id węzłów MATSim to id węzłów OSM), końce łamanej leżą blisko cięciwy (`END_M`), długość łuku zgadza się z długością linku (`LEN_M`) i łamana odbiega od cięciwy (`DEV_M`). Inaczej link zostaje cięciwą. Zmienione id dróg w innym PBF dają więc mniej łamanych, nigdy złą geometrię. Brakuje jeszcze komunikatu „plik nie pokrywa sieci / dopasowano X z Y linków” (M2).
- Dowód: 78 testów (nowy test: budynki bez PBF z tą samą obwiednią wracają, inna obwiednia, inny origin i brak pliku dają `None`); prawdziwy run `g5r7b_25pct_s4711` z podmienionym `find_pbf` na `None`: łamane 4705 z 10383 z cache, budynki 83 617 z zapisanych plików.
- Ryzyko do M5: cache łamanych jest odrzucany, gdy `output_network.xml.zst` ma nowszy mtime niż `curves.npz`; zip demo musi zachować czasy plików (sprawdzić po rozpakowaniu, w razie czego zmienić regułę na rozmiar sieci).

### A2a: nazwa, wersja, log i komunikaty błędów (2026-10-22)

- Nazwa **easy-matanimation** w tytule okna, nagłówku panelu (z wersją `v0.1.0` z `viz_player/__init__.py`), `user_agent`, zrzutach i smoke; `--version` drukuje nazwę i wersję.
- `viz_player/startup.py`: `setup_logging` (bez konsoli albo w paczce `stdout` i `stderr` idą do `DATA/easy-matanimation.log`, rotacja po 2 MB; w repo z konsolą bez zmian), `show_error` (okno systemowe, zawsze też do dziennika), `crash` (ślad do dziennika, krótki komunikat; brak WebView2 dostaje link do instalatora Microsoftu). `main` opakowuje start w `crash`.
- Dowód: 84 testy (6 nowych w `test_startup.py`); `pythonw -m viz_player --version` uruchomiony przez `Start-Process` (prawdziwie bez konsoli) zapisał nagłówek i wersję do dziennika w `EASY_MATPLAYER_DATA`; smoke w oknie sprawdza teraz `document.title` i wersję w panelu (`smoke OK`). Zrzut okna przy tym uruchomieniu złapał przeglądarkę zasłaniającą ekran, więc dowodem jest odczyt z DOM, nie obraz.
- Nie sprawdzone: komunikat o braku WebView2 na maszynie bez tego składnika (test jednostkowy tylko z atrapą wyjątku; prawdziwa próba w A4).

### A2b: start bez runu i pełny pasek postępu (2026-10-22)

- **Start bez argumentu i bez zapamiętanego runu** (dwuklik): okno wyboru folderu (`tkinter`, bez nowych zależności), anulowanie kończy po cichu. Zapamiętany run, którego folder zniknął albo który nie ma eventów lub sieci, nie kończy programu: komunikat błędu i ponowny wybór folderu. Run podany w wierszu poleceń z błędem kończy się komunikatem i kodem 1.
- **Pełny pasek postępu.** `viz_index.run(run, progress)` zgłasza etap i ułamek: pliki (0–1%), czytanie zdarzeń (1–64%, ułamek z pozycji w skompresowanym pliku), zapis indeksu (64–66%), sprawdzanie indeksu (66–97%, drugi odczyt), opis (97–100%); wagi z czasów prawdziwego runu 100% (50 s, 28 s). `Player.open` i `Player.write_site` dokładają łamane drogi, eksport i budynki; skan OSM (dziesiątki sekund, bez ułamka) pokazuje pasek bez wartości. Okno startowe (`startup.with_progress`) pokazuje się dopiero po 0,6 s, więc otwarcie z cache nie miga. Zamknięcie okna w trakcie kończy aplikację (niedokończony indeks nie ma `meta.json`, więc następnym razem powstaje od nowa). W panelu „otwórz run…” `Api.progress()` jest odpytywane co 300 ms, a `<progress id="runbar">` pokazuje etap i procent.
- Dowód: 93 testy (nowe: etapy i pozycja w pliku w `test_index`, `Api.open_path` z odpytywaniem postępu w wątku, `with_progress` z prawdziwym oknem Tk, błąd z wątku, `scaled`, trzy scenariusze `serve` bez runu / z błędnym runem); prawdziwa budowa od zera runu 100% (97 210 pojazdów, indeks 80,3 s, całość z łamanymi i budynkami 127 s, bez błędu) z oknem postępu: zrzuty „Czytam zdarzenia ruchu 11%”, „… 33%”, „Sprawdzam indeks 47%”.
- Nie sprawdzone: sam systemowy dialog wyboru folderu (otwiera się, ale nie klikam w nim automatycznie), pasek w panelu okna na dużym runie (w smoke i teście Api sprawdzone tylko logicznie).

### A2c: własny plik OSM i komunikaty o pokryciu (2026-10-22)

- Panel: linia „OSM: …” (nazwa pliku, „dane zapisane przy runie” albo „brak (proste odcinki, bez budynków)”) i przyciski „plik OSM…” (wybór `.osm.pbf`, nagłówek sprawdzany od razu, zły plik daje komunikat) oraz „zapomnij plik”. Wybór zapamiętany w `DATA/viz_player_osm.json` (ścieżka, plik nie jest kopiowany). Po wyborze bieżący run otwiera się od nowa z paskiem postępu (wspólne `runBusy` w `shell.html`); błąd przywraca poprzedni wybór.
- `viz_buildings.USER_PBF` ma pierwszeństwo w `find_pbf` przed szukaniem w `data/raw/osm`. Cache łamanych (`curves.npz`) zapamiętuje tożsamość pliku OSM (nazwa, rozmiar, czas zapisu) i liczby `found`/`wanted`: inny plik unieważnia cache, brak pliku (demo) używa cache tak, jak jest. Zmiana: cache sprzed A2c nie ma tożsamości pliku, więc przy obecnym PBF raz się przelicza (Kutno 7 s).
- Komunikaty: „łamane: 4705 z 10383, …; w pliku OSM 3705 z 3705 dróg sieci”; plik bez dróg tej sieci: „plik OSM nie pokrywa tej sieci (0 z N dróg); cięciwy”; plik bez budynków w obszarze: „w pliku OSM nie ma budynków w obszarze sieci”. Bez pliku i bez cache: „brak pliku OSM (wskaż plik .osm.pbf w panelu)”.
- „Zapomnij plik” zostawia dane już zapisane przy runie (nie kasuje cache) i panel to mówi; pełne wyczyszczenie to usunięcie folderu `viz/` runu.
- Dowód: 96 testów (nowe: `curves.load` z atrapą skanu: komunikat o braku pokrycia, liczenie znalezionych dróg, cache związany z plikiem, demo bez pliku; `Api.osm_use`: wskazanie, zły plik, zapomnienie; sprawdzanie nagłówka PBF na prawdziwym pliku, śmieciach, braku pliku i złym rozszerzeniu). Smoke w oknie (112 s): linia OSM w panelu, wskazanie malutkiego PBF bez dróg i budynków tej sieci → przeładowanie ze zdaniem o braku pokrycia, „zapomnij plik” wraca do stanu bez wyboru; z prawdziwym PBF Kutna: „w pliku OSM 3705 z 3705 dróg sieci”.
- Nie sprawdzone: systemowy dialog wyboru pliku (jak folderu, otwiera się, nie klikam w nim automatycznie); duży PBF z innego województwa niż sieć.

### A2 zamknięte (2026-10-22)

Wszystkie trzy części (A2a, A2b, A2c) przeszły: 96 testów i smoke w prawdziwym oknie.

### A3: pierwsza paczka PyInstaller (2026-10-22)

- Pliki: `viz_player/easy-matanimation.spec` (onedir, `console=False`, ikona, wersja w metadanych exe, `pathex` na `pipeline/`, dane: `shell.html`, `engine.js`, `vendor/`, `config/viz_buildings.toml`, `LICENSE`, źródła `pipeline/viz_*.py`, malutki plik OSM do smoke), `viz_player/requirements.txt` i `requirements-build.txt` (szczupły zestaw, wersje przypięte; bez geopandas, pandas, scipy, matplotlib), `scripts/viz_build.bat` (jedno źródło prawdy budowania: venv w `build_viz/venv` przez `uv`, PyInstaller, kontrola, zip), `viz_player/icon.ico` (tymczasowa ikona, generator `scripts/viz_make_icon.py`), `scripts/viz_make_selftest_pbf.py`. `build_viz/` w `.gitignore`.
- Poprawki pod paczkę: `viz_buildings`, `viz_export`, `viz_index` liczą skrót własnego pliku przez `Path(__file__).with_suffix(".py")` (w paczce `__file__` to nieistniejący `.pyc`, `.py` leżą obok jako dane); `viz_buildings.ROOT` w paczce to katalog rozpakowania i bez szukania PBF w `data/raw`. Zmiana tych plików unieważnia skróty, więc indeksy runów przeliczają się raz (25%: ok. 20 s).
- Wynik: folder 116 MB, zip 43,8 MB (chart_lab: 108 MB), budowa ok. 41 s, `easy-matanimation.exe --version` zapisuje wersję do dziennika; metadane exe (opis, wersja, licencja) widoczne we właściwościach pliku.
- **Dowód (smoke zbudowanego exe, PATH okrojony do `System32` i `Windows`, bez Pythona i `uv`, dane w pustym katalogu, katalog roboczy poza repo): `smoke OK`, kod wyjścia 0, 22 s (z gotowym indeksem).** W exe pierwszy raz zbudował od zera indeks dwóch runów 25% (24 304 i 29 660 pojazdów, wyniki jak w trybie deweloperskim), wczytał budynki, WMS (atrapa), obrazy, przełączył run, odczytał malutki PBF (jeden budynek: „budynki 1”, „plik OSM nie pokrywa tej sieci”) i wrócił po „zapomnij plik”.
- Błędy znalezione przez ten test (naprawione): (1) błąd składni w `window.py` po mojej zmianie: PyInstaller zgłosił tylko ostrzeżenie „invalid module” i zbudował paczkę bez okna (użytkownik zobaczył „No module named viz_player.window”); `viz_build.bat` kończy się teraz błędem przy „invalid module” i sprawdza, że zbudowany exe startuje i zapisuje wersję (test negatywny z celowym błędem składni: kod 1); (2) po przeładowaniu strony (zmiana pliku OSM, otwarcie runu) `fetch("boot.json")` mógł wziąć starą kopię z pamięci podręcznej, bo serwer okna nie wysyła `Cache-Control`; w trybie deweloperskim maskował to czas, w exe (szybciej) wyszło; `fetch(..., {cache: "no-store"})` dla `boot.json` i tablic linków.
- Dodatkowo: pyosmium w exe czyta PBF (test wyżej); pisanie PBF w exe (`SimpleWriter`) kończy się `UnicodeDecodeError`, ale aplikacja tego nie używa (tylko generator pliku testowego, uruchamiany w trybie deweloperskim).
- Uwaga: smoke z malutkim PBF zostawia w folderze `viz/site/data` runu budynki z tego pliku (1 budynek). Przy następnym otwarciu z prawdziwym PBF (klucz inny) budynki przeliczają się same.
- Nie sprawdzone: uruchomienie na innym komputerze / w Windows Sandbox (A4), brak WebView2 (A4), podpis i SmartScreen, rozmiar po instalacji na czystym profilu.

### Audyt M1–M3 (2026-10-23)

- Zakres: przegląd różnic od `9ee1614` (paths, startup, window/player/curves/viz_index/viz_buildings, spec, `viz_build.bat`) i uruchomienie zbudowanego exe ścieżką, której smoke nie obejmuje (`serve`: start z argumentem, bez argumentu, z zapamiętanym runem).
- Sprawdzone w exe (PATH okrojony, pusty katalog danych): start z runem 25% buduje indeks z oknem postępu i otwiera okno główne; start bez argumentu pokazuje wybór folderu; zapamiętany run z uszkodzonymi plikami pokazuje komunikat (`ZstdError`) zamiast zamknięcia programu.
- Błędy naprawione: (1) zapamiętany run z uszkodzonym plikiem (wyjątek inny niż `EngineFailed`, albo błąd skanu PBF) kończył start awarią, a przy każdym następnym starcie to samo, bez drogi do wyboru innego runu: `serve` łapie wyjątek i otwiera wybór folderu (run podany w wierszu poleceń nadal kończy się błędem); (2) drugie „otwórz run” albo zmiana pliku OSM w trakcie trwającej operacji uruchamiała równoległy zapis tej samej strony: `Api` odmawia, dopóki poprzednia operacja trwa; (3) awaria okna z paskiem (brak Tk, brak ekranu) zabijała start: pasek jest dodatkiem, praca kończy się mimo to.
- Testy: 99 (trzy nowe), smoke w trybie deweloperskim OK, exe przebudowane (`viz_build.bat` bez uwag).
- Znane, nie zmieniane: po błędzie indeksu pasek na chwilę pokazuje 100% (kosmetyka); zapisany plik OSM, który uległ uszkodzeniu, blokuje otwieranie każdego runu aż do ręcznej edycji `viz_player_osm.json` (rzadkie, zapisane jako ryzyko do A4); mtime cache łamanych po rozpakowaniu dema (A5).

### A4 (częściowo): Windows Sandbox (2026-10-23)

- Środowisko: Windows Sandbox (Windows 10 Enterprise 19041), bez sieci, bez vGPU, bez Pythona i `uv`; zip rozpakowany do `C:\Users\WDAGUtilityAccount\Desktop\Mój test żółć` (spacja i polskie znaki), run demo skopiowany do Dokumentów. Skrypt: `wsb` z folderami mapowanymi (zip i run tylko do odczytu, wyniki do osobnego katalogu).
- Przeszło: rozpakowanie i start z takiej ścieżki; `--version` (kod 0, wersja w dzienniku); start bez argumentu i bez danych pokazuje wybór folderu; start z runem buduje indeks od zera (ok. 30 s) bez sieci i bez GPU.
- **Błąd znaleziony przez Sandbox (naprawiony):** w Sandboxie katalog i wpis WebView2 istnieją, ale pywebview nie może go użyć („Couldn't find a compatible Webview2 Runtime”). Wtedy pywebview tylko zapisuje wyjątek i zostawia puste okno, a program działa dalej bez żadnego komunikatu (komunikat z M2 nigdy się nie pokazywał, bo nic nie rzucało wyjątku do `crash()`). Teraz `startup.webview2_missing()` pyta `WebView2Loader.dll` z pywebview (to samo, czego używa pywebview), przed budową indeksu; w Sandboxie od razu pojawia się okno „easy-matanimation: brak WebView2” z linkiem do instalatora. Sprawdzenie rejestru nie wystarczyło (w Sandboxie przechodziło).
- Nie sprawdzone (A4 otwarte): reszta przypadków na maszynie, gdzie WebView2 działa (okno, zapamiętany run po restarcie w czystym profilu, brak sieci dla WMS, SwiftShader w oknie). Sandbox nie ma działającego WebView2; potrzebny byłby instalator Evergreen Runtime (pobranie z Microsoftu, ok. 170 MB) albo drugi komputer. Na hoście z pustym katalogiem danych, bez Pythona w PATH: start z runem, wybór folderu i komunikat przy uszkodzonym runie działają (audyt wyżej).

### A4 (dopisek): Sandbox nie uruchamia WebView2 nawet po instalacji (2026-10-23)

- Pobrany instalator Evergreen Runtime ze strony Microsoftu (`go.microsoft.com/fwlink/?linkid=2099617`, podpis Microsoft Corporation, wersja instalatora 1.3.299.15, 191 MB, zapisany tylko w katalogu tymczasowym sesji, nie w repo) i zainstalowany w Sandboxie (kod 0, runtime 156.0.4314.42, wpis w rejestrze HKLM i `msedgewebview2.exe` są). Mimo to `WebView2Loader.dll` zwraca w Sandboxie `0x80070002` (wołany także z PowerShella, więc to nie wina paczki), a po wyłączeniu mojego sprawdzenia pywebview kończy się tym samym wyjątkiem `InitCoreWebView2Async` i puste okno. Na hoście to samo sprawdzenie działa poprawnie.
- Wniosek: sprawdzenie WebView2 nie jest fałszywym alarmem, a Windows Sandbox (Windows 10 19041) nie nadaje się do testu okna aplikacji. Komunikat „brak WebView2” zweryfikowany tam, gdzie brak runtime jest faktem. Dodana furtka `EASY_MATPLAYER_SKIP_WEBVIEW2_CHECK=1` (pominięcie sprawdzenia, gdyby kiedyś dało fałszywy alarm na zwykłym komputerze).
- Co zostaje do sprawdzenia na zwykłym komputerze (drugi komputer albo czyste konto Windows): pełne okno po starcie z runem, zapamiętany run po restarcie, WMS bez sieci, start bez GPU.
- Powtórka z GPU hosta (vGPU włączone, w Sandboxie NVIDIA RTX 4070) i z siecią (ping przechodzi): wynik ten sam (komunikat „brak WebView2”, loader `0x80070002`, smoke kod 1). Przyczyna nie leży w braku GPU ani sieci; Sandbox odpada jako środowisko testu okna.

### A5: zip z runem demo (2026-10-23)

- Skrypt `scripts/viz_make_demo.py <run> <zip>`: kopiuje eventy, sieć i plany runu do katalogu tymczasowego, buduje tam indeks, łamane drogi (OSM) i budynki, zostawia `viz/{index.npz, meta.json, curves.npz, buildings/}` + `README-DEMO.txt` (atrybucja GUS CC BY 4.0, OSM ODbL, wysokości to założenia) + `LICENSE-DATA.md`, wyrzuca eksport, stronę, zrzuty i logi robocze. Run źródłowy nie jest zmieniany.
- Wybrany run: `g5r7b_25pct_s4711` (Kutno 25%, ten sam scenariusz co samodzielny `scenarios/kutno_r7b_25pct/` w repo, który już ma licencję danych opisaną w `docs/research/GH_ACTIONS_run.md`). Wynik: `build_viz/easy-matanimation-demo-kutno.zip` **59,2 MB** (eventy 40,7 MB, plany 5,0 MB, indeks 9,5 MB, budynki 4,5 MB). Mniejszy byłby `g5r7r1_25pct` (eventy 9 MB), ale to inny, starszy wariant populacji (`plans_g5r1k1`), nie ten pokazywany w projekcie.
- Przegląd licencji: sieć i plany przeszukane pod kątem `tomtom`, `here.com`, `api_key`, `token`, `secret` i ścieżek profilu użytkownika: brak trafień; w pozostałych plikach tylko tablice liczbowe i metadane runu. Do potwierdzenia przez właściciela: (1) wybór runu, (2) że eventy symulacji (wynik MATSim na danych syntetycznych) mogą iść pod CC BY / ODbL tak jak scenariusz w repo.
- Luki znalezione przy okazji i naprawione: (1) budynki z OSM leżały tylko w katalogu strony aplikacji (wspólnym dla wszystkich runów), więc demo rozpakowane u kogoś bez pliku OSM nie miałoby budynków; teraz `Player._keep_buildings` zapisuje kopię w `<run>/viz/buildings` i przy braku PBF z niej odtwarza; (2) cache łamanych dróg uznawany za nieświeży, gdy rozpakowanie przestawi czasy plików, co przy braku PBF dawało ciche cięciwy; bez PBF cache jest brany bez porównania czasów (liczba linków i origin nadal sprawdzane).
- **Dowód:** demo rozpakowane do `demo test ż` (spacja, polski znak), zbudowane exe z okrojonym PATH, pusty katalog danych, bez pliku OSM w repo ani w danych: okno po **3 s**, `reuse tracks=24304 ... sec=0.2` (indeks nie liczony od nowa), budynki **83 617**, łamane drogi **4 705 z 10 383** (komunikat „w pliku OSM 3705 z 3705 dróg sieci”), panel „OSM: dane zapisane przy runie”. 103 testy (dwa nowe).
- Nie sprawdzone: otwarcie dema na innym komputerze (krok 13 w `docs/projekt/wizualizer_test_drugi_komputer.md`), rozdzielenie dema na osobny plik w release (A6).

### A5 (poprawka po decyzjach właściciela, 2026-10-23)

- Demo ma teraz **dwa runy Kutna 25%**: `kutno-r8-zakazy-skretu` (`g1r8_25pct_s4711`, najnowszy, 100 it.) i `kutno-r7b-bez-zakazow` (`g5r7b_25pct_s4711`, te same plany, sieć bez zakazów skrętu, przed/po). Zip **118 MB**, jedno wywołanie `scripts/viz_make_demo.py <zip> nazwa=run nazwa=run`. Rozpakowany run otwiera się z istniejącego indeksu (`reuse ... sec=0.1`), 83 617 budynków, 4 705 łamanych dróg.
- Licencja wyników: **CC BY 4.0**, potwierdzone w `matsim/README.md` (sekcja Licenses: pliki wejściowe i wyjściowe matsim-example-project) i w `matsim-berlin`/`matsim-kelheim`; dopisane w `LICENSE-DATA.md`. Sieć zachowuje ODbL (OSM).
- Wiedeń (`ait-energy/matsim-model-vienna`, CC BY-NC 4.0) **nie wchodzi do publicznego dema**: demo jest publiczne i pod GPL/CC BY, a NC zabrania użycia komercyjnego przez odbiorcę; nie mamy prawa udzielić więcej, niż dał autor. Lokalnie jako dane testowe nadal działa.
- Berlin 1% v6.4 (CC BY 4.0, SVN TU Berlin) jako opcja na później: eventy 274 MB gz + sieć 17 MB, czyli osobny zip 300+ MB. Wymaga zgody właściciela na pobranie.

## A6: licencje, README, workflow release (2026-10-23)

- `.github/workflows/viz_release.yml`: tag `viz-v*` (albo ręcznie z `tag`), kontrola `tag == viz-v<__version__>`, strażnik idempotencji (`gh release view`), concurrency po tagu, `setup-uv`, budowa tym samym `scripts\viz_build.bat`, `gh release create` z `easy-matanimation-windows.zip`. YAML sparsowany (PyYAML), logika kontroli wersji sprawdzona lokalnie (`viz-v0.1.0`). **Nie uruchomiony na GitHubie** (bez pusha); pierwszy prawdziwy test to tag właściciela.
- `scripts/viz_third_party.py` (wołany z `viz_build.bat`): teksty licencji 19 bibliotek (zależności z `requirements.txt` wraz z tranzytywnymi, z wyliczeniem markerów, bez narzędzi budowy) i Pythona do `THIRD_PARTY/` w paczce.
- `docs/viz/README_pl.md`: pobranie, SmartScreen, WebView2, demo, własny run (`.xml.zst`), plik OSM, gdzie są dane, sieć, licencje, ograniczenia, budowa.
- **Próba w czystym klonie** (`git clone` gałęzi do katalogu tymczasowego, bez `build_viz`, bez pliku OSM): `scripts\viz_build.bat` kończy się kodem 0, exe przechodzi `--version`, zip 46,0 MB z `THIRD_PARTY/` (19 pakietów).
- Uwagi: `Compress-Archive` w Windows PowerShell 5.1 zapisuje w zipie ukośniki odwrotne (rozpakowuje się poprawnie w Windows, `unzip` ostrzega); zip dema dołącza właściciel: `gh release upload viz-v0.1.0 build_viz/easy-matanimation-demo-kutno.zip`.

### A5/A6 (zmiana po decyzji właściciela, 2026-10-23)

- Demo wróciło do **jednego runu** (`demo-kutno` = `g1r8_25pct_s4711`, zip ok. 59 MB), osobny plik w wydaniu: dane runu leżą w `output/` (poza gitem), więc workflow nie ma ich skąd wziąć i nie da się ich wbudować w zip aplikacji budowany w CI. Zip dema dołącza właściciel (`gh release upload`).
- `docs/viz/README_pl.md` ma tabelę linków do Berlina v6.4 (CC BY 4.0), Kelheim i Wiednia (oba CC BY-NC, tylko do własnego użytku). Nic z tego nie jest pobierane ani dołączane; użytkownik pobiera sam.

### Test otwarcia runu Wiednia (2026-10-23)

- `--smoke` na `output/vienna_1pct_test` (CRS `epsg:3416`, 375 tys. linków, 56 268 tras, eventy 114 MB): indeks zbudowany w 82 s, okno się otwiera, ale smoke kończy się **FAIL**: pozycje klienta różnią się od Pythona o 1823 m. Przyczyna: transformery są na sztywno z `EPSG:2180` (`viz_index.py:584`, `viz_export.py:105`, `viz_buildings.py:180`, `curves.py:301`, `player.py:256`), a Wiedeń ma `epsg:3416`, więc współrzędne są odczytywane jako polskie i ruch ląduje w złym miejscu. To samo dotyczy Berlina i Kelheim (EPSG:25832).
- Poprawione w następnym wpisie.

### Obsługa coordinateSystem (2026-10-23)

- `viz_index.read_crs(run)` czyta `coordinateSystem` z `output_config.xml` (np. `epsg:3416` -> `EPSG:3416`), bez wpisu domyślnie `EPSG:2180`, wartość inna niż kod EPSG (np. `Atlantis`) kończy się czytelnym błędem. Wynik w `meta["crs"]`; `player.py` (`fwd`/`inv`), `viz_export.py`, `viz_buildings.network_box` i `curves.project/load` używają go zamiast stałej. 104 testy (nowy `test_read_crs`).
- **Dowód na Wiedniu** (`vienna_1pct_test`, `epsg:3416`): mediana pozycji aut w szczycie to 16,347°E, 48,199°N (Wiedeń), 10–90 percentyl lon 15,72–16,50 i lat 47,85–48,33; przedtem układ czytany jako 2180 dawał pozycje w Polsce. `--smoke` OK: 2 713 aut, klient vs Python 0,18 m. Kutno bez zmian: smoke OK, 729 aut, 0,46 m.
- Smoke miał założenia z Kutna, które przy Wiedniu zgłaszały fałszywe błędy; poprawione: porównanie pozycji tylko dla aut na linkach < 3 km (łączniki do 300 km różnią się nieliniowością odwzorowania), legenda dróg wymaga tylu pozycji, ile jest typów w sieci (Wiedeń nie ma typów), kolor klasy z zapasowym kolorem jak w aplikacji, oś z odcinkiem trasy > 2 px, „cały obszar” stoi na `minZoom` dla sieci szerszej niż 1000 km.
- Zastrzeżenia: nie sprawdzone Berlin i Kelheim; plik OSM z Łódzkiego rozciągnięty na sieć Wiednia daje 1,3 mln „budynków” z obszaru sieci (sieć obejmuje pół Europy Środkowej), bez znaczenia dla Wiednia; dane Kutna w demie wymagają przebudowy indeksu (zmienił się skrót `viz_index.py`).
- Zmiana po uwadze właściciela: brak wpisu, brak pliku, `Atlantis` albo kod EPSG nieznany pyproj dają **EPSG:3857** zamiast błędu (run zawsze się otwiera; `read_crs` nigdy nie rzuca wyjątku). Fikstura testowa wpisuje `EPSG:2180` jawnie. 104 testy. Demo i paczka przebudowane (zmienił się skrót `viz_index.py`).

### Wiedeń: widok „cały obszar sieci” i budynki (2026-10-23)

- Zgłoszenie właściciela: `vienna_1pct_test` ładuje się, potem pusto, „cały obszar sieci” nie pomaga. Przyczyna: sieć Wiednia sięga pół Europy Środkowej (łączniki do 300 km), środek jej obwiedni leży ok. 2° na północ od miasta, a `minZoom` 8 nie pozwala pokazać całości, więc widok stał nad pustym obszarem. Dodatkowo obszar budynków (cała obwiednia) dawał długą, bezużyteczną fazę „Budynki 3D”.
- Naprawa: `viz_buildings.trimmed_bounds` (obwiednia całej sieci, a gdy jest szersza niż ok. 150 km, po odcięciu skrajnego 1% punktów z każdej strony) używana przez `player.view_bounds` (widok) i `network_box` (obszar budynków). Wiedeń: widok 47,46–48,72°N, 15,55–16,93°E (miasto i okolice). Kutno bez zmian (sieć wąska: pełna obwiednia). 105 testów.
- Dowód: zrzut samego okna aplikacji (PrintWindow, nie zrzut ekranu) z całą siecią Wiednia i autami w szczycie: `build_viz/wieden_okno.png` (poza gitem). Okno 1800×1125, 1 307 aut o 06:00, gęsty środek w mieście.
- Otwarcie runu 5,9 s (indeks z cache); zapis strony 37 s, bo skan pliku OSM z Łódzkiego nic nie znajduje w obszarze Wiednia (komunikat „w pliku OSM nie ma budynków w obszarze sieci”). Z plikiem OSM Wiednia budynki powinny się pojawić (niesprawdzone).
- Pobrany plik: `data/raw/osm/wien-bbbike-261017.osm.pbf` (BBBike „Wien”, 104 MB, z 2026-10-17, ODbL). Poza gitem (`*.pbf`).

### WMTS basemap.at (2026-10-23)

- Zgłoszenie: `https://mapsneu.wien.gv.at/basemapneu/1.0.0/WMTSCapabilities.xml` pokazywał wszystkie 7 warstw jako „nie ma zestawu kafelków w EPSG:3857; ma: EPSG:6”. Przyczyna: `ogc.epsg()` czytał z URN `urn:ogc:def:crs:EPSG:6.18.3:3857` pierwszą liczbę po `EPSG:` (wersję bazy EPSG, 6), a nie kod. Naprawa: kod to ostatni człon (`EPSG:(?:[\d.]*:)?(\d+)`), test `test_epsg_code_forms` (URN z wersją, bez, `EPSG:2180`, `epsg:900913`, `CRS:84`). 106 testów.
- Dowód na żywym serwisie: 7 warstw bez błędu; kafelek `geolandbasemap` (image/png) i `bmaporthofoto30cm` (image/jpeg) z z=15 pobrane i rozpoznane jako obrazy. Nie sprawdzone w oknie (dodanie warstwy kliknięciem).

### Łamane drogi w sieci Wiednia (2026-10-23)

- Zgłoszenie: po wskazaniu pliku OSM Wiednia drogi się nie zmieniają. Przyczyna: sieć z matsim-osm zapisuje id drogi OSM jako atrybut `osm:way:id`, a program czytał tylko `origid` (Supersonic, Kutno), więc „brak origid” i proste odcinki. Naprawa w `curves.read_ends` (oba atrybuty), test `test_read_ends_takes_way_id_from_origid_or_osm_way_id`.
- Dowód: `vienna_1pct_test` z `wien-bbbike-261017.osm.pbf`: łamane 39 456 z 374 991 linków (skan 8,5 s), w pliku 66 171 z 132 621 dróg sieci (BBBike obejmuje samo miasto, sieć sięga dalej, reszta zostaje prosta). 107 testów.

## Skala mapy i większe oddalenie (2026-10-23, z planu)

- [x] **Skala mapy:** `ScaleControl` (metry/kilometry) w lewym dolnym rogu okna.
- [x] **Większe oddalenie:** `minZoom` 8 -> 3, więc „cały obszar sieci” obejmuje pełną obwiednię także szerokich sieci.
- Dowód: smoke sprawdza, że napis skali istnieje i zmienia się między zoomem 16 i 12 oraz że `getMinZoom() <= 3` i widok schodzi do zoomu 3; smoke OK na runie Kutna (g1r8 25%, WMS 24 kafelki). Na Wiedniu te kroki też przeszły, smoke kończy się tam znanym, kutnowskim testem „budynek z malutkiego pliku”. Do oceny wzrokowej przez właściciela: wygląd skali na ciemnym podkładzie, kafelki WMS/WMTS przy zoomie 3-6 (krok 15 listy testu).

## Przeniesienie do osobnego repo (2026-10-23, A7)

- Repo `C:\Users\Michal\Desktop\MATSim\easy-matanimation`, lokalne, bez `origin` (remote i push robi właściciel). Historia wycięta z gałęzi `claude/viz-fundamenty-e093b2` repo matsim-kutno (`git filter-branch`, 75 commitów z 165, te same autor i daty); w matsim-kutno nic nie zmieniono ani nie usunięto.
- Dodane: `pyproject.toml` (zależności jak w `viz_player/requirements.txt`, grupa `viz` z pytest i matplotlib do testów modeli aut), `uv.lock`, `.gitignore`, `.gitattributes` (`.bat` w CRLF), `README.md`.
- Układ katalogów bez zmian (`viz_player/`, `pipeline/viz_*.py`, `scripts/`, `config/`), więc ścieżki w kodzie działają. Uwaga: uruchomienie z kodu używa `output/` jako domyślnego katalogu runów (puste w nowym repo, run wskazuje się jawnie), a `viz_buildings.find_pbf` szuka `data/raw/osm/lodzkie-*.osm.pbf` w repo i katalogach nadrzędnych; tu leży kopia pliku w `data/raw/osm/` (ignorowana przez git).
- Dowód: 107 testów, smoke OK na runie Kutna 25% (łamane 4705 z 10383, budynki 3D 83617, WMS 49 kafelków), `scripts\viz_build.bat` buduje exe i zip (46 MB), `viz_make_demo.py` buduje demo.

## Zgłoszenie z testu na komputerze nr 2 (2026-10-23)

- [x] **Mapa przy (0,0):** potwierdzone. `run_do_testu` nie miał `output_config.xml`, więc `crs` = EPSG:3857 (decyzja właściciela: fallback zamiast błędu), a współrzędne Kutna (EPSG:2180) lądowały przy 4,4°N/4,7°E. Zmiany: (a) `meta.json` ma `crs_declared`, a panel pokazuje pomarańczowe ostrzeżenie „Brak układu współrzędnych w output_config.xml: założono EPSG:3857…”; (b) `crs` i `crs_declared` weszły do klucza cache indeksu (`reuse_meta`) i do cache łamanych (`curves.npz`): po dopisaniu configu do runu indeks i łamane przeliczają się same (sprawdzone: run bez configu -> z configiem, łamane 4705 z 10383 zamiast 0); (c) `build_viz\run_do_testu` ma teraz `output_config.xml`. Testy: 109.
- [x] **Skala pod legendą:** potwierdzone (oba w lewym dolnym rogu). Skala przeniesiona w prawy dolny róg (nad podpisem podkładu); smoke sprawdza, że jej prostokąt nie nachodzi na legendę.
- [ ] **Pętla startowa na komputerze nr 1:** niepotwierdzona. Stan (`viz_player_state.json`) zapisuje się po zbudowaniu indeksu, przed pokazaniem okna, co mogło utrwalić run z pustym oknem (błąd CRS), ale to hipoteza. Czekam na opis objawu z komputera nr 1 (co się powtarza, kiedy, co w `easy-matanimation.log`). Opcja `--reset` i zapis stanu po otwarciu okna dopiero po potwierdzeniu.
- Uwaga dla starych indeksów: runy zbudowane przed tą zmianą nie mają `crs_declared`, więc przebudują się raz (kilkadziesiąt sekund).

## Interfejs po angielsku z przełącznikiem na polski (2026-10-23)

- Decyzja właściciela (2026-10-23): zakres 1 tłumaczenia (interfejs, komunikaty, README, instrukcja, `LICENSE-DATA`, pliki pomocnicze). Dokumenty dev (`docs/projekt`, `docs/research`) zostają po polsku, komentarze w kodzie też. Domyślny język: angielski, przełącznik PL/EN w panelu (przycisk obok „otwórz run…”).
- Kod: `viz_player/i18n.py` (klucz = polski tekst z kodu, tabela EN, wybór w `DATA/viz_player_lang.json`). Python tłumaczy przez `i18n.t`; strona dostaje tabelę w `boot.json` (`strings`, `lang`), a JS ma `T()`, `F()` i `translateStatic()` dla tekstu w HTML. Przełącznik zapisuje wybór i przeładowuje run (`Api.set_language`), bo nazwy klas i komunikaty powstają przy otwarciu.
- Tryby `--check` i `--smoke` wymuszają polski, bo ich asercje czytają polskie napisy z DOM. Testy działają po polsku (`conftest.py`), a `test_i18n.py` sprawdza tabelę (te same nawiasy `{}` w kluczu i tłumaczeniu), zmianę języka, zapis wyboru i to, że panel po angielsku nie zawiera polskich liter.
- Dokumenty: `README.md` po angielsku (polski w `README_pl.md`), `docs/viz/README.md` (instrukcja EN, polska `README_pl.md` z opisem przełącznika), `LICENSE-DATA.en.md`, komentarze w `config/viz_buildings.toml`, `CREDITS.md`, opis w `pyproject.toml` i `.spec`.
- Dowód: `uv run --group viz pytest viz_player/tests -q` → 115 passed (109 dawnych + 6 nowych). Smoke na prawdziwym runie `matsim-kutno/output/g5r7b_25pct_s4711` (sam przełącznik na pl): `smoke OK n=728 bez_tlo=452 klient_vs_python_max=0.72 m budynki3D=83617 wms_kafelki=24`, EXIT 0.
- Dowód wzrokowy po angielsku: strona z fixturą (`make_site.py`) w przeglądarce, bez WebGL (mapa się nie rysuje, ale teksty paneli i pasków tak): „Space: start…”, „0 cars”, „sample 0.25”, „polylines: no origid or osm:way:id; chords”, przycisk „Polski”. Strona po polsku bez zmian. Niesprawdzone: przełącznik w prawdziwym oknie pywebview i klik w auto (panel szczegółów) po angielsku na prawdziwym runie.
- Znane ograniczenie: błędy silnika (`EngineFailed`) i część komunikatów dev zostają po polsku w treści błędu.

## Licencje danych przepisane pod odtwarzacz (2026-10-25)

- Przegląd tłumaczenia (commit `7da7cce`) znalazł blokadę wydania: `LICENSE-DATA.md` i `LICENSE-DATA.en.md` były tekstem z repo `matsim-kutno` (o `matsim/src/`, `blender/`, `reports/`, `scenarios/kutno/`, TomTom, planach GUS) i linkowały do nieistniejącego `docs/ZRODLA.md`. Plik jest też kopiowany do zipa demo (`scripts/viz_make_demo.py`).
- Nowa treść obu plików: (1) program GPL-3.0-or-later, (2) biblioteki: MapLibre GL JS 6.0.0 (BSD-3-Clause), deck.gl 9.4.0 (MIT), Quaternius LowPoly Car (CC0), biblioteki Pythona (teksty w `THIRD_PARTY/`), (3) dane demo: wyniki CC BY 4.0, plany pochodne GUS CC BY 4.0, sieć, budynki i drogi łamane z OSM na ODbL 1.0, bez danych komercyjnych i NC, (4) runy innych autorów (Kelheim, Wiedeń CC BY-NC) nie wchodzą do wydań, (5) podkłady mapowe: brak kafelków w programie, warunki usług po stronie dostawców, CARTO tylko z lokalnym kluczem, (6) czego nie ma w repo (w tym wycinek OSM do testów jest ODbL).
- Licencje bibliotek sprawdzone w plikach `vendor/` (MapLibre: nagłówek `@license 3-Clause BSD` w `maplibre-gl.mjs` i tekst BSD w `LICENSE`; deck.gl: tekst MIT w `deck.LICENSE`).
- **Do potwierdzenia przez właściciela przed publicznym wydaniem:** podział licencji w demo (CC BY dla wyników i planów, ODbL dla danych z OSM) i licencja wyników symulacji (CC BY 4.0, wzięta z `matsim/README.md` z `matsim-kutno`, nie sprawdzona ponownie). Tekst o tym jest w sekcji 3 obu plików.
- Dowód: wszystkie ścieżki wskazane w plikach istnieją, 115 testów zielone. Zip demo wymaga przebudowy (`scripts/viz_make_demo.py`), żeby zawierał nowy `LICENSE-DATA.md`.

## Paczka do testów na innym komputerze: README, demo w zipie, dziennik obok exe (2026-10-25)

- Dziennik: w paczce `easy-matanimation.log` leży **obok exe** (`startup.LOG`), nie w `%LOCALAPPDATA%`. Wyjątki: `EASY_MATPLAYER_DATA` (testy, `viz_build.bat` czyta stamtąd) i folder bez prawa zapisu (np. Program Files): wtedy zapasowo `DATA`, a `LOG` jest przestawiony, więc komunikat błędu wskazuje prawdziwy plik. Reszta danych (stan, język, profil WebView2) zostaje w `DATA`.
- `docs/viz/README_paczka.txt` (kroki uruchomienia, wymagania, co wysłać przy awarii) `viz_build.bat` kopiuje do paczki jako `README.txt`, więc jest też w wydaniu.
- `scripts/viz_pack_test.py <demo.zip>` składa `build_viz/easy-matanimation-test.zip`: aplikacja + `demo-kutno/` + `LICENSE-DATA.md` obok exe (separatory `/`). Wydanie nadal ma demo osobno.
- Dowód: 116 testów (nowy: zapasowy dziennik), smoke na `g1r8_25pct_s4711` `smoke OK n=729 klient_vs_python_max=0.46 m budynki3D=83617 wms_kafelki=24`. Demo przebudowane, paczka 105,2 MB. Zip rozpakowany do `...\emt Mój żółć`, exe z PATH tylko `C:\Windows\System32;C:\Windows` i `LOCALAPPDATA` w pustym katalogu: okno otworzyło `demo-kutno` (`okno run=demo-kutno`, indeks z cache, żyje po 20 s), `easy-matanimation.log` powstał obok exe, w `LOCALAPPDATA` tylko `viz_player_state.json` i profil WebView2.
- Nie sprawdzone: A4 (drugi komputer) dalej otwarte. `--smoke` z exe nie działa przy PATH bez PowerShella (`grab.py` go woła), to dotyczy tylko smoke, nie programu.

## Zmiana nazwy na easy-matplayer (2026-10-26)

- Decyzja właściciela: aplikacja, exe, zipy, folder danych i zmienne środowiskowe nazywają się jak repo `GISBoost/easy-matplayer`: `easy-matplayer.exe`, `easy-matplayer-windows.zip`, `easy-matplayer-test.zip`, `%LOCALAPPDATA%\easy-matplayer`, `EASY_MATPLAYER_DATA` (i `_NO_DIALOG`, `_SKIP_WEBVIEW2_CHECK`), `viz_player/easy-matplayer.spec`. Wcześniejsze wpisy w tym pliku zostają ze starą nazwą `easy-matanimation` (historia). Nazwa pakietu Python (`pyproject.toml`) też `easy-matplayer`; katalog `viz_player/` bez zmian.
- Skutek: stan zapisany pod starą nazwą (`%LOCALAPPDATA%\easy-matanimation`) nie jest widoczny dla nowej wersji (nikt poza właścicielem go nie ma).

## Wersja przeglądarkowa (W1, plan: `wizualizer_web.md`, 2026-10-26)

- Decyzje właściciela: priorytet przeglądarka na komputerze (nie telefon), wspólny kod z aplikacją, hosting GitHub Pages, karta w `mapy-analizy`.
- **W1 klient wspólny** (`viz_player/shell.html`): `?run=<id>` włącza tryb web (dane z `../s/<id>/`, bez mostu Pythona). Ukryte: otwórz run, plik OSM, podkłady WMS/XYZ/obraz. Język po stronie klienta (`boot.en.json` / `boot.pl.json`, wybór z `localStorage` albo języka przeglądarki). Panel zaznaczenia z danych klienta (id, klasa, prędkość, typ drogi; dla linku liczba aut i średnia). Brak harmonogramu osoby (krok W3, osobno).
- **W2** `scripts/web_build.py` + `web/index.html` (lista scenariuszy) + `web/scenarios.json`. Z demo Kutno 25%: 77 MB na scenariusz (dwa pliki boot), układ `index.html`, `player/`, `s/demo-kutno/`.
- **W4** `.github/workflows/web_pages.yml`: napisany, nie uruchomiony na GitHubie. Włączenie Pages (źródło „GitHub Actions”), push i uruchomienie robi właściciel.
- Dowody: pytest 121 passed (4 nowe w `test_web.py`: układ, oba języki, spójność `boot` z manifestem, błąd bez runów); `--smoke` desktopu na demo OK (n=729, klient vs Python 0,46 m, budynki 83 617); strona z lokalnego serwera plików otwarta w przeglądarce: lista scenariuszy, klik w kartę, mapa i 277 aut o 06:00, odtwarzanie 2× przesuwa zegar, po polsku, kontrolki desktopowe ukryte, panel linku „tertiary / teraz 0 aut”, wyszukanie id działa.
- Nie sprawdzone: wdrożenie na GitHub Pages (kompresja `.bin`, czas ładowania), Firefox/Safari, płynność na słabszym GPU, build na Linuksie w CI.
- **W5** karta w `mapy-analizy` (commit lokalny w tamtym repo: index.html, i18n.js pl/en, README), link `https://gisboost.github.io/easy-matplayer/` zadziała po włączeniu Pages i wdrożeniu.
- 2026-10-26: strona listy dostała belkę GISBoost z hubu (wspólny `gisboost-1.css`, linki do analiz), a odtwarzacz linki powrotne (do listy i do hubu). Język wspólny z hubem (klucz `mapyAnalizyLang`, ta sama domena). Zgłosił właściciel po wdrożeniu.
- 2026-10-26: web: panel podkładów (OpenStreetMap, ortofotomapa GUGiK, oba z CORS `*`; od 2026-10-31 ortofoto idzie przez WMTS, patrz niżej) z włącznikiem i suwakiem krycia; własnych obrazów i WMS użytkownika w web nie ma (decyzja właściciela). Domyślnie OSM włączony (krycie 60%), ortofoto wyłączone.

## Plan: błysk aktywności i obciążenie linków (2026-10-31)

- Plan w `docs/projekt/wizualizer_efekty.md`: **A** błysk przy starcie aktywności (eksport format 2, `Engine.flashes`, warstwa deck.gl), **B** kolor dróg wg prędkości względem swobodnej albo natężenia względem przepustowości (atrybuty sieci w indeksie, `link_attr.bin`, `Engine.linkStats`). Kolejność A, potem B.
- Zmierzone na demo Kutno 25%: 24 304 starty aktywności (typy `home`, `work`, techniczne `tlo_start`/`tlo_end`), szczyt 57 na minutę; zdarzenia są już w `index.npz`, brak ich w eksporcie klienta; w indeksie brak `capacity`, pasów i `capperiod`; `flowCapacityFactor` 0,25 jest w `output_config.xml`.
- Nic z planu nie jest zaimplementowane. Do potwierdzenia: D1–D5 w dokumencie (domyślnie: tylko starty, `tlo_*` wyłączone na stronie demo, kolor wg typu, prędkość jako domyślny tryb obciążenia).

## Błysk aktywności i obciążenie linków: wdrożone (2026-10-31, plan: `wizualizer_efekty.md`)

- Decyzje właściciela: tylko start aktywności, ruch tła (`tlo_*`) z przełącznikiem, kolor wg typu, prędkość i natężenie, najpierw błysk, potem obciążenie.
- **A. Błysk:** eksport v2 (FORMAT 2) niesie zdarzenia aktywności w porcjach 15 min, `Engine.flashes`, dwie warstwy `ScatterplotLayer` (pierścień i rdzeń, mieszanie addytywne), lista typów z checkboxami; strona demo wyłącza `tlo_*` (`flash_off` w `web/scenarios.json`). Czas życia ok. 1,5 s ekranu przeliczony mnożnikiem (min 3 s symulacji, max 450 s), limit 5 000 błysków w klatce.
- **B. Obciążenie:** indeks FORMAT 4 (`link_capacity` poj/h z `capperiod`, `link_lanes`, `flow_capacity_factor` z `qsim`), `link_attr.bin`, `Engine.linkStats` i `loadValues`, tryby „typ drogi / prędkość / natężenie”, okno 1/5/15 min, legenda, szary link bez ruchu, wiersz okna w panelu linku. Natężenie w skali próbki (`capacity × flowCapacityFactor`), prędkość wzgl. swobodnej z pełnych przejazdów linku.
- **Dowody:** `pytest viz_player/tests -q` → **128 passed** (121 dawnych + 7 nowych w `test_effects.py`: eksport v2 bajt w bajt vs indeks, `flash_window` i `link_window_stats` vs surowe eventy fixtury (wolny przejazd = 1/3 prędkości swobodnej, wjazd w połowie linku liczy się do natężenia, nie do prędkości), klient w node vs wzorzec dla 7 chwil błysków i 8 okien statystyk, atrybuty linków w paczce, normalizacja `capperiod` 30 min → podwójne capacity na godzinę). `--smoke` na demo Kutno 25% w prawdziwym WebView2: `smoke OK n=729 klient_vs_python_max=0.46 m budynki3D=83617 wms_kafelki=24 blyski=101/2 linki_z_ruchem=2911` (klient liczy 101 startów w oknie 300 s i rysuje 2 przy życiu 3 s dokładnie jak indeks; wyjazdy z linków w oknie co do sztuki równe wzorcowi; oba tryby kolorów rysują bez błędu). Przeglądarka (lokalny serwer plików strony zbudowanej z demo): 42 błyski o 16:10 w oknie życia 90 s, tryby prędkości i natężenia, panel linku „ostatnie 5 min: 13 km/h (swobodna 42 km/h), 156 poj/h (104% przepustowości, w skali próbki)”.
- Nie sprawdzone: Wiedeń (375 tys. linków, wydajność koloru dróg), Firefox/Safari, ocena wzrokowa gęstości błysków przy 300× na szczycie dla runu bez `flash_off`, wdrożenie na GitHub Pages (push robi właściciel).
- **Paczka (zamrożone exe):** `scripts\viz_build.bat` kod 0; `easy-matplayer.exe --smoke` z PATH `C:\Windows\System32;C:\Windows;...\WindowsPowerShell\v1.0` (bez Pythona i uv) i `EASY_MATPLAYER_DATA` w pustym katalogu na demo Kutno: `smoke OK n=729 klient_vs_python_max=0.46 m budynki3D=83617 wms_kafelki=49 blyski=101/2 linki_z_ruchem=2911`, dziennik obok exe. Pełny pytest po ostatnich zmianach: 128 passed.

## Błyski także przy końcu aktywności (2026-10-31, decyzja właściciela)

- Zmiana D1 z `wizualizer_efekty.md`: błysk przy starcie (`actstart`) **i** końcu (`actend`) aktywności. Start: pierścień rozchodzi się z rdzeniem w kolorze typu. Koniec: ten sam kolor rozjaśniony, pierścień zbiega się, bez rdzenia. Osobne checkboxy „start” i „koniec”, lista typów pokazuje typy z którymkolwiek zdarzeniem (`act_end_counts` w manifeście).
- Dowody: `pytest viz_player/tests -q` (patrz niżej), `test_effects.py` porównuje klienta w node z surowymi eventami dla startów, końców i obu naraz (`flash_window(kinds=...)`, 10 chwil); `--smoke` na demo Kutno 25% w WebView2: `blyski=215/4` (klient i indeks liczą te same 215 zdarzeń w oknie 300 s i 4 rysowane przy życiu 3 s); zrzut ze strony: 21 startów i 18 końców o 06:20 w oknie 90 s, jasne pierścienie w mieście (koniec `home`), niebieskie przy strefie logistycznej (start `work`).
- Przeglądu Via nie udało się zrobić: wyszukiwanie nie znalazło opisu błysków aktywności w Via ani OTFVis. Projekt wizualny jest własny.
- Paczka: `scripts\viz_build.bat` kod 0; `easy-matplayer.exe --smoke` z PATH `C:\Windows\System32;C:\Windows;...\WindowsPowerShell\v1.0` i pustym `EASY_MATPLAYER_DATA`: `smoke OK ... blyski=215/4 linki_z_ruchem=2911`. Pytest: 128 passed.

## Widok: auta / tylko drogi / auta + drogi (2026-10-31, uwaga właściciela)

- Zgłoszenie: prędkość i natężenie „włączają się” zależnie od tego, czy auto danej kategorii jest na drodze. Przyczyna: `refreshLoad` i `linkWinLine` liczyły statystyki z maską klas aut (`mask`), więc przyciski klas zmieniały kolory dróg.
- Zmiana (`shell.html`): przełącznik „Widok” (`auta`, `tylko drogi`, `auta + drogi`) i wybór wskaźnika (`prędkości`, `natężenia`) z oknem; statystyki liczą cały ruch (`allClasses()`); widok „tylko drogi” nie rysuje aut ani modeli, chowa legendy aut, przycisk „kolor auta” i wybór aut kliknięciem. `setRoadMode` zostaje jako cienka nakładka dla smoke. Napisy EN w `i18n.py`.
- Dowody: `pytest viz_player/tests -q` 128 passed; `--smoke` na demo Kutno w WebView2 `smoke OK ... blyski=215/4 linki_z_ruchem=2911`, rozszerzony o trzy widoki (warstwy i legendy) oraz o sprawdzenie, że wyłączenie klasy nie zmienia liczby kolorowanych linków; podgląd w przeglądarce (strona z `write_site`): „tylko drogi” bez aut z legendą prędkości, „auta + drogi” z natężeniem i autami w kolorze klasy.
- Dokumentacja: nowe `docs/viz/blyski_aktywnosci.md` i `docs/viz/predkosc_i_natezenie.md`, zaktualizowane `README_pl.md` i `README.md`.
- Paczka: `scripts\viz_build.bat` kod 0; `easy-matplayer.exe --smoke` z PATH `C:\Windows\System32;C:\Windows;...\WindowsPowerShell\v1.0` i pustym `EASY_MATPLAYER_DATA`: `smoke OK ... blyski=215/4 linki_z_ruchem=2911` (w tym nowe sprawdzenia widoków). Za pierwszym razem smoke OSM wywalił się na komunikacie z cache (`w pliku OSM 0 z 3705 dróg sieci` zamiast `nie pokrywa`): kontrola przyjmuje teraz oba warianty, to była kruchość testu, nie błąd programu.
- Nie sprawdzone: Wiedeń (wydajność koloru dróg).

## Kształt błysku: start = rdzeń, koniec = pierścień (2026-10-31, decyzja właściciela)

- Zastępuje wygląd z poprzedniej sekcji. Start aktywności: sam rdzeń, bez pierścienia (gaśnie). Koniec: sam pierścień rozchodzący się od środka, bez rdzenia. Oba w kolorze typu, bez rozjaśniania (stała `FLASH.endMix` usunięta), więc start od końca odróżnia kształt. Zmiana tylko w rysowaniu (`shell.html`), dane, eksport i `Engine.flashes` bez zmian.

## Wdrożenie na Pages (2026-10-31, na polecenie właściciela)

- Push `main` (`219827e..bf69ff7`) i `web_pages.yml` z tagiem `viz-v0.1.0` (run 41200533242, build 40 s, deploy 34 s, sukces).
- Strona `https://gisboost.github.io/easy-matplayer/player/?run=demo-kutno`: błyski z `act_*` (`hasActs`), `flowFactor` 0,25, widoki auta / tylko drogi / auta + drogi (warstwy `cars` tylko w widokach z autami), natężenie koloruje 2 401 linków, `flashN`=32 o 06:18 przy 60×, bez błędów rysowania. Lokalna kopia tej samej strony (`web_build.py`) dała to samo, także `flash_off` (`tlo_*` wyłączone domyślnie).

## Telefon: mapa, pływający odtwarzacz, arkusz ustawień (2026-10-31, decyzja właściciela)

- Decyzja: wariant A z moodboardu (`docs/projekt/mobile_moodboard.html`), ale odtwarzacz jako osobna pływająca karta ze szkła (jak B1), nie część arkusza, i pigułka zegara u góry. Zmienia wcześniejszy priorytet „przeglądarka na komputerze, nie telefon” (`wizualizer_web.md`).
- Zmiana tylko w `shell.html` (CSS w `@media (max-width: 700px)` + ok. 60 linii JS), wersja desktopowa bez zmian: `meta viewport`, pigułka `#mpill` (zegar i licznik lustrzanie z `#clock` i `#count`), stos `#mstack` (3D, dopasuj, ustawienia), `#bar` jako karta (start, suwak, pigułka mnożnika rozwijająca 1/10/60/300, w trzecim rzędzie próbka i uwagi o runie, więc ostrzeżenia nie znikają), `#panel` jako arkusz z trzema wysokościami (`sheet.d` 0/1/2, przeciąganie za `#grab`, dotknięcie uchwytu środek ↔ wysoko). `showPanel` otwiera arkusz po dotknięciu auta lub drogi. Przełączniki w panelu jak w iOS, cele dotyku ≥ 40 px. Napisy EN w `i18n.py`.
- Błąd znaleziony na emulatorze: w skrypcie była już funkcja `dragEnd` (przeciąganie obrazów), która nadpisała moją, więc arkusz zostawał w trakcie przeciągania. Zmiana nazwy na `sheetDragEnd`; po niej cykl 0→1→2→0→1 działa.
- Dowody: `pytest viz_player/tests -q` 128 passed; `--smoke` na demo Kutno w WebView2 `smoke OK ... blyski=215/4 linki_z_ruchem=2911`, rozszerzony o sprawdzenie, że w oknie 1440 px elementy telefonu są ukryte, panel ma 320 px, a pasek i panel nie są pływające; zamrożone exe (`scripts\viz_build.bat` kod 0, PATH okrojony, pusty `EASY_MATPLAYER_DATA`) ten sam wynik. Emulator Android Studio (AVD `pixel`, Android 35, Chrome, 1080×2400, strona z `web_build.py` na `10.0.2.2`): karta i pigułka renderują się, brak przewijania poziomego (`scrollWidth` = `innerWidth` = 412), przycisk ustawień otwiera arkusz, pigułka „60×” rozwija wybór mnożnika, przeciągnięcie w górę i w dół zmienia wysokość (stany 0/1/2 odczytane przez DevTools), dotknięcie drogi otwiera arkusz ze szczegółami, widok „tylko drogi” pokazuje wybór wskaźnika i okna, start zmienia ikonę na pauzę i zegar idzie (06:00:15 po 15 s przy 1×).
- Nie sprawdzone: prawdziwy telefon (tylko emulator z grafiką programową), Safari na iPhonie (`backdrop-filter`, `100dvh`), układ poziomy (dostaje układ komputerowy), dotknięcie samego auta w widoku 3D, wydajność mapy na telefonie, przeciąganie arkusza za treść (tylko za uchwyt). Na liście typów aktywności demo dwa typy mają tę samą nazwę „tło” (zachowanie sprzed zmiany, także na komputerze).

## Poprawka: na telefonie nie rysowały się auta, drogi i budynki (2026-10-31)

- Objaw (zgłoszenie właściciela po wdrożeniu układu na telefon): na stronie (Pages) ciemna mapa, brak aut, brak budynków w 3D. Układ desktopowy działał.
- Przyczyna: deck.gl (`MapboxOverlay`, tryb nie-interleaved) montuje swoją kanwę wewnątrz `.maplibregl-ctrl-top-left`. Mobilny CSS chował kontrolki nawigacji przez `.maplibregl-ctrl-top-left { display: none }`, czyli razem z kontenerem deck.gl. Kanwa `deckgl-overlay` miała 1×1 px (na desktopie 862 px), więc nic z warstw `buildings`, `roads`, `cars` nie było widać. Mapa MapLibre i interfejs działały, dlatego wyglądało to jak „ciemny ekran”.
- Poprawka: `.maplibregl-ctrl-top-left .maplibregl-ctrl-group { display: none }` (chowa tylko przyciski). Test regresyjny `test_phone_css_keeps_deck_container`.
- Dowód: emulator Pixel (Chrome 124), strona na żywo przed poprawką: `deckgl-overlay` 1×1, szerokość 0; po wstrzyknięciu tej samej reguły CSS: kanwa 1081×2055, auta i kolor dróg widoczne po przybliżeniu (zoom 11,5). Nie sprawdzone po wdrożeniu poprawki na Pages (wymaga pusha i uruchomienia workflow przez właściciela).
- Uwaga: przy starcie całość sieci (ok. 40×60 km) mieści się w zoomie 8,2 na wąskim ekranie, więc auta są tam bardzo małe. To dopasowanie do obszaru sieci, bez zmian. Serwery kafelków OSM odpowiedziały kilka razy „418 Access blocked” po wielokrotnym ładowaniu z emulatora; to ograniczenie OSM, nie błąd aplikacji.

## Telefon: poprawki po teście na prawdziwym telefonie (2026-10-31, uwagi właściciela)

| Uwaga | Przyczyna w kodzie | Poprawka |
|---|---|---|
| Zegar bez sekund | pigułka kopiowała tekst `#clock` (`GG:MM:SS`) | kopia w pigułce obcina `:SS` (`replace(/:\d\d$/, "")`); zegar w pasku desktopu bez zmian |
| Przyciski przyspiesz/zwolnij jak na desktopie | na telefonie `#mdn` i `#mup` miały `display: none`, zostały tylko presety | po rozwinięciu „60×” drugi rząd to ◀ presety ▶ (mnożnik −1/+1, zakres 1–300 jak na desktopie) |
| Dotknięcie mapy ma zamykać arkusz | handler kliknięcia mapy ignorował puste trafienie | telefon: puste dotknięcie zamyka arkusz; gdy już zamknięty, kasuje zaznaczenie (jak Esc) |
| Po zaznaczeniu linku nie dało się go odznaczyć ani zwinąć ustawień | `showPanel` otwierał arkusz przy każdym wywołaniu, a przy zaznaczonym łączu panel odświeża się co 250 ms, więc arkusz otwierał się od nowa po każdym zamknięciu | otwarcie przeniesione do handlera kliknięcia mapy (raz, przy nowym wyborze); puste dotknięcie kasuje zaznaczenie |
| Napisy na dole kolidowały ze skalą i podpisem OSM | legenda, skala i atrybucja MapLibre leżały w tym samym rogu | atrybucja poza mapą: skrót „© OpenStreetMap” w karcie odtwarzacza (`#mattr`), pełny tekst na dole arkusza (`#attrfull`), kontrolka MapLibre schowana tylko na telefonie; skala 90 px; legenda tuż nad kartą odtwarzacza |

- Dowody (emulator Pixel, Chrome 124, strona z `scripts/web_build.py` na demo Kutno): pigułka „06:00 · 277 aut”; po dotknięciu auta i zamknięciu arkusza przyciskiem arkusz zostaje zamknięty po 3 s, a trasa auta nadal widoczna (przed poprawką otwierał się z powrotem); dotknięcie mapy zamyka arkusz; rząd ◀ 1× 10× 60× 300× ▶ widoczny; legenda i skala bez nakładania, atrybucja w karcie. Test `test_phone_css_keeps_deck_container` rozszerzony o skrót i pełny tekst atrybucji. Dla zgodności z licencją OSM pełny tekst „© OpenStreetMap contributors” pozostaje w arkuszu, a skrót jest stale widoczny w karcie.
- Nie sprawdzone: kasowanie zaznaczenia dotknięciem mapy testowane tylko na aucie/łączu w emulatorze z grafiką programową (wolne, bez pomiaru czasu reakcji); prawdziwy telefon po wdrożeniu poprawki (wymaga pusha i uruchomienia workflow przez właściciela).

## Roadmapa (stan 2026-10-31)

Zrobione: odtwarzacz okienkowy (kroki 1–6, P1–P5, A1–A7), wersja web na Pages, błyski aktywności, obciążenie linków (prędkość, natężenie), widok auta / drogi, układ na telefon z poprawkami.

Otwarte, w kolejności:
1. **Wydajność na telefonie (T2, uwaga właściciela: zwalnia przy wielu modelach 3D i budynkach).** Najpierw pomiar, potem poprawki; hipotezy do sprawdzenia (nie zmierzone):
   - budynki 3D rysowane w całości także w oddaleniu: ukrywać poniżej zoomu ok. 14 albo upraszczać (bez ścian bocznych) i ograniczyć do widocznego obszaru;
   - modele aut (mesh) przy dużej liczbie aut: przełączać na znacznik 2D powyżej progu liczby aut albo w oddaleniu (jest już przełącznik „modele 3D pojazdów”; czy domyślny stan na telefonie ma się różnić, do decyzji);
   - `devicePixelRatio` 2,6–3 na telefonie: ograniczyć rozdzielczość kanwy deck.gl (np. `useDevicePixels: 1.5`);
   - liczenie klatki w głównym wątku: pomiar czasu klatki i liczby obiektów (FPS na prawdziwym telefonie, nie na emulatorze z grafiką programową).
2. Krok 7: nowe tryby, PT, atrybuty osób.
3. Krok 8: test na zintegrowanej grafice (odłożony).
4. Telefon: układ poziomy, przeciąganie arkusza za treść, Safari na iPhonie (`backdrop-filter`, `100dvh`), pierwszy zoom dopasowany do ruchu a nie do całej sieci (dziś cała sieć mieści się w zoomie 8 na wąskim ekranie, auta są wtedy bardzo małe).

## Dokumenty o stylu interfejsu (2026-10-31, na polecenie właściciela)

- `docs/projekt/design_handoff_styl.md`: handoff dla następnego agenta (decyzje, tokeny, co stosować i czego nie, pułapki, testowanie, zapis researchu mobilnego; moodboard: `docs/projekt/mobile_moodboard.html`).
- `docs/projekt/prompt_design_desktop.md`: prompt i plan dla agenta, który zrobi research i moodboard dla desktopu i web na komputerze, z punktami STOP na pytania do właściciela. Kodowanie dopiero po wyborze z moodboardu.

## Desktop: audyt, research i moodboard (2026-10-31, kroki 0–3 promptu `prompt_design_desktop.md`)

- STOP 1 (decyzje właściciela): panel jako pływająca szklana wyspa (zwijana), odtwarzacz jako wyśrodkowana kapsuła max ok. 720 px, aplikacja i web na komputerze wyglądają identycznie, jeden układ pływający dla ≥ 701 px (węższa wyspa przy ≤ 1024 px).
- Audyt: zrzuty obecnego układu w 1440/1024/800 px (strona lokalna z `web_build.py` na demo Kutno, przeglądarka Claude Desktop). Zrzutu z WebView2 (`--smoke`) jeszcze nie robiłem.
- Research: `docs/research/wizualizer_design_desktop.md` (zweryfikowane vs z wiedzy własnej; wydajność szkła nad WebGL w WebView2 **niezmierzona**, tylko anegdoty).
- Moodboard: `docs/projekt/desktop_moodboard.html` (3 propozycje A/B/C, makiety nie zrzuty). Kod w `shell.html` bez zmian do wyboru (STOP 2).

## Desktop: układ pływających wysp (2026-10-31, wybór właściciela: wariant A)

- Decyzje po moodboardzie: wariant A; zegar w kapsule odtwarzacza na dole, bez sekund (pigułka `#mpill` na komputerze ukryta); sekcje panelu rozwijane jak w C, ale panel po prawej; wyspa zwijana; skróty klawiszowe widoczne; panel zaczynamy od szklanego.
- Zmiana w `shell.html`: blok `@media (min-width: 701px)` (stos `#mstack`, kapsuła `#bar` z `#dclk`/`#dkeys`, panel jako wyspa ze szkła `--glassp` wysuwana `transform`, sekcje `.sechd` + `data-sec` zwijane przez `.sec-off`, „Zaawansowane” domyślnie zwinięte, hover, `:focus-visible`, cele 32–40 px, szerokości `--pw`/`--cw` wg okna 300/560, 340/640, 360/720), zapas bez rozmycia (`@supports`, `prefers-reduced-transparency`, `prefers-contrast`). JS: lustro zegara bez sekund do `#dtime`, zwijanie sekcji, kliknięcie auta otwiera wyspę także na komputerze, kliknięcie pustej mapy zamyka ją przy ≤ 1024 px. Napisy EN w `i18n.py`. Telefon (≤ 700 px) bez zmian w regułach.
- Test: asercja `desk` w `window.py` zmieniona świadomie (pigułka i uchwyt ukryte, stos `flex`, panel i kapsuła `fixed`, szerokości zgodne z `--pw`/`--cw`); sprawdzenie „przycisk panelu” zastąpione sprawdzeniem wyspy (otwiera się w oknie, zwija poza oknem; stary przycisk „ukryj” jest ukryty). Nowy test `test_desktop_islands_layout`.
- Dowody: `pytest viz_player/tests -q` 131 passed; `--smoke` na demo Kutno w WebView2 `smoke OK ... mapa=1426x863 klient_vs_python_max=0.46 m blyski=215/4 linki_z_ruchem=2911`; strona lokalna (`web_build.py`, demo Kutno), przeglądarka Claude Desktop: 1440 px (wyspa 360 px, kapsuła 720 px), 1024 px (300/560, bez przewijania poziomego), sekcje zwijają się, zaznaczenie drogi otwiera wyspę; telefon 390 px: pigułka, stos, karta i arkusz jak wcześniej.
- Nie sprawdzone: zrzut z WebView2 (zrzut smoke wyszedł z innego okna, nie wolno go uznać za dowód), zamrożone exe (krok domknięcia), wydajność szkła nad WebGL (niezmierzona), kontrast na ortofotomapie, zachowanie `prefers-reduced-transparency` w WebView2, prawdziwy tablet.
- Zauważone poza zakresem (nie naprawiane): na telefonie `#attrfull` (pełna atrybucja) nie ma `order`, więc w arkuszu jest na górze, nie na dole, jak opisano; zrzut `smoke.png` z `grab.window_png` potrafi złapać obce okno.

### Poprawki po obejrzeniu przez właściciela (2026-10-31)

- Uwagi (zrzuty właściciela): po prawej miało być więcej opcji jak w wariancie C; wyspa ma sięgać do samego dołu; legenda do górnego prawego rogu; w oknie prawie kwadratowym elementy źle się wyrównywały (kapsuła na środku okna, wyspa nie sięgała dołu).
- Zmiana: szyna po prawej z ikonami sekcji (`#mstack [data-go]`, otwierają wyspę na jednej sekcji, ponowne kliknięcie zamyka, aktywna świeci); wyspa `top/bottom: 16px` na lewo od szyny; zmienna `--bo` (szerokość zajęta przez otwartą wyspę, `body:has(#panel.open)`) przesuwa i zwęża kapsułę i legendę; legenda u góry na lewo od szyny; skala przeniesiona w lewy dolny róg nad kapsułę.
- Dowody: `pytest` 132 passed, `--smoke` OK (jak wyżej); przeglądarka 1230×1000: wyspa 16–984 px (do dołu), kapsuła 91–731 px mieści się na lewo od wyspy (822 px), legenda 507–754 px u góry, szyna 1173–1214 px.
- Nie sprawdzone: ikony sekcji w WebView2 (smoke ich nie klika), skala i legenda przy bardzo wąskim oknie (701–800 px) z otwartą wyspą.

### Legenda i skala; trzy warianty prawej strony (2026-10-31, uwagi właściciela)

- Uwagi: legenda ze złej strony (ma być w lewym górnym rogu), skala „dziwnie”, po wysunięciu panelu zostaje pusta szpara po prawej; kapsuła nie animuje się przy wysuwaniu panelu (do polerki).
- Zrobione: legenda i skala mapy w jednym szklanym polu w lewym górnym rogu (skala przenoszona do `#legend` w `bootMap` tylko na komputerze). Dowód: przeglądarka 1440×900, `#legend` 16,16 (248×54 px) zawiera skalę „5 km”; pytest 132 passed.
- Warianty prawej strony (1 mało ikon i panel pod szyną, 2 dużo ikon i panel pod ikonami, 3 pasek poziomy w rogu): makieta `docs/projekt/desktop_prawa_strona.html`, kod po wyborze właściciela.

### Prawa strona: wariant 1 (2026-10-31, decyzja właściciela)

- Decyzja: wariant 1 z makiety. Pastylka z trzema ikonami (3D, dopasuj, ustawienia) jest zawsze w prawym górnym rogu; panel wysuwa się pod nią do dołu i prawej krawędzi. Bez ikon sekcji, wszystkie sekcje są w panelu (zwijane nagłówkami). To zastępuje szynę z ikonami sekcji z wpisu wyżej.
- Zmiana (`viz_player/shell.html`): usunięte przyciski `data-go` i `goSec`; `#panel` `right: 16px; top: 148px; bottom: 16px`; `--bo = --pw + 32px`; test `test_desktop_rail_and_island_geometry` pilnuje nowego układu.
- Dowody: `pytest` 132 passed; przeglądarka 1440×900 (panel otwarty): pastylka 1382–1424 × 16–138, panel 1064–1424 × 148–884, kapsuła 164–884 × 778–884, legenda 16,16. Nie uruchomiono `--smoke` po tej zmianie.
- Zostaje do polerki: animacja kapsuły przy wysuwaniu panelu, okno prawie kwadratowe i 701–800 px, exe.

### Polerka i zamknięcie designu desktopu (2026-10-31)

- Zrobione: kapsuła odtwarzacza animuje `right` i `width` razem z wysuwaniem panelu (`.32s`, ta sama krzywa); smoke znał skalę jako osobny element, więc po przeniesieniu jej do legendy zgłaszał FAIL „skala zasłonięta przez legendę” — sprawdzenie uwzględnia teraz skalę w legendzie (na telefonie nadal osobno).
- Dowody: `pytest` 132 passed; `--smoke` z kodu na `g1r8_25pct_s4711`: `smoke OK n=729 ... mapa=1426x863 klient_vs_python_max=0.46 m budynki3D=83617 blyski=215/4 linki_z_ruchem=2911`. Okno 760 px z otwartym panelem (przeglądarka, bez przejść): kapsuła 16–412, panel 444–744, bez nakładania. Paczka lokalna `scripts\viz_build.bat` zbudowana; exe z PATH `System32;Windows;...\WindowsPowerShell\v1.0` i pustym `EASY_MATPLAYER_DATA`: `smoke OK` (te same liczby), exit 0.
- Uwaga: pierwsza próba exe z PATH bez katalogu PowerShella dała FAIL — zrzut smoke (`grab.py`) woła `powershell` z PATH. To dotyczy tylko zrzutu w trybie smoke, nie zwykłego uruchomienia (nie sprawdzone osobno).
- Nie zmierzone: koszt szkła (`backdrop-filter`) nad WebGL w klatkach, kontrast na ortofotomapie, `prefers-reduced-transparency` w WebView2, tablet na prawdziwym urządzeniu; kliknięcie ikon pastylki w WebView2 poza przeglądarką.
- Poza zakresem (tylko zapisane): telefon, `#attrfull` bez `order` (pełna atrybucja u góry arkusza); `grab.window_png` może złapać cudze okno o tym samym tytule i smoke zapisuje `smoke.png` w folderze runu.
- Push, `web_pages.yml` i wydanie robi właściciel.

## Ortofoto GUGiK przez WMTS i własne usługi w web (2026-10-31)

- Objaw (zgłoszenie właściciela): ortofotomapa ładuje się wolno. Przyczyna: warstwa używała dynamicznego WMS GetMap (`WMS/StandardResolution`), który renderuje każdy kafelek na żądanie.
- Pomiar curlem, okolice Kutna: WMS HighResolution 0,2–0,65 s na kafelek, a przy 12 kafelkach po 6 równolegle dwa trwały 3,4 s i 4,5 s (razem 4,7 s). Adres WMS StandardResolution zwrócił wtedy 404 (zapis w `wizualizer_test_drugi_komputer.md`: serwer bywa chwilowo niedostępny). WMTS StandardResolution, kafelki gotowe: 40–110 ms na zoomach 10, 14, 17 i 19, `Cache-Control: max-age=2592000`, `Access-Control-Allow-Origin: *`.
- Zmiana: `WEB_BASE` w `shell.html` bierze kafelki z `PZGIK/ORTO/WMTS/StandardResolution` (KVP, `TILEMATRIXSET=EPSG:3857`, warstwa `ORTOFOTOMAPA`, wiersz = `{y}` jak w XYZ). Testy: `pytest` 132 passed (żaden nie dotyka tego adresu). **Nie sprawdzone w oknie ani w smoke**: warstwy nie otworzyłem w aplikacji ani na stronie, zmierzone są tylko odpowiedzi serwera.
- Własne WMS/WMTS/XYZ w web nadal nie ma (decyzja właściciela z 2026-10-26). Przeszkody techniczne zapisane w `wizualizer_web.md`; żadna nie jest nie do ominięcia, ale CORS zależy od cudzego serwera.
- Ścieżka ręczna (okno „dodaj WMS”) nadal pobiera kafelki dynamicznym WMS, jeśli użytkownik wpisze adres WMS; WMTS jest szybszy.

## Ekran ładowania w web i równoległe pobieranie (2026-11-02)

- Decyzje właściciela (pytania z `handoff_scalenie_web_desktop.md`): proj4js z listą wbudowaną (4326, 3857, 2180, 3416, 25832); usługi w web zapisywane w `localStorage`; pierwszy etap usług tylko EPSG:3857/4326, reszta „tylko w aplikacji”; **pasek ładowania z etapów i liczby plików**; workflow Pages zostaje ręczny. Kolejne kroki handoffu (host, usługi w web, proj4js) jeszcze nie ruszyły.
- Zrobione (tylko tryb web, w aplikacji nakładki nie ma): nakładka `#loading` w `shell.html` (tytuł scenariusza z `scenarios.json`, etap, `<progress>`), znika po `map.load` albo od razu przy błędzie (`boot.error`, brak WebGL2, wyjątek). Etapy: „Sieć drogowa”, „Budynki 3D”, „Ruch pojazdów”, „Mapa” (EN w `i18n.EN`, więc idą w `boot.en.json`). Pasek = ukończone pliki / 17 znanych (boot + 3 linki + 5 budynków + manifest, osoby, ślady + 2 porcje; liczba porcji start bywa większa, pasek przycięty do 100%).
- Pobieranie: pliki linków, krzywych i budynków oraz `persons` + `tracks` w `Engine.load` idą teraz równolegle (`Promise.all`) zamiast sekwencyjnie.
- Dowód (lokalny serwer statyczny, strona zbudowana `scripts/web_build.py` z Kutna 25%, ramka z `player/?run=demo-kutno`): nakładka przechodzi `0/1 → 4/17 → 8/17 → 12/17 → 17/17`, etapy w kolejności, potem znika (~0,4 s fade), `drawError` puste, `mapReady` true.
- **Nie zmierzone:** czas na prawdziwych Pages (lokalny serwer odpowiada w ~80 ms, więc czy zrównoleglenie skraca start przez sieć, nie wiadomo), rozmiary i kompresja `.bin`, wersja angielska nakładki w przeglądarce (tłumaczenie testowane tylko w `test_i18n`), telefon.
- Testy po zmianie: `pytest viz_player/tests -q` 133 passed (132 + test etapów); smoke z kodu na Kutnie 25%: `smoke OK n=729 … klient_vs_python_max=0.46 m budynki3D=83617 blyski=215/4 linki_z_ruchem=2911` (jak w linii bazowej). Exe nie budowałem (zmiana nie dotyka paczki poza kopią `shell.html`/`engine.js`), więc **smoke exe nie uruchomiony**.

## Warstwa hosta w `shell.html` (2026-11-02, krok 1 handoffu scalenia)

- Zrobione: obiekt `host` (zaraz po `WEB`/`BASE`) jest jedynym miejscem, które zna `window.pywebview`: `host.api()`, flagi `canOpenRun`, `canOsmFile`, `canOgc`, `canRaster`, `canDescribe` i metoda `host.setLanguage(code)` (web: `localStorage` + reload; aplikacja: `runBusy` → `set_language`). Funkcje pytają o flagi zamiast o `WEB`: `refreshPanel` (`canDescribe`), przełącznik języka, `osm-pick`, `openrun`, `svcApi` (`canOgc`).
- Widoczność kontrolek nie idzie już z `body.web`, tylko z klas `no-openrun`, `no-osm`, `no-ogc`, `no-raster`, `no-adv` ustawianych z flag. Wynik w web jest taki sam jak wcześniej, ale kolejny krok może włączyć `canOgc` bez zmian w CSS (i osobno ukryć `#img-add` przez `canRaster`).
- Zostają `WEB`-owe miejsca, które są funkcjami tylko strony (nie hostem): ścieżka danych (`BASE`, `boot.<lang>.json`), podkłady `WEB_BASE`, atrybucja, ekran ładowania.
- Dowód web (lokalny serwer, strona z Kutna 25%): klasy `web no-openrun no-osm no-ogc no-raster no-adv`; `#openrun`, `#osm`, `#svc`, `#img-add` i nagłówek „Zaawansowane” ukryte, `#webbase` widoczny; `drawError` puste, `mapReady` true; kliknięcie „English” zapisało `mapyAnalizyLang=en`, strona po reloadzie ma `lang=en` i przycisk „Polski”.
- **Nie sprawdzone ręcznie w oknie aplikacji poza smoke** (smoke z kodu sprawdza DOM i klienta, wyniki niżej).
- Testy po kroku 1: `pytest` 133 passed; smoke z kodu na Kutnie 25%: `smoke OK n=729 … klient_vs_python_max=0.46 m budynki3D=83617 wms_kafelki=24 blyski=215/4 linki_z_ruchem=2911` (jak w linii bazowej). Exe nie budowany.

## Własne usługi WMS / WMTS / XYZ w web, etap 1 (2026-11-02, krok 2 handoffu)

- Decyzja właściciela (2026-11-02) **zastępuje** wpis z 2026-10-26 „własnych WMS w web nie ma”: serwer bez `Access-Control-Allow-Origin` to problem serwera, bez proxy; wymagany jest tylko czytelny komunikat.
- Zrobione: `viz_player/ogc_web.js` (JS, bez DOMParsera: mały parser XML) = odpowiednik `ogc.py`: GetCapabilities WMS i WMTS, wybór warstwy, adres kafelka WMS (3857 i 4326 z kolejnością osi), WMTS (KVP i REST, siatka 3857 256 px), XYZ (`{s}`, `{-y}`). `createWebOgc(storage)` ma te same metody `ogc_*` i kształty wyników co `Api` w `window.py`, więc panel usług, dialog i protokół `ogc://` działają bez rozgałęzień: `host.ogc()` zwraca `Api` (aplikacja) albo `OgcWeb` (web), `canOgc` jest true w obu. Lista usług w `localStorage` (`easyMatplayerServices`, w try/catch: zablokowany albo pełny storage nie psuje usług).
- Błędy (zasada „nie udawaj obserwacji”): układ spoza 3857/4326 → warstwa szara z „tylko w aplikacji”; http na stronie https → osobny komunikat; błąd `fetch` → „serwer nie odpowiada albo nie wysyła nagłówka CORS” (przeglądarka nie odróżnia tych przyczyn, więc zdanie nie twierdzi, która); błąd kafelków pokazany pod nazwą usługi w panelu (także w aplikacji). Adres tylko http/https, nazwy warstw wstawiane jako tekst.
- Pliki: `ogc_web.js` dochodzi do `site.py`, `easy-matplayer.spec` i `scripts/web_build.py` (jak `engine.js`). Teksty EN w `i18n.EN`.
- Testy: `test_ogc_web.py` (5) uruchamia `ogc_web_check.js` pod node na fixturach z `test_ogc.py` i porównuje z `ogc.py`: warstwy i układy, spec WMS/WMTS/XYZ, adresy kafelków (BBOX liczbowo), błędy, encje XML, host (connect/add/list/set/tile/remove, zepsuty storage). Pomijany bez node.
- Dowód w przeglądarce (strona z Kutna 25%, lokalny serwer, prawdziwy GUGiK): „Zaawansowane” z panelem usług widoczne, „otwórz run”, plik OSM i „dodaj obraz” ukryte; GetCapabilities WMTS GUGiK sparsowane (1 warstwa ORTOFOTOMAPA, EPSG:3857); po „dodaj warstwę” 35 kafelków `GetTile` i widoczna ortofotomapa pod ruchem; po odświeżeniu usługa wraca z `localStorage`. Serwer KIEN (bez CORS) i XYZ na example.org dały komunikat CORS (w wierszu usługi), zapis nie zawiera pola `err`.
- Przyczyna padającego smoke (sesja sprzed tej poprawki, sekwencyjnie, ten sam profil WebView2): statyczny `<script src="ogc_web.js">` był też w oknie, choć plik jest klientem strony, a kafelki aplikacji liczy Python. HEAD 8/8, tag zakomentowany 4/4, jednolinijkowy plik pod tym samym tagiem 1/4, prawdziwy plik 2/16. Każda porażka była w innym późnym kroku (zostawało 277 aut zamiast 729, wyspa, „cały obszar”, modele, panel). Jedna krótka sonda z prawdziwym Api i trybem prywatnym przy włączonym tagu narysowała 729 aut i nie zgubiła skryptów, więc samego mostu nie powtórzono; z porównania zostaje dodatkowy request przy starcie parsera.
- Poprawka: `ogc_web.js` jest dokładany tylko przy `?run=`, równolegle z plikami runu. `createWebOgc` kończy obietnicę, a `bootMap()` startuje dopiero po niej. Test `test_desktop_window_does_not_load_the_web_ogc_client` trzyma ten kontrakt (plik nie jest statycznym tagiem, powstaje w `if (WEB)`, mapa czeka).
- Dowód po poprawce (2026-11-03): `pytest viz_player/tests -q` 139 passed. Jeden smoke z kodu na Kutnie 25% (`g1r8_25pct_s4711`): `smoke OK n=729 bez_tlo=446 zegar=07:56:30 mapa=1426x863 klient_vs_python_max=0.46 m budynki3D=83617 otwarcie_runu=brak wms_kafelki=24 blyski=215/4 linki_z_ruchem=2911`. Osobno strona `shell.html?run=probe` z lokalnego serwera: obietnica klienta spełniona (`ogc_list` jest funkcją), plik doszedł jako skrypt strony.
- **Nie sprawdzone:** komunikat „https/http” w przeglądarce (tylko test pod node; lokalny serwer jest http), WMS 4326 na prawdziwym serwerze, wersja angielska komunikatów w przeglądarce, telefon, serwery z gorszym XML-em niż fixtury (mały parser nie zna np. DOCTYPE z podzbiorem wewnętrznym), exe po zmianie (`site.py`/`spec` dostały nowy plik, **smoke exe nie uruchomiony**).
- Dalej (etap 2): proj4js z listą wbudowaną (4326, 3857, 2180, 3416, 25832) i przeliczanie kafelków na canvasie.

## Pasek ładowania w web (2026-11-03)

- Zrobione (tylko tryb web, w aplikacji nakładki nie ma): ekran `#loading` ma wygląd ze strony „Łódź godzina po godzinie”. Tokeny (`--accent: #0a84ff`, `--fill`, `--solid`, `--ink`) są tylko na tej nakładce. Zamiast `<progress>` jest pasek wypełniany na niebiesko i procent z liczby pobranych plików. Zdania etapu („Ładujemy Twoją mapę…”, sieć, budynki, pojazdy, „Otwieramy mapę…”) zmieniają się co 2,4 s: stare schodzi w dół i znika, nowe wchodzi od dołu. `prefers-reduced-motion` wyłącza ruch. Po sukcesie pasek dochodzi do 100% i nakładka gaśnie; przy błędzie (brak WebGL2, `boot.error`, wyjątek) znika od razu, żeby nie zasłaniać komunikatu. Leży nad odtwarzaczem (`z-index` 800, pasek gracza ma 700). Teksty EN w `i18n.EN`, więc idą w `boot.en.json`. Dwa pierwsze zdania mają też krótką kopię w JS, bo widać je, zanim przyjdzie słownik.
- Dowód: `pytest viz_player/tests -q` 138 passed. Okno WebView2, `player/?run=demo`, `boot.pl.json` oddany po 4,2 s: „Ładujemy Twoją mapę…”, tytuł „Kutno, poranek” z `scenarios.json`, pasek `rgb(10, 132, 255)` na torze `rgba(118, 118, 128, 0.28)`, 0%. Przy zmianie zdania klasa `out`, przesunięcie w dół (ty 2 → 20 px) i krycie 0,90 → 0,005; „Rozkładamy sieć drogową…” startuje z dołu (ty 18 px, krycie 0,10) i staje na miejscu, pasek 11%. Po przełączeniu na angielski, jeszcze przed słownikiem: „Loading your map…”, tytuł „Kutno, morning”. Punkt nad odtwarzaczem trafia w `#loading`.
- **Nie sprawdzone:** `prefers-reduced-motion` w oknie (ta maszyna ma `reduce: false`), telefon (ten sam CSS; widok 1100×720), prawdziwe GitHub Pages, smoke na runie (w tym katalogu nie ma `output/g5r7b_25pct_s4711`), exe.

## Berlin i Kelheim na stronie (W6, 2026-12-02)

- Decyzja właściciela (2026-12-02): Kelheim (CC BY-NC 4.0) trafia na stronę. Strona jest niekomercyjna, a autor i licencja są przy karcie. Ta decyzja zastępuje zdanie „Kelheim nie trafia na stronę” z 2026-10-26.
- MATSim nie był liczony: gotowe wyniki TU Berlin (Berlin v6.4 1% `013.output_*`, Kelheim v3.0 10%). `web_pages.yml` pobiera je z SVN, przepakowuje `.xml.gz` do `.zst` i bierze wycinek OSM z Geofabrik (`<run>/osm.pbf`, który `web_build.py` przekazuje do budynków). Nowe pole `bounds` w `scenarios.json` ustawia widok startowy, bo obie sieci mają kolej dalekobieżną w całych Niemczech.
- Naprawy wyszły dopiero na tych runach: (1) `viz_index.field` trafiał `y="` w końcówce `facility="` (Berlin się nie otwierał), teraz szuka ze spacją; (2) czynność bez `x`/`y` w evencie (część czynności w Berlinie) dostaje środek swojego linku zamiast błędu; (3) typy dróg `highway.primary|railway.tram` → `primary` (`road_type`), bez tego kolor dróg OSM pokazywał wszystko jako „inna”; (4) kierowcy `pt_*` mają klasę „transport publiczny” (wcześniej 70–78 tys. kursów było w „inne”), `person`/`freight` mają polskie nazwy.
- Smoke może działać poza ekranem: `EASY_MATPLAYER_SMOKE_OFFSCREEN=1` (okno na -20000,-20000; minimalizacja wstrzymałaby rysowanie). Poza ekranem nie działa zrzut (`zrzut=nieudany`), reszta kroków tak. Krok OSM smoke przyjmuje komunikat „brak budynków w obszarze sieci” dla runu spoza Kutna (plik testowy to Kutno).
- Dowód: `pytest viz_player/tests -q` 147 passed. Smoke poza ekranem: Kutno (`run_do_testu`) `smoke OK n=728 klient_vs_python_max=0.72 m budynki3D=83617 linki_z_ruchem=2863`, to samo na czystym `HEAD` (0,17 m, bez budynków). Wcześniejszy FAIL „tylko drogi 2766/2863” nie powtórzył się w żadnym przebiegu. Kelheim 10%: `smoke OK n=3439 bez_pt=987 klient_vs_python_max=0.19 m linki_z_ruchem=16163`. Berlin 1%: `smoke OK n=5065 bez_pt=2114 klient_vs_python_max=0.25 m budynki3D=535903 linki_z_ruchem=30712`.
- Strona zbudowana lokalnie (`web_build.py`): Berlin 369 MB (134 901 przejazdów: auta 53 340, truck 2 944, freight 511, PT 78 106), Kelheim 10% 249 MB (auta 39 266, freight 724, PT 70 057), największy plik 32 MB. W przeglądarce: lista z dwiema kartami, oba odtwarzacze otwierają się w dobrym miejscu.
- Czerwone (0 km/h) pojazdy w Berlinie o 06:00 to głównie PT na przystankach (1 365 z 2 048 stoi), a z aut osób stoi 21 z 245.
- **Nie sprawdzone:** budowa na GitHub Actions i wdrożenie Pages (push i uruchomienie robi właściciel), czas ładowania z Pages, Kutno na stronie po przebudowie indeksu (zmienił się skrót `viz_index.py`).

## Ruch aut jak w QSim (2026-12-02)

- Zgłoszenie właściciela: na Berlinie i Kelheimie „dużo samochodów zmienia prędkość i kierunek jakby w jednym momencie”. Dwie przyczyny. (1) Klient interpolował pozycję liniowo od wjazdu do wyjazdu z linku, więc auto, które w QSim stało w kolejce, pełzło po całym linku. W wycinku Berlina 13% przejazdów linku trwa ponad 1,2 × czas swobodny. (2) Pojazdy PT ruszają z przystanków w pełnych minutach: w sekundzie :01 jest 12 473 zmian prędkości, mediana innych sekund to 51. To dane z rozkładu MATSim, nie błąd klienta; auta osób nie mają tego wzoru.
- Zmiana (1): `viz_index.queue_knots` dokłada węzeł kolejki (`knot_len = -1`), gdy wyjazd z linku jest późniejszy od przejazdu z prędkością swobodną o ponad 2 s. Auto jedzie z `freespeed` do swojego miejsca w kolejce: koniec linku minus 7,5 m × liczba aut, które dojechały wcześniej i jeszcze stoją na tym linku. Potem stoi do wyjazdu. To przybliżenie wizualne, nie powtórka QSim (nie zna pojemności wyjazdu ani `PassingQ`). `viz_engine.py` i `engine.js` liczą prędkość węzła kolejki z odległości, a statystyki linku biorą wjazd sprzed węzła kolejki. `viz_export` dokłada ten wjazd do porcji.
- Poprawka przy okazji: pywebview przy `private_mode=False` zawsze brał port 42001, więc drugie okno pokazywało stronę pierwszego (smoke padał na wszystkich runach, gdy było otwarte okno porównawcze). `window.http_port()` bierze 42001, a gdy zajęty, wolny port.
- Dowód: `pytest viz_player/tests -q` 149 passed (nowe: `test_queue_knots_drive_at_freespeed_then_queue`, `test_http_port_falls_back_when_busy`; `test_pick_vehicle_then_link` zmieniony na ruch QSim). Smoke poza ekranem, z otwartym drugim oknem programu: Kutno `smoke OK n=728 klient_vs_python_max=0.72 m linki_z_ruchem=2863`, Kelheim 10% `smoke OK n=3439 klient_vs_python_max=0.19 m linki_z_ruchem=16163`, Berlin 1% `smoke OK n=5065 klient_vs_python_max=0.25 m linki_z_ruchem=30712` (pierwszy przebieg Berlina padł na kroku usuwania usług WMS, drugi przeszedł; krok klika trzy razy co 0,4 s). Strona lokalnie: Berlin 412 MB, Kelheim 275 MB (było 369 i 249).
- **Nie sprawdzone:** porównanie z Simunto Via na ekranie (w tej sesji nie było sterowania pulpitem), wdrożenie Pages po zmianie.

## Bez postojów w polu: kolejka tylko na skrzyżowaniach (2026-12-02)

- Zgłoszenie właściciela: w Kutnie auto `o1465011_38` nagle staje na drodze i po chwili rusza. Przyczyna w zmianie „Ruch aut jak w QSim” wyżej, nie w MATSim. Auto jedzie ok. 24 s za ciężarówką `h2934227590000f_3890128470001f_2` i zjeżdża z każdego linku dokładnie 24 s po niej: przy próbce 25% droga 1500 poj./h przepuszcza auto co 9,6 s, a ciężarówka ma pce 2,5. Na odcinku `2886499550008f` (1155 m, 90 km/h) MATSim daje 52 s zamiast 46 s. Węzeł kolejki stawiał auto na końcu linku na 6 s, a koniec linku to tu zwykły podział OSM na prostej. W runie demo Kutna takich postojów bez auta z przodu było 165 949 z 215 348 (77%, mediana 4,8 s), z czego 148 828 na węzłach bez skrzyżowania.
- Poprawka: węzeł kolejki tylko tam, gdzie link kończy się skrzyżowaniem (`end_junction` z `viz_index.junction_ends`: więcej niż dwóch sąsiadów węzła). Na kontynuacji drogi auto jedzie równo przez cały link. Opis modelu, stałe i sposób powrotu do ruchu liniowego: `docs/research/wizualizer_odtwarzacz.md`, sekcja „Ruch po linku”.
- Dowód: najpierw testy (`test_no_queue_stop_where_the_road_just_continues`, `test_junction_ends_counts_neighbour_nodes`; oba padały przed kodem), potem kod. `pytest viz_player/tests -q` 151 passed. `test_pick_vehicle_then_link` wrócił do oczekiwań sprzed zmiany QSim, bo sieć testowa to prosta droga bez skrzyżowań. Run demo Kutna: 47 788 węzłów kolejki, wszystkie na skrzyżowaniach. `o1465011_38` rano ma 6 postojów zamiast 17 linków z opóźnieniem. Smoke poza ekranem: Kutno `smoke OK n=728 klient_vs_python_max=0.72 m linki_z_ruchem=2863`, Kelheim 10% `smoke OK n=3439 klient_vs_python_max=0.19 m linki_z_ruchem=16163`, Berlin 1% `smoke OK n=5065 klient_vs_python_max=0.25 m linki_z_ruchem=30712`.
- **Znane ograniczenie:** auto nadal staje na skrzyżowaniu, gdy przed nim nikt nie stoi, a opóźnienie to tylko odstęp próbki (np. `o1465011_38` 6 s na `2886499550008f`, gdzie do drogi 90 km/h dochodzi boczna). **Nie sprawdzone:** wygląd na stronie po wdrożeniu.

## Ciężarówki bez fałszywych postojów: prędkość maksymalna pojazdu (issue #1, 2026-12-02)

- Zgłoszenie właściciela: `h1885522040087f_4918991020015f_30` po wjeździe na A1 o 8:27 stoi kilka sekund. W eventach MATSim nie ma postoju: każdy link od 30396 do 30460 s ciężarówka przejeżdża w `długość / 22,2222 m/s` (80 km/h, `maximumVelocity` typu `ciezki`), zaokrąglonym w górę do sekundy. Pętla reprodukcji: indeks demo Kutna (13 s) dawał jej postoje 30441–30445 s na `1893100530003f` i 30454–30460 s na `2915802320003f`.
- Główna przyczyna: `queue_knots` liczyło przejazd swobodny jako `length / freespeed`, a QSim liczy `length / min(freespeed, maximumVelocity pojazdu)`. Wizualizer nie czytał `output_vehicles.xml.zst`, więc nie znał limitu ciężarówek. Na linku 133 km/h ciężarówka „powinna” przejechać 244 m w 6,6 s, a jechała 11 s. Różnica ponad 2 s dawała węzeł kolejki przed skrzyżowaniem. W demo Kutna 24 695 z 47 788 postojów (52%) było takich. Ciężarówki miały 5,5 postoju na przejazd, osobowe 1,1. Zawyżone było też miejsce w kolejce innych aut na tym samym linku. W Berlinie v6.4 to samo dotyczy `heavy40t`, `medium18t` i `light8t` (22,22 m/s) oraz dostawczych (38,89 m/s). Kelheim nie ma typów z limitem.
- Poprawka: `viz_index.read_vehicle_vmax` czyta id pojazdu → `maximumVelocity` jego typu, `queue_knots(..., track_vmax)` bierze `min(freespeed, vmax)`, a `vehicles_sha256` jest w `meta.json` i w kluczu `viz_export`. Brak pliku daje ostrzeżenie w `viz/index.log` i zachowanie jak dotąd. `scripts/viz_make_demo.py` wymaga `output_vehicles.xml.zst`, a `web_pages.yml` pobiera go dla Berlina i Kelheim. Opis modelu: `docs/research/wizualizer_odtwarzacz.md`, sekcja „Ruch po linku”.
- Dowód: najpierw testy (`test_no_queue_stop_for_vehicle_at_its_own_max_speed`, `test_read_vehicle_max_speeds`; oba padały przed kodem), potem kod. `pytest viz_player/tests -q` 153 passed. Demo Kutna z plikiem pojazdów z `g1r8_25pct_s4711` (te same eventy): 23 093 węzły kolejki, ciężarówek bez opóźnienia względem 80 km/h 0 (było 24 695). `h1885522040087f_4918991020015f_30` ma 1 postój zamiast 4. Został postój 30046–30049 s na `2908981310003f` (358 m): swobodnie 16,1 s, w MATSim 19 s, czyli prawdziwe czekanie w QSim. Smoke poza ekranem, Kutno: `smoke OK n=729 klient_vs_python_max=0.46 m linki_z_ruchem=2911`.
- **Do zrobienia przy wdrożeniu:** zip demo Kutna w wydaniu `viz-v0.1.0` nie ma `output_vehicles.xml.zst`. Do czasu przebudowy demo (`viz_make_demo.py`) i podmiany zipa strona dla Kutna działa po staremu, z ostrzeżeniem w logu. **Bez zmian:** kolor „prędkość” linków (`engine.js loadValues`, prędkość / freespeed) nadal pokazuje ciężarówkę 80 km/h na autostradzie jako ruch spowolniony do 60%. To osobna decyzja.

## Bez postojów na przepustowość próbki: auto za liderem zwalnia (2026-12-03)

- Zgłoszenie właściciela: `t1002044_1002052_2` o 7:07 staje na pustej drodze. Tym razem opóźnienie jest w MATSim: link `2394535580004f` (184 m, 90 km/h, 1 pas, 1500 poj./h) swobodnie trwa 7,4 s, a w eventach 13 s. Z tego linku auta wyjeżdżają co 9–10 s (25614, 25627, 25636, 25646, 25655, 25665), czyli z przepustowością próbki 1500 × 0,25 = 375 poj./h, jedno auto co 9,6 s. Poprzednie auto wyjechało o 25655, nasze dojechało do końca o 25659 i czekało do 25665, choć przed nim nikogo nie było.
- Główna przyczyna: QSim przy próbce 25% wypuszcza z linku jedno auto na odstęp przepustowości (pce poprzednika × 3600 / (capacity × 0,25)). Auto, które dojedzie wcześniej, czeka na końcu linku. Wizualizer rysował to wiernie, tak jak oficjalny podgląd MATSim (`QueueAgentSnapshotInfoBuilder`, styl `queue`). W demo Kutna 17 854 z 23 093 postojów (77%) było takich: samotne auto, wyjazd dokładnie jeden odstęp za poprzednim. 4 713 to auta za innym autem, a 526 to samotne auta z dłuższym czekaniem.
- Źródła: kod `QueueAgentSnapshotInfoBuilder` (matsim.org/doxygen), wątek z FAQ MATSim (OTFVis i Via interpolują pozycję między wjazdem i wyjazdem), MUM 2025 o skalowaniu przepływu w próbce (900 poj./h przy 10% to auto co 40 s).
- Poprawka (`viz_index.queue_knots`, `follows_flow_headway`): auto nie staje, gdy nikt nie stoi przed nim, wyjeżdża najwyżej jeden odstęp przepustowości za poprzednim i nikt nie dojeżdża do końca linku, zanim wyjedzie. Wtedy jedzie równo przez cały link, jak za liderem w stałym odstępie. Trzeci warunek dodałem po kontroli: bez niego auto stojące w kolejce mijało na rysunku auto jadące przed nim równo (1 200 przypadków). `read_vehicles` czyta też pce, a `flowCapacityFactor` pochodzi z `output_config.xml`. Opis modelu: `docs/research/wizualizer_odtwarzacz.md`, sekcja „Ruch po linku”.
- Dowód: najpierw test `test_lone_car_behind_flow_headway_slows_down_instead_of_stopping` (lider, ciężarówka pce 2,5, brak configu, kolejka dwóch aut; padał przed kodem), potem kod. `pytest viz_player/tests -q` 154 passed. Demo Kutna: 6 861 postojów (było 23 093), `t1002044_1002052_2` bez postoju o 7:07. Wyprzedzenia na rysunku (auto z postojem mija auto, które wjechało przed nim i jest jeszcze na linku): 44, przed zmianą 127; to przejazdy z `PassingQ`. Smoke poza ekranem, Kutno: `smoke OK n=729 klient_vs_python_max=0.46 m linki_z_ruchem=2911`.
- **Ograniczenie:** auto na czele prawdziwej kolejki nadal czeka na przepustowość na pustym skrzyżowaniu (1 622 postoje). Przy próbce 1% (Berlin) odstęp przy 1500 poj./h to 240 s, więc prawie każde samotne opóźnienie rysuje się jako wolna jazda.

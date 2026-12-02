import json
from pathlib import Path

import pytest

import viz_buildings

from viz_player import check as chk
from viz_player import player as pl

from . import fixture as fx

REAL_FIND_PBF = viz_buildings.find_pbf  # conftest podmienia find_pbf na None; ten test chce prawdziwe szukanie


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    rows = [
        fx.act("actend", "r2", 23000, "l0", 0, "home"),
        *fx.leg("r2", 23000, 23100),
        fx.act("actstart", "r2", 23100, "l0", 100, "work"),
        *fx.leg("t2", 21600, 21620),
        *fx.leg("h2", 23040, 23060),
        *fx.leg("r2b", 30000, 30010),
        *fx.trip("c1", 1000, acts=False),
        *fx.trip("o1", 2000, acts=False),
        *fx.trip("t9", 3000, acts=False),
    ]
    return fx.write_run(tmp_path_factory.mktemp("player") / "mini", rows)


@pytest.fixture
def player(run_dir):
    p = pl.Player()
    p.open(run_dir, remember=False)
    assert not p.error
    return p


def wgs(p, x, y=0.0):
    lon, lat = p.fwd.transform(*fx.world(x, y))
    return float(lat), float(lon)


def test_clock_and_labels():
    assert pl.clock(pl.START) == "06:00:00" and pl.clock(28591) == "07:56:31"
    assert pl.clock(30 * 3600 + 12 * 60) == "30:12:00" and pl.clock(-5) == "00:00:00"
    assert pl.sample_label(0.25) == "0,25" and pl.sample_label(None) == "brak"


DAY = [
    {"t": 100.0, "kind": "actend", "type": "home"},
    {"t": 200.0, "kind": "actstart", "type": "work"},
    {"t": 500.0, "kind": "actend", "type": "work"},
    {"t": 600.0, "kind": "actstart", "type": "home"},
]


def test_schedule_axis():
    got = [(s["label"], s["t0"], s["t1"], s["on"]) for s in pl.schedule(DAY, 0, 800, [(100, 200), (500, 600)], 550)]
    assert got == [
        ("home", 0.0, 100.0, False), ("jazda", 100.0, 200.0, False), ("work", 200.0, 500.0, False),
        ("jazda", 500.0, 600.0, True), ("home", 600.0, 800.0, False),
    ]


def test_schedule_squeezes_stays():
    squeezed = pl.schedule(
        [
            {"t": 300.0, "kind": "actend", "type": "home"},
            {"t": 900.0, "kind": "actstart", "type": "work"},
            {"t": 8 * 3600 + 900.0, "kind": "actend", "type": "work"},
            {"t": 8 * 3600 + 1500.0, "kind": "actstart", "type": "home"},
        ],
        0, 30 * 3600, [(300.0, 900.0), (8 * 3600 + 900.0, 8 * 3600 + 1500.0)], 400.0,
    )
    stays = [s["u1"] - s["u0"] for s in squeezed if not s["trip"]]
    trips = [s["u1"] - s["u0"] for s in squeezed if s["trip"]]
    assert len(stays) == 3 and len(trips) == 2 and min(trips) >= 0.15 and max(stays) <= 0.25
    assert max(stays) - min(stays) < 1e-4


def test_schedule_edges():
    end = pl.schedule(DAY, 0, 800, [(100, 200), (500, 600)], 800)
    assert end[-1]["on"] and not any(s["on"] for s in end[:-1])
    cut = pl.schedule([{"t": 200.0, "kind": "actstart", "type": "work"}], 0, 400, [(180, 220)], 200)
    assert [(s["label"], s["on"]) for s in cut] == [("jazda", True), ("work", False)]


def test_covering():
    home = {"t": 100.0, "kind": "actend", "type": "home"}
    work = {"t": 200.0, "kind": "actstart", "type": "work"}
    rows = [home, work]
    assert pl.covering(rows, 50) is home and pl.covering(rows, 100) is None and pl.covering(rows, 150) is None
    assert pl.covering(rows, 200) is work and pl.covering(rows, 250) is work
    assert pl.covering([{"t": 10.0, "kind": "actstart", "type": "work"}], 5) is None


def test_open_sets_origin_start_sample(player):
    assert player.origin == fx.ORIGIN
    assert abs(player.t_start - pl.START) < 1e-6 and player.sample == "0,25"
    lat, lon = wgs(player, 0)
    east, north = player.inv.transform(lon, lat)
    assert abs(east - fx.world(0)[0]) < 0.01 and abs(north - fx.world(0)[1]) < 0.01


def test_missing_run_dir(tmp_path):
    p = pl.Player()
    p.open(tmp_path / "nie-ma", remember=False)
    assert p.error and "Brak katalogu" in p.error
    assert p.frame(0)["panel"]["lines"] == [p.error]


def test_morning_frame(player):
    morning = player.frame(player.t_start)
    assert morning["n"] == 1 and morning["clock"] == "06:00:00" and morning["heavy"] == [0]


def test_activity_panel_and_axis(player):
    pay = player.frame(player.t_start, None, {"id": "r2"})
    panel = pay["panel"]
    assert panel["kind"] == "activity" and "home" in panel["lines"] and "nie jedzie" in panel["lines"]
    axis = panel["axis"]
    assert [s["label"] for s in axis] == ["home", "jazda", "work"]
    assert axis[0]["on"] and not axis[1]["on"] and not axis[2]["on"]
    assert (axis[1]["t0"], axis[1]["t1"], axis[1]["trip"]) == (23000.0, 23100.0, True)
    assert axis[1]["u1"] - axis[1]["u0"] >= 0.2
    assert pay["sel"] is None and not pay["path"], "stojący nie ma ducha na drodze"
    later = player.frame(24000, None, {"id": "r2"})["panel"]
    assert later["kind"] == "activity" and "work" in later["lines"]
    assert any(s["label"] == "work" and s["on"] for s in later["axis"])


def test_class_filter(player):
    assert player.frame(player.t_start, ["resident", "commuter", "outbound", "ciezkie"])["n"] == 0
    both = player.frame(23050, player.chip_keys)
    assert both["n"] == 2 and sum(both["heavy"]) == 1
    with pytest.raises(Exception):
        player.frame(23050, ["nie-ma-takiej"])


def test_pick_vehicle_then_link(player):
    # r2 jedzie 100 s po linku 100 m / 10 m/s: jak w QSim przejeżdża go w 10 s (x = 50 m w 23005) i czeka na końcu do wyjazdu
    hit = player.pick(23005, None, *wgs(player, 46), *wgs(player, 54))
    assert hit == {"kind": "vehicle", "id": "r2"}
    pay = player.frame(23005, None, hit and {"id": hit["id"]})
    assert pay["panel"]["kind"] == "vehicle" and pay["panel"]["lines"][0] == "r2"
    assert "36 km/h" in pay["panel"]["lines"] and len(pay["path"]) >= 2 and pay["sel"] == 0
    waiting = player.frame(23050, None, {"id": "r2"})
    assert "0 km/h" in waiting["panel"]["lines"]
    road = player.pick(23010, None, *wgs(player, 80, 3), *wgs(player, 88, 3))
    assert road["kind"] == "link"
    panel = player.frame(23010, None, {"link": road["link"]})["panel"]
    assert panel["kind"] == "link" and "residential" in panel["lines"] and "freespeed 36 km/h" in panel["lines"]
    assert "teraz 1 auto" in panel["lines"][-1] and "średnia na odcinku" in panel["lines"][-1]
    assert player.pick(23010, None, *wgs(player, 10, 300), *wgs(player, 18, 300)) == {"kind": "miss"}


def test_follow_pans_to_vehicle_and_activity(player):
    moving = player.frame(23010, None, {"id": "r2"}, True)
    assert moving["pan"] == [moving["lat"][moving["sel"]], moving["lon"][moving["sel"]]]
    parked = player.frame(24000, None, {"id": "r2"}, True)
    assert parked["pan"] is not None and parked["sel"] is None
    assert player.frame(24000, None, {"id": "r2"}, False)["pan"] is None


def test_stale_selection_is_ignored(player):
    pay = player.frame(player.t_start, None, {"id": "nie-ma", "link": 999})
    assert pay["panel"]["kind"] == "empty" and pay["sel"] is None and pay["link"] is None


def test_lookup(player):
    assert player.lookup("r2") == {"followed": "r2"}
    many = player.lookup("r")
    assert {h["id"] for h in many.get("hits", [])} == {"r2", "r2b"}
    assert player.lookup("") == {"hits": []}


def test_frame_is_stateless_across_threads(player):
    """pywebview woła Api z wielu wątków: wynik zależy tylko od argumentów."""
    from concurrent.futures import ThreadPoolExecutor

    calls = [
        (t, classes, sel, follow)
        for t in (21600, 23010, 23050, 24000)
        for classes in (None, ["tlo"], ["ciezkie", "resident"])
        for sel, follow in (({"id": "r2"}, True), ({"link": 0}, False), (None, False))
    ]
    expected = [player.frame(*c) for c in calls]
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda c: player.frame(*c), calls * 8))
    assert got == expected * 8


def test_state_file(tmp_path):
    inside = pl.ROOT / "viz_player" / "no-such-run"
    dest = tmp_path / "state.json"
    pl.save_state(inside, dest)
    assert json.loads(dest.read_text(encoding="utf-8"))["run"] == "viz_player/no-such-run"
    pl.save_state(tmp_path / "x", dest)
    assert Path(json.loads(dest.read_text(encoding="utf-8"))["run"]) == tmp_path / "x"


def test_site_files(player, tmp_path):
    index = player.write_site(tmp_path / "site")
    site_dir = index.parent
    boot = json.loads((site_dir / "boot.json").read_text(encoding="utf-8"))
    assert boot["nLinks"] == 6 and boot["run"] == "mini" and boot["error"] is None
    assert boot["basemap"] is None or str(boot["basemap"]["url"]).startswith(pl.CARTO)
    assert (site_dir / "link_ll.bin").stat().st_size == 6 * 4 * 8
    assert (site_dir / "link_type.bin").stat().st_size == 6 and (site_dir / "link_attr.bin").stat().st_size == 6 * 16
    assert (site_dir / "vendor" / "maplibre" / "maplibre-gl.mjs").is_file() and (site_dir / "vendor" / "deck.min.js").is_file() and (site_dir / "engine.js").is_file() and (site_dir / "ogc_web.js").is_file()
    assert not (site_dir / "curve_off.bin").exists(), "mini-run nie ma łamanych"
    name, query = boot["data"].split("?v=")
    manifest = json.loads((site_dir / name).read_text(encoding="utf-8"))
    assert query == manifest["source_key"][:12] != "", "adres z kluczem eksportu omija stary cache przeglądarki"
    assert manifest["format"] == 2 and (site_dir / "data" / manifest["chunks"][0]["file"]).is_file()
    # Aplikacja nie dostarcza kafelków. Adres OSM jest w jednym miejscu (WEB_BASE), używanym tylko w trybie web (?run=).
    assert index.read_text(encoding="utf-8").count("tile.openstreetmap.org") == 1 and boot["basemap"] is None


def test_site_curves(player, tmp_path):
    import numpy as np

    from viz_player import curves

    player.curve = curves.Curves(
        np.array([0, 3, 3, 3, 3, 3, 3], dtype=np.int32),
        np.array([[0, 0], [50, 0], [100, 0]], dtype=np.float32),
    )
    site_dir = player.write_site(tmp_path / "site").parent
    assert player.boot()["nCurve"] == 3
    assert (site_dir / "curve_off.bin").stat().st_size == 7 * 4
    assert (site_dir / "curve_lon.bin").stat().st_size == 3 * 8
    assert (site_dir / "curve_lat.bin").stat().st_size == 3 * 8


def test_generic_check_passes(run_dir):
    assert chk.run(run_dir) == 0


def test_curve_note_reaches_boot(player):
    assert player.boot()["curveNote"] == player.curve_note and player.curve_note.startswith("łamane")


def test_api_open_path_reports_progress(tmp_path):
    import threading
    import time

    from viz_player.window import Api

    rows = []
    for k in range(20000):
        rows += fx.trip(f"r{k}", 1000 + (k % 50))
    run = fx.write_run(tmp_path / "big", rows)
    api = Api(pl.Player(), site=tmp_path / "site", services=tmp_path / "svc.json", rasters_dir=tmp_path / "r")
    assert api.progress()["busy"] is False
    out = {}
    thread = threading.Thread(target=lambda: out.update(api.open_path(str(run))))
    thread.start()
    seen = []
    while thread.is_alive():
        seen.append(api.progress())
        time.sleep(0.005)
    thread.join()
    assert out["status"] == "ok" and api.progress()["busy"] is False
    busy = [p for p in seen if p["busy"]]
    assert busy and all(0.0 <= p["frac"] <= 1.0 for p in busy if p["frac"] is not None)
    assert len({p["label"] for p in busy}) >= 2, "kilka etapów z etykietami"


def test_api_osm_use_sets_clears_and_rejects(run_dir, tmp_path, monkeypatch):
    from viz_player.window import Api

    monkeypatch.setattr(pl, "OSM_STATE", tmp_path / "osm.json")
    monkeypatch.setattr(viz_buildings, "USER_PBF", None)
    monkeypatch.setattr(viz_buildings, "find_pbf", REAL_FIND_PBF)
    monkeypatch.setattr(viz_buildings, "ROOT", tmp_path)  # bez szukania w data/raw/osm repo
    import osmium

    pbf = tmp_path / "moj.osm.pbf"
    with osmium.SimpleWriter(str(pbf)) as w:
        w.add_node(osmium.osm.mutable.Node(id=1, location=(19.0, 52.0)))
    player = pl.Player()
    player.open(run_dir, remember=False)
    api = Api(player, site=tmp_path / "site", services=tmp_path / "svc.json", rasters_dir=tmp_path / "r")
    assert player.osm_info() == {"file": None, "user": False, "cached": False}

    bad = tmp_path / "zly.pbf"
    bad.write_bytes(b"to nie jest pbf")
    out = api.osm_use(str(bad))
    assert out["status"] == "error" and "odczytać" in out["message"] and pl.saved_pbf() is None

    out = api.osm_use(str(pbf))
    assert out["status"] == "ok" and pl.saved_pbf() == str(pbf)
    assert api._player.osm_info() == {"file": "moj.osm.pbf", "user": True, "cached": False}
    assert "nie ma budynków" in api._player.buildings_note(), "plik bez budynków w obszarze sieci: komunikat"

    out = api.osm_use("")
    assert out["status"] == "ok" and pl.saved_pbf() is None
    assert api._player.osm_info() == {"file": None, "user": False, "cached": True}, "zapomnienie pliku zostawia dane zapisane przy runie"


def test_phone_css_keeps_deck_container():
    # deck.gl montuje kanwę w .maplibregl-ctrl-top-left; display:none na kontenerze zerował rysowanie aut, dróg i budynków na telefonie
    import re

    html = (Path(pl.__file__).parent / "shell.html").read_text(encoding="utf-8")
    assert not re.search(r"\.maplibregl-ctrl-top-left\s*\{[^}]*display\s*:\s*none", html)


def test_phone_attribution_and_speed_buttons():
    # na telefonie atrybucja OSM jest w karcie odtwarzacza i w arkuszu, a nie jako osobna tabliczka na mapie; ◀ ▶ mnożnika są w rozwiniętym menu
    html = (Path(pl.__file__).parent / "shell.html").read_text(encoding="utf-8")
    assert 'id="mattr"' in html and "© OpenStreetMap contributors" in html
    assert "#bar.spd #mdn" in html and "#bar.spd #mup" in html


def test_desktop_islands_layout():
    # komputer (≥ 701 px): wyspy z szkła, sekcje zwijane, zegar w kapsule bez sekund, skróty widoczne; każdy nowy napis ma tłumaczenie
    import re

    from viz_player import i18n

    html = (Path(pl.__file__).parent / "shell.html").read_text(encoding="utf-8")
    assert "@media (min-width: 701px)" in html and "--glassp" in html and "prefers-reduced-transparency" in html
    css = html.split("@media (min-width: 701px) {", 1)[1]
    assert not re.search(r"\.maplibregl-ctrl-top-left\s*\{[^}]*display\s*:\s*none", css)  # kontener deck.gl zostaje
    secs = set(re.findall(r'<button class="sechd" type="button" data-sec="(\w+)"', html))
    assert secs == {"view", "cls", "lay", "find", "base", "adv"}
    for sec in secs:
        assert f'data-sec="{sec}"' in html.split('<aside id="panel">', 1)[1].split("</aside>", 1)[0].replace('class="sechd" type="button" data-sec="' + sec, ""), sec
    assert 'id="dtime"' in html and 'id="dkeys"' in html and '["clock", "dtime"]' in html
    for key in ("Klasy", "Warstwy", "Szukaj", "Zaawansowane", "Spacja: start · ← →: ±1 min · F: śledź · Esc: wyczyść"):
        assert key in i18n.EN, key


def test_desktop_rail_and_island_geometry():
    # pastylka z trzema ikonami (3D, dopasuj, ustawienia) zawsze na górze; panel wysuwa się pod nią do dołu i prawej krawędzi;
    # kapsuła schodzi panelowi z drogi (--bo)
    html = (Path(pl.__file__).parent / "shell.html").read_text(encoding="utf-8")
    assert "data-go" not in html
    css = html.split("@media (min-width: 701px) {", 1)[1]
    assert "body:has(#panel.open) { --bo: calc(var(--pw) + 32px)" in css
    assert "right: 16px; top: 148px; bottom: 16px; width: var(--pw)" in css


def _web_block_with(html, marker):
    # Fragment od `if (WEB)` który obejmuje marker i nie zamyka się przed nim.
    src_at = html.find(marker)
    assert src_at != -1, marker
    guard = html.rfind("if (WEB)", 0, src_at)
    assert guard != -1, marker
    brace = html.find("{", guard)
    assert 0 <= brace < src_at
    depth = 0
    for i, ch in enumerate(html[brace:], brace):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                block = html[guard:i + 1]
                assert marker in block, marker
                return block
    raise AssertionError("niezamknięty if (WEB)")


def test_desktop_window_does_not_load_the_web_ogc_client():
    # Aplikacja bierze kafelki z Pythona (Api.ogc_tile zwraca base64). ogc_web.js jest klientem strony (?run=):
    # GetCapabilities, localStorage, zdanie przy układzie spoza 3857/4326 i przy http na stronie https.
    # Statyczny tag z tym plikiem wykonuje go także w oknie. Smoke pada wtedy w losowym późnym kroku
    # (zostaje poranna liczba aut, klik nie otwiera wyspy, „cały obszar” nie rusza mapy).
    # Strona pobiera klienta tylko przy ?run=, woła createWebOgc i czeka na niego, zanim powstanie mapa.
    # Nazwy warstw zostają tekstem. Kafelek działa z ArrayBuffer (web) i z base64 (aplikacja).
    import re

    html = (Path(pl.__file__).parent / "shell.html").read_text(encoding="utf-8")
    static = re.findall(r'<script\b[^>]*\bsrc\s*=\s*"([^"]+)"', html)
    assert "ogc_web.js" not in static

    block = _web_block_with(html, '"ogc_web.js"')
    assert "createWebOgc" in block
    assert block.find("createWebOgc") < block.find("resolve(")
    assert "<script" not in block

    assert "WEB ? webOgc : host.api()" in html
    assert "r.data" in html and "r.b64" in html
    assert "textContent = l.title" in html and "textContent = l.note" in html

    call = html.split("loadBoot().then", 1)[1].split("requestAnimationFrame(loop)", 1)[0]
    ready = re.search(r"webOgc\s*=\s*await\s+(\w+)", call)
    assert ready, "klient usług ma być gotowy, zanim powstanie mapa"
    assert ready.group(1) in block
    assert call.find(ready.group(0)) < call.find("bootMap()")

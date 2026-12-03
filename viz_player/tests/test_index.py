import json
import math

import numpy as np
import pytest

import viz_index

from . import fixture as fx


def _events():
    rows = []
    for k, vid in enumerate(("r1", "c1", "o1", "t1", "h1")):
        rows += fx.trip(vid, 1000 + 10 * k)
    # pojazd spoza konwencji liter i wjazd w środku linku
    rows += [fx.enter("q1", 50, rel="0.25"), fx.leave("q1", 60)]
    return rows


def _load(run_dir):
    meta = json.loads((run_dir / "viz" / "meta.json").read_text(encoding="utf-8"))
    return meta, np.load(run_dir / "viz" / "index.npz", allow_pickle=False)


def _log(run_dir):
    return (run_dir / "viz" / "index.log").read_text(encoding="utf-8")


def test_sample_size(tmp_path):
    run = fx.write_run(tmp_path / "a", [])
    assert viz_index.read_sample_size(run) == 0.25
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / viz_index.CONFIG_NAME).write_text("<config/>", encoding="utf-8")
    assert viz_index.read_sample_size(bare) is None


def test_origin_from_bbox(tmp_path):
    run = fx.write_run(tmp_path / "a", [])
    assert viz_index.network_origin(run / viz_index.NETWORK_NAME) == fx.ORIGIN


def test_build_positions_and_reuse(tmp_path):
    run = fx.write_run(tmp_path / "mini", _events())
    assert viz_index.run(run) == 0
    meta, idx = _load(run)
    try:
        assert meta["sample_size"] == 0.25 and meta["source_run"] == "mini" and meta["crs"] == "EPSG:2180"
        assert meta["format"] == viz_index.FORMAT
        assert meta["origin"] == list(fx.ORIGIN)
        assert set(meta["act_type_legend"].values()) == {"home", "work"}
        assert meta["class_counts"] == {"resident": 1, "commuter": 1, "outbound": 1, "tlo": 1, "ciezkie": 1, "?": 1}
        assert meta["class_source"] == "id" and meta["plans_sha256"] is None
        home = next(int(k) for k, v in meta["act_type_legend"].items() if v == "home")
        work = next(int(k) for k, v in meta["act_type_legend"].items() if v == "work")
        assert np.all(idx["act_kind"][idx["act_type"] == home] == 0), "home to actend"
        assert np.all(idx["act_kind"][idx["act_type"] == work] == 1), "work to actstart"
        j = int(np.where(idx["track_id"] == "r1")[0][0])
        a, b = int(idx["knot_off"][j]), int(idx["knot_off"][j + 1])
        px, py = viz_index.position_at(idx["knot_t"][a:b], idx["knot_x"][a:b], idx["knot_y"][a:b], 1005.0)
        ex, ey = fx.local(50)
        assert abs(px - ex) < 1e-3 and abs(py - ey) < 1e-3
        k = int(np.where(idx["track_id"] == "q1")[0][0])
        c0 = int(idx["knot_off"][k])
        ex, ey = fx.local(25)
        assert abs(float(idx["knot_x"][c0]) - ex) < 1e-3 and abs(float(idx["knot_y"][c0]) - ey) < 1e-3
        first = int(math.floor((1000 - float(idx["bucket_t0"])) / viz_index.BUCKET_SEC))
        last = int(math.floor((1060 - float(idx["bucket_t0"])) / viz_index.BUCKET_SEC))
        got = set()
        for bkt in range(first, last + 1):
            lo, hi = int(idx["bucket_off"][bkt]), int(idx["bucket_off"][bkt + 1])
            got.update(int(x) for x in idx["bucket_track"][lo:hi])
        assert j in got, "kubełek zawiera r1"
    finally:
        idx.close()
    assert viz_index.run(run) == 0
    log = _log(run)
    assert "reuse" in log and "check OK" in log


def test_origin_change_invalidates(tmp_path, monkeypatch):
    run = fx.write_run(tmp_path / "mini", _events())
    assert viz_index.run(run) == 0
    before = json.loads((run / "viz" / "meta.json").read_text(encoding="utf-8"))["origin"]
    monkeypatch.setattr(viz_index, "ORIGIN_SNAP_M", 100.0)
    assert viz_index.run(run) == 0
    after = json.loads((run / "viz" / "meta.json").read_text(encoding="utf-8"))["origin"]
    assert after != before, "inny origin musi przebudować indeks"
    assert _log(run).count("wrote index.npz") == 2


def test_old_format_is_rebuilt(tmp_path):
    run = fx.write_run(tmp_path / "mini", _events())
    assert viz_index.run(run) == 0
    meta_path = run / "viz" / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["format"] = viz_index.FORMAT - 1
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    assert viz_index.run(run) == 0
    assert json.loads(meta_path.read_text(encoding="utf-8"))["format"] == viz_index.FORMAT
    assert _log(run).count("wrote index.npz") == 2


def test_person_id_differs_from_vehicle(tmp_path):
    """Tryby sieciowe mają id pojazdu inne niż id osoby: track zna osobę z eventu."""
    rows = fx.trip("r9_car", 1000, person="r9") + fx.trip("r1", 2000) + fx.trip("r2", 3000) + fx.trip("r4", 4000)
    run = fx.write_run(tmp_path / "mini", rows)
    assert viz_index.run(run) == 0
    _meta, idx = _load(run)
    try:
        assert "r9_car" in set(idx["track_id"])
        j = list(idx["track_id"]).index("r9_car")
        assert str(idx["ids"][int(idx["track_person_i"][j])]) == "r9"
        assert "r9_car" not in set(idx["ids"]), "id pojazdu nie jest osobą"
        assert "r9" in set(idx["ids"][idx["act_id"]])
    finally:
        idx.close()


def test_classes_from_plan_attributes(tmp_path):
    rows = fx.trip("p1", 1000) + fx.trip("p2", 1100) + fx.trip("p3", 1150) + fx.trip("r3", 1200)
    run = fx.write_run(tmp_path / "mini", rows)
    fx.write_plans(run, {"p1": {"kind": "student", "subpopulation": "person"}, "p2": {"subpopulation": "senior"}, "p3": {"kind": "student"}})
    assert viz_index.run(run) == 0
    meta, idx = _load(run)
    try:
        by_key = {row["key"]: row for row in meta["classes"]}
        # kind wygrywa z subpopulation; p2 ma tylko subpopulation; r3 spoza planów wraca do litery id
        assert meta["class_counts"] == {"resident": 1, "senior": 1, "student": 2}
        assert by_key["student"]["name"] == "student" and by_key["resident"]["name"] == "mieszkaniec"
        assert meta["class_source"] == "plans" and meta["plans_sha256"]
        assert [r["key"] for r in meta["classes"]] == ["resident", "senior", "student"]
    finally:
        idx.close()


def test_plans_change_invalidates(tmp_path):
    run = fx.write_run(tmp_path / "mini", fx.trip("p1", 1000) + fx.trip("p2", 1100) + fx.trip("p3", 1200))
    assert viz_index.run(run) == 0
    fx.write_plans(run, {"p1": {"kind": "student"}, "p2": {"kind": "student"}, "p3": {"kind": "student"}})
    assert viz_index.run(run) == 0
    meta, idx = _load(run)
    idx.close()
    assert meta["class_counts"] == {"student": 3}


def test_progress_reports_phases_and_file_position(tmp_path):
    rows = []
    for k in range(20000):
        rows += fx.trip(f"r{k}", 1000 + (k % 50))
    run = fx.write_run(tmp_path / "p", rows)
    seen = []
    assert viz_index.run(run, lambda label, frac: seen.append((label, frac))) == 0
    fractions = [f for _, f in seen]
    assert fractions == sorted(fractions) and fractions[-1] == 1.0
    labels = list(dict.fromkeys(label for label, _ in seen))
    assert labels[:3] == ["Sprawdzam pliki runu", "Czytam zdarzenia ruchu", "Zapisuję indeks"] and "Sprawdzam indeks" in labels
    mid = [f for label, f in seen if label == "Czytam zdarzenia ruchu" and 0.01 < f < 0.64]
    assert mid, "w trakcie czytania są wartości pośrednie z pozycji w pliku"
    again = []
    assert viz_index.run(run, lambda label, frac: again.append(frac)) == 0
    assert again[-1] == 1.0 and len(again) <= 3, "ponowne otwarcie (reuse) kończy od razu"


def test_read_crs(tmp_path):
    cfg = tmp_path / "output_config.xml"
    assert viz_index.read_crs(tmp_path) == "EPSG:3857"  # brak pliku
    cfg.write_text('<param name="coordinateSystem" value="epsg:3416" />', encoding="utf-8")
    assert viz_index.read_crs(tmp_path) == "EPSG:3416"
    for value in ("", "Atlantis", "EPSG:999999"):
        cfg.write_text(f'<param name="coordinateSystem" value="{value}" />', encoding="utf-8")
        assert viz_index.read_crs(tmp_path) == "EPSG:3857"


def test_crs_info_says_whether_config_declared_it(tmp_path):
    assert viz_index.crs_info(tmp_path) == ("EPSG:3857", False)
    (tmp_path / "output_config.xml").write_text('<param name="coordinateSystem" value="epsg:2180" />', encoding="utf-8")
    assert viz_index.crs_info(tmp_path) == ("EPSG:2180", True)


def test_reuse_meta_rejects_index_built_with_other_crs(tmp_path):
    viz = tmp_path
    (viz / "index.npz").write_bytes(b"x")
    base = {"checked": True, "format": viz_index.FORMAT, "events_sha256": "e", "network_sha256": "n", "script_sha256": "s", "plans_sha256": None,
            "origin": [1.0, 2.0], "crs": "EPSG:3857", "crs_declared": False}
    (viz / "meta.json").write_text(json.dumps(base), encoding="utf-8")
    args = (viz, "e", "n", "s", None, (1.0, 2.0))
    assert viz_index.reuse_meta(*args, ("EPSG:3857", False)) is not None
    assert viz_index.reuse_meta(*args, ("EPSG:2180", True)) is None, "config dopisany po zbudowaniu indeksu: przebudowa"


def test_field_does_not_match_inside_another_attribute():
    line = '<event time="0.0" type="actend" person="p" facility="f1" link="l" x="1.5" y="2.5" actType="w" />'
    assert viz_index.field(line, "y") == "2.5"


def test_road_type_drops_tu_berlin_prefix():
    assert viz_index.road_type("highway.primary|railway.tram") == "primary"
    assert viz_index.road_type("residential") == "residential"
    assert viz_index.road_type("") == ""


def test_queue_knots_drive_at_freespeed_then_queue():
    f32 = lambda *v: np.array(v, dtype=np.float32)  # noqa: E731
    net = {"xy": np.array([[0.0, 0.0, 100.0, 0.0]]), "length": np.array([100.0]), "freespeed": np.array([10.0])}
    # dwa przejazdy linku 0 (100 m, 10 m/s): A 0..100 s, B 5..110 s; plus C bez korka 0..11 s
    kt, kx, ky, kl, ki, start, end = viz_index.queue_knots(
        f32(0, 100, 5, 110, 0, 11), f32(0, 100, 0, 100, 0, 100), f32(0, 0, 0, 0, 0, 0), f32(0, 100, 0, 100, 0, 100),
        np.zeros(6, dtype=np.int32), np.array([0, 2, 4]), np.array([2, 4, 6]), net,
    )
    assert list(start) == [0, 3, 6] and list(end) == [3, 6, 8]
    assert (kt[1], kx[1], kl[1]) == (10, 100, viz_index.QUEUE_KNOT)  # A dojeżdża do końca w 10 s i czeka
    assert abs(kt[4] - 14.25) < 1e-4 and kx[4] == 92.5  # B staje 7,5 m za A
    assert list(kt[6:8]) == [0, 11]  # C bez postoju


def test_no_queue_stop_where_the_road_just_continues():
    # Za ciężarówką (pce 2,5, próbka 25%) auto zjeżdża z linku 24 s po niej, choć nikt przed nim nie stoi.
    # Na węźle bez skrzyżowania postój w polu wygląda jak błąd: auto jedzie równo przez cały link (bez węzła kolejki).
    f32 = lambda *v: np.array(v, dtype=np.float32)  # noqa: E731
    net = {"xy": np.array([[0.0, 0.0, 100.0, 0.0], [0.0, 10.0, 100.0, 10.0]]), "length": np.array([100.0, 100.0]),
           "freespeed": np.array([10.0, 10.0]), "end_junction": np.array([False, True])}
    # A po linku 0 (koniec bez skrzyżowania) i B po linku 1 (koniec na skrzyżowaniu), oba 0..30 s zamiast 10 s
    kt, kx, ky, kl, ki, start, end = viz_index.queue_knots(
        f32(0, 30, 0, 30), f32(0, 100, 0, 100), f32(0, 0, 10, 10), f32(0, 100, 0, 100),
        np.array([0, 0, 1, 1], dtype=np.int32), np.array([0, 2]), np.array([2, 4]), net,
    )
    assert list(start) == [0, 2] and list(end) == [2, 5]
    assert list(kl[0:2]) == [0, 100]  # A: bez postoju
    assert (kt[3], kx[3], kl[3]) == (10, 100, viz_index.QUEUE_KNOT)  # B: dojeżdża w 10 s i czeka na skrzyżowaniu


def test_no_queue_stop_for_vehicle_at_its_own_max_speed():
    # Issue #1: QSim liczy przejazd swobodny jako length / min(freespeed, maximumVelocity pojazdu). Ciężarówka 80 km/h (22,2222 m/s)
    # na linku 133 km/h jedzie bez kolejki, a indeks liczący samą freespeed widział opóźnienie i wstawiał postój przed skrzyżowaniem.
    f32 = lambda *v: np.array(v, dtype=np.float32)  # noqa: E731
    net = {"xy": np.array([[0.0, 0.0, 244.0, 0.0]]), "length": np.array([244.0]), "freespeed": np.array([36.944]),
           "end_junction": np.array([True])}
    # ciężarówka i osobowe: ten sam przejazd 0..11 s (244 m / 22,2222 m/s = 10,98 s)
    kt, kx, ky, kl, ki, start, end = viz_index.queue_knots(
        f32(0, 11, 100, 111), f32(0, 244, 0, 244), f32(0, 0, 0, 0), f32(0, 244, 0, 244),
        np.zeros(4, dtype=np.int32), np.array([0, 2]), np.array([2, 4]), net, track_vmax=np.array([22.2222, np.inf]),
    )
    assert list(start) == [0, 2] and list(end) == [2, 5]
    assert list(kl[0:2]) == [0, 244]  # ciężarówka: bez postoju
    assert kl[3] == viz_index.QUEUE_KNOT  # osobowe: 11 s zamiast 6,6 s, czeka na skrzyżowaniu


def test_read_vehicle_max_speeds(tmp_path):
    import zstandard
    xml = """<vehicleDefinitions>
	<vehicleType id="car">
		<passengerCarEquivalents pce="1.0"/>
	</vehicleType>
	<vehicleType id="ciezki">
		<maximumVelocity meterPerSecond="22.2222"/>
		<passengerCarEquivalents pce="2.5"/>
	</vehicleType>
	<vehicle id="c1" type="car"/>
	<vehicle id="h1" type="ciezki"/>
</vehicleDefinitions>
"""
    path = tmp_path / "output_vehicles.xml.zst"
    path.write_bytes(zstandard.ZstdCompressor().compress(xml.encode()))
    vmax, pce = viz_index.read_vehicles(path)
    assert vmax == {"h1": 22.2222}  # bez limitu = brak wpisu (prędkość nieograniczona)
    assert pce == {"h1": 2.5}  # pce 1 = brak wpisu


def test_lone_car_behind_flow_headway_slows_down_instead_of_stopping():
    # Próbka 25%: link 1500 poj./h wypuszcza auto co 9,6 s (3600 / (1500 * 0,25)). Auto, przed którym nikt nie stoi, a które wyjeżdża
    # jeden odstęp za poprzednim, w QSim czeka na końcu linku na przepustowość (np. t1002044_1002052_2 o 7:07 w Kutnie).
    # Rysujemy je jak jazdę za liderem w stałym odstępie: równo przez cały link, bez postoju. Postój zostaje przy aucie z przodu
    # albo gdy wyjazd jest późniejszy niż odstęp przepustowości (np. zablokowany następny link).
    f32 = lambda *v: np.array(v, dtype=np.float32)  # noqa: E731
    net = {"xy": np.array([[0.0, 0.0, 100.0, 0.0]]), "length": np.array([100.0]), "freespeed": np.array([10.0]),
           "capacity": np.array([1500.0]), "end_junction": np.array([True])}
    # A 0..10 s (swobodnie); B 6..20 s: dojeżdża w 16 s, wyjeżdża 10 s po A; C 30..60 s: wyjeżdża 40 s po B
    kt, kx, ky, kl, ki, start, end = viz_index.queue_knots(
        f32(0, 10, 6, 20, 30, 60), f32(0, 100, 0, 100, 0, 100), f32(0, 0, 0, 0, 0, 0), f32(0, 100, 0, 100, 0, 100),
        np.zeros(6, dtype=np.int32), np.array([0, 2, 4]), np.array([2, 4, 6]), net, flow_factor=0.25,
    )
    assert list(start) == [0, 2, 4] and list(end) == [2, 4, 7]
    assert list(kl[2:4]) == [0, 100]  # B: za A w odstępie przepustowości, jedzie równo
    assert kl[5] == viz_index.QUEUE_KNOT and kt[5] == 40  # C: czeka 20 s dłużej niż odstęp, postój zostaje
    # ten sam B za ciężarówką (pce 2,5: odstęp 24 s) też jedzie równo; bez flow_factor (np. brak configu) postój jak dotąd
    _, _, _, kl2, _, _, end2 = viz_index.queue_knots(
        f32(0, 10, 6, 30), f32(0, 100, 0, 100), f32(0, 0, 0, 0), f32(0, 100, 0, 100),
        np.zeros(4, dtype=np.int32), np.array([0, 2]), np.array([2, 4]), net, flow_factor=0.25, track_pce=np.array([2.5, 1.0]),
    )
    assert list(end2) == [2, 4]
    _, _, _, kl3, _, _, end3 = viz_index.queue_knots(
        f32(0, 10, 6, 20), f32(0, 100, 0, 100), f32(0, 0, 0, 0), f32(0, 100, 0, 100),
        np.zeros(4, dtype=np.int32), np.array([0, 2]), np.array([2, 4]), net,
    )
    assert list(end3) == [2, 5]
    # B za A w odstępie przepustowości, ale D dojeżdża do końca, zanim B wyjedzie: to kolejka dwóch aut, B też staje
    # (inaczej D, stojąc w kolejce, minąłby na rysunku B jadące równo)
    kt4, _, _, kl4, _, _, end4 = viz_index.queue_knots(
        f32(0, 10, 6, 20, 8, 30), f32(0, 100, 0, 100, 0, 100), f32(0, 0, 0, 0, 0, 0), f32(0, 100, 0, 100, 0, 100),
        np.zeros(6, dtype=np.int32), np.array([0, 2, 4]), np.array([2, 4, 6]), net, flow_factor=0.25,
    )
    assert list(end4) == [2, 5, 8] and kl4[3] == viz_index.QUEUE_KNOT and kl4[6] == viz_index.QUEUE_KNOT


def test_junction_ends_counts_neighbour_nodes():
    # węzły: 0 -1- 2 (droga dwukierunkowa przez 1), 2 rozwidla się na 3 i 4; link jednokierunkowy 4 -> 5
    frm = np.array([0, 1, 1, 2, 2, 3, 2, 4, 4])
    to = np.array([1, 0, 2, 1, 3, 2, 4, 2, 5])
    got = viz_index.junction_ends(frm, to)
    assert list(got) == [False, False, True, False, False, True, False, True, False]

"""Usługi OGC w przeglądarce (viz_player/ogc_web.js) pod node kontra wzorzec z Pythona (viz_player/ogc.py) na tych samych fixturach."""
import json
import shutil
import subprocess
import urllib.parse
from pathlib import Path

import pytest

from viz_player import ogc

from .test_ogc import WMS, WMTS

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="brak node")
CHECK = Path(__file__).with_name("ogc_web_check.js")


def query(url):
    return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query, keep_blank_values=True).items()}


@pytest.fixture(scope="module")
def js(tmp_path_factory):
    fixtures = tmp_path_factory.mktemp("ogcweb") / "fixtures.json"
    fixtures.write_text(json.dumps({"wms": WMS, "wmts": WMTS}), encoding="utf-8")
    done = subprocess.run([NODE, str(CHECK), str(fixtures)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.fixture
def py():
    """Wzorzec: to samo co robi test_ogc.py, policzone przez ogc.py."""
    def fake(url, timeout=0):
        if "WMTS" in url and "GetCapabilities" in url:
            return WMTS.encode(), "text/xml"
        return WMS.encode(), "text/xml"

    real = ogc._fetch
    ogc._fetch = fake
    try:
        yield {"wms": ogc.capabilities("http://example.test/wms"), "wmts": ogc.capabilities("http://example.test/wmts")}
    finally:
        ogc._fetch = real


def same_query(a, b):
    assert a.keys() == b.keys()
    for k in a:
        if k == "BBOX":
            assert [float(v) for v in a[k].split(",")] == pytest.approx([float(v) for v in b[k].split(",")], abs=1e-6)
        else:
            assert a[k] == b[k], k


def test_capabilities_match_python(js, py):
    wms = py["wms"]
    assert js["wms"] == {"title": wms["title"], "getmap": wms["getmap"], "layers": [[l["name"], l["crs"]] for l in wms["layers"]]}
    assert js["wmtsLayers"] == [l["name"] for l in py["wmts"]["layers"]]


def test_specs_and_tile_urls_match_python(js, py):
    wms = py["wms"]
    orto, geo = ogc.make_spec(wms, "orto"), ogc.make_spec(wms, "geo")
    assert js["orto"] == orto and js["geo"] == geo
    wms["layers"].append({"name": "stopnie", "title": "s", "path": "s", "crs": ["EPSG:4326"]})
    stopnie = ogc.make_spec(wms, "stopnie")
    assert js["stopnie"] == stopnie
    for key, spec, z, x, y in (("orto000", orto, 0, 0, 0), ("orto110", orto, 1, 1, 0), ("stopnie110", stopnie, 1, 1, 0), ("geo110", geo, 1, 1, 0)):
        same_query(js["urls"][key], query(ogc.wms_tile_url(spec, z, x, y)))
    wmts = ogc.make_spec(py["wmts"], "orto")
    assert js["wmtsSpec"] == wmts
    assert js["wmtsRest"] == ogc.wmts_tile_url(wmts, 2, 3, 1) == "http://example.test/web/EPSG:3857:2/3/1.jpg"
    kvp = {k: v for k, v in wmts.items() if k != "rest"}
    same_query(js["wmtsKvp"], query(ogc.wmts_tile_url(kvp, 1, 1, 0)))
    assert js["xyz"] == {"spec": {"kind": "xyz", "template": "https://t.example/{z}/{x}/{y}.png"}, "url": ogc.xyz_tile_url("https://{s}.t/{z}/{x}/{-y}.png", 3, 5, 2),
                         "fetched": "https://t.example/4/8/6.png"}
    assert js["epsg"] == ["3857", "3857", "2180", "900913", None]


def test_unsupported_and_bad_input_give_a_sentence(js):
    assert "EPSG:2180" in js["dzialki"] and "aplikacji" in js["dzialki"]  # układ rzutowany jest tylko w aplikacji, nie udajemy obsługi
    assert "EPSG:3857" in js["wmtsNoMerc"]
    assert js["empty"] == "Wpisz adres usługi."
    assert "http" in js["scheme"]
    assert "XML" in js["notXml"]
    assert "zła warstwa" in js["errXml"]
    assert "https" in js["mixed"] and "http://" in js["mixed"]  # strona https nie pobierze usługi na http


def test_xml_entities_and_cdata(js):
    assert js["entities"]["attrs"] == {"x": "&1"} and js["entities"]["text"] == "<b> <c>"


def test_web_host_mirrors_the_python_api(js):
    assert js["connect"]["status"] == "ok" and js["connect"]["kind"] == "wms"
    rows = {name: (ok, note) for name, ok, note in js["connect"]["layers"]}
    assert rows["orto"][0] is True and rows["orto"][1] == "EPSG:3857"
    assert rows["geo"][0] is True and "CRS:84" in rows["geo"][1]
    assert rows["dzialki"][0] is False and "EPSG:2180" in rows["dzialki"][1]
    assert js["added"] == {"name": "orto", "id": "id1"}  # pusta nazwa -> nazwa warstwy, jak w Api.ogc_add
    entry = js["listed"][0]
    assert entry["on"] is False and entry["opacity"] == 1.0 and entry["spec"]["mode"] == "3857"  # krycie przycięte do 0..1
    assert js["reloaded"] == js["listed"]  # lista przeżywa odświeżenie (localStorage)
    assert js["tileOk"] == {"mime": "image/png", "len": 4}
    assert "brak warstwy" in js["tileBad"]["error"] and js["tileUnknown"] == {"error": "nieznana usługa"}
    assert js["addBadLayer"]["status"] == "error"
    assert js["afterRemove"] == "0/0"
    assert js["brokenStore"] == "0/ok"  # zepsuty albo pełny storage nie psuje usług

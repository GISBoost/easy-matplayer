"""Buduje statyczną stronę z odtwarzaczem (GitHub Pages) z folderów runów MATSim.

  uv run --group viz python scripts/web_build.py <katalog z runami> <katalog wyjściowy>

W <katalog z runami> szukane są podfoldery o id z web/scenarios.json (np. demo-kutno). Układ wyniku:
index.html (lista), scenarios.json, player/ (klient z aplikacji), s/<id>/ (boot.en|pl.json, *.bin, data/).
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))


def dir_mb(path):
    return round(sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) / 1e6)


def build_scenario(run, dest, work, flash_off=(), bounds=None):
    """boot.<lang>.json dla obu języków (nazwy klas i komunikaty powstają przy otwarciu), dane raz."""
    from viz_player import i18n
    from viz_player.player import Player, save_pbf

    dest = Path(dest)
    pbf = Path(run) / "osm.pbf"  # wycinek OSM obok runu (budynki, łamane drogi); bez niego szukanie w data/raw/osm
    save_pbf(pbf if pbf.is_file() else None)
    for lang in ("en", "pl"):
        i18n.set_lang(lang)
        player = Player()
        player.open(run, remember=False)
        if player.error:
            raise SystemExit(f"{run}: {player.error}")
        tmp = Path(work) / lang
        player.write_site(tmp)
        dest.mkdir(parents=True, exist_ok=True)
        boot = json.loads((tmp / "boot.json").read_text(encoding="utf-8"))
        boot["flashOff"] = list(flash_off)  # typy aktywności bez błysku na starcie (scenariusz strony; w aplikacji wszystkie włączone)
        if bounds:  # [[s, w], [n, e]] widoku startowego, gdy sieć sięga daleko poza miasto (kolej dalekobieżna w Kelheim i Berlinie)
            boot["bounds"] = bounds
        (dest / f"boot.{lang}.json").write_text(json.dumps(boot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if lang == "en":
            for f in tmp.glob("*.bin"):
                shutil.move(f, dest / f.name)
            shutil.copytree(tmp / "data", dest / "data", dirs_exist_ok=True)


GOATCOUNTER = '<script data-goatcounter="https://gisboostgithub.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'


def main(runs, out):
    runs, out = Path(runs), Path(out)
    scenarios = json.loads((ROOT / "web" / "scenarios.json").read_text(encoding="utf-8"))
    if out.exists():
        shutil.rmtree(out)
    (out / "player").mkdir(parents=True)
    # GoatCounter only on the website copy of the player; the desktop app sends nothing.
    shell = (ROOT / "viz_player" / "shell.html").read_text(encoding="utf-8")
    (out / "player" / "index.html").write_text(shell.replace("</head>", GOATCOUNTER + "</head>", 1), encoding="utf-8")
    shutil.copy(ROOT / "viz_player" / "engine.js", out / "player" / "engine.js")
    shutil.copy(ROOT / "viz_player" / "ogc_web.js", out / "player" / "ogc_web.js")
    shutil.copytree(ROOT / "viz_player" / "vendor", out / "player" / "vendor")
    shutil.copy(ROOT / "web" / "index.html", out / "index.html")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    built = []
    with tempfile.TemporaryDirectory() as work:
        for s in scenarios:
            run = runs / s["id"]
            if not run.is_dir():
                print(f"pomijam {s['id']}: brak folderu {run}")
                continue
            build_scenario(run, out / "s" / s["id"], work, s.get("flash_off", ()), s.get("bounds"))
            s["size_mb"] = dir_mb(out / "s" / s["id"])
            built.append(s)
            print(f"{s['id']}: {s['size_mb']} MB")
    if not built:
        raise SystemExit("żaden scenariusz nie został zbudowany")
    (out / "scenarios.json").write_text(json.dumps(built, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))

"""Writes what the windows say and show of every engine: its figures, story and looks into
godot/game/windows/data/engines.json, and its picture as the Python game draws it, in each look,
into godot/game/windows/engines/.

    uv run python tools/godot/window_engines.py [--words]"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.catalogue import (  # noqa: E402
    FIGURE_TIPS,
    ORIGIN_FIGURES,
    cars_pulled,
    engine_figures,
)
from railroads.sim.grids import HexGrid  # noqa: E402
from railroads.sim.trains import ENGINES, OPENED_BY  # noqa: E402
from railroads.ui.buy_train import FIGURE_ICONS, opened_by  # noqa: E402
from railroads.ui.engine_guide import GUIDE, story  # noqa: E402
from railroads.ui.loading_guide import LOADING_GUIDE  # noqa: E402
from railroads.ui.pixel.projection import PixelProjection  # noqa: E402
from railroads.ui.pixel.train_layer import engine_picture  # noqa: E402
from railroads.ui.pixel.trains import GrownTrainSprites  # noqa: E402
from railroads.ui.pixel.trains import liveries_of  # noqa: E402
from railroads.ui.train_texts import engine_summary, engines_by_kind  # noqa: E402

WINDOWS = ROOT / "godot" / "game" / "windows"
TIMES = 24
# How big a picture may be: twice the display case of the buying screen.
MOST = (1180, 300)


def file_of(engine: str, livery: str | None) -> str:
    return engine if livery is None else f"{engine}-{livery}".replace(" ", "_")


def drawn(engine: str) -> None:
    projection = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0)
    sprites = GrownTrainSprites(tuple(float(v) for v in projection.matrix.ravel()))
    for livery, _ in liveries_of(engine):
        pixels = np.asarray(engine_picture(sprites, projection.matrix, engine, TIMES, livery))
        image = Image.fromarray(
            pixels.astype(np.uint8),
        )
        image = image.crop(image.getbbox())
        share = min(1.0, MOST[0] / image.width, MOST[1] / image.height)
        size = round(image.width * share), round(image.height * share)
        image.resize(size, Image.Resampling.LANCZOS).save(
            WINDOWS / "engines" / f"{file_of(engine, livery)}.webp", quality=92, method=6
        )


def words() -> dict[str, object]:
    engines = {}
    for name, engine in ENGINES.items():
        engines[name] = {
            "title": engine.title,
            "kind": engine.kind.value,
            "line": engine.line.value,
            "price": engine.price,
            "kmh": engine.kmh,
            "tank": engine.tank,
            "cars": engine.cars,
            "pulls": cars_pulled(engine),
            "top_generation": engine.top_generation,
            "opened_by": opened_by(name) if name in OPENED_BY else "",
            "summary": engine_summary(engine),
            "story": story(name),
            "figures": [
                {
                    "icon": FIGURE_ICONS.get(label, chr(0xF05A)),
                    "label": label,
                    "value": value,
                    "what": FIGURE_TIPS.get(label, ""),
                    "origin": label in ORIGIN_FIGURES,
                }
                for label, value in engine_figures(engine, OPENED_BY.get(name))
            ],
            "looks": [
                {"picture": file_of(name, livery), "share": share}
                for livery, share in liveries_of(name)
            ],
        }
    every = [
        {
            "kind": kind.value,
            "engines": sorted(group, key=lambda name: (ENGINES[name].opens[1], name)),
        }
        for kind, group in engines_by_kind(list(ENGINES))
    ]
    return {
        "engines": engines,
        "every": every,
        "guide": [{"head": head, "lines": lines} for head, lines in GUIDE],
        "loading": [{"head": head, "lines": lines} for head, lines in LOADING_GUIDE],
    }


def main() -> None:
    told = json.dumps(words(), separators=(",", ":"), ensure_ascii=False)
    (WINDOWS / "data" / "engines.json").write_text(told + "\n")
    if "--words" in sys.argv:
        return
    (WINDOWS / "engines").mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(drawn, ENGINES))
    print(f"{len(ENGINES)} engines")


if __name__ == "__main__":
    main()

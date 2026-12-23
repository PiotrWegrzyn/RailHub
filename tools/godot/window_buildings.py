"""Writes what the windows show of every kind of building: its picture as the Python game's map draws it
into godot/game/windows/textures/buildings.webp, all on one sheet, and where each lies there, how rare it
is, what it grew from and the goods it makes and wants into godot/game/windows/data/buildings.json.

    uv run python tools/godot/window_buildings.py [--words]"""

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.sim.constructions import GREW_FROM, MERGED, PORT_KINDS, BuildingKind
from railroads.sim.goods import MAKES, NEEDS
from railroads.sim.ladders import Points, gives
from railroads.sim.rarity import RARITY
from railroads.ui.building_pictures import building_thumb
from railroads.ui.search import goods_of, kinds_matching

WINDOWS = ROOT / "godot" / "game" / "windows"
BOX = (112.0, 88.0)
DENSITY = 2
WIDE = 2048
APART = 4


def sheet() -> tuple[Image.Image, dict[str, list[int]]]:
    found = {kind: Image.fromarray(building_thumb(kind, BOX, DENSITY)[0]) for kind in BuildingKind}
    places: dict[str, list[int]] = {}
    x = y = tall = 0
    for kind, picture in sorted(found.items(), key=lambda each: -each[1].height):
        if x + picture.width > WIDE:
            x, y, tall = 0, y + tall + APART, 0
        places[kind.value] = [x, y, picture.width, picture.height]
        x += picture.width + APART
        tall = max(tall, picture.height)
    whole = Image.new("RGBA", (WIDE, y + tall))
    for kind, picture in found.items():
        whole.paste(picture, tuple(places[kind.value][:2]))
    return whole, places


def main() -> None:
    told = WINDOWS / "data" / "buildings.json"
    if "--words" in sys.argv:
        places = {
            name: kind["picture"] for name, kind in json.loads(told.read_text())["kinds"].items()
        }
    else:
        whole, places = sheet()
        whole.save(WINDOWS / "textures" / "buildings.webp", quality=84, method=6)
    kinds = {}
    for kind in kinds_matching(""):
        base = GREW_FROM.get(kind, kind)
        makes = [good.value for good in MAKES.get(kind, {})]
        needs = [need.value for need in NEEDS.get(kind, {})]
        kinds[kind.value] = {
            "picture": places[kind.value],
            "rarity": RARITY[kind].value,
            "base": base.value,
            "size": (base, *MERGED.get(base, ())).index(kind),
            "goods": (makes or needs)[:3],
            "people": sum(many for given, many in gives(kind) if given is Points.POPULATION),
            "makes": bool(makes),
            "trades": sorted(goods_of(kind)),
            "port": kind in PORT_KINDS,
        }
    told.write_text(json.dumps({"kinds": kinds}, separators=(",", ":"), ensure_ascii=False) + "\n")
    print(f"{len(kinds)} kinds")


if __name__ == "__main__":
    main()

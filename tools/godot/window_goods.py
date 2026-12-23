"""Writes what the windows say and show of every good and need into godot/game/windows/icons: goods.json,
with its name, units, colour, the categories shown beside its icon, the kind it is filtered by and, for a
category, what is in it, and good_icons.png with their pictures, where each lies in good_icons.json.

    uv run python tools/godot/window_goods.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image

from railroads.sim.goods import FITS, HANDED_OUT, WIRED, Good, Need
from railroads.sim.trains import GOOD_KG, SELF_COUNTED, UNIT_KG, unit_name
from railroads.ui.pixel.good_icons import ICON_PIXELS, ICONS_INDEX, ICONS_PNG
from railroads.ui.station_stock import category_of
from railroads.ui.theme import GOOD_COLORS, badges_of

ICONS = ROOT / "godot" / "game" / "windows" / "icons"
OUT = ICONS / "goods.json"
# How many empty pixels part the pictures, so that shrunk eight times none runs into the next.
APART = 8


def of(cargo: Good | Need) -> dict[str, object]:
    fits = [each.value for each in FITS.get(cargo, ())] if isinstance(cargo, Need) else []
    told: dict[str, object] = {
        "badges": [need.value for need in badges_of(cargo)],
        "fits": fits,
        "category": category_of(cargo),
    }
    if isinstance(cargo, Need):
        told["handed_out"] = [each.value for each in HANDED_OUT[cargo] if each not in WIRED]
    if isinstance(cargo, Good):
        red, green, blue, _ = GOOD_COLORS[cargo]
        told |= {
            "one": unit_name(cargo, 1),
            "many": unit_name(cargo, 2),
            "kg": GOOD_KG.get(cargo, UNIT_KG),
            "itself": cargo in SELF_COUNTED,
            "colour": [red, green, blue],
        }
    return told


def spread_icons() -> None:
    """The previous game's sheet with its pictures apart."""
    pictures = Image.open(ICONS_PNG).convert("RGBA")
    places = json.loads(ICONS_INDEX.read_text())
    step = ICON_PIXELS + APART
    across, down = (length // ICON_PIXELS * step + APART for length in pictures.size)
    sheet = Image.new("RGBA", (across, down))
    apart = {}
    for name, (x, y) in places.items():
        at = x // ICON_PIXELS * step + APART, y // ICON_PIXELS * step + APART
        sheet.paste(pictures.crop((x, y, x + ICON_PIXELS, y + ICON_PIXELS)), at)
        apart[name] = at
    sheet.save(ICONS / "good_icons.png", optimize=True)
    (ICONS / "good_icons.json").write_text(
        json.dumps(apart, separators=(",", ":"), ensure_ascii=False) + "\n"
    )


def main() -> None:
    told = {need.value: of(need) for need in Need}
    for good in Good:
        # A good and a need of one name share an entry, which tells what meets the need too.
        need = told.get(good.value, {})
        told[good.value] = need | of(good) | {"fits": need.get("fits", [])}
    OUT.write_text(json.dumps(told, separators=(",", ":"), ensure_ascii=False) + "\n")
    spread_icons()
    print(f"{len(told)} goods and needs")


if __name__ == "__main__":
    main()

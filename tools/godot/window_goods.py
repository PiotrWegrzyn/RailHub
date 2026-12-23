"""Writes what the windows say and show of every good and need into godot/game/windows/icons/goods.json:
its name, units, colour, the categories shown beside its icon and, for a category, what is in it.

    uv run python tools/godot/window_goods.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.sim.goods import FITS, HANDED_OUT, WIRED, Good, Need  # noqa: E402
from railroads.sim.trains import GOOD_KG, SELF_COUNTED, UNIT_KG, unit_name  # noqa: E402
from railroads.ui.theme import GOOD_COLORS, badges_of  # noqa: E402

OUT = ROOT / "godot" / "game" / "windows" / "icons" / "goods.json"


def of(cargo: Good | Need) -> dict[str, object]:
    fits = [each.value for each in FITS.get(cargo, ())] if isinstance(cargo, Need) else []
    told: dict[str, object] = {"badges": [need.value for need in badges_of(cargo)], "fits": fits}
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


def main() -> None:
    told = {each.value: of(each) for each in (*Need, *Good)}
    OUT.write_text(json.dumps(told, separators=(",", ":"), ensure_ascii=False) + "\n")
    print(f"{len(told)} goods and needs")


if __name__ == "__main__":
    main()

"""Writes the pages of the help into godot/game/windows/data/help.json: the notes over each page and what
stands in its lists of buildings, goods, cars, engines and ports.

    uv run python tools/godot/window_help.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.catalogue import building_help, engine_help, good_help, running_cost
from railroads.sim.constructions import PORT_KINDS
from railroads.sim.goods import Need
from railroads.sim.ports import TIER_GOODS, TIER_VALUES, monthly
from railroads.sim.rarity import WEIGHT_TARGETS
from railroads.ui.engine_guide import ENGINES_HELP, FUELS_HELP, KINDS_HELP
from railroads.ui.help_window import (
    BUILDINGS_NOTE,
    CARS_NOTE,
    ENGINES_NOTE,
    GOAL_HELP,
    GOODS_NOTE,
    MAP_HELP,
    PORTS_HELP,
    RARITY_HELP,
    TOWNS_HELP,
    amount_text,
)
from railroads.words import plural, tonnes_text

OUT = ROOT / "godot" / "game" / "windows" / "data" / "help.json"


def buildings() -> list[dict[str, object]]:
    rows = []
    for row in building_help():
        port = row.kind in PORT_KINDS
        made = [] if port else [[good.value, amount_text(amount)] for good, amount in row.makes]
        if row.work:
            made.append([Need.WORK.value, amount_text(row.work)])
        rows.append(
            {
                "kind": row.kind.value,
                "group": row.group.value,
                "makes": made,
                "port": port,
                "wants": [
                    [need.value, amount_text(amount), since] for need, amount, since in row.wants
                ],
                "travellers": row.travellers,
                "space": row.space,
                "since": row.since,
                "rarity": row.rarity.value,
            }
        )
    return rows


def goods() -> list[dict[str, object]]:
    return [
        {
            "good": row.good.value,
            "since": row.since,
            "made_by": row.made_by,
            "wanted_by": row.wanted_by,
            "cars": row.car_sizes,
        }
        for row in good_help()
    ]


def engines() -> list[dict[str, object]]:
    rows = []
    for row in engine_help():
        engine = row.engine
        rows.append(
            {
                "engine": row.name,
                "kind": engine.kind.value,
                "power": engine.power.value,
                "fuel": engine.fuel.value,
                "year": engine.year,
                "opened_by": row.opened_by,
                "price": engine.price,
                "speed": f"{engine.kmh:.0f} km/h",
                "pickup": f"full in {engine.pickup:g} s",
                "cars": f"{engine.cars} {plural('car', engine.cars)}{' + dining' if engine.express else ''}",
                "generation": f"up to gen {engine.top_generation}",
                "fare": engine.fare if engine.travellers_only else None,
                "tonnes": f"{tonnes_text(engine.tonnes)} t",
                "slower": f"{engine.slowdown:.0%} slower full",
                "cost": running_cost(engine),
                "range": f"{engine.tank:.0f} cells range" if engine.tank else "no limit",
                "origins": row.origins,
            }
        )
    return rows


def main() -> None:
    told = {
        "buildings": {"note": BUILDINGS_NOTE, "rows": buildings()},
        "rarity": {
            "note": RARITY_HELP,
            "targets": {tier.value: target for tier, target in WEIGHT_TARGETS.items()},
        },
        "goods": {"note": GOODS_NOTE, "rows": goods()},
        "cars": {"note": CARS_NOTE},
        "engines": {"note": ENGINES_NOTE, "rows": engines()},
        "kinds": [
            {"head": "What each kind is for", "lines": KINDS_HELP},
            {"head": "What it runs on", "lines": FUELS_HELP},
            {"head": "Every engine", "lines": ENGINES_HELP},
        ],
        "ports": {
            "note": PORTS_HELP,
            "tiers": [
                {
                    "tier": tier.value,
                    "worth": TIER_VALUES[tier],
                    "goods": [[good.value, f"{monthly(good, tier):,.4g}"] for good in goods],
                }
                for tier, goods in TIER_GOODS.items()
            ],
        },
        "towns": TOWNS_HELP,
        "goal": GOAL_HELP,
        "map": MAP_HELP,
    }
    OUT.write_text(json.dumps(told, separators=(",", ":"), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()

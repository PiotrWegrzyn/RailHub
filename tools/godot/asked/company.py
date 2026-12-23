"""The date, the money and the goal, the saves."""

from typing import Any

from asked.base import Asked
from railroads.sim.clock import SPEEDS
from railroads.sim.company import company_value


def bar(asked: Asked) -> dict[str, Any]:
    clock, railway, goal = asked.clock, asked.railway, asked.game.goal
    finances, tiles = railway.finances, railway.tiles
    month, year = clock.date.split()
    value = company_value(railway)
    return {
        "": {
            "date": f"{clock.day} {month} {year}",
            "day": clock.day,
            "month_name": month,
            "year": int(year),
            "era": tiles.era,
            "era_since": tiles.era_years.get(tiles.era, 0),
            "lowest_supply": min(tiles.supply.values()),
            "paused": clock.paused,
            "speed": clock.speed,
            "speeds": SPEEDS,
            "cash": finances.cash,
            "month": finances.month,
            "last_month": finances.last_month,
            "worth": {name.lower(): amount for name, amount in value.parts()},
            "goal": {
                "difficulty": goal.difficulty.value,
                "target": goal.target,
                "met": goal.met,
                "reached": goal.reached,
                "bankrupt": goal.bankrupt,
                "months_left": goal.months_left,
                "news": [
                    {"title": n.title, "text": n.text, "bad": n.bad, "ends_game": n.ends_game}
                    for n in goal.news
                ],
            },
            "title": asked.saved.title,
        }
    }


def saves(asked: Asked) -> dict[str, Any]:
    title, date = asked.saved.title, asked.clock.date
    year = date.split()[1]
    this = {"title": title, "game": asked.saved.game_id, "problem": ""}
    return {
        "": {
            "folder": "~/Library/Application Support/Railroads/saves",
            "game": asked.saved.game_id,
            "saves": [
                {"name": name, "saved_at": at, "date": when, "problem": ""} | this | more
                for name, at, when, more in (
                    ("autosave 1", "2026-12-23 18:42", date, {"autosave": True}),
                    ("before the bridge", "2026-12-23 17:05", f"March {year}", {}),
                    ("autosave 2", "2026-12-22 21:13", f"January {year}", {"autosave": True}),
                    ("two lines to the coal mine", "2026-12-20 20:31", f"August {year}", {}),
                    (
                        f"{title} \u2013 1865",
                        "2026-12-19 19:20",
                        "January 1865",
                        {"milestone": True},
                    ),
                    (
                        "old game",
                        "",
                        "",
                        {"title": "", "problem": "'old game' was saved in format 4."},
                    ),
                )
            ],
        }
    }


QUESTIONS = {"bar": bar, "saves": saves}

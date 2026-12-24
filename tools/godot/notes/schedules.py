"""What the player set each schedule to do and how the game plans it."""

from typing import Any

from railroads.sim.goods import Mix


def note(saved: Any) -> list[dict[str, Any]]:
    return [
        {
            "name": one.name,
            "label": one.label,
            "by_hand": one.manual,
            "version": one.version,
            "problem": one.problem,
            "tank": one.tank,
            "stops": [
                {
                    "at": list(stop.cell),
                    "refuel_only": stop.refuel_only,
                    "auto": stop.auto,
                    "cars": [
                        [
                            [good.value for good in cargo.goods]
                            if isinstance(cargo, Mix)
                            else [cargo.value],
                            generation,
                            waits,
                        ]
                        for (cargo, generation), waits in zip(
                            stop.asked(), stop.car_waits(), strict=True
                        )
                    ],
                }
                for stop in one.stops
            ],
        }
        for one in saved.game.railway.schedules.all
    ]

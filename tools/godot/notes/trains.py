"""Where each train is and what it does, carries and has earned."""

from railroads.saves import SavedGame
from railroads.sim.trains import Train


def note(saved: SavedGame) -> object:
    railway = saved.game.railway
    network = railway.network
    return {
        train.name: train_of(train, network.position(train))
        | {"way": network.length(train) if train.path else 0.0}
        for train in railway.trains
    }


def train_of(train: Train, at: object) -> dict[str, object]:
    return {
        "status": train.status,
        "at": at,
        "along": train.along,
        "cleared": train.cleared,
        "claims": [
            [cell, start, end, soft, lane] for cell, _, _, start, end, soft, lane in train.claims
        ],
        "length": train.length,
        "waiting": train.waiting,
        "asked": train.asked,
        "pace": train.pace,
        "heading": train.heading,
        "arrivals": train.arrivals,
        "cars": [[car.good, car.load, car.tare] for car in train.cars],
        "takings": train.takings,
        "last_round": train.last_round,
        "leg": train.leg,
    }

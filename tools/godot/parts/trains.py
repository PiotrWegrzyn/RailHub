"""The trains with everything they keep from moment to moment, the schedules they run, and what each
year delivered."""

from railroads.saves import SavedGame
from railroads.sim.goods import Mix
from railroads.sim.schedules import Schedule, loading_of, shape_of
from railroads.sim.trains import Car, Cargo, Stop, Train


def part(saved: SavedGame) -> dict[str, object]:
    railway = saved.game.railway
    schedules = railway.schedules
    version = railway.constructions.railway_version
    return {
        "asks": railway.asks,
        "queue": railway.queue,
        "bought": railway._bought,
        "schedules_made": schedules._made,
        "held": schedules.held,
        "delivered": railway.history.delivered,
        "towns": [[cell, railway.town_of(cell)] for cell in railway.stations()],
        "schedules": [
            schedule_of(one) | {"planned": one.planned_for == schedules._planned_key(one)}
            for one in schedules.all
        ],
        "trains": [train_of(train, version) for train in railway.trains],
    }


def schedule_of(schedule: Schedule) -> dict[str, object]:
    return {
        "name": schedule.name,
        "stops": [stop_of(stop) for stop in schedule.stops],
        "label": schedule.label,
        "manual": schedule.manual,
        "version": schedule.version,
        "problem": schedule.problem,
        "tank": schedule.tank,
        "shaped": schedule.shape == shape_of(schedule.stops),
        "loaded": schedule.loading == loading_of(schedule.stops),
        "rides": schedule.rides,
        "rides_version": schedule.rides_version,
    }


def train_of(train: Train, version: int) -> dict[str, object]:
    came_by, _ = train.came_by
    return {
        "name": train.name,
        "label": train.label,
        "engine": train.engine,
        "stops": [stop_of(stop) for stop in train.stops],
        "cars": [car_of(car) for car in train.cars],
        "length": train.length,
        "heading": train.heading,
        "called": train.called,
        "arrivals": train.arrivals,
        "waiting": train.waiting,
        "queued": train.queued,
        "loaded_at": train.loaded_at,
        "path": way(train.path, train.speeds),
        "came_by": way(came_by, []),
        "along": train.along,
        "status": train.status,
        "pace": train.pace,
        "giving_way": train.giving_way,
        "waited": train.waited,
        "stood": train.stood,
        "gave_way_to": train.gave_way_to,
        "claims": train.claims,
        "claims_for_path": train.claims_for is train.path,
        "cleared": train.cleared,
        "asked": train.asked,
        "lane": train.lane,
        "laid": train.laid_for == version,
        "stranded": train.stranded,
        "first": train.first,
        "platform_check": train.platform_check,
        "leg_length": train.leg_length,
        "reroute_marks": train.reroute_marks,
        "reroute_waits": train.reroute_waits,
        "sanded": train.sanded,
        "platform": train.platform,
        "shed": train.shed,
        "stall": train.stall,
        "schedule": train.schedule,
        "taken": train.taken,
        "refuelling": train.refuelling,
        "away": train.away,
        "takings": train.takings,
        "last_round": train.last_round,
        "leg": train.leg,
    }


def way(points: list[tuple[float, float]], speeds: list[float]) -> dict[str, object] | None:
    return {"points": points, "speeds": speeds} if points else None


def stop_of(stop: Stop) -> dict[str, object]:
    return {
        "cell": stop.cell,
        "cars": [
            {"cargo": cargo_of(cargo), "generation": generation, "wait": wait}
            for (cargo, generation), wait in zip(stop.asked(), stop.car_waits(), strict=True)
        ],
        "refuel_only": stop.refuel_only,
        "auto": stop.auto,
    }


def car_of(car: Car) -> dict[str, object]:
    return {
        "good": car.good,
        "load": car.load,
        "origins": list(car.origins.items()),
        "capacity": car.capacity,
        "dining": car.dining,
        "mix": None if car.mix is None else cargo_of(car.mix),
        "tare": car.tare,
        "generation": car.generation,
        "built": car.built,
    }


def cargo_of(cargo: Cargo) -> object:
    return list(cargo.goods) if isinstance(cargo, Mix) else cargo

"""What the trains window says of trains, their cars and their rides, worked out without drawing."""

from railroads.catalogue import (
    cars_pulled,
    engine_range,
    fares_note,
    most_pulled,
    refuelling,
    track_needed,
)
from railroads.sim.goods import Good, Mix
from railroads.sim.railway import NO_WAY_ON, Railway, Ride
from railroads.sim.trains import (
    ENGINES,
    Engine,
    Kind,
    Train,
)
from railroads.words import dollars, tonnes_text

# How a cargo's worth at a stop is worked out, as freight is paid there.
CARGO_WORTH = (
    "Goods earn their freight for what the buildings around would take at once; the rest "
    "waits at the station. Passengers and mail pay theirs up to as many as the buildings "
    "around want a month."
)


def picker_good(train: Train) -> Good:
    """The good whose cars the generation picker lists: coaches behind an engine carrying only
    passengers and mail."""
    return Good.PASSENGERS if ENGINES[train.engine].travellers_only else Good.COAL


FIRST_TIP = (
    "Sends it on to its next stop at once: it takes the way from every train holding any of\n"
    "it and runs on, past trains standing in its way, keeping behind only a train ahead\n"
    "going its way. For untangling a jam."
)


def car_weight(tonnes: float) -> str:
    """What a full car weighs, under a good to load on a stop card."""
    return f"{tonnes_text(tonnes)} t"


def train_warning(railway: Railway, train: Train) -> str:
    """What the train window warns of first: that no track the train can run on reaches its next
    stop, or that a way between two of its stops is longer than its fuel lasts, so it waits where
    it is; empty when it can go all the way round."""
    destination = railway.destination(train)
    if train.status in NO_WAY_ON and destination is not None:
        return (
            f"{train.status}, {railway.name_of(destination)}: it waits here until track joins them"
        )
    legs = railway.long_legs(train)
    if not legs:
        return ""
    index, leg = legs[0]
    return f"{leg_warning(railway, train, index, leg)}. Add a stop between them to refuel at."


def leg_warning(
    railway: Railway, train: Train, index: int, leg: float, engine: str | None = None
) -> str:
    """That the way from a train's stop to the next is longer than its engine, or the engine
    given, carries fuel for."""
    there = train.stops[(index + 1) % len(train.stops)].cell
    tank = ENGINES[engine or train.engine].tank
    return (
        f"From {railway.name_of(train.stops[index].cell)} to {railway.name_of(there)} is "
        f"{leg:.0f} cells, but it carries fuel for only {tank:.0f}"
    )


def wagons_note(railway: Railway, name: str) -> list[str]:
    """A line saying the engine's cars stay the size of today's wagons until newer ones come,
    when it pulls newer ones than there are yet; none otherwise."""
    era = railway.wagon_era()
    top = ENGINES[name].top_generation
    if top <= era:
        return []
    note = f"Its cars stay generation {era}, the newest there are, until a new era brings "
    return [f"{note}generation {era + 1}"]


def engines_by_kind(names: list[str]) -> list[tuple[Kind, list[str]]]:
    """Engines grouped by what they are for, in the order of Kind, each group newest first:
    the last to come on sale, and of those opening together the last built."""
    groups = [
        (
            kind,
            sorted(
                (n for n in names if ENGINES[n].kind == kind),
                key=lambda n: (-ENGINES[n].opens[1], -ENGINES[n].year),
            ),
        )
        for kind in Kind
    ]
    return [(kind, group) for kind, group in groups if group]


def engine_summary(engine: Engine) -> str:
    """An engine's speed, cars, running cost and what it runs on, for its tooltip."""
    lines = [
        (
            f"{engine.year}, {engine.power.value}: {engine.kmh:.0f} km/h, "
            f"pulls up to {cars_pulled(engine)}"
        ),
        f"Pulls at most {most_pulled(engine)}",
        f"Up to speed in {engine.pickup:g} s",
        (
            f"Costs {dollars(engine.cell_cost, cents=True)} a cell to run, on "
            f"{engine.fuel.value}, with a crew of {engine.crew}"
        ),
        f"Range: {engine_range(engine)} between stops",
    ]
    refuels = refuelling(engine)
    if refuels is not None:
        lines.append(f"Takes on fuel at every station in {refuels}")
    lines.append(f"Pulls cars up to generation {engine.top_generation}")
    fares = fares_note(engine)
    if fares is not None:
        lines.append(fares)
    lines += [f"Runs on {track.lower()} track only" for track in track_needed(engine)]
    return "\n".join(lines)


def carried_in(train: Train, index: int) -> list[Good]:
    """The goods a train's cars bring into its stop at `index`: what it takes on at the stop
    before, past any it only refuels at, so a train can carry them on past a station that has no
    use for them. None where it goes right back to that stop, which pays nothing for its own."""
    if not train.stops:
        return []
    before = train.stops[train.before(index)]
    if before.cell == train.stops[train.onward(index)].cell:
        return []
    goods = (
        good
        for cargo in before.cars
        for good in (cargo.goods if isinstance(cargo, Mix) else (cargo,))
    )
    return list(dict.fromkeys(goods))


def brought_in(railway: Railway, train: Train, index: int) -> dict[Good, float]:
    """Up to how much of each good (carried_in) a train's cars bring into its stop at `index`, each
    car full of the good, or of any one of its goods."""
    if not carried_in(train, index):
        return {}
    brought: dict[Good, float] = {}
    for cargo, asked in train.stops[train.before(index)].asked():
        if not railway.can_carry(train, cargo):
            continue
        mix = cargo if isinstance(cargo, Mix) else None
        for good in cargo.goods if isinstance(cargo, Mix) else (cargo,):
            carries = railway.car_capacity(good, train.engine, mix, asked)
            brought[good] = brought.get(good, 0.0) + carries
    return brought


def signed(amount: float) -> str:
    """Money earned with a plus, money paid with a minus."""
    return f"+{dollars(amount)}" if amount >= 0.5 else dollars(amount)


def ride_rows(ride: Ride) -> list[tuple[str, float, str]]:
    """A ride's bill, a line at a time: what it is for, how much, earned or paid, and what it
    means."""
    return [
        (
            "Cargo",
            ride.cargo,
            f"What its cargo would earn if it were unloaded there now.\n{CARGO_WORTH}",
        ),
        (
            f"Running {ride.cells:.0f} cells",
            -ride.fuel,
            "Its engine's running cost for every cell, loaded or empty, paid as it sets off",
        ),
        (
            f"{ride.loaded} loaded cars",
            -ride.loaded_cars,
            "Every car costs its trip each time the train leaves a stop with it, but not one only for fuel",
        ),
        (
            f"{ride.empty} empty cars",
            -ride.empty_cars,
            "Empty cars cost their trip too: take only the cars the stop can fill",
        ),
        ("Ride earns", ride.net, ""),
    ]


def ride_tiles(ride: Ride, onward: str) -> list[tuple[str, float, str]]:
    """The three figures over a train's route: what its cargo is worth at the next stop, what
    the ride there costs and what it earns after that."""
    costs = ride.fuel + ride.loaded_cars + ride.empty_cars
    return [
        (f"Cargo worth at {onward}", ride.cargo, ride_rows(ride)[0][2]),
        (
            f"Ride costs, {ride.cells:.0f} cells",
            -costs,
            "Fuel for the way and the trip of every car, loaded or empty",
        ),
        ("This ride earns", ride.net, "What its cargo earns there, less what the ride costs"),
    ]

"""What the help window and the README say of every building, good and engine, worked out
without drawing anything: who makes and wants what, when it opens, and an engine's figures."""

from dataclasses import dataclass
from functools import cache

from railroads.sim.constructions import BUILDING_RULES, BuildingKind
from railroads.sim.goods import (
    FITS,
    MAKES,
    NEEDS,
    WORK_MADE,
    Good,
    Need,
    freight_of,
    price_of,
)
from railroads.sim.ladders import PASSENGERS_PER_POINT, POINTS, ladder_of
from railroads.sim.points import Points
from railroads.sim.ports import Tier, tiers_of
from railroads.sim.rarity import RARITY
from railroads.sim.tiles import Tile, good_era, kind_era, opened_from
from railroads.sim.trains import (
    ENGINES,
    GENERATIONS,
    OPENED_BY,
    Engine,
    car_size,
)
from railroads.ui.engine_guide import story
from railroads.ui.engine_origins import origins
from railroads.words import dollars, plural, tonnes_text


def running_cost(engine: Engine) -> str:
    """What an engine costs to run a cell, whatever it pulls, and how many people work it, each
    paid the era's wage a month (Engine.cell_cost, Engine.crew)."""
    return f"{dollars(engine.cell_cost, cents=True)} a cell, crew of {engine.crew}"


def engine_range(engine: Engine) -> str:
    """How far an engine runs on the fuel it takes on setting off."""
    if engine.tank:
        return f"{engine.tank:.0f} cells"
    return "As far as the wires go" if engine.electric else "As far as the guideway goes"


def refuelling(engine: Engine) -> str | None:
    """How long an engine stands taking on fuel at a station; None for those that take none."""
    start, each = engine.refuel_seconds(0), engine.refuel_seconds(1) - engine.refuel_seconds(0)
    return f"{start:g} s and {each:g} s a car" if start else None


def cars_pulled(engine: Engine, dining: bool = True) -> str:
    """The cars an engine pulls at most: "5 cars", a regional unit's coaches or an express's
    coaches and, if `dining`, its dining car."""
    if engine.express and dining:
        return f"{engine.cars} coaches and a dining car"
    if engine.travellers_only:
        return "1 coach" if engine.cars == 1 else f"{engine.cars} coaches"
    return f"{engine.cars} {plural('car', engine.cars)}"


def most_pulled(engine: Engine) -> str:
    """The most an engine pulls, and how much slower it runs pulling that."""
    return f"{tonnes_text(engine.tonnes)} t, {engine.slowdown:.0%} slower"


def fares_note(engine: Engine) -> str | None:
    """What an express or a regional unit carries and how many times the usual fare its passengers
    pay; None for other engines."""
    if not engine.travellers_only:
        return None
    return f"Passengers and mail only, {engine.fare:g} times the fare"


def track_needed(engine: Engine) -> list[str]:
    """The only track an engine runs on, if it needs track of its own."""
    return [
        track
        for track, needed in (("Electrified", engine.electric), ("Maglev", engine.maglev))
        if needed
    ]


# What an engine's figures mean in full, for a tooltip on their labels.
FIGURE_TIPS = {
    "Pulls at most": "The heaviest train it pulls, and how much slower it runs pulling that",
    "Up to speed in": "How long it takes to reach its top speed, whatever it pulls",
    "Costs to run": (
        "What it costs for every cell it runs, loaded or empty, and how many people work it, each"
        " paid the era's wage every month, running or standing"
    ),
    "Takes on fuel in": "How long it stands at every station taking on fuel, while it loads",
    "Fares": "How many times the usual fare its passengers pay; it carries only them and mail",
    "Range": "How far it runs between refuelling stops",
    "Cars": "The newest generation of cars it pulls",
    "On sale from": "The supply tile level that puts it on sale",
    "First built": "The year the first one was built",
}
# The figures saying where an engine comes from rather than what it can do.
ORIGIN_FIGURES = ("On sale from", "First built")


def engine_figures(engine: Engine, opened: tuple[Tile, int] | None = None) -> list[tuple[str, str]]:
    """What an engine can do, as labels and values for its cards on the screen, three to a row:
    what it pulls, how far and fast it runs, what drives it and what it costs to run; then the
    supply tile level that puts it on sale if given and the year it was first built
    (ORIGIN_FIGURES)."""
    figures = [
        ("Pulls up to", cars_pulled(engine)),
        ("Pulls at most", most_pulled(engine)),
        ("Cars", f"Generation {engine.top_generation} at most"),
        ("Range", engine_range(engine)),
        ("Top speed", f"{engine.kmh:.0f} km/h"),
        ("Up to speed in", f"{engine.pickup:g} s"),
        ("Power", f"{engine.power.value.capitalize()}, on {engine.fuel.value}"),
        ("Costs to run", running_cost(engine)),
    ]
    refuels = refuelling(engine)
    if refuels is not None:
        figures.append(("Takes on fuel in", refuels))
    if engine.travellers_only:
        figures.append(("Fares", f"{engine.fare:g} times, no goods"))
    figures += [("Runs on", f"{track} track only") for track in track_needed(engine)]
    if opened is not None:
        tile, level = opened
        figures.append(("On sale from", f"{tile.value.capitalize()} supply {level}"))
    figures.append(("First built", str(engine.year)))
    return figures


@dataclass(frozen=True)
class BuildingHelp:
    kind: BuildingKind
    group: Points
    makes: tuple[tuple[Good, float], ...]
    # Each need, how much of it a month, and from when it is felt ("" for always): a year, or the
    # demand tile level that opens it.
    wants: tuple[tuple[Need, float, str], ...]
    travellers: float
    space: int
    # From when it comes up: a year, its era, or "" for always.
    since: str
    rarity: Tier
    # The work it makes a month, as satisfied as 100%.
    work: float = 0.0


@dataclass(frozen=True)
class GoodHelp:
    good: Good
    price: float
    freight: float
    # From when it is made: its era, or "" for always.
    since: str
    made_by: tuple[str, ...]
    wanted_by: tuple[str, ...]
    # How many units of it a car of each generation of wagons holds, the first first.
    car_sizes: tuple[float, ...]

    @property
    def full_cars(self) -> tuple[float, ...]:
        """What a full car of each generation of it is worth at the market price."""
        return tuple(self.price * size for size in self.car_sizes)


@dataclass(frozen=True)
class EngineHelp:
    name: str
    engine: Engine
    # The supply tile and level that open it for sale, in words.
    opened_by: str
    # The real engines it is drawn after, as names and Wikipedia links.
    origins: tuple[tuple[str, str], ...]
    # What the real engine was and what it was known for.
    story: str


def _opening(kind: BuildingKind) -> str:
    era = kind_era(kind)
    if era > 1:
        return f"era {era}"
    ladder = ladder_of(kind)
    year = 0 if ladder is None else ladder.from_year
    return str(year) if year else ""


@cache
def building_help() -> tuple[BuildingHelp, ...]:
    """Every kind of building, grouped by the points it gives; worked out once, as the open
    window draws them all every frame."""
    rows = [
        BuildingHelp(
            kind,
            POINTS[kind][0],
            tuple(MAKES.get(kind, {}).items()),
            tuple(
                (need, amount, opened_from(kind, need))
                for need, amount in NEEDS.get(kind, {}).items()
            ),
            PASSENGERS_PER_POINT[POINTS[kind][0]] * POINTS[kind][1],
            BUILDING_RULES[kind].space,
            _opening(kind),
            RARITY[kind],
            WORK_MADE.get(kind, 0.0),
        )
        for kind in BuildingKind
    ]
    order = list(Points)
    return tuple(sorted(rows, key=lambda row: order.index(row.group)))


@cache
def good_help() -> tuple[GoodHelp, ...]:
    """Every good, with its market price and what carrying it earns; worked out once."""
    rows = []
    for good in Good:
        needs = {need for need, goods in FITS.items() if good in goods}
        rows.append(
            GoodHelp(
                good,
                price_of(good),
                freight_of(good),
                f"era {good_era(good)}" if good_era(good) > 1 else "",
                (
                    *(kind.value for kind, made in MAKES.items() if good in made),
                    *_drawn_by_ports(good),
                ),
                (
                    *(kind.value for kind, wanted in NEEDS.items() if needs & set(wanted)),
                    *_drawn_by_ports(good),
                ),
                tuple(car_size(good, generation) for generation in range(1, GENERATIONS + 1)),
            )
        )
    return tuple(rows)


def _drawn_by_ports(good: Good) -> tuple[str, ...]:
    """Ports that may draw a good, by the tiers it is in (railroads.sim.ports)."""
    tiers = tiers_of(good)
    if not tiers:
        return ()
    return (f"ports that draw it ({', '.join(tier.value for tier in tiers)})",)


def opened_by(name: str) -> str:
    """The supply tile and level that open an engine for sale, in words."""
    tile, level = OPENED_BY[name]
    return f"{tile.value} supply level {level}"


@cache
def engine_help() -> tuple[EngineHelp, ...]:
    """Every engine in the order the supply levels open them; worked out once."""
    rows = []
    for name, engine in sorted(ENGINES.items(), key=lambda item: item[1].opens[1]):
        rows.append(
            EngineHelp(
                name,
                engine,
                opened_by(name),
                origins(name),
                story(name),
            )
        )
    return tuple(rows)

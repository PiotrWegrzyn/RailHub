"""The tutorial's steps, in order. Each explains something, names what to do and where to click,
and says when it is done: from the game itself, or from what the player has open on the screen
(Seen), which the window tells it every frame. A step with nothing to do is done once read.

A step may take a few clicks; it frames one at a time, the next one to make (Step.spots). What
the player does counts however they do it. A step done goes on to the next by itself, and
the player can always go back to one behind.

The player's progress (Tutorial) is kept with the saved game, so a tutorial saved, loaded or
moved onto a bigger map by land bought goes on where it was."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from railroads.sim.clock import END_YEAR, MONTHS_PER_YEAR, SECONDS_PER_MONTH
from railroads.sim.company import BANKRUPT_MONTHS, BOOK_SHARE, TARGETS, Difficulty
from railroads.sim.constructions import BuildingKind, TrackWidth
from railroads.sim.demolition import DEMOLITION_PER_POINT
from railroads.sim.finance import (
    LEVEL_PRICES,
    STATION_UPKEEP,
    STATION_UPKEEP_RISE,
    TRACK_PRICE,
    TRACK_UPKEEP,
    TRACK_WIDTH_FACTORS,
    TRACK_WIDTH_UPKEEP_FACTORS,
)
from railroads.sim.game import Game
from railroads.sim.goods import (
    FREIGHT_SHARE,
    MERGING,
    MIX_MOST,
    RECIPES,
    TRAVELLERS,
    Good,
    Mix,
    Need,
    freight_of,
)
from railroads.sim.grids import Cell
from railroads.sim.growth import MERGE_STEPS
from railroads.sim.lots import FIRST_FIBONACCI, PRICE_UNIT, Lots, fibonacci
from railroads.sim.ownership import CONTROL, HOLD_MONTHS, LOT, LOTS, PAYBACK_YEARS, SHARES
from railroads.sim.points import Points
from railroads.sim.railway import REACH_LEVEL
from railroads.sim.reach import LOCAL_REACH
from railroads.sim.routes import plan_route
from railroads.sim.schedules import Schedule
from railroads.sim.station_goods import Moved
from railroads.sim.tiles import DEMAND_PICKS, SUPPLY_PICKS
from railroads.sim.trade import BONUS_PER_GOOD, COLLECTION_RADIUS, DELIVERY_RADIUS
from railroads.sim.trains import ENGINES, FIRST_ENGINE, Cargo, Stop, Train
from railroads.tutorial.place import (
    ASHFORD_STATION,
    BREWERY,
    BROOKBY_STATION,
    CAMPS,
    COALBROOK_STATION,
    ELMWOOD_STATION,
    FURNITURE_WORKS,
    MINES,
    SAWMILLS,
    SHOWN_FARM,
    SHOWN_ORCHARD,
)
from railroads.words import counted, dollars, times

# How far from the cell the tutorial marks a station may stand and still count.
NEAR = 2
FIRST_LOT = fibonacci(FIRST_FIBONACCI) * PRICE_UNIT
# What moving a house or field out of the way costs at the least.
MOVE_ASIDE = DEMOLITION_PER_POINT[Points.POPULATION]
# The speed the tutorial asks for while there is something to wait for.
WAITING_SPEED = 6
# The cheap engine that can't reach Brookby, and how far it is.
SHORT_ENGINE = "lion"
LINE_CELLS = BROOKBY_STATION[1] - ASHFORD_STATION[1]
# What the brewery the tutorial shows makes a month, and the hops each beer takes.
BREWING = RECIPES[BuildingKind.BREWERY]
HOPS_A_BEER = BREWING.per_unit[Need.HOPS]
# What the furniture makers make, a small one and the big one the tutorial shows.
SMALL_FURNITURE = RECIPES[BuildingKind.FURNITURE_MAKER]
BIG_FURNITURE = RECIPES[BuildingKind.BIG_FURNITURE_MAKER]
PLANKS_A_PIECE = BIG_FURNITURE.per_unit[Need.PLANKS]
# The speed it asks for while it waits for a train's whole round, as the brewery does for its hops.
ROUND_SPEED = 10
# What Ashford has to share a car with its wheat, in the order the tutorial drags it there.
SHARING = (Good.APPLES, Good.CHICKENS)
# The fewest shares bought at once that give control of a building.
CONTROL_LOT = min(lot for lot in LOTS if lot >= CONTROL * SHARES)
# The tab of the trains window the schedules are on.
SCHEDULES_TAB = "Schedules"
# How many coal cars the tutorial asks for, and how much of a car counts as full.
COAL_CARS = 2
FULL = 0.95


@dataclass(frozen=True)
class Seen:
    """What the player has open and turned on in the window."""

    # The lens tinting the map, by its name, or "satisfaction" while Shift is held.
    lens: str | None = None
    # The cell whose details are open.
    selected: Cell | None = None
    # Whether the supply and demand boards are open.
    boards_open: bool = False
    # Whether the reports are open, and whether what the company's worth is made of shows.
    reports_open: bool = False
    worth_shown: bool = False
    # The tab open in the trains window, and the schedule shown there; None while it is shut.
    trains_tab: str | None = None
    schedule: str | None = None
    # Whether the screen for buying a train is open, and the engine picked on it.
    buying_train: bool = False
    engine: str | None = None
    # How many times as fast as usual time runs, 0 while it stands.
    speed: int = 1
    # What the track tool lays while it is in hand.
    laying: TrackWidth | None = None


def near(game: Game, cell: Cell) -> list[Cell]:
    """The player's stations within NEAR cells of a cell, nearest first."""
    around = game.tile_map.grid.within(cell, NEAR)
    return sorted(
        (station for station in game.railway.stations() if station in around),
        key=lambda station: around[station],
    )


def both_towns(game: Game) -> list[Cell]:
    """The player's station at each town, where there is one."""
    return near(game, ASHFORD_STATION)[:1] + near(game, BROOKBY_STATION)[:1]


def joined(game: Game) -> bool:
    """Whether track joins a station at Ashford to one at Brookby."""
    connected = game.railway.connected()
    return any(station in connected for station in near(game, ASHFORD_STATION)) and any(
        station in connected for station in near(game, BROOKBY_STATION)
    )


def gathered(game: Game) -> bool:
    """Whether a station at Ashford has goods to load."""
    return any(game.railway.station_goods(cell).freight() for cell in near(game, ASHFORD_STATION))


def gathering_told(game: Game) -> str:
    """What a station at Ashford gathered."""
    cell = near(game, ASHFORD_STATION)[0]
    goods = game.railway.station_goods(cell).freight()
    most = sorted(goods.items(), key=lambda each: -each[1])
    return f"Ashford has {_listed(most)}."


def _listed(goods: Iterable[tuple[Good, float]]) -> str:
    """Goods and how much of each: "85 wheat, 13 apples and 15 passengers"."""
    said = [f"{amount:,.0f} {good.value}" for good, amount in goods if amount >= 0.5]
    return " and ".join(filter(None, (", ".join(said[:-1]), *said[-1:])))


@dataclass(frozen=True)
class Line:
    """A schedule from one place to another: its stops there, by their place in it, None for one
    it lacks."""

    schedule: Schedule
    out: int | None
    back: int | None

    @property
    def complete(self) -> bool:
        return self.out is not None and self.back is not None

    def cars(self, index: int | None) -> list[Cargo]:
        return [] if index is None else self.schedule.stops[index].cars


def line(game: Game, seen: Seen | None = None) -> Line | None:
    """The schedule the tutorial works on: of those calling at most of the two towns the one with
    the fewest stops elsewhere, as a train from further off may take on fuel in either, then the
    one the player has open, or else the first."""
    stations = [near(game, cell) for cell in (ASHFORD_STATION, BROOKBY_STATION)]
    towns = {cell for cells in stations for cell in cells}
    shown = None if seen is None else seen.schedule
    lines = [
        Line(schedule, *(_stop_at(schedule.stops, cells) for cells in stations))
        for schedule in game.railway.schedules.all
    ]
    return max(
        lines,
        key=lambda each: (
            (each.out is not None) + (each.back is not None),
            -sum(stop.cell not in towns for stop in each.schedule.stops),
            each.schedule.name == shown,
        ),
        default=None,
    )


def _stop_at(stops: list[Stop], stations: list[Cell]) -> int | None:
    return next((index for index, stop in enumerate(stops) if stop.cell in stations), None)


def has_stops(game: Game) -> bool:
    found = line(game)
    return found is not None and found.complete


def freight_car(cars: list[Cargo]) -> int | None:
    """The place of the first car for goods, not passengers or mail."""
    return next((index for index, cargo in enumerate(cars) if cargo not in TRAVELLERS), None)


def cars_out(game: Game) -> bool:
    """Whether a schedule takes two cars or more out of Ashford, one of them for goods."""
    found = line(game)
    if found is None:
        return False
    cars = found.cars(found.out)
    return len(cars) > 1 and freight_car(cars) is not None


def cars_back(game: Game) -> bool:
    """Whether a schedule takes two cars or more back from Brookby."""
    found = line(game)
    return found is not None and len(found.cars(found.back)) > 1


def train_runs(game: Game) -> bool:
    """Whether a train runs between the two towns behind an engine that can get there."""
    return _runs(game, line(game))


def _runs(game: Game, found: Line | None) -> bool:
    schedules = game.railway.schedules
    return (
        found is not None
        and found.complete
        and any(
            not schedules.cannot_run(found.schedule, train.engine)
            for train in schedules.trains(found.schedule)
        )
    )


def delivered(game: Game) -> bool:
    """Whether a train brought Brookby something."""
    return any(_delivery_month(game, cell) for cell in near(game, BROOKBY_STATION))


def _delivery_month(game: Game, station: Cell) -> Moved | None:
    """What went through a station in the latest month trains brought it anything."""
    goods = game.railway.station_goods(station)
    months = (goods.moved, *reversed(goods.months_moved))
    return next((month for month in months if any(month.unloaded.values())), None)


def delivery_told(game: Game) -> str:
    """What the first train brought Brookby and what it earned."""
    month = next(
        filter(None, (_delivery_month(game, cell) for cell in near(game, BROOKBY_STATION))), None
    )
    if month is None:
        return ""
    paid = sum(
        _worth(game, good, amount)
        for taken in (month.at_once, month.handed)
        for (_, good), amount in taken.items()
    )
    return f"The train brought {_listed(month.unloaded.items())}. You earned {dollars(paid)}."


def mixed(goods: int) -> Callable[[Game, Seen], bool]:
    """Whether any car out of a stop takes whichever of this many goods or more."""

    def done(game: Game, seen: Seen) -> bool:
        return any(
            isinstance(cargo, Mix) and len(cargo.goods) >= goods
            for schedule in game.railway.schedules.all
            for stop in schedule.stops
            for cargo in stop.cars
        )

    return done


def _mixed_load(game: Game) -> tuple[Good, float] | None:
    """What a car of several goods carries now, if any train pulls one loaded."""
    return next(
        (
            (car.good, car.load)
            for train in game.railway.trains
            for car in train.cars
            if car.mix is not None and car.load >= 0.5
        ),
        None,
    )


def mix_told(game: Game) -> str:
    """Which of its goods a car of several took."""
    load = _mixed_load(game)
    if load is None:
        return ""
    good, amount = load
    worth = _worth(game, good, amount)
    return (
        f"This time it took {amount:,.0f} {good.value}, worth up to {dollars(worth)}. Next time "
        "it may be another."
    )


def lot_offers(lots: Lots | None) -> list[Cell]:
    """The middle of every lot on offer, on the map."""
    if lots is None:
        return []
    cells = []
    for lot in lots.offers:
        cells.append(lots.middle_cell(lot))
    return cells


def price_of_a_lot(game: Game) -> float:
    return 0.0 if game.lots is None else game.lots.price()


def price_of_control(game: Game) -> float:
    """What shares enough to control the marked orchard cost, if the player owns none yet."""
    owners = game.growth.owners
    price = owners.lot_price(SHOWN_ORCHARD, BuildingKind.ORCHARD)
    return 0.0 if price is None or owners.count() else price * CONTROL_LOT / LOT


def shares_told(game: Game) -> str:
    """What the first shares the player bought bring a month."""
    owners = game.growth.owners
    for kind in owners.kinds():
        for cell in owners.cells():
            owned = int(owners.shares(kind)[cell])
            whole = owners.price_to_buy(kind, cell)
            if not owned or whole is None:
                continue
            month = whole / PAYBACK_YEARS / MONTHS_PER_YEAR * owned / SHARES
            control = (
                " You control it now, so a gold dollar hangs over it."
                if owners.controls(cell, kind)
                else ""
            )
            return (
                f"Your {owned} shares of the {kind.value} bring up to {dollars(month)} a "
                f"month.{control}"
            )
    return ""


def costs_told(game: Game) -> str:
    """What stations and track cost last month."""
    books = game.finances.last_month
    stations, track = (-books.get(f"{what} upkeep", 0.0) for what in ("station", "track"))
    if not stations and not track:
        return ""
    return (
        f"Last month your stations cost {dollars(stations)} and your track {dollars(track)} to "
        "keep."
    )


def price_of_a_level(game: Game) -> float:
    """What raising the station at Brookby a level costs, if it is still at the first."""
    return 0.0 if raised(game) else LEVEL_PRICES[0]


def raised(game: Game) -> bool:
    """Whether a station at Brookby was raised a level."""
    return any(game.railway.level(cell) > 1 for cell in near(game, BROOKBY_STATION))


def reach_told(game: Game) -> str:
    """How far the raised station reaches now."""
    station = max(near(game, BROOKBY_STATION), key=game.railway.level)
    delivery, collection = game.railway.reach(station)
    return (
        f"It now hands goods out {delivery} cells away and gathers them from {collection}, "
        "passengers too."
    )


def hops_car(game: Game) -> bool:
    """Whether a car out of Ashford takes hops."""
    found = line(game)
    return found is not None and _cars_for(found, Good.HOPS) > 0


def beer_brewed(game: Game) -> float:
    """How much beer the marked brewery handed out last month."""
    trade = game.growth.last_trade
    if trade is None:
        return 0.0
    gave = trade.goods_gave.get((BuildingKind.BREWERY, Good.BEER))
    row, col = BREWERY
    here = trade.cells == row * game.tile_map.grid.shape[1] + col
    return 0.0 if gave is None else float(gave[0][here].sum())


def beer_told(game: Game) -> str:
    """What the brewery made of its hops, and what both are worth."""

    beer = beer_brewed(game)
    hops = beer * HOPS_A_BEER
    return (
        f"It brewed {beer:,.0f} beer of {hops:,.0f} hops. The hops earned you "
        f"{dollars(_worth(game, Good.HOPS, hops))}; the beer would earn "
        f"{dollars(_worth(game, Good.BEER, beer))} by train."
    )


def station_by(game: Game, place: Cell) -> Cell | None:
    """The player's station nearest a place the tutorial marks."""
    return next(iter(near(game, place)), None)


def branch_joined(place: Cell) -> Callable[[Game, Seen], bool]:
    """Whether track joins a station by a place to the rest of the railway."""
    return lambda game, seen: station_by(game, place) in game.railway.connected()


def branch_cells(place: Cell) -> Callable[[Game], list[Cell]]:
    """Where to build the station by a place, and then that and Brookby's, to join them."""

    def cells(game: Game) -> list[Cell]:
        station = station_by(game, place)
        return [place] if station is None else [station, *near(game, BROOKBY_STATION)[:1]]

    return cells


def price_of_a_branch(place: Cell) -> Callable[[Game], float]:
    """What a station by a place, its track to Brookby and a train cost at most, if there is no
    such station yet."""

    def price(game: Game) -> float:
        towns = near(game, BROOKBY_STATION)
        if not towns or station_by(game, place) is not None:
            return 0.0
        route = plan_route(game.constructions, place, towns[0], bridging=game.bridging())
        track = None if route is None else game.track_quote(route).price
        station = game.station_quote(place).price
        return (station or 0.0) + (track or 0.0) + ENGINES[FIRST_ENGINE].price

    return price


def line_from(game: Game, start: Cell, end: Cell) -> Line | None:
    """The schedule calling at the station by a place, for choice one whose trains run on from
    there to another."""
    starts, ends = near(game, start), near(game, end)
    lines = [
        Line(schedule, _stop_at(schedule.stops, starts), _stop_at(schedule.stops, ends))
        for schedule in game.railway.schedules.all
    ]
    return max(
        (each for each in lines if each.out is not None),
        key=lambda each: (_runs(game, each), each.complete),
        default=None,
    )


def coal_line(game: Game) -> Line | None:
    """The schedule from the station among the mines to Brookby."""
    return line_from(game, COALBROOK_STATION, BROOKBY_STATION)


def planks_line(game: Game) -> Line | None:
    """The schedule from the station by the sawmills to Ashford."""
    return line_from(game, ELMWOOD_STATION, ASHFORD_STATION)


def _coal_trains(game: Game) -> list[Train]:
    found = coal_line(game)
    return [] if found is None else game.railway.schedules.trains(found.schedule)


def _takes(cargo: Cargo, good: Good) -> bool:
    return good in (cargo.goods if isinstance(cargo, Mix) else (cargo,))


def _cars_for(found: Line, good: Good) -> int:
    """How many cars take a good where a line starts."""
    return sum(_takes(cargo, good) for cargo in found.cars(found.out))


def coal_runs(game: Game) -> bool:
    """Whether a train with a car for coal runs from the mines to Brookby."""
    found = coal_line(game)
    return found is not None and _runs(game, found) and _cars_for(found, Good.COAL) > 0


def coal_round(game: Game) -> float | None:
    """What the last whole round of a train from the mines made, None before the first."""
    return next(
        (train.last_round for train in _coal_trains(game) if train.last_round is not None), None
    )


def _held_up(game: Game) -> Train | None:
    """A train standing at a signal for another."""
    return next((train for train in game.railway.trains if train.giving_way), None)


def shared_track(game: Game) -> list[Cell]:
    """The ends of the track both trains run on, where they wait for each other: where the lines
    meet, and Brookby's station."""
    track = {piece.cell for piece in game.constructions.track()}
    meeting = [cell for cell in track if len(game.constructions.track_at(cell)) > 1]
    return [*meeting, *near(game, BROOKBY_STATION)[:1]] if meeting else both_towns(game)


def signal_seen(game: Game) -> bool:
    """Whether a train stands at a signal, or the train from the mines got round without."""
    return _held_up(game) is not None or coal_round(game) is not None


def signal_told(game: Game) -> str:
    """Which train waits for which."""
    train = _held_up(game)
    if train is None:
        return ""
    titles = game.railway.titles()
    name, other = (titles.get(each, each) for each in (train.name, train.giving_way))
    return f"{name} is waiting for {other}."


def doubled(game: Game) -> bool:
    """Whether half the line between the towns or as much track elsewhere is double or wider."""
    wide = {track.cell for track in game.constructions.track() if track.width > TrackWidth.SINGLE}
    return len(wide) >= LINE_CELLS // 2


def price_of_a_second_track(game: Game) -> float:
    """What a second track between the towns costs, if there is none yet."""
    ends = both_towns(game)
    if doubled(game) or len(ends) < 2:
        return 0.0
    route = plan_route(game.constructions, *ends, TrackWidth.DOUBLE, bridging=game.bridging())
    return 0.0 if route is None else game.track_quote(route).price or 0.0


def coal_ride(game: Game) -> float | None:
    """What the last ride of a train from the mines to its next stop made, None before one."""
    found = coal_line(game)
    if found is None or found.out is None:
        return None
    return found.schedule.rides.get(found.out)


def ride_told(game: Game) -> str:
    """What the ride from the mines made."""
    made = coal_ride(game)
    if made is None:
        return ""
    if made < 0:
        return (
            f"The coal train lost {dollars(-made)} on its way to Brookby: it left before the "
            "station had enough coal to pay for the ride."
        )
    return (
        f"The coal train made {dollars(made)} on its way to Brookby. With both cars full it would "
        "make more."
    )


def _waits_for(found: Line | None, good: Good) -> bool:
    """Whether a line's trains wait where it starts for every car they take a good in to fill."""
    if found is None or found.out is None:
        return False
    stop = found.schedule.stops[found.out]
    waits = [
        wait for cargo, wait in zip(stop.cars, stop.car_waits(), strict=True) if _takes(cargo, good)
    ]
    return bool(waits) and all(waits)


def waits_for_coal(game: Game) -> bool:
    """Whether a train from the mines waits for every car it takes coal in to fill."""
    return _waits_for(coal_line(game), Good.COAL)


def planks_run(game: Game) -> bool:
    """Whether a train waiting for a full car of planks runs from the sawmills to Ashford."""
    found = planks_line(game)
    return found is not None and _runs(game, found) and _waits_for(found, Good.PLANKS)


def _best_month(game: Game, place: Cell, good: Good) -> Moved | None:
    """The one of the last months trains brought a place most of a good in."""
    months = [
        month
        for cell in near(game, place)
        for goods in (game.railway.station_goods(cell),)
        for month in (goods.moved, *goods.months_moved)
    ]
    return max(months, key=lambda month: month.unloaded.get(good, 0.0), default=None)


def _earned_by(game: Game, month: Moved, good: Good) -> float:
    """What a good earned at a station in a month: what buildings took as it came and after."""
    return sum(
        _worth(game, good, amount)
        for taken in (month.at_once, month.handed)
        for (_, each), amount in taken.items()
        if each is good
    )


def full_load(game: Game) -> bool:
    """Whether trains brought Brookby in a month as much coal as the coal train's cars carry."""
    found, month = coal_line(game), _best_month(game, BROOKBY_STATION, Good.COAL)
    if found is None or month is None:
        return False
    cars = min(_cars_for(found, Good.COAL), COAL_CARS)
    full = cars * game.railway.car_capacity(Good.COAL, FIRST_ENGINE)
    return month.unloaded.get(Good.COAL, 0.0) >= max(FULL * full, 1.0)


def full_load_told(game: Game) -> str:
    """What the full train brought, and what Brookby took of it at once."""
    month = _best_month(game, BROOKBY_STATION, Good.COAL)
    if month is None:
        return ""
    amount = month.unloaded.get(Good.COAL, 0.0)
    taken = sum(some for (_, good), some in month.at_once.items() if good is Good.COAL)
    left = amount - taken
    rest = " The rest waits at the station for next month." if left >= 1 else ""
    return (
        f"The train brought {amount:,.0f} coal and you earned "
        f"{dollars(_worth(game, Good.COAL, taken))}.{rest}"
    )


def stages_told(game: Game) -> str:
    """What a unit of each stage from the forest to furniture earns by train."""
    log, plank, piece = (
        dollars(_worth(game, good, 1.0)) for good in (Good.LOGS, Good.PLANKS, Good.FURNITURE)
    )
    return f"By train a log earns you {log}, a plank {plank} and a piece of furniture {piece}."


def furniture_waiting(game: Game) -> float:
    """How much furniture the station at Ashford holds."""
    return sum(
        game.railway.station_goods(cell).stockpile.get(Good.FURNITURE, 0.0)
        for cell in near(game, ASHFORD_STATION)
    )


def furniture_told(game: Game) -> str:
    """What the planks train brought, and what the furniture maker left for the next train."""
    month = _best_month(game, ASHFORD_STATION, Good.PLANKS)
    waiting = f"{furniture_waiting(game):,.0f} furniture"
    if month is None or not month.unloaded.get(Good.PLANKS):
        return f"{waiting} waits at your station."
    return (
        f"The train brought {month.unloaded[Good.PLANKS]:,.0f} planks and you earned "
        f"{dollars(_earned_by(game, month, Good.PLANKS))}. Ashford's own homes took some of the "
        f"furniture made of them, and {waiting} waits at your station."
    )


def furniture_car(game: Game) -> bool:
    """Whether a car out of Ashford takes furniture."""
    found = line(game)
    return found is not None and _cars_for(found, Good.FURNITURE) > 0


def furniture_brought(game: Game) -> bool:
    """Whether trains brought Brookby furniture."""
    month = _best_month(game, BROOKBY_STATION, Good.FURNITURE)
    return month is not None and month.unloaded.get(Good.FURNITURE, 0.0) >= 1


def chain_told(game: Game) -> str:
    """What the furniture earned, against the planks in it and the logs those were."""
    month = _best_month(game, BROOKBY_STATION, Good.FURNITURE)
    if month is None:
        return ""
    pieces = month.unloaded.get(Good.FURNITURE, 0.0)
    planks = pieces * PLANKS_A_PIECE
    return (
        f"{pieces:,.0f} furniture earned you {dollars(_earned_by(game, month, Good.FURNITURE))}. "
        f"The {planks:,.0f} planks in it earned {dollars(_worth(game, Good.PLANKS, planks))}, and "
        f"as logs they would have earned {dollars(_worth(game, Good.LOGS, planks))}."
    )


def _worth(game: Game, good: Good, amount: float) -> float:
    """What this much of a good earns."""
    return amount * freight_of(good) * game.railway.price_factor(good)


type Spots = Callable[[Game, Seen], tuple[str, ...]]


def spots(*names: str) -> Spots:
    """The same buttons to frame all through a step."""
    return lambda game, seen: names


def to_schedules(seen: Seen) -> tuple[str, ...]:
    """The button that leads to the schedules next; none once they are open."""
    if seen.trains_tab is None:
        return ("trains",)
    return () if seen.trains_tab == SCHEDULES_TAB else (f"tab:{SCHEDULES_TAB}",)


def _schedule_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    return to_schedules(seen) or ("new_schedule",)


def _stop_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """The list of stations, and on it the one missing."""
    if leading := to_schedules(seen):
        return leading
    found = line(game, seen)
    missing = ASHFORD_STATION if found is None or found.out is None else BROOKBY_STATION
    names = [f"stop:{game.railway.name_of(cell)}" for cell in near(game, missing)[:1]]
    return ("add_stop", *names)


def _car_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """Wheat to load at Ashford until a car takes goods, then passengers."""
    found = line(game, seen)
    if leading := to_schedules(seen):
        return leading
    if found is None or found.out is None:
        return ()
    good = Good.WHEAT if freight_car(found.cars(found.out)) is None else Good.PASSENGERS
    return (f"cargo:{found.out}:{good.value}",)


def _car_back_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """Passengers to load at Brookby, then mail."""
    found = line(game, seen)
    if leading := to_schedules(seen):
        return leading
    if found is None or found.back is None:
        return ()
    good = Good.MAIL if Good.PASSENGERS in found.cars(found.back) else Good.PASSENGERS
    return (f"cargo:{found.back}:{good.value}",)


def _buy_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """The way to the first engine's Buy button, which is framed only once that one is picked."""
    if seen.buying_train:
        return ("buy_engine",) if seen.engine == FIRST_ENGINE else (f"engine:{FIRST_ENGINE}",)
    return to_schedules(seen) or ("buy_train",)


def _at_speed(speed: int) -> Spots:
    """The button for a speed, unless time runs as fast already."""
    return lambda game, seen: () if seen.speed >= speed else (f"speed:{speed}",)


def _another_car_spots(good: Good) -> Spots:
    """The way to a good to load at Ashford on the train to Brookby."""

    def way(game: Game, seen: Seen) -> tuple[str, ...]:
        found = line(game, seen)
        if found is None or found.out is None:
            return to_schedules(seen)
        return _open_schedule(found, seen) or (f"cargo:{found.out}:{good.value}",)

    return way


def _branch_spots(place: Cell) -> Spots:
    """The tool for the station by a place, then the one for its track."""
    return lambda game, seen: (
        ("tool:Station",) if station_by(game, place) is None else ("tool:Track",)
    )


def _open_schedule(found: Line, seen: Seen) -> tuple[str, ...]:
    """What leads to a schedule of several; none once it is open."""
    return to_schedules(seen) or (
        () if found.schedule.name == seen.schedule else (f"schedule:{found.schedule.name}",)
    )


def _new_train_spots(start: Cell, end: Cell, good: Good, cars: int, waits: bool = False) -> Spots:
    """A new schedule from one place to another, its stops, its cars for a good, the lock on them
    if it `waits` for a full load, and a train for it, one at a time."""

    def way(game: Game, seen: Seen) -> tuple[str, ...]:
        if seen.buying_train:
            return _buy_spots(game, seen)
        if leading := to_schedules(seen):
            return leading
        found = line_from(game, start, end)
        if found is None:
            new = any(
                each.name == seen.schedule and not each.stops for each in game.railway.schedules.all
            )
            return _adding(game, start) if new else ("new_schedule",)
        if leading := _open_schedule(found, seen):
            return leading
        if found.back is None:
            return _adding(game, end)
        if _cars_for(found, good) < cars:
            return (f"cargo:{found.out}:{good.value}",)
        if waits and not _waits_for(found, good):
            return (f"locks:{found.out}",)
        return ("buy_train",)

    return way


def _adding(game: Game, place: Cell) -> tuple[str, ...]:
    """The list of stations, and on it the one by a place."""
    return ("add_stop", *(f"stop:{game.railway.name_of(cell)}" for cell in near(game, place)[:1]))


def _second_track_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    if seen.laying is None:
        return ("tool:Track",)
    return ("width:Double",) if seen.laying == TrackWidth.SINGLE else ()


def _full_load_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """The way to the lock at the head of the coal train's cars."""
    found = coal_line(game)
    if found is None:
        return to_schedules(seen)
    return _open_schedule(found, seen) or (f"locks:{found.out}",)


def _drag_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    """The next good to share a car with wheat, to load at Ashford, and the car there to drop it
    on."""
    if leading := to_schedules(seen):
        return leading
    found = line(game, seen)
    car = None if found is None else freight_car(found.cars(found.out))
    if found is None or car is None:
        return ()
    cargo = found.cars(found.out)[car]
    taken = cargo.goods if isinstance(cargo, Mix) else (cargo,)
    good = next((good for good in (*SHARING, Good.WHEAT) if good not in taken), None)
    return () if good is None else (f"cargo:{found.out}:{good.value}", f"car:{found.out}:{car}")


@dataclass(frozen=True)
class Step:
    title: str
    # What it explains, a paragraph each.
    text: tuple[str, ...]
    # What to do, and when it is done; nothing to do for a step that only explains.
    task: str = ""
    done: Callable[[Game, Seen], bool] | None = None
    # The cells to click on the map and the buttons to click (railroads.ui.spotlight).
    cells: Callable[[Game], list[Cell]] = lambda game: []
    spots: Spots = lambda game, seen: ()
    # The cells to take the view to, if not to those to click on the map.
    sights: Callable[[Game], list[Cell]] = lambda game: []
    # Whether the first of its spots is dragged onto the second, with an arrow between them.
    drags: bool = False
    # The money the step gives as it begins, taken back if it is skipped, and what it tells once it
    # is done.
    gift: Callable[[Game], float] = lambda game: 0.0
    told: Callable[[Game], str] = lambda game: ""
    # Whether the step goes on in the trains window; the others begin with the map in sight.
    in_windows: bool = False
    # Whether a click on its cell opens the card of what stands there, beside which the cell is
    # shown rather than under it.
    opens_card: bool = False
    # Whether the tutorial stands on the left, clear of the lenses and what they say.
    on_left: bool = False
    # If the task is to open something and look at it, what the player does when they have seen
    # enough: only then does the step go on by itself.
    looks: str = ""


BASICS: tuple[Step, ...] = (
    Step(
        "Welcome to RailHub",
        (
            (
                "It is 1850. Ashford grows more food than it eats, and Brookby goes hungry. Join "
                "them by rail: towns pay for what your trains bring, and grow faster the better "
                "they are supplied."
            ),
            "Drag the map to look around and scroll to zoom in and out.",
            "Do what a step asks and it goes on by itself. The arrow at the bottom goes back.",
        ),
    ),
    Step(
        "A station",
        (
            (
                f"A station gathers what buildings within {COLLECTION_RADIUS} cells have left over "
                "(the blue line) and hands goods out to those right around it (shaded). Raising "
                "its level later widens both."
            ),
        ),
        "Pick Station in the bar at the bottom (1) and click the marked cell in Ashford.",
        lambda game, seen: bool(near(game, ASHFORD_STATION)),
        lambda game: [ASHFORD_STATION],
        spots("tool:Station"),
    ),
    Step(
        "A second station",
        (
            (
                "Brookby has no farm near, so its houses go short of food. A station there can "
                "hand them what your trains bring."
            ),
        ),
        "Pick Station again and click the marked cell in Brookby.",
        lambda game, seen: bool(near(game, BROOKBY_STATION)),
        lambda game: [BROOKBY_STATION],
        spots("tool:Station"),
    ),
    Step(
        "Track",
        (
            (
                f"Track costs {dollars(TRACK_PRICE)} a cell on flat land, and more in hills, over "
                "water or through mountains. Buildings in its way are moved aside, from "
                f"{dollars(MOVE_ASIDE)} each, and that angers people."
            ),
        ),
        "Pick Track (2), click the Ashford station, then the Brookby station.",
        lambda game, seen: joined(game),
        both_towns,
        spots("tool:Track"),
    ),
    Step(
        "Time",
        (
            (
                "Buildings fill your stations as each month ends. A month lasts "
                f"{SECONDS_PER_MONTH:.0f} seconds, or less if you speed time up. Space stops it "
                "whenever you want to think."
            ),
        ),
        f"Press x{WAITING_SPEED} at the top and wait until Ashford has goods to load.",
        lambda game, seen: gathered(game),
        spots=_at_speed(WAITING_SPEED),
        sights=lambda game: near(game, ASHFORD_STATION)[:1],
        told=gathering_told,
    ),
    Step(
        "A schedule",
        ("Trains run by schedules: a list of stops they go round and round.",),
        f"Open Trains (T) and its {SCHEDULES_TAB} tab, and press New schedule.",
        lambda game, seen: bool(game.railway.schedules.all),
        spots=_schedule_spots,
        in_windows=True,
    ),
    Step(
        "Its stops",
        ("A train runs from the first stop to the last, then starts again from the first.",),
        "Press Add a stop and pick Ashford, then once more for Brookby.",
        lambda game, seen: has_stops(game),
        spots=_stop_spots,
        in_windows=True,
    ),
    Step(
        "Cars",
        (
            (
                "Ashford supplies shows what it has; a green edge means Brookby wants it. Each "
                "click adds a car. A car costs a little every time it leaves a stop, full or not, "
                "so take only those that fill."
            ),
        ),
        "Under Ashford, click wheat in Ashford supplies, then passengers.",
        lambda game, seen: cars_out(game),
        spots=_car_spots,
        in_windows=True,
    ),
    Step(
        "The way back",
        (
            (
                "Each stop has cars of its own, so a train can bring something else home. "
                "Passengers and mail go both ways."
            ),
        ),
        "Under Brookby, click passengers in Brookby supplies, then mail.",
        lambda game, seen: cars_back(game),
        spots=_car_back_spots,
        in_windows=True,
    ),
    Step(
        "A train",
        (
            (
                "An engine carries fuel for only so many cells. The "
                f"{ENGINES[SHORT_ENGINE].title} is cheap, but it goes "
                f"{ENGINES[SHORT_ENGINE].tank:.0f} and Brookby is {LINE_CELLS} away. The "
                f"{ENGINES[FIRST_ENGINE].title} goes {ENGINES[FIRST_ENGINE].tank:.0f}."
            ),
        ),
        f"Press Buy a train, pick the {ENGINES[FIRST_ENGINE].title} and buy it.",
        lambda game, seen: train_runs(game),
        spots=_buy_spots,
        in_windows=True,
    ),
    Step(
        "The first delivery",
        (
            (
                "You are paid when buildings take goods out of your stations: "
                f"{FREIGHT_SHARE:.0%} of the good's market price. They take only what they are "
                "short of, so bring what is missing."
            ),
        ),
        f"Press x{WAITING_SPEED} again and watch your train bring its first load to Brookby.",
        lambda game, seen: delivered(game),
        spots=_at_speed(WAITING_SPEED),
        sights=both_towns,
        told=delivery_told,
    ),
    Step(
        "One car, two goods",
        (
            (
                f"A car can take whichever of up to {MIX_MOST} goods you drop on it. Passengers "
                "and mail need cars of their own."
            ),
        ),
        f"Open Trains and its {SCHEDULES_TAB} tab. Under Ashford, drag another good, such as "
        "apples, from Load here onto the wheat car.",
        mixed(2),
        spots=_drag_spots,
        drags=True,
        in_windows=True,
    ),
    Step(
        "A third good",
        (
            (
                "The car carries one of its goods at a time, never two together: whichever earns "
                "most of what the station has."
            ),
        ),
        "Drag one more good onto the same car, such as chickens.",
        mixed(MIX_MOST),
        spots=_drag_spots,
        drags=True,
        in_windows=True,
    ),
    Step(
        "What will it take?",
        (
            (
                "New cars join the train at its next visit. The small padlock over a car makes "
                "the train wait until that car is full; open, it leaves with what there is."
            ),
        ),
        f"Press x{WAITING_SPEED} and watch the train load its new car at Ashford.",
        lambda game, seen: _mixed_load(game) is not None,
        spots=_at_speed(WAITING_SPEED),
        sights=both_towns,
        told=mix_told,
    ),
)


GOODS: tuple[Step, ...] = (
    Step(
        "Making and using goods",
        (
            (
                "Every month a building hands what it makes to those around it first, up to "
                f"{LOCAL_REACH} cells away. That earns you nothing: only what is left over comes "
                "to your station."
            ),
        ),
        "Right-click the marked farm to see who got its wheat last month.",
        lambda game, seen: seen.selected == SHOWN_FARM,
        lambda game: [SHOWN_FARM],
        opens_card=True,
        looks="close its card",
    ),
    Step(
        "Satisfaction",
        (
            (
                "Satisfaction is how much of what it needs a building got. Food matters most to "
                f"homes, and extras such as beer add {BONUS_PER_GOOD:.0%} each. The more satisfied "
                "buildings are, the faster more come up, so the towns you serve grow."
            ),
        ),
        "Turn on the Satisfaction lens above the minimap, or hold Shift.",
        lambda game, seen: seen.lens == "satisfaction",
        spots=spots("lens:satisfaction"),
        sights=both_towns,
        on_left=True,
        looks="turn the lens off, or let go of Shift",
    ),
    Step(
        "Out of reach",
        (
            (
                "Your station in Brookby hands goods out only to the buildings "
                f"{DELIVERY_RADIUS} cell around it. The brewery stands a cell too far, so it would "
                "stay dry however many hops you brought."
            ),
        ),
        "Right-click the marked brewery to see what it needs.",
        lambda game, seen: seen.selected == BREWERY,
        lambda game: [BREWERY],
        opens_card=True,
        looks="close its card",
    ),
    Step(
        "A wider station",
        (
            (
                f"Up to level {REACH_LEVEL} each level reaches a cell further. Level 2 costs "
                f"{dollars(LEVEL_PRICES[0])}, and the station's upkeep goes from "
                f"{dollars(STATION_UPKEEP[0])} to {dollars(STATION_UPKEEP[1])} a month, so raise "
                "one where there is more to reach. You have been given the money."
            ),
        ),
        "Right-click the Brookby station and press Upgrade.",
        lambda game, seen: raised(game),
        lambda game: near(game, BROOKBY_STATION)[:1],
        spots("upgrade_station"),
        gift=price_of_a_level,
        told=reach_told,
    ),
    Step(
        "Hops for the brewery",
        (
            (
                "Now that the brewery is within reach, Load here outlines hops in green: Brookby "
                "wants them. If the train has no place left, click a car you can spare to take "
                "it off."
            ),
        ),
        f"Open Trains and its {SCHEDULES_TAB} tab. Under Ashford, click hops in Load here.",
        lambda game, seen: hops_car(game),
        spots=_another_car_spots(Good.HOPS),
        in_windows=True,
    ),
    Step(
        "From hops to beer",
        (
            (
                "Works turn goods into dearer ones or into more of them, so a chain of them earns "
                "more at every stage. A brewery makes "
                f"{BREWING.most:.0f} beer of {BREWING.most * HOPS_A_BEER:.0f} hops a month."
            ),
        ),
        f"Press x{ROUND_SPEED} and wait until the hops come and the brewery brews.",
        lambda game, seen: beer_brewed(game) >= 1,
        spots=_at_speed(ROUND_SPEED),
        sights=both_towns,
        told=beer_told,
    ),
    Step(
        "Where it all goes",
        (
            (
                "A building you open shows its trade last month on the map: red lines from where "
                "its goods came, green ones to where they went. Homes near the brewery now drink "
                "its beer, which lifts their satisfaction."
            ),
        ),
        "Right-click the brewery again.",
        lambda game, seen: seen.selected == BREWERY,
        lambda game: [BREWERY],
        opens_card=True,
        looks="close its card",
    ),
)


TRAINS: tuple[Step, ...] = (
    Step(
        "Coal in the hills",
        (
            (
                f"Homes in Brookby have nothing to heat with, and {counted(len(MINES))} mines in the hills "
                "dig coal no one there takes. New track can join the track you have: trains find "
                "the shortest way through all of it."
            ),
            "You have been given the money for the station, its track and a train.",
        ),
        "Build a station on the marked cell, then lay track from it to the Brookby station.",
        branch_joined(COALBROOK_STATION),
        branch_cells(COALBROOK_STATION),
        _branch_spots(COALBROOK_STATION),
        sights=lambda game: [COALBROOK_STATION, *both_towns(game)],
        gift=price_of_a_branch(COALBROOK_STATION),
    ),
    Step(
        "A coal train",
        (
            (
                "Every schedule has trains of its own. This one carries coal to Brookby and, to "
                "keep it simple, comes home with nothing."
            ),
        ),
        f"Open Trains, press New schedule, add Coalbrook and then Brookby, load {COAL_CARS} cars "
        f"of coal at Coalbrook and buy a {ENGINES[FIRST_ENGINE].title}.",
        lambda game, seen: coal_runs(game),
        spots=_new_train_spots(COALBROOK_STATION, BROOKBY_STATION, Good.COAL, COAL_CARS),
        in_windows=True,
    ),
    Step(
        "Red signals",
        (
            (
                "Trains going opposite ways can't pass on a single track. Signals let one through, "
                "and the other stands at a red one until the way is clear."
            ),
        ),
        f"Press x{WAITING_SPEED} and watch until one train has to wait for the other.",
        lambda game, seen: signal_seen(game),
        spots=_at_speed(WAITING_SPEED),
        sights=shared_track,
        told=signal_told,
    ),
    Step(
        "A second track",
        (
            (
                "On double track trains pass each other. It costs "
                f"{times(TRACK_WIDTH_FACTORS[TrackWidth.DOUBLE])} as much as single and "
                f"{dollars(TRACK_UPKEEP * TRACK_WIDTH_UPKEEP_FACTORS[TrackWidth.DOUBLE], cents=True)} "
                f"a cell a month to keep instead of {dollars(TRACK_UPKEEP, cents=True)}, so lay it "
                "where trains wait, not everywhere. You have been given the money."
            ),
        ),
        "Pick Track (2) and Double beside it, then click the Ashford station and the Brookby "
        "station.",
        lambda game, seen: doubled(game),
        both_towns,
        _second_track_spots,
        gift=price_of_a_second_track,
    ),
    Step(
        "What a ride earns",
        (
            (
                "An engine costs the same for every cell it runs, with full cars or empty ones, "
                "and every car costs a little each time it leaves a stop. Trains shows what each "
                "train's last ride and whole round made after that, and a loss in red."
            ),
        ),
        f"Press x{ROUND_SPEED} and wait until the coal train gets to Brookby.",
        lambda game, seen: coal_ride(game) is not None,
        spots=_at_speed(ROUND_SPEED),
        sights=lambda game: [*near(game, COALBROOK_STATION)[:1], *both_towns(game)],
        told=ride_told,
    ),
    Step(
        "Wait for a full load",
        (
            (
                "With its padlocks shut a train stands at the station until its cars are full. "
                "That suits goods that keep, like coal. Passengers and mail wait only a month, so "
                "leave theirs open. The big padlock shuts them all, the small ones one car each."
            ),
        ),
        "Open Trains and the coal train's schedule, and click the big padlock before its coal "
        "cars.",
        lambda game, seen: waits_for_coal(game),
        spots=_full_load_spots,
        in_windows=True,
    ),
    Step(
        "A train that pays",
        (
            (
                "When a train loses money, look for empty cars, a long way home with nothing, or "
                "time spent at red signals. A second train on the same line earns only if there is "
                "more to carry."
            ),
        ),
        f"Press x{ROUND_SPEED} and wait until a full coal train comes to Brookby.",
        lambda game, seen: full_load(game),
        spots=_at_speed(ROUND_SPEED),
        sights=lambda game: [*near(game, COALBROOK_STATION)[:1], *both_towns(game)],
        told=full_load_told,
    ),
)


WORKS: tuple[Step, ...] = (
    Step(
        "A works standing still",
        (
            (
                "Works turn goods into dearer ones. This one makes furniture, but stands still: "
                "it must have planks, and no one near Ashford saws any. Wax is only a bonus: with "
                "it the works would make more, but it never replaces the planks."
            ),
        ),
        "Right-click the marked furniture maker to see what it needs.",
        lambda game, seen: seen.selected == FURNITURE_WORKS,
        lambda game: [FURNITURE_WORKS],
        opens_card=True,
        looks="close its card",
    ),
    Step(
        "Planks from the forest",
        (
            (
                f"At Elmwood {counted(len(CAMPS))} logging camps feed the sawmills beside them. "
                f"Works hand goods on by themselves up to {LOCAL_REACH} cells away, and you earn "
                "nothing by it. Ashford is far past that, so here the planks need your train."
            ),
        ),
        "Right-click the marked sawmills.",
        lambda game, seen: seen.selected == SAWMILLS,
        lambda game: [SAWMILLS],
        opens_card=True,
        told=stages_told,
        looks="close their card",
    ),
    Step(
        "A station in the woods",
        (
            (
                "What the sawmills have left over goes to a station near them. Join it to the "
                "track you have at Brookby, and trains can run on from there to Ashford."
            ),
            "You have been given the money for the station, its track and a train.",
        ),
        "Build a station on the marked cell, then lay track from it to the Brookby station.",
        branch_joined(ELMWOOD_STATION),
        branch_cells(ELMWOOD_STATION),
        _branch_spots(ELMWOOD_STATION),
        sights=lambda game: [ELMWOOD_STATION, *near(game, BROOKBY_STATION)[:1]],
        gift=price_of_a_branch(ELMWOOD_STATION),
    ),
    Step(
        "A train for the planks",
        (
            (
                "Ashford is further from Elmwood than the "
                f"{ENGINES[FIRST_ENGINE].title} goes on its fuel, "
                f"{ENGINES[FIRST_ENGINE].tank:.0f} cells. "
                "That is no trouble: it stops at Brookby on the way to take on more."
            ),
        ),
        "Open Trains, press New schedule, add Elmwood and then Ashford, load a car of planks at "
        f"Elmwood, shut its padlock and buy a {ENGINES[FIRST_ENGINE].title}.",
        lambda game, seen: planks_run(game),
        spots=_new_train_spots(ELMWOOD_STATION, ASHFORD_STATION, Good.PLANKS, 1, waits=True),
        in_windows=True,
    ),
    Step(
        "The first furniture",
        (
            (
                "The train waits until its car is full. The furniture maker takes the planks as "
                "they come, and as the month ends it hands out what it made of them: to homes "
                "nearby first, then to your station."
            ),
        ),
        f"Press x{ROUND_SPEED} and wait until Ashford's station has furniture.",
        lambda game, seen: furniture_waiting(game) >= 1,
        spots=_at_speed(ROUND_SPEED),
        sights=lambda game: [*near(game, ELMWOOD_STATION)[:1], *both_towns(game)],
        told=furniture_told,
    ),
    Step(
        "The last stage",
        (
            (
                "Homes in Brookby go short of common goods, and furniture is one of them. Your "
                "first train goes there already, so give it one more car. If it has no place "
                "left, click a car you can spare to take it off."
            ),
        ),
        "Open Trains and the schedule from Ashford to Brookby. Under Ashford, click furniture in "
        "Load here.",
        lambda game, seen: furniture_car(game),
        spots=_another_car_spots(Good.FURNITURE),
        in_windows=True,
    ),
    Step(
        "What a chain earns",
        (
            (
                "Each stage is worth more than the one before, so a chain pays best when your "
                "trains carry its last stages too. If a works stands still, look at its card for "
                "what it must have and doesn't get."
            ),
        ),
        f"Press x{ROUND_SPEED} and wait until the furniture comes to Brookby.",
        lambda game, seen: furniture_brought(game),
        spots=_at_speed(ROUND_SPEED),
        sights=both_towns,
        told=chain_told,
    ),
    Step(
        "From small to big",
        (
            (
                "The better a works is supplied, the sooner another of its kind comes up. "
                f"{counted(MERGING[0]).capitalize()} of a kind within {MERGE_STEPS} cells merge "
                f"into a big one, and {counted(MERGING[1])} big ones into a mega one. Big ones "
                f"make more: this one {BIG_FURNITURE.most:.0f} furniture a month, "
                f"{counted(MERGING[0])} small ones {MERGING[0] * SMALL_FURNITURE.most:.0f}."
            ),
        ),
        "Right-click the furniture maker again.",
        lambda game, seen: seen.selected == FURNITURE_WORKS,
        lambda game: [FURNITURE_WORKS],
        opens_card=True,
        looks="close its card",
    ),
)


COMPANY: tuple[Step, ...] = (
    Step(
        "Passengers and towns",
        (
            (
                "Passengers and mail ride only between different towns, each in its own colour. "
                "Those no train takes are gone the next month."
            ),
        ),
        "Turn on the Towns lens.",
        lambda game, seen: seen.lens == "towns",
        spots=spots("lens:towns"),
        sights=both_towns,
        on_left=True,
        looks="turn the lens off",
    ),
    Step(
        "What it all costs",
        (
            (
                "Stations and track cost money every month, even with no train running. A station "
                f"of level 1 costs {dollars(STATION_UPKEEP[0])} and of level 2 "
                f"{dollars(STATION_UPKEEP[1])}, and {STATION_UPKEEP_RISE:.0%} more every year. "
                "Reports list what came in and what went out, by month, quarter or year."
            ),
        ),
        "Open Reports (G, or the chart at the top).",
        lambda game, seen: seen.reports_open,
        spots=spots("reports"),
        told=costs_told,
        looks="close the reports",
    ),
    Step(
        "Shares",
        (
            (
                "With shares of a building, your part of what it makes goes to your stations "
                "first. They pay you its market price, and you earn the freight as well once it "
                "is used. A full station buys no more, so choose what your trains carry, such as "
                "these apples."
            ),
            (
                f"{CONTROL:.0%} gives control: you can keep its goods for your own trains. Shares "
                f"can be sold {HOLD_MONTHS // MONTHS_PER_YEAR} years after you buy them. You have "
                f"been given the money for {CONTROL_LOT} of them."
            ),
        ),
        f"Right-click the marked orchard, press Shares, then Buy {CONTROL_LOT}.",
        lambda game, seen: game.growth.owners.count() > 0,
        lambda game: [SHOWN_ORCHARD],
        spots("shares", f"buy_shares:{CONTROL_LOT}"),
        opens_card=True,
        gift=price_of_control,
        told=shares_told,
    ),
    Step(
        "Supply and demand",
        (
            (
                f"Every January you raise {SUPPLY_PICKS} supply cards and {DEMAND_PICKS} demand "
                "card. Supply brings new "
                "buildings and engines but lowers prices; demand opens new buyers and raises them. "
                "The game waits while you choose."
            ),
        ),
        "Open the supply and demand boards (Y, or the scales at the top) and hover the marks "
        "over a card.",
        lambda game, seen: seen.boards_open,
        spots=spots("boards"),
        looks="close the boards",
    ),
    Step(
        "More land",
        (
            (
                "Land past the map's edge is sold a lot at a time, the first for "
                f"{dollars(FIRST_LOT)} and each next one dearer. It comes as built up as the rest. "
                "You have been given the money for one."
            ),
        ),
        "Click a padlocked lot past the map's edge and confirm.",
        lambda game, seen: game.lots is not None and game.lots.bought > 0,
        lambda game: lot_offers(game.lots),
        gift=price_of_a_lot,
    ),
    Step(
        "The goal, and debt",
        (
            (
                f"The goal is what your company is worth on 1 January {END_YEAR}: "
                f"{dollars(TARGETS[Difficulty.NORMAL])} on Normal. It counts your cash, your shares "
                f"and {BOOK_SHARE:.0%} of what your stations, track and trains cost today."
            ),
            (
                "Upkeep is charged even if you have no cash left. Begin "
                f"{BANKRUPT_MONTHS} months in a row in debt and the company goes bankrupt, which "
                "ends the game."
            ),
        ),
        "Rest the mouse on your company's worth at the top to see what it is made of.",
        lambda game, seen: seen.worth_shown,
        spots=spots("worth"),
        looks="move the mouse away",
    ),
    Step(
        "Your own game",
        (
            (
                "Start small: one short line from where there is food to spare to a town that goes "
                "hungry, with passengers and mail both ways. Let it earn before you build the next, "
                "and keep some cash for the upkeep."
            ),
            (
                "Then look for what towns are short of. Help (H) lists every building, good and "
                "engine."
            ),
            (
                "You can play on here, or press the house at the top for the main menu and start a "
                "new game."
            ),
        ),
        spots=spots("menu"),
    ),
)


@dataclass(frozen=True)
class Chapter:
    """A part of the tutorial that can be played on its own."""

    title: str
    # What it teaches, and about how many minutes it takes.
    about: str
    minutes: int
    steps: tuple[Step, ...]

    @property
    def first(self) -> int:
        """The place of its first step in STEPS."""
        return STEPS.index(self.steps[0])


CHAPTERS = (
    Chapter("Basics", "Stations, track, a train and its first delivery", 7, BASICS),
    Chapter("Goods", "Who gets what, how far a station reaches and a first chain", 4, GOODS),
    Chapter("Trains", "A second line, signals, double track and full loads", 6, TRAINS),
    Chapter("Works", "What works need, and a chain from the forest to furniture", 6, WORKS),
    Chapter("The company", "Costs, shares, supply and demand, land and the goal", 5, COMPANY),
)
# Every step, the chapters one after another.
STEPS: tuple[Step, ...] = tuple(step for chapter in CHAPTERS for step in chapter.steps)


def chapter_of(step: int) -> Chapter:
    """The chapter a step of STEPS is in."""
    return next(chapter for chapter in reversed(CHAPTERS) if step >= chapter.first)


# How long a step done stays before it goes on by itself, and how many letters of its text the
# player reads a second.
DONE_SECONDS = 1.5
READ_LETTERS = 20.0


def reading_seconds(*texts: str) -> float:
    """How long reading this takes."""
    return sum(map(len, texts)) / READ_LETTERS


@dataclass
class Tutorial:
    """How far the player has got: the step shown, the steps done and the last step begun."""

    step: int = 0
    finished: set[int] = field(default_factory=set)
    begun: int = -1
    # The step it starts at, the furthest back the player can go.
    start: int = 0
    # The money each step gave and has not taken back.
    given: dict[int, float] = field(default_factory=dict)
    # What each step told once it was done, if it tells anything.
    told: dict[int, str] = field(default_factory=dict)
    # Whether the player folded the tutorial away to a small plate, and whether it is over.
    folded: bool = False
    closed: bool = False
    # For how many seconds the step has been shown, how many are left until it goes on by itself
    # and of how many; none left to wait for a step that goes on only by a click.
    shown: float = 0.0
    left: float | None = None
    wait: float = 0.0
    # Whether the player still looks at what the step had them open, whether the mouse on the
    # window holds it there, and whether the step shown came by itself.
    looking: bool = False
    held: bool = False
    by_itself: bool = False

    @property
    def current(self) -> Step | None:
        if self.closed or self.step >= len(STEPS):
            return None
        return STEPS[self.step]

    @property
    def done(self) -> bool:
        """Whether the step shown is done: read, or its task done once."""
        step = self.current
        return step is not None and (step.done is None or self.step in self.finished)

    @property
    def ends_chapter(self) -> bool:
        """Whether the step shown is the last of its chapter."""
        return self.step + 1 == len(STEPS) or chapter_of(self.step + 1) != chapter_of(self.step)

    def update(self, game: Game, seen: Seen, passed: float = 0.0) -> None:
        """Begins the step shown, once, and notes whether its task is done; `passed` seconds
        later a step done that long goes on by itself."""
        step = self.current
        if step is None:
            return
        begins = self.begun != self.step
        if begins:
            self._begin(step, game)
        self.shown += passed
        if step.done is None:
            return
        if self.step not in self.finished:
            if not step.done(game, seen):
                return
            self.finished.add(self.step)
            told = step.told(game)
            if told:
                self.told[self.step] = told
            self.looking = bool(step.looks)
            if not self.ends_chapter:
                self._wait(DONE_SECONDS + reading_seconds(told), step, begins or self.looking)
            return
        if self.left is None:
            return
        if self.looking:
            if step.done(game, seen):
                return
            self.looking = False
            self._wait(DONE_SECONDS, step, unread=True)
        if not self.held:
            self.left -= passed
        if self.left <= 0:
            self._show(self.step + 1, by_itself=True)

    def _begin(self, step: Step, game: Game) -> None:
        """Begins the step shown: takes back what the steps skipped before it gave, and gives
        what it has to give, as much as the player doesn't hold from it yet."""
        for behind, given in self.given.items():
            if behind < self.step and behind not in self.finished:
                back = min(given, max(game.finances.cash, 0.0))
                game.finances.spend(back, "tutorial")
                self.given[behind] = given - back
        self.begun = self.step
        if self.step in self.finished:
            return
        held = self.given.get(self.step, 0.0)
        if (more := step.gift(game) - held) > 0:
            game.finances.earn(more, "tutorial")
            self.given[self.step] = held + more

    def _wait(self, seconds: float, step: Step, unread: bool) -> None:
        """Has the step go on by itself in so many seconds, or later if it may be `unread`, done
        without the player having to read what to do, and has not been shown long enough for
        that."""
        if unread:
            read = reading_seconds(step.title, *step.text, step.task, self.told.get(self.step, ""))
            seconds = max(seconds, read - self.shown)
        self.left = self.wait = seconds

    def _show(self, step: int, by_itself: bool = False) -> None:
        self.step = step
        self.by_itself = by_itself
        self.shown = 0.0
        self.left = None
        self.looking = False

    def next(self) -> None:
        """Goes on to the next step, if the one shown is done."""
        if self.done:
            self._show(self.step + 1)

    def skip(self) -> None:
        """Goes on to the next step, done or not."""
        if self.current is not None:
            self._show(self.step + 1)

    @property
    def can_go_back(self) -> bool:
        return self.current is not None and self.step > self.start

    def back(self) -> None:
        """Goes back to the step before, which then stays until the player goes on."""
        if self.can_go_back:
            self._show(self.step - 1)

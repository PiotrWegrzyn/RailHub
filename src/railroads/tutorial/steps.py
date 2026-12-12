"""The tutorial's steps, in order. Each explains something, names what to do and where to click,
and says when it is done: from the game itself, or from what the player has open on the screen
(Seen), which the window tells it every frame. A step with nothing to do is done once read.

A step may take a few clicks; it frames one at a time, the next one to make (Step.spots). What
the player does counts however they do it.

The player's progress (Tutorial) is kept with the saved game, so a tutorial saved, loaded or
moved onto a bigger map by land bought goes on where it was."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from railroads.sim.clock import MONTHS_PER_YEAR, SECONDS_PER_MONTH
from railroads.sim.constructions import BuildingKind
from railroads.sim.demolition import DEMOLITION_PER_POINT
from railroads.sim.finance import LEVEL_PRICES, STATION_UPKEEP, TRACK_PRICE
from railroads.sim.game import Game
from railroads.sim.goods import (
    FREIGHT_SHARE,
    MIX_MOST,
    RECIPES,
    TRAVELLERS,
    Good,
    Mix,
    Need,
    freight_of,
)
from railroads.sim.grids import Cell
from railroads.sim.lots import FIRST_FIBONACCI, PRICE_UNIT, Lots, fibonacci
from railroads.sim.ownership import CONTROL, HOLD_MONTHS, LOTS
from railroads.sim.points import Points
from railroads.sim.railway import REACH_LEVEL
from railroads.sim.reach import LOCAL_REACH
from railroads.sim.schedules import Schedule
from railroads.sim.station_goods import Moved
from railroads.sim.tiles import DEMAND_PICKS, SUPPLY_PICKS
from railroads.sim.trade import BONUS_PER_GOOD, COLLECTION_RADIUS, DELIVERY_RADIUS
from railroads.sim.trains import ENGINES, FIRST_ENGINE, Cargo, Stop
from railroads.tutorial.place import ASHFORD_STATION, BREWERY, BROOKBY_STATION, SHOWN_FARM
from railroads.words import dollars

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
# The speed it asks for while the brewery waits for its hops, which takes a round or two.
BREWING_SPEED = 10
# What Ashford has to share a car with its wheat, in the order the tutorial drags it there.
SHARING = (Good.APPLES, Good.CHICKENS)
# The tab of the trains window the schedules are on.
SCHEDULES_TAB = "Schedules"


@dataclass(frozen=True)
class Seen:
    """What the player has open and turned on in the window."""

    # The lens tinting the map, by its name, or "satisfaction" while Shift is held.
    lens: str | None = None
    # The cell whose details are open.
    selected: Cell | None = None
    # Whether the supply and demand boards are open.
    boards_open: bool = False
    # The tab open in the trains window, and the schedule shown there; None while it is shut.
    trains_tab: str | None = None
    schedule: str | None = None
    # Whether the screen for buying a train is open, and the engine picked on it.
    buying_train: bool = False
    engine: str | None = None
    # How many times as fast as usual time runs, 0 while it stands.
    speed: int = 1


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
    """A schedule between the two towns: its stops at Ashford and at Brookby, by their place in
    it, None for one it lacks."""

    schedule: Schedule
    out: int | None
    back: int | None

    @property
    def complete(self) -> bool:
        return self.out is not None and self.back is not None

    def cars(self, index: int | None) -> list[Cargo]:
        return [] if index is None else self.schedule.stops[index].cars


def line(game: Game, seen: Seen | None = None) -> Line | None:
    """The schedule the tutorial works on: of those calling at most of the two towns the one the
    player has open, or else the first."""
    stations = [near(game, cell) for cell in (ASHFORD_STATION, BROOKBY_STATION)]
    shown = None if seen is None else seen.schedule
    lines = [
        Line(schedule, *(_stop_at(schedule.stops, cells) for cells in stations))
        for schedule in game.railway.schedules.all
    ]
    return max(
        lines,
        key=lambda each: (
            (each.out is not None) + (each.back is not None),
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
    schedules = game.railway.schedules
    found = line(game)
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
        amount * freight_of(good) * game.railway.price_factor(good)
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
    worth = amount * freight_of(good) * game.railway.price_factor(good)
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
    return found is not None and any(
        Good.HOPS in (cargo.goods if isinstance(cargo, Mix) else (cargo,))
        for cargo in found.cars(found.out)
    )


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

    def worth(good: Good, amount: float) -> str:
        return dollars(amount * freight_of(good) * game.railway.price_factor(good))

    beer = beer_brewed(game)
    hops = beer * HOPS_A_BEER
    return (
        f"It brewed {beer:,.0f} beer of {hops:,.0f} hops. The hops earned you "
        f"{worth(Good.HOPS, hops)}; the beer would earn {worth(Good.BEER, beer)} by train."
    )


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


def _hops_spots(game: Game, seen: Seen) -> tuple[str, ...]:
    if leading := to_schedules(seen):
        return leading
    found = line(game, seen)
    return () if found is None or found.out is None else (f"cargo:{found.out}:{Good.HOPS.value}",)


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
    # The cells to take the view to where there is nothing to click on the map.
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
                "Load here shows what Ashford has; a green edge means Brookby wants it. Each "
                "click adds a car. A car costs a little every time it leaves a stop, full or not, "
                "so take only those that fill."
            ),
        ),
        "Under Ashford, click wheat in Load here, then passengers.",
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
        "Under Brookby, click passengers in Load here, then mail.",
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
        spots=_hops_spots,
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
        f"Press x{BREWING_SPEED} and wait until the hops come and the brewery brews.",
        lambda game, seen: beer_brewed(game) >= 1,
        spots=_at_speed(BREWING_SPEED),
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
    ),
    Step(
        "Shares",
        (
            (
                "You can buy shares of any building that makes something. Your part of what it "
                f"makes goes to your stations first, and they pay you for it. With {CONTROL:.0%} "
                "you control the building. Shares can be sold "
                f"{HOLD_MONTHS // MONTHS_PER_YEAR} years after you buy them."
            ),
        ),
        f"Right-click the marked farm, press Shares, then Buy {LOTS[0]}.",
        lambda game, seen: game.growth.owners.count() > 0,
        lambda game: [SHOWN_FARM],
        spots("buy_shares"),
        opens_card=True,
    ),
    Step(
        "Supply and demand",
        (
            (
                f"Every January you raise {SUPPLY_PICKS} supply cards and {DEMAND_PICKS} demand "
                "card. Supply brings new "
                "buildings and engines but lowers prices; demand opens new buyers and raises them."
            ),
        ),
        "Open the supply and demand boards (Y, or the scales at the top) and hover the marks "
        "over a card.",
        lambda game, seen: seen.boards_open,
        spots=spots("boards"),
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
        "That's it",
        (
            (
                "Find what a town is short of, and bring it. Raise a station's level to reach more "
                "buildings, lay double track where trains wait for each other, and on long lines "
                "leave a station on the way to refuel at."
            ),
            (
                "Help (H) lists every building, good and engine. To play a real game, leave for "
                "the main menu with the house at the top and start a new one."
            ),
        ),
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
    Chapter("The company", "Towns, shares, supply and demand, and more land", 3, COMPANY),
)
# Every step, the chapters one after another.
STEPS: tuple[Step, ...] = tuple(step for chapter in CHAPTERS for step in chapter.steps)


def chapter_of(step: int) -> Chapter:
    """The chapter a step of STEPS is in."""
    return next(chapter for chapter in reversed(CHAPTERS) if step >= chapter.first)


@dataclass
class Tutorial:
    """How far the player has got: the step shown, the steps done and the last step begun."""

    step: int = 0
    finished: set[int] = field(default_factory=set)
    begun: int = -1
    # The money the step begun last gave.
    given: float = 0.0
    # What each step told once it was done, if it tells anything.
    told: dict[int, str] = field(default_factory=dict)
    # Whether the player folded the tutorial away to a small plate, and whether it is over.
    folded: bool = False
    closed: bool = False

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

    def update(self, game: Game, seen: Seen) -> None:
        """Begins the step shown, once, taking back what a step skipped gave, and notes whether
        its task is done."""
        step = self.current
        if step is None:
            return
        if self.begun != self.step:
            if self.given and self.begun not in self.finished:
                left = min(self.given, max(game.finances.cash, 0.0))
                game.finances.spend(left, "tutorial")
            self.begun = self.step
            self.given = step.gift(game)
            if self.given:
                game.finances.earn(self.given, "tutorial")
        if step.done is None or self.step in self.finished or not step.done(game, seen):
            return
        self.finished.add(self.step)
        if told := step.told(game):
            self.told[self.step] = told

    def next(self) -> None:
        """Goes on to the next step, if the one shown is done."""
        if self.done:
            self.step += 1

    def skip(self) -> None:
        """Goes on to the next step, done or not."""
        if self.current is not None:
            self.step += 1

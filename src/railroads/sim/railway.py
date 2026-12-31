"""Trains: they run along laid track from stop to stop, starting at the first. Each stop says
which cars, up to MAX_CARS, the train pulls on to the next one; each car carries one good, up to
its car_size of it.

At each stop a train unloads its cars into the station, freight to be handed out or carried on by
another train and passengers and mail to go on their way, swaps them for that stop's cars and fills
those from the station's stockpile and from freight the buildings around it have no use for. Freight
remembers where it came from: it earns money only when buildings at another station take it, and
back at its own station it just returns to the stockpile. Stations deal with the buildings around
them once a month, when goods are shared out (railroads.sim.economy): they hand what trains brought
to buildings within DELIVERY_RADIUS cells, and take every spare good made within COLLECTION_RADIUS
cells into their stockpile, up to its cars' worth of each good (railroads.sim.station_goods). Each
of the MAX_LEVEL levels a station is raised to widens both by a cell and adds LEVEL_CARS cars of
room for each good, and each storage upgrade a few more (storage_cars). Every month each station
costs its level's upkeep, the same for every station, rising every year.

Cargo earns money by the demand around the station that hands it out (railroads.sim.demand). Trains
cost their engine's price, every car car_trip_price by its generation and size each time a train leaves a stop with it, and every
month stations and track cost their upkeep. Each train pays its engine's running cost for every cell
to its next stop as it sets off (Engine.cell_cost), and can't set off for a stop further than
its fuel takes it.

Trains set off from a stand and pick up speed over their engine's pickup time. They keep out of
each other's way by block signals (railroads.sim.signals): a train runs on past a signal only once
the way beyond it is set for it, and the way is set for the trains in the order they asked for it;
a train that had to stop sets off again from a stand.

The engines, cars, stops and trains are in railroads.sim.trains, what stations hold in
railroads.sim.station_goods, the way along the track in railroads.sim.track_network, and what a
train does calling at a station in railroads.sim.calls; Railway owns them all and runs the trains.
"""

import itertools
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import cache
from types import MappingProxyType
from typing import TYPE_CHECKING

from railroads.places import StationNames
from railroads.sim import tiles as boards
from railroads.sim.calls import StationCalls
from railroads.sim.clock import SECONDS_PER_MONTH, START_YEAR
from railroads.sim.constructions import Annex, Constructions
from railroads.sim.demand import StationDemand
from railroads.sim.events import price_factor as history_price
from railroads.sim.facilities import (
    BY_SHED,
    PLACED,
    SAND_TOWER_PICKUP,
    SHED_LEVELS,
    SHED_PRICES,
    Facility,
    monthly_cost,
    pay_factor,
    supply,
)
from railroads.sim.facilities import LEVEL as FACILITY_LEVEL
from railroads.sim.facilities import USES as FACILITY_USES
from railroads.sim.facilities import price as facility_price_at
from railroads.sim.finance import (
    LEVEL_PRICES,
    TRAIN_RESALE,
    Finances,
    car_trip_price,
    crew_wage,
    level_price,
    station_price,
    station_upkeep,
    storage_price,
    track_upkeep,
)
from railroads.sim.goods import (
    MIX_MOST,
    TRAVELLERS,
    Good,
    Mix,
    Need,
    freight_of,
    price_of,
    with_good,
)
from railroads.sim.grids import Cell
from railroads.sim.move import Move
from railroads.sim.schedules import Schedule, Schedules, between_rounds
from railroads.sim.sheds import stall_way, stalls, standing, stood_at
from railroads.sim.signals import Signals, passes, rounded, track_point
from railroads.sim.station_goods import StationGoods
from railroads.sim.stats import History
from railroads.sim.tilemap import TileMap
from railroads.sim.tiles import Tiles
from railroads.sim.track_network import TrackNetwork
from railroads.sim.track_rules import Bridge
from railroads.sim.trade import COLLECTION_RADIUS, DELIVERY_RADIUS
from railroads.sim.train_names import train_titles
from railroads.sim.trains import (
    ENGINES,
    FIRST_ENGINE,
    FROM_SHED,
    GENERATIONS,
    IN_SHED,
    OPENED_BY,
    TO_SHED,
    Car,
    Cargo,
    Engine,
    Point,
    Power,
    Stop,
    Train,
    car_size,
    full_tonnes,
    mixed_car_size,
    tare_of,
)
from railroads.sim.year_caches import forget

if TYPE_CHECKING:
    from railroads.sim.growth import Growth
    from railroads.sim.happenings import Happenings
    from railroads.sim.ownership import Owners
    from railroads.sim.station_trade import StationTrade

# What new trains are called, by what drives them, before the number they were bought as.
TRAIN_NAMES = {
    Power.STEAM: "Steam engine",
    Power.DIESEL: "Diesel",
    Power.TURBINE: "Gas turbine",
    Power.ELECTRIC: "Electric",
    Power.MAGLEV: "Maglev",
}
# How many engines of each line the player is shown first, the newest on each kind of track.
NEWEST_SHOWN = 2
# How far a train runs in a month, in cells, on flat ground.
CELLS_PER_MONTH = 24.0
MAX_LEVEL = 1 + len(LEVEL_PRICES)
# From this level up, each level lets a station have one more platform beside it, with its own way
# through, so lines come in from more sides.
PLATFORM_LEVEL = 4
# The level from which a station reaches no further: each level above adds a platform, up to
# PLATFORM_REACH cells away, which reaches as far round it.
REACH_LEVEL = 3
PLATFORM_REACH = 2
# Within how many cells of the end of its path, about its last few blocks, the way set for a
# train must come before it looks again for the quickest platform of the station it is bound for, as it also does every
# PLATFORM_WAIT months it waits at a signal; and how many cells longer a way counts for each cell
# of it another train holds.
PLATFORM_CHOICE = 10.0
PLATFORM_WAIT = 0.02
HELD_WAY_COST = 4.0
# A train looks for a quicker way on to its station, round track other trains hold, as half, a
# quarter and an eighth of the way set for it as it set off are left (REROUTE_MARKS of them),
# and each REROUTE_WAIT months it has waited at signals; it takes one that costs no more than
# REROUTE_GAIN of the way it is on, counted the same way (HELD_WAY_COST).
REROUTE_MARKS = 3
REROUTE_WAIT = 0.05
REROUTE_GAIN = 0.85
# How far short of the end of its path, in cells, a train under way stays while a month goes on
# (Railway.run).
SHORT_OF_STOP = 1e-3
# The era of the boards from which quadruple track can be laid: the first lines of four tracks
# came in the 1870s to 1890s.
QUADRUPLE_ERA = 3
# Cars of a few goods the player picks, taking whichever of them pays best, come with this era
# (railroads.sim.tiles).
MIXED_CARS_ERA = 2
# What a train waits with when no track it can run on joins where it stands to its next stop.
NO_TRACK_ON = "No track to its next stop"
NO_ELECTRIFIED_TRACK_ON = "No electrified track to its next stop"
NO_MAGLEV_TRACK_ON = "No maglev track to its next stop"
NO_WAY_ON = frozenset({NO_TRACK_ON, NO_ELECTRIFIED_TRACK_ON, NO_MAGLEV_TRACK_ON})
# Goods that pay this many times their price when a train delivers them: cattle are hard to haul.
TRANSIT_PAY: Mapping[Good, float] = MappingProxyType({Good.CATTLE: 2.0})


@dataclass(frozen=True, slots=True)
class Ride:
    """What a train's ride to its next stop earns and costs: its cargo's worth there now, the fuel
    for the way, and what its loaded and its empty cars cost to take along."""

    cells: float
    cargo: float
    fuel: float
    loaded_cars: float
    empty_cars: float
    loaded: int
    empty: int

    @property
    def net(self) -> float:
        return self.cargo - self.fuel - self.loaded_cars - self.empty_cars


def trip_price(car: Car, engine: Engine) -> float:
    """What a car costs each time its train leaves a stop: by its generation behind the engine
    and by how much it holds, a dining car by its generation alone."""
    return car_trip_price(0.0 if car.dining else car.capacity, car.built_as(engine))


class Railway:
    """The trains on one map, and the goods held at its stations."""

    # Where goods reaching a station are handed out at once to the buildings around it
    # (railroads.sim.station_trade); set by growth, None until then and in older saves.
    station_trade: StationTrade | None = None
    # The facilities put up in each station itself, taking no room on the map; those standing
    # beside it are in its constructions (railroads.sim.facilities).
    tucked: dict[Cell, set[Facility]] | None = None
    # How many times a train has had to queue for the way on at a signal: the next to queue
    # takes the next number (railroads.sim.signals).
    asks: int = 0
    # The last place given in the queues of trains waiting to load (Train.queued).
    queue: int = 0
    # The buildings the player owns (railroads.sim.ownership), which make running engines a
    # little cheaper; set by the game, None until then.
    owners: Owners | None = None

    def __init__(
        self,
        constructions: Constructions,
        finances: Finances | None = None,
        names: StationNames | None = None,
    ) -> None:
        self.constructions = constructions
        self.finances = Finances() if finances is None else finances
        # Each station's name (railroads.places).
        self.name_of = StationNames(constructions.tile_map, None) if names is None else names
        for station in self.stations():
            self.name_of(station)
        self.trains: list[Train] = []
        self.goods: dict[Cell, StationGoods] = {}
        self.demand: dict[Cell, StationDemand] = {}
        self.levels: dict[Cell, int] = {}
        self.year = START_YEAR
        # The year play began, from which station upkeep rises.
        self.first_year = START_YEAR
        self._bought = 0
        # What each year ended with and the cars delivered in it (railroads.sim.stats).
        self.history = History()
        # The supply and demand boards, which set what every good earns (railroads.sim.tiles): a
        # game's from the year it begins, flat until then.
        self.tiles = Tiles()
        # What the boards brought at the turn of the year, for the news.
        self.tile_news: list[str] = []
        # The way along the track, and what trains do calling at stations
        # (railroads.sim.track_network, railroads.sim.calls).
        self.network = TrackNetwork(constructions)
        self.calls = StationCalls(self)
        # The rounds trains run (railroads.sim.schedules).
        self.schedules = Schedules(self)
        # Each station's town (railroads.sim.towns) and the year it was worked out in.
        self._towns: dict[Cell, tuple[int, int]] = {}
        # What history does to the game, which pays pilgrims more (railroads.sim.happenings).
        self.happenings: Happenings | None = None

    def stations(self) -> list[Cell]:
        return self.constructions.stations()

    def titles(self) -> dict[str, str]:
        """What the player sees each train called, by its own name (train_titles)."""
        return train_titles(self.trains)

    def town_of(self, station: Cell) -> int:
        """The town a station belongs to, 0 for none: worked out the first time it is asked
        for after the station is built, and again each year."""
        kept = self._towns.get(station)
        if kept is None or kept[1] != self.year:
            town = 0 if self.station_trade is None else self.station_trade.town_of(station)
            kept = self._towns[station] = (town, self.year)
        return kept[0]

    def same_town(self, station: Cell, other: Cell) -> bool:
        """Whether two stations belong to the same town, so passengers and mail don't travel
        between them."""
        town = self.town_of(station)
        return town != 0 and town == self.town_of(other)

    @property
    def maglev_open(self) -> bool:
        """Whether the player can lay maglev track: once a maglev engine is open."""
        return any(ENGINES[name].maglev and self.engine_open(name) for name in ENGINES)

    @property
    def quadruple_open(self) -> bool:
        """Whether the player can lay quadruple track: from the era QUADRUPLE_ERA on."""
        return boards.of_year(self.year).wagons >= QUADRUPLE_ERA

    @property
    def electric_open(self) -> bool:
        """Whether the player can lay electric track: once an electric engine is open."""
        return any(ENGINES[name].electric and self.engine_open(name) for name in ENGINES)

    @property
    def bridges_open(self) -> tuple[Bridge, ...]:
        """The kinds of bridge the player can build now, oldest first (tiles.BRIDGES_OPENED_BY)."""
        return tuple(bridge for bridge in Bridge if boards.bridge_open(bridge, self.year))

    def engines(self) -> list[str]:
        """The engines the player can buy now: those whose supply tile has reached its level
        (engine_open)."""
        return [name for name in ENGINES if self.engine_open(name)]

    def newest_engines(self) -> list[str]:
        """Of the engines the player can buy, the NEWEST_SHOWN newest of each line on each kind
        of track (Engine.outdates), which the player is shown first."""
        return list(_newest(tuple(self.engines())))

    def engine_open(self, name: str) -> bool:
        """Whether an engine is on sale: once its supply tile has reached its level in the boards
        in play (railroads.sim.trains.OPENED_BY)."""
        tile, level = OPENED_BY[name]
        return boards.of_year(self.year).supply.get(tile, 0) >= level

    def can_carry(self, train: Train, cargo: Cargo) -> bool:
        """Whether a train's engine takes cars of a good: expresses and regional units take
        only passengers and mail, cars of several freight goods, of any tiles, come with the era
        of MIXED_CARS_ERA, and vehicles only once its cars are of a generation that carries them
        (railroads.sim.trains.VEHICLES)."""
        if isinstance(cargo, Mix):
            if boards.of_year(self.year).era < MIXED_CARS_ERA:
                return False
            if any(good in TRAVELLERS for good in cargo.goods):
                return False
            return all(self.can_carry(train, good) for good in cargo.goods)
        if not self.car_capacity(cargo, train.engine):
            return False
        return not ENGINES[train.engine].travellers_only or cargo in TRAVELLERS

    def buy(self, engine: str = FIRST_ENGINE, schedule: Schedule | None = None) -> Train | None:
        """Buys a train with an engine the player can buy, running `schedule` from its first stop
        with as many of each stop's cars as the engine takes, or a new schedule of its own if none
        is given. None without the cash for it."""
        if engine not in self.engines():
            return None
        price = ENGINES[engine].price
        if not self.finances.pay(price, "trains"):
            return None
        self._bought += 1
        train = Train(f"{TRAIN_NAMES[ENGINES[engine].power]} {self._bought}", engine=engine)
        self.trains.append(train)
        if schedule is None:
            schedule = self.schedules.new()
        train.schedule = schedule.name
        self.schedules.settle(schedule, replan=True)
        if self.schedules.due(train) is not None:
            self.schedules.take_up(train, schedule)
        return train

    def engine_upgrades(self, train: Train) -> list[str]:
        """The engines a train's engine can be swapped for: the newest of its line (newest_engines)
        that are newer than it."""
        engine = ENGINES[train.engine]
        return [
            name
            for name in self.newest_engines()
            if ENGINES[name].line == engine.line and ENGINES[name].opens[1] > engine.opens[1]
        ]

    @staticmethod
    def swap_price(train: Train, engine: str) -> float:
        """What swapping a train's engine for another costs: the new one's price, less what the
        old one sells for."""
        return ENGINES[engine].price - ENGINES[train.engine].price * TRAIN_RESALE

    def swap_engine(self, train: Train, engine: str) -> bool:
        """Swaps a train's engine for a newer one of its line, keeping its name, stops and cars,
        and at each stop adding more of its last car while the new engine has room for them and
        can pull them; False if it can't be swapped for that one or there isn't the cash."""
        if engine not in self.engine_upgrades(train):
            return False
        price = self.swap_price(train, engine)
        if not self.finances.pay(price, "trains"):
            return False
        train.engine = engine
        schedule = self.schedules.of(train)
        if schedule is not None and schedule.stops:
            self.schedules.grow(schedule, train)
            self.schedules.settle(schedule, replan=True)
            if self.schedules.due(train) is None:
                self.schedules.refit(train, schedule)
            return True
        most = self.most_cars(train)
        for stop in train.stops:
            stop.keep_cars(most)
            if stop.cars and not stop.refuel_only:
                last = len(stop.cars) - 1
                cargo, generation = stop.cars[last], stop.generation_at(last)
                while self.add_car(train, stop, cargo, generation, stop.waits_for(last)):
                    pass
        return True

    def trains_to_upgrade(self, engine: str) -> list[Train]:
        """The trains whose engine can be swapped for `engine`: those of its line with an older
        one."""
        return [train for train in self.trains if engine in self.engine_upgrades(train)]

    def swap_all_engines(self, engine: str) -> int:
        """Swaps the engine of every train of `engine`'s line with an older one for it, in the
        order they were bought, while the cash lasts; returns how many were swapped."""
        return sum(self.swap_engine(train, engine) for train in self.trains_to_upgrade(engine))

    def drop_stops(self, gone: Iterable[Cell]) -> None:
        """Forgets stations pulled down, with their goods, levels and town, and takes them out of
        every train's stops, sending each train that called at one back to its first stop left."""
        cells = set(gone)
        for cell in cells:
            for kept_by_cell in (
                self.tucked or {},
                self.goods,
                self.demand,
                self.levels,
                self._towns,
            ):
                kept_by_cell.pop(cell, None)
        for train in self.trains:
            kept = [stop for stop in train.stops if stop.cell not in cells]
            if len(kept) != len(train.stops):
                train.stops = kept
                train.restart()
        self.schedules.drop(cells)

    def sell(self, train: Train) -> None:
        self.trains.remove(train)
        self.finances.earn(ENGINES[train.engine].price * TRAIN_RESALE, "trains")
        schedule = self.schedules.of(train)
        if schedule is not None:
            self.schedules.settle(schedule, replan=True)

    def way_months(self, train: Train, here: Cell, there: Cell) -> float:
        """How long a train takes from one station to another at its top speed, the way track
        it runs on goes there and as fast as that track lets it, or straight there without one."""
        engine = ENGINES[train.engine]
        way = self.route(here, there, engine.electric, engine.maglev)
        if way is None:
            grid = self.constructions.tile_map.grid
            cells = math.dist(grid.center(*here), grid.center(*there))
        else:
            points, speeds = way
            cells = sum(
                math.dist(a, b) / (speed or 1.0)
                for (a, b), speed in zip(itertools.pairwise(points), speeds, strict=False)
            )
        return cells / (CELLS_PER_MONTH * engine.speed)

    def most_cars(self, train: Train) -> int:
        """How many cars a train's engine pulls."""
        return ENGINES[train.engine].cars

    def max_pull(self, engine: str) -> float:
        """The most an engine pulls, in tonnes, whatever generation of cars it pulls."""
        return ENGINES[engine].tonnes

    def pull(self, train: Train) -> float:
        """How much of its engine's top speed a train makes with its cars behind it: all of it
        with none, losing the engine's SLOWDOWN as their weight nears the most it pulls."""
        return 1.0 - ENGINES[train.engine].slowdown * self.load_share(train)

    def load_share(self, train: Train) -> float:
        """How much of the most its engine pulls a train's cars weigh, at most all of it."""
        return min(1.0, train.tonnes / self.max_pull(train.engine))

    def car_tonnes(self, cargo: Cargo, engine: str, asked: int = 0) -> float:
        """What a full car for some cargo weighs behind an engine, in tonnes, of the generation
        asked (0 for the newest); a car of several as much as the heaviest of its goods would."""
        return max(self._full_cars(cargo, engine, asked))

    def least_tonnes(self, cargo: Cargo, engine: str, asked: int = 0) -> float:
        """What a full car for some cargo weighs at the least (car_tonnes): a car of several as
        much as the lightest of its goods would."""
        return min(self._full_cars(cargo, engine, asked))

    def _full_cars(self, cargo: Cargo, engine: str, asked: int) -> list[float]:
        """What a car for some cargo weighs full of each of its goods, in tonnes."""
        mix = cargo if isinstance(cargo, Mix) else None
        return [
            full_tonnes(
                good,
                self.car_capacity(good, engine, mix, asked),
                self.car_generation(good, engine, asked),
            )
            for good in ((cargo,) if mix is None else mix.goods)
        ]

    def stop_tonnes(self, train: Train, stop: Stop, least: bool = False) -> float:
        """What a train would weigh leaving a stop with every one of its cars full, in tonnes,
        an express's dining car included; its cars of several goods full of the heaviest of
        them, or with `least` of the lightest."""
        express = ENGINES[train.engine].express
        dining = self.car_tare(Good.PASSENGERS, train.engine) if express else 0.0
        cars = stop.asked()
        weigh = self.least_tonnes if least else self.car_tonnes
        return dining + sum(weigh(cargo, train.engine, asked) for cargo, asked in cars)

    def add_car(
        self, train: Train, stop: Stop, cargo: Cargo, asked: int = 0, wait: bool = False
    ) -> bool:
        """Adds a car for some cargo, of the generation asked (0 for the newest), to a stop's
        if the engine has room for one more and can still pull them all full, those of several
        goods of the lightest of them (StationCalls.rooms), and the car carries it, the train waiting there for it to fill if `wait`; False if not."""
        if isinstance(cargo, Good) and not self.car_capacity(cargo, train.engine, asked=asked):
            return False
        heavier = self.stop_tonnes(train, stop, least=True)
        heavier += self.least_tonnes(cargo, train.engine, asked)
        if heavier > self.max_pull(train.engine) + 1e-9:
            return False
        return stop.add_car(cargo, self.most_cars(train), asked, wait)

    def takes_too(self, train: Train, stop: Stop, index: int, good: Good) -> bool:
        """Whether a stop's car can take `good` too, as a car of several (Mix): one not
        taking it already, with fewer than MIX_MOST goods, on a train that
        carries such a car (can_carry)."""
        cargo = stop.cars[index]
        goods = cargo.goods if isinstance(cargo, Mix) else (cargo,)
        if good in goods or len(goods) >= MIX_MOST:
            return False
        return self.can_carry(train, with_good(cargo, good))

    def take_too(
        self, train: Train, stop: Stop, index: int, good: Good, weighed: bool = True
    ) -> bool:
        """Lets a stop's car take `good` too, if it can (takes_too) and, `weighed`, the train's
        engine can still pull all the stop's cars full; False if not."""
        cargo = stop.cars[index]
        if not self.takes_too(train, stop, index, good):
            return False
        mixed = with_good(cargo, good)
        stop.cars[index] = mixed
        if (
            weighed
            and self.stop_tonnes(train, stop, least=True) > self.max_pull(train.engine) + 1e-9
        ):
            stop.cars[index] = cargo
            return False
        return True

    def fuel_cost(self, engine: str, cells: float = 1.0) -> float:
        """What an engine's running costs for `cells` (Engine.cell_cost)."""
        return ENGINES[engine].cell_cost * cells

    def _take_fuel(self, train: Train, cells: float) -> float:
        """Pays what a train setting off costs to run to its next stop; returns what it cost."""
        engine = ENGINES[train.engine]
        cost = self.fuel_cost(train.engine, cells)
        if cost > 0:
            self.finances.spend(cost, engine.fuel.value)
        return cost

    def car_capacity(
        self,
        good: Good,
        engine: str | None = None,
        mix: Mix | None = None,
        asked: int = 0,
    ) -> float:
        """How much of a good one car of its car_generation carries, one of several goods
        (mixed_car_size) or one for the good alone; nothing in a generation before the good's
        first."""
        generation = self.car_generation(good, engine, asked)
        return car_size(good, generation) if mix is None else mixed_car_size(good, generation)

    def car_generation(self, good: Good, engine: str | None = None, asked: int = 0) -> int:
        """The generation of a good's cars: the one asked for if older, or else the newest
        (newest_generation)."""
        newest = self.newest_generation(good, engine)
        return min(asked, newest) if asked else newest

    def newest_generation(self, good: Good, engine: str | None = None) -> int:
        """The newest generation of a good's cars behind an engine: the era's, up to the newest the
        engine pulls."""
        generation = self.wagon_era()
        if engine is None:
            return generation
        return min(generation, ENGINES[engine].top_generation)

    def era(self) -> int:
        """The era of the boards in play."""
        return boards.of_year(self.year).era

    def wagon_era(self) -> int:
        """The newest generation of wagons the era of the boards in play has brought."""
        return min(boards.of_year(self.year).wagons, GENERATIONS)

    def car_tare(self, good: Good, engine: str | None = None, asked: int = 0) -> float:
        """What an empty car for a good of the generation asked weighs behind an engine, in
        tonnes."""
        return tare_of(good, self.car_generation(good, engine, asked))

    def moved(self, old: Cell, new: Cell) -> None:
        """Carries a station's name, goods, demand and trains over to where it now stands; its
        level, storage and facilities start again from nothing. Trains calling there start their rounds
        again."""
        self.name_of.move(old, new)
        goods = self.goods.pop(old, None)
        if goods is not None:
            goods.storage = 0
            self.goods[new] = goods
        demand = self.demand.pop(old, None)
        if demand is not None:
            self.demand[new] = demand
        self.levels.pop(old, None)
        self._towns.pop(old, None)
        (self.tucked or {}).pop(old, None)
        for train in self.trains:
            calling = [stop for stop in train.stops if stop.cell == old]
            for stop in calling:
                stop.cell = new
            if train.loaded_at == old:
                train.loaded_at = new
            if calling:
                train.restart()
        self.schedules.moved(old, new)

    def trains_room(self, station: Cell) -> dict[Good, float]:
        """How much more of each good the trains waiting to load at a station, at its platform
        or in its engine shed, can take on."""
        room: dict[Good, float] = {}
        for train in self.trains:
            if not train.stops or not (
                train.shed == IN_SHED or (not train.path and train.waiting > 0)
            ):
                continue
            stop = train.stops[(train.heading - 1) % len(train.stops)]
            if stop.cell != station:
                continue
            for good, amount in self.calls.room_for(train, stop).items():
                room[good] = room.get(good, 0.0) + amount
        return room

    def station_goods(self, station: Cell) -> StationGoods:
        goods = self.goods.setdefault(station, StationGoods())
        goods.level = self.level(station)
        goods.generation = self.wagon_era()
        return goods

    def station_demand(self, station: Cell) -> StationDemand:
        return self.demand.setdefault(station, StationDemand(year=self.year))

    def price_factor(self, good: Good) -> float:
        """How much more a good earns carried by train: its TRANSIT_PAY, what history makes of it (railroads.sim.events) and its price on the boards
        (railroads.sim.tiles)."""
        return (
            TRANSIT_PAY.get(good, 1.0)
            * history_price(good, self.year)
            * self.tiles.of_year(self.year).price(good)
        )

    def destination(self, train: Train) -> Cell | None:
        """The stop the cars a train pulls now are taken to: the one it is heading for, or the
        next one from the stop it stands at, past any it only refuels at."""
        if len(train.stops) < 2:
            return None
        heading = train.heading % len(train.stops)
        if train.stops[heading].refuel_only:
            heading = train.onward(heading)
        return train.stops[heading].cell

    def long_legs(self, train: Train, engine: str | None = None) -> list[tuple[int, float]]:
        """The stops from which the way to the next is longer than the train's engine, or the
        engine given, carries fuel for, with how long that way is in cells; the train stands at
        such a stop."""
        engine = engine or train.engine
        tank = ENGINES[engine].tank
        if not tank:
            return []
        legs = enumerate(self.leg_lengths(train.stops, engine))
        return [(index, leg) for index, leg in legs if leg is not None and round(leg) > tank]

    def leg_lengths(self, stops: list[Stop], engine: str) -> list[float | None]:
        """How long the way from each stop to the next, the last to the first, is for an engine,
        in cells, from the platform it pulls into there coming from the stop before
        (arrival_platform); None where no track it runs on joins them. Two stops running at the
        same station are no way apart: the train goes on from the platform it stands at."""
        if len(stops) < 2:
            return []
        electric, maglev = ENGINES[engine].electric, ENGINES[engine].maglev
        legs = zip(stops[-1:] + stops[:-1], stops, stops[1:] + stops[:1], strict=True)
        return [
            0.0
            if here.cell == there.cell
            else self.network.route_length(
                self.arrival_platform(before.cell, here.cell, there.cell, engine),
                there.cell,
                electric,
                maglev,
            )
            for before, here, there in legs
        ]

    def arrival_platform(self, before: Cell, station: Cell, after: Cell, engine: str) -> Cell:
        """The cell of a station a train coming from `before` and going on to `after` pulls into:
        of its platforms, the one with the shortest way in and on (onward_cost)."""
        cells = self.constructions.station_cells(
            self.constructions.main_station(station) or station
        )
        if len(cells) < 2:
            return station
        electric, maglev = ENGINES[engine].electric, ENGINES[engine].maglev

        def cost(cell: Cell) -> float:
            way_in = self.network.route_length(before, cell, electric, maglev)
            return (math.inf if way_in is None else way_in) + self.onward_cost(cell, after, engine)

        return min(cells, key=cost)

    def onward_cost(self, platform: Cell, after: Cell, engine: str) -> float:
        """How far a train standing at a platform goes on to its next stop, in cells: nothing if
        that is at the same station, and endless where no track it runs on leads there."""
        main = self.constructions.main_station
        if (main(platform) or platform) == (main(after) or after):
            return 0.0
        electric, maglev = ENGINES[engine].electric, ENGINES[engine].maglev
        onward = self.network.route_length(platform, after, electric, maglev)
        return math.inf if onward is None else onward

    def _onward_held_cost(
        self, train: Train, signals: Signals, platform: Cell, after: Cell
    ) -> float:
        """How far a train standing at a platform goes on to its next stop (onward_cost), with
        HELD_WAY_COST cells more for each cell on the way that other trains block
        (_blocked_along)."""
        cost = self.onward_cost(platform, after, train.engine)
        main = self.constructions.main_station
        if (main(platform) or platform) == (main(after) or after):
            return cost
        engine = ENGINES[train.engine]
        way = self.route(platform, after, engine.electric, engine.maglev)
        if way is None:
            return cost
        return cost + HELD_WAY_COST * self._blocked_along(train, signals, way[0], set())

    def _blocked_along(
        self, train: Train, signals: Signals, points: list[Point], skip: set[Cell]
    ) -> int:
        """How many cells a way through these points crosses, apart from those in `skip`, where
        other trains hold track this way across the cell can't share on any track it could take
        there (Signals.blocked): a way runs from the middle of each cell it crosses to its edge,
        and comes into the next cell by the edge it left the last one by."""
        grid = self.constructions.tile_map.grid
        count = 0
        for before, here, after in zip(points, points[1:], points[2:], strict=False):
            cell = self.network.cell_at(here)
            if cell in skip or math.dist(here, grid.center(*cell)) > 1e-6:
                continue
            if signals.blocked(train, cell, (rounded(before), rounded(after))):
                count += 1
        return count

    def cargo_worth(self, train: Train) -> list[float]:
        """What each of a train's cars would earn if it were unloaded at its destination now
        (worth_at), passengers on an express paying its fare too; cargo that came from there
        earns nothing, as it only goes back to that station's stockpile."""
        destination = self.destination(train)
        if destination is None:
            return [0.0 for _ in train.cars]
        cargo = [(car.good, car.load - car.origins.get(destination, 0.0)) for car in train.cars]
        earned = self.worth_at(destination, cargo)
        return [
            amount * self.fare_factor(train, car.good)
            for amount, car in zip(earned, train.cars, strict=True)
        ]

    def worth_at(self, station: Cell, cargo: list[tuple[Good, float]]) -> list[float]:
        """What each load of cargo would earn if a train unloaded it at a station now, one after
        another, as it would be paid, with the station's facilities:
        passengers and mail their freight for each one the month's demand still takes as they
        get off; goods their freight for each unit the buildings around would take at once
        (railroads.sim.station_trade.StationTrade.would_take)."""
        travellers = [(good, amount) for good, amount in cargo if good in TRAVELLERS]
        fares = iter(self.station_demand(station).worth(travellers))
        trade = self.station_trade
        taken = iter([0.0 for _ in cargo] if trade is None else trade.would_take(station, cargo))
        earned = []
        for good, _ in cargo:
            units = next(taken)
            base = next(fares) if good in TRAVELLERS else freight_of(good) * units
            earned.append(base * self.price_factor(good) * self.facility_pay(station, good))
        return earned

    def ride(self, train: Train, worth: list[float] | None = None) -> Ride | None:
        """What the train's ride to its next stop earns and costs: the one it is on, or the one it
        sets off on next; `worth` is its cars'
        cargo_worth if already known."""
        destination = self.destination(train)
        if destination is None:
            return None
        engine = ENGINES[train.engine]
        if train.path:
            cells = self.network.length(train)
            burnt = self.network.path_fuel_length(train.path)
        else:
            here = train.stops[(train.heading - 1) % len(train.stops)].cell
            if train.platform in self.constructions.platforms(here):
                here = train.platform
            there = train.stops[train.heading % len(train.stops)].cell
            leg = self.network.route_length(here, there, engine.electric, engine.maglev)
            burnt = self.network.fuel_length(here, there, engine.electric, engine.maglev)
            if leg is None or burnt is None:
                return None
            cells = leg
        loaded = [car for car in train.cars if not car.dining and car.load >= 0.5]
        empty = [car for car in train.cars if car.dining or car.load < 0.5]
        return Ride(
            cells=cells,
            cargo=sum(self.cargo_worth(train) if worth is None else worth),
            fuel=self.fuel_cost(train.engine, burnt),
            loaded_cars=sum(trip_price(car, engine) for car in loaded),
            empty_cars=sum(trip_price(car, engine) for car in empty),
            loaded=len(loaded),
            empty=len(empty),
        )

    def network_upkeep(self) -> tuple[float, float]:
        """What all the player's stations and all their track cost a month now."""
        stations = sum(self.station_upkeep(station) for station in self.stations())
        return stations, track_upkeep(self.constructions.track())

    @staticmethod
    def fare_factor(train: Train, good: Good) -> float:
        """How many times the usual fare a good pays on this train: its engine's fare for
        passengers, the usual for anything else."""
        return ENGINES[train.engine].fare if good == Good.PASSENGERS else 1.0

    def hand_out_now(self, station: Cell, good: Good, unloaded: float = 0.0) -> None:
        """Lets the buildings around a station take a good that has just reached it, `unloaded` of
        it from a train."""
        if self.station_trade is not None:
            self.station_trade.hand_out_now(station, good, unloaded)

    def pay_for(self, station: Cell, need: Need, good: Good, amount: float) -> None:
        """Pays the freight for cargo the buildings around a station took (earn_freight) and uses
        up that much of the station's demand."""
        self.station_demand(station).use(need, amount)
        self.earn_freight(station, good, amount)

    def earn_freight(self, station: Cell, good: Good, amount: float) -> None:
        """Pays the freight for this much of a good the buildings around a station took: its
        freight (freight_of) for each unit, one price however short they were, with the
        station's facilities."""
        earned = freight_of(good) * amount * self.price_factor(good)
        earned *= self.facility_pay(station, good)
        self.finances.earn(earned, "cargo", good)

    def sell_own(self, good: Good, amount: float) -> None:
        """Pays the player the market price of what their own buildings brought into a station, as
        the boards price it now: their company sold it, and the railway now carries it."""
        self.finances.earn(self.market_price(good) * amount, "owned buildings", good)

    def new_year(self, year: int) -> None:
        """Turns the boards to a new year: the tiles picked go up, and what that changes is news."""
        self.tile_news += self.tiles.turn(year)
        self.year = year
        forget()

    def facility_pay(self, station: Cell, good: Good) -> float:
        """How many times as much a good delivered at a station pays with its facilities, and for
        passengers while pilgrims crowd its town (railroads.sim.happenings)."""
        pay = pay_factor(self.facilities_at(station), good)
        happenings = self.happenings
        pilgrims = 0 if happenings is None or good != Good.PASSENGERS else happenings.pilgrim_town
        if pilgrims and self.town_of(station) == pilgrims:
            pay *= happenings.pilgrim_pay
        return pay

    def connected(self) -> set[Cell]:
        """The stations that track joins to at least one other station."""
        return self.network.connected()

    def joined(self, station: Cell) -> bool:
        """Whether track joins the station to another, without which it gathers and hands out
        nothing."""
        return station in self.network.connected()

    def level(self, station: Cell) -> int:
        return self.levels.get(station, 1)

    def reach(self, station: Cell) -> tuple[int, int]:
        """How many cells out a station hands goods out to, and gathers them from, round it and
        each of its platforms: as far as at its level, but no further than at REACH_LEVEL, as the
        levels above add platforms instead."""
        return self.reach_at(min(self.level(station), REACH_LEVEL))

    @staticmethod
    def reach_at(level: int) -> tuple[int, int]:
        """How many cells out a station of this level hands goods out to, a cell at the first
        level, and gathers them from; each level a cell further."""
        return DELIVERY_RADIUS + level - 1, COLLECTION_RADIUS + level - 1

    def shed_level(self, shed: Cell) -> int:
        """The level of the engine shed in the cell, from 1 to SHED_LEVELS."""
        annex = self.constructions.shed_at(shed)
        return 1 if annex is None else annex.level

    def shed_upgrade_price(self, shed: Cell) -> float | None:
        """What raising the engine shed in the cell a level costs; None at the top level."""
        level = self.shed_level(shed)
        return SHED_PRICES[level - 1] if level < SHED_LEVELS else None

    def upgrade_shed(self, shed: Cell) -> bool:
        """Raises the engine shed in the cell a level, adding stalls to its roundhouse, if it can
        go higher and there is the cash for it."""
        annex = self.constructions.shed_at(shed)
        price = self.shed_upgrade_price(shed)
        if annex is None or price is None or not self.finances.pay(price, "station upgrades"):
            return False
        self.constructions.remove(annex)
        self.constructions.build(replace(annex, level=annex.level + 1))
        return True

    def upgrade_price(self, station: Cell) -> float | None:
        """What raising the station a level costs; None at the top level."""
        level = self.level(station)
        return level_price(level + 1, self.era()) if level < MAX_LEVEL else None

    def upgrade(self, station: Cell) -> bool:
        """Raises the station a level, if it can go higher and there is the cash for it."""
        price = self.upgrade_price(station)
        if price is None or not self.finances.pay(price, "station upgrades"):
            return False
        self.levels[station] = self.level(station) + 1
        self.station_goods(station).level = self.levels[station]
        return True

    def platforms_left(self, station: Cell) -> int:
        """How many more platforms the station can have added: one for each level from
        PLATFORM_LEVEL up, less those it has."""
        allowed = max(0, self.level(station) - PLATFORM_LEVEL + 1)
        return max(0, allowed - len(self.constructions.platforms(station)))

    def station_upkeep(self, station: Cell) -> float:
        """What a station costs to keep a month, by its level and what that costs this era."""
        return station_upkeep(self.level(station), self.era())

    def station_price(self) -> float:
        """What building a station costs this era."""
        return station_price(self.era())

    def facilities_at(self, station: Cell) -> set[Facility]:
        """The facilities put up at a station, in it or beside it, the sand tower by its engine
        shed (railroads.sim.facilities)."""
        built = set(self.constructions.annexes(station)) | (self.tucked or {}).get(station, set())
        shed = self._shed_annex(station)
        if shed is not None and shed.sand_tower:
            built.add(Facility.SAND_TOWER)
        return built

    def _shed_annex(self, station: Cell) -> Annex | None:
        shed = self.constructions.shed_of(station)
        return None if shed is None else self.constructions.shed_at(shed)

    def put_up(self, station: Cell, facility: Facility) -> bool:
        """Puts up a facility that stands in the station itself for its price (facility_price),
        if it is high enough for it, has none of the kind and the cash is there, a sand tower by
        its engine shed, which it needs (BY_SHED)."""
        if (
            facility in PLACED
            or self.level(station) < FACILITY_LEVEL[facility]
            or facility in self.facilities_at(station)
        ):
            return False
        shed = self._shed_annex(station) if facility in BY_SHED else None
        if facility in BY_SHED and shed is None:
            return False
        if not self.finances.pay(self.facility_price(facility), "facilities"):
            return False
        if shed is not None:
            self.constructions.remove(shed)
            self.constructions.build(replace(shed, sand_tower=True))
            return True
        if self.tucked is None:
            self.tucked = {}
        self.tucked.setdefault(station, set()).add(facility)
        return True

    def close_facility(self, station: Cell, facility: Facility) -> None:
        """Takes down a facility standing in the station itself or by its engine shed, which
        stops its costs."""
        (self.tucked or {}).get(station, set()).discard(facility)
        shed = self._shed_annex(station)
        if facility in BY_SHED and shed is not None and shed.sand_tower:
            self.constructions.remove(shed)
            self.constructions.build(replace(shed, sand_tower=False))

    def market_price(self, good: Good) -> float:
        """What a unit of a good fetches on the market now, as the boards price it: what the
        player's own buildings sell it for (sell_own) and their facilities pay for it."""
        return price_of(good) * self.tiles.of_year(self.year).price(good)

    def facility_price(self, facility: Facility) -> float:
        """What putting a facility up costs now (railroads.sim.facilities.price)."""
        good, _ = FACILITY_USES[facility]
        return facility_price_at(facility, self.market_price(good))

    def facility_cost(self, station: Cell, facility: Facility) -> float:
        """What a month of a facility beside a station costs with what the station holds now."""
        good, _ = FACILITY_USES[facility]
        held = self.station_goods(station).free(good)
        return monthly_cost(facility, held, self.market_price(good))

    def _supply_facilities(self) -> None:
        """Lets every facility take a month of what it uses from its station and pays for it,
        moving a sand tower put up in a station before it stood by an engine shed beside the
        station's shed, where it is drawn."""
        for station, tucked in (self.tucked or {}).items():
            shed = self._shed_annex(station)
            if Facility.SAND_TOWER in tucked and shed is not None:
                tucked.discard(Facility.SAND_TOWER)
                if not shed.sand_tower:
                    self.constructions.remove(shed)
                    self.constructions.build(replace(shed, sand_tower=True))
        cost = sum(
            supply(self.station_goods(station), facility, self.market_price)
            for station in self.stations()
            for facility in sorted(self.facilities_at(station), key=lambda f: f.value)
        )
        if cost > 0:
            self.finances.spend(cost, "station facilities")

    def storage_price(self, station: Cell) -> float:
        """What the station's next storage upgrade costs."""
        return storage_price(self.station_goods(station).storage, self.era())

    def add_storage(self, station: Cell) -> bool:
        """Adds the next storage upgrade's cars of room for each good to the station
        (StationGoods.next_storage), if there is the cash."""
        price = self.storage_price(station)
        if not self.finances.pay(price, "station upgrades"):
            return False
        self.station_goods(station).storage += 1
        return True

    def turn_month(
        self,
        capacity: Mapping[Cell, Mapping[Need, float]],
        homes: Mapping[Cell, Mapping[Need, float]] | None = None,
    ) -> None:
        """Starts a new month: each station's demand for it, from its capacity and the share of
        each need the homes want, the upkeep of stations and track and the wages of the trains' crews."""
        for station in self.stations():
            demand = self.station_demand(station)
            demand.year = self.year
            demand.turn_month(capacity.get(station, {}), (homes or {}).get(station))
        self.finances.close_month(self.year)
        self._supply_facilities()
        track = self.constructions.track()
        stations = sum(self.station_upkeep(station) for station in self.stations())
        self.finances.spend(stations, "station upkeep")
        self.finances.spend(track_upkeep(track), "track upkeep")
        self.finances.spend(self.crew_wages(), "crew wages")

    def crew_wages(self) -> float:
        """What the trains' crews are paid a month this era, running or standing (Engine.crew)."""
        return sum(ENGINES[train.engine].crew for train in self.trains) * crew_wage(self.era())

    def big_parts(self) -> list[object]:
        """What of the railway takes longest to pickle (railroads.sim.game.Game.big_parts)."""
        return [self.network, self.trains, self.goods, self.demand, self.tiles]

    def run(self, months: float, rolling: bool = False) -> None:
        """Moves every train on by this many months, in order of the right of way, each keeping
        on the way its signals set for it, the trains that asked first let on first
        (railroads.sim.signals): maglevs on the guideways, the rest on the rails under them,
        neither ever holding up the other. With `rolling` only trains under way move, each up to
        just short of where its path ends, so nothing is loaded, handed over, earned or spent."""
        signals = {
            guided: Signals(
                self.network,
                [train for train in self.trains if ENGINES[train.engine].maglev == guided],
                guided,
            )
            for guided in (False, True)
        }
        queue = sorted(
            enumerate(self.trains),
            key=lambda pair: (not pair[1].first, not pair[1].asked, pair[1].asked, pair[0]),
        )
        for _, train in queue:
            own = signals[ENGINES[train.engine].maglev]
            path, along = train.path, train.along
            if rolling and not self._rolls(train):
                continue
            self._run(train, months, own, rolling)
            own.leave(train)
            if train.path and train.path is path and train.along == along:
                train.stood += months
            else:
                train.stood, train.gave_way_to = 0.0, ()
        for own in signals.values():
            for train in own.untie():
                train.status = gave_way_status(train)

    def _rolls(self, train: Train) -> bool:
        """Whether a train is under way, not yet at the end of its path, on track that has not
        changed since it last looked."""
        return (
            bool(train.path)
            and train.laid_for == self.constructions.railway_version
            and not train.stranded
            and train.along < self.network.length(train) - SHORT_OF_STOP
        )

    def route(
        self, start: Cell, end: Cell, electric: bool = False, maglev: bool = False
    ) -> tuple[list[Point], list[float]] | None:
        """The way along laid track from one station to another (TrackNetwork.route)."""
        return self.network.route(start, end, electric, maglev)

    def _run(self, train: Train, months: float, signals: Signals, rolling: bool = False) -> None:
        if months <= 0 and train.path:
            return
        if not train.path and self._new_round(train, months):
            return
        if len(train.stops) < 2:
            train.status = "Needs two stops"
            train.path, train.shed = [], ""
            return
        if not train.path or train.shed == IN_SHED:
            train.refuelling = max(0.0, train.refuelling - months)
        if train.shed == IN_SHED:
            leaving = train.stops[(train.heading - 1) % len(train.stops)]
            if self.schedules.holds(train):
                train.status = BEING_SET_UP
                return
            if not self._wait_for_load(train, leaving, months):
                return
        elif not train.path:
            leaving = train.stops[(train.heading - 1) % len(train.stops)]
            if not train.called:
                self.calls.arrive(train, leaving)
            if not leaving.wait_for_load:
                train.waiting, train.shed = 0.0, ""
            if train.waiting > 0 and not self._wait_for_load(train, leaving, months):
                return
        if not train.path:
            if self.schedules.holds(train):
                train.status = BEING_SET_UP
                return
            leaving = train.stops[(train.heading - 1) % len(train.stops)]
            here = leaving.cell
            if train.platform in self.constructions.platforms(leaving.cell):
                here = train.platform
            there = train.stops[train.heading % len(train.stops)].cell
            engine = ENGINES[train.engine]
            way = self.route(here, there, engine.electric, engine.maglev)
            if way is None:
                train.status = self._no_way_status(engine)
                self._leave_stuck(train)
                return
            leg = self.network.route_length(here, there, engine.electric, engine.maglev)
            assert leg is not None
            if engine.tank and round(leg) > engine.tank:
                train.status = (
                    f"Next stop {leg:.0f} cells away; it carries fuel for {engine.tank:.0f}"
                )
                self._leave_stuck(train)
                return
            if train.refuelling > 0:
                train.status = f"Taking on fuel at {self.name_of(leaving.cell)}"
                return
            if months <= 0:
                train.status = "Sets off once time runs"
                return
            burnt = self.network.fuel_length(here, there, engine.electric, engine.maglev)
            assert burnt is not None
            train.leg = -self._take_fuel(train, burnt)
            train.path, train.speeds = way
            train.along = 0.0
            train.pace = 0.0
            train.queued = 0
            train.status = "Running"
            train.leg_length = 0.0
            train.reroute_marks = 0
            train.reroute_waits = 0
            self.calls.leave_behind(train, leaving)
            if train.cars and not leaving.refuel_only:
                trips = sum(trip_price(car, engine) for car in train.cars)
                self.finances.spend(trips, "car trips")
                train.leg -= trips
            train.takings += train.leg
            bound = self.constructions.station_cells(
                self.constructions.main_station(there) or there
            )
            if len(bound) > 1:
                self._take_quickest(train, signals, bound)
        engine = ENGINES[train.engine]
        pickup = engine.pickup / SECONDS_PER_MONTH * (SAND_TOWER_PICKUP if train.sanded else 1.0)
        pace = train.speed_up(months, pickup)
        speed = engine.speed * pace
        wanted = train.along + (
            months * CELLS_PER_MONTH * self.network.speed_at(train) * self.pull(train) * speed
        )
        self._keep_on_track(train, signals)
        if train.stranded:
            train.status = self._no_way_status(engine)
            train.pace = 0.0
            return
        if rolling:
            wanted = min(wanted, self.network.length(train) - SHORT_OF_STOP)
        else:
            self._choose_platform(train, signals)
            self._maybe_reroute(train, signals)
        ask = self.asks + 1
        holder = signals.let_on(train, ask, wanted)
        if train.asked == ask:
            self.asks = ask
        limit, ahead = signals.limit(train)
        allowed = min(wanted, limit)
        train.giving_way = ""
        train.status = "Running"
        if allowed <= train.along and ahead is not None and ahead.pace > 0:
            train.status = f"Following {ahead.name}"
            train.pace = min(train.pace, ahead.pace)
            return
        if allowed <= train.along:
            blocker = ahead or holder
            train.giving_way = blocker.name if blocker is not None else ""
            train.status = (
                gave_way_status(train)
                if train.gave_way_to
                else f"Following {blocker.name}"
                if ahead
                else f"Waiting at a signal for room behind {blocker.name}"
                if blocker and signals.short_of_room(train)
                else f"Waiting at a signal for {blocker.name}"
                if blocker
                else "Waiting at a signal"
            )
            train.pace = 0.0
            train.waited += months
            return
        if allowed < wanted:
            train.pace = min(train.pace, pace * (allowed - train.along) / (wanted - train.along))
            if ahead is not None:
                train.status = f"Following {ahead.name}"
        train.along = allowed
        if train.along >= self.network.length(train) and train.shed == TO_SHED:
            train.platform = self.network.cell_at(train.path[-1])
            train.came_by = ([], 0.0)
            train.path = standing(self.constructions, train.platform, train.stall)
            train.along, train.pace, train.shed = stood_at(train.path), 0.0, IN_SHED
            return
        if train.along >= self.network.length(train) and train.shed == FROM_SHED:
            train.platform = self.network.cell_at(train.path[-1])
            train.came_by = (train.path, self.network.length(train))
            train.path, train.pace, train.shed = [], 0.0, ""
            return
        if train.along >= self.network.length(train):
            train.platform = self.network.cell_at(train.path[-1])
            stop = train.stops[train.heading % len(train.stops)]
            worth = 0.0 if stop.refuel_only else sum(self.cargo_worth(train))
            train.takings += worth
            self.schedules.ridden(train, (train.heading - 1) % len(train.stops), train.leg + worth)
            self.calls.arrive(train, stop)
            train.refuelling = engine.refuel_seconds(len(train.cars)) / SECONDS_PER_MONTH
            train.arrivals += 1
            train.heading = (train.heading + 1) % len(train.stops)
            if train.heading == 1:
                train.last_round, train.takings = train.takings, 0.0
            train.came_by = (train.path, self.network.length(train))
            train.path = []
            train.pace = 0.0
            train.waited = 0.0
            train.first = False
            schedule = self.schedules.of(train)
            if train.heading == 1 and schedule is not None:
                self.schedules.settle(schedule)

    def _wait_for_load(self, train: Train, stop: Stop, months: float) -> bool:
        """Has a train waiting for its cars to fill at a stop load what the station holds, and
        returns whether it moves on: full, it sets off; short of a full load with an engine shed
        at the station, it goes there and waits in it until the station holds enough to fill
        it, then comes back to load (_to_shed); without one it waits at the platform."""
        name = self.name_of(stop.cell)
        if train.shed == IN_SHED:
            if train.platform is None or self.constructions.shed_at(train.platform) is None:
                train.path, train.shed = [], ""
                return False
            if not self.calls.short(train, stop):
                return self._out_of_shed(train, stop.cell)
            train.waiting -= months
            train.status = f"Waiting in the engine shed at {name}"
            return False
        self.calls.load(train, stop)
        if self.calls.loaded(train, stop):
            train.waiting, train.shed = 0.0, ""
            return True
        main = self.constructions.main_station(stop.cell) or stop.cell
        shed = self.constructions.shed_of(main)
        stall = None if shed is None else self._free_stall(shed, main)
        if (
            shed is not None
            and stall is not None
            and self.calls.short(train, stop)
            and self._to_shed(train, shed, stall)
        ):
            return True
        train.waiting -= months
        train.status = f"Loading at {name}"
        return False

    def _free_stall(self, shed: Cell, station: Cell) -> int | None:
        """A stall of the station's engine shed no train stands in or is on its way to, of
        those its level gives it (shed_level), the middle ones first."""
        taken = {
            train.stall
            for train in self.trains
            if train.shed in (TO_SHED, IN_SHED)
            and (
                train.platform == shed
                or (train.path and self.network.cell_at(train.path[-1]) == shed)
            )
        }
        return next((stall for stall in stalls(self.shed_level(shed)) if stall not in taken), None)

    def _to_shed(self, train: Train, shed: Cell, stall: int) -> bool:
        """Sets a train waiting for a load off from where it stands into a stall of its
        station's engine shed (TO_SHED); whether track leads there."""
        if train.platform is not None and self.constructions.is_stop(train.platform):
            start = train.platform
        else:
            start = train.stops[(train.heading - 1) % len(train.stops)].cell
        engine = ENGINES[train.engine]
        way = self.route(start, shed, engine.electric, engine.maglev)
        if way is None:
            return False
        train.path, train.speeds = way
        train.along, train.pace, train.shed, train.stall = 0.0, 0.0, TO_SHED, stall
        train.status = "Running"
        return True

    def _out_of_shed(self, train: Train, station: Cell) -> bool:
        """Sets a train standing in a stall of an engine shed off back to its station to load
        (FROM_SHED): out of its stall's door, across the turntable and out along the shed's
        lead; whether track leads there."""
        shed = train.platform
        assert shed is not None
        engine = ENGINES[train.engine]
        way = self.route(shed, station, engine.electric, engine.maglev)
        if way is None:
            return False
        back, door, turntable = stall_way(self.constructions, shed, train.stall)
        points, speeds = way
        train.path = [back, door, turntable, *points[1:]]
        train.speeds = [speeds[0], speeds[0], *speeds]
        train.pace, train.shed = 0.0, FROM_SHED
        train.status = "Running"
        return True

    def _new_round(self, train: Train, months: float) -> bool:
        """Takes a train standing between rounds onto its schedule's changed stops, and keeps one
        on its way to a new schedule's first stop off the map until it gets there; returns
        whether it is off the map."""
        schedule = self.schedules.due(train)
        if schedule is not None and between_rounds(train):
            self.schedules.take_up(train, schedule)
        if train.away <= 0:
            return False
        train.away -= months
        if train.away > 0:
            there = self.name_of(train.stops[0].cell) if train.stops else "its first stop"
            train.status = f"On its way to {there}"
            return True
        train.away = 0.0
        return False

    def _leave_stuck(self, train: Train) -> None:
        """Lets a train that can't set off take up its schedule's changed stops at once, rather
        than wait for a round it can't finish."""
        schedule = self.schedules.of(train)
        if schedule is None:
            return
        self.schedules.settle(schedule)
        if self.schedules.due(train) is not None:
            self.schedules.take_up(train, schedule)

    def _choose_platform(self, train: Train, signals: Signals) -> None:
        """Takes the quickest way on to the station the train is bound for and from it to the stop
        after (onward_cost), if it has more than one platform: chosen as it sets off (_run), and
        looked for again as the way set for it comes within PLATFORM_CHOICE cells
        of the end of its path, and each PLATFORM_WAIT months it waits at a signal, from the end
        of the way set for it, a way counting HELD_WAY_COST cells longer for each cell of it
        another train holds."""
        blocked = bool(train.giving_way)
        length = self.network.length(train)
        if train.shed or (length - train.cleared > PLATFORM_CHOICE and not blocked):
            return
        check = (round(train.cleared, 6), int(train.waited / PLATFORM_WAIT) if blocked else -1)
        if train.platform_check == check:
            return
        train.platform_check = check
        there = train.stops[train.heading % len(train.stops)].cell
        cells = self.constructions.station_cells(self.constructions.main_station(there) or there)
        if len(cells) < 2:
            return
        self._take_quickest(train, signals, cells)

    @staticmethod
    def _no_way_status(engine: Engine) -> str:
        """What a train says when no track its engine runs on leads to its next stop."""
        if engine.electric:
            return NO_ELECTRIFIED_TRACK_ON
        return NO_MAGLEV_TRACK_ON if engine.maglev else NO_TRACK_ON

    def _keep_on_track(self, train: Train, signals: Signals) -> None:
        """Once track has changed, finds the train a new way on if the way set for it runs where
        track is no longer laid (_take_quickest); one still partly in the station it set off
        from with no way on from where it stands sets off from its platform again
        (_set_off_again); while no track leads on it is stranded, standing where it is until
        track changes again."""
        version = self.constructions.railway_version
        if train.laid_for == version:
            return
        if not train.path or self._still_laid(train):
            train.laid_for = version
            train.stranded = False
            return
        if train.shed == TO_SHED:
            cells = [self.network.cell_at(train.path[-1])]
        else:
            heading = train.heading - 1 if train.shed == FROM_SHED else train.heading
            there = train.stops[heading % len(train.stops)].cell
            cells = self.constructions.station_cells(
                self.constructions.main_station(there) or there
            )
        looked = self._take_quickest(train, signals, cells, lost=True)
        if (train.stranded or not looked) and self._set_off_again(train, signals, cells):
            looked, train.stranded = True, False
        if looked:
            train.laid_for = version

    def _set_off_again(self, train: Train, signals: Signals, cells: list[Cell]) -> bool:
        """Sets a train still partly in the station it set off from, on a leg to a stop, off
        again from its platform the quickest way to one of the station's cells it is bound for,
        giving up the track it holds, as its way on is gone; whether there was a way."""
        path = train.path
        if train.shed or len(path) < 2:
            return False
        ends = self.network.ends(train)
        out = next(
            (
                ends[k]
                for k in range(len(path) - 1)
                if not self.network.passing(_middle(path[k], path[k + 1]))[0]
            ),
            None,
        )
        if out is None or train.along - train.length >= out - 1e-6:
            return False
        engine = ENGINES[train.engine]
        here = self.network.cell_at(path[0])
        there = train.stops[train.heading % len(train.stops)].cell
        way = self.route(here, there, engine.electric, engine.maglev)
        if way is None:
            return False
        train.path = []
        signals.leave(train)
        train.path, train.speeds = way
        train.claims_for = train.path
        train.along = train.pace = 0.0
        if len(cells) > 1:
            self._take_quickest(train, signals, cells)
        return True

    def _still_laid(self, train: Train) -> bool:
        """Whether the way set for the train runs on what is built now from the cell its front
        is in to the station it is bound for."""
        network, path = self.network, train.path
        if self.constructions.main_station(network.cell_at(path[-1])) is None:
            return False
        engine = ENGINES[train.engine]
        grid = self.constructions.tile_map.grid
        ends = network.ends(train)
        for k in range(1, len(path) - 1):
            if ends[k + 1] < train.along:
                continue
            cell = network.cell_at(path[k])
            if math.dist(path[k], grid.center(*cell)) > 1e-6:
                continue
            entry = network.entry_point(cell, path[k - 1])
            exit_point = network.entry_point(cell, path[k + 1])
            if not network.leads(cell, entry, exit_point, engine.electric, engine.maglev):
                return False
        return True

    def _maybe_reroute(self, train: Train, signals: Signals) -> None:
        """Looks for a quicker way on to the station the train is bound for (_reroute) as half,
        a quarter and an eighth of the way set for it as it set off are left, and each
        REROUTE_WAIT months it has waited at signals on the way."""
        if train.shed or len(train.path) < 2:
            return
        length = self.network.length(train)
        if not train.leg_length:
            train.leg_length = length
        left = length - train.along
        due = False
        if train.reroute_marks < REROUTE_MARKS and left <= train.leg_length / 2 ** (
            train.reroute_marks + 1
        ):
            while train.reroute_marks < REROUTE_MARKS and left <= train.leg_length / 2 ** (
                train.reroute_marks + 1
            ):
                train.reroute_marks += 1
            due = True
        waits = int(train.waited / REROUTE_WAIT)
        if train.giving_way and waits > train.reroute_waits:
            train.reroute_waits = waits
            due = True
        if due:
            self._reroute(train, signals)

    def _reroute(self, train: Train, signals: Signals) -> None:
        """Sets the train a way on from the end of the track it holds to any platform of the
        station it is bound for, round track other trains hold, if it costs no more than
        REROUTE_GAIN of the way set for it now: each way its length, HELD_WAY_COST cells for each
        cell of it another train holds, and the way on from its platform to the stop after."""
        at = self._held_end(train)
        if at is None:
            return
        path = train.path
        there = train.stops[train.heading % len(train.stops)].cell
        cells = self.constructions.station_cells(self.constructions.main_station(there) or there)
        if self.network.cell_at(path[-1]) not in cells:
            return
        after = train.stops[(train.heading + 1) % len(train.stops)].cell
        engine = ENGINES[train.engine]
        stations = set(cells)

        def onward(platform: Cell) -> float:
            return self._onward_held_cost(train, signals, platform, after)

        grid = self.constructions.tile_map.grid

        def extra(cell: Cell, entry: int, exit_: int) -> float:
            way = (track_point(grid, cell, entry), track_point(grid, cell, exit_))
            return HELD_WAY_COST if signals.blocked(train, cell, way) else 0.0

        rest = path[at:]
        now = sum(math.dist(p, q) for p, q in itertools.pairwise(rest))
        start = self.network.ends(train)[at] - 1e-6
        now += sum(
            HELD_WAY_COST
            for crossing in passes(self.network, train)
            if crossing.start >= start
            and crossing.cell not in stations
            and signals.blocked(train, crossing.cell, (crossing.entry, crossing.exit))
        )
        now += onward(self.network.cell_at(path[-1]))
        cell = self.network.cell_at(_middle(path[at], path[at + 1]))
        entry = self.network.entry_point(cell, path[at])
        found = self.network.ways_avoiding(
            cell, entry, stations, extra, engine.electric, engine.maglev, now
        )
        best: tuple[float, list[Point], list[float]] | None = None
        for target, (cost, (points, speeds)) in found.items():
            total = math.dist(path[at], points[0]) + cost + onward(target)
            if best is None or total < best[0]:
                best = (total, points, speeds)
        if best is None or best[0] > now * REROUTE_GAIN:
            return
        _, points, speeds = best
        if path[at:] == [path[at], *points] or path[at + 1 :] == points:
            return
        train.path = path[: at + 1] + points
        train.speeds = train.speeds[:at] + [self.network.speed_in(cell)] + speeds
        train.claims_for = train.path

    def _held_end(self, train: Train) -> int | None:
        """Where on its path the track the train holds ends and it may be set another way on
        from, outside a station; None while it is still in the station it left or holds track
        only part of the way into a cell."""
        path = train.path
        ends = self.network.ends(train)
        at = next(
            (
                k
                for k in range(len(path) - 1)
                if ends[k] >= train.cleared - 1e-6
                and not self.network.passing(_middle(path[k], path[k + 1]))[0]
            ),
            None,
        )
        if at is None or (ends[at] > train.cleared + 1e-6 and train.cleared > 0):
            return None
        return at

    def _take_quickest(
        self, train: Train, signals: Signals, cells: list[Cell], lost: bool = False
    ) -> bool:
        """Sets the train the quickest way on from the end of the track it holds to one of a
        station's cells and from it to the stop after, a way counting HELD_WAY_COST cells longer
        for each cell of it, on either side of the station, another train holds: only if it ends elsewhere than the way set now,
        unless that one is `lost`: then from where the train came into the cell its front is in,
        as the track there may have changed too, taking the track under it again
        (railroads.sim.signals) as it next moves. Returns whether it looked for one: not while
        the train is still in the station it left."""
        path = train.path
        ends = self.network.ends(train)
        grid = self.constructions.tile_map.grid
        if lost:
            at = next(
                (
                    k
                    for k in range(len(path) - 2, 0, -1)
                    if ends[k] <= train.along + 1e-6
                    and math.dist(path[k], grid.center(*self.network.cell_at(path[k]))) > 1e-6
                    and not self.network.passing(_middle(path[k], path[k + 1]))[0]
                ),
                None,
            )
        else:
            at = next(
                (
                    k
                    for k in range(len(path) - 1)
                    if ends[k] >= train.cleared - 1e-6
                    and not self.network.passing(_middle(path[k], path[k + 1]))[0]
                ),
                None,
            )
            if at is not None and ends[at] > train.cleared + 1e-6 and train.cleared > 0:
                return True
        if at is None:
            return False
        a = path[at]
        cell = self.network.cell_at(_middle(a, path[at + 1]))
        entry = self.network.entry_point(cell, a)
        engine = ENGINES[train.engine]
        after = train.stops[(train.heading + 1) % len(train.stops)].cell
        best: tuple[float, Cell, tuple[list[Point], list[float]]] | None = None
        for target in cells:
            way = self.network.way_on(cell, entry, target, engine.electric, engine.maglev)
            if way is None:
                continue
            points = way[0]
            cost = sum(math.dist(p, q) for p, q in itertools.pairwise(points))
            cost += HELD_WAY_COST * self._blocked_along(train, signals, [a, *points], set(cells))
            cost += self._onward_held_cost(train, signals, target, after)
            if best is None or cost < best[0]:
                best = (cost, target, way)
        if best is None and lost:
            train.stranded = True
            return True
        if best is None or not lost and best[1] == self.network.cell_at(path[-1]):
            return True
        train.stranded = False
        points, speeds = best[2]
        train.path = path[: at + 1] + points
        train.speeds = train.speeds[:at] + [self.network.speed_in(cell)] + speeds
        train.claims_for = None if lost else train.path
        return True

    def position(self, train: Train, back: float = 0.0) -> tuple[Point, Point] | None:
        """Where the train is on the map, and which way it faces (TrackNetwork.position)."""
        return self.network.position(train, back)

    def move_onto(self, tile_map: TileMap, growth: Growth, move: Move) -> None:
        """Moves the stations' goods, demand, levels and names and every train onto
        the moved map, trading with `growth` from now on."""
        growth.railway = self
        self.station_trade = growth.station_trade
        self.owners = growth.owners
        self.goods = move.keys(self.goods)
        for goods in self.goods.values():
            goods.origins = {good: move.parcels(parcels) for good, parcels in goods.origins.items()}
        self.demand = move.keys(self.demand)
        self.levels = move.keys(self.levels)
        if self.tucked is not None:
            self.tucked = move.keys(self.tucked)
        self._towns = {}
        self.name_of.move_onto(tile_map, move)
        for train in self.trains:
            train.move(move)
        for schedule in self.schedules.all:
            for stop in schedule.stops:
                stop.cell = move.cell(stop.cell)
            schedule.shape = tuple((move.cell(cell), only) for cell, only in schedule.shape)
        self.network = TrackNetwork(self.constructions)
        growth.station_trade.update_reach()


@cache
def _newest(opened: tuple[str, ...]) -> tuple[str, ...]:
    """The engines fewer than NEWEST_SHOWN of the others outdate."""
    return tuple(
        name
        for name in opened
        if sum(ENGINES[newer].outdates(ENGINES[name]) for newer in opened) < NEWEST_SHOWN
    )


# What a train says while it waits at a stop for the player to set up its schedule.
BEING_SET_UP = "Waits until its schedule is set up"


def gave_way_status(train: Train) -> str:
    """What a train that gave way to break a ring of trains waiting on each other says until
    it moves on (railroads.sim.signals.Signals.untie)."""
    names = list(train.gave_way_to)
    listed = names[0] if len(names) < 2 else f"{', '.join(names[:-1])} and {names[-1]}"
    return f"Gave way to break a deadlock with {listed}"


def _middle(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

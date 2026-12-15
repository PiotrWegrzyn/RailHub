"""A train calling at a station (railroads.sim.railway): it unloads every car, freight into the
station and passengers and mail paid for there, swaps them for the stop's cars and fills those, and
waits until those the stop says to wait for are full. At a stop it only refuels at, it does none of
that and goes on with the cars it came with. An empty car of several goods takes the one that
would earn the most at the next stop, or if the train waits to fill it first one the station has no more room for, then one filling NEARLY_FULL of it (pick_load). Freight from
this station goes back in its stockpile for nothing; the rest waits as goods brought. The buildings
around the station take what they still want of it at once (railroads.sim.station_trade), and the
rest is handed out with the month's trade."""

import math
from typing import TYPE_CHECKING

from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import Station
from railroads.sim.facilities import Facility
from railroads.sim.goods import TRAVELLERS, Good, Mix, freight_of
from railroads.sim.grids import Cell
from railroads.sim.station_goods import StationGoods, add
from railroads.sim.trains import ENGINES, Car, Cargo, Parcels, Stop, Train, unit_tonnes

WAIT_MONTHS = math.inf
# The share of its room at the station a good fills from which a locked car of several goods takes
# it before others.
NEARLY_FULL = 0.7

if TYPE_CHECKING:
    from railroads.sim.railway import Railway


# What cars of several goods weigh full of each of them (StationCalls._full_tonnes), by the car, its
# engine, the generation asked for and the era's: asked of every train waiting to load, every frame.
_WEIGHTS: dict[tuple[Mix, str, int, int], tuple[tuple[Good, float], ...]] = {}


def _among(car: Car, cars: list[Car]) -> bool:
    """Whether a car is one of these, the very one and not one just like it."""
    return any(car is each for each in cars)


class StationCalls:
    def __init__(self, railway: Railway) -> None:
        self._railway = railway

    def arrive(self, train: Train, stop: Stop) -> None:
        """Calls at a stop: unloads every car, takes on the stop's cars and fills them."""
        train.called = True
        if not any(isinstance(b, Station) for b in self._railway.constructions.at(stop.cell)):
            train.status = "Its stop has no station"
            return
        working = self._railway.facilities_at(stop.cell)
        if stop.refuel_only:
            train.sanded = Facility.SAND_TOWER in working
            return
        goods = self._railway.station_goods(stop.cell)
        wanted = [
            (cargo, asked) for cargo, asked in stop.asked() if self._railway.can_carry(train, cargo)
        ]
        aboard = [car for car in train.cars if not car.dining]
        if train.loaded_at == stop.cell:
            aboard = self._swap_cars(aboard, wanted, goods, stop.cell, train.engine)
        else:
            demand = self._railway.station_demand(stop.cell)
            for car in train.cars:
                if car.load <= 0:
                    continue
                if car.good in TRAVELLERS:
                    wanted_there = demand.take_in(car.good, car.load)
                    add(goods.moved.unloaded, car.good, car.load)
                    for need, amount in wanted_there.items():
                        add(goods.moved.at_once, (need, car.good), amount)
                    earned = (
                        freight_of(car.good)
                        * sum(wanted_there.values())
                        * self._railway.price_factor(car.good)
                        * self._railway.fare_factor(train, car.good)
                        * self._railway.facility_pay(stop.cell, car.good)
                    )
                    self._railway.finances.earn(earned, car.good.value)
                    car.empty(car.load)
                    self._railway.history.deliver(self._railway.year, car.good)
                    continue
                unloaded = min(car.load, goods.room(car.good))
                if unloaded > 0:
                    self._store(goods, stop.cell, car.good, car.empty(unloaded))
                    add(goods.moved.unloaded, car.good, unloaded)
                    self._railway.history.deliver(self._railway.year, car.good)
                    self._railway.hand_out_now(stop.cell, car.good, unloaded)
            aboard = self._next_cars(aboard, wanted, train.engine)
        coach = self._railway.car_tare(Good.PASSENGERS, train.engine)
        built = self._railway.car_generation(Good.PASSENGERS, train.engine)
        express = ENGINES[train.engine].express
        dining = [Car(Good.PASSENGERS, dining=True, tare=coach, built=built)] if express else []
        train.cars = dining + aboard
        train.loaded_at = stop.cell
        train.sanded = Facility.SAND_TOWER in working
        self.load(train, stop)
        if self.waited_for(train, stop) and not self.loaded(train, stop):
            train.waiting = WAIT_MONTHS
            if not train.queued:
                self._railway.queue += 1
                train.queued = self._railway.queue

    def next_cell(self, train: Train, stop: Stop) -> Cell | None:
        """Where the cars the train takes on at a stop are bound: the next stop after it that
        isn't only for refuelling."""
        index = next((i for i, other in enumerate(train.stops) if other is stop), None)
        if index is None or len(train.stops) < 2:
            return None
        return train.stops[train.onward(index)].cell

    def boards(self, train: Train, stop: Stop, good: Good) -> bool:
        """Whether a good boards at a stop: passengers and mail don't when the next stop
        belongs to the same town (railroads.sim.towns)."""
        if good not in TRAVELLERS:
            return True
        onward = self.next_cell(train, stop)
        return onward is None or not self._railway.same_town(stop.cell, onward)

    def waited_for(self, train: Train, stop: Stop) -> list[Car]:
        """The train's cars it waits at a stop to fill: those the stop has it wait for, of the
        cars it took on there, one for each it asks for that the train can carry."""
        if not stop.wait_for_load:
            return []
        aboard = [car for car in train.cars if not car.dining]
        if all(stop.waits_for(index) for index in range(len(stop.cars))):
            return aboard
        waits = [
            stop.waits_for(index)
            for index, cargo in enumerate(stop.cars)
            if self._railway.can_carry(train, cargo)
        ]
        return [car for car, wait in zip(aboard, waits, strict=False) if wait]

    def _choosing(self, train: Train) -> list[Car]:
        """The empty cars of a train with cars of several goods, whose weight full is not settled
        yet, so each takes only what its engine can pull on top of the rest (rooms). A train of
        cars for one good each was given as many as its engine pulls full."""
        if all(car.mix is None for car in train.cars):
            return []
        return [car for car in train.cars if not car.dining and car.load <= EPSILON]

    def rooms(self, train: Train, stop: Stop) -> list[tuple[Car, list[Good]]]:
        """The cars still choosing what to take (_choosing), from the front, each with those of
        its goods the engine can pull it full of: on top of every car with a load, full, and of the
        cars ahead. One ahead that the train waits to fill counts as full of the heaviest of its
        goods that fits until it has chosen, one it doesn't wait for as empty."""
        choosing = self._choosing(train)
        if not choosing:
            return []
        waited = self.waited_for(train, stop)
        rest = self._railway.max_pull(train.engine) - sum(
            car.tonnes if car.dining else car.tare + car.capacity * unit_tonnes(car.good)
            for car in train.cars
            if not _among(car, choosing)
        )
        era = self._railway.wagon_era()
        rooms = []
        for car in choosing:
            fitting = [
                (good, tonnes)
                for good, tonnes in self._full_tonnes(train, car, era)
                if tonnes <= rest + EPSILON
            ]
            rooms.append((car, [good for good, _ in fitting]))
            if fitting:
                heaviest = max(tonnes for _, tonnes in fitting)
                rest -= heaviest if _among(car, waited) else car.tare
        return rooms

    def _full_tonnes(self, train: Train, car: Car, era: int) -> tuple[tuple[Good, float], ...]:
        """What one of the train's empty cars would weigh full of each of its goods, in tonnes,
        in the `era` of wagons (Railway.wagon_era)."""
        if car.mix is None:
            return ((car.good, car.tare + car.capacity * unit_tonnes(car.good)),)
        key = (car.mix, train.engine, car.generation, era)
        weights = _WEIGHTS.get(key)
        if weights is None:
            weights = _WEIGHTS[key] = tuple(
                (
                    good,
                    self._railway.car_tare(good, train.engine, car.generation)
                    + self._size(train, car, good) * unit_tonnes(good),
                )
                for good in car.mix.goods
            )
        return weights

    def left_behind(self, train: Train, stop: Stop) -> list[Car]:
        """The train's empty cars its engine can't pull full of any of their goods on top of the
        others: they stay at the station when it sets off, and it doesn't wait for them."""
        return [car for car, fitting in self.rooms(train, stop) if not fitting]

    def leave_behind(self, train: Train, stop: Stop) -> None:
        """Uncouples the cars a train setting off leaves at the station (left_behind)."""
        left = self.left_behind(train, stop)
        if left:
            train.cars = [car for car in train.cars if not _among(car, left)]

    @staticmethod
    def _pulled(train: Train, rooms: list[tuple[Car, list[Good]]]) -> float:
        """What the train weighs now without the cars it leaves at the station, by its `rooms`."""
        return train.tonnes - sum(car.tare for car, fitting in rooms if not fitting)

    def loaded(self, train: Train, stop: Stop) -> bool:
        """Whether every car the train waits at a stop to fill (waited_for) is full, takes no
        more as its engine pulls no more, stays behind, or can't be filled there."""
        most = self._railway.max_pull(train.engine)
        left = self.left_behind(train, stop)
        tonnes = train.tonnes - sum(car.tare for car in left)
        return all(
            self._room(tonnes, car, most) <= EPSILON or not self.boards(train, stop, car.good)
            for car in self.waited_for(train, stop)
            if not _among(car, left)
        )

    def short(self, train: Train, stop: Stop) -> bool:
        """Whether the stop's station holds too little to fill the room the cars the train waits
        there to fill have left (spare)."""
        most = self._railway.max_pull(train.engine)
        rooms = self.rooms(train, stop)
        tonnes = self._pulled(train, rooms)
        needed: dict[Good, float] = {}
        for car in self.waited_for(train, stop):
            fitting = next((goods for each, goods in rooms if each is car), None)
            if fitting == [] or not self.boards(train, stop, car.good):
                continue
            if car.mix is not None and fitting is not None:
                if not any(self._fills(train, stop, car, good) for good in fitting):
                    return True
                continue
            room = self._room(tonnes, car, most)
            if room > EPSILON:
                needed[car.good] = needed.get(car.good, 0.0) + room
        return any(self.spare(train, stop, good) < room - EPSILON for good, room in needed.items())

    def gathering(self, train: Train) -> dict[int, list[tuple[Good, float, float]]]:
        """The empty cars of several goods a train stands waiting to fill, by their place in it:
        they load nothing until the station holds enough of one good to fill them, so for each of
        their goods how much of it there is and how much fills the car, the nearest to it first."""
        if train.waiting <= 0 or not train.stops:
            return {}
        stop = train.stops[(train.heading - 1) % len(train.stops)]
        waited = self.waited_for(train, stop)
        rooms = self.rooms(train, stop)
        found = {}
        for index, car in enumerate(train.cars):
            fitting = next((goods for each, goods in rooms if each is car), None)
            if car.mix is None or not fitting or not _among(car, waited):
                continue
            goods = [
                (good, self.spare(train, stop, good), self._size(train, car, good))
                for good in fitting
            ]
            found[index] = sorted(goods, key=lambda each: -each[1] / each[2])
        return found

    def _next_cars(
        self, cars: list[Car], wanted: list[tuple[Cargo, int]], engine: str
    ) -> list[Car]:
        """The cars for the next leg: each keeps what the fullest car of its cargo still holds,
        freight that did not fit into the station; anything else left aboard is lost."""
        return self._match_cars(cars, wanted, engine)[0]

    def _match_cars(
        self, cars: list[Car], wanted: list[tuple[Cargo, int]], engine: str
    ) -> tuple[list[Car], list[Car]]:
        """The wanted cars, each the fullest car of its cargo and generation asked, made the size
        that generation is now behind the engine, or else a new one; and the cars left over."""
        left = sorted(cars, key=lambda car: -car.load)
        kept = []
        for cargo, asked in wanted:
            car = next((c for c in left if c.cargo == cargo and c.generation == asked), None)
            if car is None:
                kept.append(self._new_car(cargo, engine, asked))
            else:
                left.remove(car)
                railway = self._railway
                car.capacity = railway.car_capacity(car.good, engine, car.mix, asked)
                car.tare = railway.car_tare(car.good, engine, asked)
                car.built = railway.car_generation(car.good, engine, asked)
                kept.append(car)
        return kept, left

    def _new_car(self, cargo: Cargo, engine: str, asked: int = 0) -> Car:
        railway = self._railway
        if isinstance(cargo, Mix):
            good = cargo.goods[0]
            return Car(
                good,
                capacity=railway.car_capacity(good, engine, cargo, asked),
                mix=cargo,
                tare=railway.car_tare(good, engine, asked),
                generation=asked,
                built=railway.car_generation(good, engine, asked),
            )
        return Car(
            cargo,
            capacity=railway.car_capacity(cargo, engine, asked=asked),
            tare=railway.car_tare(cargo, engine, asked),
            generation=asked,
            built=railway.car_generation(cargo, engine, asked),
        )

    def _swap_cars(
        self,
        cars: list[Car],
        wanted: list[tuple[Cargo, int]],
        goods: StationGoods,
        station: Cell,
        engine: str,
    ) -> list[Car]:
        """Swaps a train's cars for the wanted ones at the station that filled them: each wanted
        car keeps the fullest car of its cargo, and what dropped cars held goes back into the
        stockpile."""
        kept, left = self._match_cars(cars, wanted, engine)
        for car in left:
            if car.load > 0:
                add(goods.moved.loaded, car.good, -car.load)
                self._store(goods, station, car.good, car.empty(car.load))
        return kept

    @staticmethod
    def _store(goods: StationGoods, station: Cell, good: Good, parcels: Parcels) -> None:
        """Puts unloaded cargo in the station: what came from here goes back in its stockpile
        for nothing, the rest waits as goods brought."""
        home = parcels.pop(station, 0.0)
        if home > 0:
            goods.stockpile[good] = goods.stockpile.get(good, 0.0) + home
        if parcels:
            goods.bring(good, parcels)

    def load(self, train: Train, stop: Stop) -> None:
        """Tops each car up from the player's goods reserved for their trains at the stop, then
        from its stockpile, then with goods trains brought that the buildings around it have no
        use for this month; of all of those only what is left past the trains waiting there since
        before it (ahead), so one fills up before the next."""
        goods = self._railway.station_goods(stop.cell)
        most = self._railway.max_pull(train.engine)
        # What the train weighs, weighed again only once a car changed: a train waiting to load
        # is topped up every frame, and weighing it car by car for each of its cars cost most
        # of a frame with many trains at stations.
        rooms = self.rooms(train, stop)
        tonnes = self._pulled(train, rooms)
        waited = self.waited_for(train, stop)
        for car in train.cars:
            if car.dining:
                continue
            fitting = next((goods for each, goods in rooms if each is car), None)
            if fitting is not None:
                if not fitting:
                    continue
                if car.mix is not None:
                    if not self.pick_load(train, stop, car, _among(car, waited), fitting):
                        continue
                    tonnes = self._pulled(train, rooms)
            if not self.boards(train, stop, car.good):
                continue
            left = self._held(stop, car.good)
            if left <= 0:
                continue
            left -= self.ahead(train, stop, car.good)
            for store in (goods.reserved, goods.stockpile):
                take = min(self._room(tonnes, car, most), store.get(car.good, 0.0), left)
                if take > 0:
                    left -= take
                    car.fill({stop.cell: take})
                    store[car.good] -= take
                    add(goods.moved.loaded, car.good, take)
                    rooms = self.rooms(train, stop)
                    tonnes = self._pulled(train, rooms)
            spare = goods.brought.get(car.good, 0.0)
            spare -= self._railway.station_demand(stop.cell).monthly_want(car.good)
            transfer = min(self._room(tonnes, car, most), spare, left)
            if transfer > 0:
                car.fill(goods.release(car.good, transfer))
                add(goods.moved.loaded, car.good, transfer)
                rooms = self.rooms(train, stop)
                tonnes = self._pulled(train, rooms)

    def room_for(self, train: Train, stop: Stop) -> dict[Good, float]:
        """How much more of each good the train's cars can take on at a stop."""
        most = self._railway.max_pull(train.engine)
        rooms = self.rooms(train, stop)
        tonnes = self._pulled(train, rooms)
        behind = [car for car, fitting in rooms if not fitting]
        room: dict[Good, float] = {}
        for car in train.cars:
            if (
                car.dining
                or _among(car, behind)
                or car.good in TRAVELLERS
                or not self.boards(train, stop, car.good)
            ):
                continue
            left = self._room(tonnes, car, most)
            if left > EPSILON:
                room[car.good] = room.get(car.good, 0.0) + left
        return room

    @staticmethod
    def _room(tonnes: float, car: Car, most: float) -> float:
        """How much more a car takes: up to its capacity, and no more than its engine pulls
        behind a train weighing `tonnes`."""
        spare_tonnes = max(0.0, most - tonnes)
        return min(car.capacity - car.load, spare_tonnes / unit_tonnes(car.good))

    def ahead(self, train: Train, stop: Stop, good: Good) -> float:
        """How much of a good the trains waiting to load at a stop since before this one can still
        take: theirs first, so that one train fills up before the next gets any."""
        return sum(
            self._takes(other, other.stops[(other.heading - 1) % len(other.stops)], good)
            for other in self._railway.trains
            if other.waiting > 0
            and other is not train
            and other.loaded_at == stop.cell
            and (not train.queued or other.queued < train.queued)
        )

    def _takes(self, train: Train, stop: Stop, good: Good) -> float:
        """How much more of a good a train waiting at a stop can take, an empty car of several
        goods counting as one for each of those it may still choose (rooms)."""
        if not self.boards(train, stop, good):
            return 0.0
        rooms = self.rooms(train, stop)
        room = 0.0
        for car in train.cars:
            fitting = next((goods for each, goods in rooms if each is car), None)
            if car.dining or fitting == []:
                continue
            if fitting is not None and car.mix is not None:
                room += self._size(train, car, good) if good in fitting else 0.0
            elif car.good == good:
                room += car.capacity - car.load
        most = self._railway.max_pull(train.engine) - self._pulled(train, rooms)
        return min(room, max(0.0, most) / unit_tonnes(good))

    def spare(self, train: Train, stop: Stop, good: Good) -> float:
        """How much of a good a train's cars can take at a stop: what is held for trains there
        (_held) past what those waiting there since before it can take (ahead)."""
        held = self._held(stop, good)
        return max(0.0, held - self.ahead(train, stop, good)) if held > 0 else 0.0

    def _held(self, stop: Stop, good: Good) -> float:
        """How much of a good trains can take at a stop: the goods reserved for trains there, its
        stockpile, and what trains brought that the buildings around it have no use for this
        month."""
        goods = self._railway.station_goods(stop.cell)
        brought = goods.brought.get(good, 0.0)
        brought -= self._railway.station_demand(stop.cell).monthly_want(good)
        kept = goods.reserved.get(good, 0.0) + goods.stockpile.get(good, 0.0)
        return kept + max(0.0, brought)

    def pick_load(
        self, train: Train, stop: Stop, car: Car, full: bool, goods_fitting: list[Good]
    ) -> bool:
        """Sets an empty car of several to the one of the goods its engine can pull it full of
        (`goods_fitting`) that a full car of would earn the most at the train's next stop; if none
        would earn anything there, the one there is most of here. With `full`, for a car the train
        waits to fill, only goods the station holds enough of to fill it count, and it takes one
        the station holds all it can of before one filling NEARLY_FULL of its room there, and that
        before the rest, what it would earn deciding between goods as pressing. Returns whether it
        found one."""
        destination = self.next_cell(train, stop)
        goods = self._railway.station_goods(stop.cell)
        best: tuple[int, float, float, Good] | None = None
        for good in goods_fitting:
            capacity = self._size(train, car, good)
            held = self.spare(train, stop, good)
            amount = min(capacity, held)
            if amount <= EPSILON or (full and amount < capacity - EPSILON):
                continue
            worth = 0.0
            if destination is not None and destination != stop.cell:
                worth = self._railway.worth_at(destination, [(good, amount)])[0]
            pressing = 0
            if full:
                limit = goods.limit(good)
                pressing = (held >= limit * NEARLY_FULL - EPSILON) + (held >= limit - EPSILON)
            if best is None or (pressing, worth, amount) > best[:3]:
                best = (pressing, worth, amount, good)
        if best is None:
            return False
        car.good = best[3]
        car.capacity = self._size(train, car, best[3])
        car.tare = self._railway.car_tare(best[3], train.engine, car.generation)
        return True

    def _fills(self, train: Train, stop: Stop, car: Car, good: Good) -> bool:
        """Whether the station holds enough of a good to fill an empty car of several with it."""
        return self.spare(train, stop, good) >= self._size(train, car, good) - EPSILON

    def _size(self, train: Train, car: Car, good: Good) -> float:
        """How much of a good a car of several holds."""
        return self._railway.car_capacity(good, train.engine, car.mix, car.generation)

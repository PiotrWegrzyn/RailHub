"""A train calling at a station (railroads.sim.railway): it unloads every car, freight into the
station and passengers and mail paid for there, swaps them for the stop's cars and fills those, and
waits until those the stop says to wait for are full. At a stop it only refuels at, it does none of
that and goes on with the cars it came with. An empty general car takes the good of its kind that
would earn the most at the next stop, and one of several goods that the train waits to fill first
one the station has no more room for, then one filling NEARLY_FULL of it (pick_load). Freight from
this station goes back in its stockpile for nothing; the rest waits as goods brought. The buildings
around the station take what they still want of it at once (railroads.sim.station_trade), and the
rest is handed out with the month's trade."""

import math
from typing import TYPE_CHECKING

from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import Station
from railroads.sim.facilities import Facility
from railroads.sim.goods import TRAVELLERS, General, Good, Mix, choices, freight_of
from railroads.sim.grids import Cell
from railroads.sim.station_goods import StationGoods, add
from railroads.sim.trains import ENGINES, Car, Cargo, Parcels, Stop, Train, unit_tonnes

WAIT_MONTHS = math.inf
# The share of its room at the station a good fills from which a locked car of several goods takes
# it before others.
NEARLY_FULL = 0.7

if TYPE_CHECKING:
    from railroads.sim.railway import Railway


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

    def loaded(self, train: Train, stop: Stop) -> bool:
        """Whether every car the train waits at a stop to fill (waited_for) is full, takes no
        more as its engine pulls no more, or can't be filled there."""
        most = self._railway.max_pull(train.engine)
        tonnes = train.tonnes
        return all(
            self._room(tonnes, car, most) <= EPSILON or not self.boards(train, stop, car.good)
            for car in self.waited_for(train, stop)
        )

    def short(self, train: Train, stop: Stop) -> bool:
        """Whether the stop's station holds too little to fill the room the cars the train waits
        there to fill have left (spare)."""
        most = self._railway.max_pull(train.engine)
        tonnes = train.tonnes
        needed: dict[Good, float] = {}
        for car in self.waited_for(train, stop):
            if not self.boards(train, stop, car.good):
                continue
            if car.general is not None and car.load <= EPSILON:
                if not any(self._fills(train, stop, car, good) for good in choices(car.general)):
                    return True
                continue
            room = self._room(tonnes, car, most)
            if room > EPSILON:
                needed[car.good] = needed.get(car.good, 0.0) + room
        return any(self.spare(stop, good) < room - EPSILON for good, room in needed.items())

    def gathering(self, train: Train) -> dict[int, list[tuple[Good, float, float]]]:
        """The empty cars of several goods a train stands waiting to fill, by their place in it:
        they load nothing until the station holds enough of one good to fill them, so for each of
        their goods how much of it there is and how much fills the car, the nearest to it first."""
        if train.waiting <= 0 or not train.stops:
            return {}
        stop = train.stops[(train.heading - 1) % len(train.stops)]
        waited = self.waited_for(train, stop)
        found = {}
        for index, car in enumerate(train.cars):
            if car.general is None or car.load > EPSILON or not any(car is w for w in waited):
                continue
            goods = [
                (good, self.spare(stop, good), self._size(train, car, good))
                for good in choices(car.general)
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
                car.capacity = railway.car_capacity(car.good, engine, car.general, asked)
                car.tare = railway.car_tare(car.good, engine, asked)
                car.built = railway.car_generation(car.good, engine, asked)
                kept.append(car)
        return kept, left

    def _new_car(self, cargo: Cargo, engine: str, asked: int = 0) -> Car:
        railway = self._railway
        if isinstance(cargo, General | Mix):
            good = choices(cargo)[0]
            return Car(
                good,
                capacity=railway.car_capacity(good, engine, cargo, asked),
                general=cargo,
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
        use for this month."""
        goods = self._railway.station_goods(stop.cell)
        most = self._railway.max_pull(train.engine)
        # What the train weighs, weighed again only once a car changed: a train waiting to load
        # is topped up every frame, and weighing it car by car for each of its cars cost most
        # of a frame with many trains at stations.
        tonnes = train.tonnes
        waited = self.waited_for(train, stop)
        for car in train.cars:
            if car.dining:
                continue
            if car.general is not None and car.load <= EPSILON:
                full = any(car is other for other in waited)
                if not self.pick_load(train, stop, car, full):
                    continue
                tonnes = train.tonnes
            if not self.boards(train, stop, car.good):
                continue
            for store in (goods.reserved, goods.stockpile):
                take = min(self._room(tonnes, car, most), store.get(car.good, 0.0))
                if take > 0:
                    car.fill({stop.cell: take})
                    store[car.good] -= take
                    add(goods.moved.loaded, car.good, take)
                    tonnes = train.tonnes
            spare = goods.brought.get(car.good, 0.0)
            spare -= self._railway.station_demand(stop.cell).monthly_want(car.good)
            transfer = min(self._room(tonnes, car, most), spare)
            if transfer > 0:
                car.fill(goods.release(car.good, transfer))
                add(goods.moved.loaded, car.good, transfer)
                tonnes = train.tonnes

    def room_for(self, train: Train, stop: Stop) -> dict[Good, float]:
        """How much more of each good the train's cars can take on at a stop."""
        most = self._railway.max_pull(train.engine)
        tonnes = train.tonnes
        room: dict[Good, float] = {}
        for car in train.cars:
            if car.dining or car.good in TRAVELLERS or not self.boards(train, stop, car.good):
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

    def spare(self, stop: Stop, good: Good) -> float:
        """How much of a good a car can take at a stop: the goods reserved for trains there, its
        stockpile, and what trains brought that the buildings around it have no use for this
        month."""
        goods = self._railway.station_goods(stop.cell)
        brought = goods.brought.get(good, 0.0)
        brought -= self._railway.station_demand(stop.cell).monthly_want(good)
        kept = goods.reserved.get(good, 0.0) + goods.stockpile.get(good, 0.0)
        return kept + max(0.0, brought)

    def pick_load(self, train: Train, stop: Stop, car: Car, full: bool = False) -> bool:
        """Sets an empty general car, or car of several, to the good of its kind that a full car
        of would earn the most at the train's next stop; if none would earn anything there, the
        one there is most of here. With `full`, for a car the train waits to fill, only goods the
        station holds enough of to fill it count, and a car of several takes one the station holds
        all it can of before one filling NEARLY_FULL of its room there, and that before the rest,
        what it would earn deciding between goods as pressing. Returns whether it found one."""
        assert car.general is not None
        destination = self._railway.destination(train)
        goods = self._railway.station_goods(stop.cell)
        by_room = full and isinstance(car.general, Mix)
        best: tuple[int, float, float, Good] | None = None
        for good in choices(car.general):
            capacity = self._size(train, car, good)
            held = self.spare(stop, good)
            amount = min(capacity, held)
            if amount <= EPSILON or (full and amount < capacity - EPSILON):
                continue
            worth = 0.0
            if destination is not None and destination != stop.cell:
                worth = self._railway.worth_at(destination, [(good, amount)])[0]
            pressing = 0
            if by_room:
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
        """Whether the station holds enough of a good to fill an empty general car, or car of
        several, with it."""
        return self.spare(stop, good) >= self._size(train, car, good) - EPSILON

    def _size(self, train: Train, car: Car, good: Good) -> float:
        """How much of a good a general car, or car of several, holds."""
        return self._railway.car_capacity(good, train.engine, car.general, car.generation)

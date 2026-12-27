"""How cars load at a station and how long a train waits for them (railroads.sim.calls), in words:
what the (?) over a schedule's stops and the Loading cars tab of the help both show, under each
head a name and what to know of it. docs/loading-cars.md tells the same at more length."""

from railroads.sim.calls import NEARLY_FULL
from railroads.sim.goods import MIX_MOST, Good
from railroads.sim.railway import MIXED_CARS_ERA
from railroads.sim.trains import BASE_GENERATION, car_size, mixed_car_size

# What a car of several goods can't do.
MIXED_LIMITS = (
    "Passengers and mail ride only in cars of their own. Processed food, such as bread, meat or"
    " cans, packs loosely beside other goods, so a car of several holds less of it:"
    f" {mixed_car_size(Good.BREAD):g} bread instead of {car_size(Good.BREAD):g} in a car of"
    f" generation {BASE_GENERATION}."
)
LOADING_GUIDE: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "Kinds of cars",
        (
            ("One good", "Carries that good alone."),
            (
                "Several goods",
                (
                    f"From era {MIXED_CARS_ERA}: drop up to {MIX_MOST} goods on a car. It carries one"
                    " of them at a time, never two together."
                ),
            ),
            ("Its limits", MIXED_LIMITS),
        ),
    ),
    (
        "Lock open",
        (
            ("Loads", "At once, whatever is there, and the train does not wait for it."),
            (
                "Several goods",
                (
                    "Takes the one that pays most at the next stop for what the car can load now, full"
                    " or not."
                ),
            ),
        ),
    ),
    (
        "Lock shut",
        (
            ("One good", "Loads as the good comes in, and the train waits until the car is full."),
            (
                "Several goods",
                (
                    "Stays empty until the station holds enough of one of them to fill it. Nothing is"
                    " set aside meanwhile: other trains and the buildings around may still take it."
                    " The car shows the good nearest to filling it and how much of it there is."
                ),
            ),
            (
                "Enough of several",
                (
                    "First a good the station is full of, then one it is at least"
                    f" {NEARLY_FULL:.0%} full of, then the rest. Between goods as full, the one a full"
                    " car of which pays most at the next stop."
                ),
            ),
        ),
    ),
    (
        "The train",
        (
            ("Order", "Cars choose one by one from the front, each on its own."),
            (
                "Weight",
                (
                    "Each car takes only a good the engine can pull it full of on top of the cars"
                    " in front. If none is light enough, the car stays at the station and the train"
                    " does not wait for it."
                ),
            ),
            ("Leaves", "Once every locked car is full, or the engine pulls no more."),
            (
                "Can load",
                (
                    "What the station gathered, what is reserved for your trains, and what trains"
                    " brought that the buildings around have no use for this month."
                ),
            ),
            ("Passengers, mail", "Only board for a stop in another town."),
        ),
    ),
)

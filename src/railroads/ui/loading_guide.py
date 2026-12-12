"""How cars load at a station and how long a train waits for them (railroads.sim.calls), in words:
what the (?) over a schedule's stops and the Loading cars tab of the help both show, under each
head a name and what to know of it. docs/loading-cars.md tells the same at more length."""

from railroads.sim.calls import NEARLY_FULL
from railroads.sim.goods import MIX_MOST
from railroads.sim.railway import GENERAL_CARS_ERA, MIXED_CARS_ERA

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
            (
                "General",
                f"From era {GENERAL_CARS_ERA}: any food, or any common goods, one at a time.",
            ),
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
            ("General", "Waits for enough of one good too, and takes the best paid."),
        ),
    ),
    (
        "The train",
        (
            ("Order", "Cars choose one by one from the front, each on its own."),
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

"""How the wagons of each generation (railroads.sim.trains.GENERATIONS) are built, from the
pioneers' to today's: ERAS."""

from dataclasses import dataclass

from railroads.sim.trains import CAR_LENGTHS, COACH_LENGTHS, GENERATIONS
from railroads.ui.pixel.train_scale import COUPLING, SCALE


def half_of(length: float) -> float:
    """Half the length, buffers apart, in model cells, of a car `length` cells long on the map with
    its coupling."""
    return (length / SCALE - COUPLING) / 2


@dataclass(frozen=True)
class Era:
    """How the cars of one generation are built: the radius of their wheels, whether they ride on
    bogies and run on spoked wheels, whether their buffers are dumb blocks of timber, how high a
    van's sides stand, how far a body reaches either side of the track's middle, and half a goods
    wagon's length and a coach's, as long as the simulation's cars of that generation."""

    wheel: float
    bogies: bool
    spoked: bool
    dumb: bool
    top: float
    generation: int
    wide: float = 0.08
    # How far over its wheels a wagon's floor lies.
    clearance: float = 0.02
    # How much shorter at each end a goods wagon's body is than its frame, all of it left at the
    # back for a brakeman's cab.
    less: float = 0.0

    @property
    def half(self) -> float:
        return half_of(CAR_LENGTHS[self.generation - 1]) - self.less

    @property
    def coach_half(self) -> float:
        return half_of(COACH_LENGTHS[self.generation - 1])

    @property
    def floor(self) -> float:
        """Where the floor lies, on top of the frame."""
        return 2 * self.wheel + self.clearance


# The wagons of each generation, from the pioneers' to today's.
ERAS: dict[int, Era] = {
    1: Era(
        wheel=0.032,
        bogies=False,
        spoked=True,
        dumb=True,
        top=0.182,
        generation=1,
        wide=0.064,
        clearance=0.008,
    ),
    2: Era(
        wheel=0.034,
        bogies=False,
        spoked=True,
        dumb=False,
        top=0.2,
        generation=2,
        wide=0.07,
        clearance=0.01,
    ),
    3: Era(
        wheel=0.034,
        bogies=False,
        spoked=True,
        dumb=False,
        top=0.205,
        generation=3,
        wide=0.075,
        clearance=0.012,
    ),
    4: Era(
        wheel=0.035,
        bogies=False,
        spoked=True,
        dumb=False,
        top=0.222,
        generation=4,
        wide=0.08,
        clearance=0.014,
    ),
    5: Era(
        wheel=0.035,
        bogies=False,
        spoked=False,
        dumb=False,
        top=0.235,
        generation=5,
        wide=0.081,
        clearance=0.016,
    ),
    6: Era(
        wheel=0.034,
        bogies=True,
        spoked=False,
        dumb=False,
        top=0.25,
        generation=6,
        wide=0.082,
        clearance=0.022,
    ),
    7: Era(
        wheel=0.034,
        bogies=True,
        spoked=False,
        dumb=False,
        top=0.268,
        generation=7,
        wide=0.083,
        clearance=0.024,
    ),
}
assert set(ERAS) == set(range(1, GENERATIONS + 1))

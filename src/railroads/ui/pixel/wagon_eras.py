"""How the wagons of each generation (railroads.sim.trains.GENERATIONS) are built, from the
pioneers' to today's: ERAS."""

from dataclasses import dataclass

from railroads.sim.trains import CAR_LENGTHS, COACH_LENGTHS, GENERATIONS
from railroads.ui.pixel.models import RGB
from railroads.ui.pixel.train_scale import COUPLING, SCALE

FRAME: RGB = (34, 32, 34)
OLD_FRAME: RGB = (70, 52, 40)
ROOF_GREY: RGB = (110, 108, 112)
OLD_ROOF: RGB = (84, 82, 84)


def half_of(length: float) -> float:
    """Half the length, buffers apart, in model cells, of a car `length` cells long on the map with
    its coupling."""
    return (length / SCALE - COUPLING) / 2


@dataclass(frozen=True)
class Era:
    """How the cars of one generation are built: the radius of their wheels, whether they ride on
    bogies, are built of wood or steel and run on spoked wheels, whether their buffers are dumb
    blocks of timber, how high a van stands, how far a body reaches either side of the track's
    middle, and half a goods wagon's length and a coach's, as long as the simulation's cars of
    that generation."""

    wheel: float
    bogies: bool
    wood: bool
    spoked: bool
    dumb: bool
    top: float
    # Coaches' paint: body, band, and roof.
    livery: tuple[RGB, RGB, RGB]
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

    @property
    def frame(self) -> RGB:
        return OLD_FRAME if self.generation <= 2 else FRAME

    @property
    def roof(self) -> RGB:
        return OLD_ROOF if self.wood else ROOF_GREY


# The wagons of each generation, from the pioneers' to today's.
ERAS: dict[int, Era] = {
    1: Era(
        wheel=0.032,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=True,
        top=0.182,
        livery=((226, 184, 52), (40, 40, 44), (52, 50, 48)),
        generation=1,
        wide=0.064,
        clearance=0.008,
    ),
    2: Era(
        wheel=0.034,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=False,
        top=0.2,
        livery=((176, 98, 46), (206, 160, 82), (128, 126, 120)),
        generation=2,
        wide=0.07,
        clearance=0.01,
    ),
    3: Era(
        wheel=0.034,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=False,
        top=0.205,
        livery=((46, 92, 64), (214, 200, 160), (122, 120, 114)),
        generation=3,
        wide=0.075,
        clearance=0.012,
    ),
    4: Era(
        wheel=0.035,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=False,
        top=0.222,
        livery=((150, 86, 44), (226, 190, 110), (90, 88, 90)),
        generation=4,
        wide=0.08,
        clearance=0.014,
    ),
    5: Era(
        wheel=0.035,
        bogies=False,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.235,
        livery=((140, 34, 40), (228, 210, 164), (104, 102, 106)),
        generation=5,
        wide=0.083,
        clearance=0.016,
    ),
    6: Era(
        wheel=0.034,
        bogies=True,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.25,
        livery=((42, 66, 112), (204, 208, 214), (96, 98, 104)),
        generation=6,
        wide=0.086,
        clearance=0.022,
    ),
    7: Era(
        wheel=0.034,
        bogies=True,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.27,
        livery=((238, 238, 236), (196, 32, 42), (150, 152, 156)),
        generation=7,
    ),
}
assert set(ERAS) == set(range(1, GENERATIONS + 1))

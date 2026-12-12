"""Where the buildings of a farmstead stand at the head of its field, in the top corner of its
hex behind the headland (railroads.ui.building_spots): their wings turned on the ground to run
along the two edges meeting at that corner, and what stands in the yard between them."""

import math

from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.parts import METRE, SCALE

SITE = Frame(0, 0)
# The two wings of a farmstead's yard, turned on the ground so their long walls run along the two
# edges of the hex that meet at its top corner, behind the field, 120 degrees to each other: the
# left wing, long back along `v`, and the right wing, long across along `u`.
LEFT_WING = math.radians(15)
RIGHT_WING = -math.radians(15)
# A third wing, long straight down the picture, along the hex's side edge, its gable end to the
# viewer, closing a yard on three sides (turned nearly the whole eighth a Frame may turn).
SIDE_WING = math.radians(44.5)

# Where a farmstead stands in its hex, in metres on the ground from its spot, `x` across and `y`
# down the picture (building_spots.FARMSTEAD_OUT, straight back from the cell's middle): the cell
# is CELL metres across (a metre along a wall shows METRE units across the picture, so a metre
# straight across the ground takes METRE times the square root of two), the hex's top corner TOP
# straight back from the spot, and the field's headland HEADLAND in front of it
# (building_spots.FARMSTEAD_HEADLAND). The wings stand INSET in from the two edges meeting at that
# corner, clear of the reeds where the hex beyond is water.
CELL = 32 / (SCALE * METRE * math.sqrt(2))
TOP = CELL / math.sqrt(3) - FARMSTEAD_OUT * CELL
HEADLAND = FARMSTEAD_HEADLAND * CELL
INSET = 5.5
EDGE_LEFT = (-math.cos(math.pi / 6), math.sin(math.pi / 6))
EDGE_RIGHT = (math.cos(math.pi / 6), math.sin(math.pi / 6))
INWARD_LEFT = (math.sin(math.pi / 6), math.cos(math.pi / 6))
INWARD_RIGHT = (-math.sin(math.pi / 6), math.cos(math.pi / 6))


def on_site(x: float, y: float) -> tuple[float, float]:
    """Where on SITE (u, v) the ground `x` metres across and `y` down the picture from the
    farmstead's spot lies."""
    return (x + y) / math.sqrt(2), (x - y) / math.sqrt(2)


def _corner(inset: float) -> tuple[float, float]:
    """The ground (x, y) where the lines `inset` metres in from the two top edges of the hex
    meet, straight back from the spot."""
    return 0.0, -TOP + inset / math.sin(math.pi / 3)


def clear_of(wing: float) -> float:
    """How far down one edge's inset line a wing must start to stay clear of a wing `wing`
    metres deep standing in the corner along the other edge."""
    return wing / math.sin(math.pi / 3)


def left_wing(deep: float, along: float = 0.0, inset: float = INSET) -> tuple[float, float]:
    """Where on SITE (u, v) to stand a left wing (LEFT_WING) `deep` metres long, its back wall
    `inset` metres in from the top-left edge of the hex and its near end `along` metres down that
    edge from the corner."""
    cx, cy = _corner(inset)
    return on_site(cx + EDGE_LEFT[0] * (along + deep), cy + EDGE_LEFT[1] * (along + deep))


def right_wing(deep: float, along: float = 0.0, inset: float = INSET) -> tuple[float, float]:
    """Where on SITE (u, v) to stand a right wing (RIGHT_WING) reaching `deep` metres in from
    its back wall, which runs `inset` metres in from the top-right edge of the hex, its near end
    `along` metres down that edge from the corner."""
    cx, cy = _corner(inset)
    nx, ny = INWARD_RIGHT
    return on_site(cx + EDGE_RIGHT[0] * along + nx * deep, cy + EDGE_RIGHT[1] * along + ny * deep)


def standing(spot: tuple[float, float], turn: float) -> Frame:
    """A frame with its corner at SITE (u, v) `spot`, turned `turn` on the ground."""
    return Frame(*SITE.at(*spot), turn)


def by_left(along: float, inward: float) -> tuple[float, float]:
    """Where on SITE (u, v) the ground `along` metres down the top-left edge's inset line from
    the corner and `inward` metres in from it lies."""
    cx, cy = _corner(INSET)
    nx, ny = INWARD_LEFT
    return on_site(cx + EDGE_LEFT[0] * along + nx * inward, cy + EDGE_LEFT[1] * along + ny * inward)


def by_right(along: float, inward: float) -> tuple[float, float]:
    """Where on SITE (u, v) the ground `along` metres down the top-right edge's inset line from
    the corner and `inward` metres in from it lies."""
    cx, cy = _corner(INSET)
    nx, ny = INWARD_RIGHT
    return on_site(
        cx + EDGE_RIGHT[0] * along + nx * inward, cy + EDGE_RIGHT[1] * along + ny * inward
    )


def yard(across: float, down: float) -> tuple[float, float]:
    """Where on SITE (u, v) the ground `across` metres right of the corner and `down` metres
    below it lies, the corner being where the wings' inset lines meet."""
    cx, cy = _corner(INSET)
    return on_site(cx + across, cy + down)

"""Cars parked along the kerbs of asphalt (railroads.ui.pixel.road_surfaces): small saloons in a
few colours, drawn at the scale of the buildings as boxes in the map's own projection, a body on
dark wheels with a glass cabin and a roof in the body's colour, lit from the upper left.

A road runs along one edge of a hex, and opposite edges run the same way, so a car along each of
CAR_SIDES, the edges a fence of the same number faces (railroads.ui.pixel.art.fences), facing
either way along it (CAR_FACINGS), covers every kerb. Each is anchored on the middle of where it
stands."""

import math
from functools import partial

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.art.painter import Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE
from railroads.ui.pixel.projection import RGB, Point

CAR_SIDES = (0, 1, 2)
CAR_FACINGS = (0, 1)
CAR_COLOURS: dict[str, RGB] = {
    "cream": (226, 216, 188),
    "red": (170, 48, 40),
    "blue": (118, 156, 186),
    "green": (86, 120, 88),
    "black": (38, 38, 42),
    "grey": (150, 150, 148),
    "white": (206, 206, 200),
    "orange": (190, 92, 30),
    "yellow": (210, 172, 60),
}
# A car's size in metres: its body LENGTH by WIDTH from CLEARANCE to BELT above the road, and a
# cabin CABIN_LENGTH by CABIN_WIDTH up to ROOF, set CABIN_BACK metres back from the middle.
LENGTH = 4.4
WIDTH = 1.75
CLEARANCE = 0.3
BELT = 0.9
CABIN_LENGTH = 2.3
CABIN_WIDTH = 1.5
CABIN_BACK = 0.2
ROOF = 1.42
WHEEL = 0.6
TYRE: RGB = (30, 30, 32)
GLASS: RGB = (62, 72, 86)
# The way the light comes from, on the plane, and how much brighter a face turned to it is.
LIGHT = (-0.8, -0.6)
LIGHT_GAIN = 0.2


def car_name(colour: str, side: int, facing: int) -> str:
    """The sprite of a car of `colour` parked along `side` of a cell, facing one way along it or
    the other."""
    return f"car_{colour}_{side % 3}_{facing}"


def car_heading(side: int, facing: int) -> tuple[float, float]:
    """The way a car along `side` of a cell faces, on the plane: along the edge, `facing` one way
    or the other."""
    turn = math.radians(60 * side)
    way = 1 if facing == 0 else -1
    return -math.sin(turn) * way, math.cos(turn) * way


def at(x: float, y: float, z: float) -> Point:
    """A point `x`, `y` metres across and down the plane and `z` metres up, in painter units."""
    return x * METRE, (y * TILT - z) * METRE


def box(
    p: Painter,
    front: tuple[float, float],
    centre: float,
    size: tuple[float, float],
    heights: tuple[float, float],
    sides: RGB,
    top: RGB,
    aside: float = 0.0,
) -> None:
    """A box `size` metres long and wide, `centre` metres ahead of the middle of what it is part
    of and `aside` metres to its left, from `heights` metres up, its faces turned to the viewer
    in `sides` lit by the light, its top in `top`."""
    fx, fy = front
    sx, sy = -fy, fx
    half_long, half_wide = size[0] / 2, size[1] / 2
    corners = [
        (fx * (centre + a) + sx * (aside + b), fy * (centre + a) + sy * (aside + b))
        for a, b in (
            (half_long, half_wide),
            (half_long, -half_wide),
            (-half_long, -half_wide),
            (-half_long, half_wide),
        )
    ]
    low, high = heights
    faces = []
    for n in range(4):
        (ax, ay), (bx, by) = corners[n], corners[(n + 1) % 4]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        out_x, out_y = mx - fx * centre - sx * aside, my - fy * centre - sy * aside
        if out_y <= 0:
            continue
        reach = math.hypot(out_x, out_y)
        light = 1 + LIGHT_GAIN * (out_x * LIGHT[0] + out_y * LIGHT[1]) / reach
        faces.append(
            (
                my,
                [at(ax, ay, low), at(bx, by, low), at(bx, by, high), at(ax, ay, high)],
                shade(sides, 0.82 * light),
            )
        )
    for _, face, colour in sorted(faces, key=lambda face: face[0]):
        p.polygon(face, colour)
    p.polygon([at(x, y, high) for x, y in corners], top)


def car(colour: str, side: int, facing: int) -> Sprite:
    """A car of `colour` parked along `side` of a cell, facing one way or the other."""
    body = CAR_COLOURS[colour]
    front = car_heading(side, facing)
    reach = LENGTH * METRE
    p = Painter(reach * 2 + 4, reach + ROOF * METRE + 4, (reach + 2, reach / 2 + ROOF * METRE + 2))
    for along in (LENGTH * 0.3, -LENGTH * 0.3):
        box(p, front, along, (WHEEL, WIDTH * 0.96), (0.0, WHEEL), TYRE, TYRE)
    box(p, front, 0.0, (LENGTH, WIDTH), (CLEARANCE, BELT), body, shade(body, 1.08))
    box(
        p,
        front,
        -CABIN_BACK,
        (CABIN_LENGTH, CABIN_WIDTH),
        (BELT, ROOF),
        GLASS,
        shade(body, 1.14),
    )
    return p.sprite()


PARKED_CARS = {
    car_name(colour, side, facing): partial(car, colour, side, facing)
    for colour in CAR_COLOURS
    for side in CAR_SIDES
    for facing in CAR_FACINGS
}

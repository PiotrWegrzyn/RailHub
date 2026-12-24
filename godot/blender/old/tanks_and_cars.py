"""The works of tanks and of motor cars: camouflage that stays on its walls, shops that show only through their doors, tracks
round a field of grass, and the glazing bars and wires their drawings laid straight on the picture."""

import itertools

import old_art as o
from old import works_kit as kit

from railroads.ui.pixel.art import cars, tank_works

M = kit.M
LAMP = (255, 226, 150)
WORN = (60, 58, 56)
"""The paint of the bands tyres wear, which the old drawings laid on thinly."""


@o.catches(tank_works._tank_merge)
def _tank_merge(p, layer, clip=None, alpha=1.0) -> None:
    kit.merged(layer, clip, False)


@o.catches(cars._car_merge)
def _car_merge(p, layer, clip=None, alpha=1.0) -> None:
    kit.merged(layer, clip, clip is not None and len(clip) == 4)
    for op in o.OPS[layer.since :] if alpha < 1 else ():
        if kit.near(op.get("rgb", (0, 0, 0)), WORN):
            op["rgb"] = [a + (b - a) * 0.12 for a, b in zip(cars.CAR_TRACK, WORN, strict=True)]
        elif max(op.get("rgb", (99,))) < 30:
            op["rgb"] = [52, 47, 45]


def _hair(p, points, colour) -> None:
    """A line as thin as could be drawn."""
    for a, b in itertools.pairwise(points):
        o.note("bar", a=o.place(*a)[0], b=o.place(*b)[0], wide=0.045, rgb=o.rgb(colour))


for thin in (tank_works._tank_hair, cars._car_hair):
    o.catches(thin)(_hair)
for shade in (tank_works._tank_ribs, tank_works._tank_exhaust, cars._car_courses):
    o.catches(shade)(o._nothing)


FLAT = tank_works._tank_flat


@o.catches(tank_works._tank_flat)
def _flat(p, points, colour, z=0.0) -> None:
    """Water in a trench shows, as the ground over it cannot be opened."""
    FLAT(p, points, colour, max(z, 0.0))


@o.catches(tank_works._tank_unlay)
def _unlay(p, points, soft=0.5) -> None:
    kit.lift_ground([kit.spot(*tank_works._tank_at(u, v)) for u, v in points])


@o.catches(cars._car_lay)
def _lay(p, outline, holes, surface, kerb=True, seed=0) -> None:
    rim, gap = ([kit.spot(*cars._car_at(u, v)) for u, v in line] for line in (outline, *holes))
    for half in kit.round_hole(rim, gap):
        o.note("ground", at=half, surface=surface, kerb=True)


@o.catches(tank_works._tank_interior)
def _interior(p, face, door, depth_way, line) -> None:
    """The dim shop behind an open door: its floor and walls, two rows of lamps and the next tank on the line."""
    s0, s1, tall = door.at - door.wide / 2, door.at + door.wide / 2, door.tall
    dark, deep = tank_works.TANK_INTERIOR, 11.0
    with o._seen_through(p, [face(s0, 0, 0), face(s1, 0, 0), face(s1, tall, 0), face(s0, tall, 0)]):
        for far, corners in (
            (
                1.0,
                [(s0 - 9, 0, -deep), (s1 + 9, 0, -deep), (s1 + 9, 14, -deep), (s0 - 9, 14, -deep)],
            ),
            (1.6, [(s0 - 9, 0, 0), (s1 + 9, 0, 0), (s1 + 9, 0, -deep), (s0 - 9, 0, -deep)]),
        ):
            p.polygon([face(*q) for q in corners], tuple(int(c * far) for c in dark))
        for k in range(1, 4):
            y = -2.6 * k
            stripe = [(s0, 0.03, y), (s1, 0.03, y), (s1, 0.03, y - 0.14), (s0, 0.03, y - 0.14)]
            p.polygon([face(*q) for q in stripe], tank_works.TANK_HAZARD)
            for side in (-1.6, 1.6):
                lamp = kit.spot(*face(door.at + side, tall - 0.6, -2.8 * k))
                kit.made(kit.glow(kit.box(lamp - 0.2, lamp + 0.2, LAMP), LAMP))
        if line is not None:
            line(p)


@o.mends("tank_factory", "big_tank_factory", "mega_tank_factory")
def _tanks(name: str, parts: list) -> list:
    t = tank_works
    camouflage = (
        t.TANK_CAMO,
        t.TANK_KHAKI,
        t.TANK_BROWN,
        t.TANK_BLACK,
        (92, 98, 70),
        (96, 102, 72),
    )
    big = [part for part in parts if part.at[:, 2].max() > 3.2]
    kit.clad(big, "ribbed", *camouflage)
    kit.clad(big, "seams", *camouflage, upright=False)
    return kit.slim(parts)


@o.mends("car_factory", "big_car_factory", "mega_car_factory")
def _cars(name: str, parts: list) -> list:
    kit.clad(parts, "brick", cars.CAR_BRICK, cars.CAR_BLUE_BRICK)
    kit.clad(parts, "slates", cars.CAR_SLATE, upright=False, least=3)
    return kit.slim(kit.glow(parts, cars.CAR_LAMP))

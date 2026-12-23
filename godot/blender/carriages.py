"""What waits in the forecourts of the trial's town stations: a four-wheeled cab behind one horse, in metres, driving along x."""

import math

from building_kit import GLASS, IRON, WHITE, Paint
from station_kit import HARNESS, LAMPGLASS, Station
from train_people import SILK_HAT, Look, person

BLACK = Paint((44, 42, 46), "matte")
CUSHION = Paint((96, 52, 34), "matte")
LIVERY = Paint((40, 48, 84), "matte")


def growler(
    b: Station,
    body: Paint,
    coat: Paint,
    mane: Paint,
    wheels: Paint,
    luggage: Paint | None = None,
    livery: Paint = LIVERY,
) -> None:
    """A closed cab for four with its driver on the box, its fore axle at x = 0, after the London growlers."""
    tub = [(-2.2, 1.22), (-2.12, 0.8), (-1.86, 0.6), (-0.96, 0.56), (-0.7, 0.76), (-0.6, 1.22)]
    with b.slight():
        b.sheet("side", tub, (-0.6, 0.6), body)
        b.box((-2.2, -0.6), (-0.6, 0.6), (1.22, 2.1), BLACK, 0.02, BLACK.shaded(1.5))
        b.box((-2.22, -0.58), (-0.615, 0.615), (1.2, 1.25), body.shaded(1.35))
        b.box(
            (-2.28, -0.5), (-0.67, 0.67), (2.1, 2.18), BLACK.shaded(1.15), 0.03, BLACK.shaded(1.7)
        )
        for side in (-1, 1):
            for a, c in ((-2.08, -1.6), (-1.46, -0.76)):
                y = side * 0.604
                b.face(
                    [(a, y, 1.34), (c, y, 1.34), (c, y, 1.98), (a, y, 1.98)], GLASS, (0, side, 0)
                )
                corner = [(a, y * 1.003, 1.98), (a, y * 1.003, 1.6), (a + 0.3, y * 1.003, 1.98)]
                b.face(corner, GLASS.shaded(1.8), (0, side, 0))
            with b.fine():
                for x in (-1.52, -0.7):
                    b.box(
                        (x - 0.008, x + 0.008),
                        (side * 0.6 - 0.008, side * 0.6 + 0.008),
                        (0.66, 2.06),
                        body.shaded(0.4),
                    )
                b.box(
                    (-1.42, -1.3),
                    (side * 0.6 - 0.02, side * 0.6 + 0.02),
                    (1.1, 1.13),
                    Paint((214, 176, 84), "matte"),
                )
        b.face(
            [
                (-2.204, -0.36, 1.5),
                (-2.204, 0.36, 1.5),
                (-2.204, 0.36, 1.92),
                (-2.204, -0.36, 1.92),
            ],
            GLASS,
            (-1, 0, 0),
        )
        b.box((-0.6, -0.02), (-0.44, 0.44), (0.8, 1.34), body.shaded(0.8), 0.02, body.shaded(1.3))
        b.box((-0.56, -0.04), (-0.42, 0.42), (1.34, 1.45), CUSHION, 0.03)
        b.bar([(-0.02, 0, 0.86), (0.3, 0, 0.92), (0.48, 0, 1.2)], 0.86, 0.035, BLACK.shaded(1.2))
        for x, r in ((-1.75, 0.54), (0.0, 0.42)):
            b.tube((x, -0.78, r), (x, 0.78, r), 0.032, IRON, 7)
            b.box((x - 0.2, x + 0.2), (-0.5, 0.5), (r + 0.04, 0.68), BLACK)
            for y in (-0.76, 0.76):
                with b.moved(x, y, 0, 180 if y > 0 else 0):
                    b.spoked_wheel(r, 10 if x else 8, wheels, 0.055, 0.085, sides=14)
                turns = [math.radians(d) for d in range(35, 151, 23)]
                guard = [
                    (x + (r + 0.07) * math.cos(t), y, r + (r + 0.07) * math.sin(t)) for t in turns
                ]
                b.bar(guard, 0.16, 0.018, BLACK.shaded(1.2), up=(0, 0, 1))
        for y in (-0.4, 0.4):
            shaft = [
                (0.2, y * 1.05, 0.66),
                (1.2, y * 1.05, 0.84),
                (2.6, y * 0.94, 1.12),
                (2.95, y * 0.9, 1.14),
            ]
            b.pipe(shaft, 0.034, body.shaded(0.8), 7, 0)
        for y in (-0.7, 0.7):
            b.box((-0.56, -0.42), (y - 0.07, y + 0.07), (1.5, 1.72), BLACK.shaded(1.3))
            b.box((-0.55, -0.43), (y - 0.075, y + 0.075), (1.54, 1.67), LAMPGLASS)
            b.box((-0.53, -0.45), (y - 0.04, y + 0.04), (1.72, 1.8), BLACK.shaded(1.3))
        rail = [(-2.2, -0.6, 2.32), (-0.58, -0.6, 2.32), (-0.58, 0.6, 2.32), (-2.2, 0.6, 2.32)]
        b.pipe(rail, 0.016, IRON, 5, 0, closed=True)
        with b.fine():
            for x, y, _ in (*rail, (-1.4, -0.6, 0), (-1.4, 0.6, 0)):
                b.tube((x, y, 2.17), (x, y, 2.32), 0.012, IRON, 5)
    if luggage:
        with b.moved(-1.62, 0.0, 2.18, 90):
            b.trunk((1.05, 0.54, 0.5), luggage)
        with b.moved(-0.95, 0.05, 2.18, 84):
            b.trunk((0.84, 0.44, 0.4), luggage.towards(Paint((196, 146, 84), "matte"), 0.75))
    with b.moved(2.1, 0, 0):
        b.horse(coat, mane, WHITE.shaded(0.86))
    with b.about(-0.3, 0.0, 1.46):
        look = Look(livery, "top", hair=Paint((86, 58, 38), "matte"), beard=True)
        person(b, look, False, ((0.36, -0.12, 0.2), (0.36, 0.12, 0.2)), 0, 4)
        for side in (-1, 1):
            knee = [(0.02, side * 0.09, 0.05), (0.42, side * 0.11, 0.06), (0.5, side * 0.11, -0.36)]
            b.pipe(knee, 0.07, look.legs, 7, 0.05)
            b.box(
                (0.44, 0.66), (side * 0.11 - 0.045, side * 0.11 + 0.045), (-0.44, -0.35), SILK_HAT
            )
    with b.fine():
        for side in (-1, 1):
            rein = [
                (0.11, side * 0.12, 1.7),
                (1.8, side * 0.17, 1.74),
                (2.9, side * 0.17, 1.82),
                (3.47, side * 0.078, 1.64),
            ]
            b.pipe(rein, 0.014, HARNESS, 5, 0)

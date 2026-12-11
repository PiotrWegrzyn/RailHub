"""Motor cars carried on wagons (railroads.ui.pixel.wagons), as they were built when the wagon
was: from 1901 upright ones with brass radiators, yellow wheels and black hoods.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

from dataclasses import replace

from railroads.ui.pixel.models import RGB, Model, Vec3, shade
from railroads.ui.pixel.wagon_bodies import BRASS
from railroads.ui.pixel.wagon_shapes import add, block, circle, on_end, on_side, rolled

TYRE: RGB = (48, 46, 48)
PANE: RGB = (150, 182, 204)
VINTAGE: tuple[RGB, ...] = (
    (198, 54, 48),
    (64, 104, 176),
    (238, 208, 138),
    (66, 128, 84),
    (146, 70, 110),
)


def grown(m: Model, start: int, at: tuple[float, float], size: float) -> None:
    """Makes what was built since `start` `size` times as big, standing where it stands: `at` its
    middle along the wagon and the floor under it."""
    u, z = at
    m.faces[start:] = [
        replace(
            face,
            corners=[
                (u + (a - u) * size, b * size, z + (c - z) * size) for a, b, c in face.corners
            ],
        )
        for face in m.faces[start:]
    ]


def road_wheel(
    m: Model, u: float, v: float, z: float, r: float, hub: RGB, out: float, share: float = 0.62
) -> None:
    """A motor car's wheel: a black tyre and its `hub` in another colour, on the side that shows."""
    ring, _ = circle(10)
    rolled(m, (u, v, z), ((r, -0.0026), (r, 0.0026)), (TYRE,), sides=10)
    for part, lift, tint in (
        (1.0, 0.0026, TYRE),
        (share, 0.003, hub),
        (0.2, 0.0034, shade(hub, 0.6)),
    ):
        face: list[Vec3] = [
            (u + r * part * c, v + out * lift, z + r * part * s) for c, s in ring[:-1]
        ]
        add(m, face, tint, (0, out, 0))


def vintage(m: Model, u: float, z: float, ahead: float, color: RGB) -> None:
    """A motor car of about 1915 standing on `z` with its middle at `u` and its front the way
    `ahead` says: a high closed body behind a narrow bonnet and a brass radiator, black wings
    over yellow wheels."""

    def span(a: float, b: float) -> tuple[float, float]:
        low, high = sorted((u + ahead * a, u + ahead * b))
        return low, high

    black, wide = (62, 58, 62), 0.027
    block(m, span(-0.06, 0.062), (-0.02, 0.02), (z + 0.0105, z + 0.0165), black)
    for a in (0.0475, -0.044):
        for side in (1.0, -1.0):
            road_wheel(m, u + ahead * a, side * 0.0295, z + 0.0146, 0.0146, (246, 206, 96), side)
    block(m, span(-0.061, 0.018), (-wide, wide), (z + 0.0165, z + 0.0375), color, shade(color, 1.1))
    block(
        m,
        span(0.018, 0.0585),
        (-0.0165, 0.0165),
        (z + 0.0165, z + 0.0355),
        shade(color, 1.06),
        shade(color, 1.24),
    )
    block(
        m, span(0.0585, 0.0625), (-0.0155, 0.0155), (z + 0.0135, z + 0.038), BRASS, (250, 214, 120)
    )
    block(m, span(-0.0585, 0.016), (-0.0245, 0.0245), (z + 0.0375, z + 0.0565), color)
    for side in (1.0, -1.0):
        near = side * (wide + 0.0003)
        on_side(m, span(-0.061, 0.018), (z + 0.0362, z + 0.0378), near, side, shade(color, 1.5))
        on_side(m, span(-0.0205, -0.0185), (z + 0.0175, z + 0.0365), near, side, shade(color, 0.6))
        for a, b in ((-0.0535, -0.0235), (-0.0165, 0.0115)):
            on_side(m, span(a, b), (z + 0.041, z + 0.0535), side * 0.0249, side, PANE)
        for k in range(3):
            c = 0.027 + 0.0098 * k
            on_side(
                m,
                span(c, c + 0.0005),
                (z + 0.0215, z + 0.031),
                side * 0.0168,
                side,
                shade(color, 0.62),
            )
        for a, b in ((0.029, 0.0655), (-0.064, -0.0265)):
            low, high = sorted((side * 0.0205, side * 0.034))
            block(m, span(a, b), (low, high), (z + 0.0282, z + 0.0312), black, (104, 98, 104))
        low, high = sorted((side * 0.0205, side * 0.0325))
        block(
            m, span(-0.0265, 0.029), (low, high), (z + 0.0105, z + 0.0132), black, (124, 116, 112)
        )
        lamp = sorted((side * 0.0155, side * 0.024))
        block(
            m,
            span(0.0605, 0.066),
            (lamp[0], lamp[1]),
            (z + 0.0265, z + 0.0355),
            BRASS,
            (250, 214, 120),
        )
    for end, out in ((0.0163, ahead), (-0.0588, -ahead)):
        on_end(m, u + ahead * end, (-0.0205, 0.0205), (z + 0.0405, z + 0.0535), out, PANE)
    block(
        m, span(-0.0625, 0.0225), (-0.0275, 0.0275), (z + 0.0565, z + 0.061), black, (112, 106, 112)
    )

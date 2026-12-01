"""The filling station of a town, built like a model on a layout and measured in metres by the
house (parts.METRE): `u` along its lit walls, `v` back along the shaded ones.

A roadside filling station of the 1920s and 30s on a concrete forecourt: a small white kiosk with
a shop window and a glazed door under a flat roof edged in red, and beside it a flat canopy on
four slim white posts over an island of two tall pumps, one red and one yellow, each crowned by a
white glass globe, a car drawn up behind them with the hose in its tank; a sign on a tall pole
with a red disc beside the canopy, oil drums and a stack of tyres by the kiosk."""

import math

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    Facet,
    _air_block,
    _air_cast,
    _air_prism,
    _air_show,
    _air_thrown,
)
from railroads.ui.pixel.art.homes import Face, _pane
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

FILL_RENDER: RGB = (236, 232, 222)
FILL_RED: RGB = (178, 40, 36)
FILL_YELLOW: RGB = (224, 180, 50)
FILL_GLASS: RGB = (66, 82, 98)
FILL_PLINTH: RGB = (150, 148, 142)
FILL_ROOF: RGB = (176, 176, 172)
FILL_KERB: RGB = (196, 194, 186)
FILL_TYRE: RGB = (34, 34, 36)
FILL_CAR: RGB = (86, 120, 88)
FILL_BLUE: RGB = (52, 82, 130)
FILL_HOSE: RGB = (28, 28, 30)

# The kiosk on (u0, u1, v0, v1), its walls KIOSK_HIGH high; the canopy over the pumps on its own
# ground, CANOPY_LOW up to CANOPY_HIGH.
KIOSK = (16.4, 21.4, 23.4, 27.4)
KIOSK_HIGH = 3.6
CANOPY = (21.2, 27.8, 18.4, 23.0)
CANOPY_LOW, CANOPY_HIGH = 4.4, 4.9
# Where each pump stands on the island, and its colour.
PUMPS = ((23.2, 20.4, FILL_RED), (25.8, 20.4, FILL_YELLOW))
FORECOURT = [
    (16.6, 19.6),
    (19.4, 16.8),
    (26.8, 16.8),
    (28.8, 19.0),
    (28.6, 24.4),
    (25.6, 28.2),
    (18.0, 28.4),
    (16.0, 24.6),
]


def _at(u: float, v: float, z: float = 0.0) -> tuple[float, float]:
    return AIR_SITE.at(u, v, z)


def _kiosk(p: Painter) -> None:
    """The kiosk: white walls on a grey plinth, a glazed door and a shop window in its front, a
    small window in its side, and a flat roof with a red edge."""
    u0, u1, v0, v1 = KIOSK
    _air_show(p, _air_block(u0, u1, v0, v1, 0, KIOSK_HIGH, FILL_RENDER))
    _air_show(p, _air_block(u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, 0, 0.35, FILL_PLINTH))
    front, side = Face(AIR_SITE, u0, v0, True), Face(AIR_SITE, u1, v0, False)
    _pane(p, front, 0.5, 1.5, 0.35, 2.4, FILL_RED)
    _pane(p, front, 0.62, 1.38, 0.45, 2.3, FILL_GLASS)
    _pane(p, front, 1.9, u1 - u0 - 0.4, 0.75, 2.45, shade(FILL_RENDER, 0.8))
    _pane(p, front, 2.0, u1 - u0 - 0.5, 0.85, 2.35, FILL_GLASS)
    _pane(p, side, 1.2, 2.2, 1.0, 2.3, FILL_GLASS)
    _air_show(
        p,
        _air_block(
            u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, KIOSK_HIGH, KIOSK_HIGH + 0.15, FILL_ROOF
        ),
    )
    _air_show(
        p,
        _air_block(
            u0 - 0.2, u1 + 0.2, v0 - 0.2, v0 - 0.05, KIOSK_HIGH - 0.25, KIOSK_HIGH + 0.4, FILL_RED
        ),
    )
    _air_show(
        p,
        _air_block(
            u1 + 0.05, u1 + 0.2, v0 - 0.2, v1 + 0.2, KIOSK_HIGH - 0.25, KIOSK_HIGH + 0.4, FILL_RED
        ),
    )
    for s in (0.7, 1.4, 2.1, 2.8, 3.5):
        x, y = Face(AIR_SITE, u0 - 0.2, v0 - 0.21, True).at(s, KIOSK_HIGH + 0.08)
        p.rect(x - 0.22 * M, y - 0.08 * M, x + 0.22 * M, y + 0.08 * M, FILL_RENDER)


def _pump(p: Painter, u: float, v: float, colour: RGB) -> None:
    """A tall pump on the island: a coloured column with a white dial, a glass head and a white
    globe on top."""
    _air_show(p, _air_block(u - 0.3, u + 0.3, v - 0.25, v + 0.25, 0.15, 2.2, colour, 0.2))
    _pane(p, Face(AIR_SITE, u - 0.3, v - 0.25, True), 0.1, 0.5, 1.4, 1.85, (244, 242, 236))
    _air_show(p, _air_prism(u, v, 2.2, 2.75, 0.2, 0.2, 10, FILL_GLASS, 0.6))
    _air_show(p, _air_prism(u, v, 2.75, 2.87, 0.24, 0.24, 10, colour))
    _air_show(p, _air_prism(u, v, 2.87, 3.08, 0.22, 0.32, 12, (246, 244, 238), 0.5))
    _air_show(p, _air_prism(u, v, 3.08, 3.36, 0.32, 0.14, 12, (246, 244, 238), 0.5))


def _car(p: Painter, u: float, v: float) -> None:
    """A saloon drawn up along u at (u, v), its nose towards the higher u."""
    for du in (-1.35, 1.35):
        for dv in (-0.82, 0.82):
            _air_show(p, _air_prism(u + du, v + dv, 0, 0.6, 0.3, 0.3, 10, FILL_TYRE))
    _air_show(p, _air_block(u - 2.2, u + 2.2, v - 0.87, v + 0.87, 0.3, 0.9, FILL_CAR, 0.3))
    _air_show(p, _air_block(u - 1.35, u + 0.95, v - 0.75, v + 0.75, 0.9, 1.4, FILL_GLASS, 0.6))
    _air_show(p, _air_block(u - 1.4, u + 1.0, v - 0.78, v + 0.78, 1.4, 1.46, FILL_CAR, 0.3))


def _sign(p: Painter, u: float, v: float) -> None:
    """A sign on a pole 5.5 m high by the road: a red disc ringed in white, facing the road."""
    _air_show(p, _air_prism(u, v, 0, 5.5, 0.1, 0.08, 8, (60, 60, 62)))
    for r, colour in ((0.9, FILL_RENDER), (0.72, FILL_RED), (0.34, FILL_RENDER)):
        ring = tuple(
            (u + r * math.cos(t), v - 0.12, 5.0 + r * math.sin(t))
            for t in (2 * math.pi * k / 18 for k in range(18))
        )
        _air_show(p, [Facet(ring, colour)])


def filling_station() -> Sprite:
    """A roadside filling station: a white kiosk edged in red, a canopy on slim posts over two
    tall pumps with white globes, a car at the pumps, a sign on a pole, oil drums and tyres."""
    p = Painter(40, 40, (20, 27))
    grounds.lay_ground(p, AIR_SITE, FORECOURT, "concrete", kerb=True, seed=12)
    cu0, cu1, cv0, cv1 = CANOPY
    ku0, ku1, kv0, kv1 = KIOSK
    _air_cast(
        p,
        [_at(u, v) for u, v in FORECOURT],
        [
            _air_thrown(
                [(u, v, z) for u in (ku0, ku1) for v in (kv0, kv1) for z in (0, KIOSK_HIGH)]
            ),
            _air_thrown(
                [
                    (u, v, z)
                    for u in (cu0, cu1)
                    for v in (cv0, cv1)
                    for z in (CANOPY_LOW, CANOPY_HIGH)
                ]
            ),
        ],
        0.3,
    )
    for du, dv, colour in ((0.0, 0.0, FILL_RED), (0.0, 0.7, FILL_BLUE), (0.6, 0.35, FILL_RED)):
        drum = _air_prism(ku0 - 0.6 + du, kv1 - 0.8 - dv, 0, 0.9, 0.3, 0.3, 12, colour, 0.3)
        _air_show(p, drum)
    for k in range(4):
        _air_show(
            p, _air_prism(ku0 - 0.7, kv0 + 0.7, 0.22 * k, 0.22 * k + 0.2, 0.36, 0.36, 12, FILL_TYRE)
        )
    _kiosk(p)
    posts = [
        (cu0 + 0.3, cv1 - 0.3),
        (cu1 - 0.3, cv1 - 0.3),
        (cu0 + 0.3, cv0 + 0.3),
        (cu1 - 0.3, cv0 + 0.3),
    ]
    for u, v in posts[:2]:
        _air_show(p, _air_prism(u, v, 0, CANOPY_LOW, 0.1, 0.1, 8, FILL_RENDER))
    _car(p, 24.6, 22.0)
    hose = _at(PUMPS[0][0] + 0.3, PUMPS[0][1] + 0.1, 1.6)
    _bar(p, hose, _at(23.6, 21.2, 0.85), 0.07 * M, FILL_HOSE)
    _air_show(p, _air_block(22.4, 26.6, 20.0, 20.8, 0, 0.15, FILL_KERB))
    for u, v, colour in PUMPS:
        _pump(p, u, v, colour)
    for u, v in posts[2:]:
        _air_show(p, _air_prism(u, v, 0, CANOPY_LOW, 0.1, 0.1, 8, FILL_RENDER))
    _air_show(p, _air_block(cu0, cu1, cv0, cv1, CANOPY_LOW, CANOPY_HIGH, FILL_RENDER, 0.2))
    _air_show(
        p,
        _air_block(
            cu0 - 0.05,
            cu1 + 0.05,
            cv0 - 0.05,
            cv0 + 0.1,
            CANOPY_LOW - 0.05,
            CANOPY_HIGH + 0.05,
            FILL_RED,
        ),
    )
    _air_show(
        p,
        _air_block(
            cu1 - 0.1,
            cu1 + 0.05,
            cv0 - 0.05,
            cv1 + 0.05,
            CANOPY_LOW - 0.05,
            CANOPY_HIGH + 0.05,
            FILL_RED,
        ),
    )
    _sign(p, 28.8, 22.2)
    return p.sprite()

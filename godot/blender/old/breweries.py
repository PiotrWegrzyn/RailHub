"""The breweries: their copper kettles seen through clear panes, casks of dark oak, and round things in as few faces as they need."""

from __future__ import annotations

import math

import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import (
    brew_hall,
    brew_parts,
    brew_yard,
    breweries,
    hop_farm,
    oil_parts,
)
from railroads.ui.pixel.art.lit_scene import Paint
from railroads.ui.pixel.art.street_parts import loft

STREAKS = ((0.12, 0.09), (0.25, 0.03), (0.62, 0.05))
"""Where along the foot of a window the sky begins to lie across its panes, and how wide, both as shares of it."""
OAK = 0.6
"""How dark the oak of the casks is beside its bare paint, for the joints between their staves."""

_outline, _burnished, _glazing = brew_parts.kettle_outline, brew_parts.burnished, brew_hall._glazing
_worn_ground = o.CAUGHT[oil_parts.worn_ground]


@kit.instead(brew_hall._glazing)
def _clear_window(s, long: float, z, panes) -> None:
    """The bars of a great window without its panes, which would hide the kettle behind them, and a few streaks of the sky."""
    s.clear, clear = s.unseen, s.clear
    _glazing(s, long, z, panes)
    del s.clear
    (low, high), lean = z, 0.35 * long
    with clear():
        for at, wide in STREAKS:
            a, b = at * long, (at + wide) * long
            s.face(
                [(a, 0.02, low), (b, 0.02, low), (b + lean, 0.02, high), (a + lean, 0.02, high)],
                brew_hall.CLEAR_GLASS,
                (0, 1, 0),
            )


@kit.instead(brew_parts.kettle_outline)
def _kettle_outline(radius: float, steps: int = 40) -> list:
    return _outline(radius, min(steps, 15))


@kit.instead(brew_parts.burnished)
def _round_copper(s, profile, sides: int, tone: float = 1.0) -> None:
    _burnished(s, profile, {72: 28, 20: 10}.get(sides, sides), tone)


@kit.instead(brew_parts._hoops)
def _hoops(s, radius: float, foot: float) -> None:
    rim = foot + brew_parts.RIM * radius
    s.lathe(
        [(rim - 0.07, 1.015 * radius), (rim + 0.07, 1.01 * radius)], brew_parts.BRONZE, sides=28
    )
    sheets = round(math.tau * radius / 1.5)
    with s.thin():
        for k in range(sheets):
            with s.placed(turn=360 * (k + 0.35) / sheets):
                s.box(
                    (radius, radius + 0.03),
                    (-0.04, 0.04),
                    (foot + 0.05, rim - 0.05),
                    brew_parts.BRONZE,
                )


@kit.instead(brew_yard.cask)
def _cask(s, at, radius: float, long: float, staves: Paint, turn: float = 90.0) -> None:
    """A cask on its side: bellied staves, a pale head at either end and, close up, two iron hoops."""
    iron = Paint((62, 54, 50))
    turns = [2 * math.pi * (k + 0.5) / 8 for k in range(8)]

    def ring(share: float, r: float) -> list:
        return [(long * share, radius * r * math.cos(a), radius * r * math.sin(a)) for a in turns]

    with s.placed(*at, turn):
        head = staves.toned(1.1)
        stops = ((-0.5, 0.82), (-0.2, 0.99), (0.2, 0.99), (0.5, 0.82))
        loft(
            s,
            [ring(*stop) for stop in stops],
            lambda i, j, n: staves.toned(0.93 + 0.05 * (j % 3)),
            (head, head),
        )
        with s.thin():
            for share, r in ((-0.31, 0.95), (0.31, 0.95)):
                loft(s, [ring(share - 0.035, r), ring(share + 0.035, r)], iron)


def _leaf(s, u: float, v: float, z: float, radius: float, paint: Paint, sides: int = 6) -> None:
    """A leaf or a cone of the hops, in the fewest faces that look round."""
    belly = ((-0.35, 0.94), (0.5, 0.87)) if radius > 0.24 else ((0.1, 1.0),)
    profile = [
        (z - radius, 0.0),
        *((z + radius * h, radius * r) for h, r in belly),
        (z + radius, 0.0),
    ]
    s.lathe(profile, paint, at=(u, v), sides=5)


def _bine(wall, way: list, seed: int) -> None:
    ball, hop_farm.ball = hop_farm.ball, _leaf
    try:
        hop_farm.bine(wall, way, seed)
    finally:
        hop_farm.ball = ball


brew_yard.ball, breweries.bine = _leaf, _bine


@kit.instead(oil_parts.worn_ground)
def _cold_ground(layers, room, seed: int = 5):
    """The yard without the light of the fires on it, which is no ground of its own."""
    return _worn_ground([w for w in layers if w.paint != brew_parts.GLOWING_SETTS], room, seed)


@o.mends("brewery", "big_brewery", "mega_brewery")
def _dark_oak(name: str, parts: list[o.Part]) -> list[o.Part]:
    for part in parts:
        if part.finish == "boards" and part.rgb[0] > 1.5 * part.rgb[2]:
            part.rgb = kit.shade(part.rgb, OAK)
    return parts

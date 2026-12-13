"""Coal mines, each a lit model in metres (railroads.ui.pixel.art.lit_scene) after a real colliery,
on half a hex: one of the Durham coalfield of 1855 (durham_pit), one of Upper Silesia
(silesian_pit), one with a breaker of the anthracite fields of Pennsylvania (breaker_pit) and one
with a plastered winding tower, of Lower Silesia (malakoff_pit). All four are told by two red
winding wheels, coal in wagons and a coal stock."""

import math
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from types import ModuleType

import numpy as np

from railroads.ui.pixel.art import breaker_pit, durham_pit, malakoff_pit, silesian_pit
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS
from railroads.ui.pixel.art.lit_farmsteads import _over
from railroads.ui.pixel.art.lit_scene import Flat, Floats, Part, Scene, drawn, lit
from railroads.ui.pixel.art.mirror_works import (
    LYING_ROOM,
    SLANT,
    STANDING_ROOM,
    heading,
    kept_in,
)
from railroads.ui.pixel.art.oil_parts import Plume, Worn, haze, worn_ground
from railroads.ui.pixel.art.painter import Sprite, ground_turn


def half_room(room: Flat, fade: float = 2.4) -> Callable[[Floats, Floats], Floats]:
    """How solid a mine's ground may be at spots round its middle: all of it on its half of the hex
    (mirror_works.kept_in), fading to nothing over the last `fade` metres."""

    def solid(u: Floats, v: Floats) -> Floats:
        across = np.abs(v)
        aside = (np.float32(room[1]) - np.float32(SLANT) * across - np.abs(u)) * np.float32(
            math.cos(math.pi / 6)
        )
        return np.clip(np.minimum(np.float32(room[0]) - across, aside) / np.float32(fade), 0, 1)

    return solid


# The collieries, each a module that builds one round the middle of its half of the hex (`build`),
# says what ground its work wears bare (`ground`) and what smoke hangs over it (`plumes`), lying or
# standing beside track, and how far all of that is moved to lie inside that half (`MOVED`).
COLLIERIES = (durham_pit, silesian_pit, breaker_pit, malakoff_pit)


def colliery(pit: ModuleType, standing: bool) -> Scene:
    """The model of a colliery, set down on its half of the hex."""
    s = Scene()
    with s.placed(*pit.MOVED[standing]):
        pit.build(s, standing)
    return s


def _worn(pit: ModuleType, standing: bool) -> list[Worn]:
    du, dv = pit.MOVED[standing]
    return [
        replace(
            layer,
            along=tuple(
                (u0 + du, v0 + dv, u1 + du, v1 + dv, reach) for u0, v0, u1, v1, reach in layer.along
            ),
        )
        for layer in pit.ground(standing)
    ]


def _plumes(pit: ModuleType, standing: bool) -> list[Plume]:
    du, dv = pit.MOVED[standing]
    return [
        replace(plume, at=(plume.at[0] + du, plume.at[1] + dv, plume.at[2]))
        for plume in pit.plumes(standing)
    ]


def _mine(pit: ModuleType) -> Sprite:
    """A mine's picture: its model lit, with its shadow kept on its half of the hex, over the ground
    worn round it and under its smoke and steam."""
    standing = ground_turn() == LAYOUT_TURNS["standing"]
    room = STANDING_ROOM if standing else LYING_ROOM
    model = kept_in(drawn(lit(colliery(pit, standing), heading()), Part.WHOLE), room)
    ground = worn_ground(_worn(pit, standing), half_room(room))
    return _over([ground, model, haze(_plumes(pit, standing))])


# The looks a coal mine may have, by their sprites.
COAL_MINES: dict[str, Callable[[], Sprite]] = {
    f"mine_{look}": partial(_mine, pit) for look, pit in enumerate(COLLIERIES)
}

"""The people at work and at rest in the gardens of villages and towns as lit models in metres
(railroads.ui.pixel.art.figures): digging, hoeing, planting, hanging out the washing, chopping
wood, feeding the hens and sitting in the sun.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
from dataclasses import replace

from railroads.ui.pixel.art.figures import (
    Man,
    Woman,
    basket,
    bent,
    child,
    kneeling,
    man,
    woman,
)
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import hen
from railroads.ui.pixel.art.street_parts import egg, limb

ASH = Paint((196, 158, 108))
STEEL = Paint((150, 154, 160))
SHIRTS: tuple[RGB, ...] = ((232, 226, 210), (150, 176, 204), (196, 116, 92), (214, 198, 150))

GARDENERS = (
    Man(
        (110, 84, 60),
        (96, 88, 78),
        hat="straw",
        hat_colour=(222, 196, 132),
        waistcoat=(110, 84, 60),
        sleeves=(234, 228, 212),
    ),
    Man(
        (72, 92, 116),
        (112, 96, 74),
        hat="cap",
        hat_colour=(96, 84, 72),
        sleeves=(206, 196, 176),
        beard=True,
        hair="grey",
        waistcoat=(72, 92, 116),
    ),
    Man(
        (146, 62, 52),
        (84, 84, 92),
        hat="straw",
        hat_colour=(206, 178, 116),
        waistcoat=(146, 62, 52),
        sleeves=(238, 232, 218),
        hair="red",
    ),
)
COTTAGERS = (
    Woman((104, 122, 158), "plain", hat="scarf", hat_colour=(236, 230, 214), apron=(238, 232, 218)),
    Woman(
        (158, 88, 76),
        "plain",
        hat="bonnet",
        hat_colour=(232, 222, 196),
        apron=(226, 216, 190),
        hair="fair",
    ),
    Woman(
        (112, 138, 98),
        "plain",
        hat="scarf",
        hat_colour=(196, 72, 60),
        apron=(234, 228, 214),
        hair="black",
    ),
    Woman((150, 122, 160), "plain", hat="straw", hat_colour=(224, 198, 134), apron=(240, 234, 222)),
)


def _between(a: Vec, b: Vec, share: float) -> Vec:
    u, v, z = (p + (q - p) * share for p, q in zip(a, b, strict=True))
    return u, v, z


def digging(s: Scene, look: int = 0) -> None:
    """A man digging, his spade in the ground before him."""
    who = replace(
        GARDENERS[look % 3], right=(0.36, -0.08, -0.36), left=(0.50, -0.14, -0.62), stride=0.16
    )
    hands = bent(s, who, 26)
    grip, low = hands["right"], hands["left"]
    with s.thin():
        way = [q - p for p, q in zip(grip, low, strict=True)]
        size = math.sqrt(sum(x * x for x in way))
        step = [x / size for x in way]
        foot = (low[0] + step[0] * 0.42, low[1] + step[1] * 0.2, 0.18)
        s.bar(grip, foot, 0.035, ASH)
        s.bar((grip[0], grip[1] - 0.09, grip[2]), (grip[0], grip[1] + 0.09, grip[2]), 0.035, ASH)
        s.box(
            (foot[0] - 0.02, foot[0] + 0.02), (foot[1] - 0.1, foot[1] + 0.1), (-0.02, 0.24), STEEL
        )
        egg(
            s, (foot[0] + 0.25, foot[1] + 0.05, 0.04), (0.22, 0.26, 0.11), Paint((98, 74, 54)), 8, 4
        )


def hoeing(s: Scene, look: int = 0) -> None:
    """A woman drawing a hoe through the soil."""
    who = replace(COTTAGERS[look % 4], right=(0.30, -0.05, -0.30), left=(0.46, -0.12, -0.44))
    hands = bent(s, who, 14)
    near, far = hands["right"], hands["left"]
    with s.thin():
        tip = (1.28, far[1] * 0.4, 0.05)
        back = _between(tip, near, 1.18)
        s.bar(back, tip, 0.032, ASH)
        s.box((tip[0] - 0.03, tip[0] + 0.02), (tip[1] - 0.11, tip[1] + 0.11), (0.0, 0.13), STEEL)


def planting(s: Scene, look: int = 0) -> None:
    """A woman on her knees setting out plants from a basket."""
    who = replace(
        COTTAGERS[(look + 1) % 4], right=(0.38, -0.02, -0.42), left=(0.34, 0.0, -0.46), apron=None
    )
    kneeling(s, who, 38)
    with s.placed(0.35, -0.55, 0.3):
        basket(s, (0, 0, 0), ((142, 180, 92), (120, 160, 80), (156, 190, 100)), 1.15)
    for k in range(3):
        with s.thin():
            egg(s, (0.75, -0.3 + 0.3 * k, 0.07), (0.07, 0.07, 0.08), Paint((132, 172, 84)), 7, 4)


def watering(s: Scene, look: int = 0) -> None:
    """Someone watering, the can tipped before them."""
    from railroads.ui.pixel.art.garden_things import watering_can

    if look % 2:
        who = replace(COTTAGERS[look % 4], right=(0.36, 0.02, -0.34), left=(0.02, 0.07, -0.40))
        hands = woman(s, who)
    else:
        who = replace(GARDENERS[look // 2 % 3], right=(0.36, 0.02, -0.34), left=(0.02, 0.07, -0.40))
        hands = man(s, who)
    u, v, z = hands["right"]
    with s.placed(u + 0.06, v, z - 0.36, lean=-28), s.thin():
        watering_can(s)
    with s.thin():
        for k in range(5):
            side = 0.035 * (k - 2)
            s.bar(
                (u + 0.62, v + side, z - 0.2),
                (u + 0.86, v + side * 2.2, 0.06),
                0.014,
                Paint((196, 220, 232)),
            )


def chopping(s: Scene, look: int = 0) -> None:
    """A man bringing an axe down over his head."""
    who = replace(
        GARDENERS[(look + 1) % 3],
        right=(0.22, -0.12, 0.34),
        left=(0.24, -0.18, 0.30),
        stride=0.22,
    )
    hands = man(s, who)
    with s.thin():
        u, v, z = hands["right"]
        s.bar((u + 0.04, v - 0.02, z - 0.06), (u - 0.36, v, z + 0.44), 0.035, ASH)
        s.bar((u - 0.30, v, z + 0.50), (u - 0.44, v, z + 0.34), 0.05, STEEL, 0.16)


def hanging_out(s: Scene, look: int = 0) -> None:
    """A woman pegging a sheet to a line over her head."""
    who = replace(COTTAGERS[(look + 2) % 4], right=(0.28, -0.04, 0.30), left=(0.28, -0.04, 0.26))
    hands = woman(s, who)
    from railroads.ui.pixel.art.garden_things import wash_basket

    with s.placed(0.1, 0.72):
        wash_basket(s)
    with s.thin():
        u, v, z = hands["right"]
        s.bar((u, v, z + 0.02), (u, -v, z + 0.02), 0.03, Paint((240, 236, 226)))


def feeding_hens(s: Scene, look: int = 0) -> None:
    """A woman scattering corn from her apron for the hens round her."""
    who = replace(COTTAGERS[(look + 3) % 4], right=(0.40, 0.10, -0.26), left=(0.20, -0.10, -0.34))
    woman(s, who)
    brown, white, black = (172, 96, 52), (240, 234, 220), (62, 56, 60)
    for k, (u, v, turn) in enumerate(
        ((0.9, 0.2, 170), (1.15, -0.35, 130), (0.7, 0.75, 215), (0.55, -0.7, 70), (1.35, 0.5, 190))
    ):
        with s.placed(u, v, 0, turn):
            hen(s, (brown, white, brown, black, white)[(k + look) % 5], k % 3 != 1, k == 4)


def picking(s: Scene, look: int = 0) -> None:
    """Someone reaching up into a tree for fruit, a basket on the other arm."""
    who = replace(COTTAGERS[look % 4], right=(0.16, 0.02, 0.44), left=(0.24, 0.02, -0.28))
    hands = woman(s, who)
    basket(s, hands["left"], ((204, 48, 40), (214, 70, 48), (196, 40, 40), (226, 160, 60)))


def with_a_rake(s: Scene, look: int = 0) -> None:
    """A man raking hay together."""
    who = replace(GARDENERS[(look + 2) % 3], right=(0.36, -0.06, -0.24), left=(0.5, -0.1, -0.4))
    hands = bent(s, who, 10)
    with s.thin():
        tip = (1.55, -0.02, 0.06)
        s.bar(_between(tip, hands["right"], 1.2), tip, 0.032, ASH)
        s.bar((tip[0], tip[1] - 0.36, 0.07), (tip[0], tip[1] + 0.36, 0.07), 0.045, ASH)
        for k in range(8):
            v = tip[1] - 0.33 + 0.094 * k
            s.bar((tip[0], v, 0.07), (tip[0] + 0.02, v, -0.02), 0.02, ASH)


def on_a_swing(s: Scene, look: int = 0) -> None:
    """A child sitting on a swing, holding on to its ropes."""
    if look % 2:
        boy = Man(
            (86, 108, 140),
            (110, 98, 84),
            hat="cap",
            hat_colour=(90, 84, 92),
            seated=True,
            right=(0.10, 0.12, 0.10),
            left=(0.10, 0.12, 0.10),
            hair="fair",
            sleeves=(236, 230, 216),
        )
        child(s, lambda one: man(one, boy))
        return
    girl = Woman(
        (226, 178, 186),
        "full",
        hair="fair",
        locks="plaits",
        seated=True,
        stockings=(240, 236, 226),
        right=(0.10, 0.12, 0.10),
        left=(0.10, 0.12, 0.10),
    )
    child(s, lambda one: woman(one, girl))


def pipe(s: Scene, at: Vec) -> None:
    """A pipe in someone's mouth."""
    u, v, z = at
    with s.thin():
        limb(s, ((u, v, z), (u + 0.12, v + 0.01, z - 0.05)), (0.01, 0.01), Paint((60, 44, 36)), 5)
        s.lathe(
            [(z - 0.06, 0.02), (z + 0.0, 0.026)], Paint((92, 58, 40)), None, (u + 0.13, v + 0.01), 6
        )


def broken(points: list[Vec]) -> list[tuple[Vec, Vec]]:
    return list(itertools.pairwise(points))

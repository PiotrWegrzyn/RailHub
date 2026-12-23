"""Benches in gardens, parks and squares and who sits on them, as lit models in metres
(railroads.ui.pixel.art.lit_scene), in the clothes of their years.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import math
from dataclasses import replace
from functools import partial

from railroads.ui.pixel.art.figures import (
    CLASPED,
    DENIM,
    HANGING,
    STRAW,
    Man,
    Woman,
    cane,
    child,
    man,
    parasol,
    phone,
    woman,
)
from railroads.ui.pixel.art.garden_folk import pipe
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff
from railroads.ui.pixel.art.street_parts import egg

SEAT = 0.45
IRON = Paint((50, 54, 52))
GREEN = Paint((74, 108, 78), Stuff.TIMBER)
OAK = Paint((150, 122, 88), Stuff.TIMBER)
ON_LAP = (0.26, -0.10, -0.32)


def slatted(s: Scene, long: float = 1.8, paint: Paint = GREEN, back: bool = True) -> None:
    """A bench of slats on cast-iron ends."""
    with s.thin():
        for u in (-0.16, 0.0, 0.16):
            s.box((u - 0.06, u + 0.06), (-long / 2, long / 2), (SEAT - 0.05, SEAT), paint)
        if back:
            for z in (0.62, 0.8):
                s.box((-0.3, -0.25), (-long / 2, long / 2), (z, z + 0.12), paint)
        for v in (-long / 2 + 0.16, long / 2 - 0.16):
            s.bar((0.2, v, 0.0), (0.2, v, SEAT - 0.04), 0.05, IRON)
            s.bar(
                (-0.2, v, 0.0),
                (-0.28 if back else -0.2, v, 0.94 if back else SEAT - 0.04),
                0.05,
                IRON,
            )


OLD_MAN = Man(
    (86, 80, 84),
    (72, 66, 62),
    hat="cap",
    hat_colour=(76, 70, 68),
    hair="grey",
    beard=True,
    seated=True,
    right=(0.40, 0.04, -0.46),
    left=ON_LAP,
    waistcoat=(120, 96, 72),
)
OLD_WOMAN = Woman(
    (84, 82, 108),
    "plain",
    hat="bonnet",
    hat_colour=(232, 226, 210),
    hair="grey",
    seated=True,
    shawl=(140, 96, 84),
    right=(0.26, -0.08, -0.26),
    left=(0.26, -0.08, -0.26),
)
GENTLEMAN = Man(
    (66, 72, 92),
    (118, 112, 104),
    hat="top",
    hat_colour=(44, 42, 48),
    seated=True,
    right=ON_LAP,
    left=(0.30, 0.06, -0.40),
    waistcoat=(202, 186, 148),
)
READER = replace(
    GENTLEMAN,
    coat=(112, 84, 62),
    hat="bowler",
    hat_colour=(70, 54, 46),
    right=(0.34, -0.06, -0.16),
    left=(0.34, -0.06, -0.16),
)
LADY = Woman(
    (196, 118, 138),
    "crinoline",
    hat="bonnet",
    hat_colour=(238, 226, 204),
    ribbon=(186, 70, 96),
    seated=True,
    right=CLASPED,
    left=ON_LAP,
)
NURSE = Woman(
    (72, 88, 120),
    "plain",
    hat="bonnet",
    hat_colour=(240, 238, 230),
    apron=None,
    seated=True,
    right=ON_LAP,
    left=(0.22, 0.14, -0.30),
)


READING = {"right": (0.34, -0.06, -0.16), "left": (0.34, -0.06, -0.16)}
# Who sits about in later years: a man and a woman together, a man who reads and a woman by
# herself.
SITTERS: dict[str, tuple[Man, Woman, Man, Woman]] = {
    "1930": (
        Man(
            (222, 208, 178),
            (222, 210, 184),
            "boater",
            STRAW,
            waistcoat=(240, 236, 226),
            seated=True,
            right=ON_LAP,
            left=(0.30, 0.06, -0.40),
        ),
        Woman(
            (196, 74, 66),
            "straight",
            hat="cloche",
            hat_colour=(118, 42, 42),
            ribbon=(240, 222, 190),
            hair="black",
            locks="bob",
            stockings=(228, 198, 168),
            seated=True,
            right=CLASPED,
            left=ON_LAP,
        ),
        Man((86, 96, 122), (84, 92, 114), "fedora", (112, 112, 118), seated=True, **READING),
        Woman(
            (92, 138, 142),
            "flared",
            hat="beret",
            hat_colour=(226, 214, 186),
            hair="fair",
            locks="bob",
            stockings=(206, 170, 138),
            seated=True,
            right=ON_LAP,
            left=CLASPED,
        ),
    ),
    "1970": (
        Man(
            (176, 96, 62),
            (92, 100, 124),
            hair="brown",
            seated=True,
            right=ON_LAP,
            left=(0.30, 0.06, -0.40),
        ),
        Woman(
            (240, 188, 74),
            "mini",
            hair="fair",
            locks="long",
            seated=True,
            right=CLASPED,
            left=ON_LAP,
        ),
        Man((96, 116, 100), (88, 82, 78), hair="grey", seated=True, **READING),
        Woman(
            DENIM,
            "slacks",
            hair="black",
            locks="big",
            bodice=(214, 92, 110),
            seated=True,
            right=ON_LAP,
            left=CLASPED,
        ),
    ),
    "today": (
        Man(
            (206, 100, 64),
            (62, 64, 72),
            hood=(186, 86, 54),
            hair="black",
            shoes=(240, 238, 234),
            seated=True,
            right=ON_LAP,
            left=(0.30, 0.06, -0.40),
        ),
        Woman(
            (54, 56, 66),
            "slacks",
            hair="fair",
            locks="tail",
            bodice=(132, 176, 186),
            shoes=(242, 240, 236),
            seated=True,
            right=CLASPED,
            left=ON_LAP,
        ),
        Man((76, 104, 152), (70, 94, 138), hair="brown", skin=1, seated=True, **READING),
        Woman(
            (228, 120, 110),
            "flared",
            hair="brown",
            locks="long",
            bodice=DENIM,
            shoes=(242, 240, 236),
            seated=True,
            right=(0.34, -0.06, -0.16),
            left=ON_LAP,
        ),
    ),
}


def newspaper(s: Scene) -> None:
    """A newspaper held open before someone sitting."""
    page = Paint((238, 234, 222))
    for side in (-1, 1):
        corners = [
            (0.40, 0.0, 0.28),
            (0.34, side * 0.26, 0.28),
            (0.34, side * 0.26, 0.66),
            (0.40, 0.0, 0.66),
        ]
        s.face(corners, page.toned(1.0 if side < 0 else 0.92), (1, 0, 0))
        s.face(corners, page.toned(0.9), (-1, 0, 0))


def on_a_bench(s: Scene, look: int = 0) -> None:
    """A bench of the 1850s to 70s: with an old couple, a gentleman and a lady, a nursemaid with
    her charge, a man at his newspaper, or empty."""
    kind = look % 5
    slatted(s, paint=GREEN if kind % 2 else OAK)
    if kind == 0:
        with s.placed(0.0, -0.42, SEAT):
            hands = man(s, OLD_MAN)
            pipe(s, (0.11, 0.02, 1.565 - 0.86))
            u, v, z = hands["right"]
            cane(s, (u, v, z))
        with s.placed(0.0, 0.42, SEAT):
            woman(s, OLD_WOMAN)
    elif kind == 1:
        with s.placed(0.0, -0.48, SEAT):
            man(s, GENTLEMAN)
        with s.placed(0.0, 0.38, SEAT):
            hands = woman(s, LADY)
            with s.placed(0.0, 0.0, -0.74):
                u, v, z = hands["right"]
                parasol(s, (u, v, z + 0.74), (240, 226, 206), (206, 120, 140), 0.46)
    elif kind == 2:
        with s.placed(0.0, 0.36, SEAT):
            woman(s, NURSE)
        with s.placed(0.02, -0.34, SEAT - 0.05):
            girl = Woman(
                (232, 190, 112),
                "full",
                hair="fair",
                locks="plaits",
                seated=True,
                stockings=(240, 236, 226),
                right=HANGING,
                left=HANGING,
            )
            child(s, lambda one: woman(one, girl), 0.62)
    elif kind == 3:
        with s.placed(0.0, 0.1, SEAT):
            man(s, READER)
            newspaper(s)


def _of(years: str, s: Scene, look: int = 0) -> None:
    """A bench of later years: with a couple, a man reading, a woman by herself or two women."""
    his, hers, reader, other = SITTERS[years]
    kind = look % 4
    slatted(s, paint=OAK if kind % 2 else GREEN)
    if kind == 0:
        with s.placed(0.0, -0.40, SEAT):
            man(s, his)
        with s.placed(0.0, 0.34, SEAT):
            woman(s, hers)
    elif kind == 1:
        with s.placed(0.0, 0.2, SEAT):
            hands = man(s, reader)
            if years == "today":
                with s.placed(0.0, 0.0, -0.86):
                    phone(s, hands["right"])
            else:
                newspaper(s)
    elif kind == 2:
        with s.placed(0.0, -0.3, SEAT):
            woman(s, other)
    else:
        for v, who in ((-0.44, other), (0.36, hers)):
            with s.placed(0.0, v, SEAT):
                woman(s, who)


bench_of_1930 = partial(_of, "1930")
bench_of_1970 = partial(_of, "1970")
bench_of_today = partial(_of, "today")


def bench(s: Scene, look: int = 0) -> None:
    """A bench with nobody on it."""
    slatted(s, paint=GREEN if look % 2 else OAK)


def village_bench(s: Scene, look: int = 0) -> None:
    """A plank on two stumps before a garden, with an old man and his pipe, an old woman, or
    nobody."""
    kind = look % 3
    s.box((-0.18, 0.18), (-0.95, 0.95), (SEAT - 0.07, SEAT), OAK)
    for v in (-0.65, 0.65):
        s.lathe([(0.0, 0.16), (SEAT - 0.07, 0.15)], Paint((112, 86, 62)), at=(0.0, v), sides=9)
    if kind == 0:
        with s.placed(0.0, 0.28, SEAT):
            man(s, OLD_MAN)
            pipe(s, (0.11, 0.02, 1.565 - 0.86))
    elif kind == 1:
        with s.placed(0.0, -0.36, SEAT):
            woman(s, OLD_WOMAN)
            with s.thin():
                egg(s, (0.30, 0.0, 0.02), (0.1, 0.1, 0.09), Paint((204, 80, 66)), 8, 5)
                s.bar((0.28, -0.16, 0.20), (0.34, 0.06, 0.26), 0.014, Paint((214, 214, 210)))
                s.bar((0.28, 0.16, 0.20), (0.34, -0.06, 0.26), 0.014, Paint((214, 214, 210)))


def round_bench(s: Scene, look: int = 0) -> None:
    """A white bench right round the foot of a tree, its front half, with someone on it."""
    inner, outer = 0.62, 1.08
    white = Paint((232, 228, 216), Stuff.TIMBER)
    with s.thin():
        for k in range(6):
            a, b = math.tau * k / 6, math.tau * (k + 1) / 6
            spots = [
                (r * math.cos(t), r * math.sin(t))
                for r, t in ((inner, a), (outer, a), (outer, b), (inner, b))
            ]
            s.face([(u, v, SEAT) for u, v in spots], white, (0, 0, 1))
            edge = [
                (*spots[1], SEAT - 0.08),
                (*spots[2], SEAT - 0.08),
                (*spots[2], SEAT),
                (*spots[1], SEAT),
            ]
            s.face(edge, white.toned(0.86), (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
            back = [
                (*spots[0], SEAT + 0.12),
                (*spots[3], SEAT + 0.12),
                (*spots[3], SEAT + 0.5),
                (*spots[0], SEAT + 0.5),
            ]
            s.face(back, white, (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
            for r in (inner, outer - 0.06):
                s.bar(
                    (r * math.cos(a), r * math.sin(a), 0),
                    (r * math.cos(a), r * math.sin(a), SEAT - 0.04),
                    0.06,
                    white.toned(0.9),
                )
    if look % 2 == 0:
        with s.placed(0.86, 0.1, SEAT):
            woman(s, replace(LADY, dress=(126, 146, 188)))
    else:
        with s.placed(0.80, 0.36, SEAT, 24):
            man(s, replace(OLD_MAN, coat=(98, 82, 66)))

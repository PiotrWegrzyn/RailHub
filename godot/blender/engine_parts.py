"""Whole assemblies for the engines of the Godot trial: the motion of a steam engine set out from where its cranks stand, its
smokebox door, what stands on its backhead, brakes and springs, and for electrics bogies, pantographs, insulators,
grilles, windows and what hangs on their ends.

`train_kit.py` has the shapes and `train_parts.py` the small fittings; these are made of both. Each takes the sizes and the
paints of the engine it stands on. What is drawn "on the left" is meant for `side` or `Train.both_sides`.
"""

import math
from collections.abc import Sequence
from itertools import pairwise

from mathutils import Vector
from train_kit import (
    BRASS,
    COPPER,
    IRON,
    STEEL,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    curved,
    rect,
    rounded,
)
from train_parts import cock, cup, dial, glass, heads, nut, side, valve

ROD = Paint((170, 170, 168))
"""Bright steel out of the oil rag."""
MILLED = Paint((126, 126, 126))
FORGED = Paint((86, 84, 84), "iron")
DARK = Paint((26, 25, 26), "matte")
SOOT = Paint((18, 17, 17), "matte")
TREAD = Paint((150, 146, 142), "iron")
RUBBER = Paint((30, 30, 31), "matte")
WINDOW = Paint((74, 86, 94), "window")
PANE = Paint((40, 50, 58), "glass")
FIRE = Paint((222, 120, 48))
LEVER = Paint((190, 192, 194), "metal")
WHITE_LAMP = Paint((250, 240, 208), "glass")
RED_LAMP = Paint((206, 34, 26), "glass")
PLATE = Paint((44, 46, 50))
BACK = Paint((40, 42, 46))
BENCH = Paint((96, 66, 44))
CARBON = Paint((54, 52, 52), "matte")


def meet(a: Vector, p: float, b: Vector, q: float, up: float) -> Vector:
    """Where two rods meet, one so long from `a` and one so long from `b`: the higher place or the lower."""
    way = b - a
    d = min(way.length, (p + q) * 0.999)
    way = way.normalized()
    along = (p * p - q * q + d * d) / (2 * d)
    high = math.sqrt(max(0.0, p * p - along * along))
    off = Vector((-way.y, way.x)) * high
    return max((a + way * along + off, a + way * along - off), key=lambda s: s.y * up)


def rod(
    t: Train,
    a: Sequence[float],
    b: Sequence[float],
    y: float,
    thick: float,
    high: tuple[float, float],
    eyes: tuple[float, float],
    paint: Paint = ROD,
    fluted: bool = True,
    oiled: bool = True,
    slight: bool = False,
    ground: Paint = IRON,
) -> None:
    """A rod on the left side between two pins (x, z), so high at each end, with a round eye at both. A slight one is left
    out from afar, where it would only glitter, and a stouter one looks duller there."""
    one, two = Vector(a), Vector(b)
    lean = math.degrees(math.atan2(two.y - one.y, two.x - one.x))
    long = (two - one).length
    ha, hb = high
    body = [(0.0, -ha / 2), (long, -hb / 2), (long, hb / 2), (0.0, ha / 2)]
    with t.moved(one.x, 0.0, one.y, -lean, "Y"):
        with t.fine() if slight else t.faint(ground, 0.45):
            t.sheet("side", body, (y + 0.006, y + thick - 0.006), paint, bevel=0.005)
            for u, r in ((0.0, eyes[0]), (long, eyes[1])):
                line = [(0.0, 0.0), (0.0, r), (thick - 0.004, r), (thick, r - 0.004), (thick, 0.0)]
                t.turned((u, y, 0), (u, 9, 0), line, paint, 22, caps=False)
        with t.fine():
            if fluted:
                u0, u1 = eyes[0] + 0.03, long - eyes[1] - 0.03
                slot = [(u0, -ha * 0.28), (u1, -hb * 0.28), (u1, hb * 0.28), (u0, ha * 0.28)]
                t.face([(u, y + thick - 0.005, v) for u, v in slot], MILLED, (0, 1, 0))
            for u, r in ((0.0, eyes[0]), (long, eyes[1])):
                line = [(0.0, r * 0.62), (0.01, r * 0.62), (0.013, r * 0.5), (0.013, 0.0)]
                t.turned((u, y + thick, 0), (u, 9, 0), line, paint.shaded(0.85), 16, caps=False)
                nut(t, (u, y + thick + 0.013, 0), (0, 1, 0), paint, min(0.026, r * 0.3))
    if oiled and not slight:
        for p, r in ((one, eyes[0]), (two, eyes[1])):
            cup(t, (p.x, y + thick / 2, p.y + r - 0.004), 0.8, BRASS)


def pin_of(x: float, r: float, throw: float, angle: float) -> Vector:
    """Where the crank pin of a wheel of radius r stands, (x, z), its crank so many degrees up from straight ahead."""
    a = math.radians(angle)
    return Vector((x + throw * math.cos(a), r + throw * math.sin(a)))


class Motion:
    """The outside motion of a steam engine: where its pins, crossheads and valve rods are with the cranks at an angle.

    `axles` are the coupled wheels' places along, `driven` the one the connecting rods turn, `cylinder` where its back and
    front ends are, how far out, how high and how big round, `long` the connecting rod's length and `left` how far the left
    side's crank stands from the right's.
    """

    def __init__(
        self,
        axles: Sequence[float],
        r: float,
        throw: float,
        angle: float,
        driven: float,
        cylinder: tuple[float, float, float, float, float],
        long: float,
        left: float = 90.0,
        out: float = 0.86,
        lean: float = 0.0,
        paint: Paint = ROD,
        ground: Paint = IRON,
    ) -> None:
        self.axles, self.r, self.throw = sorted(axles), r, throw
        self.angle, self.left, self.driven = angle, left, driven
        self.cylinder, self.long, self.out = cylinder, long, out
        self.lean = math.tan(math.radians(lean))
        self.paint, self.ground = paint, ground

    def turn(self, s: int) -> float:
        return self.angle + (self.left if s > 0 else 0.0)

    def line(self, x: float) -> float:
        """How high the cylinder's middle line is so far along: a leaning one points at the driven axle."""
        back, _, _, z, _ = self.cylinder
        return z + (x - back) * self.lean

    def head(self, s: int) -> Vector:
        """Where the crosshead's pin is on a side."""
        pin = pin_of(self.driven, self.r, self.throw, self.turn(s))
        way = 1.0 if self.cylinder[0] > self.driven else -1.0
        x = pin.x + way * self.long
        for _ in range(4):
            z = self.line(x)
            x = pin.x + way * math.sqrt(max(0.01, self.long**2 - (pin.y - z) ** 2))
        return Vector((x, self.line(x)))

    def coupling(
        self,
        t: Train,
        thick: float = 0.055,
        high: float = 0.12,
        eye: float = 0.13,
        fluted: bool = True,
        y: float | None = None,
        whole: bool = False,
        plain: Sequence[float] = (),
    ) -> None:
        """The coupling rods along both sides, one from axle to axle, or one along all of them if it is `whole`. The eyes
        of the `plain` axles are smaller."""
        y = self.out if y is None else y
        for s in (-1, 1):
            pins = [pin_of(x, self.r, self.throw, self.turn(s)) for x in self.axles]
            with side(t, s):
                legs = [(pins[0], pins[-1])] if whole else list(pairwise(pins))
                for a, b in legs:
                    rod(
                        t, a, b, y, thick, (high, high), (eye, eye), self.paint, fluted,
                        True, False, self.ground,
                    )  # fmt: skip

    def connecting(
        self,
        t: Train,
        y: float,
        thick: float = 0.065,
        high: tuple[float, float] = (0.15, 0.1),
        eyes: tuple[float, float] = (0.17, 0.1),
        fluted: bool = True,
        strap: bool = False,
    ) -> None:
        """The connecting rods from the driven pins to the crossheads. A `strap` closes the big end, as the older ones had,
        tightened by a cotter."""
        for s in (-1, 1):
            pin, head = pin_of(self.driven, self.r, self.throw, self.turn(s)), self.head(s)
            with side(t, s):
                rod(
                    t, pin, head, y, thick, high, eyes, self.paint, fluted, True, False, self.ground
                )
                lean = math.degrees(math.atan2(head.y - pin.y, head.x - pin.x))
                if strap:
                    with t.moved(pin.x, 0.0, pin.y, -lean, "Y"):
                        e = eyes[0]
                        shape = rounded(
                            [(-e, -e), (1.7 * e, -e), (1.7 * e, e), (-e, e)],
                            [0.4 * e, 0.01, 0.01, 0.4 * e],
                            4,
                        )
                        with t.faint(self.ground, 0.4):
                            t.sheet(
                                "side",
                                shape,
                                (y - 0.006, y + thick + 0.004),
                                self.paint,
                                bevel=0.006,
                            )
                        with t.fine():
                            for u in (1.05 * e, 1.3 * e):
                                t.box(
                                    (u, u + 0.018),
                                    (y + 0.014, y + thick - 0.014),
                                    (-1.35 * e, 1.3 * e),
                                    MILLED,
                                    0.003,
                                )

    def crossheads(
        self,
        t: Train,
        y: float,
        bars: tuple[float, float],
        gap: float = 0.16,
        wide: float = 0.1,
        deep: float = 0.05,
        single: bool = False,
        plate: Paint | None = None,
        carried: float | None = None,
    ) -> None:
        """The slide bars from one place along to another, over and under the piston rod or, if `single`, over it alone, and
        the crosshead between them with its pin; `y` is the bars' middle. `carried` says where the motion plate stands
        that holds their far ends, painted `plate`."""
        back, _, _, _, _ = self.cylinder
        x0, x1 = bars
        for s in (-1, 1):
            head = self.head(s)
            with side(t, s):
                rises = (gap,) if single else (gap, -gap)
                for up in rises:
                    line = [(x0, y, self.line(x0) + up), (x1, y, self.line(x1) + up)]
                    with t.faint(self.ground, 0.4):
                        t.bar(line, wide, deep, self.paint)
                    with t.fine():
                        for x in (x0 + 0.03, x1 - 0.03):
                            for q in (-1, 1):
                                at = (x, y + q * wide * 0.28, self.line(x) + up + deep / 2)
                                nut(t, at, (0, 0, 1), FORGED, 0.013)
                reach = gap - deep / 2 - 0.004
                with t.faint(self.ground, 0.35):
                    body = [(-0.13, -0.05), (0.13, -0.06), (0.13, 0.06), (-0.13, 0.05)]
                    if single:
                        body = [(-0.1, -0.09), (0.1, -0.09), (0.19, reach), (-0.19, reach)]
                    else:
                        body = [
                            (-0.19, -reach),
                            (0.19, -reach),
                            (0.12, 0.0),
                            (0.19, reach),
                            (-0.19, reach),
                            (-0.12, 0.0),
                        ]
                    shape = [(head.x + u, head.y + v) for u, v in body]
                    t.sheet("side", shape, (y - 0.045, y + 0.045), self.paint, bevel=0.006)
                with t.fine():
                    if single:
                        t.box(
                            (head.x - 0.19, head.x + 0.19), (y - wide * 0.62, y + wide * 0.62),
                            (head.y + reach - 0.012, head.y + reach + deep + 0.022), self.paint, 0.005,
                        )  # fmt: skip
                    line = [(0.0, 0.0), (0.0, 0.062), (0.1, 0.062), (0.108, 0.05), (0.108, 0.0)]
                    t.turned((head.x, y, head.y), (head.x, 9, head.y), line, MILLED, 18, caps=False)
                    nut(t, (head.x, y + 0.108, head.y), (0, 1, 0), self.paint, 0.024)
                    cup(
                        t,
                        (head.x + 0.03, y + 0.02, head.y + reach + (deep if single else 0) + 0.02),
                        0.7,
                    )
                way = 1.0 if back > head.x else -1.0
                a, b = (head.x + way * 0.1, y, self.line(head.x)), (back, y, self.line(back))
                with t.faint(self.ground, 0.4):
                    t.tube(a, b, 0.038, STEEL, 16)
                if carried is not None and plate:
                    z = self.line(carried)
                    low, high = z - (gap + 0.09), z + gap + 0.2
                    outline = rounded(
                        [(0.5, low), (y + 0.12, low), (y + 0.12, high), (0.5, high)], 0.03, 3
                    )
                    hole = rect(
                        y - 0.075, y + 0.07, z - gap + deep / 2, z + gap - deep / 2, 0.02, 3
                    )
                    t.sheet("front", outline, (carried - 0.014, carried + 0.014), plate, [hole])

    def cylinders(
        self,
        t: Train,
        paint: Paint,
        cover: Paint = STEEL,
        chest: tuple[float, float, float, float] | None = None,
        studs: int = 12,
        web: Paint | None = None,
        frame: float = 0.62,
    ) -> None:
        """The cylinders with their covers and, over each, the round valve chest if `chest` gives how much further back and
        ahead it reaches, how much higher and how big round it is; between them the casting that runs into the frame."""
        x0, x1, y, _, r = self.cylinder
        a, b = min(x0, x1), max(x0, x1)
        for s in (-1, 1):
            with side(t, s):
                tilt = math.degrees(math.atan(self.lean))
                mid = (a + b) / 2
                with t.moved(mid, 0.0, self.line(mid), -tilt, "Y"):
                    t.cylinder((a - mid, b - mid), y, 0.0, r, paint, cover, studs)
                    top = 0.0
                    if chest:
                        back, ahead, up, big = chest
                        t.cylinder(
                            (a - mid - back, b - mid + ahead), y - 0.02, up, big, paint, cover, 8
                        )
                        top = up
                        t.sheet(
                            "side",
                            rect(a - mid + 0.05, b - mid - 0.05, 0.0, up),
                            (y - 0.8 * big, y + 0.75 * big),
                            paint,
                        )
                    t.box(
                        (a - mid + 0.04, b - mid - 0.04),
                        (frame, y),
                        (-0.5 * r, top + 0.45 * r),
                        web or paint,
                    )
                    with t.fine():
                        for u in (a - mid + 0.07, b - mid - 0.07):
                            cock(t, (u, y, -r), (0, 0, -1), 0.8)
                        t.bar(
                            [(a - mid + 0.03, y, -r - 0.085), (b - mid - 0.03, y, -r - 0.085)],
                            0.012,
                            0.016,
                            FORGED,
                        )

    def walschaerts(
        self,
        t: Train,
        y: float,
        link: tuple[float, float],
        valve_z: float,
        arm: float = 0.42,
        tall: float = 0.5,
        phase: float = 90.0,
        drop: float = 0.42,
        reach: float | None = None,
        paint: Paint | None = None,
        shaft: tuple[float, float] | None = None,
        bracket: Paint | None = None,
        in_link: float = 0.4,
    ) -> None:
        """Walschaerts' gear outside the rods, all of it in sight: the return crank on the driven pin, the eccentric rod to the
        foot of the swinging link at `link` (x, z), `tall` from end to end, the radius rod from the link to the combination
        lever and the valve's rod into its chest at `valve_z`. `arm` is how far the return crank's pin stands from the
        axle's middle, by the wheel's throw, and `drop` how far under the crosshead's pin the union link hangs."""
        paint = paint or self.paint
        back = self.cylinder[0]
        way = 1.0 if back > self.driven else -1.0
        for s in (-1, 1):
            turn = self.turn(s)
            pin, head = pin_of(self.driven, self.r, self.throw, turn), self.head(s)
            small = pin_of(self.driven, self.r, arm * self.throw, turn + phase * way)
            mid = Vector(link)
            swing = 0.2 * math.cos(math.radians(turn + phase * way))
            foot = mid + Vector((swing, -math.sqrt(max(0.01, (tall * 0.62) ** 2 - swing**2))))
            with side(t, s):
                lean = math.degrees(math.atan2(small.y - pin.y, small.x - pin.x))
                reach_ = (small - pin).length
                with t.moved(pin.x, 0.0, pin.y, -lean, "Y"), t.fine():
                    web = [*arc(0, 0, 0.085, 90, 270, 8), *arc(reach_, 0, 0.06, -90, 90, 8)]
                    t.sheet("side", web, (y - 0.03, y + 0.02), paint, bevel=0.004)
                rod(
                    t,
                    small,
                    foot,
                    y + 0.028,
                    0.045,
                    (0.075, 0.065),
                    (0.075, 0.055),
                    paint,
                    True,
                    False,
                    True,
                )
                down = (foot - mid).normalized()
                tilt = math.degrees(math.atan2(-down.x, -down.y))
                half = tall / 2
                with t.moved(mid.x, 0.0, mid.y, tilt, "Y"):
                    spots = [half * k / 5 for k in range(-5, 6)]
                    curve = 0.5 / max(0.8, abs(back - mid.x))
                    outer = [(-way * curve * v * v + 0.055, v) for v in spots]
                    inner = [(-way * curve * v * v - 0.055, v) for v in spots[::-1]]
                    slot = [(-way * curve * v * v + 0.02, v) for v in spots[1:-1]]
                    slot += [(-way * curve * v * v - 0.02, v) for v in spots[1:-1][::-1]]
                    with t.faint(self.ground, 0.4):
                        t.sheet(
                            "side",
                            outer + inner,
                            (y - 0.036, y - 0.004),
                            paint,
                            [slot],
                            bevel=0.003,
                        )
                    with t.fine():
                        tail = [
                            (-0.03, -half + 0.03),
                            (0.03, -half + 0.03),
                            (0.026, -tall * 0.62),
                            (-0.026, -tall * 0.62),
                        ]
                        t.sheet("side", tail, (y - 0.03, y + 0.02), paint, bevel=0.003)
                        line = [
                            (0.0, 0.075),
                            (0.02, 0.075),
                            (0.024, 0.05),
                            (0.05, 0.05),
                            (0.052, 0.0),
                        ]
                        t.turned((0, y - 0.004, 0), (0, 9, 0), line, paint, 18, caps=False)
                top = Vector((back - way * 0.42, valve_z))
                block = mid + (mid - foot) * (in_link * half / (tall * 0.62)) * 0.6
                rod(
                    t,
                    block,
                    top + Vector((0, 0.075)),
                    y - 0.07,
                    0.03,
                    (0.055, 0.05),
                    (0.05, 0.045),
                    paint,
                    False,
                    False,
                    True,
                )
                low = Vector((head.x + way * 0.32, head.y - drop))
                rod(
                    t,
                    top + Vector((0, 0.075)),
                    low,
                    y - 0.1,
                    0.028,
                    (0.055, 0.05),
                    (0.045, 0.042),
                    paint,
                    False,
                    False,
                    True,
                )
                rod(
                    t,
                    (head.x, head.y - drop + 0.02),
                    low,
                    y - 0.07,
                    0.026,
                    (0.045, 0.045),
                    (0.04, 0.04),
                    paint,
                    False,
                    False,
                    True,
                )
                with t.fine():
                    t.box(
                        (head.x - 0.035, head.x + 0.035), (y - 0.1, y - 0.072),
                        (head.y - drop - 0.02, head.y), paint, 0.004,
                    )  # fmt: skip
                    t.tube(
                        (top.x, y - 0.11, valve_z),
                        (back + way * 0.05, y - 0.11, valve_z),
                        0.022,
                        STEEL,
                        12,
                    )
                    t.box(
                        (top.x - 0.06, top.x + 0.06), (y - 0.15, y - 0.075),
                        (valve_z - 0.05, valve_z + 0.05), paint, 0.006,
                    )  # fmt: skip
                    if shaft:
                        lift = Vector(shaft)
                        near = block.lerp(top, 0.18)
                        rod(
                            t,
                            lift,
                            near + Vector((0, 0.03)),
                            y - 0.035,
                            0.022,
                            (0.045, 0.04),
                            (0.045, 0.035),
                            paint,
                            False,
                            False,
                            True,
                        )
                if bracket:
                    z0, z1 = mid.y - 0.12, mid.y + half + 0.12
                    shape = [
                        (mid.x - 0.2, z1),
                        (mid.x + 0.2, z1),
                        (mid.x + 0.1, z0),
                        (mid.x - 0.1, z0),
                    ]
                    t.sheet("side", rounded(shape, 0.03, 3), (y - 0.075, y - 0.05), bracket)
                    t.box((mid.x - 0.2, mid.x + 0.2), (0.5, y - 0.05), (z1 - 0.03, z1), bracket)


def brakes(
    t: Train,
    xs: Sequence[float],
    r: float,
    y: float = 0.745,
    way: int = -1,
    hung: float = 0.45,
    paint: Paint = FORGED,
    pull: float = 0.32,
    low: float = 0.0,
) -> None:
    """A cast block against each wheel's tread on the side `way`, hung from the frame `hung` over the axle, with the beams
    across under the engine and the rods that pull them, `pull` high."""
    ends = []
    with t.both_sides():
        for x in xs:
            a0, a1 = (150 + low, 200 + low) if way < 0 else (-20 - low, 30 - low)
            shape = arc(x, r, r + 0.012, a0, a1, 8) + arc(x, r, r + 0.062, a1, a0, 8)
            t.sheet("side", shape, (y - 0.06, y + 0.05), paint)
            mid = math.radians((a0 + a1) / 2)
            at = (x + (r + 0.05) * math.cos(mid), r + (r + 0.05) * math.sin(mid))
            foot = (x + way * (r + 0.075), pull)
            line = [(x + way * (r + 0.05), r + hung), at, foot]
            for a, b in pairwise(line):
                t.bar(
                    [(a[0], y - 0.02, a[1]), (b[0], y - 0.02, b[1])], 0.03, 0.05, paint, (1, 0, 0)
                )
            with t.fine():
                nut(t, (at[0], y + 0.0, at[1]), (0, 1, 0), paint, 0.022)
            ends.append(foot[0])
    for x in ends:
        t.tube((x, -y, pull), (x, y, pull), 0.024, paint, 10)
    if ends:
        for q in (-0.2, 0.2):
            t.bar(
                [(min(ends), q, pull - 0.03), (max(ends) + 0.4, q, pull - 0.03)], 0.02, 0.05, paint
            )


def axlebox(
    t: Train,
    x: float,
    z: float,
    y: tuple[float, float],
    wide: float,
    high: float,
    paint: Paint,
    lid: Paint | None = None,
    round_: bool = False,
    bolts: Paint | None = None,
) -> None:
    """An axle's box on the left side between two places out, with the lid over its oil, or a round cover of rollers."""
    y0, y1 = y
    t.box((x - wide / 2, x + wide / 2), (y0, y1 - 0.02), (z - high / 2, z + high / 2), paint, 0.012)
    lid = lid or paint
    if round_:
        r = 0.46 * min(wide, high)
        line = [
            (0.0, r),
            (0.03, r),
            (0.036, 0.9 * r),
            (0.036, 0.6 * r),
            (0.042, 0.56 * r),
            (0.042, 0.0),
        ]
        t.turned((x, y1 - 0.02, z), (x, 9, z), line, lid, 24, caps=False)
        with t.fine():
            for p in around((x, y1 + 0.016, z), (0, 1, 0), 0.76 * r, 6):
                nut(t, p, (0, 1, 0), bolts or lid, 0.013)
    else:
        shape = rounded(
            [(-0.36 * wide, -0.4 * high), (0.36 * wide, -0.4 * high), (0.36 * wide, 0.3 * high), (-0.36 * wide, 0.3 * high)],
            0.2 * wide, 4,
        )  # fmt: skip
        t.sheet(
            "side", [(x + u, z + v) for u, v in shape], (y1 - 0.02, y1 + 0.012), lid, bevel=0.008
        )
        with t.fine():
            t.tube(
                (x - 0.3 * wide, y1 + 0.004, z + 0.33 * high),
                (x + 0.3 * wide, y1 + 0.004, z + 0.33 * high),
                0.012,
                lid,
                8,
            )
            for u in (-0.28, 0.28):
                nut(t, (x + u * wide, y1 + 0.012, z - 0.3 * high), (0, 1, 0), bolts or lid, 0.012)


def smokebox_door(
    t: Train,
    x: float,
    z: float,
    r: float,
    paint: Paint,
    steel: Paint = STEEL,
    straps: Sequence[float] = (0.45, -0.45),
    dogs: int = 0,
    dart: str = "handles",
    deep: float = 0.09,
    ring: Paint | None = None,
    hinge: int = 1,
    front: float = 0.0,
) -> None:
    """A dished door on a smokebox's front at x, hung by straps on a post to its left (`hinge` 1) and shut by a `dart`: two
    "handles", a handle and a "wheel", or none where `dogs` hold it round its rim. The smokebox's front plate is drawn as far
    out as `front` with its rivets."""
    if front:
        t.turned(
            (x, 0, z),
            (x + 1, 0, z),
            [(-0.02, front), (0.0, front), (0.0, r)],
            paint,
            56,
            caps=False,
        )
        spots = around((x, 0, z), (1, 0, 0), front - 0.035, max(24, round(front * 50)))
        heads(t, spots, (1, 0, 0), paint, 0.013)
    out = lambda q: deep * math.sqrt(max(0.0, 1 - (q / r) ** 2 * 0.94)) + 0.012
    spots = [r * k / 9 for k in range(9, -1, -1)]
    line = [(0.0, r + 0.02), (0.008, r + 0.02), (0.012, r), *[(out(q), q) for q in spots]]
    t.turned((x, 0, z), (x + 1, 0, z), line, paint, 56, caps=False)
    with t.fine():
        rim = [(0.0, r + 0.05), (0.014, r + 0.045), (0.016, r + 0.018), (0.0, r + 0.016)]
        t.turned((x, 0, z), (x + 1, 0, z), rim, ring or paint, 56, closed=True)
        post = r + 0.045
        for v in straps:
            h = v * r
            half = math.sqrt(max(0.0, r * r - h * h))
            across = [post - (post + 0.62 * half) * k / 8 for k in range(9)]
            path = [(x + out(min(r, math.hypot(q, h))) + 0.006, hinge * q, z + h) for q in across]
            t.bar(path, 0.014, 0.06, paint.shaded(1.25), (0, 0, 1))
            t.tube(
                (x + 0.03, hinge * post, z + h - 0.055),
                (x + 0.03, hinge * post, z + h + 0.055),
                0.024,
                paint,
                12,
            )
            for k in (2, 5, 8):
                p = path[k]
                nut(
                    t,
                    (p[0] + 0.007, p[1] - hinge * 0.03 * (k == 8) * -1, p[2]),
                    (1, 0, 0),
                    paint,
                    0.013,
                )
        if straps:
            low, high = min(straps) * r - 0.09, max(straps) * r + 0.09
            t.tube(
                (x + 0.03, hinge * post, z + low),
                (x + 0.03, hinge * post, z + high),
                0.014,
                steel,
                10,
            )
        for p in around((x + 0.012, 0, z), (1, 0, 0), r + 0.004, dogs, 0.5) if dogs else ():
            way = (Vector((x + 0.012, 0, z)) - p).normalized()
            t.bar([p - way * 0.035, p + way * 0.05], 0.045, 0.026, paint.shaded(1.15), (1, 0, 0))
            nut(t, p + Vector((0.014, 0, 0)), (1, 0, 0), steel, 0.018)
        tip = x + deep + 0.012
        if dart != "none":
            boss = [
                (0.0, 0.06),
                (0.02, 0.06),
                (0.026, 0.04),
                (0.075, 0.034),
                (0.08, 0.02),
                (0.12, 0.02),
                (0.12, 0.0),
            ]
            t.turned((tip, 0, z), (tip + 1, 0, z), boss, steel, 18, caps=False)
            arms = ((0.07, 205.0), (0.1, 265.0)) if dart == "handles" else ((0.1, 250.0),)
            for u, turn in arms:
                a = math.radians(turn)
                far = Vector((tip + u + 0.03, 0.26 * math.cos(a), z + 0.26 * math.sin(a)))
                t.pipe(
                    [
                        (tip + u, 0, z),
                        (tip + u + 0.012, 0.05 * math.cos(a), z + 0.05 * math.sin(a)),
                        far,
                    ],
                    0.0125,
                    steel,
                    8,
                    0.02,
                )
                t.ball(far, 0.019, steel, 10)
            if dart == "wheel":
                t.handwheel((tip + 0.055, 0, z), (1, 0, 0), 0.15, steel, 5)


def backhead(
    t: Train,
    x: float,
    z: float,
    r: float,
    floor: float,
    driver: int = 1,
    paint: Paint = BACK,
    brass: Paint = BRASS,
    door: float = 0.0,
    screw: bool = True,
    dials: Sequence[tuple[float, float, float]] = ((0.0, 0.62, 0.1), (0.24, 0.6, 0.075)),
    glasses: Sequence[float] = (-0.2, 0.2),
    regulator: float = 0.3,
    shelf: bool = True,
    plate: Paint | None = PLATE,
) -> None:
    """What stands on the back of a boiler at x, seen from the footplate: the fire door with its flap, gauge glasses, dials,
    the regulator's handle, steam valves with their pipes, and the reverser before the driver on a side, a `screw` or a lever.
    The places of what stands on it are shares of the boiler's radius r about its middle at z."""
    if plate:
        outline = [(-r, floor), (r, floor), *arc(0.0, z, r, 0, 180, 28)]
        t.sheet("front", outline, (x, x + 0.04), plate)
        with t.fine():
            spots = [
                (x, (r - 0.05) * math.cos(a), z + (r - 0.05) * math.sin(a))
                for a in (math.pi * k / 22 for k in range(23))
            ]
            spots += [
                (x, q * (r - 0.05), h)
                for q in (-1, 1)
                for h in (z - 0.12 * k for k in range(1, 9))
                if h > floor + 0.05
            ]
            heads(t, spots, (-1, 0, 0), plate, 0.014)
    back = (-1, 0, 0)
    fire = max(floor + 0.42, z - 0.62 * r + door)
    ring = [(0.0, 0.25), (0.02, 0.25), (0.028, 0.235), (0.028, 0.19), (0.0, 0.19)]
    with t.fine():
        t.turned((x, 0, fire), (x - 1, 0, fire), ring, paint.shaded(1.3), 28, closed=True)
        t.turned(
            (x - 0.003, 0, fire),
            (x - 1, 0, fire),
            [(0.0, 0.19), (0.001, 0.0)],
            FIRE.shaded(0.5),
            28,
            caps=False,
        )
        half = [
            (0.0, 0.0),
            *[
                (0.2 * math.cos(math.radians(a)), 0.2 * math.sin(math.radians(a)))
                for a in range(-90, 91, 15)
            ],
        ]
        leaf = [(q[0] + 0.045, fire + q[1]) for q in half[1:]]
        for s in (-1, 1):
            t.sheet(
                "front", [(s * u, v) for u, v in leaf], (x - 0.05, x - 0.032), FORGED, bevel=0.004
            )
        t.tube((x - 0.06, -0.34, fire - 0.235), (x - 0.06, 0.34, fire - 0.235), 0.012, LEVER, 8)
        t.pipe(
            [
                (x - 0.06, 0.1, fire - 0.23),
                (x - 0.09, 0.3, fire - 0.05),
                (x - 0.12, 0.36, fire + 0.12),
            ],
            0.012,
            LEVER,
            8,
        )
        if shelf:
            t.box((x - 0.2, x), (-0.3, 0.3), (fire + 0.29, fire + 0.305), paint.shaded(1.2), 0.004)
            t.pipe([(x - 0.2, -0.3, fire + 0.33), (x - 0.2, 0.3, fire + 0.33)], 0.008, brass, 6)
    for q in glasses:
        glass(t, (x, q * r * 1.1, z - 0.02 * r), 1 if q > 0 else -1, 0.28, -1.0, floor, brass)
    for u, v, big in dials:
        dial(t, (x - 0.02, u * r, z + v * r), back, big, brass, 20 + 60 * (u + v))
    with t.fine():
        hub = (x, 0.0, z + regulator * r)
        line = [(0.0, 0.085), (0.03, 0.085), (0.034, 0.05), (0.09, 0.045), (0.095, 0.0)]
        t.turned(hub, (x - 1, 0, hub[2]), line, brass, 20, caps=False)
        arm = [
            (x - 0.1, 0.0, hub[2]),
            (x - 0.12, driver * 0.1, hub[2] + 0.005),
            (x - 0.12, driver * 0.5, hub[2] - 0.1),
        ]
        t.pipe(arm, 0.015, LEVER, 10, 0.04)
        t.pipe([arm[0], (x - 0.12, -driver * 0.14, hub[2] + 0.03)], 0.015, LEVER, 10, 0.0)
        top = z + 0.78 * r
        t.tube((x - 0.07, -0.42 * r, top), (x - 0.07, 0.42 * r, top), 0.03, brass, 14)
        for q in (-0.4, -0.2, 0.2, 0.4):
            valve(t, (x - 0.09, q * r, top), back, 0.045, 0.75, brass)
        for s in (-1, 1):
            down = [
                (x - 0.07, s * 0.42 * r, top),
                (x - 0.07, s * 0.72 * r, top - 0.12),
                (x - 0.06, s * 0.88 * r, z),
                (x - 0.06, s * 0.8 * r, floor),
            ]
            t.pipe(down, 0.018, COPPER, 10, 0.09)
            valve(t, (x - 0.02, s * 0.62 * r, z - 0.32 * r), back, 0.05, 0.9, brass)
            cock(t, (x, s * 0.4 * r, z - 0.24 * r), back, 0.9, brass)
    y = driver * (r + 0.02)
    if screw:
        seat = (x - 0.42, driver * min(r * 0.85, abs(y)), z - 0.38 * r)
        t.box(
            (seat[0], x - 0.02),
            (seat[1] - 0.05, seat[1] + 0.05),
            (floor, seat[2] - 0.06),
            paint,
            0.01,
        )
        with t.fine():
            t.tube((seat[0] - 0.02, seat[1], seat[2]), (x, seat[1], seat[2]), 0.024, LEVER, 12)
            t.handwheel((seat[0] - 0.03, seat[1], seat[2]), back, 0.17, LEVER, 4)
            t.tube(
                (seat[0] - 0.05, seat[1] + 0.15, seat[2]),
                (seat[0] - 0.13, seat[1] + 0.15, seat[2]),
                0.012,
                LEVER,
                8,
            )
    else:
        with t.fine():
            q = driver * r * 0.92
            t.pipe(
                [(x - 0.35, q, floor), (x - 0.38, q, floor + 0.6), (x - 0.5, q, floor + 1.15)],
                0.018,
                LEVER,
                10,
                0.3,
            )
            for w in (-0.03, 0.03):
                sector = [
                    (
                        x - 0.35 + 0.72 * math.cos(math.radians(a)),
                        q + w,
                        floor + 0.72 * math.sin(math.radians(a)),
                    )
                    for a in range(60, 131, 7)
                ]
                t.bar(sector, 0.01, 0.05, FORGED, (0, 0, 1))
    with t.fine():
        at = (x - 0.28, driver * 0.62 * r, z + 0.12 * r)
        t.turned(
            at,
            (at[0], at[1], 9),
            [(-0.09, 0.0), (-0.09, 0.05), (0.03, 0.05), (0.05, 0.03), (0.08, 0.02), (0.08, 0)],
            brass,
            14,
            caps=False,
        )
        t.pipe(
            [(at[0], at[1], at[2] + 0.07), (at[0] - 0.16, at[1] - driver * 0.05, at[2] + 0.09)],
            0.011,
            LEVER,
            8,
            0,
        )
        t.pipe([(at[0], at[1], at[2] - 0.09), (at[0], at[1], floor)], 0.016, COPPER, 8)


def seat(
    t: Train,
    x: float,
    y: float,
    floor: float,
    high: float = 0.5,
    paint: Paint = BENCH,
) -> None:
    """A wooden box to sit on beside a boiler, its lid a little wider."""
    t.box(
        (x - 0.2, x + 0.2),
        (y - 0.18, y + 0.18),
        (floor, floor + high - 0.03),
        paint.shaded(0.8),
        0.008,
    )
    t.box(
        (x - 0.22, x + 0.22),
        (y - 0.2, y + 0.2),
        (floor + high - 0.03, floor + high + 0.02),
        paint,
        0.012,
    )


def sand_pipe(
    t: Train, x: float, top: float, r: float, way: int = 1, y: float = 0.75, paint: Paint = FORGED
) -> None:
    """A sand pipe on both sides from the frame down to where a wheel at x meets its rail, on the side `way`."""
    with t.both_sides():
        a = x + way * r * 1.02
        line = [(a, y - 0.05, top), (a, y - 0.05, 0.5 * r), (x + way * 0.42 * r, y, 0.09)]
        t.pipe(line, 0.024, paint, 8, 0.12)


def steps(
    t: Train,
    x: float,
    y: float,
    treads: Sequence[float],
    top: float,
    paint: Paint,
    wide: float = 0.38,
    deep: float = 0.22,
) -> None:
    """Steps hung on both sides under a cab or a running plate: two hangers and the treads between them, so high each."""
    with t.both_sides():
        for u in (-1, 1):
            t.box(
                (x + u * wide / 2 - 0.02, x + u * wide / 2 + 0.02),
                (y - 0.03, y - 0.012),
                (min(treads), top),
                paint,
            )
        for z in treads:
            t.box(
                (x - wide / 2, x + wide / 2),
                (y - deep, y + 0.02),
                (z - 0.012, z + 0.008),
                paint,
                0.004,
            )
            with t.fine():
                t.box(
                    (x - wide / 2, x + wide / 2),
                    (y - 0.012, y + 0.0),
                    (z - 0.05, z + 0.03),
                    paint,
                    0.003,
                )


# Electrics and diesels


def insulator(
    t: Train,
    at: Point,
    high: float,
    r: float,
    paint: Paint,
    sheds: int = 4,
    cap: Paint = FORGED,
    way: Point = (0, 0, 1),
) -> None:
    """A ribbed porcelain insulator standing at `at` between two iron caps."""
    foot, up = Vector(at), Vector(way).normalized()
    line: Outline = [(0.0, 0.62 * r)]
    step = high / (sheds + 0.6)
    for k in range(sheds):
        z = (k + 0.3) * step
        line += [
            (z + 0.1 * step, 0.55 * r),
            (z + 0.3 * step, r),
            (z + 0.5 * step, r),
            (z + 0.78 * step, 0.55 * r),
        ]
    line.append((high, 0.55 * r))
    with t.fine():
        t.turned(foot, foot + up, line, paint, 16, caps=False)
    t.turned(
        foot,
        foot + up,
        [(0.004, 0.8 * r), (high - 0.004, 0.8 * r)],
        paint.shaded(0.86),
        10,
        caps=False,
    )
    for a, b in ((-0.004, 0.022), (high - 0.018, high + 0.006)):
        t.turned(
            foot + up * a,
            foot + up,
            [(0.0, 0.0), (0.0, 0.7 * r), (b - a, 0.7 * r), (b - a, 0.0)],
            cap,
            12,
            caps=False,
        )


def _strut(t: Train, a: Point, b: Point, r: float, paint: Paint, thin: bool = False) -> None:
    """A tube of a pantograph: whole up close, and from afar a thinner one in a duller colour."""
    with t.fine():
        t.tube(a, b, r, paint, 10)
    if not thin:
        t.turned(
            a,
            b,
            [(0.0, max(0.02, r * 0.9)), ((Vector(b) - Vector(a)).length, max(0.02, r * 0.9))],
            paint.shaded(0.86),
            5,
            caps=False,
        )


def diamond(
    t: Train,
    x: float,
    z: float,
    paint: Paint,
    porcelain: Paint,
    up: float = 0.55,
    long: float = 0.92,
    wide: float = 0.62,
    knee: float = 1.15,
    head: float = 1.0,
    strips: Paint = CARBON,
    stand: float = 0.26,
    r: float = 0.022,
) -> None:
    """A pantograph of the old kind, a diamond of tubes, standing on four insulators on a roof at height z and raised by
    `up` metres: `long` is half its base along, `wide` half across, `knee` how far out its knees reach and `head` half
    the length of its strips."""
    base = z + stand
    for u in (-1, 1):
        for v in (-1, 1):
            insulator(t, (x + u * long * 0.72, v * wide, z), stand - 0.03, 0.062, porcelain, 3)
    for v in (-1, 1):
        t.bar([(x - long, v * wide, base), (x + long, v * wide, base)], 0.05, 0.06, paint)
    for u in (-0.95, -0.42, 0.42, 0.95):
        t.bar([(x + u * long, -wide, base), (x + u * long, wide, base)], 0.05, 0.05, paint)
    pivots = (0.3 * long, -0.3 * long)
    top = base + up
    middle = base + 0.52 * up
    for u, foot in zip((1, -1), pivots, strict=True):
        shaft = x + foot
        t.tube(
            (shaft, -wide * 0.98, base + 0.05), (shaft, wide * 0.98, base + 0.05), 0.032, paint, 12
        )
        far = x + u * knee
        for v in (-1, 1):
            _strut(
                t,
                (shaft, v * wide * 0.9, base + 0.05),
                (far, v * wide * 0.98, middle),
                r * 1.35,
                paint,
            )
            _strut(
                t,
                (far, v * wide * 0.98, middle),
                (x + u * 0.12, v * wide * 0.52, top - 0.04),
                r,
                paint,
            )
            with t.fine():
                t.ball((far, v * wide * 0.98, middle), 0.036, paint, 10)
        _strut(t, (far, -wide * 0.98, middle), (far, wide * 0.98, middle), r, paint)
        _strut(
            t, (shaft, -wide * 0.9, base + 0.05), (far, wide * 0.98, middle), r * 0.6, paint, True
        )
        _strut(
            t, (shaft, wide * 0.9, base + 0.05), (far, -wide * 0.98, middle), r * 0.6, paint, True
        )
        _strut(
            t,
            (far, -wide * 0.98, middle),
            (x + u * 0.12, wide * 0.52, top - 0.04),
            r * 0.6,
            paint,
            True,
        )
        with t.fine():
            t.coil(
                (x + u * long * 0.88, 0.12, base + 0.05),
                (shaft + u * 0.06, 0.12, base + 0.05),
                0.03,
                14,
                0.008,
                paint,
            )
            t.coil(
                (x + u * long * 0.88, -0.12, base + 0.05),
                (shaft + u * 0.06, -0.12, base + 0.05),
                0.03,
                14,
                0.008,
                paint,
            )
    _bow(t, x, top, head, paint, strips, wide * 0.52)


def _bow(
    t: Train,
    x: float,
    z: float,
    head: float,
    paint: Paint,
    strips: Paint,
    held: float,
    apart: float = 0.13,
) -> None:
    """The head of a pantograph: two carbon strips across the wire with horns turned down at their ends."""
    for u in (-1, 1):
        at = x + u * apart
        t.box(
            (at - 0.022, at + 0.022),
            (-head * 0.62, head * 0.62),
            (z - 0.004, z + 0.022),
            strips,
            0.004,
        )
        horn = [
            (at, head * k, z - d)
            for k, d in ((0.6, -0.008), (0.74, 0.0), (0.86, 0.04), (0.95, 0.11), (1.0, 0.2))
        ]
        for s in (-1, 1):
            line = [(p[0], s * p[1], p[2]) for p in horn]
            t.pipe(line, 0.016, paint, 8, 0)
    for v in (-held, held):
        with t.fine():
            t.box(
                (x - apart - 0.02, x + apart + 0.02),
                (v - 0.02, v + 0.02),
                (z - 0.05, z - 0.01),
                paint,
                0.004,
            )
            t.coil((x, v, z - 0.1), (x, v, z - 0.04), 0.022, 5, 0.006, paint)
    for s in (-1, 1):
        t.tube(
            (x - apart, s * head * 0.93, z - 0.09),
            (x + apart, s * head * 0.93, z - 0.09),
            0.013,
            paint,
            8,
        )


def single_arm(
    t: Train,
    x: float,
    z: float,
    way: int,
    paint: Paint,
    porcelain: Paint,
    up: float = 0.6,
    lower: float = 1.55,
    upper: float = 1.75,
    wide: float = 0.45,
    head: float = 0.95,
    strips: Paint = CARBON,
    stand: float = 0.24,
    folded: bool = False,
) -> None:
    """A pantograph with one arm, standing on insulators on a roof at height z, its knee pointing `way` along the roof and its
    head `up` metres over its base, or `folded` flat."""
    base = z + stand
    rise = 0.16 if folded else up
    foot = Vector((x - way * 0.55, base + 0.06))
    end = Vector((foot.x + way * (0.12 if not folded else 0.05), base + rise))
    knee = meet(foot, lower, end, upper, 1.0)
    if (knee.x - foot.x) * way < 0:
        knee.x = 2 * foot.x - knee.x
    for u, v in ((-0.75, -1), (-0.75, 1), (0.62, 0)):
        insulator(t, (x + way * u, v * wide, z), stand - 0.03, 0.06, porcelain, 4)
    for v in (-1, 1):
        t.bar(
            [
                (x - way * 0.85, v * wide, base),
                (x + way * 0.2, v * wide, base),
                (x + way * 0.7, v * 0.06, base),
            ],
            0.05,
            0.05,
            paint,
        )
    for u in (-0.85, -0.3):
        t.bar([(x + way * u, -wide, base), (x + way * u, wide, base)], 0.05, 0.05, paint)
    t.tube((foot.x, -wide * 0.8, foot.y), (foot.x, wide * 0.8, foot.y), 0.045, paint, 14)
    t.tube((foot.x, 0, foot.y), (knee.x, 0, knee.y), 0.042, paint, 14)
    with t.fine():
        t.tube(
            (foot.x + way * 0.2, 0.06, foot.y - 0.02),
            (knee.x + way * 0.08, 0.05, knee.y - 0.07),
            0.013,
            paint,
            8,
        )
        t.turned(
            (foot.x + way * 0.05, 0.16, base + 0.03),
            (foot.x + way * 0.9, 0.16, base + 0.03),
            [(0.0, 0.0), (0.0, 0.075), (0.36, 0.075), (0.36, 0.02), (0.5, 0.02)],
            paint,
            14,
            caps=False,
        )
        t.tube((knee.x, -0.16, knee.y), (knee.x, 0.16, knee.y), 0.034, paint, 12)
    for v in (-1, 1):
        _strut(t, (knee.x, v * 0.12, knee.y), (end.x, v * wide * 0.8, end.y - 0.05), 0.02, paint)
    with t.fine():
        mid = knee.lerp(end, 0.45)
        t.tube((mid.x, -0.23, mid.y - 0.03), (mid.x, 0.23, mid.y - 0.03), 0.012, paint, 8)
    _bow(t, end.x, end.y, head, paint, strips, wide * 0.8)


def grille(
    t: Train,
    name: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    n: int,
    paint: Paint,
    frame: Paint | None = None,
    dark: Paint = DARK,
    proud: float = 0.012,
    rim: float = 0.03,
    upright: bool = False,
    share: float = 0.45,
) -> None:
    """A louvred opening in a wall ("left", "right", "front", "back" or "top") at `at`: slats leaning in a frame. From afar it is one
    patch as dark as they look together."""
    s = 1 if name in ("left", "front", "top") else -1
    plane = {"left": "side", "right": "side", "front": "front", "back": "front", "top": "top"}[name]
    lay = lambda a, b: tuple(sorted((at + s * a, at + s * b)))
    if rim:
        outer = rect(*u, *v, 0.02, 3)
        inner = rect(u[0] + rim, u[1] - rim, v[0] + rim, v[1] - rim, 0.012, 3)
        t.sheet(plane, outer, lay(0.0, proud), frame or paint, [inner])
    a0, a1, b0, b1 = u[0] + rim, u[1] - rim, v[0] + rim, v[1] - rim
    t.sheet(plane, rect(a0, a1, b0, b1), lay(-0.004, 0.001), paint.towards(dark, 1.0 - share))
    with t.fine():
        t.sheet(plane, rect(a0, a1, b0, b1), lay(0.0, 0.0022), dark)
        long, short = ((b0, b1), (a0, a1)) if upright else ((a0, a1), (b0, b1))
        step = (short[1] - short[0]) / n
        for k in range(n):
            low = short[0] + step * k
            spots = [(low + 0.12 * step, 0.003), (low + 0.8 * step, proud * 0.95)]
            if not upright and plane != "top":
                spots = [(low + 0.12 * step, proud * 0.95), (low + 0.8 * step, 0.003)]
            place = {
                "side": lambda a, b, c: (a, c, b),
                "front": lambda a, b, c: (c, a, b),
                "top": lambda a, b, c: (a, b, c),
            }[plane]
            ring = []
            for c, d in (
                (long[0], spots[0]),
                (long[1], spots[0]),
                (long[1], spots[1]),
                (long[0], spots[1]),
            ):
                a, b = (d[0], c) if upright else (c, d[0])
                ring.append(place(a, b, at + s * d[1]))
            way = {"side": (0, s, 0), "front": (s, 0, 0), "top": (0, 0, 1)}[plane]
            t.face(ring, paint, way)


def window(
    t: Train,
    name: str,
    at: float,
    shape: Outline,
    frame: Paint = RUBBER,
    glass_: Paint = PANE,
    rim: float = 0.03,
    proud: float = 0.012,
) -> None:
    """A window glued or gasketed into a wall that isn't cut: its rubber round a pane a little deeper. `shape` is its outer edge."""
    s = 1 if name in ("left", "front") else -1
    plane = "side" if name in ("left", "right") else "front"
    n = len(shape)
    area = sum(
        shape[i][0] * shape[(i + 1) % n][1] - shape[(i + 1) % n][0] * shape[i][1] for i in range(n)
    )
    ring = shape if area > 0 else shape[::-1]
    inner = []
    for i in range(n):
        a, b, c = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
        one, two = (b - a).normalized(), (c - b).normalized()
        na, nb = Vector((-one.y, one.x)), Vector((-two.y, two.x))
        mean = na + nb
        inner.append(tuple(b + mean * (rim / max(0.35, mean.dot(na)))))
    t.sheet(plane, ring, tuple(sorted((at, at + s * proud))), frame, [inner])
    t.sheet(plane, inner, tuple(sorted((at, at + s * proud * 0.4))), glass_)


def round_lamp(
    t: Train,
    at: Point,
    way: Point,
    r: float,
    case: Paint,
    lens: Paint = WHITE_LAMP,
    deep: float = 0.05,
) -> None:
    """A round lamp let into a wall or standing out of it by `deep`: a rim, a bright dish and its glass."""
    foot, out = Vector(at), Vector(way).normalized()
    line = [
        (0.0, r),
        (deep, r),
        (deep + 0.006, r * 0.94),
        (deep + 0.006, r * 0.82),
        (deep - 0.006, r * 0.8),
    ]
    t.turned(foot, foot + out, line, case, 28, caps=False)
    t.turned(
        foot,
        foot + out,
        [(deep - 0.004, r * 0.81), (deep + 0.004, r * 0.5), (deep + 0.007, 0.0)],
        lens,
        24,
        caps=False,
    )


def wiper(t: Train, foot: Point, tip: Point, way: Point, paint: Paint = DARK) -> None:
    """A windscreen wiper from its spindle to its blade's middle, lying on a window that faces `way`."""
    a, b, out = Vector(foot), Vector(tip), Vector(way).normalized()
    along = (b - a).normalized()
    with t.fine():
        t.turned(a, a + out, [(0, 0.022), (0.02, 0.02), (0.022, 0.0)], paint, 10, caps=False)
        t.bar([a + out * 0.018, b + out * 0.02], 0.014, 0.008, paint, out)
        t.bar(
            [b - along * 0.26 + out * 0.012, b + along * 0.2 + out * 0.012],
            0.012,
            0.012,
            paint,
            out,
        )


def horn(
    t: Train, at: Point, way: Point, long: float = 0.5, r: float = 0.07, paint: Paint = STEEL
) -> None:
    """An air horn: a narrow trumpet opening into a bell."""
    foot, out = Vector(at), Vector(way).normalized()
    line = [
        (0.0, 0.0),
        (0.0, 0.32 * r),
        (0.12 * long, 0.36 * r),
        (0.6 * long, 0.42 * r),
        (0.85 * long, 0.62 * r),
        (long, r),
    ]
    line += [(long, 0.92 * r), (0.84 * long, 0.5 * r), (0.6 * long, 0.0)]
    t.turned(foot, foot + out, line, paint, 16, caps=False)


def bogie_side(
    t: Train,
    outline: Outline,
    y: tuple[float, float],
    paint: Paint,
    holes: Sequence[Outline] = (),
    rim: Paint | None = None,
    lip: float = 0.03,
) -> None:
    """The left side frame of a bogie about its middle, a welded box or a casting with a raised edge."""
    y0, y1 = y
    t.sheet("side", outline, (y0, y1), paint, holes, bevel=0.01)
    if lip:
        with t.fine():
            n = len(outline)
            area = sum(
                outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1]
                for i in range(n)
            )
            ring = outline if area > 0 else outline[::-1]
            inner = []
            for i in range(n):
                a, b, c = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
                one, two = (b - a).normalized(), (c - b).normalized()
                na, nb = Vector((-one.y, one.x)), Vector((-two.y, two.x))
                mean = na + nb
                inner.append(tuple(b + mean * (lip / max(0.35, mean.dot(na)))))
            t.sheet("side", ring, (y1, y1 + 0.014), rim or paint, [inner])


def coil_spring(
    t: Train,
    at: Point,
    high: float,
    r: float,
    turns: int = 6,
    wire: float = 0.018,
    paint: Paint = FORGED,
) -> None:
    """A coil spring standing at its foot between two pans; from afar a plain drum."""
    x, y, z = at
    with t.fine():
        t.coil((x, y, z + 0.01), (x, y, z + high - 0.01), r, turns, wire, paint)
    t.turned(
        (x, y, z), (x, y, 9), [(0.0, 0.8 * r), (high, 0.8 * r)], paint.shaded(0.62), 12, caps=False
    )
    for a in (0.0, high - 0.016):
        t.turned(
            (x, y, z + a),
            (x, y, 9),
            [(0.0, 0.0), (0.0, 1.22 * r), (0.016, 1.22 * r), (0.016, 0.0)],
            paint,
            18,
            caps=False,
        )


def damper(
    t: Train, a: Point, b: Point, r: float = 0.04, paint: Paint = FORGED, steel: Paint = STEEL
) -> None:
    """A telescopic damper between two eyes."""
    one, two = Vector(a), Vector(b)
    long = (two - one).length
    t.turned(
        one,
        two,
        [(0.06, 0.0), (0.06, r), (0.62 * long, r), (0.62 * long, 0.0)],
        paint,
        14,
        caps=False,
    )
    with t.fine():
        t.tube(one, two, 0.36 * r, steel, 8)
        for p in (one, two):
            t.ball(p, 0.8 * r, paint, 10)


def jumper(
    t: Train,
    x: float,
    y: float,
    z: float,
    way: int,
    hang: float = 0.42,
    paint: Paint = RUBBER,
    r: float = 0.022,
    over: float = 0.0,
) -> None:
    """A brake hose or a jumper cable hanging from a tap on an end at x, its loose end turned back up."""
    with t.fine():
        t.turned(
            (x, y, z),
            (x + way, y, z),
            [(0.0, 0.05), (0.02, 0.05), (0.024, 0.03), (0.07, 0.03), (0.07, 0.0)],
            FORGED,
            12,
            caps=False,
        )
        line = curved(
            [
                (x + way * 0.06, y, z),
                (x + way * 0.13, y, z - 0.07),
                (x + way * 0.12, y + over * 0.4, z - hang),
                (x + way * 0.2, y + over, z - hang * 0.72),
            ],
            4,
        )
        t.pipe(line, r, paint, 10, 0)
        t.turned(
            line[-1],
            Vector(line[-1]) + (Vector(line[-1]) - Vector(line[-2])),
            [(-0.03, r * 1.2), (0.035, r * 1.4), (0.035, 0.0)],
            FORGED,
            12,
            caps=False,
        )


def knuckle(
    t: Train, x: float, z: float, way: int, paint: Paint = FORGED, reach: float = 0.5
) -> None:
    """An automatic coupler of the American kind on its shank out of an end at x."""
    t.box(
        tuple(sorted((x, x + way * reach * 0.62))),
        (-0.07, 0.07),
        (z - 0.09, z + 0.09),
        paint,
        0.012,
    )
    top = [
        (0.0, -0.13),
        (0.14, -0.15),
        (0.34, -0.16),
        (0.36, -0.06),
        (0.24, -0.03),
        (0.22, 0.05),
        (0.36, 0.09),
        (0.33, 0.17),
        (0.12, 0.16),
        (0.0, 0.12),
    ]
    shape = [(x + way * (reach * 0.6 + u * 0.9), v) for u, v in top]
    t.sheet("top", rounded(shape, 0.02, 3), (z - 0.15, z + 0.15), paint, bevel=0.012)
    with t.fine():
        t.tube(
            (x + way * (reach * 0.6 + 0.27), 0.12, z - 0.19),
            (x + way * (reach * 0.6 + 0.27), 0.12, z + 0.19),
            0.026,
            paint,
            12,
        )
        lift = [
            (x + way * reach * 0.6, 0.0, z + 0.16),
            (x + way * 0.12, 0.0, z + 0.26),
            (x + way * 0.1, 0.55, z + 0.26),
            (x + way * 0.1, 0.72, z - 0.05),
        ]
        t.pipe(lift, 0.013, paint, 8, 0.04)


def rows(
    t: Train,
    u: tuple[float, float],
    at: tuple[float, float],
    way: Point,
    paint: Paint,
    step: float = 0.1,
    r: float = 0.0125,
) -> None:
    """A row of rivets along at (y, z)."""
    n = max(2, round((u[1] - u[0]) / step))
    heads(t, [(u[0] + (u[1] - u[0]) * k / n, *at) for k in range(n + 1)], way, paint, r)


def cab_side(
    t: Train,
    outline: Outline,
    y: float,
    paint: Paint,
    inside: Paint,
    windows: Sequence[Outline] = (),
    sash: Paint | None = None,
    glass_: Paint = WINDOW,
    thick: float = 0.03,
    rim: float = 0.045,
    open_: Sequence[Outline] = (),
    beading: Paint | None = None,
) -> None:
    """A cab's side on the left with windows cut through it, each a pane in its sash, and other holes left `open_`. `beading`
    runs round the wall's edge. What faces in is painted `inside`."""
    holes = [*windows, *open_]
    t.sheet("side", outline, (y - thick, y), paint, holes)
    t.sheet("side", outline, (y - thick - 0.004, y - thick), inside, holes)
    for shape in windows:
        us, vs = [p[0] for p in shape], [p[1] for p in shape]
        mu, mv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        ku = 1 - 2 * rim / (max(us) - min(us))
        kv = 1 - 2 * rim / (max(vs) - min(vs))
        inner = [(mu + (u - mu) * ku, mv + (v - mv) * kv) for u, v in shape]
        t.sheet("side", shape, (y - thick - 0.006, y - 0.008), sash or paint, [inner])
        t.sheet("side", inner, (y - 0.6 * thick - 0.004, y - 0.6 * thick), glass_)
    if beading:
        with t.fine():
            line = [(u, y + 0.004, v) for u, v in outline]
            t.pipe([*line], 0.011, beading, 6, 0, True)


def cab_floor(
    t: Train,
    x: tuple[float, float],
    half: float,
    z: float,
    paint: Paint,
    n: int = 7,
    inner: Paint | None = None,
) -> None:
    """A cab's floor of planks laid across, on a dark plate."""
    t.box(x, (-half, half), (z - 0.05, z - 0.012), inner or paint.shaded(0.5))
    step = (x[1] - x[0]) / n
    for k in range(n):
        shade = paint.shaded(0.88 + 0.08 * ((k * 7) % 4))
        t.box(
            (x[0] + step * k + 0.004, x[0] + step * (k + 1) - 0.004),
            (-half, half),
            (z - 0.012, z),
            shade,
            0.003,
        )


def archbar_truck(
    t: Train,
    half: float,
    r: float,
    paint: Paint,
    wheel: Paint | None = None,
    y: float = 0.98,
    high: float = 0.84,
    low: float = 0.26,
    box_: float = 0.3,
) -> None:
    """A truck of the American kind about its middle: arched bars bolted over and under its journal boxes, two columns, the
    bolster on its coil springs and plain cast wheels. `y` is how far out the bars run."""
    for x in (-half, half):
        t.wheels(x, r, wheel or paint, 0, TREAD, TREAD, sides=40, boss=0.11, thick=0.05)
    t.box((-0.2, 0.2), (-y, y), (low + 0.24, high - 0.04), paint, 0.012)
    with t.both_sides():
        arch = 0.32
        top = [
            (-half - 0.16, r + 0.17),
            (-half + 0.1, r + 0.17),
            (-arch, high),
            (arch, high),
            (half - 0.1, r + 0.17),
            (half + 0.16, r + 0.17),
        ]
        under = [
            (-half - 0.16, r + 0.14),
            (-half + 0.1, r + 0.14),
            (-arch, low),
            (arch, low),
            (half - 0.1, r + 0.14),
            (half + 0.16, r + 0.14),
        ]
        tie = [(-half - 0.16, r - 0.15), (half + 0.16, r - 0.15)]
        for line, deep in ((top, 0.034), (under, 0.034), (tie, 0.026)):
            t.bar([(u, y, v) for u, v in line], 0.1, deep, paint)
        for u in (-arch + 0.06, arch - 0.06):
            t.box((u - 0.035, u + 0.035), (y - 0.06, y + 0.06), (low, high), paint, 0.006)
            with t.fine():
                nut(t, (u, y, high + 0.017), (0, 0, 1), paint, 0.024)
        for u in (-0.1, 0.1):
            coil_spring(t, (u, y, low + 0.03), 0.3, 0.075, 5, 0.017, paint)
        for x in (-half, half):
            t.box(
                (x - box_ / 2, x + box_ / 2),
                (y - 0.13, y + 0.1),
                (r - 0.15, r + 0.155),
                paint,
                0.014,
            )
            lid = rounded(
                [
                    (x - 0.38 * box_, r - 0.12),
                    (x + 0.38 * box_, r - 0.12),
                    (x + 0.38 * box_, r + 0.12),
                    (x - 0.38 * box_, r + 0.12),
                ],
                0.03,
                3,
            )
            t.sheet("side", lid, (y + 0.1, y + 0.122), paint.shaded(1.12), bevel=0.006)
            with t.fine():
                t.tube(
                    (x - 0.3 * box_, y + 0.115, r + 0.125),
                    (x + 0.3 * box_, y + 0.115, r + 0.125),
                    0.013,
                    paint,
                    8,
                )
                for u in (-1, 1):
                    nut(
                        t,
                        (x + u * (box_ / 2 - 0.02) + u * 0.03, y, r + 0.19),
                        (0, 0, 1),
                        paint,
                        0.018,
                    )


def arched_name(
    t: Train,
    words: str,
    name: str,
    centre: tuple[float, float],
    r: float,
    y: float,
    height: float,
    spread: float,
    ground: Paint,
    metal: Paint,
    font: str = "gill",
) -> None:
    """A nameplate bent over a splasher on the side `name`, about a `centre` (x, z), its letters standing r out from there and
    reaching `spread` degrees either way, in raised `metal` on its `ground` inside a rim."""
    s = 1 if name == "left" else -1
    wide = {
        "I": 0.45,
        " ": 0.55,
        "L": 0.8,
        "F": 0.8,
        "S": 0.8,
        "M": 1.3,
        "O": 1.15,
        "G": 1.1,
        "N": 1.1,
    }
    whole = sum(wide.get(c, 1.0) for c in words)
    reach, low, high = spread + 2.5, r - 0.85 * height, r + 0.85 * height
    for near, far, a, b, paint in (
        (y - 0.02, y, low - 0.02, high + 0.02, metal),
        (y - 0.004, y + 0.003, low, high, ground),
    ):
        turn = reach if paint is metal else reach - 0.7
        outline = arc(*centre, b, 90 - turn, 90 + turn, 30) + arc(
            *centre, a, 90 + turn, 90 - turn, 30
        )
        t.sheet("side", outline, tuple(sorted((s * near, s * far))), paint)
    at = 0.0
    for c in words:
        step = wide.get(c, 1.0)
        turn = -spread + 2 * spread * (at + step / 2) / whole
        at += step
        if c != " ":
            a = math.radians(turn)
            spot = (centre[0] - s * r * math.sin(a), centre[1] + r * math.cos(a))
            t.lettering(c, name, s * (y + 0.003), spot, height, metal, font, turn=-turn)

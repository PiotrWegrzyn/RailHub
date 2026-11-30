"""The tofu maker and the fish drying shed, small, big and mega, built like models on a layout and
measured in metres by the house (parts.METRE).

The tofu maker is a white-walled Japanese workshop of pale timber under a roof of indigo-grey
tiles: an iron cauldron of soy milk steams on a white hearth under a little tiled hood beside it,
white blocks of tofu soak in wooden tanks of water before its open front under an indigo noren,
wooden press boxes stand weighted with stones and straw bales of soybeans are stacked by the
wall. The big one is a two-storey town workshop with a row of tanks, two hearths and a white
storehouse for the beans; the mega one a great white works whose ridge pours steam from a long
louvre, a water wheel grinding the beans and a stone channel of tanks running along its front.

The fish drying shed is a weathered timber shed on a gravel yard with long racks of poles where
split fish hang in silver-grey rows to dry, salt barrels, baskets and a little stone smokehouse
smoking beside it. The big one adds a whitewashed salting house and racks in rows; the mega one
is a drying works with a tall curing hall, racks filling its yard and a timber crane swinging
crates onto a cart."""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    AirPose,
    Facet,
    _air_block,
    _air_cast,
    _air_disc,
    _air_layer,
    _air_prism,
    _air_show,
    _air_steps,
    _air_thrown,
    _air_tube,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import Face, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type P3 = tuple[float, float, float]

# Shared pieces ------------------------------------------------------------------------------

TF_STEAM: RGB = (247, 248, 250)
TF_STEAM_SHADE: RGB = (196, 204, 216)
TF_SKIN: RGB = (226, 186, 150)
TF_HAIR: RGB = (44, 36, 32)


def _tf_at(u: float, v: float, z: float = 0.0) -> Point:
    return AIR_SITE.at(u, v, z)


def _tf_yard(p: Painter, outline: Sequence[tuple[float, float]], surface: str, seed: int) -> None:
    """A yard of `surface` over `outline` (u, v), its edge frayed into the grass, trodden bare in
    the middle where the grass grows back only here and there."""
    lay_ground(p, AIR_SITE, outline, surface, seed=seed)
    cu = sum(u for u, _ in outline) / len(outline)
    cv = sum(v for _, v in outline) / len(outline)
    core = [(cu + (u - cu) * 0.8, cv + (v - cv) * 0.8) for u, v in outline]
    lay_ground(p, AIR_SITE, core, surface, fray=2.0, seed=seed + 1)


def _tf_worn(
    p: Painter, outline: Sequence[tuple[float, float]], surface: str, share: float, seed: int
) -> None:
    """The grass over `outline` (u, v) trodden thin, `surface` showing through it by `share`."""
    layer = _air_layer(p)
    lay_ground(layer, AIR_SITE, outline, surface, fray=1.2, seed=seed)
    layer.image.putalpha(layer.image.getchannel("A").point(lambda a: round(a * share)))
    p.image.alpha_composite(layer.image)


def _tf_cast(p: Painter, ground: Sequence[tuple[float, float]], solids, deep: float = 0.3):
    """The shadows of the blocks `solids` (corner lists in u, v, z) over the ground `ground`."""
    _air_cast(p, [_tf_at(u, v) for u, v in ground], [_air_thrown(s) for s in solids], deep)


def _tf_cube(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float) -> list[P3]:
    return [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)]


def _tf_steam(
    p: Painter,
    u: float,
    v: float,
    z: float,
    high: float,
    wide: float,
    rng: random.Random,
    lean: float = 0.3,
    thick: float = 1.0,
) -> None:
    """A plume of steam billowing `high` metres up from (u, v, z), swelling to `wide` metres
    across and leaning away on the breeze: round puffs, cool grey on their shaded side and
    bright on their lit side, thinning out as they rise."""
    x0, y0 = _tf_at(u, v, z)
    n = max(5, round(high / 0.6))
    puffs = []
    for k in range(n):
        f = k / (n - 1)
        r = (0.3 + 0.7 * f**0.75) * wide / 2 * M * rng.uniform(0.8, 1.12)
        cx = x0 + lean * high * f * f * M + rng.uniform(-0.14, 0.14) * wide * M
        cy = y0 - high * f * M
        puffs.append((cx, cy, r, f))
    for cx, cy, r, f in puffs:
        a = (0.92 - 0.55 * f) * thick
        b = r / M
        p.soft(
            [(cx - r * 0.75, cy - r * 0.5, cx + r * 1.08, cy + r * 0.95)],
            TF_STEAM_SHADE,
            a * 0.8,
            b * 0.12,
        )
        p.soft([(cx - r, cy - r * 0.88, cx + r * 0.82, cy + r * 0.72)], TF_STEAM, a, b * 0.12)
        p.soft(
            [(cx - r * 0.78, cy - r * 0.74, cx + r * 0.05, cy - r * 0.1)],
            (255, 255, 255),
            a * 0.8,
            b * 0.1,
        )


def _tf_person(
    p: Painter,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB = (58, 60, 72),
    apron: RGB | None = None,
    hat: RGB | None = None,
    band: RGB | None = None,
    high: float = 1.7,
) -> None:
    """Someone `high` metres tall standing at (u, v): legs, a coat lit on its left, an apron if
    given, a head with dark hair, a straw hat or a headband if given."""
    x, y = _tf_at(u, v)
    k = high / 1.7 * M
    _bar(p, (x - 0.09 * k, y), (x - 0.09 * k, y - 0.82 * k), 0.15 * k, shade(legs, 0.9))
    _bar(p, (x + 0.09 * k, y), (x + 0.09 * k, y - 0.82 * k), 0.15 * k, shade(legs, 0.72))
    body = [(-0.24, 0.78), (0.24, 0.78), (0.21, 1.42), (-0.21, 1.42)]
    p.polygon([(x + a * k, y - b * k) for a, b in body], coat)
    p.polygon(
        [
            (x + a * k, y - b * k)
            for a, b in [(0.05, 0.78), (0.24, 0.78), (0.21, 1.42), (0.05, 1.42)]
        ],
        shade(coat, 0.78),
    )
    if apron is not None:
        p.polygon(
            [
                (x + a * k, y - b * k)
                for a, b in [(-0.2, 0.55), (0.18, 0.55), (0.16, 1.2), (-0.18, 1.2)]
            ],
            apron,
        )
    _bar(p, (x - 0.24 * k, y - 1.38 * k), (x - 0.3 * k, y - 0.92 * k), 0.12 * k, shade(coat, 0.92))
    _bar(p, (x + 0.24 * k, y - 1.38 * k), (x + 0.3 * k, y - 0.92 * k), 0.12 * k, shade(coat, 0.7))
    p.blob(x - 0.13 * k, y - 1.72 * k, x + 0.13 * k, y - 1.42 * k, TF_SKIN)
    p.blob(x - 0.13 * k, y - 1.74 * k, x + 0.12 * k, y - 1.6 * k, TF_HAIR)
    if band is not None:
        _bar(p, (x - 0.14 * k, y - 1.62 * k), (x + 0.13 * k, y - 1.62 * k), 0.06 * k, band)
    if hat is not None:
        p.blob(x - 0.34 * k, y - 1.78 * k, x + 0.34 * k, y - 1.6 * k, shade(hat, 0.85))
        p.polygon(
            [(x - 0.34 * k, y - 1.69 * k), (x, y - 1.95 * k), (x + 0.34 * k, y - 1.69 * k)], hat
        )


@dataclass(frozen=True)
class TfRoof:
    """A pitched roof over walls on u0..u1, v0..v1 standing `wall` high: its ridge `rise` over
    the wall tops runs along u (or along v when not `along_u`), its eaves reach `eave` out from
    the walls and its gable ends `verge` out; `curve` hollows it, steep under the ridge and
    flattening to the eaves, and `lift` sweeps the corners of its eaves up."""

    u0: float
    u1: float
    v0: float
    v1: float
    wall: float
    rise: float
    eave: float = 0.7
    verge: float = 0.45
    along_u: bool = True
    curve: float = 0.3
    lift: float = 0.0

    def _spans(self) -> tuple[float, float, float, float]:
        if self.along_u:
            return self.u0, self.u1, self.v0, self.v1
        return self.v0, self.v1, self.u0, self.u1

    def _drop(self, t: float) -> float:
        return (1 + self.curve) * t - self.curve * t * t

    def at(self, s: float, t: float, side: int) -> P3:
        """The point `s` of the way along the ridge from its u0 (or v0) end and `t` of the way
        from the ridge down to the eave on the side towards higher (1) or lower (-1) u or v."""
        a0, a1, c0, c1 = self._spans()
        half = (c1 - c0) / 2
        end = abs(2 * s - 1) ** 6
        a = a0 - self.verge + (a1 - a0 + 2 * self.verge) * s
        c = (c0 + c1) / 2 + side * (half + self.eave) * t
        tw = half / (half + self.eave)
        z = self.wall + self.rise - self.rise * self._drop(t) / self._drop(tw)
        z += self.lift * end * t * t
        return (a, c, z) if self.along_u else (c, a, z)

    def wall_t(self) -> float:
        _a0, _a1, c0, c1 = self._spans()
        half = (c1 - c0) / 2
        return half / (half + self.eave)

    def end_s(self, far: bool) -> float:
        """How far along the ridge the gable wall stands at its far (u1 or v1) or near end."""
        a0, a1, _, _ = self._spans()
        long = a1 - a0 + 2 * self.verge
        return (self.verge + (a1 - a0)) / long if far else self.verge / long


def _tf_slope(
    p: Painter, r: TfRoof, side: int, colour: RGB, rows: float | None, ns: int = 10
) -> None:
    """One slope of a roof in facets, with courses of tiles `rows` metres apart running down it
    and a dark band of tile ends along its eave."""
    nt = 6
    inside = ((r.u0 + r.u1) / 2, (r.v0 + r.v1) / 2, r.wall - 1.0)
    facets = []
    for i in range(ns):
        for j in range(nt):
            s0, s1, t0, t1 = i / ns, (i + 1) / ns, j / nt, (j + 1) / nt
            facets.append(
                Facet(
                    (
                        r.at(s0, t0, side),
                        r.at(s1, t0, side),
                        r.at(s1, t1, side),
                        r.at(s0, t1, side),
                    ),
                    colour,
                    inside,
                )
            )
    _air_show(p, facets)
    if rows is None:
        return
    a0, a1, _, _ = r._spans()
    long = a1 - a0 + 2 * r.verge
    n = max(2, round(long / rows))
    tone = shade(colour, 0.78 if side < 0 or not r.along_u else 0.72)
    for k in range(1, n):
        s = k / n
        pts = [_tf_at(*r.at(s, t, side)) for t in _air_steps(0.03, 1.0, 5)]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.06 * M, tone)
    eave = [_tf_at(*r.at(s, 1.0, side)) for s in _air_steps(0, 1, 20)]
    for a, b in pairwise(eave):
        _bar(p, (a[0], a[1] + 0.05 * M), (b[0], b[1] + 0.05 * M), 0.13 * M, shade(colour, 0.55))


def _tf_gable_points(r: TfRoof, far: bool) -> tuple[Face, list[tuple[float, float]]]:
    """The wall of a gable end under the roof `r` and its outline on that wall (s, z)."""
    s_end = r.end_s(far)
    if r.along_u:
        face = Face(AIR_SITE, r.u1 if far else r.u0, r.v0, False)
    else:
        face = Face(AIR_SITE, r.u0, r.v1 if far else r.v0, True)
    tw = r.wall_t()
    pts = []
    for side, ts in ((-1, _air_steps(tw, 0, 6)), (1, _air_steps(0, tw, 6))):
        for t in ts:
            u, v, z = r.at(s_end, t, side)
            pts.append(((v - r.v0) if r.along_u else (u - r.u0), z - 0.08))
    return face, pts


def _tf_gable(p: Painter, r: TfRoof, colour: RGB, far: bool = True) -> Face:
    """The plastered triangle of a gable end under roof `r`; its wall."""
    face, pts = _tf_gable_points(r, far)
    long = (r.v1 - r.v0) if r.along_u else (r.u1 - r.u0)
    outline = [(0.0, r.wall), (long, r.wall)] + pts[::-1]
    p.polygon([face.at(s, z) for s, z in outline], face.tone(colour))
    return face


def _tf_verges(p: Painter, r: TfRoof, colour: RGB, far: bool = True, wide: float = 0.22) -> None:
    """Thick bargeboards along both verges of the roof's gable end."""
    s = 1.0 if far else 0.0
    for side in (-1, 1):
        pts = [_tf_at(*r.at(s, t, side)) for t in _air_steps(0, 1, 8)]
        for a, b in pairwise(pts):
            _bar(p, (a[0], a[1] + 0.08 * M), (b[0], b[1] + 0.08 * M), wide * M, colour)


def _tf_ridge(p: Painter, r: TfRoof, colour: RGB, mortar: RGB | None, ends: float = 0.55) -> None:
    """A thick ridge of tiles along the roof, a line of white mortar under it and raised ridge-end
    tiles at both ends."""
    a = r.at(0.02, 0, 1)
    b = r.at(0.98, 0, 1)
    if r.along_u:
        u0, u1, v0, v1 = a[0], b[0], a[1] - 0.2, a[1] + 0.2
    else:
        u0, u1, v0, v1 = a[0] - 0.2, a[0] + 0.2, a[1], b[1]
    z = a[2]
    _air_show(p, _air_block(u0, u1, v0, v1, z - 0.12, z + 0.26, colour))
    if mortar is not None:
        if r.along_u:
            _bar(
                p, _tf_at(u0, v0 - 0.02, z - 0.1), _tf_at(u1, v0 - 0.02, z - 0.1), 0.07 * M, mortar
            )
        else:
            _bar(
                p, _tf_at(u1 + 0.02, v0, z - 0.1), _tf_at(u1 + 0.02, v1, z - 0.1), 0.07 * M, mortar
            )
    if ends <= 0:
        return
    for end in ((u0, v0), (u1, v0) if r.along_u else (u0, v1)):
        eu, ev = end
        if r.along_u:
            box = (eu - 0.2, eu + 0.2, v0 - 0.08, v1 + 0.08)
        else:
            box = (u0 - 0.08, u1 + 0.08, ev - 0.2, ev + 0.2)
        _air_show(p, _air_block(*box, z + 0.1, z + 0.1 + ends, shade(colour, 0.85)))


def _tf_tawara(
    p: Painter, u: float, v: float, z: float, along_v: bool = True, long: float = 0.8
) -> None:
    """A straw bale of soybeans lying on its side, bound with three ropes, its woven straw lid
    showing at its end."""
    straw: RGB = (212, 182, 104)
    pose = AirPose(u, v, 90 if along_v else 0, z + 0.3)
    prof = ((0, 0.25), (0.12, 0.3), (0.5, 0.31), (0.88, 0.3), (1, 0.25))
    _air_show(p, _air_tube(pose, -long / 2, long / 2, 0, 0, prof, straw, 0.0, 12))
    for f in (0.18, 0.5, 0.82):
        x = -long / 2 + long * f
        ring = [
            pose.at(x, 0.315 * math.sin(a), 0.315 * math.cos(a))
            for a in _air_steps(0, 2 * math.pi, 14)
        ]
        pts = [_tf_at(*q) for q in ring]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.05 * M, (150, 118, 62))
    end = -long / 2 if along_v else long / 2
    _air_show(p, [_air_disc(pose, end, 0, 0, 0.25, shade(straw, 0.92), 12)])
    cx, cy = _tf_at(*pose.at(end, 0, 0))
    p.blob(cx - 0.06 * M, cy - 0.05 * M, cx + 0.06 * M, cy + 0.05 * M, shade(straw, 0.7))


# The tofu maker -----------------------------------------------------------------------------

TOFU_PLASTER: RGB = (242, 240, 232)
TOFU_TIMBER: RGB = (170, 132, 92)
TOFU_POST: RGB = (138, 104, 72)
TOFU_BOARD: RGB = (210, 184, 142)
TOFU_ROOF: RGB = (150, 156, 166)
TOFU_RIDGE: RGB = (98, 104, 116)
TOFU_GRANITE: RGB = (196, 192, 182)
TOFU_INDIGO: RGB = (46, 68, 124)
TOFU_INSIDE: RGB = (62, 56, 54)
TOFU_SHOJI: RGB = (240, 236, 220)
TOFU_WATER: RGB = (88, 150, 196)
TOFU_WHITE: RGB = (252, 251, 246)
TOFU_CEDAR: RGB = (196, 160, 112)
TOFU_SOY_MILK: RGB = (244, 236, 210)
TOFU_IRON: RGB = (44, 42, 44)
TOFU_STONE: RGB = (150, 148, 142)
TOFU_FIRE: RGB = (250, 150, 56)


def _tofu_front(
    p: Painter, face: Face, long: float, wall: float, rng: random.Random, plan: str
) -> None:
    """The lit front of a tofu workshop `long` metres along, its walls `wall` high on a granite
    plinth: pale cedar boards below white plaster between posts, and `plan` along it from left
    to right: 'o' an open shop front with its lattice doors slid back and an indigo noren with a
    white square of tofu on it, 'w' a lattice window, 'd' a closed board door, 'p' plain plaster,
    each a bay between posts."""
    bays = len(plan)
    step = long / bays
    _pane(p, face, 0, long, 0, 0.3, TOFU_GRANITE)
    _pane(p, face, 0, long, 0.3, 1.0, TOFU_BOARD)
    for s in _air_steps(0.15, long - 0.15, round(long / 0.32)):
        _rod(p, face, (s, 0.32), (s, 0.98), 0.03, shade(TOFU_BOARD, 0.82))
    _pane(p, face, 0, long, 1.0, wall, TOFU_PLASTER)
    for k, kind in enumerate(plan):
        a, b = k * step + 0.22, (k + 1) * step - 0.22
        if kind == "o":
            _pane(p, face, a, b, 0.3, 2.35, TOFU_INSIDE)
            _pane(p, face, a, b, 0.3, 0.9, shade(TOFU_INSIDE, 0.8))
            x, y = face.at(a + (b - a) * 0.62, 0.95, -0.6)
            p.soft([(x - 0.9 * M, y - 1.2 * M, x + 0.9 * M, y + 0.1 * M)], TF_STEAM, 0.35, 0.3)
            p.blob(x - 0.5 * M, y - 0.12 * M, x + 0.5 * M, y + 0.12 * M, shade(TOFU_WATER, 0.7))
            w = (b - a) * 0.32
            _pane(p, face, a, a + w, 0.3, 2.35, TOFU_SHOJI, o=0.05)
            for s in _air_steps(a, a + w, 3):
                _rod(p, face, (s, 0.3), (s, 2.35), 0.04, TOFU_TIMBER, 0.06)
            for z in _air_steps(0.9, 2.35, 4):
                _rod(p, face, (a, z), (a + w, z), 0.03, TOFU_TIMBER, 0.06)
            n0, n1 = a + w + 0.08, b
            _rod(p, face, (n0 - 0.1, 2.4), (n1 + 0.1, 2.4), 0.07, TOFU_TIMBER, 0.12)
            for j in range(3):
                s0 = n0 + (n1 - n0) * j / 3 + 0.03
                s1 = n0 + (n1 - n0) * (j + 1) / 3 - 0.03
                _pane(p, face, s0, s1, 1.55, 2.38, TOFU_INDIGO, o=0.1)
            mid = (n0 + n1) / 2
            _pane(p, face, mid - 0.16, mid + 0.16, 1.85, 2.15, TOFU_WHITE, o=0.11)
        elif kind == "w":
            _pane(p, face, a + 0.15, b - 0.15, 1.15, 2.3, TOFU_INSIDE)
            for s in _air_steps(a + 0.2, b - 0.2, round((b - a) / 0.16)):
                _rod(p, face, (s, 1.15), (s, 2.3), 0.05, TOFU_CEDAR, 0.03)
            _rod(p, face, (a + 0.1, 1.12), (b - 0.1, 1.12), 0.07, TOFU_TIMBER, 0.04)
        elif kind == "d":
            _pane(p, face, a + 0.1, b - 0.1, 0.3, 2.3, shade(TOFU_BOARD, 0.92))
            for s in _air_steps(a + 0.1, b - 0.1, 4):
                _rod(p, face, (s, 0.3), (s, 2.3), 0.04, shade(TOFU_BOARD, 0.75))
            _rod(p, face, (a + 0.1, 1.3), (b - 0.1, 1.3), 0.06, TOFU_TIMBER)
    for k in range(bays + 1):
        _rod(p, face, (k * step, 0.3), (k * step, wall), 0.18, TOFU_POST)
    _rod(p, face, (0, 2.5), (long, 2.5), 0.15, TOFU_POST)
    p.glaze(
        [
            face.at(0, wall - 0.55),
            face.at(long, wall - 0.55),
            face.at(long, wall),
            face.at(0, wall),
        ],
        (20, 18, 30),
        0.3,
    )


def _tofu_side(p: Painter, face: Face, long: float, wall: float) -> None:
    """The shaded end of a tofu workshop: boards below plaster between posts, a small high window
    of slats."""
    _pane(p, face, 0, long, 0, 0.3, TOFU_GRANITE)
    _pane(p, face, 0, long, 0.3, 1.0, TOFU_BOARD)
    for s in _air_steps(0.15, long - 0.15, round(long / 0.32)):
        _rod(p, face, (s, 0.32), (s, 0.98), 0.03, shade(TOFU_BOARD, 0.82))
    _pane(p, face, 0, long, 1.0, wall, TOFU_PLASTER)
    mid = long / 2
    _pane(p, face, mid - 0.6, mid + 0.6, 1.6, 2.2, TOFU_INSIDE)
    for s in _air_steps(mid - 0.55, mid + 0.55, 6):
        _rod(p, face, (s, 1.6), (s, 2.2), 0.05, TOFU_CEDAR)
    for s in (0.0, long):
        _rod(p, face, (s, 0.3), (s, wall), 0.18, TOFU_POST)
    _rod(p, face, (0, 2.5), (long, 2.5), 0.15, TOFU_POST)
    p.glaze(
        [face.at(0, wall - 0.4), face.at(long, wall - 0.4), face.at(long, wall), face.at(0, wall)],
        (20, 18, 30),
        0.25,
    )


def _tofu_gable_frame(p: Painter, face: Face, r: TfRoof) -> None:
    """The pale timber frame of a white gable: a tie beam, a king post and a little vent."""
    long = (r.v1 - r.v0) if r.along_u else (r.u1 - r.u0)
    mid = long / 2
    top = r.wall + r.rise - 0.3
    _rod(p, face, (0, r.wall + 0.05), (long, r.wall + 0.05), 0.16, TOFU_POST)
    _rod(p, face, (mid, r.wall), (mid, top), 0.14, TOFU_POST)
    _rod(
        p,
        face,
        (mid - long * 0.22, r.wall + r.rise * 0.42),
        (mid + long * 0.22, r.wall + r.rise * 0.42),
        0.1,
        TOFU_POST,
    )
    _pane(p, face, mid - 0.3, mid + 0.3, r.wall + r.rise * 0.5, r.wall + r.rise * 0.72, TOFU_INSIDE)


def _tofu_workshop(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    wall: float,
    plan: str,
    rng: random.Random,
) -> TfRoof:
    """A single-storey white tofu workshop with its front along u, under a hollowed roof of
    indigo-grey tiles running along u."""
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, TOFU_PLASTER))
    _tofu_side(p, Face(AIR_SITE, u1, v0, False), v1 - v0, wall)
    _tofu_front(p, Face(AIR_SITE, u0, v0, True), u1 - u0, wall, rng, plan)
    r = TfRoof(u0, u1, v0, v1, wall, 1.75, 0.75, 0.45, True, 0.3, 0.16)
    face = _tf_gable(p, r, TOFU_PLASTER)
    _tofu_gable_frame(p, face, r)
    _tf_slope(p, r, 1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, -1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, TOFU_RIDGE)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218))
    return r


def _tofu_tank(
    p: Painter, u0: float, u1: float, v0: float, v1: float, blocks: int, rng: random.Random
) -> None:
    """A wooden tank of cold water on a low stone footing with white blocks of tofu soaking in
    two rows in it."""
    high = 0.75
    _air_show(p, _air_block(u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, 0, 0.12, TOFU_STONE))
    _air_show(p, _air_block(u0, u1, v0, v1, 0.12, high, TOFU_CEDAR))
    face = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for f, long in ((face, u1 - u0), (side, v1 - v0)):
        for z in (0.3, 0.6):
            _rod(p, f, (0, z), (long, z), 0.06, (112, 86, 62))
    t = 0.09
    water = [
        (u0 + t, v0 + t, high - 0.06),
        (u1 - t, v0 + t, high - 0.06),
        (u1 - t, v1 - t, high - 0.06),
        (u0 + t, v1 - t, high - 0.06),
    ]
    p.polygon([_tf_at(*q) for q in water], TOFU_WATER)
    for _ in range(4):
        uu = rng.uniform(u0 + 0.2, u1 - 0.4)
        vv = rng.uniform(v0 + 0.15, v1 - 0.15)
        _bar(
            p,
            _tf_at(uu, vv, high - 0.06),
            _tf_at(uu + 0.3, vv, high - 0.06),
            0.03 * M,
            shade(TOFU_WATER, 1.3),
        )
    rows = 2
    per = max(1, blocks // rows)
    size = min(0.42, (u1 - u0) / per - 0.12)
    for row in reversed(range(rows)):
        vv = v0 + (v1 - v0) * (row + 0.5) / rows
        for k in range(per):
            uu = u0 + (u1 - u0) * (k + 0.5) / per
            _air_show(
                p,
                _air_block(
                    uu - size / 2,
                    uu + size / 2,
                    vv - size / 2,
                    vv + size / 2,
                    high - 0.1,
                    high + 0.04,
                    TOFU_WHITE,
                ),
            )
    _air_show(p, _air_block(u0, u1, v0, v0 + t, high - 0.02, high, shade(TOFU_CEDAR, 1.05)))


def _tofu_presses(p: Painter, u: float, v: float, stacks: int) -> None:
    """Wooden press boxes stacked in piles, a round grey stone weighting each pile."""
    box: RGB = (204, 170, 120)
    for k in range(stacks):
        uu = u + 0.75 * k
        tall = 3 - k % 2
        for j in range(tall):
            z = j * 0.2
            _air_show(
                p,
                _air_block(
                    uu, uu + 0.6, v, v + 0.42, z, z + 0.18, box if j % 2 else shade(box, 0.94)
                ),
            )
            _bar(
                p, _tf_at(uu, v, z + 0.05), _tf_at(uu + 0.6, v, z + 0.05), 0.04 * M, shade(box, 0.7)
            )
        _air_show(
            p,
            _air_block(
                uu + 0.08,
                uu + 0.52,
                v + 0.06,
                v + 0.36,
                tall * 0.2,
                tall * 0.2 + 0.05,
                shade(box, 1.08),
            ),
        )
        x, y = _tf_at(uu + 0.3, v + 0.21, tall * 0.2 + 0.05)
        p.blob(x - 0.2 * M, y - 0.22 * M, x + 0.2 * M, y + 0.06 * M, TOFU_STONE)
        p.blob(x - 0.14 * M, y - 0.2 * M, x + 0.02 * M, y - 0.08 * M, shade(TOFU_STONE, 1.2))


def _tofu_hearth(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A white-plastered hearth 2 m square with an iron cauldron of soy milk set in it, the fire
    glowing in its stoke hole."""
    _air_show(p, _air_block(u - 0.95, u + 0.95, v - 0.85, v + 0.85, 0, 0.85, TOFU_PLASTER))
    face = Face(AIR_SITE, u - 0.95, v - 0.85, True)
    _pane(p, face, 0, 1.9, 0, 0.18, TOFU_GRANITE)
    _pane(p, face, 0.6, 1.3, 0.12, 0.58, (40, 30, 28))
    x, y = face.at(0.95, 0.3, 0.01)
    p.soft([(x - 0.45 * M, y - 0.3 * M, x + 0.45 * M, y + 0.25 * M)], TOFU_FIRE, 0.9, 0.08)
    p.blob(x - 0.2 * M, y - 0.12 * M, x + 0.2 * M, y + 0.14 * M, (255, 226, 140))
    _rod(p, face, (0.55, 0.6), (1.35, 0.6), 0.08, (120, 112, 104))
    cx, cy = _tf_at(u + 0.05, v, 0.85)
    r = 0.72 * M
    p.ellipse(cx - r * 1.414, cy - r * 0.707, cx + r * 1.414, cy + r * 0.707, TOFU_IRON)
    p.ellipse(cx - r * 1.25, cy - r * 0.6, cx + r * 1.25, cy + r * 0.62, TOFU_SOY_MILK)
    p.blob(cx - r * 0.9, cy - r * 0.35, cx + r * 0.2, cy + r * 0.1, (252, 248, 232))
    for _ in range(5):
        fx, fy = cx + rng.uniform(-0.8, 0.8) * r, cy + rng.uniform(-0.3, 0.3) * r
        p.blob(fx - 0.08 * M, fy - 0.05 * M, fx + 0.08 * M, fy + 0.05 * M, (232, 220, 188))


def _tofu_hood(p: Painter, u: float, v: float, rng: random.Random) -> list[P3]:
    """The little hood over a hearth: four pale posts carrying a pyramid of indigo-grey tiles,
    a raised vent at its peak; the hearth and its cauldron under it. Returns its corners for its
    shadow."""
    h = 2.95
    a = 1.08
    posts = [(u - a, v - a), (u + a, v - a), (u + a, v + a), (u - a, v + a)]
    for pu, pv in (posts[3], posts[2]):
        _air_show(p, _air_block(pu - 0.08, pu + 0.08, pv - 0.08, pv + 0.08, 0, h, TOFU_POST))
    _tofu_hearth(p, u, v, rng)
    for pu, pv in (posts[0], posts[1]):
        _air_show(p, _air_block(pu - 0.08, pu + 0.08, pv - 0.08, pv + 0.08, 0, h, TOFU_POST))
    o = 0.38
    rim = [
        (u - a - o, v - a - o, h - 0.1),
        (u + a + o, v - a - o, h - 0.1),
        (u + a + o, v + a + o, h - 0.1),
        (u - a - o, v + a + o, h - 0.1),
    ]
    peak = 1.05
    neck = 0.36
    tops = [
        (u - neck, v - neck, h + peak),
        (u + neck, v - neck, h + peak),
        (u + neck, v + neck, h + peak),
        (u - neck, v + neck, h + peak),
    ]
    _air_show(
        p, _air_block(u - a - 0.1, u + a + 0.1, v - a - 0.1, v - a + 0.1, h - 0.22, h, TOFU_TIMBER)
    )
    _air_show(
        p, _air_block(u + a - 0.1, u + a + 0.1, v - a - 0.1, v + a + 0.1, h - 0.22, h, TOFU_TIMBER)
    )
    inside = (u, v, h - 1.0)
    facets = [
        Facet((rim[k], rim[(k + 1) % 4], tops[(k + 1) % 4], tops[k]), TOFU_ROOF, inside)
        for k in range(4)
    ]
    _air_show(p, facets)
    for k in (0, 1):
        q0, q1, t0, t1 = rim[k], rim[(k + 1) % 4], tops[k], tops[(k + 1) % 4]
        for f in _air_steps(0, 1, 9)[1:-1]:
            a0 = (q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f, q0[2])
            b0 = (t0[0] + (t1[0] - t0[0]) * f, t0[1] + (t1[1] - t0[1]) * f, t0[2])
            _bar(p, _tf_at(*a0), _tf_at(*b0), 0.05 * M, shade(TOFU_ROOF, 0.74 if k == 0 else 0.6))
        _bar(p, _tf_at(*q0), _tf_at(*q1), 0.12 * M, shade(TOFU_ROOF, 0.5))
    for k in range(4):
        _bar(p, _tf_at(*rim[k]), _tf_at(*tops[k]), 0.1 * M, TOFU_RIDGE)
    vent = _air_block(
        u - neck + 0.05,
        u + neck - 0.05,
        v - neck + 0.05,
        v + neck - 0.05,
        h + peak,
        h + peak + 0.35,
        TOFU_INSIDE,
    )
    _air_show(p, vent)
    cap_r = 0.62
    cz = h + peak + 0.35
    cap = [
        (u - cap_r, v - cap_r, cz),
        (u + cap_r, v - cap_r, cz),
        (u + cap_r, v + cap_r, cz),
        (u - cap_r, v + cap_r, cz),
    ]
    ctop = (u, v, cz + 0.45)
    _air_show(
        p, [Facet((cap[k], cap[(k + 1) % 4], ctop), TOFU_ROOF, (u, v, cz - 0.5)) for k in range(4)]
    )
    return [*rim, *tops]


def _tofu_well(p: Painter, u: float, v: float) -> None:
    """A round well of granite with a timber frame over it, a pulley and a wooden bucket."""
    _air_show(p, _air_prism(u, v, 0, 0.7, 0.62, 0.62, 14, TOFU_GRANITE))
    x, y = _tf_at(u, v, 0.7)
    p.ellipse(
        x - 0.5 * M * 1.4, y - 0.5 * M * 0.7, x + 0.5 * M * 1.4, y + 0.5 * M * 0.7, (40, 52, 64)
    )
    for dv in (-0.7, 0.7):
        _air_show(
            p, _air_block(u - 0.06, u + 0.06, v + dv - 0.06, v + dv + 0.06, 0, 2.1, TOFU_POST)
        )
    _air_show(p, _air_block(u - 0.07, u + 0.07, v - 0.85, v + 0.85, 2.0, 2.15, TOFU_TIMBER))
    px, py = _tf_at(u, v, 1.95)
    p.ellipse(px - 0.16 * M, py - 0.16 * M, px + 0.16 * M, py + 0.16 * M, (90, 84, 78))
    _bar(p, (px, py), _tf_at(u - 0.2, v - 0.35, 0.9), 0.03 * M, (70, 60, 50))
    _air_show(p, _air_prism(u - 0.2, v - 0.35, 0.62, 0.95, 0.2, 0.22, 10, TOFU_CEDAR))


def _tofu_carrier(p: Painter, u: float, v: float) -> None:
    """A tofu seller in an indigo coat and a straw hat, a pole over his shoulder with a wooden
    tub of tofu in water hung from each end."""
    _tf_person(p, u, v, TOFU_INDIGO, (64, 60, 66), hat=(214, 186, 120))
    for du in (-0.95, 0.95):
        tu, tv = u + du, v + du * 0.15
        top = _tf_at(u + du * 0.95, v + du * 0.14, 1.45)
        _bar(p, top, _tf_at(tu, tv, 0.62), 0.025 * M, (90, 74, 56))
        _air_show(p, _air_prism(tu, tv, 0.2, 0.6, 0.3, 0.33, 12, TOFU_CEDAR))
        x, y = _tf_at(tu, tv, 0.6)
        p.ellipse(x - 0.42 * M, y - 0.21 * M, x + 0.42 * M, y + 0.21 * M, TOFU_WATER)
        p.rect(x - 0.12 * M, y - 0.1 * M, x + 0.1 * M, y + 0.02 * M, TOFU_WHITE)
    _bar(
        p,
        _tf_at(u - 1.0, v - 0.15, 1.48),
        _tf_at(u + 1.0, v + 0.15, 1.48),
        0.07 * M,
        (176, 150, 96),
    )


def _tofu_beans(p: Painter, u: float, v: float) -> None:
    """A shallow round basket heaped with pale yellow soybeans."""
    _air_show(p, _air_prism(u, v, 0, 0.25, 0.45, 0.5, 14, (170, 136, 84)))
    x, y = _tf_at(u, v, 0.25)
    p.ellipse(x - 0.66 * M, y - 0.33 * M, x + 0.66 * M, y + 0.33 * M, (226, 204, 132))
    p.blob(x - 0.4 * M, y - 0.3 * M, x + 0.25 * M, y + 0.05 * M, (240, 222, 156))


def _tofu_cloths(p: Painter, u0: float, u1: float, v: float, high: float = 1.9) -> None:
    """A bamboo pole on two forked posts with the white cotton cloths soy milk is strained
    through hung over it to dry."""
    pole: RGB = (176, 168, 96)
    for u in (u0, u1):
        _air_show(p, _air_block(u - 0.05, u + 0.05, v - 0.05, v + 0.05, 0, high, TOFU_POST))
    _bar(p, _tf_at(u0 - 0.2, v, high), _tf_at(u1 + 0.2, v, high), 0.08 * M, pole)
    n = max(2, round((u1 - u0) / 0.75))
    face = Face(AIR_SITE, u0, v, True)
    for k in range(n):
        s0 = (u1 - u0) * k / n + 0.06
        s1 = (u1 - u0) * (k + 1) / n - 0.06
        drop = high - 0.75 - 0.12 * (k % 2)
        colour = TOFU_WHITE if k % 3 else (226, 232, 240)
        _pane(p, face, s0, s1, drop, high - 0.03, colour, o=0.04)
        _pane(p, face, s0, s1, drop, drop + 0.08, shade(colour, 0.86), o=0.04)


def tofu_maker() -> Sprite:
    """A small white Japanese tofu workshop of pale timber under a hollowed roof of silver-grey
    tiles, its open front hung with an indigo noren marked with a white block of tofu; before
    its corner an iron cauldron of soy milk steams on a white hearth under a little tiled hood;
    before it white blocks of tofu soak in two wooden tanks of water, press boxes stand weighted
    with stones, a worker in a white coat and indigo apron tends the tanks and a seller sets off
    with two tubs on his pole; straw bales of soybeans are stacked by the wall, the straining
    cloths dry on a pole and a well stands in the yard."""
    rng = random.Random(11)
    p = Painter(44, 40, (22, 26))
    yard = [(14.4, 16.4), (32.6, 16.4), (33.2, 20.0), (31.0, 29.6), (16.6, 30.0), (14.0, 25.0)]
    _tf_yard(p, yard, "earth", 11)
    for su, sv in ((20.8, 22.0), (20.6, 21.0), (20.9, 20.0), (20.7, 19.0)):
        x, y = _tf_at(su, sv)
        p.blob(x - 0.42 * M, y - 0.22 * M, x + 0.42 * M, y + 0.26 * M, shade(TOFU_STONE, 0.85))
        p.blob(x - 0.42 * M, y - 0.27 * M, x + 0.42 * M, y + 0.18 * M, (176, 172, 164))
    hood = (29.9, 19.9)
    house = (17.6, 27.4, 23.2, 28.8)
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*house, 0, 4.9),
            _tf_cube(hood[0] - 1.8, hood[0] + 1.8, hood[1] - 1.8, hood[1] + 1.8, 2.5, 3.8),
            _tf_cube(17.6, 21.0, 19.8, 21.4, 0, 0.75),
            _tf_cube(21.6, 25.0, 19.8, 21.4, 0, 0.75),
        ],
        0.3,
    )
    _tofu_cloths(p, 28.4, 30.6, 26.4)
    for bu, bv, bz in (
        (16.2, 23.6, 0),
        (16.2, 24.6, 0),
        (16.2, 25.6, 0),
        (16.2, 24.1, 0.58),
        (16.2, 25.1, 0.58),
    ):
        _tf_tawara(p, bu, bv, bz, along_v=False, long=0.95)
    _tofu_workshop(p, *house, 3.3, "owd", rng)
    _tofu_beans(p, 16.9, 22.2)
    _tofu_well(p, 15.8, 19.4)
    _tofu_tank(p, 17.6, 21.0, 19.8, 21.4, 8, rng)
    _tofu_tank(p, 21.6, 25.0, 19.8, 21.4, 8, rng)
    for k in range(4):
        _air_show(
            p,
            _air_block(
                31.5, 32.2, 18.8 + 0.3 * k, 19.05 + 0.3 * k, 0, 0.5 + 0.1 * k, (150, 112, 74)
            ),
        )
    _tofu_hood(p, hood[0], hood[1], rng)
    _tofu_presses(p, 25.6, 18.2, 3)
    _tf_person(
        p, 21.2, 18.8, (238, 236, 230), (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250)
    )
    _tofu_carrier(p, 25.0, 16.2)
    _tf_steam(p, hood[0], hood[1], 4.4, 8.5, 3.8, rng, 0.35)
    _tf_steam(p, hood[0] - 1.5, hood[1] - 1.3, 2.3, 2.0, 1.4, random.Random(4), 0.2, 0.6)
    return p.sprite()


TOFU_NAMAKO: RGB = (96, 102, 112)


def _tf_diagonals(
    s0: float, s1: float, z0: float, z1: float, step: float
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """The segments of lines at 45 degrees both ways `step` apart across the patch s0..s1 by
    z0..z1 on a wall, each as its two ends (s, z)."""
    out = []
    for sign in (1, -1):
        c = s0 - (z1 - z0) - step
        while c < s1 + (z1 - z0) + step:
            ends = []
            for z in (z0, z1):
                s = c + sign * (z - z0) if sign > 0 else c + (z1 - z)
                ends.append((s, z))
            (sa, za), (sb, zb) = ends
            if sb != sa:
                _lo, _hi = sorted((sa, sb))
                ta = max(0.0, (s0 - sa) / (sb - sa)) if sb > sa else max(0.0, (s1 - sa) / (sb - sa))
                tb = min(1.0, (s1 - sa) / (sb - sa)) if sb > sa else min(1.0, (s0 - sa) / (sb - sa))
                if ta < tb:
                    out.append(
                        (
                            (sa + (sb - sa) * ta, za + (zb - za) * ta),
                            (sa + (sb - sa) * tb, za + (zb - za) * tb),
                        )
                    )
            c += step
    return out


def _tofu_namako(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A band of namako plaster: square grey tiles set on the diagonal with the raised white
    plaster of their joints in a lattice over them."""
    _pane(p, face, s0, s1, z0, z1, TOFU_NAMAKO)
    for a, b in _tf_diagonals(s0, s1, z0, z1, 0.42):
        _rod(p, face, a, b, 0.07, (236, 236, 230), 0.01)
    _rod(p, face, (s0, z1), (s1, z1), 0.12, TOFU_PLASTER, 0.03)


def _tofu_mushiko(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A slatted window of the upper floor: thick white plaster bars over a dark opening."""
    _pane(p, face, s0, s1, z0, z1, TOFU_INSIDE)
    n = max(3, round((s1 - s0) / 0.22))
    for s in _air_steps(s0 + 0.06, s1 - 0.06, n):
        _rod(p, face, (s, z0), (s, z1), 0.11, (238, 236, 228), 0.02)
    _rod(p, face, (s0 - 0.05, z0), (s1 + 0.05, z0), 0.08, (226, 224, 216), 0.03)


def _tofu_pent(p: Painter, u0: float, u1: float, v0: float, z: float, out: float) -> None:
    """A pent roof of silver tiles over a ground-floor front, from the wall at `z` reaching `out`
    over the street."""
    drop = out * 0.5
    q = [
        (u0 - 0.2, v0, z),
        (u1 + 0.2, v0, z),
        (u1 + 0.2, v0 - out, z - drop),
        (u0 - 0.2, v0 - out, z - drop),
    ]
    _air_show(p, [Facet(tuple(q), TOFU_ROOF, ((u0 + u1) / 2, v0 + 1, z - 1))])
    n = round((u1 - u0 + 0.4) / 0.3)
    for k in range(1, n):
        f = k / n
        a = (q[0][0] + (q[1][0] - q[0][0]) * f, v0, z)
        b = (a[0], v0 - out, z - drop)
        _bar(p, _tf_at(*a), _tf_at(*b), 0.06 * M, shade(TOFU_ROOF, 0.78))
    _bar(p, _tf_at(*q[3]), _tf_at(*q[2]), 0.14 * M, shade(TOFU_ROOF, 0.55))
    side = [
        (u1 + 0.2, v0, z),
        (u1 + 0.2, v0 - out, z - drop),
        (u1 + 0.2, v0 - out, z - drop - 0.16),
        (u1 + 0.2, v0, z - 0.16),
    ]
    p.polygon([_tf_at(*c) for c in side], shade(TOFU_ROOF, 0.6))
    _bar(
        p,
        _tf_at(u0 - 0.2, v0 - 0.02, z + 0.02),
        _tf_at(u1 + 0.2, v0 - 0.02, z + 0.02),
        0.1 * M,
        TOFU_RIDGE,
    )


def _tofu_upper(
    p: Painter, face: Face, long: float, low: float, high: float, windows: Sequence[float]
) -> None:
    """The plastered upper floor of a wall from `low` to `high`, a beam along its foot and slatted
    windows centred at `windows` along it."""
    _rod(p, face, (0, low + 0.05), (long, low + 0.05), 0.2, TOFU_POST)
    for s in windows:
        _tofu_mushiko(p, face, s - 0.75, s + 0.75, low + 0.75, low + 1.75)
    p.glaze(
        [face.at(0, high - 0.5), face.at(long, high - 0.5), face.at(long, high), face.at(0, high)],
        (20, 18, 30),
        0.25,
    )


def _tofu_machiya(
    p: Painter, u0: float, u1: float, v0: float, v1: float, plan: str, rng: random.Random
) -> TfRoof:
    """A two-storey white town workshop with its shop front along u under a pent roof, slatted
    windows in its plastered upper floor and a hollowed roof of silver tiles over all."""
    low, high = 3.2, 5.9
    _air_show(p, _air_block(u0, u1, v0, v1, 0, high, TOFU_PLASTER))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    _tofu_side(p, side, v1 - v0, low)
    _tofu_upper(p, side, v1 - v0, low, high, [(v1 - v0) / 2])
    _tofu_front(p, front, u1 - u0, low, rng, plan)
    bays = len(plan)
    step = (u1 - u0) / bays
    _tofu_upper(p, front, u1 - u0, low, high, [step * (k + 0.5) for k in range(bays) if k % 2 == 0])
    for k in range(bays + 1):
        _rod(p, front, (k * step, low), (k * step, high), 0.16, TOFU_POST)
    for s in (0.0, v1 - v0):
        _rod(p, side, (s, low), (s, high), 0.16, TOFU_POST)
    _tofu_pent(p, u0, u1, v0, low + 0.55, 1.1)
    r = TfRoof(u0, u1, v0, v1, high, 1.9, 0.8, 0.5, True, 0.3, 0.16)
    face = _tf_gable(p, r, TOFU_PLASTER)
    _tofu_gable_frame(p, face, r)
    _tf_slope(p, r, 1, shade(TOFU_ROOF, 0.95), None, 14)
    _tf_slope(p, r, -1, TOFU_ROOF, 0.3, 14)
    _tf_verges(p, r, TOFU_RIDGE)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218), 0.6)
    return r


def _tofu_kura(p: Painter, u0: float, u1: float, v0: float, v1: float, wall: float) -> None:
    """A white storehouse for the beans, its gable to the front: namako plaster round its foot,
    its thick plastered doors folded open on a dark doorway, a shuttered window high in its
    gable, under a heavy roof of silver tiles with thick white verges."""
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, TOFU_PLASTER))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.35, TOFU_GRANITE)
        _tofu_namako(p, face, 0, long, 0.35, 1.7)
        _rod(p, face, (0, wall - 0.25), (long, wall - 0.25), 0.16, (230, 228, 220), 0.06)
    mid = (u1 - u0) / 2
    _pane(p, front, mid - 0.7, mid + 0.7, 0.35, 2.4, (40, 34, 32))
    _pane(p, front, mid - 0.55, mid + 0.55, 0.35, 2.2, shade(TOFU_BOARD, 0.8))
    for s in _air_steps(mid - 0.5, mid + 0.5, 5):
        _rod(p, front, (s, 0.4), (s, 2.15), 0.05, TOFU_TIMBER)
    for sgn in (-1, 1):
        a = mid + sgn * 0.72
        b = mid + sgn * 1.38
        _pane(p, front, min(a, b), max(a, b), 0.35, 2.45, (234, 232, 224), o=0.2 + 0.1 * (sgn > 0))
        _pane(p, front, min(a, b), max(a, b), 0.35, 0.6, TOFU_NAMAKO, o=0.21 + 0.1 * (sgn > 0))
    _pane(p, front, mid - 0.95, mid + 0.95, 2.45, 2.7, (230, 228, 220), o=0.25)
    sm = (v1 - v0) / 2
    _pane(p, side, sm - 0.4, sm + 0.4, wall - 1.5, wall - 0.8, (40, 34, 32))
    _pane(p, side, sm + 0.42, sm + 0.9, wall - 1.55, wall - 0.75, (234, 232, 224), o=0.1)
    r = TfRoof(u0, u1, v0, v1, wall, 1.8, 0.5, 0.55, False, 0.2, 0.12)
    gable = _tf_gable(p, r, TOFU_PLASTER, far=False)
    gm = (u1 - u0) / 2
    _pane(p, gable, gm - 0.35, gm + 0.35, wall + 0.35, wall + 0.95, (40, 34, 32))
    _pane(p, gable, gm - 0.75, gm - 0.38, wall + 0.3, wall + 1.0, (234, 232, 224), o=0.08)
    _pane(p, gable, gm + 0.38, gm + 0.75, wall + 0.3, wall + 1.0, (234, 232, 224), o=0.08)
    _tf_slope(p, r, -1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, 1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, (236, 234, 226), far=False, wide=0.3)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218), 0.7)


def _tofu_hearth_shed(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    hearths: Sequence[float],
    rng: random.Random,
) -> TfRoof:
    """An open shed on pale posts over a row of white hearths, each with its cauldron of soy
    milk, under a roof of silver tiles with a louvred vent along its ridge."""
    h = 3.5
    back = [(u, v1) for u in _air_steps(u0, u1, 2)] + [(u0, (v0 + v1) / 2)]
    front = [(u, v0) for u in _air_steps(u0, u1, 2)] + [(u1, (v0 + v1) / 2)]
    for pu, pv in back:
        _air_show(p, _air_block(pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09, 0, h, TOFU_POST))
    vm = v0 + 1.1
    for hu in hearths:
        _tofu_hearth(p, hu, vm, rng)
    for pu, pv in front:
        _air_show(p, _air_block(pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09, 0, h, TOFU_POST))
    _air_show(p, _air_block(u0 - 0.1, u1 + 0.1, v0 - 0.12, v0 + 0.12, h - 0.25, h, TOFU_TIMBER))
    _air_show(p, _air_block(u1 - 0.12, u1 + 0.12, v0 - 0.1, v1 + 0.1, h - 0.25, h, TOFU_TIMBER))
    r = TfRoof(u0, u1, v0, v1, h, 1.3, 0.45, 0.4, True, 0.25, 0.12)
    face, pts = _tf_gable_points(r, True)
    long = v1 - v0
    outline = [(0.0, h), (long, h)] + pts[::-1]
    p.polygon([face.at(s, z) for s, z in outline], face.tone(TOFU_BOARD))
    for s in _air_steps(0.2, long - 0.2, round(long / 0.3)):
        _rod(p, face, (s, h), (s, h + 1.2), 0.03, shade(TOFU_BOARD, 0.8))
    _rod(p, face, (0, h + 0.05), (long, h + 0.05), 0.14, TOFU_POST)
    _tf_slope(p, r, 1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, -1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, TOFU_RIDGE)
    ridge = r.wall + r.rise
    um = (r.v0 + r.v1) / 2
    a, b = u0 + 1.0, u1 - 1.0
    _air_show(p, _air_block(a, b, um - 0.4, um + 0.4, ridge - 0.25, ridge + 0.5, TOFU_INSIDE))
    vent = Face(AIR_SITE, a, um - 0.4, True)
    for s in _air_steps(0.1, b - a - 0.1, round((b - a) / 0.25)):
        _rod(p, vent, (s, ridge - 0.2), (s, ridge + 0.48), 0.07, TOFU_CEDAR)
    cap = TfRoof(a, b, um - 0.4, um + 0.4, ridge + 0.5, 0.45, 0.35, 0.2, True, 0.1, 0.05)
    _tf_slope(p, cap, 1, shade(TOFU_ROOF, 0.95), None, 6)
    _tf_slope(p, cap, -1, TOFU_ROOF, 0.3, 6)
    _tf_ridge(p, cap, TOFU_RIDGE, None, 0.25)
    return r


def _tf_cart(
    p: Painter,
    u: float,
    v: float,
    load: str,
    rng: random.Random,
    wood: RGB = (176, 140, 96),
) -> None:
    """A two-wheeled handcart along u at (u, v): a bed of planks on two big spoked wheels, its
    shafts reaching forward, loaded with `load`: 't' tubs of tofu, 'c' fish crates, 'b' barrels,
    'f' bundles of dried fish."""
    r = 0.55
    _tf_wheel(p, u, v + 0.62, r, wood)
    _air_show(p, _air_block(u - 1.1, u + 0.9, v - 0.5, v + 0.5, 0.62, 0.74, wood))
    for side in (-0.42, 0.42):
        _bar(
            p,
            _tf_at(u - 1.1, v + side, 0.68),
            _tf_at(u - 2.3, v + side * 0.8, 0.55),
            0.07 * M,
            shade(wood, 0.8),
        )
    _bar(
        p,
        _tf_at(u - 2.3, v - 0.34, 0.55),
        _tf_at(u - 2.3, v + 0.34, 0.55),
        0.07 * M,
        shade(wood, 0.8),
    )
    z = 0.74
    if load == "t":
        for du, dv in ((0.45, 0.2), (-0.35, 0.2), (0.45, -0.2), (-0.35, -0.2)):
            _air_show(p, _air_prism(u + du, v + dv, z, z + 0.35, 0.27, 0.3, 12, TOFU_CEDAR))
            x, y = _tf_at(u + du, v + dv, z + 0.35)
            p.ellipse(x - 0.4 * M, y - 0.2 * M, x + 0.4 * M, y + 0.2 * M, TOFU_WATER)
            p.rect(x - 0.12 * M, y - 0.1 * M, x + 0.1 * M, y + 0.02 * M, TOFU_WHITE)
    elif load == "c":
        for du, dz in ((-0.5, 0), (0.4, 0), (-0.05, 0.42)):
            _air_show(
                p,
                _air_block(
                    u + du - 0.42,
                    u + du + 0.42,
                    v - 0.4,
                    v + 0.4,
                    z + dz,
                    z + dz + 0.4,
                    (196, 162, 112),
                ),
            )
            f = Face(AIR_SITE, u + du - 0.42, v - 0.4, True)
            _rod(p, f, (0, z + dz + 0.2), (0.84, z + dz + 0.2), 0.05, (150, 116, 76))
    elif load == "b":
        for du in (-0.45, 0.45):
            _air_show(p, _air_prism(u + du, v, z, z + 0.8, 0.3, 0.3, 12, (150, 110, 70)))
            x, y = _tf_at(u + du, v, z + 0.8)
            p.ellipse(x - 0.42 * M, y - 0.21 * M, x + 0.42 * M, y + 0.21 * M, (244, 244, 240))
    _tf_wheel(p, u, v - 0.62, r, wood)


def _tf_wheel(p: Painter, u: float, v: float, r: float, wood: RGB) -> None:
    """A big wooden cart wheel standing upright across v at (u, v), its rim, spokes and hub."""
    rim = [
        _tf_at(u + r * math.cos(a), v, r + r * math.sin(a)) for a in _air_steps(0, 2 * math.pi, 20)
    ]
    inner = [
        _tf_at(u + r * 0.82 * math.cos(a), v, r + r * 0.82 * math.sin(a))
        for a in _air_steps(0, 2 * math.pi, 20)
    ]
    for a, b in pairwise(rim):
        _bar(p, a, b, 0.11 * M, shade(wood, 0.62))
    for a, b in pairwise(inner):
        _bar(p, a, b, 0.05 * M, shade(wood, 0.85))
    for k in range(8):
        t = math.pi * k / 4
        _bar(
            p,
            _tf_at(u, v, r),
            _tf_at(u + r * 0.85 * math.cos(t), v, r + r * 0.85 * math.sin(t)),
            0.05 * M,
            wood,
        )
    x, y = _tf_at(u, v, r)
    p.ellipse(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, shade(wood, 0.6))


def big_tofu_maker() -> Sprite:
    """A big tofu maker: a two-storey white town workshop with a pent roof of silver tiles over
    its open front and slatted windows above, four wooden tanks of tofu in water before it, an
    open hearth shed of two steaming cauldrons beside it with a louvred vent along its ridge,
    and a white storehouse for the beans with namako walls behind; straw bales of soybeans at
    its door, the straining cloths drying on poles, a well, a handcart of tubs of tofu and the
    workers about the yard."""
    rng = random.Random(21)
    p = Painter(64, 56, (32, 36))
    yard = [(5.6, 13.4), (36.4, 13.0), (38.4, 17.0), (36.0, 33.6), (12.0, 33.8), (5.0, 26.0)]
    _tf_yard(p, yard, "earth", 21)
    house = (10.6, 26.6, 23.6, 30.4)
    kura = (28.6, 33.4, 26.4, 31.6)
    shed = (28.4, 35.0, 15.6, 20.2)
    for k in range(7):
        x, y = _tf_at(15.0, 22.6 - 1.0 * k)
        p.blob(x - 0.45 * M, y - 0.24 * M, x + 0.45 * M, y + 0.26 * M, shade(TOFU_STONE, 0.85))
        p.blob(x - 0.45 * M, y - 0.29 * M, x + 0.45 * M, y + 0.2 * M, (178, 174, 166))
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*house, 0, 7.6),
            _tf_cube(*kura, 0, 7.6),
            _tf_cube(*shed, 3.4, 4.8),
            _tf_cube(10.8, 26.4, 19.4, 21.0, 0, 0.75),
        ],
        0.3,
    )
    _tofu_cloths(p, 6.4, 9.4, 25.4)
    _tofu_cloths(p, 6.0, 9.0, 23.2)
    _tofu_machiya(p, *house, "owowdw", rng)
    _tofu_kura(p, *kura, 5.6)
    for bu, bv, bz in (
        (27.6, 24.2, 0),
        (27.6, 25.2, 0),
        (28.6, 24.2, 0),
        (28.6, 25.2, 0),
        (27.6, 24.7, 0.58),
        (28.6, 24.7, 0.58),
        (30.2, 24.9, 0),
    ):
        _tf_tawara(p, bu, bv, bz, along_v=True, long=0.95)
    _tofu_well(p, 8.2, 18.4)
    _tofu_beans(p, 9.8, 21.4)
    for k, (tu, tv) in enumerate(((7.0, 20.6), (7.0, 21.4), (7.6, 21.0))):
        _air_show(
            p,
            _air_prism(tu, tv, 0.36 * (k == 2), 0.36 * (k == 2) + 0.36, 0.3, 0.33, 12, TOFU_CEDAR),
        )
    for u in (10.8, 14.8, 18.8, 22.8):
        _tofu_tank(p, u, u + 3.4, 19.4, 21.0, 8, rng)
    _tofu_presses(p, 24.4, 17.6, 3)
    for k in range(5):
        _air_show(
            p,
            _air_block(
                36.0, 36.8, 15.8 + 0.4 * k, 16.15 + 0.4 * k, 0, 0.9 - 0.08 * k, (150, 112, 74)
            ),
        )
    _tofu_hearth_shed(p, *shed, (30.2, 33.2), rng)
    _tf_person(
        p, 17.0, 18.6, (238, 236, 230), (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250)
    )
    _tf_person(
        p, 21.4, 18.4, (238, 236, 230), (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250)
    )
    _tf_person(
        p, 31.6, 14.6, (238, 236, 230), (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250)
    )
    _tf_person(p, 29.2, 23.6, (214, 196, 150), (90, 80, 70), hat=(214, 186, 120))
    _tf_cart(p, 23.0, 14.6, "t", rng)
    _tofu_carrier(p, 12.4, 14.6)
    um = (shed[2] + shed[3]) / 2
    _tf_steam(p, 30.6, um, 5.6, 9.0, 4.0, rng, 0.35)
    _tf_steam(p, 33.0, um, 5.6, 7.0, 3.2, random.Random(5), 0.3, 0.8)
    for hu in (30.2, 33.2):
        _tf_steam(p, hu, shed[2] - 0.6, 2.4, 1.6, 1.4, random.Random(int(hu)), 0.2, 0.5)
    return p.sprite()


@dataclass(frozen=True)
class TfHipGable:
    """A hip-and-gable roof over walls on u0..u1, v0..v1 standing `wall` high, its ridge along u:
    the eaves reach `eave` out all round at a pitch of `pitch`, hipped slopes rise at both ends
    to small gables `gable` metres over the wall tops."""

    u0: float
    u1: float
    v0: float
    v1: float
    wall: float
    pitch: float = 0.6
    eave: float = 1.1
    gable: float = 1.2

    def parts(self) -> dict[str, list[P3]]:
        k, e = self.pitch, self.eave
        ze = self.wall - e * k
        vm = (self.v0 + self.v1) / 2
        zr = self.wall + k * (vm - self.v0)
        zg = self.wall + self.gable
        run = (zg - ze) / k
        ua, ub = self.u0 - e + run, self.u1 + e - run
        va, vb = self.v0 - e + run, self.v1 + e - run
        e0, e1 = (self.u0 - e, self.v0 - e, ze), (self.u1 + e, self.v0 - e, ze)
        e2, e3 = (self.u1 + e, self.v1 + e, ze), (self.u0 - e, self.v1 + e, ze)
        return {
            "front": [e0, e1, (ub, va, zg), (ub + 0.35, vm, zr), (ua - 0.35, vm, zr), (ua, va, zg)],
            "back": [e3, e2, (ub, vb, zg), (ub + 0.35, vm, zr), (ua - 0.35, vm, zr), (ua, vb, zg)],
            "near_hip": [e1, e2, (ub, vb, zg), (ub, va, zg)],
            "far_hip": [e0, e3, (ua, vb, zg), (ua, va, zg)],
            "gable": [(ub, va, zg), (ub, vb, zg), (ub, vm, zr)],
            "ridge": [(ua - 0.35, vm, zr), (ub + 0.35, vm, zr)],
        }


def _tofu_hip_gable(p: Painter, r: TfHipGable) -> None:
    """A hip-and-gable roof of silver tiles, its little gable white with a lattice of pale
    timber, courses of tiles down its front slope and hips, and a heavy ridge."""
    parts = r.parts()
    inside = ((r.u0 + r.u1) / 2, (r.v0 + r.v1) / 2, r.wall - 2)
    _air_show(p, [Facet(tuple(parts["back"]), shade(TOFU_ROOF, 0.95), inside)])
    _air_show(p, [Facet(tuple(parts["far_hip"]), TOFU_ROOF, inside)])
    g = parts["gable"]
    face = Face(AIR_SITE, g[0][0], r.v0, False)
    p.polygon([_tf_at(*q) for q in g], face.tone(TOFU_PLASTER))
    a, b, top = g
    for f in _air_steps(0.15, 0.85, 8):
        v = a[1] + (b[1] - a[1]) * f
        zt = a[2] + (top[2] - a[2]) * (1 - abs(2 * f - 1))
        _bar(
            p,
            _tf_at(a[0], v, a[2] + 0.05),
            _tf_at(a[0], v, zt - 0.1),
            0.06 * M,
            face.tone(TOFU_POST),
        )
    _bar(p, _tf_at(*a), _tf_at(*b), 0.16 * M, face.tone(TOFU_POST))
    cx, cy = _tf_at(a[0], (a[1] + b[1]) / 2, (a[2] + top[2]) / 2 + 0.1)
    p.blob(cx - 0.3 * M, cy - 0.3 * M, cx + 0.3 * M, cy + 0.3 * M, (196, 170, 100))
    p.blob(cx - 0.2 * M, cy - 0.2 * M, cx + 0.2 * M, cy + 0.2 * M, face.tone(TOFU_PLASTER))
    for q0, q1 in ((top, a), (top, b)):
        _bar(
            p,
            _tf_at(q0[0] + 0.1, q0[1], q0[2] + 0.08),
            _tf_at(q1[0] + 0.1, q1[1], q1[2] + 0.02),
            0.22 * M,
            TOFU_RIDGE,
        )
    _air_show(p, [Facet(tuple(parts["near_hip"]), shade(TOFU_ROOF, 0.97), inside)])
    hip = parts["near_hip"]
    for f in _air_steps(0, 1, 12)[1:-1]:
        lo = (hip[0][0], hip[0][1] + (hip[1][1] - hip[0][1]) * f, hip[0][2])
        hv = hip[3][1] + (hip[2][1] - hip[3][1]) * f
        hi = (hip[3][0], hv, hip[3][2])
        if hip[3][1] <= hv <= hip[2][1]:
            _bar(p, _tf_at(*lo), _tf_at(*hi), 0.06 * M, shade(TOFU_ROOF, 0.62))
    _air_show(p, [Facet(tuple(parts["front"]), TOFU_ROOF, inside)])
    fr = parts["front"]
    n = round((fr[1][0] - fr[0][0]) / 0.32)
    for k in range(1, n):
        u = fr[0][0] + (fr[1][0] - fr[0][0]) * k / n
        lo = (u, fr[0][1], fr[0][2])
        if u < fr[5][0]:
            t = (u - fr[0][0]) / (fr[5][0] - fr[0][0])
            hi = (u, fr[0][1] + (fr[5][1] - fr[0][1]) * t, fr[0][2] + (fr[5][2] - fr[0][2]) * t)
        elif u > fr[2][0]:
            t = (fr[1][0] - u) / (fr[1][0] - fr[2][0])
            hi = (u, fr[1][1] + (fr[2][1] - fr[1][1]) * t, fr[1][2] + (fr[2][2] - fr[1][2]) * t)
        else:
            hi = (u, fr[3][1], fr[3][2])
        _bar(p, _tf_at(*lo), _tf_at(*hi), 0.06 * M, shade(TOFU_ROOF, 0.78))
    for q0, q1 in ((hip[0], hip[3]), (hip[1], hip[2]), (fr[0], fr[5])):
        _bar(
            p,
            _tf_at(q0[0], q0[1], q0[2] + 0.06),
            _tf_at(q1[0], q1[1], q1[2] + 0.06),
            0.2 * M,
            TOFU_RIDGE,
        )
    for q0, q1 in pairwise([fr[0], fr[1], hip[1]]):
        (x0, y0), (x1, y1) = _tf_at(*q0), _tf_at(*q1)
        _bar(
            p,
            (x0, y0 + 0.05 * M),
            (x1, y1 + 0.05 * M),
            0.16 * M,
            shade(TOFU_ROOF, 0.5),
        )
    ra, rb = parts["ridge"]
    vm = ra[1]
    _air_show(
        p, _air_block(ra[0], rb[0], vm - 0.25, vm + 0.25, ra[2] - 0.15, ra[2] + 0.35, TOFU_RIDGE)
    )
    _bar(
        p,
        _tf_at(ra[0], vm - 0.27, ra[2] - 0.12),
        _tf_at(rb[0], vm - 0.27, ra[2] - 0.12),
        0.08 * M,
        (226, 224, 218),
    )
    for u in (ra[0], rb[0]):
        _air_show(
            p,
            _air_block(
                u - 0.25,
                u + 0.25,
                vm - 0.32,
                vm + 0.32,
                ra[2] + 0.2,
                ra[2] + 1.0,
                shade(TOFU_RIDGE, 0.85),
            ),
        )


def _tofu_louvre(p: Painter, u0: float, u1: float, v: float, z: float) -> None:
    """A louvred lantern along a ridge from u0 to u1 at height `z`: slatted sides under a little
    roof of its own, where the steam of the cauldrons comes out."""
    _air_show(p, _air_block(u0, u1, v - 0.7, v + 0.7, z - 0.3, z + 0.95, TOFU_INSIDE))
    for face, long in (
        (Face(AIR_SITE, u0, v - 0.7, True), u1 - u0),
        (Face(AIR_SITE, u1, v - 0.7, False), 1.4),
    ):
        for s in _air_steps(0.08, long - 0.08, max(3, round(long / 0.24))):
            _rod(p, face, (s, z - 0.25), (s, z + 0.92), 0.08, TOFU_CEDAR)
        _rod(p, face, (0, z + 0.92), (long, z + 0.92), 0.12, TOFU_POST)
    cap = TfRoof(u0, u1, v - 0.7, v + 0.7, z + 0.95, 0.6, 0.45, 0.3, True, 0.15, 0.1)
    _tf_gable(p, cap, TOFU_PLASTER)
    _tf_slope(p, cap, 1, shade(TOFU_ROOF, 0.95), None, 8)
    _tf_slope(p, cap, -1, TOFU_ROOF, 0.3, 8)
    _tf_verges(p, cap, TOFU_RIDGE, wide=0.16)
    _tf_ridge(p, cap, TOFU_RIDGE, None, 0.35)


def _tofu_great_hall(
    p: Painter, u0: float, u1: float, v0: float, v1: float, plan: str, rng: random.Random
) -> TfHipGable:
    """The great white hall of a mega tofu works: a ground floor of shop bays under a long pent
    roof, a lofty plastered upper floor with slatted windows, a hip-and-gable roof of silver
    tiles and a louvred lantern along its ridge."""
    low, high = 3.4, 6.6
    _air_show(p, _air_block(u0, u1, v0, v1, 0, high, TOFU_PLASTER))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    _tofu_side(p, side, v1 - v0, low)
    _tofu_upper(p, side, v1 - v0, low, high, [(v1 - v0) * 0.3, (v1 - v0) * 0.7])
    _tofu_front(p, front, u1 - u0, low, rng, plan)
    bays = len(plan)
    step = (u1 - u0) / bays
    _tofu_upper(p, front, u1 - u0, low, high, [step * (k + 0.5) for k in range(bays)])
    for k in range(bays + 1):
        _rod(p, front, (k * step, low), (k * step, high), 0.18, TOFU_POST)
    for s in (0.0, v1 - v0):
        _rod(p, side, (s, low), (s, high), 0.18, TOFU_POST)
    _tofu_pent(p, u0, u1, v0, low + 0.6, 1.2)
    _tofu_pent_side(p, u1, v0, v1, low + 0.6, 1.2)
    r = TfHipGable(u0, u1, v0, v1, high, 0.74, 1.2, 0.55)
    _tofu_hip_gable(p, r)
    ra, _rb = r.parts()["ridge"]
    _tofu_louvre(p, u0 + 4.0, u1 - 4.0, ra[1], ra[2] + 0.2)
    return r


def _tofu_pent_side(p: Painter, u1: float, v0: float, v1: float, z: float, out: float) -> None:
    """A pent roof of silver tiles along the shaded end of a hall, from the wall at `z`."""
    drop = out * 0.5
    q = [
        (u1, v0 - 0.2, z),
        (u1, v1 + 0.2, z),
        (u1 + out, v1 + 0.2, z - drop),
        (u1 + out, v0 - 0.2, z - drop),
    ]
    _air_show(p, [Facet(tuple(q), TOFU_ROOF, (u1 - 1, (v0 + v1) / 2, z - 1))])
    n = round((v1 - v0 + 0.4) / 0.3)
    for k in range(1, n):
        v = q[0][1] + (q[1][1] - q[0][1]) * k / n
        _bar(p, _tf_at(u1, v, z), _tf_at(u1 + out, v, z - drop), 0.06 * M, shade(TOFU_ROOF, 0.62))
    _bar(p, _tf_at(*q[3]), _tf_at(*q[2]), 0.14 * M, shade(TOFU_ROOF, 0.5))


def _tofu_wheel(p: Painter, u: float, v: float, r: float, wide: float) -> None:
    """A great wooden water wheel turning on an axle along v at (u, v), dipping into the race:
    two rims on spokes, paddles between them, a heavy hub, and water spilling off its paddles."""
    wood: RGB = (168, 130, 90)
    zc = r - 0.3
    back, front = v + wide / 2, v - wide / 2

    def rim(vv: float, rr: float, n: int = 28) -> list[Point]:
        return [
            _tf_at(u + rr * math.cos(t), vv, zc + rr * math.sin(t))
            for t in _air_steps(0, 2 * math.pi, n)
        ]

    for a, b in pairwise(rim(back, r)):
        _bar(p, a, b, 0.16 * M, shade(wood, 0.6))
    for k in range(8):
        t = math.pi * k / 4 + 0.2
        _bar(
            p,
            _tf_at(u, back, zc),
            _tf_at(u + r * math.cos(t), back, zc + r * math.sin(t)),
            0.12 * M,
            shade(wood, 0.6),
        )
    paddles = []
    for k in range(20):
        t = 2 * math.pi * k / 20 + 0.1
        c, s = math.cos(t), math.sin(t)
        q = (
            (u + (r - 0.55) * c, front, zc + (r - 0.55) * s),
            (u + r * c, front, zc + r * s),
            (u + r * c, back, zc + r * s),
            (u + (r - 0.55) * c, back, zc + (r - 0.55) * s),
        )
        paddles.append(Facet(q, wood, (u, v, zc)))
    _air_show(p, paddles)
    _air_show(
        p,
        _air_block(
            u - 0.18,
            u + 0.18,
            v - wide / 2 - 0.3,
            v + wide / 2 + 2.0,
            zc - 0.18,
            zc + 0.18,
            shade(wood, 0.8),
        ),
    )
    for a, b in pairwise(rim(front, r)):
        _bar(p, a, b, 0.18 * M, shade(wood, 0.85))
    for a, b in pairwise(rim(front, r - 0.55, 24)):
        _bar(p, a, b, 0.1 * M, shade(wood, 0.75))
    for k in range(8):
        t = math.pi * k / 4 + 0.2
        _bar(
            p,
            _tf_at(u, front, zc),
            _tf_at(u + r * math.cos(t), front, zc + r * math.sin(t)),
            0.13 * M,
            wood,
        )
    x, y = _tf_at(u, front - 0.1, zc)
    p.ellipse(x - 0.32 * M, y - 0.32 * M, x + 0.32 * M, y + 0.32 * M, shade(wood, 0.7))
    for k in range(5):
        t = -0.35 + 0.18 * k
        sx, sy = _tf_at(u + r * math.cos(t), front + 0.2, zc + r * math.sin(t))
        p.soft(
            [(sx - 0.25 * M, sy - 0.1 * M, sx + 0.25 * M, sy + 0.9 * M)],
            (214, 232, 244),
            0.75,
            0.06,
        )


def _tofu_race(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    tanks: Sequence[tuple[float, float]],
    rng: random.Random,
) -> None:
    """A stone-lined race of running water along u, its granite kerbs a foot high, wooden
    partitions boxing off its lower reach into tanks where white tofu soaks."""
    curb = 0.35
    _air_show(p, _air_block(u0, u1, v1 - 0.4, v1, 0, curb, TOFU_GRANITE))
    water = [(u0, v0 + 0.4), (u1, v0 + 0.4), (u1, v1 - 0.4), (u0, v1 - 0.4)]
    p.polygon([_tf_at(u, v, 0.12) for u, v in water], TOFU_WATER)
    p.polygon(
        [
            _tf_at(u, v, 0.12)
            for u, v in [(u0, v1 - 0.4), (u1, v1 - 0.4), (u1, v1 - 0.6), (u0, v1 - 0.6)]
        ],
        shade(TOFU_WATER, 0.75),
    )
    for _ in range(int((u1 - u0) * 2)):
        uu = rng.uniform(u0 + 0.3, u1 - 0.8)
        vv = rng.uniform(v0 + 0.6, v1 - 0.6)
        _bar(
            p,
            _tf_at(uu, vv, 0.12),
            _tf_at(uu + rng.uniform(0.3, 0.7), vv, 0.12),
            0.04 * M,
            shade(TOFU_WATER, 1.28),
        )
    for a, b in tanks:
        for uu in (a, b):
            _air_show(
                p, _air_block(uu - 0.07, uu + 0.07, v0 + 0.4, v1 - 0.4, 0.05, 0.42, TOFU_CEDAR)
            )
        per = max(1, round((b - a) / 0.62))
        for row in (1, 0):
            vv = v0 + 0.4 + (v1 - v0 - 0.8) * (row + 0.5) / 2
            for k in range(per):
                uu = a + (b - a) * (k + 0.5) / per
                _air_show(
                    p,
                    _air_block(uu - 0.21, uu + 0.21, vv - 0.21, vv + 0.21, 0.08, 0.24, TOFU_WHITE),
                )
    _air_show(p, _air_block(u0, u1, v0, v0 + 0.4, 0, curb, TOFU_GRANITE))
    front = Face(AIR_SITE, u0, v0, True)
    for s in _air_steps(0, u1 - u0, round((u1 - u0) / 1.2)):
        _rod(p, front, (s, 0.02), (s, curb - 0.02), 0.03, shade(TOFU_GRANITE, 0.8))
    _air_show(p, _air_block(u1, u1 + 0.4, v0, v1, 0, curb, TOFU_GRANITE))


def _tofu_mill(p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random) -> None:
    """The little white mill house the wheel drives, where the soaked beans are ground between
    stones: plastered walls on a granite foot under a roof of silver tiles, a millstone leaning
    at its door."""
    wall = 3.4
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, TOFU_PLASTER))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.5, TOFU_GRANITE)
        _pane(p, face, 0, long, 0.5, 1.1, TOFU_BOARD)
        _rod(p, face, (0, 2.6), (long, 2.6), 0.14, TOFU_POST)
        for s in (0, long):
            _rod(p, face, (s, 0.5), (s, wall), 0.16, TOFU_POST)
    _pane(p, front, 0.9, 2.1, 0.5, 2.4, TOFU_INSIDE)
    _pane(p, front, 0.95, 1.6, 0.5, 2.4, TOFU_SHOJI, o=0.04)
    _tofu_mushiko(p, front, 3.0, 4.6, 1.5, 2.3)
    r = TfRoof(u0, u1, v0, v1, wall, 1.5, 0.6, 0.4, True, 0.3, 0.12)
    g = _tf_gable(p, r, TOFU_PLASTER)
    _tofu_gable_frame(p, g, r)
    _tf_slope(p, r, 1, shade(TOFU_ROOF, 0.95), None)
    _tf_slope(p, r, -1, TOFU_ROOF, 0.3)
    _tf_verges(p, r, TOFU_RIDGE)
    _tf_ridge(p, r, TOFU_RIDGE, (226, 224, 218), 0.45)


def _tofu_millstone(p: Painter, u: float, v: float) -> None:
    """A spare millstone leaning on its edge, grooved on its face."""
    stone: RGB = (170, 166, 158)
    pts = [
        _tf_at(u + 0.55 * math.cos(t), v, 0.55 + 0.55 * math.sin(t))
        for t in _air_steps(0, 2 * math.pi, 18)
    ]
    p.polygon([(x + 0.1 * M, y + 0.05 * M) for x, y in pts], shade(stone, 0.7))
    p.polygon(pts, stone)
    x, y = _tf_at(u, v, 0.55)
    for k in range(6):
        t = math.pi * k / 3
        _bar(
            p,
            (x, y),
            (x + 0.45 * M * math.cos(t), y - 0.45 * M * math.sin(t)),
            0.04 * M,
            shade(stone, 0.78),
        )
    p.ellipse(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, shade(stone, 0.6))


def mega_tofu_maker() -> Sprite:
    """A mega tofu works: a great white hall under a hip-and-gable roof of silver tiles, steam
    pouring from the louvred lantern along its ridge, its long front of shop bays under a pent
    roof hung with indigo noren; a stone race of running water along its front boxed into tanks
    of white tofu, turned by a great water wheel that drives the bean mill in a little white mill
    house; an open shed of three steaming cauldrons, a white storehouse of beans with namako
    walls, straw bales stacked high, the straining cloths drying on poles, handcarts of tubs and
    the workers going to and fro."""
    rng = random.Random(31)
    p = Painter(84, 76, (42, 50))
    yard = [
        (4.2, 14.6),
        (40.0, 12.6),
        (42.6, 16.0),
        (41.4, 33.6),
        (34.0, 38.0),
        (6.0, 37.0),
        (1.0, 30.0),
        (1.4, 21.0),
    ]
    _tf_yard(p, yard, "earth", 31)
    hall = (10.0, 31.0, 25.6, 33.4)
    mill = (2.8, 8.2, 24.6, 29.4)
    kura = (33.6, 39.4, 26.6, 32.6)
    shed = (33.4, 40.6, 14.6, 19.2)
    race = (2.6, 33.0, 19.8, 22.6)
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*hall, 0, 9.6),
            _tf_cube(*mill, 0, 4.9),
            _tf_cube(*kura, 0, 8.4),
            _tf_cube(*shed, 3.4, 4.8),
            _tf_cube(2.7, 8.5, 20.8, 21.6, 0, 5.5),
        ],
        0.3,
    )
    for bu, bv, bz in (
        (2.6, 31.2, 0),
        (2.6, 32.2, 0),
        (3.6, 31.2, 0),
        (3.6, 32.2, 0),
        (2.6, 31.7, 0.58),
        (3.6, 31.7, 0.58),
    ):
        _tf_tawara(p, bu, bv, bz, along_v=True, long=0.95)
    _tofu_mill(p, *mill, rng)
    _tofu_great_hall(p, *hall, "owowowow", rng)
    _tofu_kura(p, *kura, 6.4)
    for bu, bv, bz in (
        (32.4, 24.0, 0),
        (32.4, 25.0, 0),
        (33.4, 24.0, 0),
        (33.4, 25.0, 0),
        (34.4, 24.0, 0),
        (34.4, 25.0, 0),
        (32.9, 24.5, 0.58),
        (33.9, 24.5, 0.58),
        (33.4, 24.5, 1.16),
    ):
        _tf_tawara(p, bu, bv, bz, along_v=True, long=0.95)
    _tofu_millstone(p, 8.8, 23.6)
    _tofu_wheel(p, 5.6, 21.2, 2.9, 0.8)
    tanks = [(10.4 + 2.6 * k, 12.6 + 2.6 * k) for k in range(8)]
    _tofu_race(p, *race, tanks, rng)
    for k in range(2):
        x0 = 17.0 + 7.8 * k
        _air_show(
            p, _air_block(x0, x0 + 1.6, race[2] - 0.2, race[3] + 0.2, 0.3, 0.45, TOFU_GRANITE)
        )
    _tofu_presses(p, 29.4, 17.4, 4)
    for k in range(5):
        _air_show(
            p,
            _air_block(
                41.2, 42.0, 14.8 + 0.4 * k, 15.15 + 0.4 * k, 0, 0.9 - 0.08 * k, (150, 112, 74)
            ),
        )
    _tofu_hearth_shed(p, *shed, (35.0, 37.6, 40.2 - 0.2), rng)
    for su, sv in ((12.2, 18.4), (19.6, 18.2), (25.8, 18.6), (36.2, 13.4)):
        _tf_person(
            p, su, sv, (238, 236, 230), (70, 72, 84), apron=TOFU_INDIGO, band=(250, 250, 250)
        )
    _tf_cart(p, 21.6, 14.6, "t", rng)
    _tf_cart(p, 30.4, 13.4, "t", random.Random(3))
    _tofu_carrier(p, 9.6, 16.4)
    _tofu_carrier(p, 15.6, 14.0)
    for k, (tu, tv) in enumerate(((4.6, 18.2), (5.4, 17.8), (5.0, 17.0), (4.9, 17.8))):
        z = 0.36 if k == 3 else 0.0
        _air_show(p, _air_prism(tu, tv, z, z + 0.36, 0.3, 0.33, 12, TOFU_CEDAR))
    ra, rb = TfHipGable(*hall, 6.6, 0.74, 1.2, 0.55).parts()["ridge"]
    for k in range(9):
        u = ra[0] + 4.4 + (rb[0] - ra[0] - 8.8) * k / 8
        _tf_steam(p, u, ra[1] - 0.8, ra[2] + 0.6, 1.6, 1.6, random.Random(60 + k), 0.6, 0.55)
    for k, u in enumerate((15.6, 20.4, 25.2)):
        _tf_steam(p, u, ra[1], ra[2] + 1.4, 9.0 - k, 4.2, random.Random(40 + k), 0.4)
    um = (shed[2] + shed[3]) / 2
    _tf_steam(p, 36.4, um, 5.6, 7.0, 3.4, rng, 0.35)
    for hu in (35.0, 37.6):
        _tf_steam(p, hu, shed[2] - 0.6, 2.4, 1.6, 1.4, random.Random(int(hu)), 0.2, 0.5)
    return p.sprite()


# The fish drying shed -----------------------------------------------------------------------

FISH_BOARD: RGB = (150, 144, 132)
FISH_BATTEN: RGB = (112, 106, 98)
FISH_TAR: RGB = (66, 60, 56)
FISH_POLE: RGB = (112, 92, 70)
FISH_SILVER: RGB = (212, 218, 222)
FISH_BACK: RGB = (118, 124, 130)
FISH_DRIED: RGB = (186, 176, 154)
FISH_OCHRE: RGB = (156, 66, 48)
FISH_SALT: RGB = (246, 246, 242)
FISH_FIELDSTONE: RGB = (146, 140, 128)
FISH_WHITEWASH: RGB = (238, 236, 228)
FISH_INSIDE: RGB = (48, 44, 42)
FISH_SMOKE: RGB = (200, 202, 208)
FISH_SMOKE_SHADE: RGB = (150, 152, 162)
FISH_WICKER: RGB = (184, 150, 98)
FISH_OILSKIN: RGB = (214, 178, 74)
FISH_JERSEY: RGB = (52, 62, 88)


def _fish_smoke(
    p: Painter,
    u: float,
    v: float,
    z: float,
    high: float,
    wide: float,
    rng: random.Random,
    lean: float = 0.5,
) -> None:
    """A drift of blue-grey wood smoke rising `high` metres from (u, v, z), spreading `wide` and
    leaning away on the breeze, thinner than steam."""
    x0, y0 = _tf_at(u, v, z)
    n = max(5, round(high / 0.6))
    for k in range(n):
        f = k / (n - 1)
        r = (0.25 + 0.75 * f**0.8) * wide / 2 * M * rng.uniform(0.85, 1.1)
        cx = x0 + lean * high * f**1.6 * M + rng.uniform(-0.1, 0.1) * wide * M
        cy = y0 - high * f * M
        a = 0.62 - 0.42 * f
        b = r / M
        p.soft(
            [(cx - r * 0.7, cy - r * 0.45, cx + r * 1.05, cy + r * 0.85)],
            FISH_SMOKE_SHADE,
            a * 0.75,
            b * 0.16,
        )
        p.soft([(cx - r, cy - r * 0.8, cx + r * 0.8, cy + r * 0.6)], FISH_SMOKE, a, b * 0.16)


def _fish_boards(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    colour: RGB = FISH_BOARD,
) -> None:
    """Upright boards weathered silver-grey, each a touch lighter or darker than the next, with
    battens over their joints."""
    _pane(p, face, s0, s1, z0, z1, colour)
    n = max(2, round((s1 - s0) / 0.3))
    for k in range(n):
        a = s0 + (s1 - s0) * k / n
        b = s0 + (s1 - s0) * (k + 1) / n
        _pane(p, face, a, b, z0, z1 - rng.uniform(0, 0.05), colour, k=rng.uniform(0.9, 1.08))
        if rng.random() < 0.3:
            zz = rng.uniform(z0, z0 + (z1 - z0) * 0.4)
            _pane(p, face, a, b, z0, zz, colour, k=0.82)
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        _rod(p, face, (s, z0), (s, z1), 0.06, shade(colour, 0.72))


def _fish_fieldstone(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Rough fieldstone laid in lime, stone by stone."""
    _pane(p, face, s0, s1, z0, z1, shade(FISH_FIELDSTONE, 0.8))
    z = z0
    while z < z1 - 0.05:
        h = min(rng.uniform(0.22, 0.34), z1 - z)
        s = s0 - rng.uniform(0, 0.3)
        while s < s1:
            w = rng.uniform(0.3, 0.55)
            a, b = max(s0, s + 0.03), min(s1, s + w - 0.03)
            if b > a:
                tone = shade(FISH_FIELDSTONE, rng.uniform(0.86, 1.12))
                _pane(p, face, a, b, z + 0.03, z + h - 0.02, tone)
            s += w
        z += h


def _fish_hanging(
    p: Painter,
    u0: float,
    u1: float,
    v: float,
    z: float,
    rng: random.Random,
    gap: float = 0.23,
    long: float = 0.8,
    dried: float = 0.3,
) -> None:
    """A row of split fish hung by their tails along a rail from u0 to u1 at (v, z), heads down,
    silver-grey and some already dried pale."""
    n = max(1, round((u1 - u0) / gap))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n + rng.uniform(-0.03, 0.03)
        drop = long * rng.uniform(0.88, 1.06)
        body = FISH_DRIED if rng.random() < dried else FISH_SILVER
        w = 0.062
        top = _tf_at(u, v, z - 0.04)
        mid = _tf_at(u, v, z - drop * 0.45)
        low = _tf_at(u, v, z - drop)
        p.polygon(
            [
                (top[0] - w * 0.5 * M, top[1]),
                (top[0] + w * 0.5 * M, top[1]),
                (mid[0] + w * M, mid[1]),
                (low[0] + 0.02 * M, low[1]),
                (low[0] - 0.02 * M, low[1]),
                (mid[0] - w * M, mid[1]),
            ],
            body,
        )
        _bar(
            p,
            (mid[0] + w * 0.6 * M, mid[1]),
            (low[0] + 0.01 * M, low[1] - 0.05 * M),
            0.035 * M,
            FISH_BACK,
        )
        _bar(
            p,
            (top[0] - w * 0.9 * M, top[1] - 0.02 * M),
            (top[0] + w * 0.9 * M, top[1] - 0.02 * M),
            0.04 * M,
            shade(body, 0.7),
        )


def _fish_rack(
    p: Painter,
    u0: float,
    u1: float,
    v: float,
    rng: random.Random,
    high: float = 3.2,
    full: float = 1.0,
) -> list[P3]:
    """A drying rack of poles running along u from u0 to u1 at v: crossed poles every two and a
    half metres carrying rails at three heights, split fish hung over the rails in rows on both
    faces. Returns its outline for its shadow."""
    spread = 0.85
    levels = (high, high - 0.95, high - 1.9)
    bays = max(1, round((u1 - u0) / 2.5))
    rails = []
    for z in levels:
        d = spread * (1 - z / (high + 0.3)) if z < high else 0.0
        rails += [(v + d, z)] if d == 0 else [(v - d, z), (v + d, z)]
    back = [r for r in rails if r[0] >= v]
    front = [r for r in rails if r[0] < v]
    for rv, z in sorted(back, key=lambda r: -r[0]):
        _fish_hanging(p, u0 + 0.1, u0 + (u1 - u0) * full - 0.1, rv + 0.05, z, rng)
    for k in range(bays + 1):
        u = u0 + (u1 - u0) * k / bays
        for side in (1, -1):
            _bar(
                p,
                _tf_at(u, v + side * spread, 0),
                _tf_at(u, v - side * 0.18, high + 0.45),
                0.13 * M,
                shade(FISH_POLE, 0.92 if side > 0 else 1.0),
            )
    for rv, z in rails:
        _bar(p, _tf_at(u0 - 0.3, rv, z), _tf_at(u1 + 0.3, rv, z), 0.1 * M, shade(FISH_POLE, 1.1))
    for rv, z in sorted(front, key=lambda r: -r[0]):
        _fish_hanging(p, u0 + 0.1, u0 + (u1 - u0) * full - 0.1, rv - 0.05, z, rng)
    _fish_hanging(p, u0 + 0.1, u0 + (u1 - u0) * full - 0.1, v - 0.05, high, rng)
    return [
        (u0, v - spread, 0),
        (u1, v - spread, 0),
        (u1, v + spread, 0),
        (u0, v + spread, 0),
        (u0, v, high),
        (u1, v, high),
    ]


def _fish_shed(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    wall: float,
    plan: str,
    rng: random.Random,
) -> TfRoof:
    """A weathered timber shed of upright boards on a fieldstone foot under a steep roof of tarred
    boards, its front along u laid out by `plan`, bay by bay: 'D' great doors folded open on a
    dark inside hung with fish, 'w' a small window, 'd' an ochre-red door, '-' plain boards; in
    its gable a loft door under a hoist beam."""
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, FISH_BOARD))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _fish_fieldstone(p, face, 0, long, 0, 0.4, rng)
        _fish_boards(p, face, 0, long, 0.4, wall, rng)
    bays = len(plan)
    step = (u1 - u0) / bays
    for k, kind in enumerate(plan):
        a, b = k * step + 0.25, (k + 1) * step - 0.25
        if kind == "D":
            c0, c1 = a + 0.45, b - 0.45
            _pane(p, front, c0, c1, 0.4, 2.7, FISH_INSIDE)
            for z in (2.5, 1.8):
                _rod(p, front, (c0 + 0.05, z), (c1 - 0.05, z), 0.05, (78, 70, 62), -0.9)
                for s in _air_steps(c0 + 0.12, c1 - 0.12, round((c1 - c0) / 0.11)):
                    _rod(
                        p, front, (s, z - 0.02), (s, z - 0.5), 0.05, shade(FISH_SILVER, 0.42), -0.9
                    )
            for d0, d1 in ((a - 0.05, c0), (c1, b + 0.05)):
                _pane(p, front, d0, d1, 0.4, 2.7, FISH_OCHRE, o=0.05)
                _rod(p, front, (d0, 1.0), (d1, 2.0), 0.06, shade(FISH_OCHRE, 0.7), 0.06)
                _rod(
                    p,
                    front,
                    ((d0 + d1) / 2, 0.42),
                    ((d0 + d1) / 2, 2.68),
                    0.04,
                    shade(FISH_OCHRE, 0.78),
                    0.06,
                )
            _rod(p, front, (a - 0.1, 2.78), (b + 0.1, 2.78), 0.14, FISH_BATTEN)
        elif kind == "w":
            mid = (a + b) / 2
            _pane(p, front, mid - 0.42, mid + 0.42, 1.45, 2.3, (214, 208, 196))
            _pane(p, front, mid - 0.36, mid + 0.36, 1.51, 2.24, (50, 60, 72))
            _pane(p, front, mid - 0.3, mid - 0.02, 1.95, 2.18, (96, 112, 128))
            _rod(p, front, (mid, 1.51), (mid, 2.24), 0.035, (214, 208, 196))
            _rod(p, front, (mid - 0.36, 1.87), (mid + 0.36, 1.87), 0.035, (214, 208, 196))
            _rod(p, front, (mid - 0.5, 1.42), (mid + 0.5, 1.42), 0.08, FISH_BATTEN, 0.04)
        elif kind == "d":
            mid = (a + b) / 2
            _pane(p, front, mid - 0.5, mid + 0.5, 0.4, 2.4, FISH_OCHRE)
            for s in _air_steps(mid - 0.45, mid + 0.45, 3):
                _rod(p, front, (s, 0.42), (s, 2.38), 0.04, shade(FISH_OCHRE, 0.75))
            _rod(p, front, (mid - 0.5, 1.4), (mid + 0.5, 1.4), 0.07, shade(FISH_OCHRE, 0.7))
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _rod(p, face, (0, wall - 0.08), (long, wall - 0.08), 0.14, FISH_BATTEN)
        p.glaze(
            [
                face.at(0, wall - 0.35),
                face.at(long, wall - 0.35),
                face.at(long, wall),
                face.at(0, wall),
            ],
            (20, 18, 30),
            0.25,
        )
    r = TfRoof(u0, u1, v0, v1, wall, 2.4, 0.4, 0.35, True, 0.0, 0.0)
    gable = _tf_gable(p, r, FISH_BOARD)
    long = v1 - v0

    for k in range(1, round(long / 0.3)):
        s = long * k / round(long / 0.3)
        zt = r.wall + r.rise * (1 - abs(2 * s / long - 1)) - 0.12
        _pane(p, gable, s - 0.15, s + 0.15, r.wall, zt, FISH_BOARD, k=rng.uniform(0.9, 1.06))
        _rod(p, gable, (s, r.wall), (s, zt), 0.05, shade(FISH_BOARD, 0.72))
    mid = long / 2
    _pane(p, gable, mid - 0.45, mid + 0.45, r.wall + 0.2, r.wall + 1.3, FISH_INSIDE)
    _pane(p, gable, mid + 0.45, mid + 0.95, r.wall + 0.2, r.wall + 1.3, FISH_OCHRE, o=0.15)
    _rod(p, gable, (mid - 0.5, r.wall + 0.15), (mid + 0.5, r.wall + 0.15), 0.08, FISH_BATTEN, 0.05)
    beam = gable.at(mid, r.wall + 1.75)
    tip = gable.at(mid, r.wall + 1.75, 1.0)
    _bar(p, beam, tip, 0.16 * M, shade(FISH_POLE, 0.85))
    _bar(p, tip, gable.at(mid, r.wall + 0.9, 1.0), 0.03 * M, (70, 60, 50))
    x, y = gable.at(mid, r.wall + 0.85, 1.0)
    p.ellipse(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, (70, 60, 50))
    _tf_slope(p, r, 1, shade(FISH_TAR, 0.95), None)
    _tf_slope(p, r, -1, FISH_TAR, 0.42)
    _tf_verges(p, r, shade(FISH_BOARD, 0.8), wide=0.18)
    ra = r.at(0.0, 0, 1)
    rb = r.at(1.0, 0, 1)
    _bar(
        p,
        _tf_at(ra[0], ra[1] - 0.12, ra[2] + 0.05),
        _tf_at(rb[0], rb[1] - 0.12, rb[2] + 0.05),
        0.16 * M,
        shade(FISH_BOARD, 0.85),
    )
    return r


def _fish_smokehouse(
    p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> P3:
    """A little smokehouse of fieldstone with a low door glowing, under a steep roof of tarred
    boards topped by a louvred vent; where the smoke comes out."""
    wall = 2.3
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, FISH_FIELDSTONE))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    _fish_fieldstone(p, front, 0, u1 - u0, 0, wall, rng)
    _fish_fieldstone(p, side, 0, v1 - v0, 0, wall, rng)
    mid = (u1 - u0) / 2
    _pane(p, front, mid - 0.4, mid + 0.4, 0, 1.4, FISH_INSIDE)
    x, y = front.at(mid, 0.3, -0.1)
    p.soft([(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.2 * M)], (240, 120, 50), 0.8, 0.08)
    _rod(p, front, (mid - 0.5, 1.45), (mid + 0.5, 1.45), 0.14, (98, 80, 62))
    r = TfRoof(u0, u1, v0, v1, wall, 1.6, 0.3, 0.25, False, 0.0, 0.0)
    g = _tf_gable(p, r, FISH_BOARD, far=False)
    for k in range(1, 6):
        s = (u1 - u0) * k / 6
        _rod(
            p,
            g,
            (s, wall),
            (s, wall + r.rise * (1 - abs(2 * k / 6 - 1)) - 0.1),
            0.05,
            shade(FISH_BOARD, 0.72),
        )
    _tf_slope(p, r, -1, shade(FISH_TAR, 0.95), None, 6)
    _tf_slope(p, r, 1, FISH_TAR, 0.42, 6)
    _tf_verges(p, r, shade(FISH_BOARD, 0.8), far=False, wide=0.16)
    um = (u0 + u1) / 2
    zr = wall + r.rise
    _air_show(
        p,
        _air_block(
            um - 0.3,
            um + 0.3,
            (v0 + v1) / 2 - 0.4,
            (v0 + v1) / 2 + 0.4,
            zr - 0.3,
            zr + 0.45,
            FISH_INSIDE,
        ),
    )
    vf = Face(AIR_SITE, um + 0.3, (v0 + v1) / 2 - 0.4, False)
    for z in _air_steps(zr - 0.2, zr + 0.4, 4):
        _rod(p, vf, (0, z), (0.8, z - 0.08), 0.06, FISH_BOARD)
    cap = [
        (um - 0.5, (v0 + v1) / 2 - 0.6, zr + 0.45),
        (um + 0.5, (v0 + v1) / 2 - 0.6, zr + 0.45),
        (um + 0.5, (v0 + v1) / 2 + 0.6, zr + 0.45),
        (um - 0.5, (v0 + v1) / 2 + 0.6, zr + 0.45),
    ]
    _air_show(
        p,
        [
            Facet(
                (cap[k], cap[(k + 1) % 4], (um, (v0 + v1) / 2, zr + 0.8)),
                FISH_TAR,
                (um, (v0 + v1) / 2, zr),
            )
            for k in range(4)
        ],
    )
    return (um, (v0 + v1) / 2, zr + 0.8)


def _fish_barrel(p: Painter, u: float, v: float, z: float = 0.0, salt: bool = True) -> None:
    """A barrel with iron hoops, heaped white with salt or lidded."""
    wood: RGB = (156, 116, 76)
    _air_show(p, _air_prism(u, v, z, z + 0.45, 0.28, 0.32, 12, wood, cap=False))
    _air_show(p, _air_prism(u, v, z + 0.45, z + 0.9, 0.32, 0.28, 12, wood))
    for zz in (0.12, 0.45, 0.78):
        rr = 0.32 if zz == 0.45 else 0.3
        pts = [
            _tf_at(u + rr * math.cos(t), v + rr * math.sin(t), z + zz)
            for t in _air_steps(-2.4, 0.85, 8)
        ]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.05 * M, (70, 66, 64))
    x, y = _tf_at(u, v, z + 0.9)
    if salt:
        p.ellipse(x - 0.38 * M, y - 0.19 * M, x + 0.38 * M, y + 0.19 * M, shade(wood, 0.7))
        p.blob(x - 0.36 * M, y - 0.34 * M, x + 0.36 * M, y + 0.14 * M, FISH_SALT)
        p.blob(x - 0.22 * M, y - 0.3 * M, x + 0.08 * M, y - 0.12 * M, (255, 255, 255))
    else:
        p.ellipse(x - 0.38 * M, y - 0.19 * M, x + 0.38 * M, y + 0.19 * M, shade(wood, 1.1))


def _fish_basket(p: Painter, u: float, v: float, fish: bool = True) -> None:
    """A round wicker basket, full of fresh silver fish."""
    _air_show(p, _air_prism(u, v, 0, 0.38, 0.3, 0.36, 12, FISH_WICKER))
    for zz in (0.12, 0.26):
        pts = [
            _tf_at(u + 0.34 * math.cos(t), v + 0.34 * math.sin(t), zz)
            for t in _air_steps(-2.4, 0.85, 8)
        ]
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.04 * M, shade(FISH_WICKER, 0.75))
    x, y = _tf_at(u, v, 0.38)
    p.ellipse(x - 0.5 * M, y - 0.25 * M, x + 0.5 * M, y + 0.25 * M, shade(FISH_WICKER, 0.65))
    if fish:
        for dx, dy in ((-0.2, -0.04), (0.12, -0.08), (-0.02, 0.06), (0.2, 0.05)):
            p.blob(
                x + (dx - 0.16) * M,
                y + (dy - 0.05) * M,
                x + (dx + 0.16) * M,
                y + (dy + 0.05) * M,
                FISH_SILVER,
            )


def _fish_table(p: Painter, u: float, v: float) -> None:
    """A trestle table for splitting fish, fish laid out on it, a tub for the guts beside it."""
    top: RGB = (176, 160, 130)
    for du in (0.15, 1.65):
        for dv in (0.1, 0.6):
            _air_show(
                p,
                _air_block(u + du, u + du + 0.08, v + dv, v + dv + 0.08, 0, 0.85, shade(top, 0.7)),
            )
    _air_show(p, _air_block(u, u + 1.8, v, v + 0.75, 0.85, 0.92, top))
    for k in range(4):
        x, y = _tf_at(u + 0.3 + 0.38 * k, v + 0.38, 0.92)
        p.blob(x - 0.18 * M, y - 0.08 * M, x + 0.18 * M, y + 0.06 * M, FISH_SILVER)
        p.blob(x - 0.18 * M, y - 0.08 * M, x - 0.02 * M, y - 0.02 * M, (232, 186, 170))


def _fish_worker(p: Painter, u: float, v: float, coat: RGB = FISH_OILSKIN) -> None:
    """A fish worker in an oilskin or a dark jersey and a sou'wester."""
    _tf_person(p, u, v, coat, (60, 58, 62), apron=None, hat=None)
    x, y = _tf_at(u, v)
    p.blob(x - 0.24 * M, y - 1.82 * M, x + 0.24 * M, y - 1.62 * M, shade(FISH_OILSKIN, 0.8))
    p.blob(x - 0.14 * M, y - 1.9 * M, x + 0.12 * M, y - 1.68 * M, shade(FISH_OILSKIN, 0.9))


def _fish_ground(
    p: Painter,
    gravel: Sequence[Sequence[tuple[float, float]]],
    racks: Sequence[tuple[float, float, float]],
    seed: int,
) -> None:
    """The ground of a drying yard: gravel round its sheds, and the racks standing out on the
    grass, each over a strip of it trodden thin to the earth."""
    for k, (u0, u1, v) in enumerate(racks):
        _tf_worn(
            p,
            [(u0 - 0.6, v - 1.1), (u1 + 0.6, v - 1.1), (u1 + 0.6, v + 1.1), (u0 - 0.6, v + 1.1)],
            "earth",
            0.6,
            seed + 10 + k,
        )
    for k, outline in enumerate(gravel):
        _tf_yard(p, outline, "gravel", seed + 2 * k)


def fish_dryer() -> Sprite:
    """A small fish drying shed: a weathered timber shed of silver-grey boards on a fieldstone foot
    under a steep tarred roof, its great ochre-red doors folded open on fish hung inside and a
    hoist beam over its loft door; beside it two long racks of poles hung with rows of split
    silver-grey fish drying in the wind, on a gravel yard with salt barrels heaped white,
    baskets of fresh fish, a splitting table and the workers in oilskins; a little fieldstone
    smokehouse smokes behind the racks."""
    rng = random.Random(7)
    p = Painter(46, 40, (23, 26))
    yard = [(10.0, 14.0), (34.0, 14.0), (34.0, 32.0), (10.0, 32.0)]
    shed = (23.2, 30.0, 24.0, 28.8)
    smoke = (14.2, 16.8, 26.6, 29.2)
    racks = ((12.6, 22.2, 24.2), (13.6, 23.2, 20.4))
    _fish_ground(
        p,
        [
            [(21.0, 16.8), (32.0, 16.6), (33.0, 21.0), (31.8, 30.2), (22.2, 30.4), (20.6, 23.0)],
            [(13.2, 25.8), (18.2, 25.6), (18.6, 30.2), (13.4, 30.4)],
        ],
        racks,
        7,
    )
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*shed, 0, 5.2),
            _tf_cube(*smoke, 0, 3.8),
            *[_tf_cube(a, b, v - 0.4, v + 0.4, 0, 3.0) for a, b, v in racks],
        ],
        0.26,
    )
    vent = _fish_smokehouse(p, *smoke, rng)
    _fish_rack(p, *racks[0], rng, 3.0)
    _fish_shed(p, *shed, 3.4, "Dwd", rng)
    for k, (bu, bv) in enumerate(((30.8, 25.0), (31.0, 25.8), (30.9, 26.6), (31.7, 25.4))):
        _fish_barrel(p, bu, bv, salt=k != 3)
    _fish_basket(p, 13.0, 22.2)
    _fish_rack(p, *racks[1], rng, 3.0)
    _fish_barrel(p, 24.6, 22.4)
    _fish_barrel(p, 25.4, 22.0)
    _fish_table(p, 26.4, 19.6)
    _fish_worker(p, 27.0, 19.0, FISH_OILSKIN)
    _fish_basket(p, 25.4, 18.8)
    _fish_basket(p, 14.6, 18.2)
    _fish_worker(p, 16.2, 17.8, FISH_JERSEY)
    _fish_basket(p, 21.0, 17.6, fish=False)
    _fish_smoke(p, *vent, 6.0, 2.6, rng, 0.6)
    return p.sprite()


FISH_PANTILE: RGB = (178, 88, 58)
FISH_BLACK: RGB = (58, 56, 56)
FISH_FRAME: RGB = (232, 230, 222)
FISH_CRATE: RGB = (196, 166, 118)


def _fish_salt_heap(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A heap of coarse white salt on the ground, lit on its left, a wooden shovel stuck in it."""
    pts = []
    for t in _air_steps(0, 2 * math.pi, 18):
        pts.append((u + r * math.cos(t), v + r * math.sin(t), 0.0))
    top = (u, v, high)
    facets = [Facet((a, b, top), FISH_SALT, (u, v, -1)) for a, b in pairwise(pts)]
    _air_show(p, facets)
    x, y = _tf_at(u, v, high)
    p.blob(x - 0.25 * r * M, y - 0.05 * M, x + 0.05 * M, y + 0.4 * r * M, (255, 255, 255))
    _bar(
        p,
        _tf_at(u + 0.2, v - 0.3, high * 0.6),
        _tf_at(u + 0.6, v - 0.5, high * 0.6 + 1.2),
        0.06 * M,
        (150, 116, 80),
    )


def _fish_vat(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A wooden salting vat, split fish laid in it in layers between coarse white salt."""
    wood: RGB = (150, 116, 80)
    high = 0.8
    _air_show(p, _air_block(u0, u1, v0, v1, 0, high, wood))
    for face, long in (
        (Face(AIR_SITE, u0, v0, True), u1 - u0),
        (Face(AIR_SITE, u1, v0, False), v1 - v0),
    ):
        for z in (0.2, 0.55):
            _rod(p, face, (0, z), (long, z), 0.06, shade(wood, 0.65))
    t = 0.08
    top = [(u0 + t, v0 + t), (u1 - t, v0 + t), (u1 - t, v1 - t), (u0 + t, v1 - t)]
    p.polygon([_tf_at(u, v, high - 0.04) for u, v in top], FISH_SALT)
    n = max(2, round((u1 - u0 - 0.3) / 0.34))
    for k in range(n):
        u = u0 + 0.2 + (u1 - u0 - 0.4) * (k + 0.5) / n
        for vv in (v0 + (v1 - v0) * 0.33, v0 + (v1 - v0) * 0.67):
            x, y = _tf_at(u, vv, high - 0.02)
            p.blob(
                x - 0.13 * M,
                y - 0.24 * M,
                x + 0.13 * M,
                y + 0.24 * M,
                FISH_SILVER if k % 3 else FISH_DRIED,
            )
    _air_show(p, _air_block(u0, u1, v0, v0 + t, high - 0.04, high, shade(wood, 1.1)))


def _fish_salting_shed(
    p: Painter, u0: float, u1: float, v0: float, v1: float, vats: int, rng: random.Random
) -> None:
    """A salting house open along its front on posts: whitewashed fieldstone walls behind and at
    its ends, salting vats of fish layered in white salt inside, salt heaped at its back, under
    a steep tarred roof."""
    wall = 2.9
    t = 0.35
    _air_show(p, _air_block(u0, u1, v1 - t, v1, 0, wall, FISH_WHITEWASH))
    _air_show(p, _air_block(u0, u0 + t, v0, v1 - t, 0, wall, FISH_WHITEWASH))
    back = Face(AIR_SITE, u0, v1 - t, True)
    p.glaze(
        [back.at(0, 0), back.at(u1 - u0, 0), back.at(u1 - u0, wall), back.at(0, wall)],
        (40, 36, 40),
        0.35,
    )
    for k in range(3):
        x, y = _tf_at(u0 + 1.2 + 2.2 * k, v1 - t - 0.8, 0)
        p.blob(x - 1.1 * M, y - 1.3 * M, x + 1.1 * M, y + 0.4 * M, shade(FISH_SALT, 0.86))
        p.blob(x - 0.9 * M, y - 1.2 * M, x + 0.2 * M, y - 0.2 * M, shade(FISH_SALT, 0.94))
    n = vats
    span = (u1 - u0 - 1.2) / n
    for k in range(n):
        a = u0 + 0.6 + span * k + 0.15
        _fish_vat(p, a, a + span - 0.3, v0 + 0.5, v1 - t - 1.5)
    _air_show(p, _air_block(u1 - t, u1, v0, v1, 0, wall, FISH_WHITEWASH))
    side = Face(AIR_SITE, u1, v0, False)
    _pane(p, side, 0, v1 - v0, 0, 0.35, shade(FISH_FIELDSTONE, 0.9))
    for face, long in ((side, v1 - v0), (Face(AIR_SITE, u0, v0, True), t)):
        for _ in range(int(long * 3)):
            s = rng.uniform(0.0, max(0.05, long - 0.3))
            z = rng.uniform(0.5, wall - 0.4)
            _pane(
                p,
                face,
                s,
                min(long, s + rng.uniform(0.2, 0.4)),
                z,
                z + 0.16,
                FISH_WHITEWASH,
                k=rng.uniform(0.9, 0.96),
            )
    sm = (v1 - v0) / 2
    _pane(p, side, sm - 0.35, sm + 0.35, 1.3, 2.1, (50, 60, 72))
    for u in _air_steps(u0 + 0.1, u1 - 0.1, max(2, round((u1 - u0) / 2.6))):
        _air_show(p, _air_block(u - 0.1, u + 0.1, v0 - 0.1, v0 + 0.1, 0, wall, FISH_POLE))
    _air_show(p, _air_block(u0, u1, v0 - 0.12, v0 + 0.12, wall - 0.25, wall, shade(FISH_POLE, 0.9)))
    r = TfRoof(u0, u1, v0, v1, wall, 2.2, 0.4, 0.3, True, 0.0, 0.0)
    _tf_gable(p, r, FISH_WHITEWASH)
    _tf_slope(p, r, 1, shade(FISH_TAR, 0.95), None)
    _tf_slope(p, r, -1, FISH_TAR, 0.42)
    _tf_verges(p, r, (214, 210, 200), wide=0.18)
    ra, rb = r.at(0, 0, 1), r.at(1, 0, 1)
    _bar(
        p,
        _tf_at(ra[0], ra[1] - 0.12, ra[2] + 0.05),
        _tf_at(rb[0], rb[1] - 0.12, rb[2] + 0.05),
        0.15 * M,
        shade(FISH_BOARD, 0.8),
    )


def _fish_crates(
    p: Painter, u: float, v: float, rows: Sequence[int], side: float = 0.9
) -> list[P3]:
    """Slatted crates of dried fish `side` metres a side stacked at (u, v): `rows[0]` along u,
    `rows[1]` on those and so on."""
    for level, count in enumerate(rows):
        for k in range(count):
            u0 = u + (k + level * 0.5) * side
            z0 = level * side * 0.8
            q = side * 0.95
            _air_show(p, _air_block(u0, u0 + q, v, v + q, z0, z0 + side * 0.76, FISH_CRATE))
            for face, long in (
                (Face(AIR_SITE, u0, v, True), q),
                (Face(AIR_SITE, u0 + q, v, False), q),
            ):
                for zz in (0.25, 0.5):
                    _rod(
                        p,
                        face,
                        (0, z0 + side * 0.76 * zz),
                        (long, z0 + side * 0.76 * zz),
                        0.05,
                        shade(FISH_CRATE, 0.7),
                    )
                _rod(p, face, (0.05, z0), (0.05, z0 + side * 0.76), 0.06, shade(FISH_CRATE, 0.8))
    return _tf_cube(u, u + side * max(rows), v, v + side, 0, side * 0.8 * len(rows))


def _fish_curing_hall(
    p: Painter, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> TfRoof:
    """A tall curing hall of black tarred boards with white-framed windows and loft doors, a hoist
    over the doors of its gable, under a roof of red pantiles with a louvred lantern along its
    ridge."""
    low, wall = 3.2, 6.2
    _air_show(p, _air_block(u0, u1, v0, v1, 0, wall, FISH_BLACK))
    front = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        _fish_fieldstone(p, face, 0, long, 0, 0.5, rng)
        z = 0.5
        while z < wall - 0.1:
            _pane(p, face, 0, long, z, z + 0.25, FISH_BLACK, k=rng.uniform(0.92, 1.1))
            _rod(p, face, (0, z + 0.25), (long, z + 0.25), 0.03, shade(FISH_BLACK, 1.45))
            z += 0.27
        _rod(p, face, (0, low), (long, low), 0.12, shade(FISH_BLACK, 1.3))
    bays = round((u1 - u0) / 3.2)
    step = (u1 - u0) / bays
    for k in range(bays):
        mid = step * (k + 0.5)
        if k % 2 == 0:
            _pane(p, front, mid - 0.9, mid + 0.9, 0.5, 2.8, FISH_INSIDE)
            _pane(p, front, mid - 1.0, mid - 0.9, 0.5, 2.85, FISH_FRAME)
            _pane(p, front, mid + 0.9, mid + 1.0, 0.5, 2.85, FISH_FRAME)
            _pane(p, front, mid - 1.0, mid + 1.0, 2.8, 2.9, FISH_FRAME)
            for z in (2.4, 1.7):
                for s in _air_steps(mid - 0.8, mid + 0.8, 14):
                    _rod(p, front, (s, z), (s, z - 0.5), 0.05, shade(FISH_SILVER, 0.45), -0.8)
        else:
            _fish_sash(p, front, mid, 1.3, 2.4)
        if k % 2 == 0:
            _pane(p, front, mid - 0.4, mid + 0.4, low + 0.8, low + 2.2, FISH_FRAME)
            _pane(p, front, mid - 0.33, mid + 0.33, low + 0.87, low + 2.13, FISH_OCHRE)
            for s in _air_steps(mid - 0.3, mid + 0.3, 3):
                _rod(p, front, (s, low + 0.9), (s, low + 2.1), 0.04, shade(FISH_OCHRE, 0.7))
        else:
            _fish_sash(p, front, mid, low + 0.9, low + 2.0)
    sm = (v1 - v0) / 2
    for z0 in (0.5, low + 0.3):
        _pane(p, side, sm - 0.7, sm + 0.7, z0, z0 + 2.3, FISH_FRAME)
        _pane(p, side, sm - 0.62, sm + 0.62, z0 + 0.06, z0 + 2.24, FISH_OCHRE)
        _rod(p, side, (sm, z0 + 0.06), (sm, z0 + 2.24), 0.05, shade(FISH_OCHRE, 0.7))
    for face, long in ((front, u1 - u0), (side, v1 - v0)):
        p.glaze(
            [
                face.at(0, wall - 0.4),
                face.at(long, wall - 0.4),
                face.at(long, wall),
                face.at(0, wall),
            ],
            (20, 18, 30),
            0.3,
        )
    r = TfRoof(u0, u1, v0, v1, wall, 2.8, 0.45, 0.35, True, 0.0, 0.0)
    g = _tf_gable(p, r, FISH_BLACK)
    long = v1 - v0
    for k in range(1, 9):
        zz = wall + 0.3 * k
        half = long / 2 * (1 - 0.3 * k / r.rise)
        if half > 0.2:
            _rod(p, g, (long / 2 - half, zz), (long / 2 + half, zz), 0.03, shade(FISH_BLACK, 1.45))
    _pane(p, g, sm - 0.55, sm + 0.55, wall + 0.2, wall + 1.6, FISH_FRAME)
    _pane(p, g, sm - 0.48, sm + 0.48, wall + 0.26, wall + 1.54, FISH_INSIDE)
    beam, tip = g.at(sm, wall + 2.05), g.at(sm, wall + 2.05, 1.3)
    _bar(p, beam, tip, 0.18 * M, shade(FISH_POLE, 0.85))
    _bar(p, tip, g.at(sm, wall - 0.4, 1.3), 0.03 * M, (60, 54, 50))
    bx, by = g.at(sm, wall - 0.4, 1.3)
    p.rect(bx - 0.3 * M, by, bx + 0.3 * M, by + 0.5 * M, FISH_CRATE)
    _tf_slope(p, r, 1, shade(FISH_PANTILE, 0.95), None, 12)
    _tf_slope(p, r, -1, FISH_PANTILE, 0.36, 12)
    _tf_verges(p, r, shade(FISH_BLACK, 1.2), wide=0.2)
    ra = r.at(0.0, 0, 1)
    _fish_lantern(p, u0 + 2.2, u1 - 2.2, ra[1], ra[2] - 0.1)
    return r


def _fish_sash(p: Painter, face: Face, s: float, z0: float, z1: float) -> None:
    """A sash window in a white frame on a dark wall, its panes catching the sky."""
    _pane(p, face, s - 0.45, s + 0.45, z0, z1, FISH_FRAME)
    _pane(p, face, s - 0.38, s + 0.38, z0 + 0.07, z1 - 0.07, (128, 148, 166))
    _pane(p, face, s - 0.38, s - 0.05, (z0 + z1) / 2, z1 - 0.07, (166, 186, 200))
    _rod(p, face, (s - 0.38, (z0 + z1) / 2), (s + 0.38, (z0 + z1) / 2), 0.05, (226, 224, 216))


def _fish_lantern(p: Painter, u0: float, u1: float, v: float, z: float) -> None:
    """A louvred lantern along a ridge, its white boards sloping to let the air through the fish
    hung inside, under a little roof of pantiles."""
    _air_show(p, _air_block(u0, u1, v - 0.75, v + 0.75, z - 0.4, z + 0.9, FISH_INSIDE))
    for face, long in (
        (Face(AIR_SITE, u0, v - 0.75, True), u1 - u0),
        (Face(AIR_SITE, u1, v - 0.75, False), 1.5),
    ):
        for zz in _air_steps(z - 0.3, z + 0.8, 5):
            _rod(p, face, (0.05, zz), (long - 0.05, zz), 0.1, FISH_FRAME, 0.04)
        n = max(2, round(long / 1.6))
        for s in _air_steps(0, long, n):
            _rod(p, face, (s, z - 0.4), (s, z + 0.9), 0.1, FISH_FRAME)
    cap = TfRoof(u0, u1, v - 0.75, v + 0.75, z + 0.9, 0.8, 0.4, 0.3, True, 0.0, 0.0)
    _tf_gable(p, cap, FISH_FRAME)
    _tf_slope(p, cap, 1, shade(FISH_PANTILE, 0.95), None, 8)
    _tf_slope(p, cap, -1, FISH_PANTILE, 0.36, 8)


def _fish_crane(
    p: Painter, u: float, v: float, tip: tuple[float, float], high: float, load_z: float
) -> None:
    """A timber derrick on a stone foot: a mast held by two raking stays, its boom swung out to
    `tip` (u, v) with a crate of dried fish hanging from its tackle."""
    pole = shade(FISH_POLE, 0.95)
    rope: RGB = (58, 52, 48)
    for du, dv in ((1.4, 2.8), (2.6, -0.6)):
        _bar(p, _tf_at(u + du, v + dv, 0), _tf_at(u, v, high), 0.22 * M, shade(pole, 0.82))
    _air_show(p, _air_block(u - 0.5, u + 0.5, v - 0.5, v + 0.5, 0, 0.35, FISH_FIELDSTONE))
    _air_show(p, _air_prism(u, v, 0.35, high + 0.5, 0.22, 0.17, 8, pole))
    tu, tv = tip
    end = _tf_at(tu, tv, high * 0.86)
    _bar(p, _tf_at(u, v, 1.0), end, 0.28 * M, pole)
    _bar(p, _tf_at(u, v, 1.0), (end[0], end[1] - 0.06 * M), 0.07 * M, shade(pole, 1.25))
    _bar(p, _tf_at(u, v, high + 0.4), end, 0.05 * M, rope)
    _bar(p, end, _tf_at(tu, tv, load_z + 1.1), 0.05 * M, rope)
    x, y = _tf_at(u + 0.2, v - 0.2, 1.3)
    p.ellipse(x - 0.4 * M, y - 0.4 * M, x + 0.4 * M, y + 0.4 * M, (96, 84, 72))
    p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, (60, 54, 50))
    hook = _tf_at(tu, tv, load_z + 1.1)
    for k in range(4):
        a = _tf_at(tu - 0.44 + 0.88 * (k % 2), tv - 0.44 + 0.88 * (k // 2), load_z + 0.72)
        _bar(p, a, hook, 0.03 * M, rope)
    _fish_crate_at(p, tu, tv, load_z)


def _fish_crate_at(p: Painter, u: float, v: float, z: float) -> None:
    """One slatted crate of dried fish hanging in the air at (u, v, z)."""
    q = 0.86
    _air_show(p, _air_block(u - q / 2, u + q / 2, v - q / 2, v + q / 2, z, z + 0.7, FISH_CRATE))
    for face, long in (
        (Face(AIR_SITE, u - q / 2, v - q / 2, True), q),
        (Face(AIR_SITE, u + q / 2, v - q / 2, False), q),
    ):
        for zz in (0.25, 0.5):
            _rod(p, face, (0, z + 0.7 * zz), (long, z + 0.7 * zz), 0.05, shade(FISH_CRATE, 0.7))


def big_fish_dryer() -> Sprite:
    """A big fish drying shed: a long weathered timber shed under a steep tarred roof with two
    pairs of great doors open, a whitewashed salting house with salt heaped in its doorway and
    out in the yard, four long racks of poles hung with rows of silver-grey split fish, a stone
    smokehouse smoking behind them, salt barrels and crates of dried fish stacked, a handcart of
    barrels and the workers at the splitting tables."""
    rng = random.Random(17)
    p = Painter(64, 56, (32, 38))
    yard = [(4.0, 10.0), (39.0, 10.0), (39.0, 35.0), (4.0, 35.0)]
    shed = (21.8, 32.2, 25.0, 30.6)
    salt = (28.4, 35.6, 14.0, 18.8)
    smoke = (9.2, 12.0, 29.0, 31.8)
    racks = ((7.6, 18.6, 27.0), (8.2, 19.2, 23.4), (8.8, 19.8, 19.8), (9.4, 20.4, 16.2))
    _fish_ground(
        p,
        [
            [(21.0, 11.2), (36.6, 11.0), (38.0, 16.0), (35.4, 32.2), (21.4, 32.4), (20.8, 20.0)],
            [(8.2, 28.2), (13.2, 28.2), (13.4, 32.8), (8.4, 32.8)],
        ],
        racks,
        17,
    )
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*shed, 0, 6.2),
            _tf_cube(*salt, 0, 5.6),
            _tf_cube(*smoke, 0, 3.8),
            *[_tf_cube(a, b, v - 0.4, v + 0.4, 0, 3.0) for a, b, v in racks],
        ],
        0.26,
    )
    vent = _fish_smokehouse(p, *smoke, rng)
    _fish_rack(p, *racks[0], rng, 3.0)
    _fish_shed(p, *shed, 3.4, "DwDwd", rng)
    for k, (bu, bv) in enumerate(
        ((33.0, 25.4), (33.2, 26.2), (33.1, 27.0), (33.9, 25.8), (33.9, 26.6))
    ):
        _fish_barrel(p, bu, bv, salt=k % 3 != 2)
    _fish_rack(p, *racks[1], rng, 3.0)
    _fish_crates(p, 21.4, 22.2, [3, 2], 0.9)
    _fish_rack(p, *racks[2], rng, 3.0)
    _fish_table(p, 22.0, 18.6)
    _fish_worker(p, 22.6, 18.0, FISH_OILSKIN)
    _fish_worker(p, 24.4, 18.2, FISH_JERSEY)
    _fish_salt_heap(p, 27.0, 21.2, 1.0, 1.0)
    _fish_salting_shed(p, *salt, 2, rng)
    _fish_rack(p, *racks[3], rng, 3.0)
    for bu, bv in ((27.0, 13.4), (27.8, 13.0), (27.4, 12.2)):
        _fish_barrel(p, bu, bv)
    _fish_basket(p, 10.0, 13.8)
    _fish_basket(p, 11.0, 13.4)
    _fish_worker(p, 12.4, 13.6, FISH_JERSEY)
    _tf_cart(p, 23.6, 13.6, "b", rng, (150, 126, 96))
    _fish_smoke(p, *vent, 6.5, 2.8, rng, 0.6)
    return p.sprite()


def mega_fish_dryer() -> Sprite:
    """A mega fish drying works: a tall curing hall of black tarred boards under red pantiles
    with a louvred lantern along its ridge and a hoist at its gable, a whitewashed salting house,
    racks of poles hung with silver-grey fish filling the yard in rows, two stone smokehouses
    smoking, a timber derrick swinging a crate of dried fish onto a cart, crates and salt barrels
    stacked high, salt heaped white and the workers busy among it all."""
    rng = random.Random(27)
    p = Painter(84, 76, (42, 52))
    yard = [(0.0, 8.0), (44.0, 8.0), (44.0, 38.0), (0.0, 38.0)]
    hall = (19.6, 35.6, 26.4, 33.6)
    salt = (28.8, 37.0, 10.8, 15.6)
    smokes = ((4.2, 7.2, 31.2, 34.2), (9.2, 12.2, 32.6, 35.6))
    racks = [(2.6 + 0.5 * k, 16.0 + 0.5 * k, 29.0 - 3.3 * k) for k in range(6)]
    racks2 = [(19.0 + 0.4 * k, 28.0 + 0.4 * k, 20.4 - 3.3 * k) for k in range(3)]
    crane = (39.4, 25.2)
    _fish_ground(
        p,
        [
            [
                (29.4, 9.0),
                (41.8, 8.8),
                (43.0, 14.0),
                (42.2, 35.0),
                (19.0, 35.2),
                (18.4, 22.8),
                (29.6, 22.4),
            ],
            [(3.2, 30.0), (13.4, 31.2), (13.4, 36.6), (3.4, 35.6)],
        ],
        racks + racks2,
        27,
    )
    _tf_cast(
        p,
        yard,
        [
            _tf_cube(*hall, 0, 9.6),
            _tf_cube(*salt, 0, 5.6),
            *[_tf_cube(*sm, 0, 3.8) for sm in smokes],
            *[_tf_cube(a, b, v - 0.4, v + 0.4, 0, 3.0) for a, b, v in racks + racks2],
            _tf_cube(crane[0] - 0.2, crane[0] + 0.2, crane[1] - 0.2, crane[1] + 0.2, 0, 7.5),
        ],
        0.26,
    )
    vents = [_fish_smokehouse(p, *sm, rng) for sm in smokes]
    _fish_rack(p, *racks[0], rng, 3.0)
    _fish_curing_hall(p, *hall, rng)
    for k, (bu, bv) in enumerate(
        ((36.4, 29.0), (36.6, 29.8), (36.5, 30.6), (37.3, 29.4), (37.3, 30.2))
    ):
        _fish_barrel(p, bu, bv, salt=k % 3 != 2)
    _fish_rack(p, *racks[1], rng, 3.0)
    _fish_crates(p, 19.2, 23.4, [4, 3, 2], 0.9)
    tu, tv = 37.0, 20.6
    _tf_cart(p, tu + 0.6, tv - 0.1, "c", rng, (150, 126, 96))
    _fish_crane(p, crane[0], crane[1], (tu, tv), 8.0, 2.9)
    _fish_rack(p, *racks[2], rng, 3.0)
    _fish_rack(p, *racks2[0], rng, 3.0)
    _fish_crates(p, 30.4, 21.6, [3, 2, 1], 0.9)
    _fish_rack(p, *racks[3], rng, 3.0)
    _fish_rack(p, *racks2[1], rng, 3.0)
    _fish_salt_heap(p, 31.0, 17.8, 1.2, 1.2)
    _fish_salting_shed(p, *salt, 3, rng)
    _fish_rack(p, *racks[4], rng, 3.0)
    _fish_rack(p, *racks2[2], rng, 3.0)
    _fish_table(p, 37.8, 15.4)
    _fish_worker(p, 38.4, 14.8, FISH_OILSKIN)
    _fish_worker(p, 40.0, 15.6, FISH_JERSEY)
    for bu, bv in ((38.6, 12.2), (39.4, 11.8), (39.0, 11.0)):
        _fish_barrel(p, bu, bv)
    _fish_rack(p, *racks[5], rng, 3.0)
    _fish_basket(p, 5.0, 11.0)
    _fish_basket(p, 6.0, 10.6)
    _fish_worker(p, 7.4, 10.8, FISH_JERSEY)
    _fish_worker(p, 18.0, 11.4, FISH_OILSKIN)
    _tf_cart(p, 24.0, 10.6, "b", rng, (150, 126, 96))
    for k, vent in enumerate(vents):
        _fish_smoke(p, *vent, 7.0, 3.0, random.Random(80 + k), 0.6)
    return p.sprite()

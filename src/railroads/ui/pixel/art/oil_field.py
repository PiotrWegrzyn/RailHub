"""The oil well: an oil field of the 1860s to the 1900s modelled in metres like the homes
(parts.METRE). A tall timber derrick pumps on its plank floor, its walking beam rocking on a samson
post, worked by a pitman from the band wheel that a belt turns from the steam engine in a boarded
engine house; its boiler smokes from a tall iron stack beside a stack of cordwood. A second
derrick has just come in: crude gushes black over its crown and rains down round it into a slick
that runs off to a sump. Behind stand wooden storage tanks bound in iron hoops and a riveted iron
tank, piped down to a filling spout where barrels are filled, stacked and rolled onto a dray
waiting with its grey horse. The tell is the black oil: soaked earth round the wells, the gusher
and the slick on the sump."""

import math
import random
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _beam,
    _block,
    _clip,
    _cylinder,
    _dot,
    _flat,
    _line3,
    _normal,
    _plus,
    _rod3,
    _round,
    _seen_through,
    _straight,
    _tone,
    _towards,
    _turned3,
    _wheel,
)
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type Vec = tuple[float, float, float]
type Rig = tuple[float, float, float, float, float]
type Plan = list[tuple[float, float]]

M = METRE

RIG_PINE: RGB = (198, 160, 108)
RIG_OILED: RGB = (74, 58, 46)
RIG_WEATHERED: RGB = (156, 136, 112)
RIG_BOARDS: RGB = (140, 98, 66)
RIG_TAR: RGB = (66, 64, 68)
RIG_CRUDE: RGB = (26, 22, 20)
RIG_GLOSS: RGB = (70, 70, 92)
RIG_FILM: RGB = (88, 66, 42)
RIG_IRON: RGB = (70, 70, 76)
RIG_OXIDE: RGB = (156, 72, 50)
RIG_BRICK: RGB = (166, 86, 60)
RIG_STAVE: RGB = (190, 140, 86)
RIG_HOOP: RGB = (48, 46, 50)
RIG_BLUE: RGB = (56, 94, 160)
RIG_OAK: RGB = (162, 108, 62)
RIG_FIRE: RGB = (252, 168, 64)
RIG_SMOKE: RGB = (184, 182, 186)
RIG_STEAM: RGB = (244, 244, 246)
RIG_SKIN: RGB = (226, 182, 148)
RIG_HAT: RGB = (72, 62, 52)
RIG_TROUSERS: RGB = (62, 60, 68)
RIG_LEATHER: RGB = (88, 60, 42)
RIG_HARNESS: RGB = (40, 32, 30)
RIG_BRASS: RGB = (222, 180, 82)
RIG_CHESTNUT: RGB = (160, 98, 56)
RIG_FLAXEN: RGB = (232, 212, 158)
RIG_WAGON: RGB = (76, 112, 76)
RIG_WHEEL: RGB = (172, 60, 44)
RIG_BARK: RGB = (112, 84, 60)
RIG_LOG: RGB = (226, 192, 138)
RIG_SHIRTS: tuple[RGB, ...] = (
    (180, 70, 54),
    (90, 112, 156),
    (218, 208, 180),
    (128, 138, 92),
    (204, 164, 96),
)

# The four sides of a derrick by the corners they join, (u, v) one way or the other: its back and
# left sides look away from the viewer, its front and right sides towards them.
RIG_SIDES: dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
    "back": ((-1, 1), (1, 1)),
    "left": ((-1, -1), (-1, 1)),
    "front": ((-1, -1), (1, -1)),
    "right": ((1, -1), (1, 1)),
}


def _oil_patch(u: float, v: float, ru: float, rv: float, seed: int, steps: int = 20) -> Plan:
    """An uneven patch of ground round (`u`, `v`), `ru` and `rv` metres out along u and v, its rim
    wandering in and out."""
    rng = random.Random(seed)
    phases = [rng.uniform(0, 2 * math.pi) for _ in range(3)]
    plan = []
    for k in range(steps):
        t = 2 * math.pi * k / steps
        w = (
            1
            + 0.13 * math.sin(2 * t + phases[0])
            + 0.09 * math.sin(3 * t + phases[1])
            + 0.06 * math.sin(5 * t + phases[2])
        )
        plan.append((u + ru * w * math.cos(t), v + rv * w * math.sin(t)))
    return plan


def _oil_outline(corners: Plan, seed: int, wobble: float = 0.35) -> Plan:
    """An uneven rim through `corners` (u, v): every edge cut into short lengths, each point
    pushed in or out by up to `wobble` metres, so the ground's edge wanders like trodden earth."""
    rng = random.Random(seed)
    plan = []
    for (au, av), (bu, bv) in zip(corners, corners[1:] + corners[:1], strict=True):
        length = math.hypot(bu - au, bv - av)
        steps = max(1, round(length / 0.9))
        nu, nv = (bv - av) / (length or 1), -(bu - au) / (length or 1)
        for k in range(steps):
            t = k / steps
            push = rng.uniform(-wobble, wobble) if k else 0.0
            plan.append((au + (bu - au) * t + nu * push, av + (bv - av) * t + nv * push))
    return plan


def _oil_lay(p: Painter, f: Frame, plan: Plan, surface: str, seed: int) -> None:
    grounds.lay(p, [f.at(u, v) for u, v in plan], surface, seed=seed)


def _oil_soak(
    p: Painter,
    f: Frame,
    plan: Plan,
    spots: list[tuple[float, float, float]],
    alpha: float,
    z: float = 0.0,
) -> None:
    """Ground or planks `z` metres up inside `plan` soaked dark with spilt crude in soft patches,
    one `r` metres round at each of `spots` (u, v, r), stopping at the edge of `plan` so the
    grass round it stays green."""
    blobs = []
    for u, v, r in spots:
        x, y = f.at(u, v, z)
        blobs.append((x - 1.3 * r * M, y - 0.65 * r * M, x + 1.3 * r * M, y + 0.65 * r * M))
    with _seen_through(p, [f.at(u, v, z) for u, v in plan]):
        p.soft(blobs, RIG_CRUDE, alpha, 0.35 * M)


def _oil_pool(p: Painter, f: Frame, u: float, v: float, ru: float, rv: float, seed: int) -> None:
    """A pool of spilt crude on the ground, black and glossy, ringed by a brown film where it
    thins out, the sky shining in it."""
    halo = _oil_patch(u, v, ru * 1.22, rv * 1.22, seed, 16)
    p.polygon([f.at(*q) for q in halo], RIG_FILM)
    p.polygon([f.at(*q) for q in _oil_patch(u, v, ru, rv, seed, 16)], RIG_CRUDE)
    sheen = _oil_patch(u - 0.2 * ru, v + 0.25 * rv, ru * 0.5, rv * 0.32, seed + 1, 12)
    p.polygon([f.at(*q) for q in sheen], RIG_GLOSS)
    x, y = f.at(u - 0.3 * ru, v + 0.3 * rv)
    p.blob(x - 0.3 * M, y - 0.1 * M, x + 0.3 * M, y + 0.1 * M, (150, 158, 186))


def _oil_post(p: Painter, f: Frame, a: Vec, b: Vec, wide: float, colour: RGB) -> None:
    """A square timber `wide` metres thick from `a` to `b`, its lit side towards the left."""
    (ax, ay), (bx, by) = f.at(*a), f.at(*b)
    w = wide * M
    _bar(p, (ax, ay), (bx, by), w, shade(colour, 0.74))
    _bar(p, (ax - w * 0.22, ay), (bx - w * 0.22, by), w * 0.54, colour)


def _oil_corner(rig: Rig, su: int, sv: int, z: float) -> Vec:
    """A derrick's corner leg `su`, `sv` at height `z`, its legs raking in from its base to its
    crown."""
    u, v, tall, base, top = rig
    w = base + (top - base) * z / tall
    return u + su * w, v + sv * w, z


def _oil_levels(rig: Rig) -> list[float]:
    """The heights of a derrick's girts, from its floor to its crown, closer near the top."""
    tall = rig[2]
    n = max(3, round((tall - 0.6) / 3.0))
    return [0.6 + (tall - 0.6) * (k / n) ** 0.88 for k in range(n + 1)]


def _oil_tinted(colour: RGB, soak: float) -> RGB:
    """`colour` blackened `soak` of the way to crude."""
    return (
        round(colour[0] + (RIG_CRUDE[0] - colour[0]) * soak),
        round(colour[1] + (RIG_CRUDE[1] - colour[1]) * soak),
        round(colour[2] + (RIG_CRUDE[2] - colour[2]) * soak),
    )


def _oil_lattice(
    p: Painter, f: Frame, rig: Rig, side: str, colour: RGB, soak: float, above: float = 0.0
) -> None:
    """One side of a derrick: girts across it at every level and a cross of braces in every
    panel between them, blackened higher up by `soak` where crude rains on it; only the panels
    over `above` metres."""
    a, b = RIG_SIDES[side]
    levels = [z for z in _oil_levels(rig) if z >= above - 0.01]
    tall = rig[2]
    for z0, z1 in pairwise(levels):
        tone = _oil_tinted(colour, soak * ((z0 + z1) / 2 / tall) ** 0.7)
        _rod3(p, f, _oil_corner(rig, *a, z0), _oil_corner(rig, *b, z1), 0.12, tone)
        _rod3(p, f, _oil_corner(rig, *b, z0), _oil_corner(rig, *a, z1), 0.12, tone)
    for z in levels:
        tone = _oil_tinted(shade(colour, 1.06), soak * (z / tall) ** 0.7)
        _rod3(p, f, _oil_corner(rig, *a, z), _oil_corner(rig, *b, z), 0.2, tone)


def _oil_leg(p: Painter, f: Frame, rig: Rig, su: int, sv: int, colour: RGB, soak: float) -> None:
    """A corner leg of a derrick, blackened with oil at its foot and, by `soak`, up its length."""
    tall = rig[2]
    steps = 4 if soak else 1
    for k in range(steps):
        z0, z1 = tall * k / steps, tall * (k + 1) / steps + 0.05
        tone = _oil_tinted(colour, soak * ((z0 + z1) / 2 / tall) ** 0.7)
        _oil_post(p, f, _oil_corner(rig, su, sv, z0), _oil_corner(rig, su, sv, z1), 0.36, tone)
    _oil_post(p, f, _oil_corner(rig, su, sv, 0), _oil_corner(rig, su, sv, 1.4), 0.38, RIG_OILED)


def _oil_derrick_back(p: Painter, f: Frame, rig: Rig, timber: RGB, soak: float = 0.0) -> None:
    """The far sides and far leg of a derrick, seen through its near sides."""
    _oil_lattice(p, f, rig, "back", shade(timber, 0.56), soak)
    _oil_lattice(p, f, rig, "left", shade(timber, 0.64), soak)
    _oil_leg(p, f, rig, -1, 1, shade(timber, 0.6), soak)


def _oil_derrick_front(p: Painter, f: Frame, rig: Rig, timber: RGB, soak: float = 0.0) -> None:
    """The near sides and legs of a derrick, a ladder up its front and its crown on top."""
    _oil_leg(p, f, rig, -1, -1, timber, soak)
    _oil_lattice(p, f, rig, "right", shade(timber, 0.8), soak)
    _oil_leg(p, f, rig, 1, 1, shade(timber, 0.8), soak)
    _oil_lattice(p, f, rig, "front", timber, soak)
    _oil_leg(p, f, rig, 1, -1, shade(timber, 0.92), soak)
    _oil_ladder(p, f, rig, _oil_tinted(timber, soak * 0.5))
    _oil_crown(p, f, rig, _oil_tinted(timber, soak))


def _oil_boarded_derrick(p: Painter, f: Frame, rig: Rig, boards: float) -> None:
    """An older derrick boarded in against the weather up to `boards` metres, as the first wells
    were: weathered boards on its sides with a door at the foot of its front, open timbers above
    them and its crown on top."""
    u, v, _, base, _ = rig
    grey = (160, 140, 112)
    girt = min(z for z in _oil_levels(rig) if z >= boards - 0.01)
    _oil_lattice(p, f, rig, "back", shade(grey, 0.56), 0.0, girt)
    _oil_lattice(p, f, rig, "left", shade(grey, 0.64), 0.0, girt)
    _oil_leg(p, f, rig, -1, 1, shade(grey, 0.6), 0.0)
    for side, k in (("right", 0.78), ("front", 1.0)):
        a, b = RIG_SIDES[side]
        tone = shade(grey, k)
        face = [
            _oil_corner(rig, *a, 0),
            _oil_corner(rig, *b, 0),
            _oil_corner(rig, *b, girt),
            _oil_corner(rig, *a, girt),
        ]
        _flat(p, f, face, tone)
        seams = 14
        for i in range(1, seams):
            t = i / seams
            foot = tuple(face[0][j] + (face[1][j] - face[0][j]) * t for j in range(3))
            head = tuple(face[3][j] + (face[2][j] - face[3][j]) * t for j in range(3))
            _rod3(p, f, foot, head, 0.03, shade(tone, 0.72 if i % 3 else 0.62))
            if i % 4 == 1:
                mid = tuple(foot[j] + (head[j] - foot[j]) * 0.55 for j in range(3))
                _rod3(p, f, foot, mid, 0.09, shade(tone, 0.9))
        stain = [
            face[0],
            face[1],
            tuple(face[1][j] + (face[2][j] - face[1][j]) * 0.14 for j in range(3)),
        ]
        stain.append(tuple(face[0][j] + (face[3][j] - face[0][j]) * 0.1 for j in range(3)))
        p.glaze([f.at(*q) for q in stain], RIG_CRUDE, 0.45)
        for z in (girt * 0.5, girt):
            _rod3(p, f, _oil_corner(rig, *a, z), _oil_corner(rig, *b, z), 0.16, shade(tone, 1.08))
    door = Face(f, u - 0.55, v - base + 0.02, True)
    _pane(p, door, 0, 1.1, 0, 2.1, (46, 40, 36))
    _rod(p, door, (1.1, 0), (1.5, 2.1), 0.5, shade(grey, 1.05))
    _oil_leg(p, f, rig, -1, -1, grey, 0.0)
    _oil_lattice(p, f, rig, "right", shade(grey, 0.8), 0.0, girt)
    _oil_leg(p, f, rig, 1, 1, shade(grey, 0.8), 0.0)
    _oil_lattice(p, f, rig, "front", grey, 0.0, girt)
    _oil_leg(p, f, rig, 1, -1, shade(grey, 0.92), 0.0)
    _oil_crown(p, f, rig, grey)


def _oil_ladder(p: Painter, f: Frame, rig: Rig, timber: RGB) -> None:
    """A ladder up the front of a derrick from its floor to its crown, leaning in with it."""
    u, v, tall, base, top = rig
    rails = []
    for du in (-0.24, 0.24):
        a = (u + du + 0.5, v - base - 0.06, 0.6)
        b = (u + du + 0.15, v - top - 0.06, tall)
        rails.append((a, b))
        _rod3(p, f, a, b, 0.07, shade(timber, 0.86))
    steps = int((tall - 0.6) / 0.42)
    for k in range(1, steps):
        t = k / steps
        (a0, b0), (a1, b1) = rails
        left = tuple(a0[i] + (b0[i] - a0[i]) * t for i in range(3))
        right = tuple(a1[i] + (b1[i] - a1[i]) * t for i in range(3))
        _rod3(p, f, left, right, 0.05, shade(timber, 1.1))


def _oil_crown(p: Painter, f: Frame, rig: Rig, timber: RGB) -> None:
    """The crown of a derrick: a plank platform on its top with the crown block and its sheave,
    and a gin pole standing over it."""
    u, v, tall, _, top = rig
    w = top + 0.3
    at = _straight(u, v, tall)
    _block(p, f, at, (-w, w), (-w, w), (0, 0.22), shade(timber, 0.9), shade(timber, 1.08))
    _rod3(p, f, (u - top, v + top, tall), (u - top + 0.3, v + top, tall + 2.6), 0.14, timber)
    _block(p, f, at, (-0.45, 0.45), (-0.22, 0.22), (0.22, 0.72), shade(timber, 0.85))
    c = (u, v - 0.23, tall + 0.62)
    _flat(p, f, _round(c, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.32, 12), RIG_IRON, 0.6)
    _flat(p, f, _round(c, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.1, 8), shade(RIG_IRON, 1.6))


def _oil_floor(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    planks: RGB = RIG_WEATHERED,
) -> None:
    """The plank floor of a rig, `high` metres off the ground, its planks running back."""
    (u0, u1), (v0, v1) = u, v
    at = _straight(0, 0, 0)
    _block(p, f, at, (u0, u1), (-v1, -v0), (0, high), shade(planks, 0.86), planks)
    for k, uk in enumerate(np.arange(u0 + 0.32, u1, 0.32)):
        _rod3(p, f, (uk, v0, high), (uk, v1, high), 0.035, shade(planks, 0.72))
        if k % 3 == 1:
            _rod3(p, f, (uk + 0.16, v0, high), (uk + 0.16, v1, high), 0.05, shade(planks, 1.12))


def _oil_pipe_rack(
    p: Painter, f: Frame, u: tuple[float, float], v: float, rows: tuple[int, ...]
) -> None:
    """Joints of iron casing lying along u on a pair of timber trestles at `v`, waiting to go
    down a well, their open ends towards the right."""
    u0, u1 = u
    for du in (u0 + 0.7, u1 - 0.7):
        for dv in (0.7, -0.7):
            _oil_post(p, f, (du, v + dv, 0), (du, v + dv * 0.6, 0.62), 0.12, RIG_WEATHERED)
        _block(
            p,
            f,
            _straight(du, v, 0.55),
            (-0.1, 0.1),
            (-0.9, 0.9),
            (0, 0.14),
            shade(RIG_WEATHERED, 0.9),
        )
    r = 0.11
    for row, count in enumerate(rows):
        z = 0.69 + r + row * 2 * r * 0.9
        for i in reversed(range(count)):
            vk = v - (count - 1) * r + i * 2 * r
            _cylinder(
                p,
                f,
                (u0, vk, z),
                (u1, vk, z),
                r,
                (112, 110, 114),
                cap=(36, 32, 32),
                steps=8,
                gloss=0.25,
            )
            x, y = f.at(u1 + 0.01, vk, z)
            p.blob(x - 0.06 * M, y - 0.08 * M, x + 0.06 * M, y + 0.08 * M, (24, 22, 22))


def _oil_casing(p: Painter, f: Frame, u: float, v: float, z: float, way: Vec) -> None:
    """The head of a well on a rig's floor at (u, v, z): the iron casing standing out of it, a
    tee and its flow line leaving the way `way`."""
    _cylinder(p, f, (u, v, z - 0.1), (u, v, z + 0.9), 0.2, RIG_IRON, cap=RIG_CRUDE, steps=10)
    _cylinder(p, f, (u, v, z + 0.45), _plus((u, v, z + 0.45), way, 0.9), 0.11, RIG_IRON, steps=8)
    _cylinder(p, f, (u, v, z + 0.68), (u, v, z + 0.82), 0.26, shade(RIG_IRON, 1.2), steps=10)


def _oil_samson(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float) -> None:
    """A samson post: two heavy uprights braced fore and aft, carrying the walking beam's
    bearing at `z1`."""
    for dv, k in ((0.34, 0.66), (-0.34, 0.95)):
        _oil_post(p, f, (u, v + dv, z0), (u, v + dv, z1 - 0.3), 0.32, shade(RIG_PINE, k))
        for du in (-1.3, 1.3):
            _oil_post(
                p, f, (u + du, v + dv, z0), (u, v + dv, z1 - 1.1), 0.2, shade(RIG_PINE, k * 0.9)
            )
    _block(p, f, _straight(u, v, z1 - 0.42), (-0.3, 0.3), (-0.42, 0.42), (0, 0.16), RIG_IRON)


def _oil_beam_part(p: Painter, f: Frame, a: Vec, b: Vec, straps: tuple[float, ...]) -> None:
    """A length of the walking beam from `a` to `b`: a heavy timber bound with iron straps at
    `straps` of the way along it."""
    _beam(p, f, a, b, 0.34, 0.5, RIG_PINE)
    for t in straps:
        q0 = tuple(a[i] + (b[i] - a[i]) * (t - 0.012) for i in range(3))
        q1 = tuple(a[i] + (b[i] - a[i]) * (t + 0.012) for i in range(3))
        _beam(p, f, q0, q1, 0.38, 0.54, RIG_IRON)


def _oil_band_wheel(p: Painter, f: Frame, centre: Vec, r: float, crank: Vec, engine: float) -> None:
    """The band wheel on its shaft at `centre`, `r` metres round, the leather belt from the
    engine's pulley at `engine` along u running round it, its shaft carried on jack posts and
    ending in the crank at `crank`."""
    u, v, z = centre
    for dz in (r - 0.05, 0.05 - r):
        _rod3(p, f, (u, v, z + dz), (engine, v, z - 0.3 + dz * 0.3), 0.18, RIG_LEATHER)
    for dv in (0.42, -0.42):
        _oil_post(p, f, (u, v + dv, 0), (u, v + dv, z + 0.1), 0.3, shade(RIG_PINE, 0.8))
    _wheel(p, f, _straight(0, v, z - r), u, 0, r, (150, 112, 70), spokes=8)
    _cylinder(p, f, (u, v + 0.4, z), (u, crank[1], z), 0.08, RIG_IRON, steps=8)
    _rod3(p, f, (u, crank[1], z), crank, 0.2, RIG_IRON)
    _cylinder(p, f, crank, _plus(crank, (0, -0.15, 0)), 0.08, shade(RIG_IRON, 1.3), steps=8)


def _oil_engine_house(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], wall: float, rise: float
) -> tuple[float, float]:
    """The boarded engine house: battens over its boards, a wide door slid open on the steam
    engine's red flywheel, a window in its gable end and a roof of tarred felt held down by laths.
    Returns where on its roof the engine's exhaust comes out."""
    (u0, u1), (v0, v1) = u, v
    lit, side = _hall(p, f, (u0, u1, v0, v1), 0, wall, RIG_BOARDS)
    half = (v1 - v0) / 2
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.32, (84, 62, 46))
        for s in np.arange(0.28, length - 0.1, 0.5):
            top = wall if face is lit else wall + rise * (1 - abs(s - half) / half)
            _rod(p, face, (s, 0.05), (s, top - 0.05), 0.08, shade(RIG_BOARDS, 0.7))
            _rod(p, face, (s - 0.06, 0.05), (s - 0.06, top - 0.05), 0.03, shade(RIG_BOARDS, 1.18))
    gable = [side.at(0, wall), side.at(v1 - v0, wall), side.at(half, wall + rise)]
    p.polygon(gable, side.tone(RIG_BOARDS))
    for s in np.arange(0.28, v1 - v0 - 0.1, 0.5):
        top = wall + rise * (1 - abs(s - half) / half)
        _rod(p, side, (s, wall), (s, top - 0.08), 0.08, shade(RIG_BOARDS, 0.7))
    door = (0.7, 2.3)
    _pane(p, lit, door[0], door[1], 0, 2.2, (40, 34, 32))
    window = [lit.at(door[0], 0), lit.at(door[1], 0), lit.at(door[1], 2.2), lit.at(door[0], 2.2)]
    with _seen_through(p, window):
        inside = Face(f, u0, v0 + 1.0, True)
        hub = inside.at(1.3, 1.0)
        for r, colour in ((0.95, (150, 48, 40)), (0.8, (34, 30, 30))):
            p.ellipse(hub[0] - r * M, hub[1] - r * M, hub[0] + r * M, hub[1] + r * M, colour)
        for t in np.linspace(0, math.pi, 4, endpoint=False):
            dx, dy = 0.8 * M * math.cos(t), 0.8 * M * math.sin(t)
            _bar(p, (hub[0] - dx, hub[1] - dy), (hub[0] + dx, hub[1] + dy), 0.1 * M, (150, 48, 40))
        p.ellipse(
            hub[0] - 0.15 * M, hub[1] - 0.15 * M, hub[0] + 0.15 * M, hub[1] + 0.15 * M, RIG_IRON
        )
        _rod(p, inside, (1.3, 1.0), (2.6, 0.8), 0.12, (190, 190, 196))
        _pane(p, inside, 2.4, 3.4, 0.5, 1.2, (60, 62, 70))
    _pane(p, lit, door[1], door[1] + 1.6, 0, 2.3, shade(RIG_BOARDS, 1.08), o=0.08)
    for s in (door[1] + 0.05, door[1] + 1.55):
        _rod(p, lit, (s, 0), (s, 2.3), 0.09, shade(RIG_BOARDS, 0.72), o=0.1)
    _rod(p, lit, (door[1] + 0.1, 0.2), (door[1] + 1.5, 2.1), 0.1, shade(RIG_BOARDS, 0.8), o=0.1)
    _rod(p, lit, (door[0] - 0.1, 2.38), (door[1] + 1.8, 2.38), 0.08, RIG_IRON, o=0.1)
    _oil_window(p, lit, u1 - u0 - 1.4, u1 - u0 - 0.6, 1.1, 1.9)
    _oil_window(p, side, half - 0.4, half + 0.4, wall + 0.05, wall + 0.75)
    _oil_window(p, side, 0.5, 1.1, 1.0, 1.8)
    _oil_roof(p, f, u, v, wall, rise)
    return u1 - 1.3, (v0 + v1) / 2 - 0.5


def _oil_window(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A small window of four panes in a weathered frame, the sky catching its upper panes."""
    frame = (172, 156, 128)
    _pane(p, face, s0, s1, z0, z1, frame)
    _pane(p, face, s0 + 0.07, s1 - 0.07, z0 + 0.07, z1 - 0.07, (58, 66, 82))
    _pane(p, face, s0 + 0.07, (s0 + s1) / 2, (z0 + z1) / 2, z1 - 0.07, (104, 122, 146))
    _rod(p, face, ((s0 + s1) / 2, z0 + 0.05), ((s0 + s1) / 2, z1 - 0.05), 0.05, frame)
    _rod(p, face, (s0 + 0.05, (z0 + z1) / 2), (s1 - 0.05, (z0 + z1) / 2), 0.05, frame)
    _rod(p, face, (s0 - 0.05, z0 - 0.04), (s1 + 0.05, z0 - 0.04), 0.07, shade(frame, 1.1))


def _oil_roof(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], wall: float, rise: float
) -> None:
    """A gable roof of tarred felt over (u, v), its ridge running along u, the felt laid in
    strips down the slopes and held by laths, with boards along its verges."""
    (u0, u1), (v0, v1) = u, v
    vm, half, out = (v0 + v1) / 2, (v1 - v0) / 2, 0.35
    pitch = rise / half
    ue0, ue1, ze = u0 - 0.3, u1 + 0.3, wall - out * pitch
    ridge = wall + rise
    back = [(ue0, v1 + out, ze), (ue1, v1 + out, ze), (ue1, vm, ridge), (ue0, vm, ridge)]
    front = [(ue0, v0 - out, ze), (ue1, v0 - out, ze), (ue1, vm, ridge), (ue0, vm, ridge)]
    _flat(p, f, back, shade(RIG_TAR, 0.86), 0.7)
    _flat(p, f, front, RIG_TAR, 0.7)
    for uk in np.arange(ue0 + 0.45, ue1 - 0.2, 0.9):
        _rod3(p, f, (uk, v0 - out, ze), (uk, vm, ridge), 0.07, shade(RIG_TAR, 1.45))
        _rod3(p, f, (uk + 0.45, v0 - out, ze), (uk + 0.45, vm, ridge), 0.03, shade(RIG_TAR, 0.75))
    _rod3(p, f, (ue0, vm, ridge + 0.04), (ue1, vm, ridge + 0.04), 0.14, shade(RIG_TAR, 1.6))
    verge = shade(RIG_WEATHERED, 0.92)
    _rod3(p, f, (ue1, v0 - out, ze - 0.04), (ue1, vm, ridge), 0.12, verge)
    _rod3(p, f, (ue1, vm, ridge), (ue1, v1 + out, ze - 0.04), 0.12, shade(verge, 0.8))
    _rod3(p, f, (ue0, v0 - out, ze - 0.06), (ue1, v0 - out, ze - 0.06), 0.1, shade(verge, 0.9))


def _oil_cordwood(p: Painter, f: Frame, u: tuple[float, float], v: float, rows: int) -> None:
    """A stack of cordwood for the boiler, split logs lying back from the viewer between posts,
    their pale cut ends towards them."""
    u0, u1 = u
    r = 0.17
    for row in range(rows):
        z = r + row * 2 * r * 0.88
        for k, uk in enumerate(np.arange(u0 + r, u1 - r * 0.5, 2 * r * 0.98)):
            jitter = ((k * 7 + row * 3) % 5 - 2) * 0.02
            a = (uk + jitter, v, z)
            _cylinder(p, f, (uk + jitter, v + 0.9, z), a, r, RIG_BARK, steps=8)
            c = (uk + jitter, v - 0.005, z)
            _flat(p, f, _round(c, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), r * 0.86, 10), RIG_LOG)
            _flat(
                p, f, _round(c, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), r * 0.35, 6), shade(RIG_LOG, 0.8)
            )
    for uk in (u0 - 0.05, u1 + 0.05):
        _oil_post(p, f, (uk, v, 0), (uk, v, rows * 2 * r * 0.9 + 0.1), 0.12, RIG_BARK)


def _oil_boiler(p: Painter, f: Frame, u: tuple[float, float], v: float) -> Point:
    """A boiler lying in its brick setting, its fire glowing through the open door at its end,
    a steam dome on top and a tall iron stack held by guy wires. Returns the top of the stack."""
    u0, u1 = u
    at = _straight(0, 0, 0)
    _block(p, f, at, (u0, u1), (-(v + 1.0), -(v - 1.0)), (0, 1.3), RIG_BRICK, shade(RIG_BRICK, 0.9))
    for z in np.arange(0.22, 1.3, 0.22):
        _rod3(p, f, (u0, v - 1.0, z), (u1, v - 1.0, z), 0.03, shade(RIG_BRICK, 0.66))
        _rod3(p, f, (u1, v - 1.0, z), (u1, v + 1.0, z), 0.03, shade(RIG_BRICK, 0.55))
    face = Face(f, u1, v - 1.0, False)
    _pane(p, face, 0.45, 1.55, 0.25, 1.05, (40, 36, 36))
    _pane(p, face, 0.6, 1.4, 0.35, 0.9, RIG_FIRE, k=1.25)
    _pane(p, face, 0.72, 1.28, 0.45, 0.78, (255, 226, 140), k=1.25)
    _rod(p, face, (0.4, 1.1), (1.6, 1.1), 0.08, RIG_IRON)
    shell = shade(RIG_IRON, 1.15)
    _cylinder(
        p, f, (u0 + 0.15, v, 1.95), (u1 - 0.1, v, 1.95), 0.78, shell, cap=RIG_IRON, gloss=0.18
    )
    for uk in np.linspace(u0 + 0.6, u1 - 0.5, 4):
        ring = _round((uk, v, 1.95), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 0.8, 16)
        seen = [q for q in ring if _dot((0.0, q[1] - v, q[2] - 1.95), _towards()) > -0.1]
        _line3(p, f, seen, 0.05, shade(RIG_IRON, 0.7))
    _turned3(p, f, (u0 + 1.6, v, 2.6), [(0, 0.3), (0.5, 0.3), (0.62, 0.18)], shell, cap=shell)
    _cylinder(p, f, (u0 + 1.6, v, 3.2), (u0 + 1.6, v, 3.55), 0.06, RIG_BRASS, steps=6)
    stack = (u0 + 0.5, v, 2.4)
    tip = (u0 + 0.5, v, 11.0)
    for du, dv in ((-2.6, 2.0), (2.6, 1.4), (0.4, -3.0)):
        _rod3(p, f, (stack[0] + du, v + dv, 0), (tip[0], v, 8.6), 0.03, (96, 96, 100))
    _cylinder(p, f, stack, tip, 0.32, RIG_IRON, cap=(24, 22, 24), gloss=0.16)
    _cylinder(p, f, (tip[0], v, 10.6), (tip[0], v, 11.0), 0.4, shade(RIG_IRON, 0.9), steps=12)
    for z in (4.5, 7.5):
        _cylinder(p, f, (tip[0], v, z), (tip[0], v, z + 0.12), 0.34, shade(RIG_IRON, 0.7), steps=12)
    return f.at(*tip)


def _oil_smoke(p: Painter, x: float, y: float, puffs: int, colour: RGB, size: float) -> None:
    """Smoke rising from (x, y) in `puffs` soft puffs of `colour`, each wider and fainter,
    drifting away to the right."""
    for i in range(puffs):
        r = (0.45 + 0.3 * i) * M * size
        cx = x + (0.5 * i + 0.12 * i * i) * M * size
        cy = y - (0.6 + 0.95 * i) * M * size
        p.soft([(cx - r, cy - r, cx + r, cy + r)], colour, 0.92 - 0.12 * i, 0.3)


def _oil_wood_tank(p: Painter, f: Frame, u: float, v: float, r: float, tall: float) -> None:
    """A round wooden storage tank on its sills: staves bound by iron hoops, dark where crude has
    seeped through at the foot, under a low cone of boards with a hatch on top."""
    for dv in (-0.9, 0.9):
        _block(
            p, f, _straight(u, v + dv, 0), (-r - 0.3, r + 0.3), (-0.12, 0.12), (0, 0.18), RIG_OILED
        )
    _turned3(p, f, (u, v, 0.18), [(0, r), (tall, r)], RIG_STAVE)
    seen = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 40)
    for t in seen[1::2]:
        n = (math.cos(t), math.sin(t), 0.0)
        a = (u + r * n[0], v + r * n[1], 0.2)
        b = (u + r * n[0], v + r * n[1], 0.18 + tall)
        _rod3(p, f, a, b, 0.035, shade(RIG_STAVE, _tone(n) * 0.74))
    stain = [(u + r * math.cos(t), v + r * math.sin(t), 0.18) for t in seen]
    stain += [
        (u + r * math.cos(t), v + r * math.sin(t), 0.18 + 0.5 + 0.25 * math.sin(5 * t))
        for t in seen[::-1]
    ]
    p.glaze([f.at(*q) for q in stain], RIG_CRUDE, 0.55)
    for z in (0.45, 1.15, 1.85, 2.55, tall - 0.05):
        ring = [
            (u + (r + 0.03) * math.cos(t), v + (r + 0.03) * math.sin(t), 0.18 + z) for t in seen
        ]
        _line3(p, f, ring, 0.1, RIG_HOOP)
    roof = (u, v, 0.18 + tall)
    _oil_cone(p, f, roof, r + 0.2, 0.85, RIG_WEATHERED, 28)
    _block(
        p,
        f,
        _straight(u - 0.5, v - 0.3, roof[2] + 0.42),
        (-0.32, 0.32),
        (-0.32, 0.32),
        (0, 0.2),
        shade(RIG_WEATHERED, 0.9),
    )


def _oil_iron_tank(p: Painter, f: Frame, u: float, v: float, r: float, tall: float) -> None:
    """A riveted iron storage tank painted in red oxide: courses of plates with their seams and
    rows of rivets, a ladder up its side and a shallow cone of a roof."""
    _turned3(p, f, (u, v, 0), [(0, r), (tall, r)], RIG_OXIDE)
    seen = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 48)
    courses = 4
    for k in range(1, courses):
        z = tall * k / courses
        lip = [(u + (r + 0.02) * math.cos(t), v + (r + 0.02) * math.sin(t), z) for t in seen]
        under = [(q[0], q[1], q[2] - 0.07) for q in lip]
        _line3(p, f, under, 0.05, shade(RIG_OXIDE, 0.6))
        _line3(p, f, lip, 0.04, shade(RIG_OXIDE, 1.22))
        for t in seen[1::2]:
            n = (math.cos(t), math.sin(t), 0.0)
            x, y = f.at(u + (r + 0.03) * n[0], v + (r + 0.03) * n[1], z - 0.16)
            p.blob(
                x - 0.03 * M,
                y - 0.03 * M,
                x + 0.03 * M,
                y + 0.03 * M,
                shade(RIG_OXIDE, _tone(n) * 1.18),
            )
    for k in range(courses):
        z0, z1 = tall * k / courses + 0.02, tall * (k + 1) / courses - 0.07
        for t in seen[3 + (k % 2) * 5 :: 10]:
            n = (math.cos(t), math.sin(t), 0.0)
            a = (u + (r + 0.01) * n[0], v + (r + 0.01) * n[1], z0)
            b = (u + (r + 0.01) * n[0], v + (r + 0.01) * n[1], z1)
            _rod3(p, f, a, b, 0.03, shade(RIG_OXIDE, _tone(n) * 0.72))
    t = -0.45 * math.pi
    n = (math.cos(t), math.sin(t), 0.0)
    for dt in (-0.07, 0.07):
        a = (u + (r + 0.15) * math.cos(t + dt), v + (r + 0.15) * math.sin(t + dt), 0)
        _rod3(p, f, a, (a[0], a[1], tall + 0.4), 0.05, (60, 58, 62))
    for z in np.arange(0.3, tall, 0.35):
        a = (u + (r + 0.15) * math.cos(t - 0.07), v + (r + 0.15) * math.sin(t - 0.07), z)
        b = (u + (r + 0.15) * math.cos(t + 0.07), v + (r + 0.15) * math.sin(t + 0.07), z)
        _rod3(p, f, a, b, 0.04, (90, 88, 92))
    _oil_cone(p, f, (u, v, tall), r + 0.1, 0.8, (96, 92, 94), 32)
    _turned3(p, f, (u, v, tall + 0.7), [(0, 0.28), (0.25, 0.28)], (80, 78, 82), cap=(70, 68, 72))
    stain = [(u + r * math.cos(s), v + r * math.sin(s), 0.02) for s in seen]
    stain += [
        (u + r * math.cos(s), v + r * math.sin(s), 0.35 + 0.2 * math.sin(3 * s)) for s in seen[::-1]
    ]
    p.glaze([f.at(*q) for q in stain], RIG_CRUDE, 0.4)


def _oil_line(p: Painter, f: Frame, points: list[Vec], r: float = 0.1) -> None:
    """An iron pipe through `points`, with a collar at every joint, carried on little trestles
    where it runs low over the ground."""
    for a, b in pairwise(points):
        _cylinder(p, f, a, b, r, RIG_IRON, steps=8, gloss=0.2)
        length = math.dist(a, b)
        if a[2] == b[2] and a[2] < 0.8:
            for k in range(1, int(length / 2.2) + 1):
                t = k / (int(length / 2.2) + 1)
                q = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
                _oil_post(p, f, (q[0], q[1], 0), (q[0], q[1], q[2] - r), 0.12, RIG_WEATHERED)
    for q in points[1:-1]:
        _cylinder(p, f, _plus(q, (0, 0, -0.01)), _plus(q, (0, 0, 0.01)), r * 1.5, RIG_IRON, steps=8)


def _oil_cask(p: Painter, f: Frame, a: Vec, b: Vec, wood: RGB) -> None:
    """A barrel lying from head `a` to head `b`, its belly swelling, bound by dark hoops."""
    mid = tuple((a[i] + b[i]) / 2 for i in range(3))
    halves = [(a, mid, 0.27, 0.32), (mid, b, 0.32, 0.27)]
    w = tuple(b[i] - a[i] for i in range(3))
    if _dot(w, _towards()) < 0:
        halves.reverse()
    for q0, q1, r0, r1 in halves:
        _cylinder(p, f, q0, q1, r0, wood, r1=r1, steps=10, gloss=0.15)
    head = a if _dot(w, _towards()) < 0 else b
    _flat(p, f, _oil_disc(head, w, 0.2), shade(wood, 1.12))
    for t in (0.16, 0.84):
        q = tuple(a[i] + w[i] * t for i in range(3))
        ring = _oil_disc(q, w, 0.31)
        seen = [c for c in ring if _dot(tuple(c[i] - q[i] for i in range(3)), _towards()) > -0.05]
        _line3(p, f, seen, 0.06, RIG_HOOP)


def _oil_disc(centre: Vec, axis: Vec, r: float) -> list[Vec]:
    """The rim of a disc `r` round `centre` square to `axis`."""
    length = math.sqrt(_dot(axis, axis)) or 1.0
    w = (axis[0] / length, axis[1] / length, axis[2] / length)
    ref = (0.0, 0.0, 1.0) if abs(w[2]) < 0.9 else (1.0, 0.0, 0.0)
    e1 = (
        w[1] * ref[2] - w[2] * ref[1],
        w[2] * ref[0] - w[0] * ref[2],
        w[0] * ref[1] - w[1] * ref[0],
    )
    n1 = math.sqrt(_dot(e1, e1))
    e1 = (e1[0] / n1, e1[1] / n1, e1[2] / n1)
    e2 = (w[1] * e1[2] - w[2] * e1[1], w[2] * e1[0] - w[0] * e1[2], w[0] * e1[1] - w[1] * e1[0])
    return _round(centre, e1, e2, r, 14)


def _oil_cone(
    p: Painter, f: Frame, centre: Vec, r: float, rise: float, colour: RGB, steps: int = 24
) -> None:
    """A low cone of a roof `r` metres round on `centre`, rising `rise` to its point, each facet
    toward the viewer toned by the light, with a line down every other one."""
    u, v, z = centre
    apex = (u, v, z + rise)
    for k in range(steps):
        t0, t1 = 2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps
        a = (u + r * math.cos(t0), v + r * math.sin(t0), z)
        b = (u + r * math.cos(t1), v + r * math.sin(t1), z)
        n = _normal([a, b, apex])
        if n[2] < 0:
            n = (-n[0], -n[1], -n[2])
        if _dot(n, _towards()) <= 0:
            continue
        tone = shade(colour, _tone(n))
        p.polygon([f.at(*a), f.at(*b), f.at(*apex)], tone)
        if k % 2 == 0:
            _rod3(p, f, a, apex, 0.03, shade(tone, 0.8))
    rim = [
        (u + r * math.cos(t), v + r * math.sin(t), z)
        for t in np.linspace(-0.75 * math.pi, 0.25 * math.pi, 16)
    ]
    _line3(p, f, rim, 0.06, shade(colour, 0.6))


def _oil_cask_up(p: Painter, f: Frame, u: float, v: float, wood: RGB, z: float = 0.0) -> None:
    """A barrel standing on its end at (u, v, z), bound by dark hoops, a bung in its head."""
    _turned3(p, f, (u, v, z), [(0, 0.27), (0.43, 0.32), (0.86, 0.27)], wood, cap=shade(wood, 1.1))
    seen = np.linspace(-0.75 * math.pi, 0.25 * math.pi, 12)
    for h, r in ((0.12, 0.29), (0.3, 0.315), (0.56, 0.315), (0.74, 0.29)):
        _line3(
            p, f, [(u + r * math.cos(t), v + r * math.sin(t), z + h) for t in seen], 0.06, RIG_HOOP
        )
    x, y = f.at(u + 0.08, v - 0.05, z + 0.87)
    p.blob(x - 0.06 * M, y - 0.04 * M, x + 0.06 * M, y + 0.04 * M, shade(wood, 0.55))


def _oil_cask_pile(
    p: Painter, f: Frame, u: float, v: float, rows: tuple[int, ...], woods: tuple[RGB, ...]
) -> None:
    """Barrels lying in a pyramid at (u, v), `rows` of them from the bottom up, their heads
    towards the viewer, the barrels painted in turn from `woods`."""
    k = 0
    for row, count in enumerate(rows):
        z = 0.31 + row * 0.53
        for i in range(count):
            uk = u + i * 0.66 + row * 0.33
            _oil_cask(p, f, (uk, v + 0.86, z), (uk, v, z), woods[k % len(woods)])
            k += 1


def _oil_dray(p: Painter, f: Frame, u: float, v: float) -> None:
    """A four-wheeled dray in green with red wheels standing along u from (u, v), loaded with six
    barrels standing on end, its shafts reaching forward."""
    far, near = _straight(0, v + 0.82, 0), _straight(0, v - 0.82, 0)
    for a, r in ((u + 0.6, 0.55), (u + 2.9, 0.45)):
        _wheel(p, f, far, a, 0, r, shade(RIG_WHEEL, 0.75), spokes=10)
    _block(p, f, _straight(u, v, 0.5), (0.3, 3.2), (-0.3, 0.3), (0, 0.22), RIG_HARNESS)
    _block(
        p,
        f,
        _straight(u, v, 0.78),
        (0, 3.4),
        (-0.85, 0.85),
        (0, 0.2),
        RIG_WAGON,
        shade(RIG_WAGON, 1.1),
    )
    for dv in (0.4, -0.4):
        for a in (0.55, 1.25, 1.95, 2.65):
            if dv > 0 or a < 2.6:
                _oil_cask_up(
                    p, f, u + a, v + dv, RIG_BLUE if (a * 10 + dv) % 3 < 1 else RIG_OAK, 0.98
                )
    for dv in (0.55, -0.55):
        _rod3(
            p,
            f,
            (u + 3.4, v + dv, 0.95),
            (u + 5.3, v + dv * 0.8, 1.25),
            0.09,
            shade(RIG_WAGON, 0.8),
        )
    for a, r in ((u + 0.6, 0.55), (u + 2.9, 0.45)):
        _wheel(p, f, near, a, 0, r, RIG_WHEEL, spokes=10)


def _oil_horse(p: Painter, f: Frame, u: float, v: float, facing: int, coat: RGB) -> None:
    """A heavy chestnut draught horse standing at (u, v) along u, its head towards +u if `facing`
    is 1, a seventh over its true size like the hands: a flaxen mane and tail, a white blaze, pale
    feathered feet, a black collar with brass hames and its harness."""
    k = 1.15

    def at(s: float, z: float, d: float = 0.0) -> Point:
        return f.at(u + facing * s * k, v + d * k, z * k)

    def oval(s: float, z: float, ls: float, lz: float, d: float) -> list[Point]:
        turns = np.linspace(0, 2 * math.pi, 20, endpoint=False)
        return [at(s + ls * math.cos(a), z + lz * math.sin(a), d) for a in turns]

    dark, mane, hoof = shade(coat, 0.6), RIG_FLAXEN, (50, 44, 40)
    feather = (226, 216, 194)
    m = M * k
    for s in (0.5, -0.55):
        _bar(p, at(s, 1.05, 0.24), at(s + 0.06, 0.1, 0.24), 0.2 * m, shade(coat, 0.56))
        _bar(p, at(s + 0.06, 0.28, 0.24), at(s + 0.06, 0.02, 0.24), 0.22 * m, shade(feather, 0.75))
    p.polygon(
        [at(-0.84, 1.48), at(-1.0, 1.1), at(-1.04, 0.62), at(-0.92, 0.64), at(-0.78, 1.2)],
        shade(mane, 0.9),
    )
    p.polygon(oval(0, 1.22, 0.86, 0.4, 0.2), shade(coat, 0.74))
    p.polygon(oval(-0.55, 1.3, 0.4, 0.4, -0.1), coat)
    p.polygon(oval(0.5, 1.24, 0.4, 0.41, -0.1), coat)
    p.polygon(oval(0, 1.2, 0.8, 0.38, -0.12), coat)
    p.polygon(oval(0, 0.98, 0.64, 0.13, -0.14), shade(coat, 0.82))
    p.polygon(oval(-0.2, 1.5, 0.6, 0.08, -0.14), shade(coat, 1.14))
    p.polygon(oval(-0.6, 1.5, 0.22, 0.1, -0.14), shade(coat, 1.12))
    head = [
        (0.32, 1.6),
        (0.66, 1.94),
        (0.96, 2.16),
        (1.1, 2.18),
        (1.46, 1.72),
        (1.6, 1.52),
        (1.56, 1.36),
        (1.34, 1.36),
        (1.1, 1.5),
        (0.98, 1.3),
        (0.88, 0.98),
        (0.42, 0.98),
    ]
    p.polygon([at(s, z, -0.1) for s, z in head], coat)
    p.polygon(
        [at(s, z, -0.11) for s, z in ((1.3, 1.36), (1.6, 1.52), (1.56, 1.36))], shade(coat, 0.7)
    )
    _bar(p, at(1.18, 2.02, -0.12), at(1.5, 1.5, -0.12), 0.09 * m, (240, 236, 226))
    p.polygon([at(s, z, -0.1) for s, z in ((0.98, 2.12), (1.0, 2.38), (1.13, 2.14))], dark)
    _bar(p, at(0.3, 1.7, -0.1), at(1.02, 2.22, -0.1), 0.18 * m, mane)
    p.polygon(oval(1.14, 1.9, 0.06, 0.06, -0.11), (24, 20, 20))
    _bar(p, at(0.6, 1.98, -0.12), at(0.9, 1.02, -0.12), 0.26 * m, RIG_HARNESS)
    _bar(p, at(0.64, 2.1, -0.13), at(0.84, 1.36, -0.13), 0.07 * m, RIG_BRASS)
    _bar(p, at(1.1, 2.0, -0.12), at(1.42, 1.5, -0.12), 0.05 * m, RIG_HARNESS)
    p.polygon(oval(0.0, 1.55, 0.2, 0.09, -0.15), RIG_HARNESS)
    _bar(p, at(0.08, 1.6, -0.15), at(0.08, 0.95, -0.15), 0.12 * m, RIG_HARNESS)
    _bar(p, at(-0.7, 1.45, -0.15), at(-0.9, 1.0, -0.15), 0.08 * m, RIG_HARNESS)
    _bar(p, at(-0.9, 1.0, -0.15), at(0.1, 1.05, -0.15), 0.07 * m, RIG_HARNESS)
    for s, knee in ((0.52, 0.0), (-0.58, -0.12)):
        hock = (s + knee, 0.56)
        _bar(p, at(s, 1.1, -0.2), at(*hock, -0.2), 0.26 * m, coat)
        _bar(p, at(*hock, -0.2), at(s, 0.14, -0.2), 0.2 * m, shade(coat, 0.8))
        _bar(p, at(s, 0.3, -0.2), at(s, 0.04, -0.2), 0.24 * m, feather)
        _bar(p, at(s - 0.1, 0.03, -0.2), at(s + 0.12, 0.03, -0.2), 0.08 * m, hoof)


def _oil_hand(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    shirt: RGB,
    pose: str,
    facing: int = 1,
    z: float = 0.0,
) -> None:
    """A hand of the oil field standing on (u, v, z), a seventh over his true size: dark trousers
    smeared with oil, braces over a shirt of `shirt` with its sleeves rolled, a slouch hat; rolling
    a barrel if `pose` is "push", feeding the boiler a log if "stoke", throwing up an arm if
    "wave", working a lever if "lever", holding a horse's bridle if "lead", skimming with a long
    dipper if "skim", hands on hips if "stand"; facing right or with `facing` -1 left."""
    x, y = f.at(u, v, z)
    s = 1.15 * M
    fc = facing
    lean = {
        "push": 0.46,
        "stoke": 0.3,
        "wave": -0.06,
        "lever": 0.06,
        "lead": 0.05,
        "skim": 0.28,
        "stand": 0.0,
    }[pose]
    hip = (x, y - 0.9 * s)
    shoulder = (x + fc * lean * s, y - 1.46 * s)
    stride = {"push": 0.32, "wave": 0.26, "skim": 0.2}.get(pose, 0.13)
    p.blob(x - 0.32 * s, y - 0.08 * s, x + 0.48 * s, y + 0.1 * s, (28, 26, 24), 80)
    for d, tone in ((-stride, 0.78), (stride, 1.0)):
        foot = (x + fc * d * s, y)
        _bar(p, (hip[0] + fc * d * 0.25 * s, hip[1]), foot, 0.19 * s, shade(RIG_TROUSERS, tone))
        p.blob(
            foot[0] - 0.1 * s,
            foot[1] - 0.07 * s,
            foot[0] + 0.14 * s,
            foot[1] + 0.03 * s,
            (34, 28, 26),
        )
    p.blob(x - 0.12 * s, y - 0.55 * s, x + 0.02 * s, y - 0.35 * s, RIG_CRUDE)
    body = [
        (hip[0] - 0.19 * s, hip[1]),
        (hip[0] + 0.19 * s, hip[1]),
        (shoulder[0] + 0.21 * s, shoulder[1]),
        (shoulder[0] - 0.21 * s, shoulder[1]),
    ]
    p.polygon(body, shirt)
    p.polygon([body[1], body[2], (shoulder[0] + 0.03 * s, shoulder[1]), hip], shade(shirt, 0.78))
    for d in (-0.09, 0.09):
        _bar(
            p, (hip[0] + d * s, hip[1]), (shoulder[0] + d * s, shoulder[1]), 0.045 * s, (44, 38, 36)
        )
    hands = {
        "push": ((x + fc * 0.74 * s, y - 0.66 * s), (x + fc * 0.7 * s, y - 0.6 * s)),
        "stoke": ((x + fc * 0.62 * s, y - 0.95 * s), (x + fc * 0.56 * s, y - 0.9 * s)),
        "wave": (
            (shoulder[0] - fc * 0.2 * s, shoulder[1] - 0.62 * s),
            (x + fc * 0.3 * s, y - 0.85 * s),
        ),
        "lever": ((x + fc * 0.42 * s, y - 1.5 * s), (x + fc * 0.4 * s, y - 1.25 * s)),
        "lead": ((x + fc * 0.58 * s, y - 1.5 * s), (x - fc * 0.1 * s, y - 0.86 * s)),
        "skim": ((x + fc * 0.5 * s, y - 1.1 * s), (x + fc * 0.3 * s, y - 1.3 * s)),
        "stand": ((x - 0.26 * s, y - 0.95 * s), (x + 0.26 * s, y - 0.95 * s)),
    }[pose]
    for hand, tone in zip(hands, (0.86, 1.0), strict=True):
        side = -1 if hand is hands[0] else 1
        sh = (shoulder[0] + side * 0.17 * s * fc, shoulder[1] + 0.04 * s)
        elbow = ((sh[0] + hand[0]) / 2 + fc * 0.06 * s, (sh[1] + hand[1]) / 2 + 0.08 * s)
        _bar(p, sh, elbow, 0.13 * s, shade(shirt, tone))
        _bar(p, elbow, hand, 0.1 * s, shade(RIG_SKIN, tone))
        p.blob(
            hand[0] - 0.06 * s, hand[1] - 0.06 * s, hand[0] + 0.06 * s, hand[1] + 0.06 * s, RIG_SKIN
        )
    if pose == "stoke":
        a, b = hands[0], (hands[0][0] + fc * 0.55 * s, hands[0][1] + 0.12 * s)
        _bar(p, (a[0] - fc * 0.2 * s, a[1] - 0.04 * s), b, 0.16 * s, RIG_BARK)
        p.blob(b[0] - 0.08 * s, b[1] - 0.08 * s, b[0] + 0.08 * s, b[1] + 0.08 * s, RIG_LOG)
    elif pose == "lever":
        _bar(
            p,
            (x + fc * 0.48 * s, y - 0.2 * s),
            (x + fc * 0.38 * s, y - 1.75 * s),
            0.07 * s,
            RIG_IRON,
        )
    elif pose == "skim":
        tip = (x + fc * 1.9 * s, y + 0.15 * s)
        _bar(p, (x + fc * 0.15 * s, y - 1.45 * s), tip, 0.06 * s, (176, 146, 104))
        p.blob(tip[0] - 0.14 * s, tip[1] - 0.08 * s, tip[0] + 0.14 * s, tip[1] + 0.08 * s, RIG_IRON)
    hx, hy = shoulder[0] + fc * 0.05 * s, shoulder[1] - 0.17 * s
    _bar(p, (hx, hy + 0.1 * s), (hx, hy + 0.2 * s), 0.1 * s, shade(RIG_SKIN, 0.85))
    p.blob(hx - 0.12 * s, hy - 0.12 * s, hx + 0.12 * s, hy + 0.13 * s, RIG_SKIN)
    p.blob(hx + 0.01 * s, hy - 0.02 * s, hx + 0.12 * s, hy + 0.1 * s, shade(RIG_SKIN, 0.82))
    p.blob(hx - 0.26 * s, hy - 0.13 * s, hx + 0.26 * s, hy - 0.02 * s, RIG_HAT)
    p.blob(hx - 0.14 * s, hy - 0.3 * s, hx + 0.14 * s, hy - 0.06 * s, shade(RIG_HAT, 1.15))


def _oil_stream(p: Painter, points: list[Point], wide: float, colour: RGB, alpha: float) -> None:
    """A thin see-through stream of `colour` along `points` on the screen, `wide` units across."""
    for (ax, ay), (bx, by) in pairwise(points):
        length = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = -(by - ay) / length * wide / 2, (bx - ax) / length * wide / 2
        p.glaze(
            [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)],
            colour,
            alpha,
        )


def _oil_gusher_column(
    p: Painter, f: Frame, rig: Rig, z: tuple[float, float], wide: tuple[float, float]
) -> None:
    """The black column of crude shooting up out of the casing from `z[0]` to `z[1]` metres,
    swelling from `wide[0]` to `wide[1]` metres across as it rises, a brown gleam on its lit side
    and a sheen down its middle."""
    u, v, *_ = rig
    (z0, z1), (w0, w1) = z, wide
    left, right, gleam, core = [], [], [], []
    steps = 18
    for k in range(steps + 1):
        t = k / steps
        h = z0 + (z1 - z0) * t
        w = (w0 + (w1 - w0) * t + 0.04 * math.sin(k * 1.9)) * M / 2
        x, y = f.at(u, v, h)
        left.append((x - w, y))
        right.append((x + w, y))
        gleam.append((x - w * 0.55, y))
        core.append((x + w * 0.1, y))
    p.polygon(left + right[::-1], RIG_CRUDE)
    _oil_stream(p, gleam, 0.1 * M, (138, 96, 52), 0.75)
    _oil_stream(p, core, 0.06 * M, (96, 98, 120), 0.45)


def _oil_arc(
    cx: float, cy: float, side: int, spread: float, drop: float, wind: float
) -> list[Point]:
    """The path on the screen of a stream of crude thrown out of the gusher's head at (cx, cy)
    towards `side`, `spread` metres out for every one it falls at first, carried right by `wind`,
    down to `drop` metres under the head."""
    path: list[Point] = []
    t = 0.0
    while True:
        d = side * spread * t + wind * t * t
        h = 1.3 * t - 1.6 * t * t
        path.append((cx + d * M, cy - h * M))
        if h < -drop:
            return path
        t += 0.04


def _oil_ribbon(path: list[Point], wide: tuple[float, float]) -> tuple[list[Point], list[Point]]:
    """The two edges of a ribbon along `path`, `wide[0]` units across at its start narrowing to
    `wide[1]` at its end."""
    n = len(path)
    edge_a, edge_b = [], []
    for i, (x, y) in enumerate(path):
        ax, ay = path[max(i - 1, 0)]
        bx, by = path[min(i + 1, n - 1)]
        length = math.hypot(bx - ax, by - ay) or 1.0
        w = (wide[0] + (wide[1] - wide[0]) * i / (n - 1)) / 2
        nx, ny = -(by - ay) / length * w, (bx - ax) / length * w
        edge_a.append((x + nx, y + ny))
        edge_b.append((x - nx, y - ny))
    return edge_a, edge_b


def _oil_gusher_spray(p: Painter, f: Frame, rig: Rig, rng: random.Random) -> None:
    """The crude bursting over the crown: the column standing on above it, a heavy black head of
    spray on its top and streams arching out of it all round like a fountain, drifting with the
    wind, breaking into drops and a fine rain down to the ground."""
    u, v, tall, *_ = rig
    top = tall + 3.4
    _oil_gusher_column(p, f, rig, (tall - 0.4, top), (0.85, 1.1))
    cx, cy = f.at(u, v, top)
    ground = f.at(u, v, 0)[1]
    streams = [(-1, s, 2.4 + 0.9 * k) for k, s in enumerate((0.75, 1.2, 1.7, 2.2))]
    streams += [(1, s, 2.8 + 1.0 * k) for k, s in enumerate((0.35, 0.8, 1.3, 1.8, 2.3))]
    for side, spread, drop in sorted(streams, key=lambda q: -q[1]):
        path = _oil_arc(cx, cy - 0.35 * M, side, spread, drop, 0.28)
        edge_a, edge_b = _oil_ribbon(path, (0.95 * M, 0.2 * M))
        p.polygon(edge_a + edge_b[::-1], (30, 25, 23))
        lit = edge_b if side < 0 else edge_a
        _oil_stream(p, lit[: len(lit) * 2 // 3], 0.07 * M, (140, 100, 58), 0.6)
        x, y = path[-1]
        for j in range(4):
            gx = x + (side * 0.1 + 0.12) * M * (j + 1) + rng.uniform(-0.1, 0.1) * M
            gy = y + (0.5 + 0.65 * j) * M
            _bar(
                p,
                (gx, gy - 0.22 * M),
                (gx + 0.03 * M, gy + 0.12 * M),
                (0.14 - 0.02 * j) * M,
                (34, 28, 26),
            )
        rain = [(x + 0.1 * M, y + 3.2 * M), (x + 0.5 * M, ground - 0.2 * M)]
        _oil_stream(p, rain, 0.06 * M, (30, 26, 24), 0.2)
    head = [
        (0.0, 0.2, 0.75),
        (-0.6, 0.0, 0.55),
        (0.65, 0.05, 0.6),
        (0.1, 0.75, 0.55),
        (-0.35, 0.55, 0.45),
        (0.5, 0.5, 0.45),
    ]
    p.soft(
        [
            (cx + (dx - r) * M, cy - (dz + r) * M, cx + (dx + r) * M, cy - (dz - r) * M)
            for dx, dz, r in head
        ],
        (28, 24, 22),
        0.98,
        0.06,
    )
    for dx, dz, r in ((-0.42, 0.62, 0.22), (-0.7, 0.15, 0.15), (0.05, 1.0, 0.13)):
        x, y = cx + dx * M, cy - dz * M
        p.blob(x - r * M, y - r * 0.7 * M, x + r * M, y + r * 0.7 * M, (122, 92, 64))
    for _ in range(18):
        a = rng.uniform(-math.pi, 0.1)
        reach = rng.uniform(1.0, 2.0)
        gx, gy = cx + math.cos(a) * reach * M * 1.25, cy - 0.3 * M + math.sin(a) * reach * M * 0.9
        long = rng.uniform(0.12, 0.24) * M
        _bar(
            p, (gx - math.cos(a) * long, gy - math.sin(a) * long), (gx, gy), 0.12 * M, (36, 30, 28)
        )


def _oil_sump(p: Painter, f: Frame, plan: Plan, depth: float) -> None:
    """A sump dug into the ground to `plan` (u, v), its far banks showing down to the crude in it,
    black and still, a slick of colours and the sky shining on it."""
    rim = [f.at(u, v) for u, v in plan]
    p.polygon(rim, (78, 62, 46))
    cu = sum(u for u, _ in plan) / len(plan)
    cv = sum(v for _, v in plan) / len(plan)
    inner = [(cu + (u - cu) * 0.94, cv + (v - cv) * 0.94) for u, v in plan]
    surface = _clip([f.at(u, v, -depth) for u, v in inner], rim)
    if len(surface) >= 3:
        p.polygon(surface, RIG_CRUDE)
    sheen = [(cu + (u - cu) * 0.5 - 0.4, cv + (v - cv) * 0.35 + 0.3) for u, v in plan]
    sheen_pts = _clip([f.at(u, v, -depth) for u, v in sheen], surface)
    if len(sheen_pts) >= 3:
        p.polygon(sheen_pts, RIG_GLOSS)
    for k, colour in enumerate(((120, 84, 120), (84, 120, 112), (150, 120, 60))):
        a = f.at(cu - 1.2 + 0.4 * k, cv - 0.6 + 0.2 * k, -depth)
        b = f.at(cu + 0.4 + 0.3 * k, cv - 0.2 + 0.25 * k, -depth)
        _bar(p, a, b, 0.07 * M, colour)
    x, y = f.at(cu - 0.6, cv + 0.4, -depth)
    p.blob(x - 0.5 * M, y - 0.1 * M, x + 0.5 * M, y + 0.1 * M, (160, 168, 196))


def _oil_launder(p: Painter, f: Frame, a: Vec, b: Vec) -> None:
    """A wooden trough on trestles carrying crude from a rig down to the sump, black inside."""
    _beam(p, f, a, b, 0.42, 0.26, shade(RIG_WEATHERED, 0.8))
    _rod3(p, f, _plus(a, (0, 0, 0.13)), _plus(b, (0, 0, 0.13)), 0.22, RIG_CRUDE)
    for t in (0.3, 0.7):
        q = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        _oil_post(p, f, (q[0], q[1], 0), (q[0], q[1], q[2] - 0.13), 0.12, RIG_WEATHERED)


def _oil_planks(
    p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float], seed: int
) -> None:
    """A walk of planks thrown down across the mud from `a` to `b` (u, v), each laid across the
    way, worn and uneven."""
    rng = random.Random(seed)
    (au, av), (bu, bv) = a, b
    length = math.hypot(bu - au, bv - av)
    du, dv = (bu - au) / length, (bv - av) / length
    nu, nv = -dv, du
    t = 0.0
    while t < length:
        wide = rng.uniform(0.26, 0.34)
        half = rng.uniform(0.6, 0.75)
        off = rng.uniform(-0.12, 0.12)
        cu, cv = au + du * (t + wide / 2), av + dv * (t + wide / 2)
        quad = [
            (cu + nu * (off - half) - du * wide / 2, cv + nv * (off - half) - dv * wide / 2, 0.06),
            (cu + nu * (off + half) - du * wide / 2, cv + nv * (off + half) - dv * wide / 2, 0.06),
            (cu + nu * (off + half) + du * wide / 2, cv + nv * (off + half) + dv * wide / 2, 0.06),
            (cu + nu * (off - half) + du * wide / 2, cv + nv * (off - half) + dv * wide / 2, 0.06),
        ]
        _flat(p, f, quad, shade(RIG_WEATHERED, rng.uniform(0.82, 1.06)), 0.62)
        t += wide + 0.04


def oil_well() -> Sprite:
    """An oil field of the 1860s to the 1900s (module docstring)."""
    rng = random.Random(1859)
    p = Painter(52, 48, (24, 33))
    f = Frame(0, 0)
    pump: Rig = (-8.7, 3.3, 19.5, 2.6, 0.62)
    gush: Rig = (-8.7, -8.7, 15.0, 2.3, 0.58)
    rig_yard = [
        (-12.8, 1.2),
        (-11.2, -0.6),
        (-7.6, -1.0),
        (-4.2, -0.2),
        (-0.8, 0.4),
        (3.0, -0.4),
        (7.0, -0.6),
        (10.2, -0.4),
        (13.8, 0.6),
        (16.1, 2.0),
        (16.2, 5.2),
        (13.8, 6.0),
        (9.4, 6.6),
        (3.2, 6.6),
        (-2.0, 5.8),
        (-5.2, 7.0),
        (-9.4, 7.2),
        (-12.8, 6.4),
    ]
    barrel_yard = [
        (5.6, -0.8),
        (9.2, 0.0),
        (12.8, -0.4),
        (14.4, -2.4),
        (17.6, -4.6),
        (21.6, -5.0),
        (22.2, -7.2),
        (17.6, -7.8),
        (13.2, -7.2),
        (10.4, -5.0),
        (6.8, -4.2),
        (5.2, -2.6),
    ]
    for plan, surface, seed in (
        (_oil_outline(rig_yard, 3), "earth", 11),
        (_oil_outline(barrel_yard, 5), "earth", 11),
        (_oil_patch(15.0, 3.6, 1.7, 2.1, 9), "cinders", 12),
        (_oil_patch(-8.4, -8.9, 4.5, 4.3, 13), "mud", 13),
        (_oil_patch(-3.6, -12.4, 2.9, 2.1, 17), "mud", 13),
        (_oil_patch(18.0, -6.4, 3.6, 1.2, 23), "mud", 13),
        (_oil_patch(-2.4, 10.2, 2.0, 1.0, 29), "earth", 11),
        (_oil_patch(2.9, 11.5, 2.0, 0.9, 31), "earth", 11),
        (_oil_patch(8.2, 10.6, 2.6, 1.1, 37), "earth", 11),
    ):
        _oil_lay(p, f, plan, surface, seed)
    rig_rim = _oil_outline(rig_yard, 3)
    _oil_soak(p, f, rig_rim, [(-8.0, 0.4, 2.0), (-4.4, 1.8, 1.6), (-1.2, 2.8, 1.4)], 0.55)
    gush_rim = _oil_patch(-8.4, -8.9, 4.5, 4.3, 13)
    _oil_soak(p, f, gush_rim, [(-8.4, -8.8, 3.8), (-5.8, -10.6, 2.0)], 0.75)
    _oil_soak(p, f, _oil_outline(barrel_yard, 5), [(7.8, -2.6, 1.0), (9.8, -2.4, 1.3)], 0.35)
    _oil_pool(p, f, -8.4, -8.8, 2.2, 1.6, 41)
    _oil_pool(p, f, -5.8, -11.6, 0.9, 0.6, 43)
    _oil_pool(p, f, -5.2, 0.6, 0.7, 0.45, 47)
    _oil_sump(p, f, [(-5.4, -13.8), (-1.8, -13.8), (-1.6, -11.2), (-5.2, -11.0)], 0.35)
    _oil_planks(p, f, (-6.6, -4.6), (-7.4, -0.6), 53)
    _oil_pipe_rack(p, f, (-13.4, -9.0), -1.6, (4, 3, 2))

    old_rim = _oil_patch(-10.6, 12.6, 3.0, 2.6, 61)
    _oil_lay(p, f, old_rim, "earth", 11)
    _oil_soak(p, f, old_rim, [(-10.4, 10.8, 1.4)], 0.5)
    _oil_boarded_derrick(p, f, (-11.0, 13.0, 15.5, 2.2, 0.56), 11.0)
    _oil_wood_tank(p, f, -2.5, 13.0, 2.3, 3.3)
    _oil_line(p, f, [(-8.7, 6.1, 0.5), (-8.7, 10.8, 0.5), (-4.7, 10.8, 0.5)])
    _oil_wood_tank(p, f, 2.8, 14.2, 2.3, 3.3)
    _oil_floor(p, f, (-11.6, -5.8), (0.5, 6.1), 0.55)
    _oil_floor(p, f, (-5.8, -2.6), (2.1, 4.5), 0.55)
    deck = [(-11.6, 0.5), (-5.8, 0.5), (-5.8, 2.1), (-2.6, 2.1), (-2.6, 4.5), (-5.8, 4.5)]
    deck += [(-5.8, 6.1), (-11.6, 6.1)]
    _oil_soak(p, f, deck, [(-8.7, 3.3, 1.3), (-7.6, 2.2, 0.8), (-4.6, 3.3, 0.6)], 0.55, 0.55)
    _oil_derrick_back(p, f, pump, RIG_PINE)
    _oil_casing(p, f, -8.7, 3.3, 0.55, (0.0, 1.0, 0.0))
    beam_well, beam_end = (-8.7, 3.3, 4.2), (0.0, 3.3, 4.7)
    _rod3(p, f, (-8.7, 3.3, 1.45), beam_well, 0.07, (204, 206, 212))
    split = _plus(beam_well, (beam_end[0] - beam_well[0], 0, beam_end[2] - beam_well[2]), 0.3)
    _oil_beam_part(p, f, (-9.0, 3.3, 4.18), split, (0.12, 0.6))
    _oil_derrick_front(p, f, pump, RIG_PINE)
    _oil_hand(p, f, -6.0, 1.4, RIG_SHIRTS[1], "lever", 1, 0.55)
    _oil_samson(p, f, -3.6, 3.3, 0.55, 4.6)
    _oil_beam_part(p, f, split, beam_end, (0.24, 0.34, 0.95))
    crank = (0.0, 3.3, 2.42)
    _oil_band_wheel(p, f, (0.3, 4.15, 1.9), 1.65, crank, 3.5)
    _rod3(p, f, crank, (beam_end[0], 3.3, beam_end[2] - 0.2), 0.24, shade(RIG_PINE, 0.9))
    _oil_line(p, f, [(-2.5, 10.4, 0.35), (2.8, 11.6, 0.35), (8.6, 10.6, 0.35)], 0.08)
    _oil_iron_tank(p, f, 9.0, 13.6, 3.1, 4.3)
    _oil_hand(p, f, 9.6, 12.2, RIG_SHIRTS[3], "lever", -1, 5.0)
    exhaust = _oil_engine_house(p, f, (3.2, 8.6), (1.4, 5.8), 2.9, 1.5)
    pipe_out = f.at(exhaust[0], exhaust[1], 4.9)
    _cylinder(
        p, f, (exhaust[0], exhaust[1], 4.0), (exhaust[0], exhaust[1], 4.9), 0.1, RIG_IRON, steps=8
    )
    _oil_line(
        p,
        f,
        [
            (8.6, 10.6, 0.45),
            (9.1, 10.6, 0.45),
            (9.1, -1.6, 0.45),
            (9.1, -1.6, 1.6),
            (9.1, -2.3, 1.6),
        ],
    )
    tip = _oil_boiler(p, f, (9.8, 13.8), 3.8)
    _cylinder(p, f, (11.4, 3.8, 3.55), (11.4, 3.8, 3.9), 0.07, RIG_IRON, steps=6)
    _oil_cordwood(p, f, (10.6, 13.4), 1.6, 3)
    _oil_hand(p, f, 14.8, 3.2, RIG_SHIRTS[2], "stoke", -1)

    _oil_derrick_back(p, f, gush, shade(RIG_PINE, 0.78), 0.85)
    _oil_floor(p, f, (-11.1, -6.3), (-11.1, -6.3), 0.4, RIG_OILED)
    _oil_casing(p, f, -8.7, -8.7, 0.4, (1.0, 0.0, 0.0))
    _oil_gusher_column(p, f, gush, (1.0, gush[2] + 0.4), (0.75, 0.9))
    _oil_derrick_front(p, f, gush, shade(RIG_PINE, 0.78), 0.85)
    _oil_launder(p, f, (-7.6, -10.2, 0.45), (-4.6, -11.6, 0.2))
    _oil_hand(p, f, -4.6, -6.8, RIG_SHIRTS[0], "wave", 1)
    _oil_hand(p, f, -1.2, -12.2, RIG_SHIRTS[3], "skim", -1)

    _oil_cask_pile(p, f, 10.0, -0.9, (4, 3, 2), (RIG_BLUE, RIG_OAK, RIG_BLUE))
    for k, (du, dv) in enumerate(((0, 0), (0.7, 0), (1.4, 0), (0, -0.7), (0.7, -0.7), (1.4, -0.7))):
        _oil_cask_up(p, f, 9.9 + du, -2.1 + dv, RIG_BLUE if k % 4 else RIG_OAK)
    _oil_cask_up(p, f, 7.9, -2.85, RIG_OAK)
    _oil_hand(p, f, 7.0, -2.4, RIG_SHIRTS[4], "stand", 1)
    _oil_cask(p, f, (13.4, -3.0, 0.31), (13.4, -3.85, 0.31), RIG_BLUE)
    _oil_hand(p, f, 12.7, -3.3, RIG_SHIRTS[1], "push", 1)
    _oil_dray(p, f, 14.2, -5.2)
    _oil_horse(p, f, 18.7, -5.2, 1, RIG_CHESTNUT)
    _oil_hand(p, f, 21.2, -5.9, RIG_SHIRTS[2], "lead", -1)

    _oil_gusher_spray(p, f, gush, rng)
    _oil_smoke(p, *tip, 4, RIG_SMOKE, 1.1)
    _oil_smoke(p, *pipe_out, 3, RIG_STEAM, 0.7)
    return p.sprite()

"""Mega works of clay, each filling its whole cell, measured in metres by the house
(parts.METRE): a famous pottery round a great yard behind its showroom of blue ware, a tile works
behind its palace of tiles, and a brickworks of two Hoffmann ring kilns between its clay pit and
its siding. Each is its big works grown grander: more ranges round its yard, a grander front, and
the trade's kilns at their true size, two or three of them, never a forest."""

import math
import random
from collections.abc import Callable

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cylinder,
    _flat_on,
    _rod3,
    _seen_through,
    _straight,
)
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    CELADON,
    COBALT,
    CREAM_CLAY,
    CREAM_GLAZE,
    GILT,
    GREENWARE,
    KILN_BRICK,
    PANTILE,
    PLANK,
    POTTER_WALL,
    ROOF_TILE,
    SHOP_GLOW,
    STOVE_GREEN,
    TILE_WHITE,
    WORKS_BRICK,
    _column,
    _craft_band,
    _craft_beam,
    _craft_casement,
    _craft_hack,
    _craft_hoop,
    _craft_kiln_block,
    _craft_open_shed,
    _craft_pot,
    _craft_pug_mill,
    _craft_tile_stack,
    _hip,
)
from railroads.ui.pixel.art.grand_fire import (
    GLAZE_AMBER,
    SHOWROOM_ROOF,
    SHOWROOM_WALL,
    _fire_blue_window,
    _fire_brick_wagon,
    _fire_glazed_roof,
    _fire_glazing_shop,
    _fire_hack_shed,
    _fire_narrow_gauge,
    _fire_navvy,
    _fire_ring_kiln,
    _fire_siding,
    _fire_square_stack,
    _fire_tile_facade,
    _fire_tile_rack,
    _fire_tiled_house,
    _fire_urn,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _brickwork,
    _caps,
    _casement,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.industry import (
    BRICK_CLAY,
    BRICK_FIRED,
    BRICK_KILN,
    BRICK_ORANGE,
    BRICK_PANTILE,
    _brick_hack,
    _brick_tub,
    _round_head,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, WINDOW, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import (
    METRE,
    SILL,
    _bar,
    _gable_across,
    _on_wall,
    _patch,
    _plinth,
    _turned,
)
from railroads.ui.pixel.art.porcelain import (
    _porcelain_bungs,
    _porcelain_crate,
    _porcelain_hand,
    _porcelain_heap,
    _porcelain_hoop,
    _porcelain_lamp,
    _porcelain_lathe,
    _porcelain_on_round,
    _porcelain_oven_bricks,
    _porcelain_smoke,
    _porcelain_ware_stand,
)

type Ground = tuple[float, float, float, float]
type Local = Callable[[float, float, float], tuple[float, float, float]]

M = METRE

CLAY_PLINTH: RGB = (176, 150, 116)
CLAY_SOOT: RGB = (40, 32, 30)
CLAY_GLASS: RGB = (172, 204, 220)
CLAY_IRON: RGB = (46, 44, 48)
CLAY_HORSE: RGB = (110, 76, 52)
CLAY_DRAY: RGB = (74, 60, 50)
CLAY_COAL: RGB = (44, 42, 48)
CLAY_RAW: RGB = (150, 144, 134)

# The potter's bottle kiln from its foot to its mouth, (height, radius) each a share of its full
# height and of its radius at the foot: a squat belly swelling a little and curving in to a
# sooted neck and the lip of its mouth, the shape of the kilns of the potter's smaller works.
CLAY_BOTTLE: tuple[tuple[float, float], ...] = (
    (0.0, 1.0),
    (0.1, 1.025),
    (0.2, 1.035),
    (0.3, 1.0),
    (0.38, 0.93),
    (0.46, 0.8),
    (0.53, 0.65),
    (0.6, 0.52),
    (0.67, 0.43),
    (0.76, 0.385),
    (0.86, 0.36),
    (0.95, 0.35),
    (0.955, 0.41),
    (1.0, 0.41),
)


# Roofs, walls and openings.


def _clay_roof(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
    colour: RGB,
    cover: str = "pantile",
    ridge: str = "u",
) -> Slope:
    """The roof of a block with its ridge along u or along v, of pantiles, plain tiles or slates
    in `colour`: its back plane, or its front plane with capping along its ridge. Returns the
    front plane."""
    u0, u1, v0, v1 = ground
    e = 0.35
    if ridge == "u":
        deep, long = v1 - v0, u1 - u0
        k = rise / (deep / 2)
        top = ((0.0, deep / 2 + e), (long + 2 * e, deep / 2 + e))
        front = Slope((u0 - e, v0 - e, eaves - e * k), (1, 0), (0, 1), k, long + 2 * e, top)
        back = Slope((u1 + e, v1 + e, eaves - e * k), (-1, 0), (0, -1), k, long + 2 * e, top)
        tones = (0.7, 1.0)
    else:
        deep, long = u1 - u0, v1 - v0
        k = rise / (deep / 2)
        top = ((0.0, deep / 2 + e), (long + 2 * e, deep / 2 + e))
        front = Slope((u1 + e, v0 - e, eaves - e * k), (0, 1), (-1, 0), k, long + 2 * e, top)
        back = Slope((u0 - e, v1 + e, eaves - e * k), (0, -1), (1, 0), k, long + 2 * e, top)
        tones = (0.92, 0.82)
    if part == "back":
        _roof_plane(p, f, back, shade(colour, tones[0]), cover, rng)
        return front
    _roof_plane(p, f, front, shade(colour, tones[1]), cover, rng)
    _caps(p, f, front, shade(colour, 0.92))
    return front


def _clay_skylights(
    p: Painter, f: Frame, slope: Slope, spans: list[tuple[float, float]], b: tuple[float, float]
) -> None:
    """Strips of glazing let into a plane of roof between `b` (shares of its reach) from each
    span along its eave, in iron frames, the sky shining in them."""
    for a0, a1 in spans:
        reach = slope.reach((a0 + a1) / 2)
        b0, b1 = b[0] * reach, b[1] * reach
        corners = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        p.polygon([f.spot(slope.spot(*c)) for c in corners], (64, 62, 66))
        inner = [(a0 + 0.1, b0 + 0.1), (a1 - 0.1, b0 + 0.1), (a1 - 0.1, b1 - 0.1)]
        inner.append((a0 + 0.1, b1 - 0.1))
        p.polygon([f.spot(slope.spot(*c)) for c in inner], CLAY_GLASS)
        glint = [(a0 + 0.1, b1 - 0.1), (a0 + (a1 - a0) * 0.5, b1 - 0.1), (a0 + 0.1, b0 + 0.3)]
        p.polygon([f.spot(slope.spot(*c)) for c in glint], shade(CLAY_GLASS, 1.12))
        for a in np.arange(a0 + 0.6, a1 - 0.3, 0.6):
            _bar(p, f.spot(slope.spot(a, b0)), f.spot(slope.spot(a, b1)), 0.05 * M, (70, 70, 76))


def _clay_wash(
    p: Painter, face: Face, long: float, high: float, colour: RGB, rng: random.Random
) -> None:
    """A wall washed in `colour` weathered by the smoke of the kilns: a tarred plinth at its foot,
    splashes of dirt above it, streaks run down from its eaves and a few patches of the wash
    flaked away to the brick."""
    a = face.at
    _pane(p, face, 0, long, 0, 0.5, CLAY_PLINTH)
    _rod(p, face, (0, 0.5), (long, 0.5), 0.05, shade(CLAY_PLINTH, 1.18))
    p.glaze([a(0, 0.5), a(long, 0.5), a(long, 1.1), a(0, 1.1)], (110, 88, 66), 0.12)
    for _ in range(max(1, int(long / 2.5))):
        s = rng.uniform(0.2, long - 0.6)
        w = rng.uniform(0.2, 0.5)
        z0 = high - rng.uniform(1.0, 2.6)
        p.glaze([a(s, z0), a(s + w, z0), a(s + w, high), a(s, high)], (96, 80, 66), 0.09)
    for _ in range(max(1, int(long / 6))):
        s, z = rng.uniform(0.5, long - 1.2), rng.uniform(1.0, high - 1.0)
        _pane(p, face, s, s + rng.uniform(0.3, 0.7), z, z + rng.uniform(0.2, 0.4), KILN_BRICK)
    p.glaze([a(0, high - 0.6), a(long, high - 0.6), a(long, high), a(0, high)], CLAY_SOOT, 0.12)


def _clay_works_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, brick: RGB
) -> None:
    """A tall works window of many small panes in an iron frame `wide` across about `s` along a
    brick wall from its sill `z0` up to `z1`, under a segmental arch of brick on edge, on a
    stone sill."""
    s0, s1 = s - wide / 2, s + wide / 2
    rise = wide * 0.18
    arch = _arched(s0 - 0.16, s1 + 0.16, z1 - rise, z1 - rise, rise + 0.3)
    _flat_on(p, face, arch, shade(brick, 1.18))
    _flat_on(p, face, _arched(s0, s1, z0, z1 - rise, rise), shade(brick, 0.34))
    g0, g1 = (s0 + 0.08, s1) if face.lit else (s0, s1 - 0.08)
    _flat_on(p, face, _arched(g0, g1, z0 + 0.05, z1 - rise, rise - 0.05), (66, 80, 98))
    sky = [face.at(g0, z1 - rise), face.at(g0 + (g1 - g0) * 0.6, z1 - rise)]
    sky.append(face.at(g0, z1 - rise - (z1 - z0) * 0.45))
    p.polygon(sky, face.tone((116, 140, 164)))
    for k in range(1, 3):
        x = g0 + (g1 - g0) * k / 3
        _rod(p, face, (x, z0 + 0.05), (x, z1 - 0.05), 0.04, (150, 150, 146))
    for z in np.arange(z0 + 0.45, z1 - rise, 0.42):
        _rod(p, face, (g0, z), (g1, z), 0.04, (150, 150, 146))
    _ledge(p, face, s0 - 0.12, s1 + 0.12, z0, 0.12, 0.12, (214, 204, 182))


def _clay_doors(
    p: Painter, face: Face, s: float, wide: float, tall: float, colour: RGB = COBALT
) -> None:
    """Wide double doors of boards painted `colour` about `s` along a wall in a frame of oak,
    ledged across and split down their middle."""
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.14, s1 + 0.14, 0, tall + 0.14, shade(PLANK, 0.72))
    _pane(p, face, s0, s1, 0, tall, colour)
    for k in range(1, round(wide / 0.22)):
        x = s0 + wide * k / round(wide / 0.22)
        _rod(p, face, (x, 0.05), (x, tall - 0.05), 0.025, shade(colour, 0.78))
    for z in (0.35, tall * 0.5, tall - 0.35):
        _rod(p, face, (s0 + 0.05, z), (s1 - 0.05, z), 0.1, shade(colour, 0.86))
    _rod(p, face, (s, 0), (s, tall), 0.06, shade(colour, 0.5))


def _clay_stack(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, brick: RGB = KILN_BRICK
) -> None:
    """A brick chimney stack on a roof from `z0` up to `z1`, a corbelled cap and two clay pots."""
    _block(p, f, _straight(u, v), (-0.4, 0.4), (-0.3, 0.3), (z0, z1), brick, shade(brick, 0.6))
    _block(
        p,
        f,
        _straight(u, v),
        (-0.5, 0.5),
        (-0.38, 0.38),
        (z1 - 0.22, z1),
        shade(brick, 0.9),
        CLAY_SOOT,
    )
    for a in (-0.2, 0.2):
        _cylinder(p, f, (u + a, v, z1), (u + a, v, z1 + 0.4), 0.12, PANTILE, 0.1, CLAY_SOOT, 8)


def _clay_range(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    rng: random.Random,
    *,
    ridge: str = "u",
    floors: int = 1,
    lit_bays: tuple[float, ...] = (),
    side_bays: tuple[float, ...] = (),
    lit_doors: tuple[float, ...] = (),
    side_doors: tuple[float, ...] = (),
    lights: list[tuple[float, float]] | None = None,
    stacks: tuple[float, ...] = (),
    wall: RGB = POTTER_WALL,
    roof: RGB = PANTILE,
    cover: str = "pantile",
    door: RGB = COBALT,
    brick: bool = False,
) -> tuple[Face, Face, Slope]:
    """A potbank's range of workshops washed in `wall` under a roof of `roof`: a casement window
    in every bay on every floor, wide boarded doors in place of the ground-floor windows at
    `lit_doors` and `side_doors`, the shadow of its eaves on its walls, a gable at its end,
    skylights along its front roof for the throwers if `lights` and chimney stacks along its
    ridge. Returns its lit and shaded walls and its front roof plane."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    _clay_roof(p, f, ground, eaves, rise, "back", rng, roof, cover, ridge)
    lit, side = _hall(p, f, ground, 0, eaves, wall)
    storey = eaves / floors
    for face, wide, bays, doors in (
        (lit, long, lit_bays, lit_doors),
        (side, deep, side_bays, side_doors),
    ):
        if brick:
            _brickwork(p, Wall(face, wide, eaves), 0.0, eaves, wall, rng)
            _pane(p, face, 0, wide, 0, 0.45, shade(wall, 0.62))
            p.glaze(
                [face.at(0, eaves - 1.2), face.at(wide, eaves - 1.2)]
                + [face.at(wide, eaves), face.at(0, eaves)],
                CLAY_SOOT,
                0.12,
            )
        else:
            _clay_wash(p, face, wide, eaves, wall, rng)
        for k in range(1, floors):
            _rod(p, face, (0, k * storey), (wide, k * storey), 0.12, shade(wall, 0.86))
        for k in range(floors):
            lo = k * storey
            for s in bays:
                if k == 0 and any(abs(s - d) < 1.6 for d in doors):
                    continue
                if brick:
                    z0, z1 = lo + storey * 0.22, lo + storey * 0.8
                    _clay_works_window(p, face, s, z0, z1, 1.5, wall)
                else:
                    z0, z1 = lo + storey * 0.3, lo + storey * 0.78
                    _casement(p, face, s, z0, z1, 1.1, wall, SILL, glass=WINDOW, bars="sash")
        for s in doors:
            _clay_doors(p, face, s, 2.0, min(2.8, storey * 0.8), door)
        _ledge(p, face, -0.05, wide + 0.05, eaves, 0.16, 0.2, shade(wall, 0.9))
        _shadow(p, face, 0, wide, eaves - 0.7, eaves - 0.15, 0.2)
    gable, wide = (side, deep) if ridge == "u" else (lit, long)
    tri = [gable.at(0, eaves), gable.at(wide, eaves), gable.at(wide / 2, eaves + rise)]
    p.polygon(tri, gable.tone(wall))
    p.glaze(tri, CLAY_SOOT, 0.1)
    if rise > 1.8:
        _casement(
            p, gable, wide / 2, eaves + 0.4, eaves + min(1.6, rise - 0.5), 0.8, wall, bars="cross"
        )
    front = _clay_roof(p, f, ground, eaves, rise, "front", rng, roof, cover, ridge)
    if lights:
        _clay_skylights(p, f, front, lights, (0.42, 0.82))
    for a in stacks:
        u, v = (u0 + a, (v0 + v1) / 2) if ridge == "u" else ((u0 + u1) / 2, v0 + a)
        _clay_stack(p, f, u, v, eaves + rise - 0.6, eaves + rise + 1.3)
    return lit, side, front


def _clay_hoist(p: Painter, f: Frame, face: Face, s: float, eaves: float, floors: int) -> None:
    """Taking-in doors one over another about `s` along a wall, one to each upper floor, each on
    a little landing of planks, under a hoist beam with its chain and hook."""
    storey = eaves / floors
    for k in range(1, floors):
        z = k * storey + 0.1
        _pane(p, face, s - 0.95, s + 0.95, z - 0.1, z + storey * 0.75 + 0.12, shade(PLANK, 0.72))
        _pane(p, face, s - 0.8, s + 0.8, z, z + storey * 0.75, COBALT)
        _rod(p, face, (s, z), (s, z + storey * 0.75), 0.05, shade(COBALT, 0.5))
        for zz in (z + 0.3, z + storey * 0.4, z + storey * 0.7):
            _rod(p, face, (s - 0.75, zz), (s + 0.75, zz), 0.08, shade(COBALT, 0.84))
        _ledge(p, face, s - 0.9, s + 0.9, z, 0.3, 0.1, shade(PLANK, 0.8))
    u, v = face.ground(s, 0)
    out = (0.0, -1.5) if face.lit else (1.5, 0.0)
    a = (u, v, eaves - 0.2)
    b = (u + out[0], v + out[1], eaves - 0.2)
    _rod3(p, f, a, b, 0.22, (70, 58, 50))
    _rod3(p, f, b, (b[0], b[1], storey + 0.6), 0.04, CLAY_IRON)
    x, y = f.at(b[0], b[1], storey + 0.6)
    p.blob(x - 0.12 * M, y - 0.1 * M, x + 0.12 * M, y + 0.15 * M, CLAY_IRON)


# Kilns, ware and life.


def _clay_kiln(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    tall: float,
    rng: random.Random,
    firing: bool = False,
    smoke: int = 0,
    facing: float = -0.8,
) -> None:
    """A potter's bottle kiln at its true size: a squat belly of brick bound with iron hoops,
    curving in to a sooted neck and the lip of its mouth, each course of its bricks a shade of
    its own; its arched firing door facing `facing`, glowing while it is `firing`, a second
    firemouth beside it and its mouth smoking."""
    rows = [(z * tall, k * r) for z, k in CLAY_BOTTLE]
    x, y = f.at(u, v)
    p.soft(
        [(x - r * 1.1 * M, y - r * 0.45 * M, x + r * 2.1 * M, y + r * 0.85 * M)],
        (20, 18, 24),
        0.3,
        r * 0.35 * M,
    )
    _porcelain_lathe(p, f, u, v, rows, KILN_BRICK, 28, (tall * 0.42, tall, 0.74))
    _porcelain_oven_bricks(p, f, u, v, rows, tall, rng)
    for z in (0.07, 0.16, 0.25, 0.34, 0.43):
        _porcelain_hoop(p, f, u, v, rows, z * tall, 0.1, CLAY_IRON)
    for turn, wide, high, lit in ((facing, 1.2, 2.1, firing), (facing + 0.95, 0.8, 1.2, firing)):
        door = [(-wide / 2 - 0.24, 0.0), (-wide / 2 - 0.24, high - 0.1)]
        door += [
            (s, high + 0.3 * math.cos(s / (wide / 2 + 0.24) * math.pi / 2))
            for s in np.linspace(-wide / 2 - 0.24, wide / 2 + 0.24, 9)
        ]
        door += [(wide / 2 + 0.24, high - 0.1), (wide / 2 + 0.24, 0.0)]
        p.polygon(_porcelain_on_round(f, u, v, rows, turn, door), shade(KILN_BRICK, 1.12))
        hole = [(-wide / 2, 0.0), (-wide / 2, high - 0.2)]
        hole += [
            (s, high - 0.2 + 0.28 * math.cos(s / (wide / 2) * math.pi / 2))
            for s in np.linspace(-wide / 2, wide / 2, 9)
        ]
        hole += [(wide / 2, high - 0.2), (wide / 2, 0.0)]
        p.polygon(_porcelain_on_round(f, u, v, rows, turn, hole, 0.03), (32, 24, 22))
        if lit:
            glow = [(-wide * 0.38, 0.0), (-wide * 0.3, high * 0.36), (wide * 0.3, high * 0.33)]
            glow.append((wide * 0.38, 0.0))
            p.polygon(_porcelain_on_round(f, u, v, rows, turn, glow, 0.04), (246, 140, 50))
            ember = [(-wide * 0.2, 0.0), (-wide * 0.14, high * 0.17), (wide * 0.14, high * 0.15)]
            ember.append((wide * 0.2, 0.0))
            p.polygon(_porcelain_on_round(f, u, v, rows, turn, ember, 0.05), (255, 214, 120))
    top = rows[-1][1]
    _porcelain_hoop(p, f, u, v, rows, tall * 0.965, 0.09, CLAY_IRON)
    mx, my = f.at(u, v, tall)
    q = (top - 0.14) * M
    p.ellipse(mx - q, my - q / 2, mx + q, my + q / 2, (26, 20, 20))
    if smoke:
        _porcelain_smoke(p, mx + 0.1 * M, my - 0.2 * M, smoke, 0.9, firing)


def _clay_board_stand(
    p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random
) -> None:
    """Trestles along u at (u, v) set out with two boards of unfired pots drying in the sun, big
    and small by turns, cream greenware."""
    post = shade(PLANK, 0.7)
    for a in (u + 0.2, u + long - 0.2):
        for dv in (0.0, 0.7):
            _rod3(p, f, (a, v + dv, 0), (a, v + dv, 0.85), 0.08, post)
    for dv in (0.12, 0.55):
        _rod3(p, f, (u, v + dv, 0.86), (u + long, v + dv, 0.86), 0.2, PLANK)
        _rod3(p, f, (u, v + dv, 0.9), (u + long, v + dv, 0.9), 0.12, shade(PLANK, 1.2))
    for dv in (0.55, 0.12):
        n = int(long / 0.6)
        for k in range(n):
            pu = u + (k + 0.5) * long / n
            x, y = f.at(pu, v + dv, 0.92)
            tall = (0.55 if (k + round(dv * 10)) % 2 else 0.42) * rng.uniform(0.9, 1.1)
            _craft_pot(p, x, y, tall * M, GREENWARE)


def _clay_ware_row(p: Painter, f: Frame, u: float, v: float, count: int) -> None:
    """Big glazed jars and crocks stood out in a row along u from (u, v) for the carts: cobalt,
    celadon and cream by turns, a glint on each glaze."""
    glazes = (COBALT, CREAM_GLAZE, CELADON, COBALT, (198, 108, 68))
    for k in range(count):
        x, y = f.at(u + k * 1.05, v)
        _craft_pot(p, x, y, (1.1 if k % 2 else 0.85) * M, glazes[k % len(glazes)], True)


def _clay_dray(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    load: Callable[[Local], None],
    along: str = "u",
) -> None:
    """A works dray standing at (u, v), its horse in the shafts towards +u, or towards -v if it
    stands `along` v: four spoked wheels under a flat bed of planks with its `load` on it."""
    if along == "u":
        at = _straight(u, v)
        horse = _straight(u + 4.7, v)
    else:

        def at(a: float, s: float, h: float) -> tuple[float, float, float]:
            return u + s, v - a, h

        def horse(a: float, s: float, h: float) -> tuple[float, float, float]:
            return u + s, v - 4.7 - a, h

    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, -0.7, r, CLAY_DRAY)
    _block(p, f, at, (0.0, 3.3), (-0.75, 0.75), (0.9, 1.05), CLAY_DRAY, shade(CLAY_DRAY, 1.25))
    load(at)
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.3, side, 1.0), at(5.4, side * 0.8, 1.25), 0.08, shade(CLAY_DRAY, 0.8))
    _lux_horse(p, f, horse, CLAY_HORSE, (40, 32, 28))
    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, 0.7, r, CLAY_DRAY)


def _clay_crated(
    p: Painter, f: Frame, rng: random.Random, crates: int = 4
) -> Callable[[Local], None]:
    """A dray's load of crates of ware packed in straw, the last one open."""

    def load(at: Local) -> None:
        spots = [(0.1, -0.7), (1.15, -0.7), (2.2, -0.7), (0.1, 0.05), (1.15, 0.05), (2.2, 0.05)]
        corners = sorted(spots[:crates], key=lambda e: -e[1])
        for k, (a, s) in enumerate(corners):
            c0, c1 = at(a, s + 0.65, 1.05), at(a + 1.0, s, 1.05)
            u0, v0 = min(c0[0], c1[0]), min(c0[1], c1[1])
            size = (abs(c1[0] - c0[0]), abs(c1[1] - c0[1]), 0.62)
            _porcelain_crate(p, f, u0, v0, 1.05, rng, k == crates - 1, size)

    return load


def _clay_coal(p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random) -> None:
    """A heap of coal for firing the kilns at (u, v), its lumps catching the light."""
    bits = (shade(CLAY_COAL, 1.9), shade(CLAY_COAL, 1.4), shade(CLAY_COAL, 0.7))
    _porcelain_heap(p, f, u, v, r, r * 0.8, CLAY_COAL, bits, int(r * 50), 0.18, rng)


def _clay_heap(
    p: Painter, f: Frame, u: float, v: float, r: float, colour: RGB, rng: random.Random
) -> None:
    """A heap of raw clay at (u, v), dug and weathered, lumps of it showing."""
    bits = (shade(colour, 0.82), shade(colour, 1.08), shade(colour, 0.92))
    _porcelain_heap(p, f, u, v, r, r * 0.55, colour, bits, int(r * 35), 0.24, rng)


# The showroom of the famous pottery.


def _clay_showroom(p: Painter, f: Frame, cu: float, cv: float) -> None:
    """The pottery's showroom on the street centred on (cu, cv), 22 by 8 m and 9 m high in cream
    stucco banded with cobalt tiles: four tall round-headed windows in gilt frames shelved with
    cobalt plates and vases, two more round the corner, a door under a gilt arch, a hipped slate
    roof, and a portico of four white columns under a pediment crowned by the great
    blue-and-white urn with gilt handles."""
    m = METRE

    def at(u: float, v: float) -> tuple[float, float]:
        return f.at(u + cu - 24, v + cv - 5)

    def up(u: float, v: float, z: float) -> tuple[float, float]:
        return f.at(u + cu - 24, v + cv - 5, z)

    high, length, deep = 9 * m, 22 * m, 8 * m
    top = p.hall(*at(24, 5), length, deep, high, SHOWROOM_WALL, None)
    left, front, right, _ = top
    _plinth(p, top, high, shade(SHOWROOM_WALL, 0.8), 0.8 * m)
    _craft_band(p, top, 0.5 * m, 0.6 * m, COBALT)
    _craft_band(p, top, 0.9 * m, 0.12 * m, GILT)
    _craft_band(p, top, high - 0.95 * m, 0.25 * m, COBALT)
    for k in range(1, 30, 2):
        _craft_beam(p, left, front, (k / 30, 0.25 * m), (k / 30, 0.75 * m), 0.28 * m, CREAM_GLAZE)
    for t in (0.1, 0.27, 0.73, 0.9):
        _fire_blue_window(p, left, front, length, t, (1.8 * m, high - 1.0 * m))
    for t in (0.25, 0.75):
        _fire_blue_window(p, front, right, deep, t, (1.8 * m, high - 1.0 * m))
    _patch(p, left, front, (0.4, 0.6), (1.4 * m, high), shade(SHOWROOM_WALL, 0.8))
    _patch(p, left, front, (0.46, 0.54), (4.2 * m, high), (70, 52, 40))
    p.polygon(_round_head(left, front, length, 0.5, 1.8 * m, 3.9 * m, high), GILT)
    p.polygon(_round_head(left, front, length, 0.5, 1.5 * m, 4.1 * m, high), (70, 52, 40))
    _patch(p, left, front, (0.48, 0.52), (4.6 * m, 6.6 * m), SHOP_GLOW)
    _hip(p, top, 3.2 * m, 0.25, SHOWROOM_ROOF, (0.35, 0.7))
    step = shade(SHOWROOM_WALL, 0.9)
    p.hall(*at(24, -1.6), 8.4 * m, 3 * m, 0.6 * m, step, shade(step, 1.06))
    for v in (-0.6, -2.6):
        for u in (20.6, 22.9, 25.1, 27.4) if v < -1 else (20.6, 27.4):
            _column(p, *up(u, v, 0.6), 6.6 * m)
    ent = p.hall(*up(24, -1.6, 7.2), 8.4 * m, 3 * m, 1.3 * m, SHOWROOM_WALL, None)
    e_left, e_front, _, _ = ent
    _craft_band(p, ent, 0.45 * m, 0.35 * m, COBALT)
    _gable_across(p, ent, 2.4 * m, SHOWROOM_ROOF, SHOWROOM_WALL)
    ox, oy = _on_wall(e_left, e_front, 0.5, -0.8 * m)
    p.ellipse(ox - 0.5 * m, oy - 0.5 * m, ox + 0.5 * m, oy + 0.5 * m, COBALT)
    _fire_urn(p, *_on_wall(e_left, e_front, 0.5, -2.3 * m), 4.6 * m)


# The famous pottery.


def mega_potter() -> Sprite:
    """A famous pottery filling its cell round a great yard: on the street its showroom of blue
    ware under the great urn on its portico, flanked by the decorating shop of two storeys; round
    the yard long ranges washed cream under terracotta pantiles, the throwing house lit by
    skylights at the back, the clay house down one side, and down the other the slip house and
    the ware warehouse with its hoist, where a dray loads crates at the taking-in doors; in the
    yard three brick bottle kilns at their true size rising over the roofs, one firing, with
    bungs of saggars and a heap of coal by them, boards of unfired pots drying on trestles, hands
    carrying boards of ware and saggars, and a dray of crates leaving by the cart way."""
    rng = random.Random(1769)
    p = Painter(70, 66, (35, 46))
    f = Frame(0.0, 0.0)
    grounds.lay_ground(
        p,
        f,
        [(-16.5, -12.5), (16.0, -12.5), (16.0, 13.5), (-16.5, 13.5)],
        "setts",
        seed=31,
    )
    grounds.lay_ground(
        p,
        f,
        [(12.5, -23.0), (16.0, -23.0), (16.0, -12.0), (12.5, -12.0)],
        "setts",
        seed=32,
        fray=0.5,
    )
    for u, v, r in ((-8.5, 5.5, 5.2), (-0.5, 8.5, 5.4), (7.0, -1.5, 5.0)):
        grounds.lay_ground(
            p,
            f,
            [(u + r * math.cos(t), v + r * math.sin(t)) for t in np.linspace(0, 6.1, 16)],
            "cinders",
            seed=round(u * 10),
            fray=0.6,
        )
    grounds.lay_ground(
        p,
        f,
        [(23.0, -12.0), (25.0, -11.5), (27.0, -5.0), (27.5, 2.0), (25.0, 6.0), (22.5, 6.0)],
        "earth",
        seed=33,
    )
    grounds.lay_ground(
        p,
        f,
        [(-7.5, -21.5), (13.0, -21.5), (11.0, -24.0), (6.0, -26.0), (-4.0, -27.0), (-8.5, -25.0)],
        "flagstones",
        seed=34,
        kerb=True,
    )
    grounds.lay_ground(
        p,
        f,
        [(-18.0, -21.5), (-7.5, -21.5), (-8.5, -24.0), (-17.0, -23.5)],
        "setts",
        seed=35,
        fray=0.6,
    )
    _clay_range(
        p,
        f,
        (-16.0, 16.0, 14.0, 20.5),
        7.4,
        2.9,
        rng,
        floors=2,
        lit_bays=tuple(1.6 + 2.6 * k for k in range(12)),
        side_bays=(1.6, 4.9),
        lit_doors=(6.8, 22.4),
        lights=[(1.0 + 5.2 * k, 4.2 + 5.2 * k) for k in range(6)],
        stacks=(3.0, 14.5, 27.0),
    )
    _clay_range(
        p,
        f,
        (-23.0, -17.0, -12.0, 13.5),
        4.6,
        2.4,
        rng,
        ridge="v",
        lit_bays=(3.0,),
        side_bays=tuple(1.6 + 2.8 * k for k in range(9)),
        side_doors=(4.4, 15.6),
        stacks=(9.0,),
    )
    _clay_heap(p, f, -14.3, 10.0, 1.5, CLAY_RAW, rng)
    _clay_heap(p, f, -15.0, 5.6, 1.2, shade(CLAY_RAW, 1.08), rng)
    _porcelain_hand(p, f, -13.4, 7.6, 3, rng)
    _porcelain_bungs(p, f, -11.2, 11.0, (5, 6, 4, 6, 5), rng)
    _clay_kiln(p, f, -8.5, 5.5, 3.3, 12.0, rng, False, 2, -0.9)
    _clay_kiln(p, f, -0.5, 8.5, 3.5, 12.8, rng, True, 3, -0.7)
    _clay_dray(p, f, 2.8, 11.6, _clay_crated(p, f, rng, 5))
    _porcelain_hand(p, f, 9.6, 10.0, 2, rng, "china")
    _clay_coal(p, f, 5.0, 6.2, 1.4, rng)
    _porcelain_bungs(p, f, 2.2, 3.2, (6, 5, 6, 4), rng)
    _porcelain_hand(p, f, -3.6, 2.6, 1, rng, "saggar")
    _clay_range(
        p,
        f,
        (17.0, 23.0, 7.0, 14.0),
        4.6,
        2.6,
        rng,
        ridge="v",
        lit_bays=(3.0,),
        side_bays=(1.4, 5.6),
        side_doors=(3.5,),
    )
    _clay_kiln(p, f, 7.0, -1.5, 3.3, 12.2, rng, False, 0, -0.75)
    _porcelain_bungs(p, f, 11.0, -3.6, (6, 4, 5), rng)
    _porcelain_hand(p, f, 3.0, -5.0, 0, rng, "saggar")
    for v in (-2.6, 0.2):
        _porcelain_ware_stand(p, f, -16.0, v, 3.6, rng, GREENWARE)
    for v in (-3.4, -1.4):
        _clay_board_stand(p, f, -9.0, v, 4.6, rng)
    _porcelain_hand(p, f, -12.6, 3.4, 0, rng, "board")
    _porcelain_hand(p, f, -3.4, -3.0, 2, rng, "board", woman=True)
    _porcelain_hand(p, f, -1.6, -4.6, 1, rng, woman=True)
    _porcelain_ware_stand(p, f, -4.0, -9.0, 3.0, rng, CREAM_GLAZE)
    _clay_range(
        p,
        f,
        (16.0, 22.0, -1.0, 6.0),
        4.6,
        2.5,
        rng,
        ridge="v",
        lit_bays=(3.0,),
        side_bays=(1.6, 5.4),
        side_doors=(3.5,),
    )
    _clay_range(
        p,
        f,
        (16.0, 23.0, -12.0, -1.0),
        7.4,
        2.8,
        rng,
        ridge="v",
        floors=2,
        lit_bays=(1.8, 5.2),
        side_bays=(1.6, 4.0, 8.6),
        side_doors=(6.0,),
        stacks=(2.0,),
    )
    _clay_hoist(p, f, Face(f, 23.0, -12.0, False), 6.0, 7.4, 2)
    for u, v, o in ((23.6, -11.0, False), (23.6, -9.9, True), (24.8, -10.4, False)):
        _porcelain_crate(p, f, u, v, 0.0, rng, o)
    _clay_dray(p, f, 24.6, -0.6, _clay_crated(p, f, rng, 6), "v")
    _porcelain_hand(p, f, 24.2, -7.8, 3, rng, "china")
    _clay_range(
        p,
        f,
        (-18.0, -8.85, -21.0, -13.5),
        6.4,
        2.4,
        rng,
        floors=2,
        lit_bays=(1.3, 3.5, 5.7, 7.6),
        side_bays=(1.6, 4.4, 6.0),
        lit_doors=(7.6,),
        stacks=(2.5,),
    )
    _clay_showroom(p, f, 2.5, -17.5)
    for u in (-6.6, 11.6):
        _porcelain_lamp(p, f, u, -22.6)
    _clay_ware_row(p, f, -16.6, -22.4, 4)
    _porcelain_hand(p, f, 9.6, -24.2, 2, rng, woman=True)
    _porcelain_hand(p, f, -11.0, -23.0, 1, rng, "china")
    _porcelain_hand(p, f, 14.6, -20.0, 0, rng)
    return p.sprite()


# The great tile works.


def _clay_tile_tower(p: Painter, f: Frame, u: float, v: float, high: float) -> None:
    """The tile works' corner tower on ground centred at (u, v), 4 m square and `high` to its
    cornice, faced in blue-and-white tiles between cobalt pilasters, a window on every floor, and
    capped by a dome of green glazed tiles hooped in amber on a drum of white tiles, with a gilt
    finial."""
    m = METRE
    tower = p.hall(*f.at(u, v), 4 * m, 4 * m, high * m, TILE_WHITE, None)
    _fire_tile_facade(p, tower[0], tower[1], 4 * m, (0, high * m))
    _fire_tile_facade(p, tower[1], tower[2], 4 * m, (0, high * m))
    _plinth(p, tower, high * m, COBALT, 0.6 * m)
    _craft_band(p, tower, 0.35 * m, 0.5 * m, STOVE_GREEN)
    for k in range(round(high / 3.6) - 1):
        head = k * 3.6 * m + 1.4 * m
        for a, b, glass in ((tower[0], tower[1], WINDOW), (tower[1], tower[2], shade(WINDOW, 0.8))):
            _craft_casement(p, a, b, 4 * m, 0.5, 1.1 * m, (head, head + 1.8 * m), glass, COBALT)
    dx, dy = f.at(u, v, high)
    dome = [(0, 2.4 * m), (0.4 * m, 2.4 * m), (1.4 * m, 2.2 * m), (2.4 * m, 1.6 * m)]
    dome += [(3.2 * m, 0.8 * m), (3.6 * m, 0)]
    _turned(p, dx, dy + 1.0 * m, [(0, 2.5 * m), (1.0 * m, 2.5 * m)], TILE_WHITE)
    _craft_hoop(p, dx, dy + 0.5 * m, 2.5 * m, 0.4 * m, COBALT)
    _turned(p, dx, dy, dome, STOVE_GREEN)
    for h, half in ((1.0 * m, 2.25 * m), (2.0 * m, 1.85 * m)):
        _craft_hoop(p, dx, dy - h, half, 0.15 * m, GLAZE_AMBER)
    _bar(p, (dx, dy - 3.5 * m), (dx, dy - 5.0 * m), 0.18 * m, GILT)
    p.blob(dx - 0.35 * m, dy - 5.3 * m, dx + 0.35 * m, dy - 4.6 * m, GILT)


def _clay_tiled_gable(p: Painter, top: tuple, rise: float, deep: float) -> None:
    """The gable at the end of the tile palace's roof, `deep` units across, faced in white tiles
    every other one painted with a small blue flower like its walls, under a cobalt verge."""
    _, front, right, _ = top
    apex = ((front[0] + right[0]) / 2, (front[1] + right[1]) / 2 - rise)
    p.polygon([front, right, apex], TILE_WHITE)
    cols = max(2, round(deep / (0.6 * METRE)))
    rows = max(2, round(rise / (0.6 * METRE)))
    q = 0.09 * METRE
    for j in range(rows):
        k = (j + 0.5) / rows
        for i in range(cols):
            t = (i + 0.5) / cols
            if abs(t - 0.5) > (1 - k) / 2 - 0.02 or (i + j) % 2:
                continue
            x = front[0] + (right[0] - front[0]) * t
            y = front[1] + (right[1] - front[1]) * t - rise * k
            p.blob(x - q, y - q, x + q, y + q, COBALT)
    _bar(p, front, apex, 0.3 * METRE, shade(COBALT, 0.8))
    _bar(p, apex, right, 0.3 * METRE, shade(COBALT, 0.7))


def _clay_tiled(p: Painter, f: Frame, colours: tuple[RGB, ...]) -> Callable[[Local], None]:
    """A dray's load of stacks of tiles laid on edge, one stack of each of `colours`, their
    courses showing."""

    def load(at: Local) -> None:
        count = len(colours)
        for k, colour in enumerate(colours):
            a0 = 0.15 + k * 3.0 / count
            a1 = a0 + 3.0 / count - 0.2
            _block(p, f, at, (a0, a1), (-0.6, 0.6), (1.05, 1.75), colour, shade(colour, 1.12))
            for z in (1.25, 1.45, 1.65):
                _rod3(p, f, at(a0, 0.61, z), at(a1, 0.61, z), 0.04, shade(colour, 0.7))

    return load


def mega_tile_works() -> Sprite:
    """A great tile works filling its cell: on the street its palace of tiles, three storeys
    faced all over in blue and white with a tiled picture of a ship in full sail across its front,
    under a green glazed roof laid with amber diamonds, and a corner tower capped by a green
    glazed dome and a gilt finial; beside it the glazing shop with its doors open on the tubs of
    glaze and racks of blue, green, white and amber tiles before it; behind them three long
    drying sheds open to the wind with racks of raw tiles, hacks and a horse-turned pug mill by a
    heap of cream clay; in the kiln yard three vaulted brick kilns glowing at their mouths
    between two square stacks; and on the other side the press house of brick and a stockyard of
    red roof tiles and green stove tiles where drays are loaded."""
    m = METRE
    rng = random.Random(1851)
    p = Painter(70, 66, (35, 46))
    f = Frame(0.0, 0.0)

    def at(u: float, v: float) -> tuple[float, float]:
        return f.at(u, v)

    grounds.lay_ground(
        p,
        f,
        [(-21.0, -11.0), (24.0, -11.0), (24.0, 8.0), (20.5, 9.5), (-4.0, 1.0), (-21.0, 1.0)],
        "earth",
        seed=41,
    )
    grounds.lay_ground(
        p,
        f,
        [(-1.0, 1.0), (22.5, 1.0), (22.5, 18.0), (-1.0, 18.0)],
        "cinders",
        seed=42,
        fray=0.6,
    )
    grounds.lay_ground(
        p,
        f,
        [(11.5, -21.0), (22.5, -18.0), (24.0, -11.0), (11.5, -11.0)],
        "setts",
        seed=43,
    )
    grounds.lay_ground(
        p,
        f,
        [(-12.0, -22.8), (10.0, -22.8), (9.0, -24.8), (4.0, -26.8), (-7.0, -27.6), (-12.5, -26.0)],
        "flagstones",
        seed=44,
        kerb=True,
    )
    _craft_open_shed(p, *at(-11.0, 18.0), 20 * m, 6 * m, 3.2 * m, 2.2 * m)
    _craft_open_shed(p, *at(-11.0, 10.5), 20 * m, 6 * m, 3.2 * m, 2.2 * m)
    _craft_kiln_block(p, *at(4.0, 14.0))
    _craft_kiln_block(p, *at(13.0, 14.0))
    _fire_square_stack(p, *at(20.0, 13.5), 32 * m)
    _clay_coal(p, f, 5.5, 7.8, 1.5, rng)
    _clay_range(
        p,
        f,
        (-27.0, -21.5, -11.0, 3.5),
        4.6,
        2.4,
        rng,
        ridge="v",
        lit_bays=(2.75,),
        side_bays=tuple(1.5 + 2.4 * k for k in range(6)),
        side_doors=(6.3,),
        wall=WORKS_BRICK,
        roof=ROOF_TILE,
        cover="plain",
        brick=True,
        door=STOVE_GREEN,
    )
    _craft_open_shed(p, *at(-10.5, 3.0), 19 * m, 6 * m, 3.2 * m, 2.2 * m)
    _craft_kiln_block(p, *at(13.0, 5.0))
    _fire_square_stack(p, *at(20.0, 4.5), 28 * m)
    _porcelain_hand(p, f, 8.4, 1.0, 1, rng)
    for v in (-1.2, -3.0):
        _craft_hack(p, *at(-14.0, v), 9 * m)
    _clay_heap(p, f, 2.5, -1.0, 2.8, CREAM_CLAY, rng)
    _craft_pug_mill(p, *at(7.4, -4.6))
    _porcelain_hand(p, f, 3.6, -4.4, 2, rng)
    _porcelain_hand(p, f, -8.0, -1.6, 0, rng)
    _clay_range(
        p,
        f,
        (14.0, 23.0, -11.0, -3.5),
        7.2,
        2.8,
        rng,
        floors=2,
        lit_bays=(1.4, 3.5, 5.6, 7.7),
        side_bays=(1.3, 3.75, 6.2),
        lit_doors=(5.6,),
        wall=WORKS_BRICK,
        roof=ROOF_TILE,
        cover="plain",
        brick=True,
        door=STOVE_GREEN,
    )
    for u, v, colour, high in (
        (18.0, -0.5, ROOF_TILE, 1.3),
        (20.5, -0.5, STOVE_GREEN, 1.0),
        (23.0, -0.5, ROOF_TILE, 1.5),
        (18.5, 2.3, ROOF_TILE, 1.1),
        (21.0, 2.3, ROOF_TILE, 1.4),
        (23.5, 2.3, STOVE_GREEN, 1.2),
    ):
        _craft_tile_stack(p, *at(u, v), colour, high * m)
    _clay_dray(p, f, 5.5, -9.0, _clay_tiled(p, f, (ROOF_TILE, STOVE_GREEN, ROOF_TILE)))
    _porcelain_hand(p, f, 12.6, -9.4, 2, rng)
    for u, v, colour, high in (
        (13.5, -14.0, ROOF_TILE, 1.2),
        (16.0, -14.0, ROOF_TILE, 1.5),
        (18.5, -14.0, STOVE_GREEN, 1.0),
        (14.0, -16.6, STOVE_GREEN, 1.3),
        (16.5, -16.6, ROOF_TILE, 0.9),
        (19.0, -16.6, ROOF_TILE, 1.4),
        (14.5, -19.2, ROOF_TILE, 1.1),
        (17.0, -19.2, STOVE_GREEN, 1.2),
    ):
        _craft_tile_stack(p, *at(u, v), colour, high * m)
    _clay_dray(p, f, 22.0, -12.0, _clay_tiled(p, f, (ROOF_TILE, ROOF_TILE)), "v")
    _porcelain_hand(p, f, 20.6, -19.0, 3, rng)
    _fire_glazing_shop(p, *at(-16.0, -14.5), 10 * m, 5.5 * m)
    _fire_tile_rack(p, *at(-18.0, -18.8), 3.6 * m, (COBALT, TILE_WHITE, STOVE_GREEN, GLAZE_AMBER))
    _fire_tile_rack(p, *at(-13.4, -18.8), 3.6 * m, (STOVE_GREEN, TILE_WHITE, COBALT, TILE_WHITE))
    house = _fire_tiled_house(p, *at(-1.0, -18.0), 20 * m, 9 * m, 3, True)
    _fire_glazed_roof(p, house, 4.4 * m, STOVE_GREEN, GLAZE_AMBER)
    _clay_tiled_gable(p, house, 4.4 * m, 9 * m)
    _clay_tile_tower(p, f, 8.5, -21.0, 17.6)
    for u in (-9.0, 5.5):
        _lamp_post(p, *at(u, -24.2), 4)
    _porcelain_hand(p, f, -4.0, -24.8, 1, rng, woman=True)
    _porcelain_hand(p, f, 1.6, -25.6, 0, rng)
    return p.sprite()


# The great brickworks.


def _clay_brick_stack(
    p: Painter, f: Frame, u: float, v: float, long: float, deep: float, high: float, colour: RGB
) -> None:
    """A stack of fired bricks set out in the yard for sale, `long` along u from (u, v), `deep`
    back along v and `high`: its courses and staggered joints on its faces, each brick a shade
    of its own here and there."""
    at = _straight(u, v + deep)
    _block(p, f, at, (0, long), (0, deep), (0, high), colour, shade(colour, 1.1), 0.8)
    lit, side = Face(f, u, v, True), Face(f, u + long, v, False)
    for face, wide in ((lit, long), (side, deep)):
        course = 0.15
        for k in range(1, round(high / course)):
            z = k * course
            _rod(p, face, (0, z), (wide, z), 0.025, shade(colour, 0.72))
            for s in np.arange(0.12 + 0.12 * (k % 2), wide, 0.24):
                _rod(p, face, (s, z - course), (s, z), 0.02, shade(colour, 0.78))


def _clay_bricks(p: Painter, f: Frame, colour: RGB) -> Callable[[Local], None]:
    """A dray's load of fired bricks stacked flat on its bed, three stacks along it."""

    def load(at: Local) -> None:
        for a0 in (0.15, 1.2, 2.25):
            _block(
                p, f, at, (a0, a0 + 0.95), (-0.65, 0.65), (1.05, 1.6), colour, shade(colour, 1.1)
            )
            for z in (1.2, 1.35, 1.5):
                _rod3(p, f, at(a0, 0.66, z), at(a0 + 0.95, 0.66, z), 0.03, shade(colour, 0.72))

    return load


def _clay_pit(
    p: Painter, f: Frame, ground: Ground, deep: float, bench: float, rng: random.Random
) -> None:
    """A clay pit dug into the ground over `ground` (u0, u1, v0, v1), `deep` metres down to its
    floor in two benches each `bench` wide along its far sides: faces of raw clay streaked with
    its seams, the bench tops trodden lighter, a muddy floor with a puddle in it, the near sides
    hidden under the rim."""
    u0, u1, v0, v1 = ground
    half = deep / 2
    clay = BRICK_CLAY
    mouth = [f.at(u0, v0), f.at(u1, v0), f.at(u1, v1), f.at(u0, v1)]
    with _seen_through(p, mouth):
        floor = [f.at(u0, v0, -deep), f.at(u1, v0, -deep), f.at(u1, v1, -deep)]
        floor.append(f.at(u0, v1, -deep))
        p.polygon(floor, (112, 90, 64))
        px, py = f.at((u0 + u1) / 2 + 1.0, (v0 + v1) / 2 - 2.0, -deep)
        p.blob(px - 3.0 * M, py - 1.1 * M, px + 3.0 * M, py + 1.1 * M, (98, 126, 146))
        p.blob(px - 2.0 * M, py - 0.7 * M, px - 0.4 * M, py - 0.2 * M, (128, 160, 180))
        for k, (z0, z1, w) in enumerate(((-deep, -half, bench), (-half, 0.0, 0.0))):
            back = [f.at(u0 + w, v1 - w, z0), f.at(u1, v1 - w, z0)]
            back += [f.at(u1, v1 - w, z1), f.at(u0 + w, v1 - w, z1)]
            p.polygon(back, shade(clay, 0.92 - 0.06 * k))
            left = [f.at(u0 + w, v0, z0), f.at(u0 + w, v1 - w, z0)]
            left += [f.at(u0 + w, v1 - w, z1), f.at(u0 + w, v0, z1)]
            p.polygon(left, shade(clay, 0.7 - 0.05 * k))
            for _ in range(int((u1 - u0) / 1.5)):
                a = rng.uniform(u0 + w + 0.3, u1 - 0.6)
                z = rng.uniform(z0 + 0.3, z1 - 0.3)
                _bar(
                    p,
                    f.at(a, v1 - w, z),
                    f.at(a + rng.uniform(0.6, 1.6), v1 - w, z + rng.uniform(-0.15, 0.15)),
                    0.08 * M,
                    shade(clay, rng.choice((0.78, 1.08, 0.84))),
                )
            for _ in range(int((v1 - v0) / 1.5)):
                b = rng.uniform(v0 + 0.3, v1 - w - 0.6)
                z = rng.uniform(z0 + 0.3, z1 - 0.3)
                _bar(
                    p,
                    f.at(u0 + w, b, z),
                    f.at(u0 + w, b + rng.uniform(0.6, 1.6), z + rng.uniform(-0.15, 0.15)),
                    0.08 * M,
                    shade(clay, rng.choice((0.6, 0.78, 0.66))),
                )
            if w == 0.0:
                continue
        top = [f.at(u0, v1, -half), f.at(u1, v1, -half), f.at(u1, v1 - bench, -half)]
        top += [f.at(u0 + bench, v1 - bench, -half), f.at(u0 + bench, v0, -half)]
        top.append(f.at(u0, v0, -half))
        p.polygon(top, shade(clay, 1.06))
        lower = [f.at(u0 + bench, v1 - bench, -deep), f.at(u1, v1 - bench, -deep)]
        lower += [f.at(u1, v1 - bench, -half), f.at(u0 + bench, v1 - bench, -half)]
        p.polygon(lower, shade(clay, 0.92))
        side = [f.at(u0 + bench, v0, -deep), f.at(u0 + bench, v1 - bench, -deep)]
        side += [f.at(u0 + bench, v1 - bench, -half), f.at(u0 + bench, v0, -half)]
        p.polygon(side, shade(clay, 0.7))
        for a, b in ((f.at(u0 + bench, v1 - bench, -deep), f.at(u0 + bench, v1 - bench, -half)),):
            _bar(p, a, b, 0.08 * M, shade(clay, 0.55))
    for a, b in ((f.at(u0, v1), f.at(u1, v1)), (f.at(u0, v0), f.at(u0, v1))):
        _bar(p, a, b, 0.14 * M, shade(clay, 0.62))


def mega_brickworks() -> Sprite:
    """A great brickworks filling its cell: two Hoffmann ring kilns side by side, each 30 m long,
    their sooty ovals pierced by arched wickets glowing here and there, their feeding floors
    under pantiled roofs on posts and their two tall chimneys smoking; a deep clay pit dug in
    benches where a steam navvy bites into the clay face and tipping tubs run on a narrow-gauge
    tramway to the machine house of brick where the clay is ground and pressed; long open sheds
    over hacks of cream green bricks; stacks of fired red and orange bricks in the yard, a coal
    heap for the kilns, a little office at the gate, carts loading bricks, and a railway siding
    along the front where a train of open wagons is loaded."""
    m = METRE
    rng = random.Random(1858)
    p = Painter(70, 72, (35, 52))
    f = Frame(0.0, 0.0)

    def at(u: float, v: float) -> tuple[float, float]:
        return f.at(u, v)

    grounds.lay_ground(
        p,
        f,
        [(-11.0, -21.0), (21.0, -21.0), (25.0, -14.0), (27.5, -9.0), (21.0, -8.0), (-11.0, -8.0)],
        "earth",
        seed=51,
    )
    grounds.lay_ground(
        p,
        f,
        [(22.5, -9.0), (27.0, -8.0), (28.5, 0.0), (27.0, 8.0), (22.5, 8.0)],
        "earth",
        seed=56,
        fray=0.6,
    )
    grounds.lay_ground(
        p,
        f,
        [(-21.0, -20.0), (-11.0, -20.0), (-11.0, -9.0), (-24.5, -9.0), (-24.0, -14.0)],
        "earth",
        seed=52,
        fray=0.6,
    )
    grounds.lay_ground(
        p,
        f,
        [(-21.0, 13.5), (-13.0, 13.5), (-13.0, 21.0), (-19.0, 21.0)],
        "cinders",
        seed=53,
    )
    grounds.lay_ground(
        p,
        f,
        [(17.5, 6.5), (24.0, 6.5), (24.5, 13.0), (19.0, 17.0), (17.5, 17.0)],
        "earth",
        seed=54,
    )
    grounds.lay_ground(
        p,
        f,
        [(-27.0, -9.5), (-12.0, -9.5), (-12.0, 12.5), (-26.5, 12.5)],
        "earth",
        seed=55,
        fray=0.5,
    )
    _clay_pit(p, f, (-26.0, -13.0, -8.5, 11.5), 4.4, 2.2, rng)
    _fire_navvy(p, *f.at(-19.0, 5.0, -4.4))
    _fire_narrow_gauge(p, f.at(-22.0, -3.0, -4.4), f.at(-15.0, -3.0, -4.4))
    for u in (-20.6, -18.5):
        _brick_tub(p, *f.at(u, -3.0, -4.4))
    _clay_coal(p, f, -17.0, 17.4, 2.4, rng)
    _porcelain_hand(p, f, -14.6, 15.0, 2, rng)
    _fire_ring_kiln(p, *at(2.0, 13.0), 30, 46 * m)
    for u, v, colour in ((17.9, 13.0, BRICK_FIRED), (17.9, 10.0, BRICK_ORANGE)):
        _clay_brick_stack(p, f, u, v, 2.6, 1.8, 1.9, colour)
    _clay_dray(p, f, 21.6, 14.2, _clay_bricks(p, f, BRICK_FIRED), "v")
    _fire_ring_kiln(p, *at(6.5, -1.0), 30, 42 * m)
    _clay_brick_stack(p, f, 26.0, 4.0, 1.8, 2.8, 2.0, BRICK_FIRED)
    for v in (4.0, 0.4, -3.2):
        _clay_brick_stack(p, f, 23.4, v, 1.8, 2.8, 1.7, BRICK_ORANGE if v > 0 else BRICK_FIRED)
    _fire_narrow_gauge(p, at(-25.0, -10.0), at(-10.0, -10.0))
    for u in (-22.0, -19.9, -17.8):
        _brick_tub(p, *at(u, -10.0))
    _porcelain_hand(p, f, -14.6, -9.0, 0, rng)
    _clay_range(
        p,
        f,
        (-20.0, -11.0, -19.0, -11.5),
        7.0,
        2.6,
        rng,
        floors=2,
        lit_bays=(1.5, 4.5, 7.5),
        side_bays=(1.4, 3.75, 6.1),
        lit_doors=(4.5,),
        side_doors=(3.75,),
        wall=BRICK_KILN,
        roof=BRICK_PANTILE,
        brick=True,
        door=(70, 60, 54),
    )
    _clay_range(
        p,
        f,
        (-10.6, -7.5, -17.5, -12.5),
        3.4,
        1.2,
        rng,
        ridge="v",
        side_bays=(1.4,),
        side_doors=(3.6,),
        wall=BRICK_KILN,
        roof=BRICK_PANTILE,
        brick=True,
        door=(70, 60, 54),
    )
    _cylinder(
        p, f, (-9.2, -14.0, 4.0), (-9.2, -14.0, 12.5), 0.32, (52, 50, 54), 0.26, CLAY_SOOT, 10
    )
    _porcelain_smoke(p, *f.at(-9.0, -14.0, 13.0), 2, 0.6)
    for v in (-12.4, -17.0):
        _fire_hack_shed(p, *at(10.5, v), 20)
    for u, v in ((-5.2, -10.6), (-2.6, -10.6), (-5.2, -13.2)):
        _brick_hack(p, *at(u, v), 2.2, 1.3, 1.4)
    for u, v, colour in ((-5.0, -17.0, BRICK_FIRED), (-2.2, -17.0, BRICK_ORANGE)):
        _clay_brick_stack(p, f, u, v, 2.4, 1.6, 1.8, colour)
    _porcelain_hand(p, f, -2.0, -12.0, 1, rng)
    _clay_dray(p, f, -6.0, -19.6, _clay_bricks(p, f, BRICK_FIRED))
    _clay_dray(p, f, 27.0, 0.6, _clay_bricks(p, f, BRICK_ORANGE), "v")
    _porcelain_hand(p, f, 25.0, -5.0, 0, rng)
    _clay_range(
        p,
        f,
        (21.5, 25.5, -10.5, -6.5),
        3.4,
        1.8,
        rng,
        lit_bays=(1.2,),
        side_bays=(1.2,),
        side_doors=(2.9,),
        wall=BRICK_FIRED,
        roof=BRICK_PANTILE,
        brick=True,
        door=(70, 60, 54),
    )
    _porcelain_hand(p, f, 22.4, -12.4, 3, rng)
    _fire_siding(p, at(-15.0, -23.2), at(19.0, -23.2))
    for u in (-9.0, -2.0, 5.0, 12.0):
        _fire_brick_wagon(p, *at(u, -23.2))
    return p.sprite()

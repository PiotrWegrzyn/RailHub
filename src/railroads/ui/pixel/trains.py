"""Trains as pixel art. Each engine and car is a small model of boxes and cylinders
(railroads.ui.pixel.models), drawn for HEADINGS directions with the map's own projection.

Trains are drawn at DETAIL pixels for every map art pixel, so they keep their windows, wheels and
trim even though a car is less than a cell long.

All the looks go on one sheet. models.draw_model works out a picture one face at a time, which is
slow for thousands of pictures, so the sheet does its maths over all of a model's faces at once
instead: the same sums in the same order, so the pictures come out the same to the pixel, and a
change to draw_model's maths needs the same change here.
"""

import hashlib
import itertools
import math
import time
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from functools import cache
from typing import Self

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw

from railroads.sim.goods import Good
from railroads.sim.grids import FloatArray, IntArray
from railroads.sim.trains import GENERATIONS
from railroads.ui.iso_camera import TILT
from railroads.ui.pixel import train_parts as parts
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.models import (
    HEIGHT_PER_WIDTH,
    RGB,
    SHADES,
    Face,
    Model,
    decals,
    fine_shades,
    halfway,
    keeping_fine,
    outline_drawing,
    shade,
    without_fine,
)
from railroads.ui.pixel.train_scale import SCALE
from railroads.ui.pixel.wagons import (
    INSIDE,
    PLANE_PARTS,
    SECTION_GOODS,
    _diners,
    _passengers,
    car,
    car_half,
    dining,
    plane_part,
    section,
)

type Points = tuple[FloatArray, FloatArray, FloatArray]

HEADINGS = 24
# How many times as fine as the sheet close-up pictures must be drawn to show the finest details:
# valve gear, pipes, grab irons and the like, which only clutter a smaller picture.
FINEST_FROM = 6
DETAIL = 2

BLACK_IRON: RGB = (48, 48, 54)
SMOKEBOX: RGB = (72, 72, 80)
CAB_RED: RGB = (168, 42, 34)
ROOF_RED: RGB = (104, 28, 24)
BRASS: RGB = (206, 162, 70)
WHEEL_RED: RGB = (150, 36, 30)
FRAME: RGB = (34, 32, 34)
WINDOW: RGB = (44, 52, 68)
COAL: RGB = (28, 28, 30)
LOG: RGB = (148, 98, 56)
LOG_END: RGB = (200, 160, 110)
STEEL: RGB = (150, 166, 186)
ROOF_GREY: RGB = (110, 108, 112)
LIT_WINDOW: RGB = (236, 206, 120)
MOGUL_GREEN: RGB = (38, 86, 56)
MOGUL_ROOF: RGB = (24, 54, 36)
MAROON: RGB = (118, 30, 40)
MAROON_ROOF: RGB = (70, 20, 26)
BOXCAB_BROWN: RGB = (122, 74, 42)
EXPRESS_BLUE: RGB = (36, 78, 168)
EXPRESS_WHITE: RGB = (230, 232, 236)
TEE_RED: RGB = (128, 30, 42)
TEE_BEIGE: RGB = (214, 198, 156)
PANTOGRAPH: RGB = (60, 60, 66)
ORANGE: RGB = (240, 140, 36)
DINER_CREAM: RGB = (232, 218, 178)
WOOD: RGB = (128, 88, 54)
COPPER: RGB = (184, 108, 58)
LAGGING: RGB = (142, 90, 50)
TENDER_GREEN: RGB = (50, 84, 58)
APPLE_GREEN: RGB = (82, 136, 62)
LINING: RGB = (222, 222, 212)
GRAPHITE: RGB = (196, 198, 204)
BRUNSWICK: RGB = (34, 52, 42)
OCHRE: RGB = (176, 136, 62)
OAK: RGB = (178, 98, 42)
ROCKET_YELLOW: RGB = (236, 196, 32)

# Half the length of the boxcab and of the express, in model cells.
BOXCAB_HALF = 0.36
EXPRESS_HALF = 0.42
# How far a diesel's or electric's roof rises over the top of its sides at the middle.
ROOF_RISE = 0.015
UNIT_HALF_WIDTH = 0.085
SEAL: RGB = (26, 26, 30)
UNIT_ROOF: RGB = (84, 84, 90)
SILVER_ROOF: RGB = (176, 180, 188)
LINING_BLACK: RGB = (18, 18, 22)
LINING_RED: RGB = (214, 38, 32)
BEAM_RED: RGB = (196, 34, 28)
SMOKEBOX_BLACK: RGB = (40, 40, 46)
ROD: RGB = (196, 202, 210)
LAMP_WHITE: RGB = (232, 232, 226)
BRIGHT_BLUE: RGB = (30, 92, 188)
PLANET_GREEN: RGB = (44, 82, 54)
PLANET_LINE: RGB = (212, 186, 110)
PLANET_LAGGING: RGB = (196, 118, 60)
PLANET_TYRE: RGB = (150, 70, 48)
PLANET_BUFFER: RGB = (208, 88, 50)
LEATHER: RGB = (84, 58, 40)
GLASS: RGB = (170, 200, 210)
DARK_OAK: RGB = (92, 62, 40)
UP_GRAPHITE: RGB = (118, 120, 126)
GWR_CREAM: RGB = (226, 210, 168)
GWR_CHOCOLATE: RGB = (88, 54, 38)
S_BAHN_OCHRE: RGB = (214, 168, 70)
S_BAHN_RED: RGB = (140, 32, 32)
EN57_CREAM: RGB = (226, 208, 164)
EN57_RED: RGB = (164, 44, 42)
SU46_MINT: RGB = (152, 194, 150)
SU46_GREEN: RGB = (38, 106, 86)
GARTER_BLUE: RGB = (42, 88, 152)
A4_RED: RGB = (172, 38, 34)
A4_WHEEL: RGB = (136, 30, 34)
A4_SHADE: RGB = (112, 26, 26)
# How many faces the A4's shell has round its top, and up each of its valances over the wheels.
A4_ARC = 16
FENDER = 6
# Each point of a cross section of the A4's valances: its share of the way up from their foot to
# the crease and how much of their bulge it stands out, a round curve tucked in only a little at
# the foot, so it hides the tops of the wheels' tyres, and all the way at the crease.
VALANCE = tuple(
    (
        (math.sin(angle) + 0.5) / 1.5,
        math.cos(angle),
    )
    for angle in (math.pi * (2 / 3 * j / FENDER - 1 / 6) for j in range(FENDER + 1))
)
# How far up the A4's upper shell its upright sides reach, as a share of the way from the crease
# to the top.
SIDE_RISE = 0.25
BUFFER_HEAD: RGB = (210, 214, 220)
EXPRESS_OCHRE: RGB = (206, 160, 60)
OLIVE: RGB = (64, 72, 40)
CLARET: RGB = (96, 32, 38)
RUSSIA_IRON: RGB = (98, 112, 124)
GWR_GREEN: RGB = (28, 74, 46)
GWR_ORANGE: RGB = (232, 146, 44)
UMBER: RGB = (116, 70, 42)
DARK_UMBER: RGB = (66, 42, 30)
GOLD_LINE: RGB = (224, 184, 92)
CRIMSON_LAKE: RGB = (134, 30, 36)
LMS_YELLOW: RGB = (230, 192, 84)
PT47_GREEN: RGB = (64, 84, 58)
WHITE_TYRE: RGB = (236, 236, 228)
GLOSS_BLACK: RGB = (30, 32, 38)
VERMILION: RGB = (204, 52, 36)
LENS: RGB = (228, 230, 232)
SOOT: RGB = (8, 8, 10)
# The bark and the sawn ends of cordwood, each log in one of them, and the dark between them.
BARK: tuple[RGB, ...] = (
    (150, 92, 64),
    (132, 80, 58),
    (166, 104, 72),
    (120, 74, 54),
    (178, 116, 80),
    (142, 96, 70),
)
SAWN: tuple[RGB, ...] = ((218, 164, 118), (204, 148, 104), (228, 180, 132))
WOOD_SHADOW: RGB = (78, 48, 36)
UP_YELLOW: RGB = (226, 186, 72)
SP_WHITE: RGB = (224, 224, 216)
# Heavy freight colours: boxcar oxide red and a dark slate blue-grey, each with a darker roof.
UP_DARK_GREY: RGB = (72, 74, 78)
UP_LIGHT_GREY: RGB = (176, 178, 174)
UP_RED: RGB = (170, 36, 30)
OXIDE_RED: RGB = (126, 50, 36)
OXIDE_ROOF: RGB = (84, 34, 26)
SLATE: RGB = (60, 78, 104)
SLATE_ROOF: RGB = (40, 52, 70)
# Engines in service get dirty: grime off the track browns every face low down, the more the
# nearer the rails, and on a steam engine soot dulls every face turned up, the more near the
# chimney. Polished metal, glass and lamps are kept clean.
GRIME: RGB = (84, 72, 58)
SOOT_FALL: RGB = (38, 36, 36)
GRIME_HEIGHT = 0.16
GRIME_SHARE = 0.6
SOOT_SHARE = 0.35
SOOT_NEAR = 0.35
SOOT_REACH = 0.25
# Letters painted on tenders, each rows of dots from the top, seven rows tall.
GLYPHS: dict[str, tuple[str, ...]] = {
    "W": ("X...X", "X...X", "X...X", "X.X.X", "X.X.X", "XX.XX", "X...X"),
    "P": ("XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."),
    "L": ("X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"),
    "N": ("X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"),
    "E": ("XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"),
    "T": ("XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."),
    "S": (".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."),
    "O": (".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."),
    "U": ("X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."),
    "H": ("X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"),
    "C": (".XXXX", "X....", "X....", "X....", "X....", "X....", ".XXXX"),
    "I": ("XXX", ".X.", ".X.", ".X.", ".X.", ".X.", "XXX"),
    "F": ("XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."),
    "D": ("XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."),
    "M": ("X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"),
    "Y": ("X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."),
    "V": ("X...X", "X...X", "X...X", "X...X", "X...X", ".X.X.", "..X.."),
    "B": ("XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."),
    "K": ("X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"),
    "Z": ("XXXXX", "....X", "...X.", "..X..", ".X...", "X....", "XXXXX"),
    "J": ("..XXX", "...X.", "...X.", "...X.", "...X.", "X..X.", ".XX.."),
    "X": ("X...X", "X...X", ".X.X.", "..X..", ".X.X.", "X...X", "X...X"),
    "2": (".XXX.", "X...X", "....X", "...X.", "..X..", ".X...", "XXXXX"),
    "5": ("XXXXX", "X....", "XXXX.", "....X", "....X", "X...X", ".XXX."),
    "9": (".XXX.", "X...X", "X...X", ".XXXX", "....X", "....X", ".XXX."),
    "-": ("...", "...", "...", "XXX", "...", "...", "..."),
    "4": ("X..X.", "X..X.", "X..X.", "XXXXX", "...X.", "...X.", "...X."),
    "6": (".XXX.", "X....", "X....", "XXXX.", "X...X", "X...X", ".XXX."),
    "8": (".XXX.", "X...X", "X...X", ".XXX.", "X...X", "X...X", ".XXX."),
    "0": (".XXX.", "X...X", "X..XX", "X.X.X", "XX..X", "X...X", ".XXX."),
    "1": ("..X..", ".XX..", "..X..", "..X..", "..X..", "..X..", ".XXX."),
    "3": ("XXXX.", "....X", "....X", ".XXX.", "....X", "....X", "XXXX."),
    "7": ("XXXXX", "....X", "...X.", "..X..", ".X...", ".X...", ".X..."),
    "G": (".XXXX", "X....", "X....", "X..XX", "X...X", "X...X", ".XXX."),
    " ": ("..", "..", "..", "..", "..", "..", ".."),
    "A": (".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"),
    "R": ("XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"),
    "&": (".XX..", "X..X.", "X.X..", ".X...", "X.X.X", "X..X.", ".XX.X"),
    ".": (".", ".", ".", ".", ".", ".", "X"),
    # The two katakana of "KiHa", a Japanese diesel railcar.
    "\u30ad": ("..X..", "..X.X", "XXXX.", "..X..", "..XXX", "XXXX.", "...X."),
    "\u30cf": (".....", "..X..", ".X.X.", ".X.X.", ".X.X.", "X...X", "X...X"),
}


PLANK_SHADES = (1.0, 0.8, 0.93, 0.74, 0.97, 0.85, 0.9, 0.78)


def _planks(
    m: Model, u: tuple[float, float], radius: float, z: float, color: RGB, count: int = 14
) -> None:
    """Up close, the boards lagging a boiler: `count` strips along it round its upper part, each
    a shade of its own, with a dark seam between each two."""
    if not keeping_fine():
        return
    u0, u1 = u
    first = -0.15 * math.pi
    step = 1.3 * math.pi / count
    seam = shade(color, 0.5)
    with m.fine():
        for k in range(count):
            a, b = first + step * k, first + step * (k + 1)
            middle = (a + b) / 2
            normal = (0.0, math.cos(middle), math.sin(middle))
            out = radius + 0.0012
            corners = [
                (u0, out * math.cos(a), z + out * math.sin(a)),
                (u0, out * math.cos(b), z + out * math.sin(b)),
                (u1, out * math.cos(b), z + out * math.sin(b)),
                (u1, out * math.cos(a), z + out * math.sin(a)),
            ]
            m.faces.append(Face(corners[::-1], shade(color, PLANK_SHADES[k % 8]), normal))
            line = radius + 0.0018
            gap = step * 0.12
            corners = [
                (u0, line * math.cos(b - gap), z + line * math.sin(b - gap)),
                (u0, line * math.cos(b + gap), z + line * math.sin(b + gap)),
                (u1, line * math.cos(b + gap), z + line * math.sin(b + gap)),
                (u1, line * math.cos(b - gap), z + line * math.sin(b - gap)),
            ]
            m.faces.append(Face(corners[::-1], seam, (0.0, math.cos(b), math.sin(b))))


def _bands(
    m: Model,
    positions: tuple[float, ...],
    radius: float,
    z: float,
    color: RGB,
    half: float = 0.006,
) -> None:
    """Thin rings round a boiler, each `half` either side of its place."""
    for u in positions:
        m.cylinder_along((u - half, u + half), radius + 0.003, z, color)


def _roof(
    m: Model,
    u: tuple[float, float],
    half: float,
    z: tuple[float, float],
    color: RGB,
    crown: float | None = None,
) -> None:
    """A roof over `u`, `half` either side of the middle: a flat slab from `z[0]` to `z[1]` far
    out, arched up to `crown` (a little over the slab unless given) up close."""
    with m.coarse():
        m.box(u, (-half, half), z, color)
    with m.fine():
        m.vault(u, half, (z[0] + 0.006, crown or z[1] + 0.008), color)


def _dome(
    m: Model,
    u: float,
    radius: float,
    base: float,
    height: float,
    color: RGB,
    drum: RGB | None = None,
) -> None:
    """A dome standing on a boiler: a short drum with a rounded top, or a drum painted `drum`
    between rings of the top's metal under a bell-shaped top."""
    if drum is None:
        top = base + height * 0.45
        with m.coarse():
            m.cylinder_up(u, radius, (base, base + height * 0.8), color)
        with m.fine():
            m.cylinder_up(u, radius * 1.15, (base, base + 0.01), color)
            m.cylinder_up(u, radius, (base, top), color)
            m.cap(u, radius, (top, base + height), color)
        return
    waist = base + height * 0.5
    shoulder = waist + height * 0.16
    with m.coarse():
        m.cylinder_up(u, radius, (base, waist), drum)
        m.cylinder_up(u, radius * 0.92, (waist, base + height * 0.86), color)
    with m.fine():
        m.cylinder_up(u, radius * 1.2, (base, base + 0.007), color)
        m.cylinder_up(u, radius, (base + 0.007, waist - 0.004), drum)
        m.cylinder_up(u, radius * 1.07, (waist - 0.004, waist + 0.003), color)
        _cone_up(m, u, (radius * 1.04, radius * 0.86), (waist + 0.003, shoulder), color)
        m.cap(u, radius * 0.86, (shoulder, base + height), color)


def _cone_up(
    m: Model,
    u: float,
    radii: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    inside: bool = False,
) -> None:
    """A round funnel standing at `u`, `radii[0]` round at `z[0]` widening or narrowing to
    `radii[1]` at `z[1]`, open at both ends: its outside, or its inside seen down its mouth."""
    if m.skipping:
        return

    def build(sides: int) -> None:
        (r0, r1), (z0, z1) = radii, z
        rise = (r0 - r1) / (z1 - z0)
        out = -1.0 if inside else 1.0
        for k in range(sides):
            a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
            mid = (a0 + a1) / 2
            length = math.hypot(1.0, rise) / out
            normal = (math.cos(mid) / length, math.sin(mid) / length, rise / length)
            corners = [
                (u + r0 * math.cos(a0), r0 * math.sin(a0), z0),
                (u + r0 * math.cos(a1), r0 * math.sin(a1), z0),
                (u + r1 * math.cos(a1), r1 * math.sin(a1), z1),
                (u + r1 * math.cos(a0), r1 * math.sin(a0), z1),
            ]
            m.faces.append(Face(corners, color, normal))

    m.rounded(build)


def _ring_up(
    m: Model, u: float, radii: tuple[float, float], z: float, color: RGB, points: int = 24
) -> None:
    """A flat ring lying face up at height `z` round (`u`, 0), from `radii[0]` out to
    `radii[1]`: the rim round a chimney's mouth."""
    if not keeping_fine():
        return
    inner, outer = radii
    for k in range(points):
        a0, a1 = 2 * math.pi * k / points, 2 * math.pi * (k + 1) / points
        corners = [
            (u + inner * math.cos(a0), inner * math.sin(a0), z),
            (u + outer * math.cos(a0), outer * math.sin(a0), z),
            (u + outer * math.cos(a1), outer * math.sin(a1), z),
            (u + inner * math.cos(a1), inner * math.sin(a1), z),
        ]
        m.faces.append(Face(corners, color, (0.0, 0.0, 1.0)))


def _disc_up(m: Model, u: float, radius: float, z: float, color: RGB, points: int = 20) -> None:
    """A flat round patch lying face up at height `z` round (`u`, 0): a chimney's sooty mouth."""
    if not keeping_fine():
        return
    corners = [
        (
            u + radius * math.cos(2 * math.pi * k / points),
            radius * math.sin(2 * math.pi * k / points),
            z,
        )
        for k in range(points)
    ]
    m.faces.append(Face(corners, color, (0.0, 0.0, 1.0)))


def _boiler_rails(
    m: Model,
    u: tuple[float, float],
    z: float,
    radius: float,
    height: float,
    color: RGB,
    posts: int,
) -> None:
    """Round handrails along both sides of a boiler `radius` round, its middle `z` above the
    rails, `height` of its radius up it: each a pipe held a little off the boiler by knobbed
    stanchions."""
    if not keeping_fine():
        return
    u0, u1 = u
    level = z + radius * height
    surface = radius * math.sqrt(1.0 - height * height)
    out = surface + 0.011
    with m.fine():
        for side in (1.0, -1.0):
            start = len(m.faces)
            m.cylinder_along(u, 0.0042, level, color, color, 12)
            m.move(start, 0.0, side * out)
            for k in range(posts):
                at = u0 + 0.008 + (u1 - u0 - 0.016) * k / max(1, posts - 1)
                stem = tuple(sorted((side * (surface - 0.004), side * out)))
                knob = tuple(sorted((side * (out - 0.0045), side * (out + 0.0045))))
                m.cylinder_across(at, 0.0022, level, stem, color, color, 8)
                m.cylinder_across(at, 0.0062, level, knob, color, color, 10)


def _side_rods(m: Model, u: tuple[float, float], z: float) -> None:
    for v in (-0.09, 0.087):
        m.box(u, (v, v + 0.003), (z - 0.005, z + 0.005), STEEL)


def _pantograph(m: Model, u: float, roof: float) -> None:
    """A diamond-shaped current collector folded up on the roof at `u`."""
    top = roof + 0.08
    m.box((u - 0.08, u + 0.08), (-0.04, 0.04), (roof, roof + 0.01), PANTOGRAPH)
    m.slope((u - 0.07, roof + 0.01), (u, top), (-0.03, 0.03), PANTOGRAPH)
    m.slope((u + 0.07, roof + 0.01), (u, top), (-0.03, 0.03), PANTOGRAPH)
    m.box((u - 0.012, u + 0.012), (-0.07, 0.07), (top, top + 0.01), PANTOGRAPH)


def boxcab() -> Model:
    """A boxcab electric of the 1920s: a riveted brown box with a cab at each end, three windows
    in each end round a door out onto a railed platform with steps, a headlight over each door,
    louvres along the sides and two pantographs on the roof, on two bogies."""
    m = Model()
    h = BOXCAB_HALF
    box = h - 0.045
    color = BOXCAB_BROWN
    for u in (-0.2, 0.2):
        m.box((u - 0.12, u + 0.12), (-0.065, 0.065), (0.03, 0.07), FRAME)
        m.wheels([u - 0.07, u + 0.07], 0.035, FRAME, 0.075)
    m.box((-h, h), (-0.088, 0.088), (0.07, 0.09), FRAME)
    m.body((-box, box), (-0.085, 0.085), (0.09, 0.27), color)
    _roof(m, (-box - 0.008, box + 0.008), 0.09, (0.27, 0.285), ROOF_GREY)
    for end in (box, -box):
        out = 1.0 if end > 0 else -1.0
        with m.coarse():
            for v in ((-0.07, -0.03), (0.03, 0.07)):
                m.box((end - 0.004, end + 0.004), v, (0.18, 0.24), WINDOW)
        if keeping_fine():
            with m.fine():
                at = end + out * 0.0008
                parts.front_plate(m, at, (-0.024, 0.024), (0.1, 0.25), shade(color, 0.72))
                parts.front_plate(m, at + out * 0.0006, (-0.016, 0.016), (0.19, 0.24), WINDOW)
                for v in ((-0.075, -0.034), (0.034, 0.075)):
                    parts.front_plate(m, at, v, (0.178, 0.244), shade(color, 0.6))
                    parts.front_plate(
                        m, at + out * 0.0006, (v[0] + 0.005, v[1] - 0.005), (0.184, 0.238), WINDOW
                    )
                m.cylinder_along(
                    tuple(sorted((end, end + out * 0.02))), 0.014, 0.258, BLACK_IRON, BLACK_IRON
                )
                parts.front_ring(m, end + out * 0.0206, 0.258, 0.01, parts.LAMP, 0.0, 10)
                rail = 0.15
                for v in (0.08, -0.08):
                    m.box(
                        tuple(sorted((end + out * 0.004, end + out * 0.036))),
                        (v - 0.003, v + 0.003),
                        (rail, rail + 0.005),
                        BLACK_IRON,
                    )
                    m.box(
                        tuple(sorted((end + out * 0.032, end + out * 0.037))),
                        (v - 0.003, v + 0.003),
                        (0.09, rail),
                        BLACK_IRON,
                    )
                m.box(
                    tuple(sorted((end + out * 0.032, end + out * 0.037))),
                    (-0.08, 0.08),
                    (rail, rail + 0.005),
                    BLACK_IRON,
                )
                for v in ((0.06, 0.088), (-0.088, -0.06)):
                    m.box(
                        tuple(sorted((end + out * 0.02, end + out * 0.04))), v, (0.04, 0.046), FRAME
                    )
                    m.box(
                        tuple(sorted((end + out * 0.02, end + out * 0.04))), v, (0.06, 0.066), FRAME
                    )
    for u in (box - 0.075, -box + 0.035):
        with m.coarse():
            m.panel((u, u + 0.04), (0.18, 0.24), 0.0855, WINDOW)
        parts.window_frames(m, (u, u + 0.04), (0.178, 0.242), 0.0855, shade(color, 0.6), WINDOW)
    for u in (box - 0.13, -box + 0.09):
        m.panel((u, u + 0.03), (0.1, 0.25), 0.0855, shade(color, 0.72))
    parts.louvres(m, (-0.17, 0.17), (0.17, 0.235), 0.0857, color, 7, upright=True)
    for u in (-0.15, 0.15):
        with m.coarse():
            _pantograph(m, u, 0.285)
        parts.pantograph(m, u, 0.285, PANTOGRAPH, raised=u > 0)
    _hand_electric(m, h, (-0.2, 0.2), 0.07, 0.285)
    parts.rivets(m, (-box, box), 0.262, 0.0857, shade(color, 0.7), 16)
    parts.rivets(m, (-box, box), 0.1, 0.0857, shade(color, 0.7), 16)
    for end in (h, -h):
        parts.buffers(m, end, 0.08, beam=FRAME)
    return m


def _hand_electric(
    m: Model, half: float, bogies: tuple[float, ...], span: float, roof: float
) -> None:
    """The fine details of the hand-built electrics: bogies with axle boxes and solid wheels,
    lamps at both ends and a cable along the roof."""
    for c in bogies:
        for u in (c - span, c + span):
            parts.disc_wheel(m, u, 0.035, 0.075, FRAME)
        parts.bogie_frame(m, c, span + 0.05, 0.045, 0.088)
    for end in (half, -half):
        for v in (-0.05, 0.05):
            parts.lamp(m, end + (0.0006 if end > 0 else -0.0006), 0.12, v, parts.LAMP, 0.01)
    with m.fine():
        m.box((-half + 0.05, half - 0.05), (0.03, 0.036), (roof, roof + 0.006), parts.BRIGHT)


def _single_arm(m: Model, u: float, roof: float) -> None:
    """A single-arm pantograph raised on the roof at `u`: a base on insulators, a lower arm
    rising forward to a knee, an upper arm reaching back over it to the pan head across the
    top, with horns at both ends."""
    with m.coarse():
        m.box((u - 0.05, u + 0.05), (-0.035, 0.035), (roof, roof + 0.008), PANTOGRAPH)
        m.slope((u - 0.04, roof + 0.008), (u + 0.05, roof + 0.06), (-0.02, 0.02), PANTOGRAPH)
        m.slope((u + 0.05, roof + 0.06), (u - 0.01, roof + 0.1), (-0.01, 0.01), PANTOGRAPH)
        m.box((u - 0.022, u), (-0.07, 0.07), (roof + 0.1, roof + 0.108), PANTOGRAPH)
    if not keeping_fine():
        return
    with m.fine():
        for at in (u - 0.04, u + 0.04):
            for v in (-0.03, 0.03):
                start = len(m.faces)
                m.cylinder_up(at, 0.006, (roof, roof + 0.014), (230, 230, 220))
                m.move(start, 0.0, v)
        base = roof + 0.014
        m.box((u - 0.055, u + 0.055), (-0.04, 0.04), (base, base + 0.006), PANTOGRAPH)
        knee = (u + 0.055, base + 0.05)
        head = (u - 0.012, base + 0.1)
        for v in (-0.016, 0.016):
            m.slope((u - 0.04, base + 0.006), knee, (v - 0.004, v + 0.004), PANTOGRAPH)
        m.slope(knee, head, (-0.005, 0.005), PANTOGRAPH)
        m.slope(
            (u - 0.03, base + 0.006),
            (knee[0] - 0.01, knee[1] - 0.004),
            (-0.002, 0.002),
            parts.BRIGHT,
        )
        m.box(
            (head[0] - 0.012, head[0] + 0.012),
            (-0.065, 0.065),
            (head[1], head[1] + 0.007),
            PANTOGRAPH,
        )
        for side in (-1, 1):
            m.slope(
                (head[0], head[1] + 0.004),
                (head[0], head[1] - 0.012),
                tuple(sorted((side * 0.065, side * 0.08))),
                PANTOGRAPH,
            )


def _trolley_poles(m: Model, half: float, roof: float) -> None:
    """An interurban's two trolley poles on sprung bases at the ends of its roof: the rear one
    raised, reaching back up to the wire, the front one hauled down and lying along the roof,
    each with a wheel at its tip."""
    pole = (40, 40, 44)
    rear, front = -half + 0.12, half - 0.12
    for base in (rear, front):
        m.box((base - 0.02, base + 0.02), (-0.02, 0.02), (roof, roof + 0.012), pole)
    tip = (rear - 0.26, roof + 0.13)
    m.slope((rear, roof + 0.012), tip, (-0.004, 0.004), pole)
    m.slope((front, roof + 0.012), (front - 0.28, roof + 0.03), (-0.004, 0.004), pole)
    if not keeping_fine():
        return
    with m.fine():
        for v in (0.0042, -0.0042):
            parts.bar(m, (rear, roof + 0.012), tip, 0.006, v, pole)
        m.cylinder_across(tip[0], 0.008, tip[1], (-0.004, 0.004), BRASS, BRASS)
        m.box((front - 0.3, front - 0.27), (-0.004, 0.004), (roof, roof + 0.034), pole)


def express() -> Model:
    """The DB 103 of the 1960s: a long beige body over a red skirt, a streamlined nose at each
    end with a big two-pane windscreen and three lamps, a band of grilles and small windows
    along its upper sides, two pantographs on the roof and three-axle bogies."""
    m = Model()
    h = EXPRESS_HALF
    body = h - 0.1
    for u in (-0.25, 0.25):
        m.box((u - 0.12, u + 0.12), (-0.065, 0.065), (0.03, 0.07), FRAME)
        m.wheels([u - 0.075, u, u + 0.075], 0.033, FRAME, 0.075)
    m.box((-h + 0.02, h - 0.02), (-0.08, 0.08), (0.07, 0.09), shade(FRAME, 1.3))
    m.body((-body, body), (-0.085, 0.085), (0.07, 0.27), TEE_BEIGE)
    with m.coarse():
        m.panel((-body, body), (0.07, 0.15), 0.0855, TEE_RED)
    with m.fine():
        for v in (0.0853, -0.0853):
            parts.plate(m, (-body + 0.009, body - 0.009), (0.07, 0.15), v, TEE_RED)
    with m.coarse():
        m.panel((-body + 0.04, body - 0.04), (0.19, 0.235), 0.0856, shade(TEE_BEIGE, 0.6))
    if keeping_fine():
        with m.fine():
            for v in (0.0858, -0.0858):
                parts.plate(m, (-body + 0.04, body - 0.04), (0.185, 0.238), v, shade(FRAME, 1.6))
                for k in range(12):
                    at = -body + 0.06 + (2 * body - 0.12) * k / 11
                    tint = WINDOW if k in (0, 11) else shade(TEE_BEIGE, 0.75)
                    parts.plate(m, (at - 0.014, at + 0.014), (0.19, 0.233), v * 1.004, tint)
                    if k not in (0, 11):
                        for z in (0.198, 0.208, 0.218):
                            parts.plate(
                                m,
                                (at - 0.012, at + 0.012),
                                (z, z + 0.003),
                                v * 1.008,
                                shade(TEE_BEIGE, 0.5),
                            )
            parts.plate(m, (-body, body), (0.15, 0.154), 0.0858, parts.BRIGHT)
            parts.plate(m, (-body, body), (0.15, 0.154), -0.0858, parts.BRIGHT)
    _roof(m, (-body, body), 0.085, (0.27, 0.285), ROOF_GREY)
    for tip in (h, -h):
        root = body if tip > 0 else -body
        out = 1.0 if tip > 0 else -1.0
        with m.coarse():
            m.nose((root, tip), (0.07, 0.13, 0.27), 0.085, TEE_BEIGE)
        with m.fine():
            m.snout((root, tip), (0.07, 0.13, 0.27), 0.085, TEE_BEIGE)
            m.nose((tip - out * 0.03, tip + out * 0.004), (0.07, 0.11, 0.13), 0.08, TEE_RED)
            m.box(tuple(sorted((root, tip - out * 0.03))), (-0.0852, 0.0852), (0.07, 0.15), TEE_RED)
        a = (root + out * 0.004, 0.27 + 0.004)
        b = (root + (tip - root) * 0.6 + out * 0.004, 0.27 + (0.13 - 0.27) * 0.6 + 0.004)
        m.slope(a, b, (-0.065, 0.065), WINDOW)
        if keeping_fine():
            with m.fine():
                m.slope(
                    (a[0] + out * 0.002, a[1] + 0.001),
                    (b[0] - out * 0.002, b[1] + 0.001),
                    (-0.0025, 0.0025),
                    SEAL,
                )
                for v in (-0.05, 0.05):
                    parts.front_ring(m, tip + out * 0.0046, 0.12, 0.01, parts.LAMP, v, 10)
                parts.front_ring(m, root + out * 0.006, 0.278, 0.008, parts.LAMP, 0.0, 10)
    for u in (-0.17, 0.17):
        with m.coarse():
            _pantograph(m, u, 0.285)
        parts.pantograph(m, u, 0.285, PANTOGRAPH, raised=u > 0)
    for c in (-0.25, 0.25):
        for u in (c - 0.075, c, c + 0.075):
            parts.disc_wheel(m, u, 0.033, 0.075, FRAME)
        parts.bogie_frame(m, c, 0.13, 0.045, 0.088)
    with m.fine():
        m.box((-h + 0.05, h - 0.05), (0.03, 0.036), (0.285, 0.291), parts.BRIGHT)
    for end in (h, -h):
        parts.coupler(m, end, 0.05)
    return m


def _disc(
    m: Model, u: float, z: float, radius: float, v: float, color: RGB, teeth: bool = False
) -> None:
    """A flat round plate on the side of the model `v` out from its middle, facing out: a
    flywheel, or with `teeth` a cog."""
    points = 16 if teeth else 8
    corners = []
    for k in range(points):
        angle = 2 * math.pi * k / points
        reach = radius * (0.8 if teeth and k % 2 else 1.0)
        corners.append((u + reach * math.cos(angle), v, z + reach * math.sin(angle)))
    m.faces.append(Face(corners, color, (0, 1 if v > 0 else -1, 0)))


def _slant(
    m: Model, a: tuple[float, float], b: tuple[float, float], thick: float, v: float, color: RGB
) -> None:
    """A bar `thick` tall running at a slant from `a` to `b`, each a (u, z) point, on both sides
    of the model `v` out from its middle."""
    (au, az), (bu, bz) = a, b
    half = thick / 2
    for side in (v, -v):
        corners = [(au, side, az - half), (bu, side, bz - half), (bu, side, bz + half)]
        corners.append((au, side, az + half))
        m.faces.append(Face(corners, color, (0, 1 if side > 0 else -1, 0)))


@dataclass(frozen=True)
class Pioneer:
    """A steam engine of the first years: a small boiler on a frame with no cab, a tall thin
    chimney at the front and wheels given as (u, radius). It may have upright cylinders on the
    boiler with crossheads over them, beams along both sides worked by side cylinders, a flywheel
    or a cog for a rack rail on one side, cylinders slanting down to the front wheels, and a
    firebox at the back, square or with a domed top. Its front end may be painted apart from the
    boiler, and its chimney crowned with a ring of petals."""

    half: float
    boiler: RGB
    frame: RGB
    wheels: tuple[tuple[float, float], ...]
    wheel: RGB = FRAME
    chimney_color: RGB = BLACK_IRON
    chimney_top: float = 0.42
    radius: float = 0.065
    rods: bool = False
    uprights: tuple[float, ...] = ()
    crossheads: bool = False
    beams: bool = False
    flywheel: bool = False
    rack: bool = False
    slanted: bool = False
    firebox: RGB | None = None
    haystack: bool = False
    front: RGB | None = None
    hoops: RGB | None = None
    crown: bool = False
    tyre: RGB = parts.TYRE
    flue: float = 0.017
    hoop_count: int = 3
    upright: RGB = BRASS
    column: RGB | None = None
    back_end: RGB | None = None
    spokes: int = 6
    tubes: RGB | None = None
    chimney_at: float | None = None
    slide: bool = False
    cogs: bool = False

    @property
    def chimney(self) -> tuple[float, float]:
        if self.chimney_at is not None:
            return self.chimney_at, self.chimney_top
        return self.half - 0.06, self.chimney_top

    def model(self) -> Model:
        m = Model()
        h, r = self.half, self.radius
        z = 0.075 + r
        top = z + r
        m.box((-h, h), (-0.065, 0.065), (0.045, 0.075), self.frame)
        for u, size in self.wheels:
            m.wheels([u], size, self.wheel, 0.075)
        if self.rods:
            us = [u for u, _ in self.wheels]
            _side_rods(m, (min(us), max(us)), self.wheels[0][1])
        start = -h + 0.07
        if self.firebox is not None:
            high = top + 0.01 if self.haystack else top - 0.015
            m.box((start, start + 0.08), (-r, r), (0.075, high), self.firebox)
            if self.haystack:
                m.spire(start + 0.04, r, (top + 0.01, top + 0.07), self.firebox)
            start += 0.08
        m.cylinder_along((start, h - 0.02), r, z, self.boiler, shade(self.boiler, 0.8))
        if self.tubes is not None:
            self._tubes(m, (start + 0.01, h - 0.1), z, self.tubes)
        if self.front is not None:
            m.cylinder_along((h - 0.1, h - 0.015), r + 0.004, z, self.front, self.front)
            m.box((h - 0.1, h - 0.03), (-r * 0.7, r * 0.7), (0.06, z), self.front)
        u = self.chimney[0]
        m.cylinder_up(u, self.flue, (top - 0.01, self.chimney_top - 0.02), self.chimney_color)
        rim = self.flue + 0.009
        with m.coarse():
            m.box(
                (u - rim, u + rim),
                (-rim, rim),
                (self.chimney_top - 0.025, self.chimney_top),
                self.chimney_color,
            )
        with m.fine():
            m.cylinder_up(u, self.flue + 0.012, (top - 0.012, top + 0.004), self.chimney_color)
            m.cylinder_up(
                u,
                rim - 0.003,
                (self.chimney_top - 0.025, self.chimney_top - 0.012),
                self.chimney_color,
            )
            m.cylinder_up(u, rim, (self.chimney_top - 0.012, self.chimney_top), self.chimney_color)
        if self.slide:
            self._slide(m, z)
        if self.cogs:
            self._cogs(m)
        if self.back_end is not None:
            m.cylinder_along((start, start + 0.03), r + 0.004, z, self.back_end, self.back_end)
        if self.column is not None and self.uprights:
            middle = sum(self.uprights) / len(self.uprights)
            m.box(
                (middle - 0.03, middle + 0.03), (-0.03, 0.03), (top - 0.01, top + 0.1), self.column
            )
            m.box(
                (middle - 0.014, middle + 0.014),
                (-0.014, 0.014),
                (top + 0.1, self.chimney_top - 0.02),
                self.column,
            )
        for u in self.uprights:
            m.cylinder_up(u, 0.024, (top - 0.01, top + 0.06), self.upright)
            if self.crossheads:
                m.box(
                    (u - 0.008, u + 0.008), (-0.095, 0.095), (top + 0.06, top + 0.072), BLACK_IRON
                )
                for v in (-0.095, 0.087):
                    m.box((u - 0.005, u + 0.005), (v, v + 0.008), (0.05, top + 0.06), STEEL)
        if self.beams:
            self._beams(m, z, top)
        if self.flywheel:
            for v in (0.096, -0.096):
                _disc(m, -0.03, z + 0.02, 0.09, v, BLACK_IRON)
                _disc(m, -0.03, z + 0.02, 0.025, v * 1.01, BRASS)
        if self.rack:
            for v in (0.096, -0.096):
                _disc(m, 0.0, 0.065, 0.065, v, STEEL, teeth=True)
        if self.slanted:
            (front, size), *_ = self.wheels
            _slant(m, (-h + 0.12, z + 0.04), (front, size), 0.03, 0.09, self.front or self.boiler)
        self._fine(m, z, top)
        return m

    def _fine(self, m: Model, z: float, top: float) -> None:
        """Spoked wheels, hoops round the boiler, the chimney's dark mouth, the firehole door
        at the back and the grain of a wooden frame."""
        h, r = self.half, self.radius
        for u, size in self.wheels:
            parts.spoked_wheel(
                m,
                u,
                size,
                0.075,
                self.wheel,
                spokes=12 if size > 0.06 else self.spokes,
                tyre=self.tyre,
            )
        start = -h + 0.07 + (0.08 if self.firebox is not None else 0.0)
        end = h - (0.1 if self.front is not None else 0.02)
        hoops = self.hoops or shade(self.boiler, 0.7)
        with m.fine():
            for at in (start + 0.004, end - 0.004):
                m.cylinder_along((at - 0.004, at + 0.004), r + 0.006, z, shade(self.boiler, 0.75))
            for u, size in self.wheels:
                for v in (0.066, -0.066):
                    out = 1.0 if v > 0 else -1.0
                    m.box(
                        (u - 0.014, u + 0.014),
                        tuple(sorted((v, v + out * 0.004))),
                        (size - 0.012, 0.075),
                        shade(self.frame, 0.7),
                    )
            rail = 0.17
            for v in (0.06, -0.06):
                for u in (-h + 0.008, -h + 0.05):
                    m.box((u - 0.003, u + 0.003), (v - 0.003, v + 0.003), (0.075, rail), BLACK_IRON)
                m.box(
                    (-h + 0.005, -h + 0.053),
                    (v - 0.003, v + 0.003),
                    (rail, rail + 0.005),
                    BLACK_IRON,
                )
            for k in range(1, self.hoop_count + 1):
                at = start + (end - start) * k / (self.hoop_count + 1)
                m.cylinder_along((at - 0.004, at + 0.004), r + 0.003, z, hoops)
            u = self.chimney[0]
            if self.crown:
                for k in range(8):
                    angle = 2 * math.pi * k / 8
                    begin = len(m.faces)
                    m.spire(
                        u, 0.006, (self.chimney_top, self.chimney_top + 0.03), self.chimney_color
                    )
                    reach = self.flue + 0.005
                    m.move(begin, reach * math.cos(angle), reach * math.sin(angle))
            mouth = self.flue + 0.001
            parts.roof_plate(
                m, (u - mouth, u + mouth), (-mouth, mouth), self.chimney_top + 0.0006, COAL
            )
            parts.front_ring(m, -h + 0.07 - 0.0006, z - r * 0.3, r * 0.35, BLACK_IRON, 0.0, 10)
        if self.frame in (WOOD, OAK, DARK_OAK):
            parts.lines(m, (-h, h), (0.045, 0.075), 0.0656, shade(self.frame, 0.7), 1)
        if self.boiler in (LAGGING, OAK):
            _planks(m, (start, end), r, z, self.boiler)

    def _slide(self, m: Model, z: float) -> None:
        """Penydarren's piston rod running out of the cylinder at the back of the boiler on a
        long crosshead slide held out behind on a frame, with connecting rods from the
        crosshead forward to the cranks on the flywheel's shaft."""
        h = self.half
        back = -h + 0.11
        m.cylinder_along(
            (back - 0.01, back + 0.05),
            self.radius * 0.55,
            z + 0.02,
            BLACK_IRON,
            shade(BLACK_IRON, 1.3),
        )
        m.box((-h + 0.005, back), (-0.01, 0.01), (z + 0.012, z + 0.028), STEEL)
        for v in (0.018, -0.018):
            m.box((-h + 0.005, -h + 0.015), (v - 0.004, v + 0.004), (0.075, z + 0.03), WOOD)
        m.box((-h + 0.02, -h + 0.04), (-0.05, 0.05), (z + 0.01, z + 0.03), BLACK_IRON)
        if not keeping_fine():
            return
        with m.fine():
            for v in (0.052, -0.052):
                parts.bar(m, (-h + 0.03, z + 0.02), (-0.03, z + 0.02 - 0.04), 0.008, v, STEEL)

    def _cogs(self, m: Model) -> None:
        """The gear train on one side: a cog on each axle and a bigger one between them on the
        crank shaft, meshing."""
        side = -0.096
        (front, size), *rest = self.wheels
        back = rest[-1][0] if rest else front - 0.2
        _disc(m, front, size, size * 0.9, side, BLACK_IRON, teeth=True)
        _disc(m, back, size, size * 0.9, side, BLACK_IRON, teeth=True)
        _disc(
            m,
            (front + back) / 2,
            size + 0.02,
            size * 1.05,
            side - 0.004,
            shade(BLACK_IRON, 1.2),
            teeth=True,
        )
        with m.fine():
            for u in (front, back, (front + back) / 2):
                parts.ring(
                    m,
                    u,
                    size if u != (front + back) / 2 else size + 0.02,
                    0.01,
                    side - 0.006,
                    STEEL,
                    8,
                )

    def _tubes(self, m: Model, u: tuple[float, float], z: float, color: RGB) -> None:
        """The Rocket's boiler as the museum shows it, cut open along the top: black inside, with
        the copper fire tubes running through it."""
        r = self.radius
        m.box(u, (-r * 0.8, r * 0.8), (z + r * 0.5, z + r + 0.008), BLACK_IRON)
        with m.fine():
            for k in range(5):
                v = r * 0.6 * (k - 2) / 2
                m.box(u, (v - 0.003, v + 0.003), (z + r + 0.008, z + r + 0.012), color)

    def _beams(self, m: Model, z: float, top: float) -> None:
        """Puffing Billy's cylinders standing at the boiler's sides, working beams pivoted at the
        back that drive the wheels through rods hanging from their front ends."""
        h = self.half
        high = top + 0.08
        for v0, v1 in ((0.07, 0.092), (-0.092, -0.07)):
            m.box((0.0, 0.045), (v0, v1), (z - 0.03, high - 0.01), BLACK_IRON)
            m.box((-h + 0.07, 0.17), (v0 + 0.004, v1 - 0.004), (high, high + 0.016), FRAME)
            m.box((-h + 0.07, -h + 0.085), (v0 + 0.004, v1 - 0.004), (z, high), FRAME)
            m.box((0.155, 0.165), (v0 + 0.006, v1 - 0.006), (0.05, high), STEEL)


@dataclass(frozen=True)
class Band:
    """A band of `color` along the sides of a cab and its tender between heights `z`, edged above
    and below with a thin `stripe`."""

    color: RGB
    stripe: RGB
    z: tuple[float, float]


def _band(m: Model, u: tuple[float, float], v: float, band: Band) -> None:
    """Up close `band` painted on both sides `v` out from the middle, from `u[0]` to `u[1]`."""
    if not keeping_fine():
        return
    (low, high), edge = band.z, 0.0035
    with m.fine():
        for side in (v, -v):
            out = 1.0 if side > 0 else -1.0
            parts.plate(m, u, band.z, side, band.color)
            for z in ((high - edge, high), (low, low + edge)):
                parts.plate(m, u, z, side + out * parts.LAYER, band.stripe)


class Stack(Enum):
    """The shape of a steam engine's chimney: a tall one with a capped top, the Great Western's
    copper-topped one, a plain pipe, a wood burner's balloon, a coal burner's diamond spark
    arrester, or the short one of the bigger later boilers."""

    CAPPED = "capped"
    COPPER = "copper"
    STOVEPIPE = "stovepipe"
    BALLOON = "balloon"
    DIAMOND = "diamond"
    SHORT = "short"


class CabStyle(Enum):
    """How a steam engine shelters its crew: a weatherboard of the 1850s with round spectacles
    and no roof, a British cab cut down at the sides, the same with a side window, an American
    wooden cab with big windows, a later steel one, or a continental cab with a door at the
    back and a big window ahead of it."""

    WEATHERBOARD = "weatherboard"
    BRITISH = "british"
    WINDOWED = "windowed"
    WOODEN = "wooden"
    STEEL = "steel"
    CONTINENTAL = "continental"


class Valves(Enum):
    """The safety valves on the boiler: pop valves over the firebox, Ramsbottom valves in a
    brass trumpet, the Great Western's polished brass bonnet, Salter valves with their levers
    on the dome, or valves standing on the dome itself."""

    POP = "pop"
    TRUMPET = "trumpet"
    BONNET = "bonnet"
    SALTER = "salter"
    DOME = "dome"


class Lamps(Enum):
    """The lamps at the front: British oil lamps on the buffer beam, the three electric lamps of
    the continent, an American oil headlight on a bracket over the smokebox, or a round
    electric headlight on the smokebox front with number boards beside it."""

    BRITISH = "british"
    CONTINENTAL = "continental"
    OIL = "oil"
    ELECTRIC = "electric"


RUNNING_BOARD = 0.09


def _wheel_splasher(
    m: Model,
    u: float,
    radius: float,
    deck: float,
    v: tuple[float, float],
    color: RGB,
    beading: RGB | None,
    slots: bool = False,
    fender: bool = False,
) -> None:
    """A splasher over what of a wheel `radius` round at `u` rises above the running board, from
    `v[0]` to `v[1]` out on both sides: a curved cover with flat ends, up close beaded round its
    outer edge, and for a big single driver slotted to show the spokes turning under it; or as a
    `fender` only a narrow band round the wheel, its ends open to show the wheel under it."""
    if m.skipping:
        return
    reach = radius + 0.008
    rise = (deck - radius) / reach
    if rise >= 1.0:
        return
    first = math.asin(max(-1.0, rise))
    steps = 14
    angles = [first + (math.pi - 2 * first) * k / steps for k in range(steps + 1)]
    arc = [(u + reach * math.cos(a), radius + reach * math.sin(a)) for a in angles]
    for side in (1.0, -1.0):
        inner, outer = side * v[0], side * v[1]
        for (a, b), (c, d) in itertools.pairwise(arc):
            mid = ((a + c) / 2 - u, (b + d) / 2 - radius)
            length = math.hypot(*mid) or 1.0
            corners = [(a, inner, b), (c, inner, d), (c, outer, d), (a, outer, b)]
            m.faces.append(Face(corners, color, (mid[0] / length, 0.0, mid[1] / length)))
        if fender:
            for (a, b), (c, d) in itertools.pairwise(arc):
                ia = (u + (a - u) * 0.84, radius + (b - radius) * 0.84)
                ic = (u + (c - u) * 0.84, radius + (d - radius) * 0.84)
                for at, out in ((outer, side), (inner, -side)):
                    corners = [(a, at, b), (c, at, d), (ic[0], at, ic[1]), (ia[0], at, ia[1])]
                    m.faces.append(Face(corners, color, (0.0, out, 0.0)))
        else:
            m.faces.append(Face([(a, outer, b) for a, b in arc], color, (0.0, side, 0.0)))
            m.faces.append(
                Face([(a, inner, b) for a, b in reversed(arc)], color, (0.0, -side, 0.0))
            )
        if not keeping_fine():
            continue
        with m.fine():
            at = outer + side * parts.LAYER
            if beading is not None:
                for (a, b), (c, d) in itertools.pairwise(arc):
                    ia = (u + (a - u) * 0.9, radius + (b - radius) * 0.9)
                    ic = (u + (c - u) * 0.9, radius + (d - radius) * 0.9)
                    corners = [(a, at, b), (c, at, d), (ic[0], at, ic[1]), (ia[0], at, ia[1])]
                    m.faces.append(Face(corners, beading, (0.0, side, 0.0)))
            if not slots:
                continue
            dark = shade(color, 0.35)
            for k in range(1, 9):
                angle = math.pi * k / 9
                near, far = reach * 0.42, reach * 0.8
                if radius + near * math.sin(angle) < deck + 0.006:
                    continue
                parts.bar(
                    m,
                    (u + near * math.cos(angle), radius + near * math.sin(angle)),
                    (u + far * math.cos(angle), radius + far * math.sin(angle)),
                    reach * 0.07,
                    at + side * parts.LAYER,
                    dark,
                )


def _eagle(m: Model, u: float, z: float, size: float, color: RGB) -> None:
    """A crowned eagle with its wings raised, as on a Polish engine's smokebox door: `size`
    across its wings, centred at height `z` on a front at `u`, its crown in brass."""
    if not keeping_fine():
        return
    s = size / 2
    plates = [((-0.11, 0.11), (-0.34, 0.26)), ((-0.07, 0.07), (0.26, 0.46))]
    plates.append(((-0.17, 0.17), (-0.62, -0.34)))
    for side in (1.0, -1.0):
        for (a, b), height in (
            ((0.1, 0.5), (-0.06, 0.3)),
            ((0.32, 0.76), (0.12, 0.54)),
            ((0.56, 0.96), (0.32, 0.78)),
        ):
            plates.append((tuple(sorted((side * a, side * b))), height))
        plates.append((tuple(sorted((side * 0.04, side * 0.16))), (-0.5, -0.3)))
    with m.fine():
        for (v0, v1), (z0, z1) in plates:
            parts.front_plate(m, u, (v0 * s, v1 * s), (z + z0 * s, z + z1 * s), color)
        parts.front_plate(m, u, (-0.09 * s, 0.09 * s), (z + 0.46 * s, z + 0.6 * s), BRASS)


def _plough(m: Model, end: float, color: RGB) -> None:
    """Snow ploughs in front of the leading wheels, under a buffer beam at `end`: on each side a
    curved plate standing out in front of the beam's middle and sweeping back and out past the
    rail, from just over the rail head to just under the beam, with a tread plate on its top to
    stand on."""
    low, high, steps = 0.006, 0.042, 8
    for side in (1.0, -1.0):
        curve = [
            (end + 0.034 - 0.064 * (k / steps) ** 2, side * (0.022 + 0.082 * k / steps))
            for k in range(steps + 1)
        ]
        for (ua, va), (ub, vb) in itertools.pairwise(curve):
            length = math.hypot(ub - ua, vb - va) or 1.0
            normal = ((vb - va) / length, -(ub - ua) / length, 0.0)
            if normal[0] < 0:
                normal = (-normal[0], -normal[1], 0.0)
            corners = [(ua, va, low), (ub, vb, low), (ub, vb, high), (ua, va, high)]
            m.faces.append(Face(corners, color, normal))
            m.faces.append(Face(corners[::-1], shade(color, 0.6), (-normal[0], -normal[1], 0.0)))
            top = [(ua, va, high), (ub, vb, high), (ub, vb * 0.7, high), (ua, va * 0.7, high)]
            m.faces.append(Face(top, shade(color, 0.8), (0.0, 0.0, 1.0)))
        if keeping_fine():
            with m.fine():
                tread = tuple(sorted((side * 0.03, side * 0.064)))
                m.box((end - 0.004, end + 0.012), tread, (high, high + 0.003), STEEL)


def _bell(m: Model, u: float, base: float, color: RGB = BRASS) -> None:
    """An American engine's bell hung in a yoke on top of the boiler."""
    with m.coarse():
        m.cylinder_up(u, 0.014, (base, base + 0.04), color)
    with m.fine():
        for v in (-0.017, 0.017):
            m.box((u - 0.003, u + 0.003), (v - 0.003, v + 0.003), (base, base + 0.042), FRAME)
        m.box((u - 0.004, u + 0.004), (-0.02, 0.02), (base + 0.038, base + 0.044), FRAME)
        m.cylinder_up(u, 0.018, (base + 0.008, base + 0.014), color)
        m.cylinder_up(u, 0.014, (base + 0.014, base + 0.03), color)
        m.cap(u, 0.014, (base + 0.03, base + 0.038), color)


def _air_pump(m: Model, u: float, v: float, base: float) -> None:
    """A Westinghouse air pump standing on the running board: two cylinders one on another,
    the steam one above, with a pipe from it up to the boiler."""
    start = len(m.faces)
    m.cylinder_up(u, 0.014, (base, base + 0.035), BLACK_IRON)
    m.cylinder_up(u, 0.012, (base + 0.035, base + 0.07), shade(BLACK_IRON, 1.25))
    with m.fine():
        m.cylinder_up(u, 0.016, (base + 0.032, base + 0.038), BLACK_IRON)
        m.cylinder_up(u, 0.008, (base + 0.07, base + 0.08), BRASS)
    m.move(start, 0.0, v)


def _head_lamp(m: Model, u: float, z: float, v: float) -> None:
    """A British oil lamp standing on its iron at `u`: a white-painted body with a handle and a
    lit glass facing ahead."""
    if not keeping_fine():
        return
    with m.fine():
        m.box((u, u + 0.016), (v - 0.01, v + 0.01), (z, z + 0.024), LAMP_WHITE)
        m.box((u + 0.004, u + 0.012), (v - 0.003, v + 0.003), (z + 0.024, z + 0.03), LAMP_WHITE)
        parts.front_ring(m, u + 0.0166, z + 0.012, 0.0075, parts.LAMP, v, 10)


@dataclass(frozen=True)
class Steam:
    """A steam engine with a cab, drawn after a real one: driving wheels in one group, or two
    each with its own cylinders for an articulated engine, small wheels ahead and behind, a
    boiler with a smokebox, chimney, domes and safety valves, and a cab of its country and
    time. Wheels that rise above the running board run under splashers; a British engine's
    running board hangs a lined valance; an American one carries a pilot, a bell and a
    headlight. A tank engine carries its water in side tanks ahead of the cab and its coal in a
    bunker behind it instead of a tender. Sizes are model cells; `radius` is the boiler's. Some
    parts take their own colours: the handrails `rails`, the `splashers`, the leading and
    trailing wheels `small_wheels`, the cylinders' covers `cylinder_head`, the domes' drums
    `dome_drum` under tops of `dome_color`, the running board's `edge`, plates on the smokebox
    door and the boiler's sides of `door_plate` and `name_plate` rimmed in brass, the feed pipes
    along the boiler `pipes`, snow ploughs in front of the leading wheels `plough`, and what
    shows under a boiler pitched high, `underside`, its frames unless given; and the splashers
    may be only open `fenders`. The cab's sides rise `cab_rise` above the boiler's top.
    A `camelback` carries its driver's cab astride the boiler ahead of a wide firebox, its
    fireman under a roof at the back. An engine may carry an `emblem` on its smokebox door, its
    `number` on the cab's sides and, as German engines did, big plate smoke deflectors
    (`wagner`)."""

    half: float
    body: RGB
    roof: RGB
    drivers: tuple[tuple[float, ...], ...]
    driver: float
    wheel: RGB
    leading: tuple[float, ...] = ()
    trailing: tuple[float, ...] = ()
    radius: float = 0.08
    cab: float = 0.22
    cab_color: RGB | None = None
    cab_style: CabStyle = CabStyle.BRITISH
    trim: RGB = BRASS
    lining: RGB | None = None
    smokebox: RGB = SMOKEBOX_BLACK
    frames: RGB = FRAME
    valance: RGB | None = None
    beam: RGB = BEAM_RED
    cylinder: RGB | None = None
    domes: tuple[float, ...] = (0.0,)
    dome: tuple[float, float] = (0.03, 0.055)
    dome_color: RGB | None = None
    casing: tuple[float, float] | None = None
    stack: float = 0.09
    chimney_style: Stack = Stack.CAPPED
    valves: Valves = Valves.POP
    lamps: Lamps = Lamps.BRITISH
    headlight: RGB = BLACK_IRON
    cowcatcher: RGB | None = None
    slats: bool = True
    bell: float | None = None
    pumps: bool = False
    deflectors: RGB | None = None
    big_deflectors: bool = False
    inside: bool = False
    cylinders: float | None = None
    compound: float = 1.0
    lead: float = 0.03
    trailing_radius: float | None = None
    tyres: RGB = parts.TYRE
    tanks: float = 0.0
    bunker: float = 0.0
    belpaire: float = 0.0
    taper: float = 0.0
    smokebox_length: float = 0.08
    bands: int = 3
    plate: RGB | None = None
    beading: RGB | None = BRASS
    slots: bool = False
    round_windows: bool = True
    walschaerts: bool = False
    deck: float = RUNNING_BOARD
    pitch: float = 0.0
    rails: RGB = parts.BRIGHT
    splashers: RGB | None = None
    fenders: bool = False
    small_wheels: RGB | None = None
    cylinder_head: RGB | None = None
    dome_drum: RGB | None = None
    edge: RGB | None = None
    door_plate: RGB | None = None
    name_plate: RGB | None = None
    camelback: float = 0.0
    band: Band | None = None
    emblem: RGB | None = None
    number: str | None = None
    wagner: bool = False
    cab_rise: float = 0.05
    pipes: RGB = COPPER
    plough: RGB | None = None
    underside: RGB | None = None

    @property
    def front(self) -> float:
        """Where the smokebox's front is, ahead of which the buffer beam or pilot stands."""
        return self.half - 0.04

    @property
    def middle(self) -> float:
        """How high the middle of the boiler is."""
        return self.deck - 0.01 + self.radius + self.pitch

    @property
    def top(self) -> float:
        return self.middle + self.radius

    @property
    def cab_front(self) -> float:
        return -self.half + self.cab

    @property
    def cab_back(self) -> float:
        return -self.half + self.bunker

    @property
    def eave(self) -> float:
        """How high the cab's sides rise, where its roof starts."""
        return self.top + self.cab_rise

    @property
    def chimney(self) -> tuple[float, float]:
        shift = 0.035 if self.lamps is Lamps.OIL else 0.0
        return self.front - 0.07 - shift, self.top + self.stack

    @property
    def cylinder_height(self) -> float:
        """How high the cylinders' middles are: level with the driving axles, or for big wheels
        low under the running board."""
        return min(self.driver + 0.004, self.deck - 0.03)

    def model(self) -> Model:
        m = Model()
        self._chassis(m)
        self._running_board(m)
        self._boiler(m)
        self._fittings(m)
        self._front_end(m)
        if self.tanks or self.bunker:
            self._tanks(m)
        if self.camelback:
            self._camel_cabs(m)
        else:
            self._cab(m)
        self._motion(m)
        if keeping_fine():
            with m.finest():
                self._finest(m)
        return m

    def _camel_cabs(self, m: Model) -> None:
        """A camelback's two cabs: the driver's astride the boiler just ahead of the wide
        firebox, boarded, with tall windows each side and at the front and a rounded roof, and
        the fireman's at the back, a roof on posts over the deck behind the firebox."""
        u0 = self.cab_front + self.belpaire - 0.012
        u1 = u0 + self.camelback
        color = self.cab_color or self.body
        eave, wide = self.top + 0.07, 0.1
        m.body((u0, u1), (-wide, wide), (self.deck, eave), color)
        with m.coarse():
            m.box(
                (u0 - 0.012, u1 + 0.012),
                (-wide - 0.01, wide + 0.01),
                (eave, eave + 0.018),
                self.roof,
            )
        with m.fine():
            m.vault((u0 - 0.012, u1 + 0.012), wide + 0.01, (eave - 0.002, eave + 0.026), self.roof)
        waist = self.top - 0.01
        window = (u0 + 0.014, u1 - 0.014)
        with m.coarse():
            m.panel(window, (waist, eave - 0.016), wide + 0.0006, WINDOW)
        parts.window_frames(
            m, window, (waist, eave - 0.016), wide + 0.0006, shade(color, 1.3), WINDOW, 2
        )
        if keeping_fine():
            with m.fine():
                for v in ((0.03, 0.08), (-0.08, -0.03)):
                    parts.front_plate(m, u1 + 0.0006, v, (waist, eave - 0.018), WINDOW)
                for v in (wide + 0.0008, -wide - 0.0008):
                    for k in range(1, 6):
                        at = u0 + (u1 - u0) * k / 6
                        parts.plate(
                            m,
                            (at - 0.0012, at + 0.0012),
                            (self.deck + 0.01, waist - 0.008),
                            v,
                            shade(color, 0.72),
                        )
        back, front = self.cab_back, self.cab_front
        shelter = self.top + 0.03
        for v in (0.088, -0.088):
            m.box((back + 0.004, back + 0.012), (v - 0.004, v + 0.004), (self.deck, shelter), color)
        m.box((back - 0.008, front + 0.012), (-0.1, 0.1), (shelter, shelter + 0.008), self.roof)

    def _chassis(self, m: Model) -> None:
        """The frames, the wheels and the splashers over those rising above the running
        board, and the cylinders of each group of driving wheels."""
        d, front = self.driver, self.front
        m.box((self.cab_back + 0.012, front), (-0.062, 0.062), (0.035, 0.08), self.frames)
        trailing = self.trailing_radius or self.lead
        small = self.small_wheels or self.wheel
        for wheels, radius in ((self.leading, self.lead), (self.trailing, trailing)):
            m.wheels(list(wheels), radius, small, 0.075)
            for u in wheels:
                parts.spoked_wheel(
                    m,
                    u,
                    radius,
                    0.075,
                    small,
                    spokes=10 if radius > 0.03 else 8,
                    tyre=self.tyres,
                )
        spokes = 16 if d >= 0.085 else 14 if d >= 0.06 else 12 if d >= 0.05 else 10
        for k, group in enumerate(self.drivers):
            m.wheels(list(group), d, self.wheel, 0.075)
            for u in group:
                parts.spoked_wheel(
                    m, u, d, 0.075, self.wheel, spokes=spokes, weight=True, tyre=self.tyres
                )
                _wheel_splasher(
                    m,
                    u,
                    d,
                    self.deck,
                    (0.058, 0.093),
                    self.splashers or self.body,
                    self.beading,
                    self.slots,
                    self.fenders,
                )
            if not self.inside:
                size = self.compound if k == 0 and len(self.drivers) > 1 else 1.0
                self._cylinders(m, self.cylinder_middle(group), size)

    def cylinder_middle(self, group: tuple[float, ...]) -> float:
        if self.cylinders is not None and group == self.drivers[0]:
            return self.cylinders
        return max(group) + self.driver + 0.045

    def _cylinders(self, m: Model, c: float, size: float) -> None:
        """A round cylinder on each side ahead of its driving wheels with a valve chest on top
        where it fits under the running board, and a saddle across between them; a square
        block far out."""
        color = self.cylinder or self.smokebox
        z = self.cylinder_height
        radius = 0.027 * size
        with m.coarse():
            m.box((c - 0.035, c + 0.035), (-0.1, 0.1), (z - radius, z + radius), color)
        out = 0.1 if self.cylinders is not None else 0.087
        with m.fine():
            head = self.cylinder_head or shade(color, 1.3)
            for v in (out, -out):
                start = len(m.faces)
                m.cylinder_along((c - 0.04, c + 0.04), radius, z, color, head)
                m.move(start, 0.0, v * (1 + (size - 1) * 0.3))
                chest = min(z + radius + 0.022, self.deck - 0.011)
                if chest > z + radius + 0.006:
                    m.box(
                        (c - 0.03, c + 0.03),
                        (v - 0.014, v + 0.014),
                        (z + radius - 0.004, chest),
                        color,
                    )
            m.box((c - 0.03, c + 0.03), (-0.06, 0.06), (z - 0.012, self.deck - 0.01), self.smokebox)

    def _running_board(self, m: Model) -> None:
        """The running board along the boiler and the cab floor, matte black, with the valance
        hanging from its edges, lined along its middle up close."""
        front = self.front
        back = -self.half + 0.004
        with m.polished(-1.0):
            m.box((back, front), (-0.095, 0.095), (self.deck - 0.01, self.deck), FRAME)
        if self.edge is not None and keeping_fine():
            with m.fine():
                for v in (0.0956, -0.0956):
                    parts.plate(m, (back, front), (self.deck - 0.01, self.deck), v, self.edge)
        if self.pitch:
            low = self.middle - self.radius * 0.6
            m.box(
                (self.cab_front - 0.01, front - 0.03),
                (-0.05, 0.05),
                (self.deck, low),
                self.underside or self.frames,
            )
        if self.valance is None:
            return
        for v in ((0.089, 0.096), (-0.096, -0.089)):
            m.box((back, front), v, (self.deck - 0.026, self.deck - 0.002), self.valance)
        if self.lining is None or not keeping_fine():
            return
        with m.fine():
            for v in (0.0962, -0.0962):
                parts.plate(
                    m,
                    (back + 0.006, front - 0.006),
                    (self.deck - 0.016, self.deck - 0.013),
                    v,
                    self.lining,
                )

    def _boiler(self, m: Model) -> None:
        """The boiler barrel, round or tapering, a round-topped or Belpaire firebox at its back,
        the smokebox on its saddle, lined or plain bands, handrails along it and the chimney."""
        r, z, front, top = self.radius, self.middle, self.front, self.top
        cab_front = self.cab_front
        smoke_back = front - 0.03 - self.smokebox_length
        barrel_back = cab_front - 0.01
        if self.belpaire:
            box_front = cab_front + self.belpaire
            wide = 0.1 if self.camelback else r + 0.002
            m.body(
                (cab_front - 0.01, box_front),
                (-wide, wide),
                (z - r * 0.6, top + 0.006),
                self.body,
            )
            barrel_back = box_front - 0.005
        if self.taper:
            _taper(m, (barrel_back, smoke_back), (r, r - self.taper), z, self.body)
        else:
            m.cylinder_along((barrel_back, smoke_back), r, z, self.body)
        m.cylinder_along((smoke_back, front - 0.006), r + 0.004, z, self.smokebox, self.smokebox)
        m.box((smoke_back + 0.006, front - 0.012), (-0.055, 0.055), (self.deck, z), self.smokebox)
        with m.fine():
            m.cylinder_along(
                (front - 0.008, front),
                r - 0.004,
                z,
                shade(self.smokebox, 1.12),
                shade(self.smokebox, 1.25),
            )
        start = barrel_back + 0.03
        step = (smoke_back - 0.02 - start) / max(1, self.bands - 1)
        for k in range(self.bands):
            u = start + step * k
            radius = r - self.taper * (u - barrel_back) / max(0.01, smoke_back - barrel_back)
            if self.lining is not None:
                _ring_band(m, u, radius, z, self.lining)
            else:
                with m.fine():
                    m.cylinder_along((u - 0.005, u + 0.005), radius + 0.003, z, self.trim)
        rail = barrel_back + 0.01, smoke_back + 0.04
        _boiler_rails(m, rail, z, r + 0.004, 0.5, self.rails, 5)
        if self.name_plate is not None and keeping_fine():
            middle = sum(self.domes) / len(self.domes) if self.domes else (rail[0] + rail[1]) / 2
            with m.fine():
                for v in (r + 0.0012, -r - 0.0012):
                    out = 1.0 if v > 0 else -1.0
                    plate = (middle - 0.028, middle + 0.028)
                    parts.plate(m, plate, (z + 0.002, z + 0.015), v, BRASS)
                    parts.plate(
                        m,
                        (plate[0] + 0.003, plate[1] - 0.003),
                        (z + 0.0045, z + 0.0125),
                        v + out * parts.LAYER,
                        self.name_plate,
                    )
                    parts.plate(
                        m,
                        (plate[0] + 0.008, plate[1] - 0.008),
                        (z + 0.0075, z + 0.0095),
                        v + out * 2 * parts.LAYER,
                        BRASS,
                    )
        self._chimney(m)

    def _chimney(self, m: Model) -> None:
        """The chimney in its style, black with a sooty mouth."""
        u, high = self.chimney
        base = self.top - 0.012
        iron = BLACK_IRON
        style = self.chimney_style
        if style is Stack.BALLOON:
            flare = base + (high - base) * 0.3
            lip = high - 0.012
            m.cylinder_up(u, 0.024, (base, flare), iron)
            _cone_up(m, u, (0.024, 0.06), (flare, lip), iron)
            with m.coarse():
                m.cylinder_up(u, 0.062, (lip, high), iron)
            with m.fine():
                m.cylinder_up(u, 0.036, (base, base + 0.014), iron)
                m.cylinder_up(u, 0.029, (flare - 0.008, flare + 0.002), iron)
                _cone_up(m, u, (0.062, 0.062), (lip, high - 0.004), iron)
                _cone_up(m, u, (0.066, 0.066), (high - 0.004, high), iron)
                _ring_up(m, u, (0.054, 0.066), high, iron)
                _cone_up(m, u, (0.02, 0.054), (flare, high), SOOT, inside=True)
                _disc_up(m, u, 0.02, flare, SOOT)
            return
        elif style is Stack.DIAMOND:
            m.cylinder_up(u, 0.02, (base, high - 0.05), iron)
            with m.coarse():
                m.box((u - 0.04, u + 0.04), (-0.04, 0.04), (high - 0.05, high), iron)
            with m.fine():
                m.cylinder_up(u, 0.03, (base, base + 0.012), iron)
                for k in range(5):
                    m.cylinder_up(
                        u,
                        0.024 + 0.0055 * k,
                        (high - 0.05 + 0.006 * k, high - 0.044 + 0.006 * k),
                        iron,
                    )
                for k in range(4):
                    m.cylinder_up(
                        u,
                        0.046 - 0.004 * k,
                        (high - 0.02 + 0.005 * k, high - 0.015 + 0.005 * k),
                        iron,
                    )
                m.cylinder_up(u, 0.028, (high - 0.002, high + 0.004), iron)
            mouth = 0.022
        elif style is Stack.STOVEPIPE:
            m.cylinder_up(u, 0.024, (base, high), iron)
            with m.fine():
                m.cylinder_up(u, 0.03, (base, base + 0.012), iron)
                m.cylinder_up(u, 0.027, (high - 0.008, high), iron)
            mouth = 0.02
        elif style is Stack.SHORT:
            m.cylinder_up(u, 0.03, (base, high), iron)
            with m.fine():
                m.cylinder_up(u, 0.042, (base, base + 0.014), iron)
                m.cylinder_up(u, 0.034, (high - 0.01, high), iron)
            mouth = 0.026
        else:
            m.cylinder_up(u, 0.025, (base, high - 0.016), iron)
            cap = COPPER if style is Stack.COPPER else iron
            with m.coarse():
                m.box((u - 0.032, u + 0.032), (-0.032, 0.032), (high - 0.016, high), cap)
            with m.fine():
                m.cylinder_up(u, 0.036, (base, base + 0.016), iron)
                m.cylinder_up(u, 0.029, (high - 0.03, high - 0.016), cap)
                m.cylinder_up(u, 0.033, (high - 0.016, high - 0.007), cap)
                m.cylinder_up(u, 0.036, (high - 0.007, high), cap)
            mouth = 0.028
        with m.fine():
            parts.roof_plate(
                m,
                (u - mouth * 0.7, u + mouth * 0.7),
                (-mouth * 0.7, mouth * 0.7),
                high + 0.0008,
                COAL,
            )

    def _fittings(self, m: Model) -> None:
        """What stands on the boiler: domes, or a long casing over the dome and sand box, the
        safety valves, the bell, the whistle, the air pump, and the smoke deflectors."""
        top, r, z = self.top, self.radius, self.middle
        radius, height = self.dome
        color = self.dome_color or self.body
        for u in self.domes:
            _dome(m, u, radius, top - 0.012, height, color, self.dome_drum)
        if self.dome_drum is not None and len(self.domes) > 1:
            knob = self.domes[0]
            with m.fine():
                m.cylinder_up(knob, 0.004, (top - 0.014 + height, top - 0.004 + height), color, 10)
                m.cap(knob, 0.007, (top - 0.004 + height, top + 0.006 + height), color)
        if self.casing is not None:
            u0, u1 = self.casing
            with m.coarse():
                m.box((u0, u1), (-0.03, 0.03), (top - 0.012, top + 0.03), self.body)
            with m.fine():
                m.box((u0, u1), (-0.03, 0.03), (top - 0.012, top + 0.022), self.body)
                m.vault((u0, u1), 0.03, (top + 0.022, top + 0.034), self.body)
        valve = self.cab_front + (self.belpaire * 0.5 if self.belpaire else 0.035)
        if self.valves is Valves.TRUMPET:
            m.cylinder_up(valve, 0.016, (top - 0.006, top + 0.036), BRASS)
            with m.fine():
                m.cylinder_up(valve, 0.026, (top - 0.008, top + 0.006), BRASS)
                m.cylinder_up(valve, 0.02, (top + 0.006, top + 0.014), BRASS)
                for v in (-0.007, 0.007):
                    start = len(m.faces)
                    m.cylinder_up(valve, 0.0045, (top + 0.036, top + 0.058), BRASS)
                    m.move(start, 0.0, v)
                m.box(
                    (valve - 0.003, valve + 0.003),
                    (-0.012, 0.012),
                    (top + 0.05, top + 0.054),
                    BRASS,
                )
        elif self.valves is Valves.BONNET:
            m.cylinder_up(valve, 0.02, (top - 0.006, top + 0.028), BRASS)
            with m.fine():
                m.cylinder_up(valve, 0.028, (top - 0.008, top + 0.004), BRASS)
                m.cap(valve, 0.02, (top + 0.028, top + 0.042), BRASS)
        elif self.valves is Valves.SALTER and self.domes:
            dome_top = top - 0.012 + height
            with m.fine():
                for k, v in enumerate((-0.01, 0.01)):
                    start = len(m.faces)
                    m.cylinder_up(
                        self.domes[0] + 0.004, 0.005, (dome_top - 0.004, dome_top + 0.03), BRASS
                    )
                    m.move(start, 0.0, v)
                    parts.bar(
                        m,
                        (self.domes[0] + 0.004, dome_top + 0.028),
                        (self.domes[0] - 0.05 - 0.01 * k, dome_top + 0.01),
                        0.004,
                        v,
                        BRASS,
                    )
        elif self.valves is Valves.DOME and self.domes:
            dome_top = top - 0.012 + height
            with m.fine():
                for v in (-0.01, 0.01):
                    start = len(m.faces)
                    m.cylinder_up(
                        self.domes[-1], 0.006, (dome_top - 0.004, dome_top + 0.022), BRASS
                    )
                    m.move(start, 0.0, v)
        else:
            m.cylinder_up(valve, 0.008, (top - 0.006, top + 0.022), BRASS)
            m.cylinder_up(valve + 0.022, 0.008, (top - 0.006, top + 0.022), BRASS)
        whistle = self.cab_front + 0.012
        with m.fine():
            m.cylinder_up(whistle, 0.004, (top - 0.004, top + 0.04), BRASS)
            m.cylinder_up(whistle, 0.008, (top + 0.034, top + 0.052), BRASS)
            m.cap(whistle, 0.008, (top + 0.052, top + 0.058), BRASS)
        if self.bell is not None:
            _bell(m, self.bell, top - 0.004)
        if self.pumps:
            _air_pump(m, self.front - 0.17, r + 0.03, self.deck)
        if self.deflectors is not None and self.wagner:
            self._wagner(m, self.deflectors)
        elif self.deflectors is not None:
            front = self.front
            low = self.deck - 0.02 if self.big_deflectors else self.deck + 0.004
            high = top - 0.004 if self.big_deflectors else z + r * 0.45
            length = 0.16 if self.big_deflectors else 0.12
            for v in ((r + 0.008, r + 0.014), (-r - 0.014, -r - 0.008)):
                m.box((front - length - 0.03, front - 0.03), v, (low, high), self.deflectors)
            if keeping_fine():
                with m.fine():
                    for v in (r + 0.0146, -r - 0.0146):
                        parts.plate(
                            m,
                            (front - length + 0.01, front - length + 0.04),
                            (high - 0.03, high - 0.018),
                            v,
                            SEAL,
                        )

    def _wagner(self, m: Model, color: RGB) -> None:
        """Big smoke deflectors as on German engines: plates standing on the running board's
        edges beside the smokebox, from the board to above the boiler, their top front corner
        cut back, with a hand hole near the front."""
        front, top = self.front, self.top
        u0, u1 = front - 0.19, front - 0.004
        low, high, cut = self.deck, top + 0.012, 0.05
        outline = [(u0, low), (u1, low), (u1, high - cut), (u1 - cut * 0.6, high), (u0, high)]
        for side in (1.0, -1.0):
            inner, outer = side * 0.086, side * 0.092
            m.faces.append(Face([(u, outer, z) for u, z in outline], color, (0.0, side, 0.0)))
            m.faces.append(
                Face([(u, inner, z) for u, z in reversed(outline)], color, (0.0, -side, 0.0))
            )
            for (ua, za), (ub, zb) in itertools.pairwise([*outline, outline[0]]):
                du, dz = ub - ua, zb - za
                length = math.hypot(du, dz) or 1.0
                normal = (dz / length, 0.0, -du / length)
                corners = [(ua, inner, za), (ub, inner, zb), (ub, outer, zb), (ua, outer, za)]
                m.faces.append(Face(corners, shade(color, 2.4), normal))
            if keeping_fine():
                with m.fine():
                    hole = (u1 - 0.07, u1 - 0.045)
                    parts.plate(
                        m, hole, (high - 0.05, high - 0.035), outer + side * parts.LAYER, SEAL
                    )

    def _front_end(self, m: Model) -> None:
        """The buffer beam with buffers and a coupling hook, or an American pilot, the smokebox
        door and the lamps of the engine's country."""
        h, front, z, r, top = self.half, self.front, self.middle, self.radius, self.top
        if self.cowcatcher is not None:
            m.box((front, h - 0.004), (-0.095, 0.095), (0.062, self.deck), self.beam)
            self._pilot(m, self.cowcatcher)
            parts.coupler(m, h - 0.004, 0.074)
        else:
            m.box((front, h), (-0.095, 0.095), (0.045, self.deck), self.beam)
            parts.buffers(m, h, 0.066, beam=None)
            if keeping_fine():
                with m.fine():
                    m.box((front, front + 0.012), (-0.06, 0.06), (0.02, 0.045), self.frames)
            if self.plough is not None:
                _plough(m, h, self.plough)
        self._smokebox_door(m)
        if self.lamps is Lamps.BRITISH:
            _head_lamp(m, h - 0.018, self.deck, 0.05)
            _head_lamp(m, h - 0.018, self.deck, -0.05)
        elif self.lamps is Lamps.CONTINENTAL:
            self._electric_lamp(m, h - 0.006, self.deck + 0.02, 0.07, 0.014)
            self._electric_lamp(m, h - 0.006, self.deck + 0.02, -0.07, 0.014)
            self._electric_lamp(m, front + 0.006, top - 0.006, 0.0, 0.016)
        elif self.lamps is Lamps.OIL:
            self._oil_headlight(m)
        else:
            self._electric_lamp(m, front + 0.01, z + r * 0.62, 0.0, 0.026)
            if keeping_fine():
                with m.fine():
                    for v in (0.045, -0.045):
                        m.box(
                            (front - 0.004, front + 0.012),
                            (v - 0.016, v + 0.016),
                            (z + r * 0.5, z + r * 0.75),
                            BLACK_IRON,
                        )
                        parts.front_plate(
                            m,
                            front + 0.0126,
                            (v - 0.012, v + 0.012),
                            (z + r * 0.54, z + r * 0.71),
                            (236, 236, 226),
                        )

    def _electric_lamp(self, m: Model, u: float, z: float, v: float, radius: float) -> None:
        """A round electric lamp facing ahead: a black housing and a bright glass."""
        start = len(m.faces)
        m.cylinder_along((u - radius * 1.2, u), radius, z, BLACK_IRON, BLACK_IRON)
        m.move(start, 0.0, v)
        with m.fine():
            parts.front_ring(m, u + 0.0008, z, radius * 0.78, parts.LAMP, v, 12)

    def _pilot(self, m: Model, color: RGB) -> None:
        """An American pilot hung under the buffer beam: slats, or a few broad boards, fanning in
        from the beam down to a narrow nose just over the rails, between solid sides."""
        if m.skipping:
            return
        a0, a1 = self.half - 0.004, self.half + 0.06
        top, foot, low = 0.07, 0.016, 0.008
        wide, narrow = 0.09, 0.024
        slope = math.hypot(a1 - a0, top - foot)
        normal = ((top - foot) / slope, 0.0, (a1 - a0) / slope)

        def strip(v0: float, v1: float, tint: RGB) -> Face:
            ends = narrow / wide
            corners = [(a0, v0, top), (a1, v0 * ends, foot), (a1, v1 * ends, foot), (a0, v1, top)]
            return Face(corners, tint, normal)

        with m.coarse():
            m.faces.append(strip(-wide, wide, color))
        if keeping_fine():
            count = 11 if self.slats else 3
            gap = 0.36 if self.slats else 0.12
            pitch = 2 * wide / (count - gap)
            with m.fine():
                for k in range(count):
                    v0 = -wide + k * pitch
                    m.faces.append(strip(v0, v0 + pitch * (1 - gap), color))
                    if k + 1 < count:
                        m.faces.append(strip(v0 + pitch * (1 - gap), v0 + pitch, shade(color, 0.4)))
        side = math.hypot(a1 - a0, wide - narrow)
        for out in (1.0, -1.0):
            corners = [
                (a0, out * wide, top),
                (a1, out * narrow, foot),
                (a1, out * narrow, low),
                (a0, out * wide, low),
            ]
            facing = ((wide - narrow) / side, out * (a1 - a0) / side, 0.0)
            m.faces.append(Face(corners, shade(color, 0.86), facing))
        nose = [(a1, -narrow, low), (a1, narrow, low), (a1, narrow, foot), (a1, -narrow, foot)]
        m.faces.append(Face(nose, shade(color, 0.7), (1.0, 0.0, 0.0)))

    def _oil_headlight(self, m: Model) -> None:
        """An American oil headlight: a big box on a platform bracketed over the smokebox front,
        a peaked roof with a little brass-capped vent on it, a silvered reflector in a brass rim
        filling most of its front, a panel on each side round a brass number plate, and brass
        flagstaffs at the platform's front corners."""
        front, top = self.front, self.top
        u0, u1 = front - 0.05, front + 0.012
        low, high = top + 0.016, top + 0.096
        half = 0.036
        color = self.headlight
        middle, lens = (u0 + u1) / 2, (low + high) / 2
        m.box((u0 + 0.008, u1 - 0.026), (-0.012, 0.012), (top - 0.01, low - 0.005), BLACK_IRON)
        m.box((u0 - 0.004, u1 + 0.008), (-half - 0.006, half + 0.006), (low - 0.005, low), FRAME)
        m.body((u0, u1), (-half, half), (low, high), color, 0.006)
        with m.coarse():
            m.box(
                (u0 - 0.003, u1 + 0.003), (-half - 0.003, half + 0.003), (high, high + 0.012), color
            )
            m.box((u1, u1 + 0.005), (-0.03, 0.03), (lens - 0.03, lens + 0.03), BRASS)
        with m.fine():
            m.roof(
                (u0 - 0.004, u1 + 0.004),
                (-half - 0.004, half + 0.004),
                (high, high + 0.018),
                color,
                color,
            )
            m.cylinder_up(middle, 0.006, (high + 0.012, high + 0.024), color, 12)
            m.cylinder_up(middle, 0.01, (high + 0.024, high + 0.027), BRASS, 12)
            m.cap(middle, 0.01, (high + 0.027, high + 0.033), BRASS)
            m.cylinder_along((u1, u1 + 0.005), 0.03, lens, BRASS, BRASS)
            parts.front_ring(m, u1 + 0.0058, lens, 0.026, LENS, 0.0, 24)
            parts.front_ring(m, u1 + 0.0064, lens, 0.015, shade(LENS, 0.86), 0.0, 16)
            parts.front_ring(m, u1 + 0.007, lens, 0.007, parts.LAMP, 0.0, 12)
            for v in (half + 0.004, -half - 0.004):
                start = len(m.faces)
                m.cylinder_up(u1 + 0.004, 0.0022, (low - 0.005, high + 0.02), BRASS, 8)
                m.cap(u1 + 0.004, 0.0036, (high + 0.02, high + 0.026), BRASS)
                m.move(start, 0.0, v)
            m.cylinder_across(
                u1 + 0.006, 0.0018, low + 0.006, (-half - 0.004, half + 0.004), BRASS, BRASS, 8
            )
            for v in (half + 0.0006, -half - 0.0006):
                out = 1.0 if v > 0 else -1.0
                parts.plate(m, (u0 + 0.006, u1 - 0.006), (low + 0.006, high - 0.006), v, BRASS)
                parts.plate(
                    m,
                    (u0 + 0.008, u1 - 0.008),
                    (low + 0.008, high - 0.008),
                    v + out * parts.LAYER,
                    shade(color, 1.4),
                )
                parts.ring(m, middle, lens, 0.012, v + out * 2 * parts.LAYER, BRASS, 16, 0.8)
                parts.ring(
                    m, middle, lens, 0.0095, v + out * 3 * parts.LAYER, shade(color, 0.8), 16, 0.8
                )

    def _smokebox_door(self, m: Model) -> None:
        """Up close the smokebox door: its rim and face, hinge straps, the dart in the middle and
        a handrail across above it."""
        if not keeping_fine():
            return
        front, z, r = self.front, self.middle, self.radius
        door = min(r * 0.7, 0.058)
        with m.fine():
            parts.front_ring(m, front + 0.0006, z, door, shade(self.smokebox, 1.3), 0.0, 20)
            parts.front_ring(m, front + 0.0012, z, door * 0.9, shade(self.smokebox, 1.08), 0.0, 20)
            for at in (z - door * 0.45, z + door * 0.45):
                parts.front_plate(
                    m,
                    front + 0.0018,
                    (-door, -door * 0.1),
                    (at - 0.003, at + 0.003),
                    shade(self.smokebox, 0.6),
                )
            if self.emblem is not None:
                _eagle(m, front + 0.0018, z, door * 1.3, self.emblem)
            elif self.door_plate is not None:
                parts.front_ring(m, front + 0.0018, z, door * 0.42, BRASS, 0.0, 18)
                parts.front_ring(m, front + 0.0024, z, door * 0.34, self.door_plate, 0.0, 18)
                parts.front_ring(m, front + 0.003, z, door * 0.12, BRASS, 0.0, 10)
            else:
                parts.front_plate(
                    m, front + 0.0018, (-0.014, 0.014), (z - 0.0022, z + 0.0022), STEEL
                )
                parts.front_plate(
                    m, front + 0.0018, (-0.0022, 0.0022), (z - 0.014, z + 0.014), STEEL
                )
            if self.lamps is Lamps.BRITISH:
                parts.front_plate(
                    m,
                    front + 0.0018,
                    (-door * 0.8, door * 0.8),
                    (z + door + 0.004, z + door + 0.008),
                    parts.BRIGHT,
                )

    def _tanks(self, m: Model) -> None:
        """Side tanks from the cab forward, lined out, with filler caps, and the coal bunker
        behind the cab heaped with coal."""
        h, z, top = self.half, self.middle, self.top
        cab_front = self.cab_front
        if self.tanks:
            tank_top = z + 0.03
            tank_front = cab_front + self.tanks
            m.body((cab_front, tank_front), (-0.092, 0.092), (self.deck, tank_top), self.body)
            if self.lining is not None:
                _lining(
                    m,
                    (cab_front + 0.012, tank_front - 0.012),
                    (self.deck + 0.012, tank_top - 0.016),
                    0.092,
                    self.lining,
                )
            with m.fine():
                for v in (0.07, -0.07):
                    start = len(m.faces)
                    m.cylinder_up(
                        tank_front - 0.022, 0.01, (tank_top - 0.004, tank_top + 0.008), self.frames
                    )
                    m.move(start, 0.0, v)
        if self.bunker:
            back = -h + 0.008
            bunker_top = top - 0.02
            m.body((back, self.cab_back + 0.004), (-0.09, 0.09), (self.deck, bunker_top), self.body)
            with m.coarse():
                m.box(
                    (back + 0.01, self.cab_back),
                    (-0.078, 0.078),
                    (bunker_top, bunker_top + 0.014),
                    COAL,
                )
            parts.lumps(
                m,
                (back + 0.012, self.cab_back - 0.004),
                (-0.074, 0.074),
                bunker_top - 0.004,
                COAL,
                0.016,
                0.01,
            )
            if self.lining is not None:
                _lining(
                    m,
                    (back + 0.01, self.cab_back - 0.006),
                    (self.deck + 0.012, bunker_top - 0.016),
                    0.09,
                    self.lining,
                )

    def _cab(self, m: Model) -> None:
        style = self.cab_style
        if style is CabStyle.WEATHERBOARD:
            self._weatherboard(m)
            return
        back, front, eave = self.cab_back, self.cab_front, self.eave
        color = self.cab_color or self.body
        wide = 0.094 if style in (CabStyle.WOODEN, CabStyle.STEEL) else 0.09
        m.body((back + 0.002, front), (-wide, wide), (self.deck, eave), color)
        if self.band is not None:
            _band(m, (back + 0.014, front - 0.012), wide + 0.0006, self.band)
        overhang = 0.026 if style in (CabStyle.WOODEN, CabStyle.STEEL) else 0.014
        with m.coarse():
            m.box(
                (back - overhang, front + 0.012),
                (-wide - 0.01, wide + 0.01),
                (eave, eave + 0.018),
                self.roof,
            )
        with m.fine():
            m.vault(
                (back - overhang, front + 0.012),
                wide + 0.01,
                (eave - 0.002, eave + 0.024),
                self.roof,
            )
            m.box((back, front), (-wide, wide), (eave - 0.004, eave + 0.002), shade(self.roof, 0.7))
        side = wide + 0.0006
        waist = self.deck + (eave - self.deck) * 0.42
        if style in (CabStyle.BRITISH, CabStyle.WINDOWED):
            opening = (back + 0.014, front - (0.046 if style is CabStyle.WINDOWED else 0.022))
            with m.coarse():
                m.panel(opening, (waist, eave - 0.014), side, SEAL)
            with m.fine():
                for v in (side, -side):
                    parts.plate(m, opening, (waist, eave - 0.014), v, SEAL)
            if style is CabStyle.WINDOWED:
                parts.window_frames(
                    m,
                    (front - 0.036, front - 0.01),
                    (waist + 0.016, eave - 0.022),
                    side,
                    self.trim,
                    WINDOW,
                )
            if self.lining is not None:
                _lining(
                    m,
                    (back + 0.008, front - 0.008),
                    (self.deck + 0.012, waist - 0.008),
                    side,
                    self.lining,
                )
            if keeping_fine():
                with m.fine():
                    for v in (side + 0.0008, -side - 0.0008):
                        for at in (opening[0] - 0.006, opening[1] + 0.006):
                            parts.plate(
                                m,
                                (at - 0.002, at + 0.002),
                                (waist - 0.04, eave - 0.02),
                                v,
                                parts.BRIGHT,
                            )
        elif style is CabStyle.WOODEN:
            count = 2 if front - back > 0.16 else 1
            width = (front - back - 0.03) / count
            for k in range(count):
                a = back + 0.018 + k * width
                with m.coarse():
                    m.panel((a, a + width - 0.012), (waist, eave - 0.02), side, WINDOW)
                parts.window_frames(
                    m,
                    (a, a + width - 0.012),
                    (waist, eave - 0.02),
                    side,
                    shade(color, 1.3),
                    WINDOW,
                    2,
                )
            if keeping_fine():
                with m.fine():
                    for v in (side + 0.0008, -side - 0.0008):
                        for k in range(1, 7):
                            at = back + (front - back) * k / 7
                            parts.plate(
                                m,
                                (at - 0.0012, at + 0.0012),
                                (self.deck + 0.01, waist - 0.008),
                                v,
                                shade(color, 0.72),
                            )
                        parts.plate(
                            m,
                            (back + 0.006, front - 0.006),
                            (waist - 0.008, waist - 0.003),
                            v,
                            shade(color, 1.3),
                        )
                    m.box(
                        (back + 0.03, front - 0.03),
                        (-0.035, 0.035),
                        (eave + 0.02, eave + 0.034),
                        self.roof,
                    )
        elif style is CabStyle.STEEL:
            window = (back + 0.02, front - 0.024)
            with m.coarse():
                m.panel(window, (waist + 0.008, eave - 0.022), side, WINDOW)
            parts.window_frames(
                m, window, (waist + 0.008, eave - 0.022), side, shade(color, 0.7), WINDOW, 2
            )
        else:
            door = (back + 0.012, back + 0.046)
            window = (back + 0.058, front - 0.016)
            with m.coarse():
                m.panel(door, (self.deck + 0.012, eave - 0.016), side, SEAL)
            with m.fine():
                for v in (side, -side):
                    parts.plate(m, door, (self.deck + 0.012, eave - 0.016), v, SEAL)
            if self.round_windows:
                if keeping_fine():
                    with m.fine():
                        middle = (window[0] + window[1]) / 2
                        for v in (side, -side):
                            parts.ring(m, middle, eave - 0.05, 0.026, v * 1.002, self.trim, 16)
                            parts.ring(m, middle, eave - 0.05, 0.021, v * 1.004, WINDOW, 16)
                with m.coarse():
                    m.panel(
                        (window[0] + 0.01, window[1] - 0.01),
                        (eave - 0.07, eave - 0.03),
                        side,
                        WINDOW,
                    )
            else:
                with m.coarse():
                    m.panel(window, (waist, eave - 0.02), side, WINDOW)
                parts.window_frames(
                    m, window, (waist, eave - 0.02), side, shade(color, 0.7), WINDOW, 2
                )
        self._cab_front(m, front, eave, color)
        if self.number is not None and style is CabStyle.CONTINENTAL:
            middle = (back + 0.058 + front - 0.016) / 2
            _letters(m, self.number, (middle, waist - 0.016), side + 0.0004, parts.BRIGHT, 0.0021)
        if keeping_fine():
            with m.fine():
                if self.plate is not None and style in (CabStyle.BRITISH, CabStyle.WINDOWED):
                    middle = (back + front) / 2
                    for v in (side + 0.0012, -side - 0.0012):
                        parts.plate(
                            m,
                            (middle - 0.024, middle + 0.024),
                            (self.deck + 0.03, self.deck + 0.052),
                            v,
                            self.plate,
                        )
                        parts.plate(
                            m,
                            (middle - 0.019, middle + 0.019),
                            (self.deck + 0.034, self.deck + 0.048),
                            v * 1.001,
                            shade(self.plate, 0.35),
                        )
                for v in ((wide, wide + 0.014), (-wide - 0.014, -wide)):
                    m.box((back + 0.006, back + 0.04), v, (0.036, 0.042), self.frames)
                    m.box((back + 0.006, back + 0.04), v, (0.058, 0.064), self.frames)

    def _cab_front(self, m: Model, front: float, eave: float, color: RGB) -> None:
        """The spectacles in the cab's front beside the boiler: round ones ringed in brass, or
        square windows."""
        if not keeping_fine():
            return
        with m.fine():
            for v in (-0.058, 0.058):
                if self.round_windows:
                    parts.front_ring(m, front + 0.0006, eave - 0.032, 0.019, self.trim, v, 14)
                    parts.front_ring(m, front + 0.0012, eave - 0.032, 0.0145, WINDOW, v, 14)
                else:
                    parts.front_plate(
                        m,
                        front + 0.0006,
                        (v - 0.024, v + 0.024),
                        (eave - 0.058, eave - 0.012),
                        shade(color, 0.7),
                    )
                    parts.front_plate(
                        m,
                        front + 0.0012,
                        (v - 0.02, v + 0.02),
                        (eave - 0.054, eave - 0.016),
                        WINDOW,
                    )

    def _weatherboard(self, m: Model) -> None:
        """A weatherboard at the front of an open footplate: a plate as high as a cab with two
        round spectacles, low side sheets and a rail round the footplate."""
        back, front, eave = self.cab_back, self.cab_front, self.eave - 0.012
        color = self.cab_color or self.body
        m.box((front - 0.01, front), (-0.088, 0.088), (self.deck, eave), color)
        with m.fine():
            m.cylinder_across(front - 0.005, 0.005, eave, (-0.088, 0.088), self.trim, self.trim)
        for v in ((0.082, 0.09), (-0.09, -0.082)):
            m.box((back + 0.006, front - 0.01), v, (self.deck, self.deck + 0.04), color)
        self._cab_front(m, front, eave + 0.004, color)
        if self.lining is not None:
            _lining(
                m,
                (back + 0.012, front - 0.016),
                (self.deck + 0.004, self.deck + 0.036),
                0.0906,
                self.lining,
            )
        if not keeping_fine():
            return
        rail = self.deck + 0.085
        with m.fine():
            for v in (0.086, -0.086):
                for u in (back + 0.01, (back + front) / 2):
                    m.box(
                        (u - 0.003, u + 0.003),
                        (v - 0.003, v + 0.003),
                        (self.deck + 0.04, rail),
                        self.trim,
                    )
                m.box(
                    (back + 0.006, front - 0.01),
                    (v - 0.003, v + 0.003),
                    (rail, rail + 0.005),
                    self.trim,
                )
            for v in ((0.09, 0.104), (-0.104, -0.09)):
                m.box((back + 0.006, back + 0.04), v, (0.036, 0.042), self.frames)
                m.box((back + 0.006, back + 0.04), v, (0.058, 0.064), self.frames)

    def _motion(self, m: Model) -> None:
        """Up close the rods: coupling rods joining every driving wheel of a group at its crank
        pins and, with outside cylinders, slide bars, a crosshead, the connecting rod to the
        middle wheel and the valve gear's expansion link and radius rod."""
        if not keeping_fine():
            return
        d = self.driver
        angle = math.radians(-35)
        pin = (d * 0.5 * math.cos(angle), d + d * 0.5 * math.sin(angle))
        z = self.cylinder_height
        with m.fine():
            for group in self.drivers:
                first, last = min(group), max(group)
                for v in (0.0935, -0.0935):
                    if len(group) > 1:
                        parts.bar(
                            m,
                            (first + pin[0], pin[1]),
                            (last + pin[0], pin[1]),
                            max(0.008, d * 0.16),
                            v,
                            ROD,
                        )
                    for u in group:
                        parts.ring(
                            m,
                            u + pin[0],
                            pin[1],
                            max(0.006, d * 0.13),
                            v * 1.012,
                            shade(ROD, 0.72),
                            10,
                        )
                if self.inside:
                    continue
                c = self.cylinder_middle(group)
                crank = sorted(group, reverse=True)[len(group) // 2]
                bars = c - 0.04, max(c - 0.04 - 0.085, crank + d + 0.012)
                head = bars[1] + 0.012
                for v in (0.103, -0.103):
                    out = 1.0 if v > 0 else -1.0
                    for at in (z + 0.009, z - 0.009):
                        parts.bar(m, (bars[0], at), (bars[1], at), 0.004, v, STEEL)
                    m.box(
                        (head - 0.014, head + 0.008),
                        tuple(sorted((v - out * 0.006, v + out * 0.004))),
                        (z - 0.012, z + 0.012),
                        shade(STEEL, 0.8),
                    )
                    parts.bar(
                        m,
                        (head, z),
                        (crank + pin[0], pin[1]),
                        max(0.009, d * 0.18),
                        v + out * 0.003,
                        ROD,
                    )
                    parts.ring(
                        m,
                        crank + pin[0],
                        pin[1],
                        max(0.006, d * 0.12),
                        v + out * 0.005,
                        shade(ROD, 0.6),
                        10,
                    )
                    link = crank + d + 0.005
                    if self.walschaerts and link < bars[1] - 0.005:
                        parts.bar(
                            m,
                            (link, z + 0.004),
                            (link + 0.004, z + 0.05),
                            0.012,
                            v - out * 0.002,
                            shade(FRAME, 1.5),
                        )
                        parts.bar(
                            m,
                            (link + 0.002, z + 0.03),
                            (c - 0.02, z + 0.036),
                            0.004,
                            v + out * 0.002,
                            STEEL,
                        )
                        parts.bar(
                            m,
                            (crank + pin[0], pin[1]),
                            (link, z + 0.004),
                            0.005,
                            v + out * 0.004,
                            STEEL,
                        )

    def _finest(self, m: Model) -> None:
        """What shows only at the closest zooms: brake blocks at the driving wheels, sand pipes
        down to the rails, steam pipes from the smokebox to the cylinders, a feed pipe and clack
        valves on the boiler, and grab irons by the cab."""
        r, z, d = self.radius, self.middle, self.driver
        front, cab_front = self.front, self.cab_front
        dark = shade(self.frames, 1.4)
        for group in self.drivers:
            for u in group:
                for v in (0.076, -0.076):
                    m.box(
                        (u - d - 0.01, u - d + 0.002),
                        (v - 0.008, v + 0.008),
                        (d * 0.6, d * 1.3),
                        dark,
                    )
            lead = max(group)
            for v in (0.09, -0.09):
                parts.bar(
                    m,
                    (lead + d * 0.8, self.deck - 0.012),
                    (lead + d + 0.004, 0.012),
                    0.004,
                    v,
                    dark,
                )
        if self.walschaerts:
            c = self.cylinder_middle(self.drivers[0])
            for side in (1.0, -1.0):
                parts.bar(
                    m,
                    (front - 0.06, z - r * 0.3),
                    (c + 0.01, self.deck),
                    0.014,
                    side * (r + 0.006),
                    self.smokebox,
                )
        for side in (1.0, -1.0):
            begin = len(m.faces)
            m.cylinder_along((cab_front + 0.02, front - 0.13), 0.004, z - r * 0.35, self.pipes)
            m.move(begin, 0.0, side * (r * 0.94 + 0.004))
            m.box(
                (front - 0.16, front - 0.142),
                tuple(sorted((side * r * 0.9, side * (r + 0.008)))),
                (z + r * 0.05, z + r * 0.3),
                BRASS,
            )
        high = self.eave - 0.02
        for v in (0.0916, -0.0916):
            parts.bar(
                m,
                (cab_front - 0.012, self.deck + 0.01),
                (cab_front - 0.012, high),
                0.004,
                v,
                parts.BRIGHT,
            )


@dataclass(frozen=True)
class Streamlined:
    """An LNER A4 Pacific of 1938, Mallard, as photographed at York: one smooth glossy shell from
    the back of the cab to the buffers, its top a single line. Over the wheels hang valances, big
    rounded panels bulging out past the casing, their foot straight over the driving wheels and
    sweeping down in an arc over the front bogie to round cheeks carrying the buffers. Above them
    the casing has upright sides and a round top; the cab at the back is square, its sides
    upright almost to its roof, and the casing flows into it in a raked front carrying the
    windscreens. Ahead of the chimney the top falls in a straight slant to the front, the nose
    narrowing to a ridge like a wedge. The nose ahead of an arc from just behind the chimney down
    to the valances is black, lined in red where it meets the blue; the double chimney is a black
    hump on it; crimson wheels and the rods show under the valances; big polished buffers stand
    on blue shanks."""

    half: float = 0.5
    body: RGB = GARTER_BLUE
    nose_color: RGB = GLOSS_BLACK
    wheel: RGB = A4_WHEEL
    drivers: tuple[float, ...] = (0.1, -0.035, -0.17)
    driver: float = 0.066
    leading: tuple[float, ...] = (0.37, 0.29)
    trailing: tuple[float, ...] = (-0.335,)
    cab: float = 0.16

    width = 0.094
    casing = 0.086
    bulge = 0.014
    foot = 0.136
    low = 0.04
    crease = 0.192
    side = 0.03
    cab_crease = 0.225
    crown = 0.262
    tip = 0.1
    rake = 0.035

    @property
    def nose(self) -> float:
        """Where the shell's top starts to fall to the front."""
        return self.half - 0.21

    @property
    def end(self) -> float:
        """Where the shell's front is."""
        return self.half + 0.008

    @property
    def cab_front(self) -> float:
        """Where the cab's raked front meets the boiler's casing."""
        return -self.half + self.cab

    @property
    def breaks(self) -> list[float]:
        """Where the shell's straight part is cut into lengths, short enough that what lies on
        each length is painted after it: the cab, its raked front and the casing over the
        driving wheels."""
        cab, over = self.cab_front, self.drivers[0] - 0.08
        return [cab - self.rake, cab, -0.2, over - 0.075, over + 0.075, self.nose]

    @property
    def chimney(self) -> tuple[float, float]:
        return self.nose + 0.025, self.crown + 0.032

    def model(self) -> Model:
        m = Model()
        h, d = self.half, self.driver
        frame = [-h + 0.012, *self.breaks, h - 0.02]
        for a, b in itertools.pairwise(frame):
            m.box((a, b), (-0.035, 0.035), (0.035, 0.08), FRAME)
        high = (0.08, self.foot - 0.002)
        m.box((-h + 0.012, -0.24), (-0.062, 0.062), high, FRAME)
        for a, b in itertools.pairwise(sorted(self.drivers)):
            middle = (a + b) / 2
            m.box((middle - 0.012, middle + 0.012), (-0.04, 0.04), (0.105, high[1]), FRAME)
        m.wheels(list(self.drivers), d, self.wheel, 0.075)
        m.wheels([*self.leading, *self.trailing], 0.032, self.wheel, 0.075)
        for u in self.drivers:
            parts.spoked_wheel(m, u, d, 0.075, self.wheel, spokes=14, weight=True)
        for u in (*self.leading, *self.trailing):
            parts.spoked_wheel(m, u, 0.032, 0.075, self.wheel, spokes=10)
        self._shell(m)
        self._windows(m)
        self._front(m)
        self._fine(m)
        return m

    def _foot(self, u: float) -> float:
        """How high the valances' foot is `u` along: straight over the driving wheels, then
        sweeping down in an arc over the front bogie."""
        start, stop = self.drivers[0] + self.driver + 0.004, 0.33
        share = min(1.0, max(0.0, (u - start) / (stop - start)))
        return self.foot - (self.foot - self.low) * share * share * (3.0 - 2.0 * share)

    def _round(self, u: float) -> float:
        """How much of its width the shell keeps `u` along: all of it but at the very front,
        where it rounds off in plan into the cheeks carrying the buffers."""
        span = 0.07
        share = (u - (self.end - span)) / span
        if share <= 0.0:
            return 1.0
        return 0.72 + 0.28 * math.sqrt(max(0.0, 1.0 - share * share))

    @staticmethod
    def _profile(
        wide: float,
        foot: float,
        crease: float,
        side: float,
        top: float,
        power: float,
        bulge: float,
    ) -> list[tuple[float, float]]:
        """A cross section of the shell: on each side a valance from `foot` up to `crease`
        bulging `bulge` out past `wide`, upright sides `side` high above it, and a top round to
        `top` in A4_ARC faces: an ellipse at `power` 2, squarer above it and pointed below."""
        near = [(wide + bulge * out, foot + (crease - foot) * up) for up, out in VALANCE]
        near.append((wide, crease + side))
        shoulder = crease + side
        for j in range(1, A4_ARC):
            angle = math.pi * j / A4_ARC
            c, s = math.cos(angle), math.sin(angle)
            v = wide * math.copysign(abs(c) ** (2 / power), c)
            near.append((v, shoulder + (top - shoulder) * s ** (2 / power)))
        far = [(-v, z) for v, z in reversed([*near[: FENDER + 1], (wide, shoulder)])]
        return [*near, *far]

    def _section(self, u: float) -> list[tuple[float, float]]:
        """The shell's cross section `u` along: the cab's square one, raked into the casing's
        at the cab's front, which ahead of the chimney falls in a slant to the front, its top
        narrowing to a ridge, its valances' foot sweeping down and its front rounding off."""
        foot = self._foot(u)
        low = foot + 0.004
        cab = self._profile(self.width, foot, low, self.cab_crease - low, self.crown, 4.0, 0.0)
        if u <= self.cab_front - self.rake:
            return cab
        casing = self._profile(
            self.casing, foot, self.crease, self.side, self.crown, 2.0, self.bulge
        )
        if u < self.cab_front:
            share = (u - (self.cab_front - self.rake)) / self.rake
            return [
                (a + (c - a) * share, b + (d - b) * share)
                for (a, b), (c, d) in zip(cab, casing, strict=True)
            ]
        if u <= self.nose:
            return casing
        t = min(1.0, (u - self.nose) / (self.end - self.nose))
        top = self.crown - (self.crown - self.tip) * _wedge(t)
        crease = min(self.crease, max(foot + 0.03, top - 0.05))
        side = min(self.side, (top - crease) * 0.35)
        scale = self._round(u)
        return self._profile(
            self.casing * scale, foot, crease, side, top, 2.0 - 0.5 * t, self.bulge * scale
        )

    def _sections(self) -> list[tuple[float, list[tuple[float, float]]]]:
        """The shell's cross sections from the back of the cab to the front."""
        steps = 24
        sweep = self.drivers[0] + self.driver
        places = [-self.half, *self.breaks]
        count = max(0, math.ceil((self.nose - 0.01 - sweep) / 0.02))
        places += [sweep + 0.02 * k for k in range(count)]
        places += [self.nose + (self.end - self.nose) * k / steps for k in range(1, steps + 1)]
        return [(at, self._section(at)) for at in sorted(places)]

    @staticmethod
    def _rise(index: int, count: int) -> float | None:
        """How far up the shell above the valances the `index`th of a cross section's `count`
        points is, from 0 at the creases to 1 at the top, or None on a valance."""
        crease = count - 1 - FENDER
        if not FENDER <= index <= crease:
            return None
        if index in (FENDER, crease):
            return 0.0
        if index in (FENDER + 1, crease - 1):
            return SIDE_RISE
        return SIDE_RISE + (1.0 - SIDE_RISE) * math.sin(math.pi * (index - FENDER - 1) / A4_ARC)

    def _edge(self, rise: float) -> float:
        """Where along the black nose begins `rise` of the way up from the crease to the top:
        just behind the chimney at the top and, lower down, further forward in a smooth arc to
        the crease."""
        return self.chimney[0] - 0.05 + 0.13 * (1.0 - rise) ** 1.5

    def _pieces(
        self, ua: float, ub: float, ring: int, count: int, line: float
    ) -> list[tuple[RGB, list[Callable[[tuple[float, float]], float]]]]:
        """How the `ring`th band of the shell's `count` points round between `ua` and `ub` is
        painted, as (colour, sides) pairs: each side a linear function of a point (along, round)
        in the band, not below 0 where the colour is. The valances are blue; above them the shell
        is black ahead of the nose's arc and blue behind it, lined `line` wide in red along the
        arc and along the crease under the black."""
        r0, r1 = self._rise(ring, count), self._rise(ring + 1, count)
        if r0 is None or r1 is None:
            return [(self.body, [])]
        e0, e1 = self._edge(r0), self._edge(r1)

        def ahead(by: float) -> Callable[[tuple[float, float]], float]:
            return lambda p: ua + (ub - ua) * p[0] - (e0 + (e1 - e0) * p[1]) - by

        def behind(by: float) -> Callable[[tuple[float, float]], float]:
            return lambda p: (e0 + (e1 - e0) * p[1]) + by - (ua + (ub - ua) * p[0])

        if not line:
            return [(self.nose_color, [ahead(0.0)]), (self.body, [behind(0.0)])]
        pieces = [(self.body, [behind(-line)]), (A4_RED, [ahead(-line), behind(line)])]
        black = [ahead(line)]
        if ring in (FENDER, count - 2 - FENDER):
            share = 0.14
            low = 0.0 if ring == FENDER else 1.0
            out = 1.0 if ring == FENDER else -1.0

            def strip(p: tuple[float, float]) -> float:
                return share - out * (p[1] - low)

            def rest(p: tuple[float, float]) -> float:
                return out * (p[1] - low) - share

            pieces.append((A4_RED, [ahead(line), strip]))
            black.append(rest)
        pieces.append((self.nose_color, black))
        return pieces

    def _shell(self, m: Model) -> None:
        """The shell, its faces cut along the arc where the blue sides meet the black nose and up
        close lined there in red, closed at both ends. A band painted alike far out and up close
        is one face for both."""
        if m.skipping:
            return
        lines = (0.0, 0.0035) if keeping_fine() else (0.0,)
        sections = self._sections()
        for (ua, pa), (ub, pb) in itertools.pairwise(sections):
            middle = sum(z for _, z in pa + pb) / len(pa + pb)
            for i in range(len(pa) - 1):
                quad = ((ua, *pa[i]), (ub, *pb[i]), (ub, *pb[i + 1]), (ua, *pa[i + 1]))
                normal = _outward(list(quad), ((ua + ub) / 2, 0.0, middle))
                far = self._pieces(ua, ub, i, len(pa), 0.0)
                if len(far) == 1 and not far[0][1]:
                    m.faces.append(Face(list(quad), far[0][0], normal))
                    continue
                for line in lines:
                    pieces = far if not line else self._pieces(ua, ub, i, len(pa), line)
                    for color, sides in pieces:
                        patch = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
                        for side in sides:
                            patch = _clip(patch, side)
                        if len(patch) >= 3:
                            corners = [_bilinear(quad, a, b) for a, b in patch]
                            m.faces.append(
                                Face(corners, color, normal, fine=bool(line), coarse=not line)
                            )
        first, profile = sections[0]
        m.faces.append(
            Face([(first, a, b) for a, b in reversed(profile)], self.body, (-1.0, 0.0, 0.0))
        )
        last, profile = sections[-1]
        m.faces.append(Face([(last, a, b) for a, b in profile], self.nose_color, (1.0, 0.0, 0.0)))

    def _pane(
        self,
        m: Model,
        sections: tuple[tuple[float, list[tuple[float, float]]], ...],
        ring: int,
        along: tuple[float, float],
        across: tuple[float, float],
        color: RGB,
    ) -> None:
        """A pane of `color` just proud of the shell's `ring`th band between two of its
        `sections`, over the share `along` of the way from one to the other and `across` of the
        way round the band."""
        (ua, pa), (ub, pb) = sections
        quad = ((ua, *pa[ring]), (ub, *pb[ring]), (ub, *pb[ring + 1]), (ua, *pa[ring + 1]))
        middle = sum(z for _, z in pa + pb) / len(pa + pb)
        normal = _outward(list(quad), ((ua + ub) / 2, 0.0, middle))
        lift = 0.0015
        (a0, a1), (b0, b1) = along, across
        corners = []
        for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
            x, y, z = _bilinear(quad, a, b)
            corners.append((x + normal[0] * lift, y + normal[1] * lift, z + normal[2] * lift))
        m.faces.append(Face(corners, color, normal))

    def _windows(self, m: Model) -> None:
        """Up close the windscreens on the cab's raked front either side of the top, and a window
        in each side of the cab in a frame, its front leaning back with the cab's."""
        if not keeping_fine():
            return
        sections = self._sections()
        raked = (sections[1], sections[2])
        mirror = len(sections[1][1]) - 2
        z0, z1 = self.cab_crease - 0.052, self.cab_crease - 0.008
        lean = self.rake * (z1 - z0) / (self.cab_crease - self.crease)
        fore = self.cab_front - self.rake - 0.006
        aft = fore - 0.06
        with m.fine():
            for k, (b0, b1) in ((1, (0.3, 1.0)), (2, (0.0, 1.0)), (3, (0.0, 0.7))):
                ring = FENDER + k
                self._pane(m, raked, ring, (0.14, 0.86), (b0, b1), WINDOW)
                self._pane(m, raked, mirror - ring, (0.14, 0.86), (1.0 - b1, 1.0 - b0), WINDOW)
            for side in (1.0, -1.0):
                for grow, color, lift in ((0.003, STEEL, 0.0), (0.0, WINDOW, parts.LAYER)):
                    v = side * (self.width + 0.0006 + lift)
                    corners = [
                        (aft - grow, z0 - grow),
                        (fore + grow, z0 - grow),
                        (fore - lean + grow, z1 + grow),
                        (aft - grow, z1 + grow),
                    ]
                    m.faces.append(Face([(u, v, z) for u, z in corners], color, (0.0, side, 0.0)))

    def _front(self, m: Model) -> None:
        """Big buffers with polished heads on blue shanks out of the cheeks, and up close a lamp
        over each buffer."""
        end = self.end
        for v in (0.052, -0.052):
            start = len(m.faces)
            m.cylinder_along((end - 0.006, end + 0.02), 0.0085, 0.056, self.body, self.body)
            with m.polished(0.5):
                m.cylinder_along((end + 0.02, end + 0.026), 0.019, 0.056, BUFFER_HEAD, BUFFER_HEAD)
            m.move(start, 0.0, v)
        for v in (0.05, -0.05):
            _head_lamp(m, end - 0.002, 0.075, v)

    def _fine(self, m: Model) -> None:
        """Up close the black hump of the double chimney with a brass whistle ahead of it, the
        safety valves by the cab and the rods."""
        if not keeping_fine():
            return
        d = self.driver
        u, high = self.chimney
        angle = math.radians(-35)
        pin = (d * 0.5 * math.cos(angle), d + d * 0.5 * math.sin(angle))
        with m.fine():
            m.vault((u - 0.045, u + 0.035), 0.036, (self.crown - 0.016, high), self.nose_color)
            for at in (u - 0.022, u + 0.008):
                _disc_up(m, at, 0.011, high + 0.0006, SOOT, 14)
            whistle = u + 0.062
            top = self._section(whistle)[FENDER + 1 + A4_ARC // 2][1]
            m.cylinder_up(whistle, 0.004, (top - 0.004, top + 0.024), BRASS, 10)
            m.cap(whistle, 0.0065, (top + 0.024, top + 0.031), BRASS)
            for v in (-0.01, 0.01):
                start = len(m.faces)
                valve = self.cab_front + 0.03
                m.cylinder_up(valve, 0.005, (self.crown - 0.006, self.crown + 0.012), BRASS)
                m.move(start, 0.0, v)
            first, last = min(self.drivers), max(self.drivers)
            crank = sorted(self.drivers, reverse=True)[1]
            for v in (0.0935, -0.0935):
                out = 1.0 if v > 0 else -1.0
                parts.bar(m, (first + pin[0], pin[1]), (last + pin[0], pin[1]), 0.01, v, ROD)
                for at in self.drivers:
                    parts.ring(m, at + pin[0], pin[1], 0.008, v * 1.012, shade(ROD, 0.7), 10)
                parts.bar(m, (0.2, 0.09), (crank + pin[0], pin[1]), 0.011, v + out * 0.004, ROD)


def _wedge(t: float) -> float:
    """How far down an A4's nose has fallen `t` of the way from where it starts to its front:
    curving over just ahead of the chimney, slanting down almost straight, then rounding into
    the chin."""
    return 1.0 - (1.0 - min(1.0, t) ** 1.6) ** (1 / 1.6)


def _outward(
    corners: list[tuple[float, float, float]], inside: tuple[float, float, float]
) -> tuple[float, float, float]:
    """The unit normal of a flat face with these corners, turned away from `inside`."""
    (ax, ay, az), (bx, by, bz) = corners[0], corners[1]
    (cx, cy, cz), (dx, dy, dz) = corners[2], corners[-1]
    p = (cx - ax, cy - ay, cz - az)
    q = (dx - bx, dy - by, dz - bz) if len(corners) > 3 else (bx - ax, by - ay, bz - az)
    n = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
    middle = [sum(c[k] for c in corners) / len(corners) - inside[k] for k in range(3)]
    sign = 1.0 if n[0] * middle[0] + n[1] * middle[1] + n[2] * middle[2] >= 0 else -1.0
    return (sign * n[0] / length, sign * n[1] / length, sign * n[2] / length)


def _clip(
    polygon: list[tuple[float, float]], inside: Callable[[tuple[float, float]], float]
) -> list[tuple[float, float]]:
    """The part of a convex `polygon` where `inside`, a linear function, is not below 0."""
    kept: list[tuple[float, float]] = []
    for k, p in enumerate(polygon):
        q = polygon[(k + 1) % len(polygon)]
        fp, fq = inside(p), inside(q)
        if fp >= 0:
            kept.append(p)
        if (fp >= 0) != (fq >= 0):
            share = fp / (fp - fq)
            kept.append((p[0] + (q[0] - p[0]) * share, p[1] + (q[1] - p[1]) * share))
    return kept


def _bilinear(
    quad: tuple[tuple[float, float, float], ...], a: float, b: float
) -> tuple[float, float, float]:
    """The point `a` of the way along a quad's first edge and `b` up its second, the quad's
    corners given round it from its first."""
    p00, p10, p11, p01 = quad
    return (
        p00[0] * (1 - a) * (1 - b) + p10[0] * a * (1 - b) + p11[0] * a * b + p01[0] * (1 - a) * b,
        p00[1] * (1 - a) * (1 - b) + p10[1] * a * (1 - b) + p11[1] * a * b + p01[1] * (1 - a) * b,
        p00[2] * (1 - a) * (1 - b) + p10[2] * a * (1 - b) + p11[2] * a * b + p01[2] * (1 - a) * b,
    )


def _taper(
    m: Model, u: tuple[float, float], radii: tuple[float, float], z: float, color: RGB
) -> None:
    """A boiler barrel tapering along the track from `radii[0]` at `u[0]` to `radii[1]` at
    `u[1]`, its middle `z` above the rails."""
    if m.skipping:
        return

    def build(sides: int) -> None:
        (u0, u1), (r0, r1) = u, radii
        rings = []
        for at, radius in ((u0, r0), (u1, r1)):
            points = [
                (
                    radius * math.cos(2 * math.pi * k / sides),
                    z + radius * math.sin(2 * math.pi * k / sides),
                )
                for k in range(sides + 1)
            ]
            rings.append((at, points))
        m.loft(rings, color)
        m.faces.append(
            Face([(u0, a, b) for a, b in reversed(rings[0][1])], color, (-1.0, 0.0, 0.0))
        )

    m.rounded(build)


def _lining(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    line: RGB,
    border: RGB = LINING_BLACK,
) -> None:
    """Lining round a panel on both sides, `v` out from the middle: a black border along its
    edges and a thin coloured line just inside it."""
    if not keeping_fine():
        return
    (u0, u1), (z0, z1) = u, z
    with m.fine():
        for side in (v, -v):
            out = 1.0 if side > 0 else -1.0
            for layer, inset, width, color in ((1, 0.0, 0.006, border), (2, 0.008, 0.005, line)):
                at = side + out * layer * parts.LAYER
                a0, a1, b0, b1 = u0 + inset, u1 - inset, z0 + inset, z1 - inset
                parts.plate(m, (a0, a1), (b0, b0 + width), at, color)
                parts.plate(m, (a0, a1), (b1 - width, b1), at, color)
                parts.plate(m, (a0, a0 + width), (b0, b1), at, color)
                parts.plate(m, (a1 - width, a1), (b0, b1), at, color)


def _ring_band(m: Model, u: float, radius: float, z: float, line: RGB) -> None:
    """A lined band round a boiler at `u`: a black band with a thin coloured line each side."""
    if not keeping_fine():
        return
    with m.fine():
        m.cylinder_along((u - 0.007, u + 0.007), radius + 0.0025, z, LINING_BLACK)
        for at in (u - 0.011, u + 0.011):
            m.cylinder_along((at - 0.0025, at + 0.0025), radius + 0.002, z, line)


@dataclass(frozen=True)
class SideTank:
    """A tank engine of the branch lines: coupled wheels at `wheels` under a running board with
    a coloured valance, inside cylinders, its water in side tanks along the boiler from the cab
    to the smokebox and its coal in a bunker behind the cab, a short chimney, a dome and brass
    safety valves; painted `body` and lined out in `lining` inside black borders, with buffer
    beams in `beam`. Sizes are model cells, like Steam's."""

    half: float
    body: RGB
    lining: RGB
    wheels: tuple[float, ...]
    wheel_radius: float = 0.045
    radius: float = 0.07
    beam: RGB = BEAM_RED
    smokebox: RGB = SMOKEBOX_BLACK
    roof: RGB | None = None
    chimney_top: float = 0.29
    tank_top: float = 0.192
    eave: float = 0.272
    bunker_top: float = 0.215

    deck = 0.088

    @property
    def front(self) -> float:
        """Where the smokebox's front is, ahead of which the buffer beam stands."""
        return self.half - 0.04

    @property
    def middle(self) -> float:
        """How high the middle of the boiler is."""
        return self.deck + self.radius

    @property
    def cab(self) -> tuple[float, float]:
        back = -self.half + 0.085
        return back, back + 0.11

    @property
    def chimney(self) -> tuple[float, float]:
        return self.front - 0.045, self.chimney_top

    def model(self) -> Model:
        m = Model()
        h, deck = self.half, self.deck
        front = self.front
        m.box((-h + 0.012, front), (-0.062, 0.062), (0.03, deck - 0.008), FRAME)
        m.wheels(list(self.wheels), self.wheel_radius, self.body, 0.075)
        m.box((-h + 0.012, front), (-0.095, 0.095), (deck - 0.008, deck), FRAME)
        for v in ((0.089, 0.095), (-0.095, -0.089)):
            m.box((-h + 0.012, front), v, (deck - 0.026, deck - 0.008), self.beam)
        m.box((front, h), (-0.095, 0.095), (0.04, deck), self.beam)
        m.box((-h, -h + 0.012), (-0.095, 0.095), (0.04, deck), self.beam)
        self._boiler(m)
        self._tanks(m)
        self._cab(m)
        self._fine(m)
        if keeping_fine():
            with m.finest():
                self._finest(m)
        return m

    def _boiler(self, m: Model) -> None:
        """The boiler between the tanks, the smokebox with its saddle and door, the chimney,
        dome, safety valves and whistle."""
        r, z, front = self.radius, self.middle, self.front
        top = z + r
        cab_front = self.cab[1]
        smoke_back = front - 0.09
        m.cylinder_along((cab_front - 0.01, smoke_back), r, z, self.body)
        m.cylinder_along((smoke_back, front - 0.006), r + 0.005, z, self.smokebox, self.smokebox)
        m.box((smoke_back + 0.006, front - 0.012), (-0.055, 0.055), (self.deck, z), self.smokebox)
        with m.fine():
            m.cylinder_along(
                (front - 0.008, front),
                r - 0.006,
                z,
                shade(self.smokebox, 1.15),
                shade(self.smokebox, 1.3),
            )
        u, high = self.chimney
        m.cylinder_up(u, 0.03, (top - 0.01, high - 0.018), BLACK_IRON)
        with m.coarse():
            m.box((u - 0.038, u + 0.038), (-0.038, 0.038), (high - 0.018, high), BLACK_IRON)
        with m.fine():
            m.cylinder_up(u, 0.042, (top - 0.014, top + 0.006), BLACK_IRON)
            m.cylinder_up(u, 0.036, (high - 0.018, high - 0.009), BLACK_IRON)
            m.cylinder_up(u, 0.04, (high - 0.009, high), BLACK_IRON)
        with m.fine():
            parts.roof_plate(m, (u - 0.026, u + 0.026), (-0.026, 0.026), high + 0.0006, COAL)
        _dome(m, (cab_front + smoke_back) / 2 + 0.01, 0.034, top - 0.01, 0.052, self.body)
        valve = cab_front + 0.03
        m.cylinder_up(valve, 0.014, (top - 0.006, top + 0.024), BRASS)
        with m.fine():
            m.cylinder_up(valve, 0.019, (top + 0.024, top + 0.032), BRASS)
            m.cylinder_up(cab_front + 0.008, 0.004, (top - 0.004, top + 0.04), BRASS)
            m.cylinder_up(cab_front + 0.008, 0.008, (top + 0.036, top + 0.052), BRASS)
        for u in (cab_front + 0.03, smoke_back - 0.02):
            _ring_band(m, u, r, z, self.lining)
        parts.handrail(m, (cab_front + 0.01, smoke_back + 0.03), z + r * 0.62, r + 0.008, STEEL, 4)

    def _tanks(self, m: Model) -> None:
        """The side tanks, lined out, with filler caps at their front ends."""
        cab_front, front, top = self.cab[1], self.front, self.tank_top
        tank_front = front - 0.13
        m.body((cab_front, tank_front), (-0.09, 0.09), (self.deck, top), self.body)
        _lining(
            m,
            (cab_front + 0.012, tank_front - 0.012),
            (self.deck + 0.012, top - 0.02),
            0.09,
            self.lining,
        )
        with m.fine():
            for v in (0.062, -0.062):
                begin = len(m.faces)
                m.cylinder_up(tank_front - 0.028, 0.012, (top - 0.004, top + 0.008), FRAME)
                m.move(begin, 0.0, v)

    def _cab(self, m: Model) -> None:
        """The bunker, heaped with coal, and the cab: lined sides with an opening above them, a
        rounded roof, round spectacles front and back, steps and handrails."""
        h, deck, eave = self.half, self.deck, self.eave
        back, front = self.cab
        bunker = (-h + 0.012, back)
        roof = self.roof or shade(self.body, 0.88)
        m.body(bunker, (-0.088, 0.088), (deck, self.bunker_top), self.body)
        with m.coarse():
            m.box(
                (bunker[0] + 0.01, back - 0.005),
                (-0.075, 0.075),
                (self.bunker_top, self.bunker_top + 0.012),
                COAL,
            )
        parts.lumps(
            m, (bunker[0] + 0.012, back - 0.006), (-0.07, 0.07), self.bunker_top - 0.004, COAL
        )
        _lining(
            m,
            (bunker[0] + 0.01, back - 0.008),
            (deck + 0.012, self.bunker_top - 0.02),
            0.088,
            self.lining,
        )
        m.body((back, front), (-0.09, 0.09), (deck, eave), self.body)
        with m.coarse():
            m.box((back - 0.012, front + 0.012), (-0.1, 0.1), (eave, eave + 0.018), roof)
        with m.fine():
            m.vault((back - 0.014, front + 0.014), 0.1, (eave - 0.002, eave + 0.022), roof)
        opening = (back + 0.018, front - 0.022)
        with m.coarse():
            m.panel(opening, (0.19, eave - 0.016), 0.0905, SEAL)
        with m.fine():
            for v in (0.0905, -0.0905):
                parts.plate(m, opening, (0.19, eave - 0.016), v, SEAL)
        _lining(m, (back + 0.008, front - 0.008), (deck + 0.012, 0.182), 0.0905, self.lining)
        if not keeping_fine():
            return
        with m.fine():
            for v in (-0.055, 0.055):
                parts.front_ring(m, front + 0.0006, eave - 0.03, 0.02, BRASS, v, 14)
                parts.front_ring(m, front + 0.0012, eave - 0.03, 0.015, WINDOW, v, 14)
                parts.front_ring(m, back - 0.0006, eave - 0.03, 0.02, BRASS, v, 14)
                parts.front_ring(m, back - 0.0012, eave - 0.03, 0.015, WINDOW, v, 14)
            for v in (0.0912, -0.0912):
                for at in (opening[0] - 0.006, opening[1] + 0.006):
                    parts.plate(m, (at - 0.002, at + 0.002), (0.13, eave - 0.02), v, parts.BRIGHT)
            for v in ((0.09, 0.104), (-0.104, -0.09)):
                m.box((back + 0.01, back + 0.045), v, (0.036, 0.042), FRAME)
                m.box((back + 0.01, back + 0.045), v, (0.058, 0.064), FRAME)

    def _fine(self, m: Model) -> None:
        """Spoked wheels with their coupling rods, buffers and a coupling hook at both ends and a
        lamp on the front."""
        r, h, front = self.wheel_radius, self.half, self.front
        for u in self.wheels:
            parts.spoked_wheel(m, u, r, 0.075, self.body, spokes=10, weight=True)
        pin = (r * 0.45, r * 0.72)
        with m.fine():
            for v in (0.0935, -0.0935):
                first, last = min(self.wheels), max(self.wheels)
                parts.bar(m, (first + pin[0], pin[1]), (last + pin[0], pin[1]), 0.009, v, ROD)
                for u in self.wheels:
                    parts.ring(m, u + pin[0], pin[1], 0.007, v * 1.012, shade(ROD, 0.7), 10)
        parts.buffers(m, h, 0.064, beam=None)
        parts.buffers(m, -h, 0.064, beam=None)
        if not keeping_fine():
            return
        lamp = -0.052
        with m.fine():
            m.box(
                (front + 0.004, front + 0.024),
                (lamp - 0.012, lamp + 0.012),
                (self.deck, self.deck + 0.028),
                LAMP_WHITE,
            )
            parts.front_ring(m, front + 0.0246, self.deck + 0.015, 0.008, parts.LAMP, lamp, 10)

    def _finest(self, m: Model) -> None:
        """What shows only at the closest zooms: brake blocks at the wheels, the smokebox door's
        hinges and dart, and grab irons up the buffer beams."""
        r, front, z = self.wheel_radius, self.front, self.middle
        dark = shade(FRAME, 1.4)
        for u in self.wheels:
            for v in (0.076, -0.076):
                m.box(
                    (u - r - 0.01, u - r + 0.002), (v - 0.008, v + 0.008), (r * 0.5, r * 1.4), dark
                )
        for at in (z - 0.024, z + 0.024):
            parts.front_plate(
                m, front + 0.0018, (-0.05, 0.0), (at - 0.004, at + 0.004), shade(self.smokebox, 0.6)
            )
        parts.front_plate(m, front + 0.0024, (-0.022, 0.022), (z - 0.003, z + 0.003), STEEL)
        parts.front_plate(m, front + 0.0024, (-0.003, 0.003), (z - 0.022, z + 0.022), STEEL)


PANNIER_GREEN: RGB = (60, 98, 56)
PANNIER_ROOF: RGB = (56, 58, 61)
PANNIER_GOLD: RGB = (244, 204, 92)
PANNIER_DECK: RGB = (62, 61, 62)
PANNIER_SHADE: RGB = (26, 27, 29)
ROUTE_BLUE: RGB = (58, 128, 204)
FOOTPLATE_WOOD: RGB = (124, 88, 54)
BUFFER_STEEL: RGB = (92, 94, 100)


def _arch(
    half: float, eave: float, crown: float, power: float = 2.0, steps: int = 12
) -> list[tuple[float, float]]:
    """The curve of a roof across the track as (v, z) points from its left eave, `half` out at
    height `eave`, over its crown to its right one: an ellipse, or with a higher `power` one with
    squarer shoulders."""
    points = []
    for k in range(steps + 1):
        angle = math.pi * k / steps
        out = math.copysign(abs(math.cos(angle)) ** (2 / power), math.cos(angle))
        points.append((half * out, eave + (crown - eave) * math.sin(angle) ** (2 / power)))
    return points


def _roof_sheet(
    m: Model,
    u: tuple[float, float],
    arch: list[tuple[float, float]],
    color: RGB,
    seams: tuple[float, ...] = (),
    cuts: tuple[float, ...] = (),
    thick: float = 0.005,
) -> None:
    """A thin curved roof over `u`, its cross-section `arch` (_arch), in short lengths, with a
    dark joint across it at each of `seams`, a rim round its ends and along its eaves and nothing
    under it, so the sheets closing a cab's ends keep their own colour right up to it. Its
    lengths also end at `cuts`, the edges of what stands on it, to be painted before that."""
    if m.skipping:
        return
    joints = {at - 0.001: at + 0.001 for at in seams}
    ends = sorted({*u, *joints, *joints.values(), *cuts})
    joint = shade(color, 0.62)
    _loft(
        m,
        [(at, arch) for at in ends],
        lambda span, part: joint if ends[span] in joints else color,
        0.05,
    )
    rim = shade(color, 0.8)
    for end, out in ((u[0], -1.0), (u[1], 1.0)):
        for (va, za), (vb, zb) in itertools.pairwise(arch):
            corners = [(end, va, za), (end, vb, zb), (end, vb, zb - thick), (end, va, za - thick)]
            m.faces.append(Face(corners, rim, (out, 0.0, 0.0)))
    for v, z in (arch[0], arch[-1]):
        corners = [(u[0], v, z - thick), (u[1], v, z - thick), (u[1], v, z), (u[0], v, z)]
        m.faces.append(Face(corners, rim, (0.0, 1.0 if v > 0 else -1.0, 0.0)))


def _end_letters(
    m: Model, text: str, at: tuple[float, float], u: float, color: RGB, dot: float
) -> None:
    """`text` painted in GLYPHS on an end of the model at `u`, facing out along the track, centred
    at `at` (v, z) right of the middle as it is read, each letter seven dots of `dot` tall."""
    if not keeping_fine():
        return
    out = 1.0 if u > 0 else -1.0
    middle, height = at
    columns = sum(len(GLYPHS[c][0]) for c in text) + len(text) - 1
    with m.fine():
        column = 0
        for c in text:
            for r, row in enumerate(GLYPHS[c]):
                high = height + dot * (3.5 - r)
                for k, mark in enumerate(row):
                    if mark != "X":
                        continue
                    a = middle + (column + k - columns / 2) * dot
                    ends = tuple(sorted((-out * a, -out * (a + dot))))
                    parts.front_plate(m, u, ends, (high - dot, high), color)
            column += len(GLYPHS[c][0]) + 1


def _housed_buffers(m: Model, face: float, z: float, size: float = 1.0) -> None:
    """Two long British buffers on a beam's `face`, their middles at height `z`: each a red
    housing on its flange, a steel shank and a big round head, `size` times as thick."""
    out = 1.0 if face > 0 else -1.0
    stages = (
        (0.0, 0.004, 0.0155, BEAM_RED),
        (0.004, 0.024, 0.0115, BEAM_RED),
        (0.024, 0.042, 0.007, STEEL),
        (0.042, 0.048, 0.0185, BUFFER_STEEL),
    )
    for v in (0.061, -0.061):
        start = len(m.faces)
        for near, far, radius, color in stages:
            span = tuple(sorted((face + out * near, face + out * far)))
            m.cylinder_along(span, radius * size, z, color, color, 18)
        m.move(start, 0.0, v)


@dataclass(frozen=True)
class Pannier:
    """A Great Western 5700 Class pannier tank of 1929, No. 5764: six coupled wheels driven from
    cylinders inside the frames, so nothing but the coupling rods shows outside them; its water
    in two flat tanks hung like panniers either side of the boiler, from the cab to the front of
    the smokebox and clear of the running plate, so the toolboxes, the splashers and the pipes
    show under them; a plain black chimney, a tall dome and the tapered brass bonnet over the
    safety valves in a row between the tank tops; a cab with round spectacles and wide doorways,
    and a bunker whose back flares out over the buffers. Middle chrome green with black frames,
    smokebox and tank fronts, red buffer beams with its number on them, GREAT WESTERN in gold along
    the tanks and a brass number plate on the cab."""

    half: float = 0.4
    number: str = "5764"

    beam = 0.37
    deck = 0.091
    wheels = (0.222, 0.03, -0.184)
    driver = 0.058
    middle = 0.178
    tanks = (-0.15, 0.3525)
    tank_half = 0.0935
    tank_low = 0.1295
    tank_high = 0.2325
    # The top inwards from each tank's shoulder, (v, z) with z above `tank_high`: the tank rising
    # a little, a groove, and the boiler's crown standing up between the two.
    crest = ((0.0405, 0.0046), (0.037, 0.0036), (0.032, 0.0068), (0.019, 0.0104), (0.007, 0.0118))
    smokebox = 0.272
    # How far forward the lettering along the tanks may reach: up to there each side is one face.
    lettered = 0.28
    cab = (-0.317, -0.15)
    cab_half = 0.095
    doorway = (-0.2835, -0.247)
    eave = 0.277
    crown = 0.301
    bunker_top = 0.2345
    dome = 0.068
    valves = -0.098

    @property
    def chimney(self) -> tuple[float, float]:
        return 0.294, 0.319

    def model(self) -> Model:
        m = Model()
        self._chassis(m)
        self._running_plate(m)
        self._tanks(m)
        self._smokebox(m)
        self._mountings(m)
        self._bunker(m)
        self._cab(m)
        for end in (1.0, -1.0):
            self._buffer_beam(m, end)
        self._rails(m)
        if keeping_fine():
            with m.finest():
                self._finest(m)
        return m

    def _chassis(self, m: Model) -> None:
        """The frames, the spoked wheels with their coupling rods, and the splashers over the
        wheels ahead of the cab, the front one with the maker's brass plate on it."""
        d = self.driver
        _boxes_along(m, (-0.35, 0.36), (-0.058, 0.058), (0.028, 0.08), PANNIER_SHADE, 0.06)
        m.wheels(list(self.wheels), d, BLACK_IRON, 0.075)
        for u in self.wheels:
            parts.spoked_wheel(m, u, d, 0.075, shade(BLACK_IRON, 1.35), spokes=16, weight=True)
        for u in self.wheels[:2]:
            _wheel_splasher(m, u, d, self.deck, (0.06, 0.0885), PANNIER_GREEN, None)
        if not keeping_fine():
            return
        pin = (d * 0.36, d * 1.17)
        with m.fine():
            for side in (1.0, -1.0):
                u, v = self.wheels[0], side * (0.0885 + parts.LAYER)
                plate = [(u - 0.014, 0.11), (u, 0.104), (u + 0.014, 0.11), (u, 0.116)]
                m.faces.append(Face([(a, v, z) for a, z in plate], BRASS, (0.0, side, 0.0)))
                rod = tuple(sorted((side * 0.0925, side * 0.0955)))
                for back, front in itertools.pairwise(sorted(self.wheels)):
                    span = (back + pin[0], front + pin[0])
                    m.box(span, rod, (pin[1] - 0.0045, pin[1] + 0.0045), ROD)
                    parts.plate(
                        m,
                        (span[0] + 0.014, span[1] - 0.014),
                        (pin[1] - 0.0018, pin[1] + 0.0018),
                        side * (0.0955 + parts.LAYER),
                        shade(ROD, 0.62),
                    )
                boss = tuple(sorted((side * 0.0925, side * 0.0975)))
                for u in self.wheels:
                    m.cylinder_across(u + pin[0], 0.0085, pin[1], boss, ROD, ROD, 14)
                    parts.ring(
                        m, u + pin[0], pin[1], 0.004, side * (0.0975 + parts.LAYER), STEEL, 10
                    )

    def _running_plate(self, m: Model) -> None:
        """The running plate, worn along its edges and in the shade of the tanks further in, with
        what stands on it under them: the firebox and the boiler's belly, a toolbox on each side
        and the injectors with their copper pipes by the cab; and the steps hung from it."""
        b, deck, inner, outer = self.beam - 0.012, self.deck, 0.07, 0.0965
        with m.polished(-1.0):
            for k in range(16):
                a, c = (b * (j / 8 - 1) for j in (k, k + 1))
                strips = [(-inner, inner, PANNIER_SHADE)]
                strips += [(side * inner, side * outer, PANNIER_DECK) for side in (1.0, -1.0)]
                for v0, v1, color in strips:
                    top = [(a, v0, deck), (c, v0, deck), (c, v1, deck), (a, v1, deck)]
                    m.faces.append(Face(top, color, (0.0, 0.0, 1.0)))
                for v in (outer, -outer):
                    low = deck - 0.014
                    edge = [(a, v, low), (c, v, low), (c, v, deck), (a, v, deck)]
                    m.faces.append(Face(edge, PANNIER_DECK, (0.0, 1.0 if v > 0 else -1.0, 0.0)))
        under = shade(PANNIER_SHADE, 1.3)
        m.box((self.cab[1], -0.035), (-0.045, 0.045), (deck, self.tank_low + 0.004), under)
        turns = [math.radians(-165 + 30 * k) for k in range(6)]
        belly = [(0.062 * math.cos(a), self.middle + 0.062 * math.sin(a)) for a in turns]
        _loft(m, [(self.cab[1], belly), (self.smokebox, belly)], lambda span, part: under, 0.06)
        for side in (1.0, -1.0):
            box = tuple(sorted((side * 0.064, side * 0.0935)))
            m.body((-0.01, 0.08), box, (deck, 0.1265), PANNIER_GREEN, round=0.005)
        if not keeping_fine():
            return
        dark = shade(PANNIER_GREEN, 0.55)
        with m.fine():
            for side in (1.0, -1.0):
                v = side * (0.0935 + parts.LAYER)
                parts.plate(m, (-0.008, 0.078), (0.1165, 0.118), v, dark)
                for u in (0.015, 0.055):
                    parts.plate(m, (u - 0.003, u + 0.003), (0.112, 0.119), v, STEEL)
                out = side * 0.086
                feed = [(-0.138, 0.133), (-0.138, 0.118), (-0.132, 0.109), (-0.112, 0.107)]
                parts.pipe(
                    m, [*((u, out, z) for u, z in feed), (-0.104, out, deck)], 0.0026, COPPER
                )
                valve = tuple(sorted((side * 0.08, side * 0.091)))
                m.box((-0.128, -0.114), valve, (0.1, 0.114), shade(BRASS, 0.75))
                parts.pipe(m, [(-0.07, out, 0.133), (-0.07, out, deck)], 0.003, BLACK_IRON)
                tread = tuple(sorted((side * 0.083, side * 0.1)))
                hung = tuple(sorted((side * 0.085, side * 0.096)))
                for u, half, steps in ((-0.262, 0.022, (0.03, 0.054)), (0.128, 0.012, (0.044,))):
                    for z in steps:
                        m.box((u - half, u + half), tread, (z, z + 0.004), BUFFER_STEEL)
                    for at in (u - half, u + half - 0.003):
                        m.box((at, at + 0.003), hung, (steps[0], deck - 0.012), FRAME)

    def _tank_section(self, inset: float = 0.0) -> list[tuple[float, float]]:
        """The cross-section of both tanks and the boiler's crown between them, `inset` in from
        their outside, as (v, z) points from the right tank's inner foot round its flat side and
        over the top to the left tank's: rounded edges and tops rising a little to the boiler."""
        r, w = 0.02, self.tank_half - inset
        low, high = self.tank_low + inset, self.tank_high - inset
        quarter = [math.pi / 2 * k / 4 for k in range(5)]
        foot = [(w - r + r * math.sin(a), low + r - r * math.cos(a)) for a in quarter]
        head = [(w - r + r * math.cos(a), high - r + r * math.sin(a)) for a in quarter]
        left = [(0.046, low), *foot, *head, *((v, high + z) for v, z in self.crest)]
        return [(-v, z) for v, z in left] + left[::-1]

    def _top_at(self, v: float) -> float:
        """How high the top of the tanks and the boiler is `v` out from the middle."""
        line = [(0.0, self.crest[-1][1]), *self.crest[::-1], (self.tank_half - 0.02, 0.0)]
        for (va, za), (vb, zb) in itertools.pairwise(line):
            if abs(v) <= vb:
                return self.tank_high + za + (zb - za) * (abs(v) - va) / (vb - va)
        return self.tank_high

    def _tanks(self, m: Model) -> None:
        """The two tanks and the boiler's crown in one shell: green, the crown black over the
        smokebox, each tank's front a black plate curved round the smokebox; GREAT WESTERN
        along their flat sides."""
        back, front = self.tanks
        rim = 0.004
        whole, shrunk = self._tank_section(), self._tank_section(rim)
        ends = [(front - rim, whole), (front, shrunk)]
        shoulder = 8
        for side in (slice(shoulder + 1), slice(-shoulder - 1, None)):
            flank = [(back, whole), (self.lettered, whole), *ends]
            _loft(m, [(u, points[side]) for u, points in flank], lambda *_: PANNIER_GREEN, 0.05)
        cuts = [back, self.smokebox]
        for u, radius in ((self.valves, 0.03), (self.dome, 0.045), (self.chimney[0], 0.043)):
            cuts += [u - radius, u + radius]
        flank = [(u, whole) for u in sorted(cuts)] + ends
        top = slice(shoulder, -shoulder)
        middle = len(whole[top]) // 2

        def paint(span: int, part: int) -> RGB:
            off = abs(part + 1 - middle)
            if off == 4:
                return shade(PANNIER_GREEN, 0.45)
            return SMOKEBOX_BLACK if off < 4 and flank[span][0] >= self.smokebox else PANNIER_GREEN

        _loft(m, [(u, points[top]) for u, points in flank], paint, 0.034)
        half = len(shrunk) // 2
        turns = [math.radians(-43 + 117 * k / 9) for k in range(10)]
        hollow = [(0.0655 * math.cos(a), self.middle + 0.0655 * math.sin(a)) for a in turns]
        for side in (1.0, -1.0):
            plate = [(side * v, z) for v, z in [*shrunk[half:], *hollow]]
            m.faces.append(
                Face([(front, v, z) for v, z in plate], shade(SMOKEBOX_BLACK, 0.9), (1.0, 0.0, 0.0))
            )
        _letters(
            m,
            "GREAT     WESTERN",
            (0.099, 0.1805),
            self.tank_half + 2 * parts.LAYER,
            PANNIER_GOLD,
            0.0041,
        )

    def _smokebox(self, m: Model) -> None:
        """The smokebox's front between the tanks on its saddle, and up close its door with the
        hinge straps and the two handles."""
        z, front = self.middle, self.tanks[1] + 0.01
        black = SMOKEBOX_BLACK
        with m.polished(-1.0):
            m.box((0.29, front - 0.002), (-0.048, 0.048), (self.deck, 0.135), black)
            foot = (self.deck, self.deck + 0.005)
            m.box((0.284, front + 0.003), (-0.058, 0.058), foot, black)
        rim = (self.tanks[1] - 0.002, front)
        m.cylinder_along(rim, 0.066, z, shade(black, 1.5), shade(black, 1.35), 32)
        if not keeping_fine():
            return
        with m.fine():
            parts.front_ring(m, front + 0.0006, z, 0.056, shade(black, 2.2), 0.0, 32)
            parts.front_ring(m, front + 0.0012, z, 0.0535, shade(black, 1.5), 0.0, 32)
            for at in (z - 0.024, z + 0.024):
                strap = (at - 0.0032, at + 0.0032)
                parts.front_plate(m, front + 0.0018, (-0.0525, -0.004), strap, shade(black, 2.3))
            parts.front_plate(
                m, front + 0.0018, (-0.06, -0.055), (z - 0.032, z + 0.032), shade(black, 2.3)
            )
            parts.front_ring(m, front + 0.0024, z, 0.0055, STEEL, 0.0, 12)
            for angle, layer in ((-95, 0.003), (-20, 0.0036)):
                way, across = math.radians(angle), math.radians(angle + 90)
                tip = (0.03 * math.cos(way), z + 0.03 * math.sin(way))
                off = (0.0019 * math.cos(across), 0.0019 * math.sin(across))
                bar = [(off[0], z + off[1]), (tip[0] + off[0], tip[1] + off[1])]
                bar += [(tip[0] - off[0], tip[1] - off[1]), (-off[0], z - off[1])]
                corners = [(front + layer, v, at) for v, at in bar]
                m.faces.append(Face(corners, parts.BRIGHT, (1.0, 0.0, 0.0)))

    def _seat(
        self, m: Model, u: float, radii: tuple[float, float], rise: float, color: RGB
    ) -> None:
        """The flared foot of what stands on the boiler at `u`, its lower edge `radii[0]` round
        lying on the tanks and the crown, `radii[1]` round where it meets its drum `rise` up."""
        low, high = radii
        level = self._top_at(0.0) + rise

        def build(sides: int) -> None:
            for k in range(sides):
                turns = [2 * math.pi * (k + j) / sides for j in (0, 1)]
                foot = [(low * math.cos(a), low * math.sin(a)) for a in turns]
                neck = [(high * math.cos(a), high * math.sin(a)) for a in turns]
                corners = [(u + x, y, self._top_at(y) + 0.0004) for x, y in foot]
                corners += [(u + x, y, level) for x, y in reversed(neck)]
                slant = math.hypot(rise, low - high)
                middle = sum(turns) / 2
                out, up = rise / slant, (low - high) / slant
                normal = (out * math.cos(middle), out * math.sin(middle), up)
                m.faces.append(Face(corners, color, normal))

        m.rounded(build)

    def _mountings(self, m: Model) -> None:
        """Along the top: the chimney, the dome, the safety valves in their brass bonnet, the
        casing between chimney and dome, and up close the tanks' fillers with their screw
        handles, the grab handles at their fronts, the steam pipes, the whistles and a lamp."""
        top = self._top_at(0.0)
        u, high = self.chimney
        iron, green, dark = BLACK_IRON, PANNIER_GREEN, shade(BLACK_IRON, 0.85)
        self._seat(m, u, (0.041, 0.0235), 0.011, iron)
        with m.coarse():
            m.cylinder_up(u, 0.0225, (top + 0.008, high - 0.01), iron)
            m.cylinder_up(u, 0.031, (high - 0.01, high), iron)
        with m.fine():
            _cone_up(m, u, (0.0215, 0.024), (top + 0.0105, high - 0.013), iron)
            _cone_up(m, u, (0.0245, 0.032), (high - 0.013, high - 0.006), iron)
            _cone_up(m, u, (0.032, 0.032), (high - 0.006, high), iron)
            _ring_up(m, u, (0.021, 0.032), high, shade(iron, 1.15))
            _disc_up(m, u, 0.021, high + 0.0006, SOOT)
        self._seat(m, self.dome, (0.043, 0.0375), 0.005, green)
        m.cylinder_up(self.dome, 0.037, (top + 0.005, top + 0.036), green)
        m.cap(self.dome, 0.037, (top + 0.036, top + 0.073), green)
        valve = self.valves
        self._seat(m, valve, (0.0285, 0.019), 0.008, BRASS)
        with m.coarse():
            m.cylinder_up(valve, 0.0165, (top + 0.006, top + 0.044), BRASS)
        with m.fine():
            m.cylinder_up(self.dome, 0.0032, (top + 0.071, top + 0.0775), iron, 10)
            _cone_up(m, valve, (0.019, 0.0145), (top + 0.008, top + 0.023), BRASS)
            _cone_up(m, valve, (0.0145, 0.0145), (top + 0.023, top + 0.037), BRASS)
            _cone_up(m, valve, (0.0145, 0.02), (top + 0.037, top + 0.044), BRASS)
            _ring_up(m, valve, (0.0125, 0.02), top + 0.044, shade(BRASS, 1.05))
            _disc_up(m, valve, 0.0125, top + 0.0446, SEAL)
            for v in (0.0055, -0.0055):
                start = len(m.faces)
                m.cylinder_up(valve, 0.0038, (top + 0.044, top + 0.0505), shade(BRASS, 0.9), 10)
                m.move(start, 0.0, v)
        m.body((0.142, 0.2), (-0.03, 0.03), (top - 0.004, top + 0.02), green, round=0.009)
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                out = side * 0.0575
                level = self._top_at(out)
                start = len(m.faces)
                m.cylinder_up(0.226, 0.016, (level - 0.002, level + 0.007), dark, 16)
                m.cylinder_up(0.226, 0.013, (level + 0.007, level + 0.0095), iron, 16)
                m.cylinder_up(0.226, 0.0022, (level + 0.0095, level + 0.02), STEEL, 8)
                m.move(start, 0.0, out)
                screw = level + 0.02
                parts.pipe(m, [(0.216, out, screw), (0.236, out, screw)], 0.0018, STEEL)
                bar = [(0.04, 0.0), (0.04, 0.009), (0.074, 0.009), (0.074, 0.0)]
                grab = [(0.338, side * v, self._top_at(v) + z) for v, z in bar]
                parts.pipe(m, grab, 0.0023, iron)
                run = [(0.02 * k - 0.15, 0.052) for k in range(5)]
                run += [
                    (-0.052, 0.049),
                    (-0.036, 0.043),
                    (-0.018, 0.04),
                    (0.0, 0.04),
                    (0.018, 0.038),
                ]
                steam = [(at, side * v, self._top_at(v) + 0.0085) for at, v in run]
                parts.pipe(m, steam, 0.0034, iron, 8)
                start = len(m.faces)
                m.cylinder_up(-0.137, 0.0028, (top - 0.002, top + 0.013), BRASS, 8)
                m.cylinder_up(-0.137, 0.0048, (top + 0.013, top + 0.026), BRASS, 10)
                m.move(start, 0.0, side * 0.012)
            lamp = self.tanks[1] - 0.006
            m.box((lamp, lamp + 0.015), (-0.01, 0.01), (top + 0.004, top + 0.028), LAMP_WHITE)
            m.box(
                (lamp + 0.004, lamp + 0.011),
                (-0.005, 0.005),
                (top + 0.028, top + 0.033),
                LAMP_WHITE,
            )
            parts.front_ring(m, lamp + 0.0156, top + 0.016, 0.0072, parts.LAMP, 0.0, 12)

    def _bunker(self, m: Model) -> None:
        """The bunker behind the cab: its sides running forward to the doorways, its back flaring
        out near the top over a sheet in its shade, heaped with coal inside its rim."""
        w, high, door, green = self.cab_half, self.bunker_top, self.doorway[0], PANNIER_GREEN
        foot, lip = -0.366, -0.396
        back = [
            (foot, self.deck),
            (foot, 0.17),
            (foot - 0.0025, 0.182),
            (foot - 0.0095, 0.193),
            (lip + 0.009, 0.2005),
            (lip, 0.2075),
            (lip, high - 0.014),
            (lip, high),
        ]
        shoulder = [(door - 0.017, high), (door - 0.006, high - 0.004), (door, high - 0.014)]
        for side in (1.0, -1.0):
            for outline in ([*back[:-1], shoulder[-1], (door, self.deck)], [*back[-2:], *shoulder]):
                sheet = [(u, side * w, z) for u, z in outline]
                m.faces.append(Face(sheet, green, (0.0, side, 0.0)))
        under = [(foot, -w, 0.165), (foot, w, 0.165), (foot, w, high), (foot, -w, high)]
        m.faces.append(Face(under, shade(green, 0.6), (-1.0, 0.0, 0.0)))
        for (ua, za), (ub, zb) in itertools.pairwise(back):
            length = math.hypot(ub - ua, zb - za)
            normal = (-(zb - za) / length, 0.0, (ub - ua) / length)
            strips = 8 if zb == high else 1
            for k in range(strips):
                a, b = (w * (2 * j / strips - 1) for j in (k, k + 1))
                corners = [(ua, a, za), (ub, a, zb), (ub, b, zb), (ua, b, za)]
                m.faces.append(Face(corners, green, normal))
        bed, level = (lip + 0.004, self.cab[0] + 0.012), high - 0.005
        with m.coarse():
            m.box(bed, (-w + 0.004, w - 0.004), (level - 0.001, level), COAL)
        for k in range(12):
            for j in range(6):
                a, b = (bed[0] + (bed[1] - bed[0]) * (j + i) / 6 for i in (0, 1))
                c, d = ((w - 0.004) * ((k + i) / 6 - 1) for i in (0, 1))
                parts.roof_plate(m, (a, b), (c, d), level, COAL)
        rim = shade(green, 1.1)
        m.box((lip, lip + 0.004), (-w, w), (high - 0.006, high), rim)
        for v in ((w - 0.004, w), (-w, -w + 0.004)):
            m.box((lip + 0.004, door - 0.018), v, (high - 0.006, high), rim)
        parts.lumps(m, (-0.39, -0.318), (-0.087, 0.087), level, COAL, 0.0135, 0.013)

    def _cab(self, m: Model) -> None:
        """The cab: side sheets open in a wide curved doorway between bright handrails, with the
        brass number plate under it, round brass-rimmed spectacles over the tanks and barred ones
        over the bunker, and a curved roof."""
        (back, front), w, green = self.cab, self.cab_half, PANNIER_GREEN
        door, post = self.doorway
        sheet = [
            (door, self.deck),
            (front, self.deck),
            (front, self.eave),
            (back, self.eave),
            (back, self.bunker_top),
            (door, self.bunker_top),
        ]
        turns = [math.radians(-88 + 148 * k / 10) for k in range(11)]
        opening = [
            (door, self.deck + 0.005),
            (post, self.deck + 0.005),
            *((post + 0.045 * math.cos(a), 0.2245 + 0.041 * math.sin(a)) for a in turns),
            (post + 0.02, self.eave - 0.0105),
            (back + 0.005, self.eave - 0.0105),
            (back + 0.005, self.bunker_top + 0.002),
            (door - 0.016, self.bunker_top + 0.002),
            (door - 0.004, self.bunker_top - 0.004),
            (door, self.bunker_top - 0.014),
        ]
        for side in (1.0, -1.0):
            out = (0.0, side, 0.0)
            m.faces.append(Face([(u, side * w, z) for u, z in sheet], green, out))
            at = side * (w + parts.LAYER)
            m.faces.append(Face([(u, at, z) for u, z in opening], SEAL, out))
        arch = _arch(w, self.eave, self.crown)
        for u, low, out in (
            (front, self.tank_high - 0.003, 1.0),
            (back, self.bunker_top - 0.002, -1.0),
        ):
            sheet = [*arch, (-w, low), (w, low)]
            m.faces.append(Face([(u, v, z) for v, z in sheet], green, (out, 0.0, 0.0)))
        sill = self.tank_low + 0.02
        low = [(-w, self.deck), (w, self.deck), (w, sill), (-w, sill)]
        m.faces.append(Face([(front, v, z) for v, z in low], shade(green, 0.6), (1.0, 0.0, 0.0)))
        roof = _arch(w + 0.004, self.eave + 0.002, self.crown + 0.004)
        _roof_sheet(m, (back - 0.007, front + 0.01), roof, PANNIER_ROOF, (-0.263, -0.2))
        if not keeping_fine():
            return
        with m.fine():
            for v in (0.064, -0.064):
                for u, out in ((front, 1.0), (back, -1.0)):
                    ring = u + out * parts.LAYER
                    z = 0.2565 if out > 0 else 0.2605
                    parts.front_ring(m, ring, z, 0.0175 if out > 0 else 0.015, BRASS, v, 18, out)
                    glass = ring + out * parts.LAYER
                    size = 0.0142 if out > 0 else 0.012
                    parts.front_ring(m, glass, z, size, WINDOW, v, 18, out)
                for k in range(3):
                    bar = v + (k - 1) * 0.0065
                    parts.front_plate(
                        m, back - 3 * parts.LAYER, (bar - 0.001, bar + 0.001), (0.25, 0.271), STEEL
                    )
            hatch = (self.bunker_top + 0.01, self.eave + 0.004)
            parts.front_plate(m, back - parts.LAYER, (-0.03, 0.03), hatch, shade(green, 0.7))
            for side in (1.0, -1.0):
                v = side * (w + 2 * parts.LAYER)
                parts.plate(m, (door, post), (self.deck + 0.005, 0.101), v, FOOTPLATE_WOOD)
                parts.ring(m, post + 0.028, 0.225, 0.0055, v, BRASS, 12)
                parts.ring(m, post + 0.028, 0.225, 0.0035, v * 1.0003, LAMP_WHITE, 10)
                parts.plate(m, (post + 0.012, post + 0.0145), (0.2, 0.25), v, COPPER)
                plate, z = (post + front) / 2 + 0.004, 0.143
                parts.plate(m, (plate - 0.029, plate + 0.029), (z - 0.0118, z + 0.0118), v, BRASS)
                field = (z - 0.0096, z + 0.0096)
                parts.plate(m, (plate - 0.0268, plate + 0.0268), field, v * 1.0003, SEAL)
                parts.ring(m, front - 0.026, 0.2575, 0.0048, v, ROUTE_BLUE, 12)
                for u, rail in ((door - 0.006, (0.12, 0.208)), (post + 0.006, (0.114, 0.178))):
                    parts.plate(m, (u - 0.0019, u + 0.0019), rail, v + side * 0.004, parts.BRIGHT)
        _letters(
            m,
            self.number,
            ((post + front) / 2 + 0.004, 0.143),
            w + 4 * parts.LAYER,
            PANNIER_GOLD,
            0.0021,
        )

    def _buffer_beam(self, m: Model, end: float) -> None:
        """A red buffer beam with the number on it, its buffers, the coupling hook with its links
        and the vacuum pipe standing over it."""
        face, z = end * self.beam, 0.068
        beam = tuple(sorted((face - end * 0.012, face)))
        with m.polished(-1.0):
            m.box(beam, (-0.097, 0.097), (0.048, self.deck), BEAM_RED)
        _housed_buffers(m, face, z)
        if not keeping_fine():
            return
        with m.fine():
            hook = tuple(sorted((face, face + end * 0.014)))
            m.box(hook, (-0.005, 0.005), (z - 0.006, z + 0.006), BLACK_IRON)
            link = [(0.013, z), (0.017, z - 0.014), (0.015, z - 0.03)]
            for v in (0.0035, -0.0035):
                parts.pipe(m, [(face + end * u, v, at) for u, at in link], 0.002, BLACK_IRON)
            hose = [
                (0.004, 0.05),
                (0.011, 0.058),
                (0.012, 0.098),
                (0.016, 0.107),
                (0.023, 0.108),
                (0.028, 0.1),
                (0.027, 0.084),
            ]
            bent = [(face + end * u, end * 0.021, at) for u, at in hose]
            parts.pipe(m, bent, 0.0038, BLACK_IRON, 8)
        _end_letters(
            m, self.number, (0.029, z + 0.004), face + end * parts.LAYER, PANNIER_GOLD, 0.0015
        )

    def _rails(self, m: Model) -> None:
        """The handrail along both tanks, bent round their fronts and up over the smokebox door,
        on knobbed stanchions, and a short grip low on each tank's side."""
        if not keeping_fine():
            return
        z, out, front = 0.2075, self.tank_half + 0.008, self.tanks[1] + 0.014
        reach = 0.073
        low = math.asin((z - self.middle) / reach)
        turns = [low + (math.pi - 2 * low) * k / 12 for k in range(13)]
        over = [(front, reach * math.cos(a), self.middle + reach * math.sin(a)) for a in turns]
        corner = [(front - 0.016, out, z), (front - 0.005, out - 0.003, z), (front, out - 0.014, z)]
        along = [(self.cab[1] - 0.02, out, z), (self.lettered, out, z), *corner]
        path = [*along, *over, *((u, -v, at) for u, v, at in reversed(along))]
        parts.pipe(m, path, 0.0023, STEEL, 8)
        with m.fine():
            for side in (1.0, -1.0):
                stem = tuple(sorted((side * self.tank_half, side * out)))
                for u in (-0.12, -0.005, 0.11, 0.225, 0.335):
                    m.cylinder_across(u, 0.0032, z, stem, STEEL, STEEL, 8)
                grip = [(0.12, self.tank_half), (0.12, out), (0.15, out), (0.15, self.tank_half)]
                parts.pipe(m, [(u, side * v, 0.16) for u, v in grip], 0.002, parts.BRIGHT)

    def _finest(self, m: Model) -> None:
        """What shows only at the closest zooms: the brake blocks and their pull rods, the sand
        pipes, the rivets of the cab and bunker, the steps on the smokebox and tank fronts and the
        lamp irons and fire iron hooks at the back."""
        d, w = self.driver, self.cab_half
        dark, seam = shade(FRAME, 1.5), shade(PANNIER_GREEN, 0.72)
        for side in (1.0, -1.0):
            block = tuple(sorted((side * 0.07, side * 0.084)))
            for u in self.wheels:
                m.box((u - d - 0.009, u - d + 0.002), block, (d * 0.6, d * 1.25), dark)
            parts.pipe(m, [(-0.26, side * 0.088, 0.016), (0.17, side * 0.088, 0.016)], 0.002, dark)
            ahead = self.wheels[0] + d
            sand = [(ahead + 0.022, 0.078), (ahead + 0.016, 0.04), (ahead + 0.004, 0.014)]
            parts.pipe(m, [(u, side * 0.086, z) for u, z in sand], 0.002, dark)
            for u in (-0.352, -0.3):
                for k in range(9):
                    z = 0.1 + 0.0125 * k
                    plate = (u - 0.0012, u + 0.0012)
                    parts.plate(m, plate, (z, z + 0.0024), side * (w + parts.LAYER), seam)
            ledge = tuple(sorted((side * 0.072, side * 0.09)))
            m.box((self.tanks[1], self.tanks[1] + 0.008), ledge, (0.156, 0.159), dark)
        for v in (0.05, -0.05):
            parts.front_plate(m, -0.4, (v - 0.017, v + 0.017), (0.2205, 0.224), STEEL)
            m.box((-0.371, -0.366), (v - 0.003, v + 0.003), (0.125, 0.142), dark)
        parts.front_plate(m, -0.37, (-0.07, 0.07), (0.1495, 0.1525), STEEL)


def _splasher(
    m: Model, u: float, radius: float, v: tuple[float, float], color: RGB, beading: RGB
) -> None:
    """A splasher over the top half of a wheel `radius` round at `u` between `v[0]` and `v[1]`
    out from the middle on both sides: a curved cover with flat ends, beaded round its outer
    edge."""
    if m.skipping:
        return
    steps = 10
    v0, v1 = v
    arc = [
        (
            u + radius * math.cos(math.pi * k / steps),
            radius * 0.8 + radius * math.sin(math.pi * k / steps),
        )
        for k in range(steps + 1)
    ]
    for side in (1.0, -1.0):
        inner, outer = side * v0, side * v1
        for (a, b), (c, d) in itertools.pairwise(arc):
            mid = ((a + c) / 2 - u, (b + d) / 2 - radius * 0.8)
            length = math.hypot(*mid) or 1.0
            corners = [(a, inner, b), (c, inner, d), (c, outer, d), (a, outer, b)]
            m.faces.append(Face(corners, color, (mid[0] / length, 0.0, mid[1] / length)))
        m.faces.append(Face([(a, outer, b) for a, b in arc], color, (0.0, side, 0.0)))
        m.faces.append(Face([(a, inner, b) for a, b in reversed(arc)], color, (0.0, -side, 0.0)))
        if not keeping_fine():
            continue
        with m.fine():
            at = outer + side * parts.LAYER
            for (a, b), (c, d) in itertools.pairwise(arc):
                ia = (u + (a - u) * 0.88, radius * 0.8 + (b - radius * 0.8) * 0.88)
                ic = (u + (c - u) * 0.88, radius * 0.8 + (d - radius * 0.8) * 0.88)
                corners = [(a, at, b), (c, at, d), (ic[0], at, ic[1]), (ia[0], at, ia[1])]
                m.faces.append(Face(corners, beading, (0.0, side, 0.0)))


@dataclass(frozen=True)
class PlanetType:
    """A Planet of 1830, the first engine with its cylinders inside the frames: a big pair of
    driving wheels just ahead of the firebox and a small leading pair under the smokebox, both
    inside deep outside frames of wood sandwiched between iron plates, with axle boxes and leaf
    springs on them; a wooden-lagged boiler bound in brass, a raised firebox with a brass dome,
    a tall chimney on the smokebox and an open footplate behind with a rail round it."""

    half: float = 0.34
    frame: RGB = FRAME
    wheel: RGB = PLANET_GREEN
    tyre: RGB = PLANET_TYRE
    lagging: RGB = PLANET_LAGGING
    driver: tuple[float, float] = (-0.11, 0.082)
    leading: tuple[float, float] = (0.2, 0.052)
    radius: float = 0.066
    middle: float = 0.168
    chimney_top: float = 0.46

    @property
    def chimney(self) -> tuple[float, float]:
        return self.half - 0.095, self.chimney_top

    def model(self) -> Model:
        m = Model()
        h, r, z = self.half, self.radius, self.middle
        top = z + r
        firebox = (-h + 0.09, -0.175)
        smokebox = (h - 0.14, h - 0.05)
        m.box((-h + 0.02, h - 0.03), (-0.05, 0.05), (0.05, 0.085), FRAME)
        for u, size in (self.driver, self.leading):
            m.wheels([u], size, self.wheel, 0.077)
        for v in ((0.096, 0.108), (-0.108, -0.096)):
            m.box((-h + 0.02, h - 0.03), v, (0.048, 0.094), self.frame)
        u, size = self.driver
        _wheel_splasher(m, u, size, 0.094, (0.06, 0.096), self.frame, BRASS, fender=True)
        m.box((h - 0.03, h), (-0.108, 0.108), (0.045, 0.095), self.frame)
        m.box((-h, -h + 0.02), (-0.108, 0.108), (0.045, 0.095), self.frame)
        m.box((-h + 0.02, firebox[0]), (-0.1, 0.1), (0.094, 0.104), WOOD)
        m.box((firebox[0], firebox[1]), (-0.055, 0.055), (0.07, z), BLACK_IRON)
        m.cylinder_along(firebox, r + 0.01, z + 0.012, BLACK_IRON, shade(BLACK_IRON, 1.2))
        barrel = (firebox[1], smokebox[0])
        with m.polished(0.2):
            m.cylinder_along(barrel, r, z, self.lagging, shade(self.lagging, 0.8))
            _planks(m, barrel, r, z, self.lagging, 13)
        step = (barrel[1] - barrel[0] - 0.024) / 3
        _bands(m, tuple(barrel[0] + 0.012 + step * k for k in range(4)), r, z, BRASS, 0.004)
        self._name_plate(m, (barrel[0] + barrel[1]) / 2)
        m.cylinder_along(smokebox, r + 0.006, z, BLACK_IRON, shade(BLACK_IRON, 1.15))
        m.box(smokebox, (-r - 0.006, r + 0.006), (0.094, z), BLACK_IRON)
        self._chimney(m, top)
        dome = (firebox[0] + firebox[1]) / 2
        _dome(m, dome, 0.04, top + 0.008, 0.08, BRASS)
        self._footplate(m, firebox[0])
        self._fine(m, firebox, smokebox)
        if keeping_fine():
            with m.finest():
                self._finest(m, firebox, smokebox)
        return m

    def _chimney(self, m: Model, top: float) -> None:
        """The tall chimney on the smokebox: a black stovepipe on a flange, flaring out into a
        bell-mouthed cap with a sooty mouth, and the slim brass column of the safety valve
        standing on the boiler behind it."""
        u, high = self.chimney
        cap = high - 0.026
        m.cylinder_up(u, 0.023, (top - 0.004, cap), BLACK_IRON)
        _cone_up(m, u, (0.023, 0.034), (cap, high - 0.006), BLACK_IRON)
        m.cylinder_up(u, 0.035, (high - 0.006, high), BLACK_IRON)
        with m.fine():
            m.cylinder_up(u, 0.034, (top - 0.006, top + 0.012), BLACK_IRON)
            m.cylinder_up(u, 0.026, (cap - 0.004, cap + 0.002), BLACK_IRON)
            _disc_up(m, u, 0.029, high + 0.0008, SOOT)
            column = u - 0.06
            m.cylinder_up(column, 0.014, (top - 0.006, top + 0.006), BRASS)
            m.cylinder_up(column, 0.0075, (top, top + 0.11), BRASS, 12)
            m.cylinder_up(column, 0.0105, (top + 0.108, top + 0.116), BRASS, 12)
            m.cap(column, 0.0105, (top + 0.116, top + 0.124), BRASS)

    def _name_plate(self, m: Model, middle: float) -> None:
        """A brass plate with the engine's name in black on each side of the boiler, on the
        board lagging its middle."""
        if not keeping_fine():
            return
        r, z = self.radius, self.middle
        with m.fine():
            for v in (r + 0.0035, -r - 0.0035):
                parts.plate(m, (middle - 0.05, middle + 0.05), (z - 0.0095, z + 0.0095), v, BRASS)
        _letters(m, "PLANET", (middle, z), r + 0.0035 + parts.LAYER, SOOT, 0.0024)

    def _footplate(self, m: Model, firebox: float) -> None:
        """The open footplate: a brass rail round it on posts, and on the firebox's back its
        door, the regulator and a water gauge."""
        if not keeping_fine():
            return
        back = -self.half + 0.02
        rail = 0.19
        with m.fine():
            for v in (0.096, -0.096):
                for u in (back + 0.006, (back + firebox) / 2):
                    start = len(m.faces)
                    m.cylinder_up(u, 0.0032, (0.104, rail + 0.003), BRASS, 8)
                    m.move(start, 0.0, v)
                start = len(m.faces)
                m.cylinder_along((back + 0.002, firebox), 0.0032, rail, BRASS, BRASS, 8)
                m.move(start, 0.0, v)
            m.cylinder_across(back + 0.006, 0.0032, rail, (-0.096, 0.096), BRASS, BRASS, 8)
            z = self.middle
            parts.front_plate(m, firebox - 0.0006, (-0.024, 0.024), (0.11, 0.15), COAL)
            parts.front_plate(m, firebox - 0.0012, (-0.02, 0.02), (0.114, 0.146), (120, 50, 26))
            m.box((firebox - 0.012, firebox), (-0.004, 0.004), (z + 0.01, z + 0.05), BRASS)
            m.box((firebox - 0.03, firebox - 0.008), (-0.004, 0.004), (z + 0.04, z + 0.048), BRASS)
            m.box((firebox - 0.006, firebox), (0.03, 0.036), (z - 0.01, z + 0.04), GLASS)

    def _fine(self, m: Model, firebox: tuple[float, float], smokebox: tuple[float, float]) -> None:
        """Spoked wheels, the frames' iron horn plates, axle boxes and leaf springs, brass Salter
        safety valves and a whistle on the firebox, a copper feed pipe along the boiler, the
        smokebox door, buffers with leather pads and a brass name plate on each frame."""
        h, r, z = self.half, self.radius, self.middle
        top = z + r
        for (u, size), spokes in ((self.driver, 16), (self.leading, 12)):
            parts.spoked_wheel(
                m, u, size, 0.077, self.wheel, spokes=spokes, weight=size > 0.06, tyre=self.tyre
            )
        with m.fine():
            for side in (0.108, -0.108):
                out = 1.0 if side > 0 else -1.0
                for u, size in (self.driver, self.leading):
                    m.box(
                        (u - 0.028, u + 0.028),
                        tuple(sorted((side, side + out * 0.004))),
                        (0.044, 0.098),
                        BLACK_IRON,
                    )
                    m.box(
                        (u - 0.016, u + 0.016),
                        tuple(sorted((side, side + out * 0.012))),
                        (size - 0.016, size + 0.016),
                        shade(BLACK_IRON, 1.3),
                    )
                    for k in range(4):
                        span = 0.05 - 0.01 * k
                        m.box(
                            (u - span, u + span),
                            (
                                side - out * 0.008 if out > 0 else side,
                                side if out > 0 else side + 0.008,
                            ),
                            (0.094 + 0.004 * k, 0.098 + 0.004 * k),
                            STEEL,
                        )
                parts.ring(m, 0.01, 0.071, 0.024, side + out * 0.0006, BRASS, 18, 0.5)
                parts.ring(m, 0.01, 0.071, 0.019, side + out * 0.0012, shade(BRASS, 0.7), 18, 0.5)
            for v in (-0.02, 0.02):
                begin = len(m.faces)
                m.cylinder_up(firebox[0] + 0.02, 0.006, (top + 0.012, top + 0.06), BRASS)
                m.move(begin, 0.0, v)
            m.box(
                (firebox[0] + 0.014, firebox[0] + 0.026),
                (-0.03, 0.03),
                (top + 0.058, top + 0.064),
                BRASS,
            )
            m.cylinder_up(firebox[1] - 0.01, 0.004, (top + 0.004, top + 0.04), BRASS)
            m.cylinder_up(firebox[1] - 0.01, 0.008, (top + 0.036, top + 0.05), BRASS)
            for side in (1.0, -1.0):
                begin = len(m.faces)
                m.cylinder_along((firebox[1], smokebox[0]), 0.004, z - r * 0.55, COPPER)
                m.move(begin, 0.0, side * (r * 0.84 + 0.004))
            front = smokebox[1]
            parts.front_plate(m, front + 0.0006, (-0.045, 0.045), (0.1, z - 0.01), SMOKEBOX)
            parts.front_plate(m, front + 0.0012, (-0.0015, 0.0015), (0.1, z - 0.01), FRAME)
            for at in (0.115, z - 0.025):
                parts.front_plate(
                    m,
                    front + 0.0012,
                    (-0.05, 0.05),
                    (at - 0.004, at + 0.004),
                    shade(BLACK_IRON, 1.6),
                )
            parts.front_ring(m, front + 0.0006, z + 0.02, 0.012, BRASS, 0.0, 10)
            for k in range(16):
                angle = 2 * math.pi * k / 16
                v, rise = 0.058 * math.cos(angle), 0.058 * math.sin(angle)
                if z + rise > 0.104:
                    parts.front_ring(
                        m, front + 0.0012, z + rise, 0.0026, shade(BLACK_IRON, 1.9), v, 6
                    )
        self._buffers(m)
        parts.buffers(m, -h, 0.07, beam=None, width=0.1, heads=LEATHER)

    def _buffers(self, m: Model) -> None:
        """Big buffers stuffed with horsehair in red leather on the front beam, bound in dark
        bands, and the coupling chain hanging between them."""
        if not keeping_fine():
            return
        h = self.half
        with m.fine():
            for v in (0.062, -0.062):
                start = len(m.faces)
                m.cylinder_along(
                    (h, h + 0.036), 0.019, 0.07, PLANET_BUFFER, shade(PLANET_BUFFER, 1.1), 16
                )
                m.cylinder_along((h, h + 0.006), 0.022, 0.07, FRAME, FRAME, 16)
                for at in (h + 0.014, h + 0.026):
                    m.cylinder_along((at, at + 0.003), 0.0198, 0.07, shade(PLANET_BUFFER, 0.6))
                m.move(start, 0.0, v)
            m.box((h, h + 0.012), (-0.006, 0.006), (0.064, 0.076), parts.IRON)
            for k in range(4):
                low = 0.064 - 0.012 * (k + 1)
                wide = (-0.0035, 0.0035) if k % 2 else (-0.0015, 0.0015)
                m.box((h + 0.008, h + 0.016), wide, (low, low + 0.013), parts.IRON)

    def _finest(
        self, m: Model, firebox: tuple[float, float], smokebox: tuple[float, float]
    ) -> None:
        """What shows only at the closest zooms: the bolts along the frames, spring hangers,
        the levers of the safety valves and a brake block at the driving wheels."""
        h = self.half
        for side in (0.1086, -0.1086):
            for k in range(14):
                at = -h + 0.04 + (2 * h - 0.09) * k / 13
                for low in (0.054, 0.088):
                    parts.plate(
                        m,
                        (at - 0.003, at + 0.003),
                        (low - 0.003, low + 0.003),
                        side,
                        shade(BLACK_IRON, 1.8),
                    )
        u, size = self.driver
        for v in (0.077, -0.077):
            m.box(
                (u - size - 0.012, u - size),
                (v - 0.008, v + 0.008),
                (size * 0.4, size * 1.2),
                shade(FRAME, 1.4),
            )
        top = self.middle + self.radius
        for v in (-0.02, 0.02):
            parts.bar(
                m, (firebox[0] + 0.02, top + 0.06), (firebox[0] - 0.03, top + 0.04), 0.004, v, BRASS
            )


@dataclass(frozen=True)
class Tender:
    """A tender behind a steam engine on wheels at `wheels`: its sides `top` high, lined in
    `trim` or up close lined out in `lining`, heaped with its load, or for the first engines a
    low open wagon with a water barrel on it, or for a streamlined engine cased to match it. A
    British tender of the 1800s rides on outside frames with springs over the axle boxes, an
    American one on two trucks."""

    half: float
    body: RGB
    wheels: tuple[float, ...]
    top: float = 0.22
    trim: RGB | None = BRASS
    trim_z: tuple[float, float] | None = None
    load: RGB = COAL
    barrel: RGB | None = None
    shroud: bool = False
    width: float = 0.085
    wheel: RGB = FRAME
    tyre: RGB = parts.TYRE
    tank: RGB | None = None
    slats: bool = False
    lining: RGB | None = None
    frames: RGB = FRAME
    outside: bool = False
    trucks: bool = False
    truck_frames: RGB | None = None
    lettering: str | None = None
    lettering_color: RGB = BRASS
    lettering_outline: RGB | None = None
    lattice: RGB | None = None
    rail: RGB | None = None
    oil: bool = False
    band: Band | None = None

    def model(self) -> Model:
        m = Model()
        h, w, top = self.half, self.width, self.top
        m.box((-h, h), (-0.07, 0.07), (0.035, 0.06), self.frames)
        m.wheels(list(self.wheels), 0.035, self.wheel, 0.075)
        if self.outside:
            for v in ((0.088, 0.095), (-0.095, -0.088)):
                m.box((-h + 0.008, h - 0.008), v, (0.046, 0.068), self.frames)
        if self.slats:
            self._slatted(m)
        else:
            m.body((-h, h), (-w, w), (0.06, top), self.body, longest=0.05)
        if self.shroud:
            with m.coarse():
                m.box((-h + 0.01, h - 0.01), (-w + 0.01, w - 0.01), (top, top + 0.02), self.body)
            with m.fine():
                m.vault((-h + 0.004, h - 0.004), w, (top - 0.004, top + 0.024), self.body)
        elif self.trim is not None:
            low, high = self.trim_z or (top - 0.035, top - 0.022)
            m.panel((-h + 0.02, h - 0.02), (low, high), w + 0.0005, self.trim)
        if self.shroud:
            pass
        elif self.tank is not None:
            m.box((-h + 0.02, 0.06), (-w + 0.01, w - 0.01), (top, top + 0.09), self.tank)
            m.box((0.08, h - 0.02), (-w + 0.015, w - 0.015), (top, top + 0.03), self.load)
        elif self.barrel is not None:
            m.cylinder_along(
                (-h + 0.02, 0.05), 0.048, top + 0.048, self.barrel, shade(self.barrel, 0.75)
            )
            if not self.slats:
                m.box((0.07, h - 0.02), (-w + 0.015, w - 0.015), (top, top + 0.035), self.load)
        elif self.load == LOG:
            _cordwood(m, (-h + 0.03, h - 0.02), top, w - 0.006)
        elif self.oil:
            m.box(
                (-h + 0.008, h - 0.008),
                (-w + 0.004, w - 0.004),
                (top - 0.004, top + 0.008),
                self.body,
            )
        else:
            _coal_heap(m, (-h + 0.075, h - 0.02), w - 0.012, top, self.load)
        self._fine(m)
        if keeping_fine() and not self.shroud:
            with m.finest():
                self._finest(m)
        return m

    def _finest(self, m: Model) -> None:
        """What shows only at the closest zooms: grab irons at the front corners, a handbrake
        column and a tool box up front, and the brake blocks at the wheels."""
        h, w, top = self.half, self.width, self.top
        for v in (w + 0.0012, -w - 0.0012):
            parts.bar(m, (h - 0.012, 0.08), (h - 0.012, top - 0.01), 0.004, v, parts.BRIGHT)
        if self.barrel is None and self.tank is None and not self.slats:
            m.cylinder_up(h - 0.025, 0.006, (top - 0.03, top + 0.03), BLACK_IRON)
            m.cylinder_up(h - 0.025, 0.012, (top + 0.03, top + 0.034), BLACK_IRON)
            m.box(
                (h - 0.05, h - 0.03),
                (-w + 0.01, -w + 0.05),
                (top, top + 0.016),
                shade(self.body, 0.8),
            )
        for u in self.wheels:
            for v in (0.076, -0.076):
                m.box(
                    (u - 0.044, u - 0.034), (v - 0.007, v + 0.007), (0.02, 0.05), shade(FRAME, 1.4)
                )

    def _slatted(self, m: Model) -> None:
        """An open wagon of the first years: a flat bed with low sides of posts and rails, a
        solid box far out."""
        h, w, top = self.half, self.width, self.top
        with m.coarse():
            m.box((-h, h), (-w, w), (0.06, top), self.body)
        with m.fine():
            m.box((-h, h), (-w, w), (0.06, 0.08), self.body)
            m.box((-h + 0.01, h - 0.01), (-w + 0.01, w - 0.01), (0.08, top - 0.014), FRAME)
            for v in (w - 0.008, -w):
                m.box((-h, h), (v, v + 0.008), (top - 0.012, top), self.body)
                m.box((-h, h), (v, v + 0.008), (0.08, 0.088), self.body)
                posts = round(2 * h / 0.06)
                for k in range(posts + 1):
                    u = -h + 0.006 + (2 * h - 0.012) * k / posts
                    m.box((u - 0.006, u + 0.006), (v, v + 0.008), (0.08, top), self.body)
            for u in (h - 0.008, -h):
                m.box((u, u + 0.008), (-w, w), (top - 0.012, top), self.body)
                m.box((u, u + 0.008), (-w, w), (0.08, 0.088), self.body)

    def _lattice(self, m: Model, color: RGB) -> None:
        """Up close, the sides of an early tender lined out in panels, each crossed corner to
        corner by two lines like a lattice."""
        if not keeping_fine():
            return
        h, w, top = self.half, self.width, self.top
        low, high = 0.07, top - 0.012
        count = 3
        span = (2 * h - 0.03) / count
        with m.fine():
            for k in range(count):
                a = -h + 0.015 + span * k
                b = a + span
                _lining(m, (a + 0.004, b - 0.004), (low, high), w + 0.0006, color)
                for side in (w + 0.0014, -w - 0.0014):
                    inner = (a + 0.008, b - 0.008)
                    parts.bar(
                        m, (inner[0], low + 0.004), (inner[1], high - 0.004), 0.0028, side, color
                    )
                    parts.bar(
                        m, (inner[0], high - 0.004), (inner[1], low + 0.004), 0.0028, side, color
                    )

    def _rail(self, m: Model, color: RGB) -> None:
        """Up close, a rail of thin bars along the front of the tender's top, round the coal."""
        if not keeping_fine():
            return
        h, w, top = self.half, self.width, self.top
        u, high = h - 0.01, top + 0.04
        with m.fine():
            for k in range(9):
                v = -w + 0.008 + (2 * w - 0.016) * k / 8
                start = len(m.faces)
                m.cylinder_up(u, 0.0022, (top, high), color, 8)
                m.move(start, 0.0, v)
            m.cylinder_across(u, 0.0028, high, (-w + 0.004, w - 0.004), color, color, 8)

    def _running_gear(self, m: Model) -> None:
        """Up close the wheels' spoked faces, and outside frames with axle boxes and springs,
        or truck frames round each pair of wheels, or plain axle boxes."""
        for u in self.wheels:
            parts.spoked_wheel(m, u, 0.035, 0.075, self.wheel, spokes=8, tyre=self.tyre)
        if self.trucks:
            pairs = sorted(self.wheels, reverse=True)
            for a, b in zip(pairs[::2], pairs[1::2], strict=False):
                parts.bogie_frame(
                    m,
                    (a + b) / 2,
                    (a - b) / 2 + 0.03,
                    0.038,
                    0.09,
                    self.truck_frames or self.frames,
                )
            return
        if not self.outside:
            for u in self.wheels:
                parts.axle_box(m, u, 0.035, 0.088)
            return
        if not keeping_fine():
            return
        spring = shade(self.frames, 1.6)
        with m.fine():
            for side in (0.0952, -0.0952):
                out = 1.0 if side > 0 else -1.0
                for u in self.wheels:
                    m.box(
                        (u - 0.014, u + 0.014),
                        tuple(sorted((side, side + out * 0.008))),
                        (0.024, 0.05),
                        shade(self.frames, 1.25),
                    )
                    parts.plate(
                        m, (u - 0.04, u + 0.04), (0.052, 0.058), side + out * 0.0086, spring
                    )
                    parts.plate(
                        m, (u - 0.03, u + 0.03), (0.058, 0.062), side + out * 0.0086, spring
                    )
                    parts.plate(
                        m,
                        (u - 0.004, u + 0.004),
                        (0.048, 0.064),
                        side + out * 0.0092,
                        shade(spring, 0.7),
                    )

    def _fine(self, m: Model) -> None:
        """Lining or rivets, steps, the load's lumps, a water hatch, and buffers, a lamp and a
        ladder at the back."""
        h, w, top = self.half, self.width, self.top
        self._running_gear(m)
        if self.lining is not None:
            _lining(m, (-h + 0.014, h - 0.014), (0.072, top - 0.014), w + 0.0006, self.lining)
        if self.lettering is not None:
            columns = sum(len(GLYPHS[c][0]) for c in self.lettering) + len(self.lettering) - 1
            dot = min(0.0068, (2 * h - 0.07) / columns)
            middle = (0.0, (0.072 + top - 0.014) / 2)
            _letters(
                m,
                self.lettering,
                middle,
                w + 0.0012,
                self.lettering_color,
                dot,
                self.lettering_outline,
            )
        if self.band is not None:
            _band(m, (-h + 0.01, h - 0.01), w + 0.0006, self.band)
        if self.lattice is not None:
            self._lattice(m, self.lattice)
        if self.rail is not None:
            self._rail(m, self.rail)
        else:
            parts.rivets(m, (-h, h), top - 0.008, w + 0.0006, shade(self.body, 0.7), 12)
        with m.fine():
            for v in ((w, w + 0.012), (-w - 0.012, -w)):
                m.box((h - 0.03, h - 0.005), v, (0.03, 0.036), FRAME)
                m.box((h - 0.03, h - 0.005), v, (0.045, 0.051), FRAME)
        if self.trucks:
            parts.coupler(m, -h, 0.06)
        else:
            parts.buffers(m, -h, 0.047)
        if self.shroud:
            return
        if self.tank is not None:
            parts.rivets(m, (-h + 0.02, 0.06), top + 0.08, w - 0.0094, shade(self.tank, 1.6), 6)
            return
        if self.barrel is not None:
            with m.fine():
                for u in (-h + 0.05, -h + 0.12, 0.02):
                    m.cylinder_along((u - 0.004, u + 0.004), 0.05, top + 0.048, BLACK_IRON)
            return
        if self.oil:
            with m.fine():
                hatch = h * 0.35
                m.cylinder_up(hatch, 0.024, (top + 0.008, top + 0.018), shade(self.body, 1.3), 16)
                m.cylinder_up(hatch, 0.016, (top + 0.018, top + 0.022), shade(self.body, 1.5), 12)
                for v in (w - 0.006, -w + 0.006):
                    start = len(m.faces)
                    m.cylinder_along(
                        (-h + 0.02, h - 0.02), 0.0025, top + 0.02, parts.BRIGHT, None, 8
                    )
                    m.move(start, 0.0, v)
        else:
            with m.fine():
                _coal_rails(m, (-h + 0.06, h), w, top, self.body)
        if self.load != LOG:
            with m.fine():
                m.box(
                    (-h + 0.012, -h + 0.07),
                    (-w + 0.01, w - 0.01),
                    (top, top + 0.008),
                    shade(self.body, 0.85),
                )
                m.cylinder_up(-h + 0.04, 0.018, (top + 0.008, top + 0.02), shade(self.body, 0.8))
                m.cylinder_up(-h + 0.04, 0.02, (top + 0.02, top + 0.024), BLACK_IRON)
        parts.lamp(m, -h - 0.013, top - 0.04, 0.05, parts.TAIL_LAMP, 0.01)
        parts.end_ladder(m, -h, (0.07, top - 0.01))


def _coal_heap(m: Model, u: tuple[float, float], half: float, z: float, color: RGB) -> None:
    """Coal heaped in a tender or bunker from `z` between `u[0]` and `u[1]`: a mound rising to a
    ridge along its middle, highest a little behind its front, and up close lumps of coal in
    lighter and darker shades lying all over it."""
    if m.skipping:
        return
    u0, u1 = u
    rise = 0.036

    def height(a: float, b: float) -> float:
        along = (a - u0) / (u1 - u0)
        crest = 1.0 - 0.6 * abs(along - 0.68) / 0.68
        return z + rise * crest * (1.0 - (b / half) ** 2)

    across = 8
    sections = []
    for k in range(7):
        a = u0 + (u1 - u0) * k / 6
        points = [(half - 2 * half * j / across, 0.0) for j in range(across + 1)]
        sections.append((a, [(b, height(a, b)) for b, _ in points]))
    m.loft(sections, shade(color, 1.1))
    first, profile = sections[0]
    m.faces.append(Face([(first, b, c) for b, c in reversed(profile)], color, (-1.0, 0.0, 0.0)))
    if not keeping_fine():
        return
    size = 0.017
    along = max(1, round((u1 - u0) / size))
    count = max(1, round(2 * half / size))
    with m.fine():
        for i in range(along):
            for j in range(count):
                a = u0 + (u1 - u0) * (i + 0.5) / along
                b = -half + 2 * half * (j + 0.5) / count
                jitter = ((i * 7 + j * 13) % 5 - 2) * 0.0012
                surface = height(a, b)
                tint = shade(color, (0.75, 1.35, 0.95, 1.6, 0.85, 1.15)[(i * 5 + j * 3) % 6])
                bump = 0.003 + 0.004 * ((i * 3 + j * 7) % 4) / 3
                m.box(
                    (a - size * 0.42 + jitter, a + size * 0.42 + jitter),
                    (b - size * 0.42, b + size * 0.42),
                    (surface - 0.006, surface + bump),
                    tint,
                )


def _coal_rails(m: Model, u: tuple[float, float], half: float, top: float, color: RGB) -> None:
    """Plates flaring out along both sides of a tender's top, holding the coal in."""
    if m.skipping:
        return
    (u0, u1), rise, out = u, 0.028, 0.014
    for side in (1.0, -1.0):
        low, high = side * half, side * (half + out)
        slant = math.hypot(rise, out)
        normal = (0.0, side * rise / slant, out / slant)
        corners = [(u0, low, top), (u1, low, top), (u1, high, top + rise), (u0, high, top + rise)]
        m.faces.append(Face(corners, color, normal))
        m.faces.append(Face(corners[::-1], shade(color, 0.7), (0.0, -normal[1], -normal[2])))
    m.faces.append(
        Face(
            [
                (u0, -half, top),
                (u0, half, top),
                (u0, half + out, top + rise),
                (u0, -half - out, top + rise),
            ],
            color,
            (-1.0, 0.0, 0.0),
        )
    )


def _letters(
    m: Model,
    text: str,
    at: tuple[float, float],
    v: float,
    color: RGB,
    dot: float = 0.0068,
    outline: RGB | None = None,
) -> None:
    """`text` painted in GLYPHS on both sides of the model `v` out, centred at `at` (u, z),
    reading from the back on the left side and from the front on the right, each letter seven
    dots of `dot` tall and a dot apart, and with an `outline` a third of a dot wide round it."""
    if not keeping_fine():
        return
    middle, height = at
    columns = sum(len(GLYPHS[c][0]) for c in text) + len(text) - 1
    with m.fine():
        for side in (1.0, -1.0):
            column = 0
            for c in text:
                rows = GLYPHS[c]
                for r, row in enumerate(rows):
                    z1 = height + dot * (3.5 - r)
                    for k, mark in enumerate(row):
                        if mark != "X" or (k and row[k - 1] == "X"):
                            continue
                        run = len(row[k:]) - len(row[k:].lstrip("X"))
                        a = (column + k - columns / 2) * dot
                        b = a + run * dot
                        u = (a, b) if side > 0 else (-b, -a)
                        lift = v
                        if outline is not None:
                            rim = dot / 3
                            parts.plate(
                                m,
                                (middle + u[0] - rim, middle + u[1] + rim),
                                (z1 - dot - rim, z1 + rim),
                                side * v,
                                outline,
                            )
                            lift = v + parts.LAYER
                        parts.plate(
                            m, (middle + u[0], middle + u[1]), (z1 - dot, z1), side * lift, color
                        )
                column += len(rows[0]) + 1


def _cordwood(m: Model, u: tuple[float, float], z: float, half: float) -> None:
    """Cordwood heaped on a wood burner's tender from `z` between `u[0]` and `u[1]`, `half`
    either side of the middle: a mound highest in its middle and dark in the gaps, and up close
    logs lying along the tender all over it, a few more on top, each a little longer or shorter,
    thicker or thinner and redder or browner than the next, their sawn ends pale."""
    if m.skipping:
        return
    u0, u1 = u
    rise = 0.05

    def height(a: float, b: float) -> float:
        along = min(1.0, max(0.0, (a - u0) / (u1 - u0)))
        crest = 0.35 + 0.65 * math.sin(math.pi * along) ** 0.7
        return z + rise * crest * max(0.0, 1.0 - (b / half) ** 2) ** 0.5

    across = 10
    sections = []
    for k in range(9):
        a = u0 + (u1 - u0) * k / 8
        points = [half - 2 * half * j / across for j in range(across + 1)]
        sections.append((a, [(b, height(a, b)) for b in points]))
    m.loft(sections, WOOD_SHADOW)
    first, profile = sections[0]
    m.faces.append(
        Face([(first, b, c) for b, c in reversed(profile)], WOOD_SHADOW, (-1.0, 0.0, 0.0))
    )
    if not keeping_fine():
        return
    size = 0.0105
    rows = max(2, round(2 * (half - size) / (1.9 * size)) + 1)
    logs = []
    for j in range(rows):
        b = -half + size + (2 * half - 2 * size) * j / (rows - 1)
        a = u0 + (j % 3) * 0.018 - 0.012
        k = 0
        while a < u1 - 0.02:
            seed = (j * 13 + k * 7) % 29
            length = 0.055 + 0.035 * (seed * 5 % 11) / 10
            last = min(a + length, u1)
            a = max(a, u0)
            radius = size * (0.86 + 0.28 * (seed * 3 % 7) / 6)
            middle = (a + last) / 2
            logs.append((a, last, b, height(middle, b) - radius * 0.3, radius, seed))
            a, k = last + 0.003, k + 1
    for j in range(rows - 1):
        b = -half + size + (2 * half - 2 * size) * (j + 0.5) / (rows - 1)
        for k in range(3):
            seed = (j * 17 + k * 11 + 5) % 29
            if seed % 3 == 0:
                continue
            middle = u0 + (u1 - u0) * (0.25 + 0.25 * k) + (seed % 5 - 2) * 0.006
            length = 0.05 + 0.03 * (seed * 7 % 9) / 8
            radius = size * (0.8 + 0.2 * (seed % 4) / 3)
            lift = height(middle, b) + radius * 0.75
            logs.append((middle - length / 2, middle + length / 2, b, lift, radius, seed))
    with m.fine():
        for a, last, b, lift, radius, seed in logs:
            bark, sawn = BARK[seed % len(BARK)], SAWN[seed % len(SAWN)]
            start = len(m.faces)
            m.cylinder_along((a, last), radius, lift, bark, sawn, 12)
            m.move(start, 0.0, b)


def _running_gear(m: Model, half: float, bogies: tuple[float, ...], axles: int) -> None:
    """An underframe the length of the body, on bogies of `axles` axles each at `bogies`."""
    m.box((-half + 0.01, half - 0.01), (-0.075, 0.075), (0.07, 0.09), FRAME)
    span = 0.0375 * (axles - 1)
    for c in bogies:
        m.box((c - span - 0.05, c + span + 0.05), (-0.065, 0.065), (0.03, 0.07), FRAME)
        m.wheels([c - span + 0.075 * k for k in range(axles)], 0.032, FRAME, 0.075)


@dataclass(frozen=True)
class Unit:
    """A diesel or electric engine. Most have a body the full width of the frame with a cab at
    the front, and at the back too if `both`: flat with windows, or a sloped nose `nose` long
    coming down to `tip` at its end, curving for a long one; with passenger windows along it for
    a railcar or a high-speed train. A hood unit instead has a narrow hood with walkways round it
    and its cab near the front. Electrics carry pantographs; a maglev floats over its guideway on
    a skirt instead of wheels; a steam railcar has a chimney on its roof over the boiler at its
    front."""

    half: float
    body: RGB
    stripe: RGB
    bogies: tuple[float, ...] = ()
    axles: int = 2
    top: float = 0.255
    hood: bool = False
    nose: float = 0.0
    tip: float = 0.2
    both: bool = True
    ends: RGB | None = None
    band: RGB | None = None
    windows: int = 0
    vents: int = 0
    glass: RGB = WINDOW
    pantographs: tuple[float, ...] = ()
    floats: bool = False
    roof: RGB = UNIT_ROOF
    # How tall a steam railcar's chimney stands over its roof; 0 for none.
    stack: float = 0.0
    # A cab-unit's rounded "bulldog" nose ahead of a raked windscreen, as on the first American
    # road diesels.
    bulldog: bool = False
    lower: RGB | None = None
    pole: bool = False
    clerestory: bool = False
    single_arm: bool = False
    flutes: bool = False
    portholes: int = 0
    wings: bool = False
    wide_cab: bool = False
    nose_light: bool = False
    engine_bogie: bool = False

    @property
    def chimney(self) -> tuple[float, float] | None:
        if not self.stack:
            return None
        return self.half - 0.1, self.top + ROOF_RISE + self.stack

    @property
    def eave(self) -> float:
        """How high the sides end and the roof starts curving over."""
        return self.top - 0.012

    def model(self) -> Model:
        m = Model()
        h = self.half
        if self.floats:
            back = -h + self.nose if self.both else -h + 0.02
            m.box((back, h - self.nose), (-0.07, 0.07), (0.0, 0.03), FRAME)
        else:
            _running_gear(m, h, self.bogies, self.axles)
        roof = self._hood(m) if self.hood else self._shell(m)
        if self.clerestory:
            roof = self._clerestory(m, roof)
        if self.pole:
            _trolley_poles(m, self.half, roof)
        if self.chimney is not None:
            u, high = self.chimney
            m.cylinder_up(u, 0.02, (roof - 0.01, high - 0.012), BLACK_IRON)
            m.cylinder_up(u, 0.028, (high - 0.012, high), BLACK_IRON)
        for u in self.pantographs:
            if self.single_arm:
                _single_arm(m, u, roof)
                continue
            with m.coarse():
                _pantograph(m, u, roof)
            parts.pantograph(m, u, roof, PANTOGRAPH)
        for k in range(0 if self.hood else self.vents):
            u = (k - (self.vents - 1) / 2) * 0.12
            m.box((u - 0.04, u + 0.04), (-0.05, 0.05), (roof, roof + 0.012), shade(self.roof, 0.7))
            parts.roof_fan(m, u, roof + 0.012, 0.03, shade(self.roof, 0.9))
        self._fine(m, roof)
        if keeping_fine() and not self.floats:
            with m.finest():
                self._finest(m, roof)
        return m

    def _finest(self, m: Model, roof: float) -> None:
        """What shows only at the closest zooms: brake blocks and coil springs on the bogies,
        sand boxes ahead of the wheels, grab rails at the ends and horns on the roof."""
        h = self.half
        span = 0.0375 * (self.axles - 1)
        dark = shade(FRAME, 1.4)
        for c in self.bogies:
            for k in range(self.axles):
                u = c - span + 0.075 * k
                for v in (0.076, -0.076):
                    m.box((u + 0.031, u + 0.04), (v - 0.007, v + 0.007), (0.016, 0.05), dark)
            for u in (c - span - 0.035, c + span + 0.035):
                for v in (0.09, -0.09):
                    for k in range(4):
                        low = 0.05 + 0.006 * k
                        m.box(
                            (u - 0.008, u + 0.008),
                            (v - 0.003, v + 0.003),
                            (low, low + 0.003),
                            STEEL,
                        )
        for end in (h, -h) if self.both or self.hood else (h,):
            out = 1.0 if end > 0 else -1.0
            for v in (0.07, -0.07):
                parts.front_plate(
                    m, end + out * 0.0024, (v - 0.003, v + 0.003), (0.1, 0.16), parts.BRIGHT
                )
        u = h - (0.16 if self.hood else self.nose + 0.06)
        for k, v in enumerate((-0.012, 0.0, 0.012)):
            begin = len(m.faces)
            m.cylinder_along((u - 0.02 - 0.006 * k, u + 0.005), 0.004, roof + 0.012, parts.BRIGHT)
            m.move(begin, 0.0, v)

    @property
    def diesel(self) -> bool:
        return not self.pantographs and not self.floats and not self.stack

    def _fine(self, m: Model, roof: float) -> None:
        """Bogies with axle boxes and solid wheels, a fuel tank under a diesel, buffers and
        lamps at the ends, handrails and steps by the cab doors, grilles along the sides, and
        roof gear: insulators and cable on an electric, exhaust stacks on a diesel."""
        h, top = self.half, self.top
        if self.floats:
            self._floating(m)
            return
        span = 0.0375 * (self.axles - 1)
        for c in self.bogies:
            if self.engine_bogie and c == max(self.bogies):
                self._engine_bogie(m, c, span)
                continue
            for k in range(self.axles):
                parts.disc_wheel(m, c - span + 0.075 * k, 0.032, 0.075, FRAME)
            parts.bogie_frame(m, c, span + 0.045, 0.045, 0.088)
        if self.diesel and len(self.bogies) > 1:
            inner = min(self.bogies) + span + 0.06, max(self.bogies) - span - 0.06
            with m.fine():
                m.box(inner, (-0.06, 0.06), (0.04, 0.072), shade(FRAME, 1.3))
                for v in (0.0606, -0.0606):
                    parts.plate(
                        m, (inner[0] + 0.02, inner[0] + 0.035), (0.05, 0.062), v, shade(FRAME, 2.2)
                    )
        ends = (h, -h) if self.both or self.hood else (h,)
        for end in ends:
            out = 1.0 if end > 0 else -1.0
            if self.nose < 0.08:
                parts.buffers(m, end, 0.072, beam=shade(FRAME, 1.4) if not self.hood else None)
            parts.coupler(m, end, 0.06 if self.nose >= 0.08 else 0.04)
            tip = self.tip if self.nose else top - 0.09
            spread = 0.022 if self.bulldog else 0.05
            for v in (-spread, spread):
                parts.lamp(
                    m, end + out * 0.0006, max(0.11, min(tip, 0.14)) - 0.01, v, parts.LAMP, 0.01
                )
            if self.nose_light and self.nose > 0.1 and keeping_fine():
                with m.fine():
                    parts.front_ring(
                        m, end + out * 0.0012, self.tip + 0.012, 0.022, LAMP_WHITE, 0.0, 16
                    )
                    parts.front_ring(
                        m, end + out * 0.0018, self.tip + 0.012, 0.015, parts.LAMP, 0.0, 16
                    )
            if self.hood or self.floats:
                continue
            if not self.nose:
                parts.lamp(m, end + out * 0.0018, self.eave + 0.007, 0.0, parts.LAMP, 0.009)
            if self.nose < 0.1 and not self.stack:
                with m.fine():
                    m.slope(
                        (end + out * 0.004, 0.058),
                        (end + out * 0.024, 0.014),
                        (-0.07, 0.07),
                        shade(FRAME, 1.6),
                    )
        if not self.both and not self.hood:
            for v in (-0.05, 0.05):
                parts.lamp(m, -h - 0.012, 0.13, v, parts.TAIL_LAMP, 0.009)
        if self.hood:
            self._hood_fine(m)
            return
        front = h - self.nose
        back = -front if self.both else -h
        floor = 0.09
        for root in [front, back][: 2 if self.both else 1]:
            out = 1.0 if root > 0 else -1.0
            door = root - out * 0.11
            with m.fine():
                for v in (0.0857, -0.0857):
                    parts.plate(
                        m,
                        (door - 0.022, door + 0.022),
                        (floor + 0.045, top - 0.015),
                        v,
                        shade(self.body, 0.75),
                    )
                    parts.plate(
                        m,
                        (door - 0.016, door + 0.016),
                        (floor + 0.045, top - 0.03),
                        v * 1.007,
                        self.body,
                    )
                    parts.plate(
                        m,
                        (door - 0.012, door + 0.012),
                        (top - 0.08, top - 0.04),
                        v * 1.014,
                        self.glass,
                    )
                    parts.plate(
                        m, (door + 0.026, door + 0.03), (floor + 0.05, top - 0.04), v, parts.BRIGHT
                    )
                    m.box(
                        (door - 0.02, door + 0.02),
                        tuple(sorted((v, v * 1.15))),
                        (0.03, 0.036),
                        FRAME,
                    )
        if self.diesel and not self.windows:
            middle = (back + front) / 2
            parts.louvres(
                m, (middle - 0.1, middle + 0.06), (top - 0.12, top - 0.04), 0.0858, self.body, 6
            )
            if self.vents:
                parts.stack(m, middle + 0.12, (roof, roof + 0.02), 0.012, shade(self.roof, 0.6))
        elif not self.windows:
            parts.louvres(
                m,
                (back + 0.18, front - 0.18),
                (top - 0.09, top - 0.045),
                0.0858,
                self.body,
                8,
                upright=True,
            )
        if self.pantographs:
            with m.fine():
                low, high = min(self.pantographs), max(self.pantographs)
                m.box((low - 0.06, high + 0.06), (0.03, 0.036), (roof, roof + 0.006), parts.BRIGHT)
                for u in (
                    (low + 0.1, high - 0.1) if high - low > 0.25 else ((low + high) / 2 + 0.12,)
                ):
                    m.box(
                        (u - 0.04, u + 0.04),
                        (-0.05, 0.05),
                        (roof, roof + 0.022),
                        shade(self.roof, 0.85),
                    )
                    parts.lines(
                        m,
                        (u - 0.04, u + 0.04),
                        (roof, roof + 0.022),
                        0.0506,
                        shade(self.roof, 0.6),
                        2,
                    )
        else:
            with m.fine():
                for u in (front - 0.05,):
                    m.box((u - 0.008, u + 0.008), (-0.03, 0.03), (roof, roof + 0.012), parts.BRIGHT)

    def _hood_fine(self, m: Model) -> None:
        """A hood unit's railings along its walkways, steps at the corners, louvres and grilles
        down the hood and exhaust stacks on it."""
        h, top = self.half, self.top
        cab = (h - 0.22, h - 0.1)
        parts.handrail(m, (-h + 0.01, h - 0.01), 0.15, 0.084, self.stripe, posts=6)
        with m.fine():
            for u in (h - 0.025, -h + 0.025):
                for v in ((0.09, 0.1), (-0.1, -0.09)):
                    m.box((u - 0.02, u + 0.02), v, (0.04, 0.046), FRAME)
                    m.box((u - 0.02, u + 0.02), v, (0.065, 0.071), FRAME)
        parts.louvres(
            m, (-h + 0.03, -h + 0.13), (0.12, top - 0.035), 0.0556, self.body, 6, upright=True
        )
        parts.louvres(m, (-h + 0.18, cab[0] - 0.04), (0.16, top - 0.04), 0.0556, self.body, 4)
        with m.fine():
            parts.front_plate(
                m, -h + 0.0206, (-0.04, 0.04), (0.11, top - 0.04), shade(self.body, 0.4)
            )
            for k in range(5):
                v = -0.032 + 0.016 * k
                parts.front_plate(
                    m, -h + 0.0212, (v - 0.003, v + 0.003), (0.11, top - 0.04), self.body
                )
        for u in (cab[0] - 0.08, cab[0] - 0.15):
            parts.stack(m, u, (top - 0.025, top), 0.01, shade(FRAME, 1.2))
        with m.fine():
            m.box(
                (cab[0] + 0.04, cab[0] + 0.07),
                (-0.008, 0.008),
                (top + 0.012, top + 0.03),
                parts.BRIGHT,
            )
            parts.front_plate(
                m, cab[1] + 0.0046, (-0.05, -0.01), (top - 0.065, top - 0.025), WINDOW
            )
            parts.front_plate(m, cab[1] + 0.0046, (0.01, 0.05), (top - 0.065, top - 0.025), WINDOW)

    def _floating(self, m: Model) -> None:
        """A maglev's lit band of windows, its doors, a light strip down the skirt and lights in
        its nose, or in both noses of one that runs either way."""
        h, top = self.half, self.top
        front = h - self.nose
        back = -front if self.both else -h + 0.04
        with m.fine():
            for v in (0.0857, -0.0857):
                parts.plate(m, (back, front), (0.045, 0.052), v, (120, 230, 240))
                for u in (back + 0.14, front - 0.12):
                    parts.plate(
                        m, (u - 0.02, u + 0.02), (0.06, top - 0.02), v, shade(self.body, 0.82)
                    )
                    parts.plate(
                        m, (u - 0.014, u + 0.014), (top - 0.08, top - 0.035), v * 1.007, self.glass
                    )
            for end in (h, -h) if self.both else (h,):
                out = 1.0 if end > 0 else -1.0
                for v in (-0.04, 0.04):
                    parts.front_ring(m, end + out * 0.0006, self.tip * 0.7, 0.008, parts.LAMP, v, 8)
            m.box(
                (back + 0.02, front - 0.06),
                (-0.03, 0.03),
                (top + 0.015, top + 0.022),
                shade(self.roof, 0.85),
            )

    def _shell(self, m: Model) -> float:
        h, top, eave, w = self.half, self.top, self.eave, UNIT_HALF_WIDTH
        floor = 0.02 if self.floats else 0.09
        front = h - self.nose
        back = -front if self.both else -h
        skirt = floor + 0.035
        m.box((back, front), (-w, w), (floor, skirt), self.stripe)
        if self.floats:
            m.body((back, front), (-w, w), (skirt, top), self.body)
            _roof(m, (back, front), w, (top, top + ROOF_RISE), self.roof)
        else:
            with m.coarse():
                m.box((back, front), (-w, w), (skirt, top), self.body)
                m.box((back, front), (-w, w), (top, top + ROOF_RISE), self.roof)
            with m.fine():
                m.box((back, front), (-w, w), (skirt, eave), self.body)
                m.vault((back, front), w, (eave, top + ROOF_RISE), self.roof)
        if self.lower is not None:
            with m.coarse():
                m.panel((back, front), (skirt, top - 0.096), w + 0.0005, self.lower)
            with m.fine():
                for v in (w + 0.0003, -w - 0.0003):
                    parts.plate(m, (back, front), (skirt, top - 0.096), v, self.lower)
        if self.band is not None:
            m.panel((back, front), (top - 0.09, top - 0.03), 0.0855, self.band)
        if self.flutes:
            parts.lines(
                m,
                (back + 0.01, front - 0.01),
                (skirt, top - 0.096),
                w + 0.0007,
                shade(self.body, 0.7),
                8,
            )
            parts.lines(
                m,
                (back + 0.01, front - 0.01),
                (top - 0.03, eave),
                w + 0.0007,
                shade(self.body, 0.7),
                2,
            )
        if self.portholes:
            self._portholes(m, (back, front))
        doors = self.doors
        for k in range(self.windows):
            u = back + 0.1 + (front - back - 0.2) * (k + 0.5) / self.windows
            if k in doors:
                self._door(m, u, skirt)
                continue
            with m.coarse():
                m.panel((u - 0.025, u + 0.025), (top - 0.08, top - 0.035), 0.0856, self.glass)
            parts.window_frames(
                m, (u - 0.028, u + 0.028), (top - 0.084, top - 0.032), 0.0856, SEAL, self.glass
            )
        for root, end in [(front, h), (back, -h)][: 2 if self.both else 1]:
            self._end(m, root, end, floor)
        if not self.both:
            m.box((-h - 0.012, -h), (-0.045, 0.045), (floor + 0.02, top - 0.02), FRAME)
        if not self.windows and not self.floats:
            parts.lines(
                m,
                (back + 0.13, front - 0.13),
                (skirt, eave),
                0.0857,
                shade(self.body, 0.8),
                3,
                upright=True,
            )
        return top + ROOF_RISE

    def _portholes(self, m: Model, u: tuple[float, float]) -> None:
        """Round porthole windows along the upper sides, ringed in steel, and the band of wire
        mesh grilles over them up to the roof."""
        if not keeping_fine():
            return
        back, front = u
        top, w = self.top, UNIT_HALF_WIDTH
        with m.fine():
            for v in (w + 0.0008, -w - 0.0008):
                parts.plate(
                    m,
                    (back + 0.13, front - 0.04),
                    (top - 0.03, self.eave - 0.001),
                    v,
                    shade(self.body, 0.55),
                )
            parts.lines(
                m,
                (back + 0.13, front - 0.04),
                (top - 0.03, self.eave - 0.001),
                w + 0.0014,
                shade(self.body, 0.85),
                2,
            )
            for k in range(self.portholes):
                at = back + 0.16 + (front - back - 0.3) * k / max(1, self.portholes - 1)
                for v in (w + 0.0008, -w - 0.0008):
                    parts.ring(m, at, top - 0.062, 0.017, v * 1.006, STEEL, 16)
                    parts.ring(m, at, top - 0.062, 0.013, v * 1.012, self.glass, 16)

    def _engine_bogie(self, m: Model, c: float, span: float) -> None:
        """A steam railcar's engine bogie: spoked coupled wheels joined by a rod, and a small
        outside cylinder ahead of them driving the front pair."""
        wheels = [c - span, c + span]
        for u in wheels:
            parts.spoked_wheel(m, u, 0.032, 0.075, FRAME, spokes=10, weight=True)
        parts.bogie_frame(m, c, span + 0.045, 0.045, 0.088)
        if not keeping_fine():
            return
        with m.fine():
            for v in (0.093, -0.093):
                parts.bar(m, (wheels[0] + 0.014, 0.024), (wheels[1] + 0.014, 0.024), 0.007, v, ROD)
                out = 1.0 if v > 0 else -1.0
                start = len(m.faces)
                m.cylinder_along(
                    (c + span + 0.04, c + span + 0.085), 0.018, 0.045, BLACK_IRON, STEEL
                )
                m.move(start, 0.0, v + out * 0.008)
                parts.bar(
                    m,
                    (c + span + 0.04, 0.045),
                    (wheels[1] + 0.014, 0.024),
                    0.008,
                    v + out * 0.004,
                    ROD,
                )

    def _clerestory(self, m: Model, roof: float) -> float:
        """A clerestory along the middle of the roof with a row of small windows down each side,
        and its own arched top; returns how high it reaches."""
        h = self.half
        span = (-h + 0.06, h - 0.06)
        high = roof + 0.022
        m.box(span, (-0.042, 0.042), (roof - 0.006, high), self.roof)
        with m.fine():
            m.vault(span, 0.046, (high - 0.002, high + 0.01), shade(self.roof, 0.9))
        if keeping_fine():
            with m.fine():
                count = max(2, round((span[1] - span[0]) / 0.05))
                for k in range(count):
                    at = span[0] + (span[1] - span[0]) * (k + 0.5) / count
                    for v in (0.0426, -0.0426):
                        parts.plate(
                            m, (at - 0.014, at + 0.014), (roof + 0.003, high - 0.005), v, LIT_WINDOW
                        )
        return high + 0.01

    @property
    def doors(self) -> tuple[int, ...]:
        """Which of a railcar's window places along its sides are its passenger doors."""
        if self.floats or self.windows < 5:
            return ()
        return (1, self.windows - 2)

    def _door(self, m: Model, u: float, skirt: float) -> None:
        """A pair of sliding passenger doors on both sides, each with a tall window."""
        top = self.top
        with m.fine():
            for v in (0.0857, -0.0857):
                parts.plate(m, (u - 0.03, u + 0.03), (skirt - 0.02, top - 0.026), v, SEAL)
                out = 1.0 if v > 0 else -1.0
                for a, b in ((u - 0.027, u - 0.0015), (u + 0.0015, u + 0.027)):
                    parts.plate(
                        m,
                        (a, b),
                        (skirt - 0.017, top - 0.03),
                        v + out * parts.LAYER,
                        shade(self.body, 0.92),
                    )
                    parts.plate(
                        m,
                        (a + 0.005, b - 0.005),
                        (top - 0.085, top - 0.04),
                        v + out * 2 * parts.LAYER,
                        self.glass,
                    )

    def _end(self, m: Model, root: float, end: float, floor: float) -> None:
        """One end of the body: a flat cab front with a framed two-pane windscreen, a sloped nose
        with one, a long curved nose, or a bulldog nose ahead of a raked windscreen; and framed
        cab windows on its sides."""
        top, eave, color, w = self.top, self.eave, self.ends or self.body, UNIT_HALF_WIDTH
        out = 1.0 if end > 0 else -1.0
        side = root - out * 0.08
        cab = (min(root, side) + 0.015, max(root, side) - 0.015)
        with m.coarse():
            m.panel(cab, (top - 0.085, top - 0.035), 0.0857, WINDOW)
        parts.window_frames(m, cab, (top - 0.088, top - 0.032), 0.0857, SEAL, WINDOW, panes=2)
        if not self.nose:
            self._flat_front(m, end, floor)
            return
        if self.bulldog:
            self._bulldog(m, root, end, floor)
            return
        if self.nose > 0.1:
            bend = root + (end - root) * 0.6
            high = top - (top - self.tip) * 0.35
            with m.coarse():
                m.nose((root, bend), (floor, high, top), w, color)
                m.nose((bend, end), (floor, self.tip, high), w, color)
                reach = 0.08
                fall = (top - high) * reach / abs(bend - root)
                a = (root + out * 0.004, top + 0.004)
                b = (root + out * (reach + 0.004), top - fall + 0.004)
                m.slope(a, b, (-0.065, 0.065), WINDOW)
            with m.fine():
                crest = top if self.floats else eave
                m.snout((root, end), (floor, self.tip, crest), w, color, WINDOW)
            return
        with m.coarse():
            m.nose((root, end), (floor, self.tip, top), w, color)
            reach, fall = abs(end - root) * 0.6, (top - self.tip) * 0.6
            a = (root + out * 0.004, top + 0.004)
            b = (root + out * (reach + 0.004), top - fall + 0.004)
            m.slope(a, b, (-0.065, 0.065), WINDOW)
        with m.fine():
            m.nose((root, end), (floor, self.tip, eave), w, color)
            run, drop = abs(end - root), eave - self.tip
            self._windscreen(m, (root, eave), (root + out * run * 0.62, eave - drop * 0.62))

    def _windscreen(self, m: Model, a: tuple[float, float], b: tuple[float, float]) -> None:
        """A raked windscreen lying on a nose from `a` to `b`, each a (u, z) point: a dark seal
        round two panes split by a pillar, each with a glint."""
        (au, az), (bu, bz) = a, b
        du, dz = bu - au, bz - az
        length = math.hypot(du, dz) or 1.0
        nu, nz = -dz / length, du / length
        if nz < 0:
            nu, nz = -nu, -nz

        def lifted(t: float, by: float) -> tuple[float, float]:
            return au + du * t + nu * by, az + dz * t + nz * by

        m.slope(lifted(0.02, 0.0015), lifted(0.98, 0.0015), (-0.07, 0.07), SEAL)
        for v0, v1 in ((-0.064, -0.004), (0.004, 0.064)):
            m.slope(lifted(0.08, 0.003), lifted(0.92, 0.003), (v0, v1), WINDOW)
            m.slope(
                lifted(0.14, 0.0045),
                lifted(0.42, 0.0045),
                (v0 + 0.006, v0 + 0.02),
                shade(WINDOW, 1.7),
            )

    def _flat_front(self, m: Model, end: float, floor: float) -> None:
        """A flat cab front: a windscreen of two framed panes with glints, and the end painted
        `ends` up to it."""
        top, eave = self.top, self.eave
        out = 1.0 if end > 0 else -1.0
        with m.coarse():
            m.box((end - 0.004, end + 0.004), (-0.065, 0.065), (top - 0.08, top - 0.025), WINDOW)
            if self.ends is not None:
                m.box(
                    (end - out * 0.01 - 0.004, end - out * 0.01 + 0.004),
                    (-0.085, 0.085),
                    (floor, top - 0.09),
                    self.ends,
                )
        lower = self.ends or self.lower
        with m.fine():
            at = end + out * parts.LAYER
            if lower is not None:
                parts.front_plate(m, at, (-0.085, 0.085), (floor, top - 0.092), lower)
            parts.front_plate(m, at, (-0.07, 0.07), (top - 0.09, eave - 0.003), SEAL)
            for v0, v1 in ((-0.064, -0.004), (0.004, 0.064)):
                parts.front_plate(
                    m, at + out * parts.LAYER, (v0, v1), (top - 0.085, eave - 0.008), WINDOW
                )
                parts.front_plate(
                    m,
                    at + out * 2 * parts.LAYER,
                    (v0 + 0.006, v0 + 0.02),
                    (top - 0.05, eave - 0.012),
                    shade(WINDOW, 1.7),
                )

    def _bulldog(self, m: Model, root: float, end: float, floor: float) -> None:
        """A cab unit's front: a short raked windscreen over the cab and a rounded nose ahead of
        it, down to `tip` at its end."""
        eave, color, w = self.eave, self.ends or self.body, UNIT_HALF_WIDTH
        out = 1.0 if end > 0 else -1.0
        sill = eave - 0.06
        cab = root + out * 0.04
        with m.coarse():
            m.nose((root, cab), (floor, sill, self.top), w, color)
            m.nose((cab, end), (floor, self.tip, sill), w, color)
            m.slope((root + out * 0.004, self.top), (cab, sill + 0.004), (-0.065, 0.065), WINDOW)
        with m.fine():
            m.nose((root, cab), (floor, sill, eave), w, color)
            m.snout((cab, end), (floor, self.tip, sill), w, color)
            self._windscreen(m, (root, eave), (cab, sill))

    def _hood(self, m: Model) -> float:
        h, top = self.half, self.top
        cab = (h - 0.22, h - 0.1)
        m.box((-h, h), (-0.09, 0.09), (0.09, 0.1), FRAME)
        if self.wide_cab:
            m.box((h - 0.1, h - 0.03), (-0.078, 0.078), (0.1, top - 0.075), self.body)
            m.nose((h - 0.03, h - 0.008), (0.1, top - 0.1, top - 0.075), 0.078, self.body)
            m.nose((cab[1], h - 0.06), (top - 0.075, top - 0.075, top - 0.005), 0.08, self.body)
        else:
            m.body((h - 0.1, h - 0.01), (-0.05, 0.05), (0.1, top - 0.08), self.body)
        m.body(cab, (-0.085, 0.085), (0.1, top), self.body)
        _roof(m, (cab[0] - 0.01, cab[1] + 0.01), 0.09, (top, top + 0.012), self.roof)
        m.box((cab[1] - 0.004, cab[1] + 0.004), (-0.07, 0.07), (top - 0.07, top - 0.02), WINDOW)
        m.panel((cab[0] + 0.02, cab[1] - 0.02), (top - 0.07, top - 0.02), 0.0855, WINDOW)
        m.body((-h + 0.02, cab[0]), (-0.055, 0.055), (0.1, top - 0.025), self.body)
        m.panel((-h + 0.02, cab[0]), (top - 0.08, top - 0.055), 0.0555, self.stripe)
        if self.wings:
            m.body((-h + 0.02, -h + 0.17), (-0.076, 0.076), (top - 0.06, top - 0.008), self.body)
            parts.louvres(
                m,
                (-h + 0.03, -h + 0.16),
                (top - 0.055, top - 0.014),
                0.0766,
                self.body,
                7,
                upright=True,
            )
        m.panel((h - 0.1, h - 0.01), (0.15, 0.17), 0.0505, self.stripe)
        for k in range(self.vents):
            u = -h + 0.07 + k * 0.09
            m.box(
                (u - 0.03, u + 0.03),
                (-0.04, 0.04),
                (top - 0.025, top - 0.012),
                shade(self.body, 0.6),
            )
        return top + 0.012


DB_RED: RGB = (172, 32, 44)
DB_CREAM: RGB = (250, 241, 216)
DB_ROOF: RGB = (118, 116, 113)
DB_SOLE: RGB = (36, 36, 40)
TARAKO: RGB = (250, 112, 80)
JNR_GREY: RGB = (118, 118, 118)
JNR_SKIRT: RGB = (160, 162, 164)
ALUMINIUM: RGB = (226, 230, 234)
GEAR: RGB = (68, 68, 72)
RUST: RGB = (104, 76, 60)
UNLIT: RGB = (150, 156, 160)
TAIL_LIT: RGB = (255, 70, 56)


def _span(side: float, a: float, b: float) -> tuple[float, float]:
    """From `a` to `b` out from the middle on one side of it, 1 or -1, the lower one first."""
    return (a, b) if side > 0 else (-b, -a)


def _flat(
    m: Model, at: float, points: Iterable[tuple[float, float]], color: RGB, end: float = 0.0
) -> None:
    """A flat patch through `points`, each how far along and how high it is, on the side `at`
    out from the middle; or with `end` 1 or -1, each how far out and how high, on that end of
    the model at `at` along."""
    if not keeping_fine():
        return
    if end:
        m.faces.append(Face([(at, a, z) for a, z in points], color, (end, 0.0, 0.0)))
        return
    out = 1.0 if at > 0 else -1.0
    m.faces.append(Face([(a, at, z) for a, z in points], color, (0.0, out, 0.0)))


def _pane(
    m: Model,
    at: float,
    along: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    cut: float = 0.0,
    end: float = 0.0,
) -> None:
    """A patch as _flat lays it, its corners cut off `cut` deep as a window's are rounded."""
    (a0, a1), (z0, z1) = along, z
    points = [
        (a0 + cut, z0),
        (a1 - cut, z0),
        (a1, z0 + cut),
        (a1, z1 - cut),
        (a1 - cut, z1),
        (a0 + cut, z1),
        (a0, z1 - cut),
        (a0, z0 + cut),
    ]
    _flat(m, at, points, color, end)


def _glint(
    m: Model,
    at: float,
    along: float,
    z: tuple[float, float],
    wide: float = 0.0055,
    end: float = 0.0,
) -> None:
    """Light caught slantwise in a pane, from `along` on, a streak `wide` with a thin one beside
    it, laid as _flat lays a patch."""
    (z0, z1), lean = z, (z[1] - z[0]) * 0.45
    for a, width in ((along, wide), (along + 1.5 * wide, wide * 0.35)):
        points = [(a, z0), (a + width, z0), (a + width + lean, z1), (a + lean, z1)]
        _flat(m, at, points, shade(WINDOW, 1.5), end)


def _edging(
    m: Model,
    at: float,
    along: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    cut: float,
) -> None:
    """The four edges of a window on the side `at` out, stopping `cut` short of its corners, as
    lines without a width of their own: they show however small it is drawn, where its frame
    would be lost under the pane."""
    (a0, a1), (z0, z1) = along, z
    for edge in (a0, a1):
        parts.plate(m, (edge, edge), (z0 + cut, z1 - cut), at, color)
    for edge in (z0, z1):
        parts.plate(m, (a0 + cut, a1 - cut), (edge, edge), at, color)


def _strand(
    m: Model, at: float, end: float, points: list[tuple[float, float]], thick: float, color: RGB
) -> None:
    """A cable, a hose or a wiper across the end `end` of the model at `at` along, `thick` wide
    and running through `points`, each how far out and how high it is."""
    for (va, za), (vb, zb) in itertools.pairwise(points):
        length = math.hypot(vb - va, zb - za) or 1.0
        nv, nz = -(zb - za) / length * thick / 2, (vb - va) / length * thick / 2
        edges = [(va - nv, za - nz), (vb - nv, zb - nz), (vb + nv, zb + nz), (va + nv, za + nz)]
        _flat(m, at, edges, color, end)


def _hung(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
) -> None:
    """A box hanging under a floor, without its top, which the body over it hides."""
    start = len(m.faces)
    m.box(u, v, z, color)
    del m.faces[start : start + 1]


@dataclass(frozen=True)
class Railcar:
    """A railcar's body: upright walls running on round its corners from each side to the flat
    middle of each end, and a roof rounding up from them on all four sides. The classes after it
    say where its walls and its roof are parted, paint them and put everything on them."""

    half: float

    width = 0.086
    eave = 0.21
    top = 0.24
    # How far a corner reaches back along the side, and in across the end.
    corner = (0.045, 0.028)
    # How far back from the end the roof is parted on its way up to its full height, at the last
    # of them, and how square it is across.
    rounding = (0.0, 0.0022, 0.0086, 0.0185, 0.0311, 0.045, 0.06, 0.075)
    square = 2.6
    # How far each end's flat middle is in from where the buffers or the coupler reach.
    drawgear = 0.026

    @property
    def chimney(self) -> None:
        return None

    @property
    def end(self) -> float:
        """Where the flat middle of each end is."""
        return self.half - self.drawgear

    @property
    def flat(self) -> float:
        """How far either side of the middle the ends are flat."""
        return self.width - self.corner[1]

    @property
    def straight(self) -> float:
        """Where the straight sides end and the corners begin."""
        return self.end - self.corner[0]

    @property
    def lengths(self) -> list[tuple[float, float]]:
        """The parts of the straight sides along the car, from its back: what is painted on a
        side lies on one of them, and none reaches so far along that the wheels under the car's
        end are painted over it."""
        return [(-self.straight, self.straight)]

    def model(self) -> Model:
        m = Model()
        self._running_gear(m)
        self._shell(m)
        self._sides(m)
        for end in (1.0, -1.0):
            self._front(m, end)
        self._roof(m)
        return m

    def _running_gear(self, m: Model) -> None:
        raise NotImplementedError

    def _shell(self, m: Model) -> None:
        raise NotImplementedError

    def _sides(self, m: Model) -> None:
        raise NotImplementedError

    def _front(self, m: Model, end: float) -> None:
        raise NotImplementedError

    def _roof(self, m: Model) -> None:
        raise NotImplementedError

    def _turn(self, turn: float) -> tuple[float, float]:
        """Where the wall stands `turn` of the way round a corner, from the end's flat middle to
        the side: how far along the car, and how far out."""
        angle = turn * math.pi / 2
        along, across = self.corner
        return self.end - along * (1 - math.cos(angle)), self.width - across * (1 - math.sin(angle))

    def _corners(
        self,
        m: Model,
        turns: tuple[float, ...],
        heights: tuple[float, ...],
        paint: Callable[[float, float], RGB],
    ) -> None:
        """The walls round the four corners, parted at `turns` of the way round and at `heights`,
        each part painted as `paint` says for how far round and how high up it is."""
        if m.skipping:
            return
        for a, b in itertools.pairwise(turns):
            (ua, va), (ub, vb) = self._turn(a), self._turn(b)
            for low, high in itertools.pairwise(heights):
                color = paint((a + b) / 2, (low + high) / 2)
                for end, side in itertools.product((1.0, -1.0), repeat=2):
                    corners = [
                        (end * ua, side * va, low),
                        (end * ub, side * vb, low),
                        (end * ub, side * vb, high),
                        (end * ua, side * va, high),
                    ]
                    out = _outward(corners, (0.0, 0.0, (low + high) / 2))
                    m.faces.append(Face(corners, color, out))

    def _walls(self, m: Model, heights: tuple[float, ...], colors: tuple[RGB, ...]) -> None:
        """The straight sides, parted at `heights` and reaching a little up behind the edge of
        the roof."""
        for (low, high), color in zip(itertools.pairwise(heights), colors, strict=True):
            for u in self.lengths:
                m.panel(u, (low, high + 0.001 * (high == self.eave)), self.width, color)

    def _ends(self, m: Model, heights: tuple[float, ...], colors: tuple[RGB, ...]) -> None:
        """The flat middles of both ends, parted at `heights`."""
        if m.skipping:
            return
        w = self.flat
        for (low, high), color in zip(itertools.pairwise(heights), colors, strict=True):
            for u, out in ((self.end, 1.0), (-self.end, -1.0)):
                corners = [(u, -w, low), (u, w, low), (u, w, high), (u, -w, high)]
                m.faces.append(Face(corners, color, (out, 0.0, 0.0)))

    def _on_roof(self, u: float, share: float) -> tuple[float, float, float]:
        """The point of the roof `u` along the car and `share` of its half width there out."""
        back = min(1.0, (self.end - abs(u)) / self.rounding[-1])
        rise = (self.top - self.eave) * math.sqrt(1 - (1 - back) ** 2)
        turned = min(1.0, max(0.0, abs(u) - self.straight) / self.corner[0])
        w = self.width - self.corner[1] * (1 - math.sqrt(1 - turned**2))
        up = (1 - abs(share) ** self.square) ** (1 / self.square)
        return u, share * w, self.eave + rise * up

    def _cover(
        self,
        m: Model,
        along: tuple[float, ...],
        across: tuple[float, ...],
        paint: Callable[[float, float], RGB | None],
    ) -> None:
        """The roof over the places `along` the car, from its back, parted there and at the
        shares of its half width `across`, from the middle out, and into short lengths, so what
        stands on one is painted after it; each part painted as `paint` says for its place and
        its share, or left out where it says nothing, and nearly matte."""
        if m.skipping:
            return
        shares = [-share for share in reversed(across)] + list(across)
        inside = (0.0, 0.0, self.eave / 2)
        with m.polished(-0.75):
            for ua, ub in itertools.pairwise(along):
                count = max(1, math.ceil((ub - ua) / 0.05))
                for a, b in itertools.pairwise(shares):
                    color = paint((ua + ub) / 2, abs(a + b) / 2)
                    if color is None:
                        continue
                    for k in range(count):
                        u0, u1 = ua + (ub - ua) * k / count, ua + (ub - ua) * (k + 1) / count
                        places = ((u0, a), (u0, b), (u1, b), (u1, a))
                        corners = [self._on_roof(u, share) for u, share in places]
                        m.faces.append(Face(corners, color, _outward(corners, inside)))

    def _brow(
        self,
        m: Model,
        inner: float,
        across: tuple[float, ...],
        paint: Callable[[float, float], RGB | None],
    ) -> None:
        """The roof rounding down over both ends, in to `inner` along the car, as _cover lays
        it."""
        tips = [self.end - back for back in self.rounding if self.end - back > inner]
        self._cover(m, (*(-u for u in tips), -inner), across, paint)
        self._cover(m, (inner, *reversed(tips)), across, paint)


@dataclass(frozen=True)
class Uerdingen(Railcar):
    """The Uerdingen railbus of the Deutsche Bundesbahn, its VT 98 of 1955 for branch lines: a
    light body on two axles six metres apart, glazed all round both rounded ends under a roof
    rounding down over them, with a lamp in its brow and two more, the maker's diamond and the
    horn's grille under the belt, and buffers and a screw coupling to run with other coaches;
    a folding door of two leaves by each corner, seven windows a side with a pair of narrow
    panes over each that tilt open, two bus engines lying under the floor with their grille in
    the sides and slots in the edges of the roof, and the horn, ventilators and exhausts on it.
    Dark red with a cream belt and rain strip over a black sole bar, only the sheets along the
    middle of the roof grey. As a `trailer` it is the VS 98 it runs with: a cab at one end only,
    doors of four leaves, nothing but a heater and batteries under the floor, so no grille in
    its sides, and a long row of ventilators on its roof."""

    half: float = 0.3
    trailer: bool = False

    width = 0.082
    eave = 0.209
    top = 0.238
    foot = 0.066
    sole = 0.077
    # Where the ends are parted under their lamps, so the buffers are painted over the part
    # behind them.
    split = 0.102
    belt = (0.143, 0.1505)
    glass = (0.154, 0.2015)
    rain = 0.2055
    axle = 0.13
    wheel = 0.03
    buffer = (0.048, 0.085)
    windows = 7
    # How far from the middle of the car the grey of its roof reaches.
    grey = 0.2

    @property
    def door(self) -> tuple[float, float]:
        """Where the doors are, from the windows out to the corners."""
        return self.straight - (0.058 if self.trailer else 0.037), self.straight - 0.0015

    @property
    def pitch(self) -> float:
        """How far from each other the side windows are."""
        return 2 * (self.door[0] - 0.0035) / self.windows

    @property
    def lengths(self) -> list[tuple[float, float]]:
        seam, s = self.pitch * (self.windows / 2 - 1), self.straight
        return list(itertools.pairwise((-s, -seam, seam, s)))

    @property
    def slots(self) -> tuple[float, ...]:
        """Where the air slots in the edges of the roof are."""
        return (-0.105, 0.105) if self.trailer else (-0.13, 0.0, 0.13)

    def _running_gear(self, m: Model) -> None:
        """The sole bars, the two axles under long leaf springs and what hangs between them."""
        foot, s = self.foot, self.straight
        for k in range(10):
            along = (s * (k / 5 - 1), s * ((k + 1) / 5 - 1))
            m.panel(along, (0.052, foot), self.width - 0.007, FRAME)
            m.panel(along, (foot, self.sole), self.width, DB_SOLE)
        wheels = [self.axle, -self.axle]
        m.wheels(wheels, self.wheel, UNDERFRAME, 0.062)
        for u in wheels:
            parts.disc_wheel(m, u, self.wheel, 0.062, UNDERFRAME)
        with m.polished(-1.0):
            if self.trailer:
                _hung(m, (-0.078, -0.028), (-0.06, 0.06), (0.034, 0.064), GEAR)
                _hung(m, (0.012, 0.052), (-0.056, 0.056), (0.038, 0.064), shade(GEAR, 0.85))
            else:
                for end in (1.0, -1.0):
                    engine = _span(end, 0.012, 0.088)
                    _hung(m, engine, (-0.058, 0.058), (0.028, 0.064), shade(GEAR, 0.8))
        if not keeping_fine():
            return
        with m.fine(), m.polished(-1.0):
            for side in (1.0, -1.0):
                spring = _span(side, 0.073, 0.081)
                for u in wheels:
                    for k, reach in enumerate((0.05, 0.04, 0.028)):
                        z = 0.054 - 0.0036 * k
                        leaf = shade(GEAR, 1.25 - 0.15 * k)
                        m.box((u - reach, u + reach), spring, (z - 0.003, z), leaf)
                    for at in (u - 0.05, u + 0.05):
                        m.box((at - 0.003, at + 0.003), spring, (0.05, foot), shade(GEAR, 0.9))
                    box = _span(side, 0.072, 0.0835)
                    m.box((u - 0.0115, u + 0.0115), box, (0.019, 0.042), shade(GEAR, 0.95))
                self._slung(m, side)

    def _slung(self, m: Model, side: float) -> None:
        """What shows between the axles from one side: the cylinder heads of one engine, and the
        silencer and the fuel tank before the other, which lies the other way round; or the
        boxes of the trailer's batteries and its heater."""
        out = _span(side, 0.056, 0.066)
        if self.trailer:
            for u in (-0.066, -0.04):
                _hung(m, (u - 0.011, u + 0.011), out, (0.036, 0.06), shade(GEAR, 1.25))
            start = len(m.faces)
            m.cylinder_along((0.008, 0.056), 0.0095, 0.05, shade(GEAR, 1.4), GEAR, 12)
            m.move(start, 0.0, side * 0.06)
            return
        start = len(m.faces)
        m.cylinder_along(_span(-side, 0.046, 0.084), 0.0085, 0.049, RUST, shade(RUST, 0.6), 12)
        m.move(start, 0.0, side * 0.061)
        _hung(m, _span(-side, 0.02, 0.04), out, (0.034, 0.062), shade(GEAR, 1.2))
        for k in range(6):
            u = side * (0.0253 + 0.0107 * k)
            _hung(m, (u - 0.004, u + 0.004), out, (0.036, 0.05), shade(GEAR, 1.5))

    def _shell(self, m: Model) -> None:
        """The walls: red over the black sole bar, with the cream belt under the windows and the
        rain strip over them, the panes at the corners bent round them in black seals."""
        foot, sole, belt, rain, eave = self.foot, self.sole, self.belt, self.rain, self.eave
        low, high = self.glass

        def corner(turn: float, z: float) -> RGB:
            if z < sole:
                return DB_SOLE
            if belt[0] < z < belt[1] or z > rain:
                return DB_CREAM
            if not (low < z < high and 0.08 < turn < 0.92):
                return DB_RED
            if not (low + 0.002 < z < high - 0.002 and 0.11 < turn < 0.89):
                return SEAL
            return shade(WINDOW, 1.7 - 2.6 * abs(turn - 0.53) if turn < 0.8 else 1.0)

        turns = (0.0, 0.08, 0.11, 0.26, 0.44, 0.62, 0.89, 0.92, 1.0)
        heights = (foot, sole, self.split, *belt, low, low + 0.002, high - 0.002, high, rain, eave)
        with m.fine():
            self._corners(m, turns, heights, corner)
            self._walls(m, (sole, eave), (DB_RED,))
            self._ends(m, (foot, self.split, eave), (DB_RED, DB_RED))
        bands = (sole, *belt, low, high, eave)
        colors = (DB_RED, DB_CREAM, DB_RED, WINDOW, DB_RED)
        with m.coarse():
            self._corners(m, (0.0, 0.45, 1.0), (foot, *bands), lambda turn, z: corner(0.5, z))
            self._walls(m, bands, colors)
            self._ends(m, (foot, *bands), (DB_SOLE, *colors))

    def _sides(self, m: Model) -> None:
        """Along both sides: the belt and the rain strip, the windows between the doors, the
        grille of the engines and the lettering."""
        if not keeping_fine():
            return
        reach = self.pitch * self.windows / 2
        with m.fine():
            for side in (1.0, -1.0):
                step = side * parts.LAYER
                v = side * self.width + step
                for u in self.lengths:
                    for z in ((self.sole, self.split), (self.split, self.belt[0])):
                        parts.plate(m, u, z, v, DB_RED)
                    for z in (self.belt, (self.rain, self.eave)):
                        parts.plate(m, u, z, v, DB_CREAM)
                for k in range(self.windows):
                    u = -reach + self.pitch * k
                    self._window(m, (u + 0.003, u + self.pitch - 0.003), v, step)
                for end in (1.0, -1.0):
                    self._doorway(m, _span(end, *self.door), v, step)
                for k in range(0 if self.trailer else 6):
                    grille = (0.1125 + 0.0045 * k, 0.1149 + 0.0045 * k)
                    parts.plate(m, (-0.0145, 0.0145), grille, v + step, shade(DB_RED, 0.4))
        with m.finest():
            self._lettering(m, reach - 0.012)

    def _window(self, m: Model, u: tuple[float, float], v: float, step: float) -> None:
        """One side window in its black seal, a bright rail across it under the pair of narrow
        panes that tilt open and a bar between the two."""
        low, high = self.glass
        _pane(m, v, u, (low, high), SEAL, 0.0035)
        pane = (u[0] + 0.0016, u[1] - 0.0016)
        _pane(m, v + step, pane, (low + 0.0016, high - 0.0016), WINDOW, 0.0025)
        rail, middle, bright = high - 0.0152, (u[0] + u[1]) / 2, shade(ALUMINIUM, 0.86)
        _glint(m, v + 2 * step, pane[0] + 0.004, (low + 0.006, rail - 0.0015))
        parts.plate(m, pane, (rail, rail + 0.0017), v + 2 * step, bright)
        bar = (middle - 0.0008, middle + 0.0008)
        parts.plate(m, bar, (rail, high - 0.0018), v + 2 * step, bright)

    def _doorway(self, m: Model, u: tuple[float, float], v: float, step: float) -> None:
        """A folding door: leaves with a tall narrow window in each, the belt running on over
        them, and a handle."""
        bottom, top = self.sole + 0.001, self.rain - 0.001
        low, high = self.glass
        _pane(m, v, u, (bottom, top), shade(DB_RED, 0.42))
        leaves = 4 if self.trailer else 2
        wide = (u[1] - u[0]) / leaves
        for k in range(leaves):
            a, b = u[0] + k * wide + 0.0007, u[0] + (k + 1) * wide - 0.0007
            for z in itertools.pairwise((bottom, self.split, self.belt[0], top - 0.0008)):
                parts.plate(m, (a, b), z, v + step, shade(DB_RED, 0.96))
            parts.plate(m, (a, b), self.belt, v + 2 * step, DB_CREAM)
            a, b = a + wide * 0.2, b - wide * 0.2
            _pane(m, v + 2 * step, (a, b), (low + 0.001, high + 0.0005), SEAL, 0.003)
            pane = (a + 0.0012, b - 0.0012)
            _pane(m, v + 3 * step, pane, (low + 0.0025, high - 0.001), WINDOW, 0.0022)
        handle = ((u[0] + u[1]) / 2 + 0.002, (u[0] + u[1]) / 2 + 0.005)
        _pane(m, v + 2 * step, handle, (0.128, 0.1405), ALUMINIUM)

    def _lettering(self, m: Model, door: float) -> None:
        """The class beside the doors, the railway's sign with the car's number under it, and
        what is written small along the sole bar."""
        surface, at = self.width + 2 * parts.LAYER, -0.07 if self.trailer else -0.0745
        faded = _mix(DB_CREAM, DB_RED, 0.4)
        for v in parts.both(surface):
            _pane(m, v, (at - 0.0145, at + 0.0145), (0.1105, 0.1315), faded, 0.0035)
            on = v + math.copysign(parts.LAYER, v)
            _pane(m, on, (at - 0.013, at + 0.013), (0.112, 0.13), DB_RED, 0.0025)
            for u in (-0.17, -0.06, 0.03, 0.12):
                parts.plate(m, (u - 0.006, u + 0.006), (0.0695, 0.0735), v, (196, 194, 188))
        number = "VS 98 114" if self.trailer else "VT 98 9514"
        _letters(m, number, (at, 0.0945), surface, faded, 0.0021)
        _letters(m, "DB", (at, 0.121), surface + 2 * parts.LAYER, faded, 0.002)
        for u in (door, -door):
            _letters(m, "2", (u, 0.129), surface, faded, 0.0022)

    def _front(self, m: Model, end: float) -> None:
        """One rounded end: the lamp in the brow of the roof over a cab, two windscreens either
        side of a red pillar, the lamps, the diamond and the horn's grille under the belt, and
        the buffers. The lamps are lit at the front of the train and red at its back."""
        cab = end > 0 or not self.trailer
        e, brow = end * self.end, self.eave + 0.01
        if cab:
            with m.polished(-1.0):
                shell = tuple(sorted((e - end * 0.01, e - end * 0.0005)))
                m.cylinder_along(shell, 0.0092, brow, DB_RED, ALUMINIUM, 16)
        out, middle = self.buffer
        for v in (out, -out):
            start = len(m.faces)
            for a, b, radius, color in (
                (-0.002, 0.012, 0.0105, GEAR),
                (0.012, 0.0205, 0.0065, SPRING),
                (0.0205, 0.025, 0.0165, GEAR),
            ):
                length = tuple(sorted((e + end * a, e + end * b)))
                m.cylinder_along(length, radius, middle, color, shade(STEEL, 0.8), 18)
            m.move(start, 0.0, v)
        if not keeping_fine():
            return
        w, step = self.flat, end * parts.LAYER
        u, (low, high) = e + step, self.glass
        lit = UNLIT if self.trailer or end < 0 else parts.LAMP
        with m.fine():
            if cab:
                parts.front_ring(m, u - end * 0.0005, brow, 0.0067, lit, 0.0, 16)
            for z, color in (
                ((self.foot, self.sole), DB_SOLE),
                ((self.sole, self.split), DB_RED),
                ((self.split, self.belt[0]), DB_RED),
                (self.belt, DB_CREAM),
                ((self.rain, self.eave), DB_CREAM),
            ):
                parts.front_plate(m, u, (-w, w), z, color)
            for side in (1.0, -1.0):
                seal, pane = _span(side, 0.002, w - 0.0012), _span(side, 0.004, w - 0.0032)
                _pane(m, u, seal, (low, high), SEAL, 0.0065, end)
                _pane(m, u + step, pane, (low + 0.002, high - 0.002), WINDOW, 0.0055, end)
                _glint(m, u + 2 * step, pane[0] + 0.006, (low + 0.018, high - 0.006), 0.007, end)
                at = (pane[0] + pane[1]) / 2
                wiper = [(at - 0.012, low + 0.001), (at + 0.008, low + 0.02)]
                _strand(m, u + 3 * step, end, wiper, 0.0016, SEAL)
                lamp = TAIL_LIT if self.trailer and end > 0 else lit
                parts.front_ring(m, u + step, 0.12, 0.0098, ALUMINIUM, side * 0.0415, 18)
                parts.front_ring(m, u + 2 * step, 0.12, 0.0072, lamp, side * 0.0415, 16)
                base = (side * out - 0.0125, side * out + 0.0125)
                _pane(m, u + step, base, (middle - 0.0125, middle + 0.0125), GEAR, 0.004, end)
            parts.front_ring(m, u + step, 0.116, 0.006, shade(DB_RED, 0.5), 0.0, 14)
            parts.front_ring(m, u + 2 * step, 0.116, 0.0042, shade(DB_RED, 0.75), 0.0, 12)
            for k, (size, color) in enumerate(((0.008, ALUMINIUM), (0.0053, SEAL))):
                if not self.trailer:
                    tall = size * 0.62
                    diamond = [(0.0, 0.1365 + tall), (size, 0.1365)]
                    diamond += [(0.0, 0.1365 - tall), (-size, 0.1365)]
                    _flat(m, u + (k + 1) * step, diamond, color, end)
            self._couplings(m, end)

    def _couplings(self, m: Model, end: float) -> None:
        """The hook with the screw coupling on it, the two pairs of air hoses and the cable for
        driving several cars together, hanging from its socket by a lamp."""
        e, foot, hose = end * self.end, self.foot + 0.001, (56, 52, 52)
        with m.polished(-1.0):
            hook = tuple(sorted((e, e + end * 0.014)))
            m.box(hook, (-0.005, 0.005), (0.079, 0.09), GEAR)
        _strand(m, e + end * 0.0146, end, [(0.0, 0.082), (0.0, 0.05)], 0.0075, SPRING)
        for v in (0.019, 0.027, -0.019, -0.027):
            _strand(m, e + end * 0.004, end, [(v, 0.09), (v, foot)], 0.0038, hose)
            loop = [(v, foot), (v * 0.94, 0.05), (v * 0.8, 0.046)]
            _strand(m, e + end * 0.004, end, loop, 0.0038, hose)
        v, at = -0.0495 * end, e + end * 0.0055
        socket = (v - 0.004, v + 0.004)
        _pane(m, e + end * 0.002, socket, (0.1045, 0.1115), shade(DB_RED, 0.6), 0.0, end)
        _strand(m, at, end, [(v, 0.1), (v * 1.02, 0.085), (v * 0.98, foot)], 0.004, hose)
        loop = [(v * 0.98, foot), (v * 0.9, 0.052), (v * 0.72, 0.046), (v * 0.6, 0.054)]
        _strand(m, at, end, loop, 0.004, hose)

    def _roof(self, m: Model) -> None:
        """The roof: red round its edges and over both ends, with the air slots in the edges,
        and sheets of two greys along its middle."""
        sheets, rim = (0.12, 0.35, 0.58), 0.7
        rows = (0.745, 0.775, 0.805, 0.835, 0.865, 0.895)

        def paint(u: float, share: float) -> RGB:
            if abs(u) < self.grey and share < rim:
                return shade(DB_ROOF, 0.86) if sum(share > s for s in sheets) % 2 else DB_ROOF
            slot = any(low < share < high for low, high in zip(rows[::2], rows[1::2], strict=True))
            if slot and any(abs(u - at) < 0.01 for at in self.slots):
                return shade(DB_RED, 0.35)
            return DB_RED

        across = (0.35, rim, 0.86, 0.96, 1.0)
        self._brow(m, self.grey - 0.003, across, paint)
        with m.coarse():
            self._cover(m, (-self.grey, self.grey), across, paint)
        with m.fine():
            edges = [at + reach for at in self.slots for reach in (-0.016, 0.016)]
            along = (-self.grey, *edges, self.grey)
            self._cover(m, along, (*sheets, rim, *rows, 0.95, 1.0), paint)
        self._roof_gear(m)

    def _roof_gear(self, m: Model) -> None:
        """The horn over the front cab, the ventilators behind it and the exhausts: two over the
        engines of the motor car, and one over its trailer's heater."""
        if not keeping_fine():
            return
        top, pale = self.top, (206, 204, 198)
        vents, stacks = (0.0895, 0.045, 0.0), ((-0.0405, 0.033), (-0.0895, -0.033))
        if self.trailer:
            vents, stacks = (0.108, 0.0667, 0.0222, -0.0222, -0.0667), ((-0.1408, 0.0),)
        with m.fine(), m.polished(-1.0):
            m.box((0.158, 0.172), (-0.006, 0.006), (top - 0.001, top + 0.004), shade(DB_ROOF, 0.6))
            m.cylinder_along((0.154, 0.178), 0.0058, top + 0.0085, pale, pale, 12)
            m.cylinder_along((0.178, 0.188), 0.0082, top + 0.0085, pale, SEAL, 14)
            for u in vents:
                m.cylinder_up(u, 0.0048, (top - 0.001, top + 0.0035), shade(DB_ROOF, 0.7), 10)
                m.cylinder_up(u, 0.0092, (top + 0.0035, top + 0.0055), pale, 14)
                m.cylinder_up(u, 0.0055, (top + 0.0055, top + 0.0072), pale, 10)
            for u, v in stacks:
                start = len(m.faces)
                m.cylinder_up(u, 0.0088, (top - 0.002, top + 0.011), shade(DB_ROOF, 0.62), 14)
                m.cylinder_up(u, 0.0105, (top + 0.004, top + 0.0055), shade(DB_ROOF, 0.8), 14)
                m.cylinder_up(u, 0.0062, (top + 0.011, top + 0.0116), SOOT, 12)
                m.move(start, 0.0, v)


# What the sign over a KiHa 40's front door says, "local train", in dots as GLYPHS has letters.
LOCAL_TRAIN: tuple[tuple[str, ...], ...] = (
    (".X...X.", "XXXXXXX", ".X.X.X.", "XXXXXXX", ".XXXXX.", ".X...X.", ".XXXXX."),
    ("X.XXXXX", ".X..XX.", "..XXXXX", "X.X.X.X", ".XXXXXX", ".XX.X.X", "X.XXXXX"),
)


@dataclass(frozen=True)
class KiHa40(Railcar):
    """Japanese National Railways' KiHa 40 of 1977, a diesel railcar for country lines that runs
    alone: a long steel body with a cab at each end, in the middle of each front a door through
    to the next car between two windscreens running on round the corners, over it the sign
    saying what train this is in a box rising out of the roof's edge, with a head lamp either
    side; ten windows a side in bright frames, each parted by a sash, and by each cab a sliding
    door and the crew's narrow one, where the foot of the walls is lower for the steps; on its
    roof a row of ventilators, the water tank in a rounded casing and the exhaust, and under its
    floor, between two bogies, the engine, its radiator and the tanks. All in "tarako", the
    brick vermilion named after cod roe, under a grey roof with grey skirts under the fronts."""

    half: float = 0.44
    # "KiHa" in katakana: "ki" for a diesel railcar and "ha" for the ordinary class.
    number: str = "\u30ad\u30cf40 2082"

    width = 0.085
    eave = 0.2445
    top = 0.268
    corner = (0.017, 0.015)
    rounding = (0.0, 0.0015, 0.006, 0.013, 0.022, 0.034)
    square = 3.2
    drawgear = 0.018
    # The foot of the walls under the cabs and the doors, and between them.
    foot = 0.07
    sole = 0.08
    # Where the ends are parted, so what stands out of them is painted over the part behind it.
    cuts = (0.07, 0.108, 0.164, 0.2255, 0.2445)
    screen = (0.171, 0.2175)
    glass = (0.15, 0.2175)
    door = (0.304, 0.346)
    crew = (0.3525, 0.3735)
    bogies = (0.285, -0.285)
    axle = 0.041
    wheel = 0.032
    # How far along the car the grey of its roof reaches, in so many sheets, and what shares of
    # the roof's width the box for the sign and the water tank take.
    grey = 0.372
    sheets = 15
    box = 0.4
    tank = 0.55

    @property
    def cab(self) -> float:
        """Where the walls' foot comes down for the doors, the cab beyond them."""
        return self.door[0] - 0.008

    @property
    def windows(self) -> list[tuple[float, float]]:
        """Where the side windows are, from the front: wide ones but for two narrow ones."""
        wide, narrow = 0.044, 0.0255
        widths = [narrow, *[wide] * 6, narrow, wide, wide]
        front, back = self.door[0] - 0.012, 0.036 - self.door[0]
        gap = (front - back - sum(widths)) / (len(widths) - 1)
        ends = itertools.accumulate(widths, lambda at, width: at - width - gap, initial=front)
        return [(end - width, end) for end, width in zip(ends, widths, strict=False)]

    @property
    def lengths(self) -> list[tuple[float, float]]:
        s, cab, panes = self.straight, self.cab, self.windows
        gaps = [(panes[k][0] + panes[k + 1][1]) / 2 for k in (6, 2)]
        return list(itertools.pairwise((-s, -cab, *gaps, cab, s)))

    def _sheet(self, k: float) -> float:
        """Where the grey roof's sheet `k` from the front begins, or with a half its middle: what
        stands on the roof stands on one sheet, so no other is painted over it."""
        return self.grey * (1 - 2 * k / self.sheets)

    def _running_gear(self, m: Model) -> None:
        """The frame in the shade under the walls, two bogies with coil springs, and between
        them the engine, the radiator behind its grille, boxes and an air tank."""
        cab, dark = self.cab, (0.058, self.sole)
        for k in range(10):
            m.panel((cab * (k / 5 - 1), cab * ((k + 1) / 5 - 1)), dark, 0.0775, FRAME)
        for end in (1.0, -1.0):
            m.panel(_span(end, cab, self.straight), (dark[0], self.foot), 0.0775, FRAME)
        for c in self.bogies:
            wheels = [c - self.axle, c + self.axle]
            m.wheels(wheels, self.wheel, UNDERFRAME, 0.064)
            for u in wheels:
                parts.disc_wheel(m, u, self.wheel, 0.064, UNDERFRAME)
            with m.polished(-1.0):
                parts.bogie_frame(m, c, self.axle + 0.032, 0.044, 0.077, GEAR)
        with m.coarse():
            m.box((-0.2, 0.2), (-0.07, 0.07), (0.034, 0.058), GEAR)
        if not keeping_fine():
            return
        with m.fine(), m.polished(-1.0):
            for side in (1.0, -1.0):
                out = _span(side, 0.05, 0.074)
                for u0, u1, low, tint in (
                    (-0.205, -0.165, 0.034, 1.5),
                    (-0.157, -0.095, 0.03, 0.9),
                    (-0.087, -0.052, 0.036, 1.9),
                    (-0.044, 0.014, 0.027, 0.55),
                    (0.022, 0.06, 0.034, 1.35),
                    (0.068, 0.092, 0.038, 1.9),
                    (0.1, 0.142, 0.03, 1.1),
                ):
                    _hung(m, (u0, u1), out, (low, 0.058), shade(GEAR, tint))
                for k in range(8):
                    u = -0.041 + 0.0068 * k
                    parts.plate(m, (u, u + 0.0035), (0.03, 0.056), side * 0.0746, GEAR)
                start = len(m.faces)
                m.cylinder_along((0.15, 0.208), 0.0095, 0.047, shade(GEAR, 1.5), GEAR, 12)
                m.move(start, 0.0, side * 0.064)
                start = len(m.faces)
                for u in (c + reach for c in self.bogies for reach in (-0.013, 0.013)):
                    m.cylinder_up(u, 0.0062, (0.03, 0.058), SPRING, 8)
                m.move(start, 0.0, side * 0.083)

    def _shell(self, m: Model) -> None:
        """The walls, their foot lower under the cabs and the doors, and the windscreens running
        on round the corners in bright frames."""
        body, foot, (low, high) = TARAKO, self.foot, self.screen

        def corner(turn: float, z: float) -> RGB:
            if not low < z < high:
                return body
            if not low + 0.002 < z < high - 0.002:
                return ALUMINIUM
            return shade(WINDOW, 1.6 if 0.3 < turn < 0.6 else 1.1)

        heights = (*self.cuts[:3], low, low + 0.002, high - 0.002, high, *self.cuts[3:])
        with m.fine():
            self._corners(m, (0.0, 0.3, 0.6, 0.85, 1.0), heights, corner)
            self._walls(m, (self.sole, self.eave), (body,))
            self._ends(m, self.cuts, (body,) * 4)
        with m.coarse():
            self._corners(m, (0.0, 0.5, 1.0), (foot, low, high, self.eave), corner)
            self._walls(m, (self.sole, *self.glass, self.eave), (body, WINDOW, body))
            self._ends(m, (foot, low, high, self.eave), (body, WINDOW, body))
        (d0, d1), (c0, c1), lip = self.door, self.crew, 0.001
        places = (self.cab, d0 - lip, d1 + lip, c0 - lip, c1 + lip, self.straight)
        for a, b in itertools.pairwise(places):
            for end in (1.0, -1.0):
                m.panel(_span(end, a, b), (foot, self.sole), self.width, body)

    def _sides(self, m: Model) -> None:
        """Along both sides: the windows between the cabs, the lavatory's frosted one on one
        side only, the plate with the train's destination, hatches and the car's number."""
        if not keeping_fine():
            return
        body, line = TARAKO, shade(TARAKO, 0.62)
        with m.fine():
            for side in (1.0, -1.0):
                step = side * parts.LAYER
                v = side * self.width + step
                for u in self.lengths:
                    for z in ((self.sole, self.cuts[1]), self.cuts[1:3]):
                        parts.plate(m, u, z, v, body)
                for u in self.windows:
                    self._window(m, u, v, step)
                for end in (1.0, -1.0):
                    self._cab_side(m, end, v, step)
                if side > 0:
                    _pane(m, v, (-0.292, -0.2745), (0.196, 0.2095), ALUMINIUM, 0.004)
                    frosted = (186, 198, 200)
                    _pane(m, v + step, (-0.2905, -0.276), (0.1975, 0.208), frosted, 0.003)
                _pane(m, v, (0.035, 0.062), (0.1335, 0.1435), (236, 236, 230))
                parts.plate(m, (0.038, 0.059), (0.1375, 0.1395), v + step, (60, 62, 70))
                for u in (0.12, -0.16, -0.245):
                    _pane(m, v, (u, u + 0.014), (0.098, 0.109), line)
                    _pane(m, v + step, (u + 0.0008, u + 0.0132), (0.0988, 0.1082), body)
        with m.finest():
            surface, faded = self.width + 2 * parts.LAYER, _mix(parts.BRIGHT, body, 0.25)
            _letters(m, self.number, (-0.045, 0.117), surface, faded, 0.0022)

    def _window(self, m: Model, u: tuple[float, float], v: float, step: float) -> None:
        """One side window in its bright frame, a sash across its middle."""
        low, high = self.glass
        pane, middle = (u[0] + 0.0018, u[1] - 0.0018), (low + high) / 2 + 0.002
        _pane(m, v, u, (low, high), ALUMINIUM, 0.003)
        _pane(m, v + step, pane, (low + 0.0018, high - 0.0018), WINDOW, 0.0022)
        streak = 0.006 if u[1] - u[0] > 0.03 else 0.0035
        for z in ((low + 0.005, middle - 0.003), (middle + 0.003, high - 0.005)):
            _glint(m, v + 2 * step, pane[0] + 0.004, z, streak)
        _edging(m, v + 2 * step, u, (low, high), ALUMINIUM, 0.003)
        sash = (middle - 0.0008, middle + 0.0008)
        parts.plate(m, pane, sash, v + 2 * step, shade(ALUMINIUM, 0.72))

    def _cab_side(self, m: Model, end: float, v: float, step: float) -> None:
        """The side of a cab: the end of the windscreen, a tall little window, the crew's door
        between the rails they climb in by, and the sliding door behind it."""
        body, line, dark = TARAKO, shade(TARAKO, 0.62), shade(TARAKO, 0.42)
        (low, high), s, (c0, c1) = self.screen, self.straight, self.crew
        parts.plate(m, _span(end, s - 0.0105, s), (low, high), v, ALUMINIUM)
        pane = _span(end, s - 0.0088, s)
        parts.plate(m, pane, (low + 0.002, high - 0.002), v + step, WINDOW)
        _pane(m, v, _span(end, 0.3785, 0.3885), (0.165, 0.2175), ALUMINIUM, 0.0035)
        _pane(m, v + step, _span(end, 0.38, 0.387), (0.1668, 0.2157), WINDOW, 0.0028)
        for u in (c0 - 0.0028, c1 + 0.0028):
            parts.plate(m, _span(end, u - 0.0008, u + 0.0008), (0.1, 0.2), v, line)
        foot, lintel = self.foot + 0.0006, 0.224
        for (a, b), inset, sill, handle, tread in (
            (self.crew, 0.004, 0.168, 0.003, line),
            (self.door, 0.0085, 0.1655, 0.004, ALUMINIUM),
        ):
            for z in itertools.pairwise((foot, self.sole, *self.cuts[1:3], lintel)):
                parts.plate(m, _span(end, a, b), z, v, dark)
                leaf = _span(end, a + 0.0011, b - 0.0011)
                parts.plate(m, leaf, z, v + step, shade(body, 0.95))
            on = v + 2 * step
            parts.plate(m, _span(end, a, b), (lintel - 0.0012, lintel), on, dark)
            parts.plate(m, _span(end, a, b), (foot, foot + 0.0024), on, tread)
            grip = _span(end, a + handle, a + handle + 0.0021)
            parts.plate(m, grip, (0.134, 0.142), on, parts.BRIGHT)
            a, b = a + inset, b - inset
            _pane(m, on, _span(end, a, b), (sill, 0.2165), SEAL, 0.003)
            pane = _span(end, a + 0.0014, b - 0.0014)
            _pane(m, on + step, pane, (sill + 0.0016, 0.215), WINDOW, 0.002)

    def _front(self, m: Model, end: float) -> None:
        """One front: the head lamps, the box for the sign, the skirt with the coupler and the
        snow plough under it, the windscreens either side of the door, the tail lamps over the
        lids of the whistles, and cables hanging from their sockets. In front the head lamps are
        lit, at the back the tail lamps."""
        e, body, lamps = end * self.end, TARAKO, (0.0585, 0.2352)
        shell = tuple(sorted((e, e + end * 0.0045)))
        for side in (1.0, -1.0):
            start = len(m.faces)
            m.cylinder_along(shell, 0.0093, lamps[1], shade(body, 0.8), ALUMINIUM, 18)
            m.move(start, 0.0, side * lamps[0])
        self._sign_box(m, end)
        with m.polished(-1.0):
            skirt = tuple(sorted((e - end * 0.018, e - end * 0.003)))
            for side in (1.0, -1.0):
                _hung(m, skirt, _span(side, 0.05, 0.0815), (0.034, self.foot), JNR_SKIRT)
            plough = tuple(sorted((e - end * 0.018, e - end * 0.012)))
            m.box(plough, (-0.078, 0.078), (0.018, 0.042), shade(GEAR, 0.75))
            parts.coupler(m, e - end * 0.012, 0.056)
        if not keeping_fine():
            return
        step, line = end * parts.LAYER, shade(body, 0.62)
        u, w, (low, high) = e + step, self.flat, self.screen
        head, tail = (parts.LAMP, (132, 26, 26)) if end > 0 else (UNLIT, (232, 34, 34))
        with m.fine():
            for side in (1.0, -1.0):
                parts.front_ring(m, shell[end > 0] + step, lamps[1], 0.0074, head, side * lamps[0])
                parts.front_plate(m, u, _span(side, 0.031, w), (low, high), ALUMINIUM)
                pane = (low + 0.002, high - 0.002)
                parts.front_plate(m, u + step, _span(side, 0.033, w), pane, WINDOW)
                _glint(
                    m,
                    u + 2 * step,
                    0.038 if side > 0 else -0.055,
                    (low + 0.01, high - 0.006),
                    end=end,
                )
                post = _span(side, 0.0592, 0.0606)
                parts.front_plate(m, u + 2 * step, post, pane, ALUMINIUM)
                wiper = [(side * 0.05, low - 0.001), (side * 0.04, low + 0.02)]
                _strand(m, u + 3 * step, end, wiper, 0.0015, parts.BRIGHT)
                parts.front_plate(m, u, _span(side, 0.036, 0.064), (0.1655, 0.1668), line)
                v = side * 0.0525
                parts.front_ring(m, u, 0.1415, 0.0088, shade(body, 0.8), v, 16)
                parts.front_ring(m, u + step, 0.1415, 0.0062, tail, v, 14)
                parts.front_ring(m, u, 0.1215, 0.0078, line, v, 16)
                parts.front_ring(m, u + step, 0.1215, 0.0064, shade(body, 0.88), v, 14)
                parts.front_plate(m, u + 2 * step, (v - 0.0053, v + 0.0053), (0.1208, 0.1222), line)
                socket = _span(side, 0.033, 0.047)
                parts.front_plate(m, u, socket, (0.0855, 0.0985), shade(body, 0.42))
                for v in (0.037, 0.043):
                    parts.front_ring(m, u + step, 0.092, 0.0026, parts.BRIGHT, side * v, 10)
                at, foot = u + 4 * step, (side * 0.0365, self.foot + 0.001)
                _strand(m, at, end, [(side * 0.037, 0.091), foot], 0.0036, SEAL)
                loop = [foot, (side * 0.033, 0.054), (side * 0.026, 0.047), (side * 0.018, 0.05)]
                _strand(m, at, end, loop, 0.0036, SEAL)
            self._gangway(m, end)
            self._sign(m, end)

    def _gangway(self, m: Model, end: float) -> None:
        """The door in the middle of a front, the plate to step over on folded up at its foot,
        and in front the bellows folded back in their frame round it."""
        step = end * parts.LAYER
        u, line = end * self.end + step, shade(TARAKO, 0.62)
        heights = list(itertools.pairwise((0.0725, *self.cuts[1:3], 0.2225)))
        for z in heights:
            for k, (reach, tint) in enumerate(((0.0225, 0.62), (0.0195, 0.42), (0.0184, 0.95))):
                parts.front_plate(m, u + k * step, (-reach, reach), z, shade(TARAKO, tint))
        on = u + 3 * step
        _pane(m, on, (-0.0125, 0.0125), (0.1735, 0.2145), SEAL, 0.004, end)
        _pane(m, on + step, (-0.011, 0.011), (0.175, 0.213), WINDOW, 0.0032, end)
        _glint(m, on + 2 * step, -0.0075, (0.187, 0.208), 0.0035, end)
        _pane(m, on, (-0.0155, -0.0105), (0.137, 0.1395), parts.BRIGHT, end=end)
        _pane(m, on, (-0.0135, 0.0135), (0.075, 0.0875), line, 0.004, end)
        if end < 0:
            return
        frame, rubber = (self.end, self.end + 0.0058), (58, 58, 62)
        with m.polished(-1.0):
            for side in (1.0, -1.0):
                for z in heights:
                    m.box(frame, _span(side, 0.0225, 0.0285), z, rubber)
            m.box(frame, (-0.0225, 0.0225), (0.2165, 0.2225), rubber)

    def _sign_box(self, m: Model, end: float) -> None:
        """The box for the sign over a front's door, rising out of the roof's rounded edge and
        running back into it."""
        if m.skipping:
            return
        e, reach = end * self.end, self.flat * self.box
        low, high = self.cuts[3], self.top - 0.0065
        front = [(e, -reach, low), (e, reach, low), (e, reach, high), (e, -reach, high)]
        m.faces.append(Face(front, TARAKO, (end, 0.0, 0.0)))
        deep = self.rounding[-1]
        rise = self._on_roof(self.end - deep, self.box)[2] - high
        with m.polished(-1.0):
            for backs in itertools.pairwise(self.rounding):
                tops = [high + rise * back / deep for back in backs]
                rims = []
                for side in (1.0, -1.0):
                    feet = [
                        self._on_roof(end * (self.end - back), side * self.box) for back in backs
                    ]
                    heads = [(u, v, z) for (u, v, _), z in zip(feet, tops, strict=True)]
                    wall = [*feet, *reversed(heads)]
                    out = _outward(wall, (feet[0][0], 0.0, feet[0][2]))
                    m.faces.append(Face(wall, TARAKO, out))
                    rims.append(heads)
                lid = [*rims[0], *reversed(rims[1])]
                m.faces.append(Face(lid, shade(TARAKO, 0.9), _outward(lid, (e, 0.0, 0.0))))

    def _sign(self, m: Model, end: float) -> None:
        """The sign in its box, white on dark blue, reading from the left as one sees it who
        stands before this front."""
        step, dot = end * parts.LAYER, 0.0021
        u = end * self.end + step
        _pane(m, u, (-0.0238, 0.0238), (0.2325, 0.2555), shade(TARAKO, 0.55), 0.002, end)
        _pane(m, u + step, (-0.0225, 0.0225), (0.2338, 0.2542), (30, 34, 48), 0.0015, end)
        for k, rows in enumerate(LOCAL_TRAIN):
            for (r, row), c in itertools.product(enumerate(rows), range(7)):
                if row[c] == "X":
                    v, z = -end * ((k - 0.5) * 0.02 + (c - 3) * dot), 0.244 + (3 - r) * dot
                    across, up = (v - dot / 2, v + dot / 2), (z - dot / 2, z + dot / 2)
                    parts.front_plate(m, u + 2 * step, across, up, parts.BRIGHT)

    def _roof(self, m: Model) -> None:
        """The roof: grey between its gutters, the walls' vermilion running up to them and over
        both fronts, where it is left open for the sign's box."""

        def paint(u: float, share: float) -> RGB | None:
            if share < self.box and abs(u) > self.end - self.rounding[-1]:
                return None
            if abs(u) > self.grey or share > 0.9:
                return TARAKO if share > 0.96 else shade(TARAKO, 0.9)
            return shade(JNR_GREY, 0.55) if share > 0.88 else JNR_GREY

        across = (self.box, self.tank, 0.75, 0.88, 0.9, 0.96, 0.99, 1.0)
        self._brow(m, self.grey, across, paint)
        self._cover(m, tuple(self._sheet(k) for k in range(self.sheets, -1, -1)), across, paint)
        self._roof_gear(m)

    def _roof_gear(self, m: Model) -> None:
        """The water tank in its rounded casing, five ventilators with slats down their sides,
        the exhaust at the back and the whistle's cover in front."""
        top, case = self.top, shade(JNR_GREY, 1.22)
        shape = _cab_section(self.width * self.tank, top + 0.023, top - 0.004, 0.015, 0.012)
        places = (self._sheet(13) + 0.004, self._sheet(12), self._sheet(11) - 0.004)
        with m.polished(-0.85):
            _loft(m, [(u, shape) for u in places], lambda span, part: case, 0.05)
            for u, out in ((places[0], -1.0), (places[-1], 1.0)):
                m.faces.append(Face([(u, v, z) for v, z in shape], case, (out, 0.0, 0.0)))
        if not keeping_fine():
            return
        with m.fine(), m.polished(-1.0):
            for u in (self._sheet(k + 0.5) for k in (1, 3, 5, 7, 9)):
                base, lid = (top - 0.003, top + 0.0085), (top + 0.0085, top + 0.0105)
                m.box((u - 0.0155, u + 0.0155), (-0.029, 0.029), base, (62, 62, 66))
                m.box((u - 0.017, u + 0.017), (-0.031, 0.031), lid, shade(JNR_GREY, 1.06))
                for k in range(4):
                    slat = (u - 0.0125 + 0.0073 * k, u - 0.0095 + 0.0073 * k)
                    for v in parts.both(0.0296):
                        parts.plate(m, slat, (top - 0.001, top + 0.0075), v, JNR_GREY)
            stack, whistle = self._sheet(14.5), self._sheet(0.5)
            m.cylinder_up(stack, 0.0062, (top - 0.002, top + 0.009), shade(JNR_GREY, 0.6), 12)
            m.cylinder_up(stack, 0.0042, (top + 0.009, top + 0.0096), SOOT, 10)
            start = len(m.faces)
            m.cylinder_up(whistle, 0.005, (top - 0.004, top + 0.004), shade(JNR_GREY, 0.7), 12)
            m.cylinder_up(whistle, 0.0036, (top + 0.004, top + 0.019), (176, 180, 184), 12)
            m.move(start, 0.0, 0.034)


@dataclass(frozen=True)
class Turned:
    """An engine turned to face backwards, like the second unit of a pair coupled back to back."""

    unit: Unit | Railcar | HighSpeed | SudEst | Transrapid | Shinkansen | ShenSection

    @property
    def half(self) -> float:
        return self.unit.half

    def model(self) -> Model:
        return _turned_round(self.unit.model())


def _turned_round(model: Model) -> Model:
    """A model turned round to face the other way along the track."""
    m = Model()
    m.faces = [
        replace(
            face,
            corners=[(-u, -v, z) for u, v, z in face.corners],
            normal=(-face.normal[0], -face.normal[1], face.normal[2]),
        )
        for face in model.faces
    ]
    return m


SM42_GREEN: RGB = (34, 122, 98)
SM42_ORANGE: RGB = (236, 132, 58)
SM42_YELLOW: RGB = (238, 196, 36)
SM42_NAVY: RGB = (32, 48, 96)
SM42_SLATE: RGB = (78, 88, 104)
SM42_FRAME: RGB = (52, 54, 58)
SM42_BEAM: RGB = (222, 88, 40)
BADGE: RGB = (206, 212, 220)


@dataclass(frozen=True)
class Livery:
    """How a diesel shunter is painted: its body and roofs, the `stripe` along its sides and the
    `chevrons` on its hood ends, one V or two under a band across the top, or as yellow ones
    were painted a `band` along the top of the hoods sweeping down by the cab instead of a
    stripe; whether the maker's winged `badge` is on the hood ends, and the `number` on its cab."""

    body: RGB
    roof: RGB
    stripe: RGB
    chevrons: int
    band: bool
    badge: bool
    number: str


SM42_LIVERIES: dict[str, Livery] = {
    "green": Livery(SM42_GREEN, shade(SM42_GREEN, 0.86), SM42_ORANGE, 2, False, True, "SM42-406"),
    "yellow": Livery(SM42_YELLOW, SM42_SLATE, SM42_NAVY, 1, True, False, "SM42-637"),
}


def _chevron(
    m: Model, end: float, half: float, top: float, bottom: float, thick: float, color: RGB
) -> None:
    """A V painted on an end at `end`, facing out: its arms from `half` either side of the middle
    at `top` down to a point at `bottom`, `thick` deep."""
    if not keeping_fine():
        return
    out = 1.0 if end > 0 else -1.0
    u = end + out * parts.LAYER
    points = [
        (-half, top),
        (0.0, bottom),
        (half, top),
        (half, top - thick),
        (0.0, bottom - thick),
        (-half, top - thick),
    ]
    with m.fine():
        m.faces.append(Face([(u, v, z) for v, z in points], color, (out, 0.0, 0.0)))


RAIL_BLUE: RGB = (24, 90, 128)
WASP_YELLOW: RGB = (250, 208, 54)
WASP_BLACK: RGB = (32, 32, 36)
CLASS08_ROOF: RGB = (86, 90, 94)
CLASS08_FRAME: RGB = (46, 47, 51)
CLASS08_FAN: RGB = (70, 88, 98)
CLASS08_PLATE: RGB = (58, 64, 70)
CANTRAIL_ORANGE: RGB = (226, 98, 40)
HOSE_BLUE: RGB = (150, 188, 206)


def _wasp(
    m: Model,
    u: float,
    outline: list[tuple[float, float]],
    point: float,
    out: float,
    width: float = 0.0155,
) -> None:
    """A panel at `u` facing along the track the way `out` says, its `outline` (v, z) points and
    convex, in yellow with black stripes `width` deep running down and out from the middle, so
    they meet in upturned Vs, one of them with its point at height `point`; panels given the same
    `point` carry on each other's stripes."""
    if m.skipping:
        return
    m.faces.append(Face([(u, v, z) for v, z in outline], WASP_YELLOW, (out, 0.0, 0.0)))
    if not keeping_fine():
        return
    reach = [z + abs(v) for v, z in outline]
    first = math.floor((point - max(reach)) / (2 * width))
    last = math.ceil((point - min(z for _, z in outline)) / (2 * width))
    with m.fine():
        for side in (1.0, -1.0):
            half = _clip(outline, lambda p, s=side: s * p[0])
            if len(half) < 3:
                continue
            for k in range(first, last + 1):
                top = point - 2 * k * width
                stripe = _clip(half, lambda p, s=side, t=top: t - p[1] - s * p[0])
                stripe = _clip(stripe, lambda p, s=side, t=top: p[1] + s * p[0] - t + width)
                if len(stripe) > 2:
                    corners = [(u + out * parts.LAYER, v, z) for v, z in stripe]
                    m.faces.append(Face(corners, WASP_BLACK, (out, 0.0, 0.0)))


def _double_arrow(m: Model, at: tuple[float, float], v: float, width: float, color: RGB) -> None:
    """British Rail's double arrow of 1965 on both sides of the model `v` out, centred at `at`
    (u, z): two lines across and between and beyond them one zigzag, its upper arrow pointing
    right on each side."""
    if not keeping_fine():
        return
    middle, height = at
    dot = width / 62
    thick = 6.4 * dot
    lines = (
        ((0.0, 12.4), (62.0, 12.4)),
        ((0.0, 26.6), (62.0, 26.6)),
        ((21.0, 0.0), (46.0, 12.4)),
        ((46.0, 12.4), (16.0, 26.6)),
        ((16.0, 26.6), (41.0, 39.0)),
    )
    with m.fine():
        for side in (1.0, -1.0):
            for ends in lines:
                a, b = (
                    (middle + side * (x - 31) * dot, height + (19.5 - y) * dot) for x, y in ends
                )
                parts.bar(m, a, b, thick, side * v, color)


@dataclass(frozen=True)
class Class08:
    """A British Railways Class 08 diesel shunter of 1952, after 08 920: six coupled wheels inside
    black outside frames, their cranks and yellow coupling rods outside them under leaf springs;
    a bonnet as tall as the cab but narrower, with the radiator's slatted doors standing out of
    its front, engine room doors and grilles along it and a ladder up its side; the battery and
    tool boxes along the running plate beside it, and at the back a wide cab with an arched roof.
    Rail Blue with the double arrow, red buffer beams, white handrails and steps at the corners,
    and yellow and black wasp stripes on both ends."""

    half: float = 0.3
    number: str = "08 920"

    plate = 0.272
    deck = 0.106
    width = 0.097
    hood = 0.078
    cab = -0.166
    frame = 0.231
    eave = 0.2385
    crown = 0.283
    cab_crown = 0.289
    wheels = (0.1, -0.02, -0.14)
    wheel = 0.048
    radiator = (0.053, 0.136, 0.262)
    # The bonnet's side in panels, each from `u` to `u` and from the top of what stands before it.
    panels = (
        (-0.166, -0.114, 0.18),
        (-0.114, -0.05, 0.106),
        (-0.05, 0.046, 0.152),
        (0.046, 0.151, 0.162),
        (0.151, 0.197, 0.106),
    )

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._running_gear(m)
        self._platform(m)
        self._bonnet(m)
        self._boxes(m)
        self._radiator(m)
        self._cab(m)
        for end in (1.0, -1.0):
            self._buffer_beam(m, end)
        self._steps(m)
        if keeping_fine():
            with m.finest():
                self._finest(m)
        return m

    def _running_gear(self, m: Model) -> None:
        """Spoked wheels under deep outside frames with an axle box and a leaf spring over each,
        the cranks outside them with their balance weights, and the jointed coupling rods."""
        r, black = self.wheel, CLASS08_FRAME
        _boxes_along(m, (-0.24, 0.24), (-0.058, 0.058), (0.03, 0.094), shade(black, 0.6), 0.06)
        m.wheels(list(self.wheels), r, BLACK_IRON, 0.075)
        for u in self.wheels:
            parts.spoked_wheel(m, u, r, 0.075, shade(BLACK_IRON, 1.35), spokes=12)
        for side in (1.0, -1.0):
            plate = tuple(sorted((side * 0.089, side * 0.0925)))
            _boxes_along(m, (-0.208, 0.168), plate, (0.066, 0.097), black, 0.126)
            for u in self.wheels:
                m.box((u - 0.0165, u + 0.0165), plate, (0.036, 0.066), black)
        if not keeping_fine():
            return
        pin = (0.0155, r + 0.0125)
        with m.fine():
            for side in (1.0, -1.0):
                at = side * (0.0925 + parts.LAYER)
                for u in self.wheels:
                    for k in range(6):
                        reach, z = 0.044 - 0.0058 * k, 0.0925 - 0.0038 * k
                        leaf = shade(black, 2.1 if k % 2 else 1.4)
                        parts.plate(m, (u - reach, u + reach), (z - 0.0034, z), at, leaf)
                    box = tuple(sorted((side * 0.0925, side * 0.0965)))
                    m.box((u - 0.012, u + 0.012), box, (0.036, 0.0645), shade(black, 1.25))
                crank = tuple(sorted((side * 0.0965, side * 0.1)))
                rod = tuple(sorted((side * 0.1, side * 0.1035)))
                for u in self.wheels:
                    m.cylinder_across(u, 0.0135, r, crank, black, shade(black, 1.5), 16)
                    m.cylinder_across(u + pin[0], 0.0085, pin[1], rod, WASP_YELLOW, WASP_YELLOW, 14)
                    knuckle = side * (0.1035 + parts.LAYER)
                    parts.ring(m, u + pin[0], pin[1], 0.0038, knuckle, shade(black, 1.4), 10)
                for back, front in itertools.pairwise(sorted(self.wheels)):
                    span = (back + pin[0], front + pin[0])
                    m.box(span, rod, (pin[1] - 0.0036, pin[1] + 0.0036), WASP_YELLOW)
                brake = [(-0.2, side * 0.088, 0.018), (0.16, side * 0.088, 0.018)]
                parts.pipe(m, brake, 0.0022, shade(black, 1.3))
                for u in self.wheels:
                    block = tuple(sorted((side * 0.07, side * 0.086)))
                    m.box((u - r - 0.009, u - r + 0.002), block, (0.018, 0.06), shade(black, 1.2))

    def _platform(self, m: Model) -> None:
        """The running plate beside the bonnet and round its front, its edge painted blue."""
        deck, w, hood, reach = self.deck, self.width, self.hood, self.plate - 0.01
        up = (0.0, 0.0, 1.0)
        with m.polished(-1.0):
            for k in range(11):
                a, b = (reach * (2 * j / 11 - 1) for j in (k, k + 1))
                low = deck - 0.0095
                for side in (1.0, -1.0):
                    edge = [(a, low), (b, low), (b, deck), (a, deck)]
                    corners = [(u, side * w, z) for u, z in edge]
                    m.faces.append(Face(corners, RAIL_BLUE, (0.0, side, 0.0)))
                    if b > self.cab:
                        strip = [(max(a, self.cab), hood), (b, hood), (b, w), (max(a, self.cab), w)]
                        corners = [(u, side * v, deck) for u, v in strip]
                        m.faces.append(Face(corners, CLASS08_PLATE, up))
            front = [(self.frame, -hood), (reach, -hood), (reach, hood), (self.frame, hood)]
            m.faces.append(Face([(u, v, deck) for u, v in front], CLASS08_PLATE, up))

    def _bonnet(self, m: Model) -> None:
        """The bonnet: its sides in panels with the grilles by the cab, the engine room's doors
        with white handles, the double arrow and the ladder; its arched top with raised ribs,
        the radiator fan's housing and the exhaust; a long white handrail under its eaves."""
        w, eave, blue = self.hood, self.eave, RAIL_BLUE
        split = 0.16
        for a, b, low in self.panels:
            heights = [low, eave] if low > self.deck else [low, split, eave]
            for z0, z1 in itertools.pairwise(heights):
                m.panel((a, b), (z0, z1), w, blue)
        arch = _arch(w, eave, self.crown, 2.5, 14)
        ribs = [(u - 0.0032, u + 0.0032) for u in (-0.05, 0.046, 0.151)]
        fan, stack, top = (0.164, 0.218), 0.098, self.crown
        cuts = (*(at for rib in ribs for at in rib), *fan, stack - 0.01, stack + 0.01)
        _roof_sheet(m, (self.cab, self.frame - 0.004), arch, blue, cuts=cuts)
        raised = _arch(w + 0.002, eave, top + 0.0035, 2.5, 14)
        for rib in ribs:
            _roof_sheet(m, rib, raised, shade(blue, 1.12), thick=0.003)
        m.box(fan, (-0.034, 0.034), (top - 0.004, top + 0.011), CLASS08_FAN)
        parts.stack(m, stack, (top - 0.002, top + 0.012), 0.0085, CLASS08_FRAME)
        side, dark = w + parts.LAYER, shade(blue, 0.55)
        mesh = shade(CLASS08_FRAME, 1.7)
        for z in ((0.1135, 0.1555), (0.168, 0.2315)):
            with m.coarse():
                m.panel((-0.1105, -0.0535), z, side, CLASS08_FRAME)
            for u in ((-0.1105, -0.0835), (-0.0805, -0.0535)):
                with m.fine():
                    m.panel(u, z, side, shade(CLASS08_FRAME, 0.7))
                parts.lines(m, u, z, side + parts.LAYER, mesh, 5)
                parts.lines(m, u, z, side + parts.LAYER, mesh, 3, upright=True)
        _double_arrow(m, (-0.0255, 0.198), side + parts.LAYER, 0.041, parts.BRIGHT)
        if not keeping_fine():
            return
        with m.fine():
            for k in range(6):
                at = fan[0] + 0.005 + k * 0.0081
                slot = (at, at + 0.0038)
                parts.roof_plate(m, slot, (-0.029, 0.029), top + 0.0116, CLASS08_FRAME)
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                parts.plate(m, (self.cab, 0.197), (0.2345, 0.2372), v, CANTRAIL_ORANGE)
                for u, low in ((-0.002, 0.154), (0.0985, 0.164), (0.046, 0.164), (0.151, 0.164)):
                    parts.plate(m, (u - 0.0011, u + 0.0011), (low, 0.2335), v, dark)
                handles = ((0.006, 0.2), (0.038, 0.2), (0.09, 0.2), (0.107, 0.2), (0.143, 0.2))
                for u, z in handles:
                    grip = (u - 0.0014, u + 0.0014)
                    parts.plate(m, grip, (z - 0.009, z + 0.009), v + out * 0.003, parts.BRIGHT)
                ladder = v + out * 0.0045
                for u in (0.163, 0.1845):
                    for z in ((0.108, split), (split, 0.236)):
                        parts.plate(m, (u - 0.0014, u + 0.0014), z, ladder, parts.BRIGHT)
                for k in range(8):
                    z = 0.1135 + 0.0157 * k
                    parts.plate(m, (0.163, 0.1845), (z, z + 0.0026), ladder, parts.BRIGHT)
                rail = out * (w + 0.0085)
                parts.pipe(m, [(-0.046, rail, 0.229), (0.146, rail, 0.229)], 0.0021, parts.BRIGHT)
                stem = tuple(sorted((out * w, rail)))
                for u in (-0.044, 0.018, 0.082, 0.144):
                    m.cylinder_across(u, 0.0017, 0.229, stem, parts.BRIGHT, parts.BRIGHT, 6)

    def _boxes(self, m: Model) -> None:
        """What stands on the running plate beside the bonnet: the tall fuel tank by the cab with
        its gauge and round cover, the tool box and the louvred battery box, the fronts of the
        tank and the battery box striped like the ends."""
        deck, w, blue = self.deck, self.hood, RAIL_BLUE
        flush, inset = self.width, 0.0945
        dark = shade(blue, 0.55)
        tank, tool, battery = (-0.166, -0.114), (-0.05, 0.0455), (0.0465, 0.151)
        for side in (1.0, -1.0):
            for (a, b), reach, low, high in (
                (tank, flush, 0.18, 0.192),
                (tool, inset, 0.152, 0.152),
                (battery, inset, 0.162, 0.162),
            ):
                profile = [(w, deck), (reach, deck), (reach, low), (w, high)]
                outer = [(a, deck), (b, deck), (b, low), (a, low)]
                m.faces.append(
                    Face([(u, side * reach, z) for u, z in outer], blue, (0.0, side, 0.0))
                )
                lid = [(a, w, high), (b, w, high), (b, reach, low), (a, reach, low)]
                slant = math.hypot(high - low, reach - w)
                normal = (0.0, side * (high - low) / slant, (reach - w) / slant)
                m.faces.append(Face([(u, side * v, z) for u, v, z in lid], blue, normal))
                for u, out in ((a, -1.0), (b, 1.0)):
                    m.faces.append(
                        Face([(u, side * v, z) for v, z in profile], blue, (out, 0.0, 0.0))
                    )
        if not keeping_fine():
            return
        with m.fine():
            for out in (1.0, -1.0):
                v = out * (flush + parts.LAYER)
                gauge = (tank[0] + tank[1]) / 2 + 0.006
                over = v + out * parts.LAYER
                parts.ring(m, gauge, 0.167, 0.0078, v, SEAL, 14)
                parts.ring(m, gauge, 0.167, 0.0058, over, LAMP_WHITE, 14)
                needle = over + out * parts.LAYER
                parts.bar(m, (gauge, 0.167), (gauge + 0.0035, 0.1705), 0.0016, needle, LINING_RED)
                parts.ring(m, gauge - 0.008, 0.126, 0.0128, v, dark, 16)
                parts.ring(m, gauge - 0.008, 0.126, 0.0108, over, shade(blue, 0.9), 16)
                v = out * (inset + parts.LAYER)
                parts.plate(m, (tool[0] + 0.004, tool[1] - 0.004), (0.145, 0.1465), v, dark)
                middle = (battery[0] + battery[1]) / 2
                parts.plate(m, (middle - 0.0011, middle + 0.0011), (0.11, 0.158), v, dark)
                for u in (middle - 0.027, middle + 0.025):
                    for k in range(4):
                        z = 0.122 + 0.0055 * k
                        parts.plate(m, (u - 0.015, u + 0.015), (z, z + 0.0026), v, dark)
                    parts.ring(m, u, 0.152, 0.003, v, dark, 8)
                for u, reach, low, high in (
                    (tank[1], flush, 0.18, 0.192),
                    (battery[1], inset, 0.162, 0.162),
                ):
                    end = [
                        (out * w, deck),
                        (out * reach, deck),
                        (out * reach, low),
                        (out * w, high),
                    ]
                    _wasp(m, u + parts.LAYER, end, 0.3, 1.0, 0.0115)

    def _radiator(self, m: Model) -> None:
        """The radiator end: the bonnet's front framed in wasp stripes, carried round onto its
        sides over yellow grilles, and the radiator's two slatted doors standing out of it."""
        w, f, deck = self.hood, self.frame, self.deck
        half, low, high = self.radiator
        point = self.crown - 0.006
        outline = [*_arch(w, self.eave, self.crown, 2.5, 14), (-w, deck), (w, deck)]
        above = _clip(outline, lambda p: p[1] - high)
        below = _clip(outline, lambda p: low - p[1])
        between = _clip(_clip(outline, lambda p: high - p[1]), lambda p: p[1] - low)
        _wasp(m, f, above, point, 1.0)
        _wasp(m, f, below, point, 1.0)
        for side in (1.0, -1.0):
            _wasp(m, f, _clip(between, lambda p, s=side: s * p[0] - half), point, 1.0)
        front = f + 0.028
        with m.polished(-1.0):
            m.box((f, front), (-half, half), (low, high), WASP_YELLOW)
        for z0, z1 in ((deck, 0.16), (0.16, self.eave)):
            m.panel((0.197, f), (z0, z1), w, WASP_YELLOW)
        if not keeping_fine():
            return
        slot = (74, 60, 34)
        with m.fine():
            for side in (1.0, -1.0):
                inner, outer, tall = 0.0035, half - 0.004, (low + 0.006, high - 0.006)
                core = tuple(sorted((side * inner, side * outer)))
                parts.front_plate(m, front + parts.LAYER, core, tall, slot)
                for k in range(1, 6):
                    a = inner + (outer - inner) * k / 6
                    slat = tuple(sorted((side * (a - 0.0011), side * (a + 0.0011))))
                    parts.front_plate(m, front + 2 * parts.LAYER, slat, tall, WASP_YELLOW)
                catch = tuple(sorted((side * 0.0005, side * 0.003)))
                parts.front_plate(m, front + 0.002, catch, (0.192, 0.212), shade(WASP_YELLOW, 0.7))
                v = side * (w + parts.LAYER)
                for k in range(8):
                    z = 0.166 + 0.0082 * k
                    parts.plate(m, (0.201, 0.2275), (z, z + 0.0046), v, slot)
                for k in range(3):
                    z = deck + 0.004 + 0.019 * k
                    band = [(0.197, z), (f, z + 0.012), (f, z + 0.0215), (0.197, z + 0.0095)]
                    corners = [(u, v, min(0.159, c)) for u, c in band]
                    m.faces.append(Face(corners, WASP_BLACK, (0.0, side, 0.0)))
                for z in ((0.15, 0.203), (0.205, 0.25)):
                    hose = tuple(sorted((side * 0.0655, side * 0.0685)))
                    parts.front_plate(m, f + 0.004, hose, z, HOSE_BLUE)
            for v in (-0.058, 0.0, 0.058):
                for radius, reach, color in ((0.0088, 0.0048, SEAL), (0.006, 0.0054, parts.LAMP)):
                    parts.front_ring(m, f + reach, 0.12, radius, color, v, 14)

    def _cab(self, m: Model) -> None:
        """The cab at the back: a door between white handrails and a window in each side with the
        number under it, narrow windows beside the bonnet, an arched grey roof, and the wide
        back sheet in wasp stripes round two big windows with lamps under them."""
        w, back, front, deck = self.width, -self.plate, self.cab, self.deck
        blue, eave = RAIL_BLUE, self.eave
        m.panel((back, front), (deck, eave), w, blue)
        arch = _arch(w, eave, self.cab_crown, 2.2, 14)
        _wasp(m, back, [*arch, (-w, deck), (w, deck)], self.cab_crown - 0.012, -1.0)
        inner = _arch(self.hood, eave, self.crown - 0.002, 2.5, 14)
        sheet = [(front, v, z) for v, z in [*arch, *reversed(inner)]]
        m.faces.append(Face(sheet, blue, (1.0, 0.0, 0.0)))
        for side in (1.0, -1.0):
            strip = [(self.hood, 0.178), (w, 0.178), (w, eave), (self.hood, eave)]
            m.faces.append(Face([(front, side * v, z) for v, z in strip], blue, (1.0, 0.0, 0.0)))
        roof = _arch(w + 0.002, eave + 0.001, self.cab_crown + 0.003, 2.2, 14)
        _roof_sheet(m, (back - 0.003, front + 0.007), roof, CLASS08_ROOF, (-0.245, -0.193))
        side, dark = w + parts.LAYER, shade(blue, 0.55)
        door, window = (-0.2625, -0.2325), (-0.2205, -0.1775)
        with m.coarse():
            m.panel(window, (0.18, 0.229), side, WINDOW)
        parts.window_frames(m, window, (0.1785, 0.2295), side, dark, WINDOW, 1)
        _letters(m, self.number, (-0.1936, 0.1625), side + parts.LAYER, parts.BRIGHT, 0.00165)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                parts.plate(m, (back, front), (0.2345, 0.2372), v, CANTRAIL_ORANGE)
                parts.plate(m, (back, front), (deck, deck + 0.0013), v, dark)
                for u in (door[0], door[1] - 0.0016):
                    parts.plate(m, (u, u + 0.0016), (deck + 0.004, 0.231), v, dark)
                parts.plate(m, door, (0.2294, 0.231), v, dark)
                pane = (door[0] + 0.0055, door[1] - 0.0055)
                parts.plate(m, pane, (0.18, 0.2265), v, dark)
                glass = (pane[0] + 0.0015, pane[1] - 0.0015)
                parts.plate(m, glass, (0.1815, 0.225), v + out * parts.LAYER, WINDOW)
                for u in (-0.2685, -0.2275):
                    grab = (u - 0.0017, u + 0.0017)
                    parts.plate(m, grab, (0.12, 0.212), v + out * 0.004, parts.BRIGHT)
                for z in (0.1345, 0.1475):
                    parts.plate(m, (-0.2085, -0.1885), (z, z + 0.0013), v, parts.BRIGHT)
                for u in (-0.2085, -0.1898):
                    parts.plate(m, (u, u + 0.0013), (0.1345, 0.1488), v, parts.BRIGHT)
                for u, z in ((-0.193, 0.139), (-0.1953, 0.144)):
                    parts.plate(m, (-0.2055, u), (z, z + 0.0016), v, parts.BRIGHT)
                slit = tuple(sorted((out * (self.hood + 0.004), out * (w - 0.003))))
                sheet = front + parts.LAYER
                parts.front_plate(m, sheet, slit, (0.193, 0.233), WINDOW, 1.0)
            face = back - 2 * parts.LAYER
            for v in ((0.028, 0.0865), (-0.0865, -0.028)):
                parts.front_plate(m, face, v, (0.1775, 0.2425), SEAL)
                pane = (v[0] + 0.003, v[1] - 0.003)
                parts.front_plate(m, face - parts.LAYER, pane, (0.1805, 0.2395), WINDOW)
                glint = (pane[0] + 0.006, pane[0] + 0.017)
                parts.front_plate(
                    m, face - 2 * parts.LAYER, glint, (0.212, 0.236), shade(WINDOW, 1.6)
                )
            parts.front_plate(m, face, (-0.095, 0.095), (0.1735, 0.1755), SEAL)
            for v, z in ((-0.062, 0.121), (0.0, 0.121), (0.062, 0.121), (0.0, 0.2525)):
                lens = parts.TAIL_LAMP if v else parts.LAMP
                parts.front_ring(m, back - 0.0048, z, 0.0088, SEAL, v, 14)
                parts.front_ring(m, back - 0.0054, z, 0.006, lens, v, 14)

    def _buffer_beam(self, m: Model, end: float) -> None:
        """A red buffer beam under the running plate with its buffers, the coupling hook with its
        links and the brake hoses with their coloured cocks."""
        face, z, w = end * self.plate, 0.0725, self.width
        beam = tuple(sorted((face - end * 0.01, face)))
        with m.polished(-1.0):
            for across in ((-w, -0.032), (-0.032, 0.032), (0.032, w)):
                m.box(beam, across, (0.052, self.deck), BEAM_RED)
        _housed_buffers(m, face, z, 1.06)
        if not keeping_fine():
            return
        with m.fine():
            hook = tuple(sorted((face, face + end * 0.014)))
            m.box(hook, (-0.005, 0.005), (z - 0.004, z + 0.008), SEAL)
            for v in (0.0035, -0.0035):
                link = [(0.013, z + 0.002), (0.018, z - 0.014), (0.014, z - 0.034)]
                parts.pipe(m, [(face + end * u, v, at) for u, at in link], 0.002, SEAL)
            for v, cock in ((-0.027, LINING_RED), (0.024, WASP_YELLOW), (0.033, (70, 130, 200))):
                hose = [(0.003, 0.084), (0.011, 0.08), (0.015, 0.062), (0.013, 0.034)]
                parts.pipe(m, [(face + end * u, v, at) for u, at in hose], 0.0028, SEAL)
                tip = tuple(sorted((face + end * 0.0105, face + end * 0.0165)))
                m.box(tip, (v - 0.0035, v + 0.0035), (0.028, 0.036), cock)

    def _steps(self, m: Model) -> None:
        """The steps at the corners, each with a white edge: at the front between two white posts
        up to the running plate, at the back under the cab doors; and beside them the sandboxes
        with their sloping tops and white lids."""
        black = CLASS08_FRAME
        profile = [(0.08, 0.058), (0.0995, 0.066), (0.0995, 0.082), (0.082, 0.0945), (0.08, 0.0945)]
        for side in (1.0, -1.0):
            for a, b in ((0.129, 0.157), (-0.212, -0.184)):
                for (va, za), (vb, zb) in itertools.pairwise(profile[:4]):
                    length = math.hypot(vb - va, zb - za)
                    normal = (0.0, side * (zb - za) / length, (va - vb) / length)
                    quad = [(a, va, za), (b, va, za), (b, vb, zb), (a, vb, zb)]
                    corners = [(u, side * v, z) for u, v, z in quad]
                    m.faces.append(Face(corners, shade(black, 1.2), normal))
                for u, out in ((a, -1.0), (b, 1.0)):
                    corners = [(u, side * v, z) for v, z in profile]
                    m.faces.append(Face(corners, shade(black, 1.2), (out, 0.0, 0.0)))
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                for a, b in ((0.129, 0.157), (-0.212, -0.184)):
                    lid = [
                        (a + 0.007, 0.0965),
                        (b - 0.007, 0.0965),
                        (b - 0.007, 0.0865),
                        (a + 0.007, 0.0865),
                    ]
                    corners = [(u, side * v, 0.0945 - (v - 0.082) * 0.714 + 0.0012) for u, v in lid]
                    m.faces.append(Face(corners, LAMP_WHITE, (0.0, side * 0.581, 0.814)))
                tread = tuple(sorted((side * 0.079, side * 0.099)))
                edge = side * (0.099 + parts.LAYER)
                for u0, u1 in ((0.166, 0.226), (-0.263, -0.229)):
                    for z in (0.022, 0.047, 0.072):
                        with m.polished(-1.0):
                            m.box((u0, u1), tread, (z, z + 0.004), shade(black, 1.15))
                        parts.plate(m, (u0, u1), (z + 0.0005, z + 0.004), edge, LAMP_WHITE)
                cheek = [(0.079, 0.022), (0.099, 0.022), (0.099, 0.096), (0.079, 0.096)]
                for u, out in itertools.product((-0.263, -0.229), (1.0, -1.0)):
                    corners = [(u, side * v, z) for v, z in cheek]
                    m.faces.append(Face(corners, black, (out, 0.0, 0.0)))
                with m.polished(0.1):
                    for u in (0.163, 0.229):
                        post = [(u, side * 0.1, z) for z in (0.02, 0.066, 0.115)]
                        parts.pipe(m, post, 0.0027, parts.BRIGHT, 8)

    def _finest(self, m: Model) -> None:
        """What shows only at the closest zooms: lifting eyes on the bonnet's ribs, the hinges of
        its doors, the white plates warning of live wires overhead, and the wipers of the back
        windows."""
        top, side, back = self.crown + 0.0035, self.hood + 2 * parts.LAYER, -self.plate
        for u in (-0.05, 0.046, 0.151):
            for v in (0.03, -0.03):
                eye = [(u, v - 0.0035, top - 0.002), (u, v - 0.0025, top + 0.0055)]
                eye += [(u, v + 0.0025, top + 0.0055), (u, v + 0.0035, top - 0.002)]
                parts.pipe(m, eye, 0.0012, SEAL)
        for v in (side, -side):
            for u in (-0.045, 0.0405, 0.0515, 0.0935, 0.1035, 0.1465):
                for z in (0.174, 0.2175):
                    hinge = (u - 0.0032, u + 0.0032)
                    parts.plate(m, hinge, (z, z + 0.0016), v, shade(RAIL_BLUE, 1.45))
            for u, z in ((0.1915, 0.143), (0.2145, 0.152)):
                parts.plate(m, (u - 0.0035, u + 0.0035), (z - 0.0045, z + 0.0045), v, LAMP_WHITE)
                bolt = v * 1.004
                parts.plate(m, (u - 0.0012, u + 0.0012), (z - 0.003, z + 0.003), bolt, LINING_RED)
        for v in (0.0575, -0.0575):
            arm = [
                (v - 0.02, 0.1815),
                (v + 0.004, 0.2075),
                (v + 0.0055, 0.2062),
                (v - 0.0185, 0.1802),
            ]
            corners = [(back - 0.0035, a, b) for a, b in arm]
            m.faces.append(Face(corners, (120, 124, 130), (-1.0, 0.0, 0.0)))


@dataclass(frozen=True)
class Shunter:
    """A Polish SM42 diesel shunter of 1963: a long hood over the engine at the front and a
    short one at the back, the cab standing taller between them, all on a deep frame with
    walkways round the hoods behind white handrails, on two four-wheeled bogies with the fuel
    tank and air tanks slung between them. Each hood end carries a round lamp on its top and two
    at the walkway's corners over orange buffer beams with obstacle deflectors under them; the
    long hood has tall radiator grilles in its sides and a fan on its top, and its exhaust stands
    on a raised box by the cab. Its cab stands a little taller than the coaches it pulls, as the
    real one does. Painted as `livery` says."""

    livery: Livery
    half: float = 0.42

    deck = 0.104
    width = 0.097
    hood = 0.075
    long_top = 0.238
    short_top = 0.226
    cab_top = 0.298
    cab_width = 0.095
    cab = (-0.23, -0.078)
    bogies = (0.232, -0.232)
    axle = 0.066
    wheel = 0.036
    rail = 0.062

    @property
    def frame(self) -> float:
        """Where the frame ends, under the buffer beams."""
        return self.half - 0.025

    @property
    def stripe(self) -> tuple[float, float]:
        """How high the stripe along the sides runs, and the band across the hood ends."""
        return self.long_top - 0.048, self.long_top - 0.036

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._hoods(m)
        self._cab(m)
        for end in (1.0, -1.0):
            self._end(m, end)
        self._rails(m)
        return m

    def _underframe(self, m: Model) -> None:
        """The frame and walkway, the bogies and what hangs between them, and the buffer beams."""
        f, deck, w = self.frame, self.deck, self.width
        with m.polished(-1.0):
            m.box((-f, f), (-w, w), (0.066, deck), SM42_FRAME)
        m.box((-0.11, 0.11), (-0.064, 0.064), (0.034, 0.066), shade(SM42_FRAME, 1.15))
        for c in self.bogies:
            wheels = [c - self.axle, c + self.axle]
            m.wheels(wheels, self.wheel, SM42_FRAME, 0.075)
            for u in wheels:
                parts.disc_wheel(m, u, self.wheel, 0.075, SM42_FRAME)
            parts.bogie_frame(m, c, self.axle + 0.036, 0.05, 0.085, shade(SM42_FRAME, 0.8))
        for end in (f, -f):
            out = 1.0 if end > 0 else -1.0
            m.box(tuple(sorted((end, end + out * 0.013))), (-w, w), (0.05, 0.092), SM42_BEAM)
            parts.buffers(m, end + out * 0.013, 0.07, beam=None, width=w, heads=SM42_FRAME)
        if not keeping_fine():
            return
        with m.fine():
            for v in (0.074, -0.074):
                start = len(m.faces)
                m.cylinder_along((-0.105, 0.105), 0.011, 0.048, shade(SM42_FRAME, 1.3), None, 12)
                m.move(start, 0.0, v)
            m.cylinder_up(0.07, 0.008, (0.066, 0.07), shade(SM42_FRAME, 1.5), 10)
            for side in (w + 0.0006, -w - 0.0006):
                parts.plate(m, (-f, f), (deck - 0.007, deck - 0.002), side, shade(SM42_FRAME, 1.4))
                for u in (f - 0.012, -f + 0.012, self.cab[0] + 0.014):
                    step = tuple(sorted((side, side * 0.92)))
                    m.box((u - 0.013, u + 0.013), step, (0.03, 0.034), STEEL)
                    m.box((u - 0.013, u + 0.013), step, (0.048, 0.052), STEEL)
            self._deflectors(m)

    def _deflectors(self, m: Model) -> None:
        """Obstacle deflectors under both buffer beams, plates angled back and out over the rails."""
        f = self.frame + 0.013
        for end in (1.0, -1.0):
            for side in (1.0, -1.0):
                a = (end * f, side * 0.03)
                b = (end * (f - 0.03), side * 0.1)
                length = math.hypot(b[0] - a[0], b[1] - a[1])
                normal = (end * abs(b[1] - a[1]) / length, side * abs(b[0] - a[0]) / length, 0.0)
                corners = [
                    (a[0], a[1], 0.008),
                    (b[0], b[1], 0.008),
                    (b[0], b[1], 0.048),
                    (a[0], a[1], 0.048),
                ]
                m.faces.append(Face(corners, shade(SM42_FRAME, 0.9), normal))
                back = (-normal[0], -normal[1], 0.0)
                m.faces.append(Face(corners[::-1], shade(SM42_FRAME, 0.6), back))

    def _hoods(self, m: Model) -> None:
        """The long hood at the front and the short one at the back, with their doors, grilles,
        fan and exhaust, and the livery's stripe or band along their sides."""
        livery, deck, w = self.livery, self.deck, self.hood
        long_hood = (self.cab[1], self.frame - 0.02)
        short_hood = (-self.frame + 0.02, self.cab[0])
        m.body(long_hood, (-w, w), (deck, self.long_top), livery.body, round=0.018)
        m.body(short_hood, (-w, w), (deck, self.short_top), livery.body, round=0.018)
        box = (self.cab[1], self.cab[1] + 0.1)
        raised = (self.long_top - 0.01, self.long_top + 0.018)
        m.body(box, (-0.056, 0.056), raised, livery.roof, round=0.008)
        for at in (box[0] + 0.033, box[0] + 0.067):
            parts.stack(m, at, (raised[1], raised[1] + 0.015), 0.009, SM42_FRAME)
        parts.roof_fan(m, 0.2, self.long_top, 0.038, SM42_FRAME)
        side = w + 0.0006
        grilles = ((0.12, 0.17), (0.175, 0.225))
        doors = (
            (self.cab[1] + 0.014, grilles[0][0] - 0.004),
            (grilles[1][1] + 0.004, self.frame - 0.032),
        )
        dark, slats = shade(livery.body, 0.62), shade(livery.body, 0.8)
        for u in doors:
            parts.lines(m, u, (deck + 0.008, self.long_top - 0.02), side, dark, 3, upright=True)
        short_doors = (short_hood[0] + 0.074, short_hood[1] - 0.012)
        parts.lines(
            m, short_doors, (deck + 0.008, self.short_top - 0.02), side, dark, 2, upright=True
        )
        for u in grilles:
            parts.louvres(m, u, (deck + 0.018, self.long_top - 0.022), side, slats, 10)
        short_grille = (short_hood[0] + 0.022, short_hood[0] + 0.066)
        parts.louvres(m, short_grille, (deck + 0.034, self.short_top - 0.034), side, slats, 6)
        if not keeping_fine():
            return
        low, high = self.stripe
        with m.fine():
            for v in (side + parts.LAYER, -side - parts.LAYER):
                if not livery.band:
                    for u in (long_hood, short_hood):
                        parts.plate(m, (u[0] + 0.012, u[1] - 0.012), (low, high), v, livery.stripe)
                    continue
                for u, top in ((long_hood, self.long_top), (short_hood, self.short_top)):
                    band = (top - 0.04, top - 0.021)
                    parts.plate(m, (u[0] + 0.012, u[1] - 0.012), band, v, livery.stripe)
                out = 1.0 if v > 0 else -1.0
                swoop = [
                    (self.cab[1] + 0.08, self.long_top - 0.021),
                    (self.cab[1] + 0.112, self.long_top - 0.021),
                    (self.cab[1] + 0.04, deck + 0.004),
                    (self.cab[1] + 0.013, deck + 0.004),
                ]
                m.faces.append(Face([(u, v, z) for u, z in swoop], livery.stripe, (0.0, out, 0.0)))

    def _cab(self, m: Model) -> None:
        """The cab: windows over both hoods, a door and a sliding window in each side, the number
        under the window, and an overhanging roof with horns on it."""
        livery, deck = self.livery, self.deck
        (back, front), top, cw = self.cab, self.cab_top, self.cab_width
        side = cw + 0.0006
        m.body((back, front), (-cw, cw), (deck, top), livery.body, round=0.012)
        with m.coarse():
            roof = (-cw - 0.004, cw + 0.004)
            m.box((back - 0.006, front + 0.006), roof, (top, top + 0.013), livery.roof)
        with m.fine():
            m.vault(
                (back - 0.008, front + 0.008), cw + 0.005, (top - 0.002, top + 0.016), livery.roof
            )
            for v in (-0.022, 0.022):
                start = len(m.faces)
                m.cylinder_along(
                    (front - 0.034, front - 0.008), 0.005, top + 0.02, BADGE, BADGE, 10
                )
                m.move(start, 0.0, v)
        window, glass = (back + 0.054, front - 0.013), (top - 0.088, top - 0.018)
        with m.coarse():
            m.panel(window, glass, side, WINDOW)
        parts.window_frames(m, window, glass, side, shade(livery.body, 0.55), WINDOW, 2)
        if not keeping_fine():
            return
        low, high = self.stripe
        with m.fine():
            door = (back + 0.009, back + 0.046)
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                frame = shade(livery.body, 0.55)
                parts.plate(m, door, (deck + 0.006, top - 0.015), v, frame)
                inner = (door[0] + 0.002, door[1] - 0.002)
                parts.plate(
                    m, inner, (deck + 0.008, top - 0.017), v + out * parts.LAYER, livery.body
                )
                pane = (door[0] + 0.005, door[1] - 0.005)
                parts.plate(m, pane, (top - 0.085, top - 0.022), v + out * 2 * parts.LAYER, WINDOW)
                handle = (door[1] - 0.009, door[1] - 0.005)
                parts.plate(
                    m, handle, (deck + 0.07, deck + 0.077), v + out * 2 * parts.LAYER, BADGE
                )
                if not livery.band:
                    run = (door[1] + 0.002, front - 0.006)
                    parts.plate(m, run, (low, high), v + out * parts.LAYER, livery.stripe)
            for u, out in ((front, 1.0), (back, -1.0)):
                sill = (self.long_top if out > 0 else self.short_top) + 0.008
                for v in ((0.014, 0.078), (-0.078, -0.014)):
                    frame = shade(livery.body, 0.55)
                    parts.front_plate(m, u + out * 0.0008, v, (sill, top - 0.014), frame)
                    pane = (v[0] + 0.003, v[1] - 0.003)
                    parts.front_plate(
                        m, u + out * 0.0014, pane, (sill + 0.003, top - 0.017), WINDOW
                    )
        middle = (window[0] + window[1]) / 2
        number = (middle, low - 0.016)
        _letters(m, livery.number, number, side + parts.LAYER, parts.BRIGHT, 0.002)

    def _end(self, m: Model, end: float) -> None:
        """A hood end: the livery's band and chevrons, the maker's badge, a round lamp on top, two
        at the walkway's corners and a handrail across in front."""
        livery = self.livery
        top = self.long_top if end > 0 else self.short_top
        face = end * (self.frame - 0.02)
        lamp = tuple(sorted((face - end * 0.013, face + end * 0.004)))
        m.cylinder_along(lamp, 0.013, top + 0.011, livery.roof, livery.roof, 16)
        corner = end * (self.frame - 0.004)
        for v in (0.074, -0.074):
            mark = len(m.faces)
            housing = tuple(sorted((corner - end * 0.011, corner)))
            m.cylinder_along(housing, 0.009, self.deck + 0.016, SM42_FRAME, SM42_FRAME, 14)
            m.move(mark, 0.0, v)
        if not keeping_fine():
            return
        low, high = self.stripe
        with m.fine():
            parts.front_ring(m, face + end * 0.0046, top + 0.011, 0.0092, parts.LAMP, 0.0, 16)
            for v in (0.074, -0.074):
                glass = corner + end * 0.0006
                parts.front_ring(m, glass, self.deck + 0.016, 0.0066, parts.LAMP, v, 14)
            u, paint = face + end * parts.LAYER, face + end * 2 * parts.LAYER
            w = self.hood - 0.014
            if livery.band:
                parts.front_plate(m, u, (-w, w), (top - 0.04, top - 0.018), livery.stripe)
                _chevron(m, paint, w, top - 0.04, top - 0.094, 0.026, livery.stripe)
            else:
                parts.front_plate(m, u, (-w, w), (low, high + 0.004), livery.stripe)
                for k in range(livery.chevrons):
                    arms = low - 0.028 * k
                    _chevron(m, paint, w, arms, arms - 0.04, 0.013, livery.stripe)
            if livery.badge:
                badge, middle = face + end * 3 * parts.LAYER, (low + high + 0.004) / 2
                parts.front_plate(
                    m, badge, (-0.024, 0.024), (middle - 0.003, middle + 0.003), BADGE
                )
                parts.front_plate(m, badge, (-0.01, 0.01), (middle - 0.007, middle + 0.007), BADGE)

    def _rails(self, m: Model) -> None:
        """White handrails on posts round the walkways, along both sides of the hoods and across
        both ends."""
        if not keeping_fine():
            return
        deck = self.deck
        rail, v = deck + self.rail, self.width - 0.004
        runs = (
            (self.cab[1] + 0.012, self.frame - 0.006),
            (-self.frame + 0.006, self.cab[0] - 0.012),
        )
        with m.fine():
            for side in (v, -v):
                for u0, u1 in runs:
                    start = len(m.faces)
                    m.cylinder_along((u0, u1), 0.0024, rail, parts.BRIGHT, parts.BRIGHT, 8)
                    m.move(start, 0.0, side)
                    posts = max(2, round((u1 - u0) / 0.07) + 1)
                    for k in range(posts):
                        at = u0 + (u1 - u0) * k / (posts - 1)
                        start = len(m.faces)
                        m.cylinder_up(at, 0.002, (deck, rail), parts.BRIGHT, 8)
                        m.move(start, 0.0, side)
            for end in (self.frame - 0.006, -self.frame + 0.006):
                m.cylinder_across(end, 0.0024, rail, (-v, v), parts.BRIGHT, parts.BRIGHT, 8)
                m.cylinder_up(end, 0.002, (deck, rail), parts.BRIGHT, 8)


DIESEL_GRAPHITE: RGB = (68, 72, 80)
DIESEL_ROOF: RGB = (60, 63, 70)
DIESEL_ORANGE: RGB = (230, 104, 30)
WARNING_YELLOW: RGB = (236, 194, 36)
UNDERFRAME: RGB = (40, 41, 45)
BOGIE: RGB = (46, 47, 52)
SPRING: RGB = (112, 114, 118)
CAB_ARC = 3
# How high the orange band runs along the sides far out, where it is part of the body.
FAR_BAND = (0.13, 0.195)


def _cab_section(
    w: float, top: float, z0: float, r: float, pillar: float, band: tuple[float, ...] = ()
) -> list[tuple[float, float]]:
    """A body's cross-section as (v, z) points from its bottom left corner up its side, broken
    at the heights in `band`, over an edge rounded `r`, across its top in three parts, the
    middle one `pillar` either side of the middle, and over the other edge down to its bottom
    right corner."""
    left = [
        (-w + r + r * math.cos(angle), top - r + r * math.sin(angle))
        for angle in (math.pi - math.pi / 2 * k / CAB_ARC for k in range(CAB_ARC + 1))
    ]
    right = [(-v, z) for v, z in reversed(left)]
    up, down = [(-w, z) for z in band], [(w, z) for z in reversed(band)]
    return [(-w, z0), *up, *left, (-pillar, top), (pillar, top), *right, *down, (w, z0)]


def _loft(
    m: Model,
    sections: list[tuple[float, list[tuple[float, float]]]],
    color: Callable[[int, int], RGB],
    longest: float,
) -> None:
    """Faces joining each cross-section to the next along the track, painted as `color` says for
    the span between two sections and the part of the cross-section, and turned away from the
    middle of the body between them. Where two sections are alike, all but the upright sides
    are cut into lengths no longer than `longest`, so what stands on them is painted after
    them, while the sides stay whole for what is painted on them."""
    if m.skipping:
        return
    for span, ((ua, pa), (ub, pb)) in enumerate(itertools.pairwise(sections)):
        heights = [z for _, z in pa + pb]
        inside = (min(heights) + max(heights)) / 2
        for part, ((va0, za0), (va1, za1), (vb0, zb0), (vb1, zb1)) in enumerate(
            zip(pa, pa[1:], pb, pb[1:], strict=False)
        ):
            upright = abs(za1 - za0) > abs(va1 - va0)
            pieces = 1 if upright or pa != pb else max(1, math.ceil((ub - ua) / longest))
            for k in range(pieces):
                a, b = ua + (ub - ua) * k / pieces, ua + (ub - ua) * (k + 1) / pieces
                corners = [(a, va0, za0), (a, va1, za1), (b, vb1, zb1), (b, vb0, zb0)]
                middle = ((a + b) / 2, 0.0, inside)
                m.faces.append(Face(corners, color(span, part), _outward(corners, middle)))


@dataclass(frozen=True)
class FreightDiesel:
    """A heavy six-axle freight diesel of our own design for the 2030s, with a cab at each end:
    one long body with rounded cantrails on a deep frame, each cab's sides closing in towards a
    short nose under a windscreen raked back in two panes either side of a pillar, over a yellow
    front with lamp clusters and a grab rail, the buffer beam with buffers and a hook and a
    plough under it. Along the sides the cab doors with grab rails and steps under them, the
    sliding cab windows, the radiator and filter grilles of the engine room and its doors,
    painted graphite with a signal-orange band and a white line rising under the cab windows at
    each end. On the roof the radiator fans, the silencer with two exhausts, the brake grid, the
    horns and a high lamp over each windscreen; underneath three-axle bogies with coil springs
    over every axle box, brake cylinders and sandboxes, and the fuel tank between them."""

    half: float = 0.66

    deck = 0.11
    width = 0.099
    top = 0.3
    nose = 0.08
    bogies = (0.42, -0.42)
    axle = 0.085
    wheel = 0.036
    tank = 0.27

    @property
    def end(self) -> float:
        """Where each nose's front is, the buffer beam just ahead of it."""
        return self.half - 0.035

    @property
    def straight(self) -> float:
        """Where the body's straight sides end and each cab's nose starts."""
        return self.end - self.nose

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._bogies(m)
        self._shell(m)
        for end in (1.0, -1.0):
            self._cab(m, end)
        self._livery(m)
        self._engine_room(m)
        self._roof(m)
        return m

    def _sections(
        self, band: tuple[float, ...] = ()
    ) -> list[tuple[float, list[tuple[float, float]]]]:
        """The body's cross-sections from the back nose to the front one: at each end the nose,
        the foot and the head of the windscreen and where the straight sides start, their sides
        broken at the heights in `band`."""
        e, w, z0, top = self.end, self.width, self.deck, self.top
        front = [
            (self.straight, _cab_section(w, top, z0, 0.03, 0.005, band)),
            (e - 0.052, _cab_section(w - 0.002, top - 0.004, z0, 0.027, 0.005, band)),
            (e - 0.016, _cab_section(w - 0.011, 0.228, z0, 0.012, 0.005, band)),
            (e, _cab_section(w - 0.017, 0.216, z0, 0.01, 0.005, band)),
        ]
        return [(-u, points) for u, points in reversed(front)] + front

    @staticmethod
    def _paint(span: int, part: int) -> RGB:
        """The colour of each part of the body: the long middle graphite under a grey roof, the
        roof over each cab grey, the windscreens glass framed in black, the noses yellow."""
        if span in (0, 6):
            return WARNING_YELLOW
        if span in (1, 5):
            if part in (CAB_ARC + 1, CAB_ARC + 3):
                return WINDOW
            return DIESEL_GRAPHITE if part in (0, 2 * CAB_ARC + 4) else SEAL
        roof = CAB_ARC + 1 <= part <= CAB_ARC + 3
        return DIESEL_ROOF if roof else DIESEL_GRAPHITE

    @staticmethod
    def _paint_far(span: int, part: int) -> RGB:
        """Far out, the same colours, with the orange band a strip of the straight sides."""
        last = 2 * CAB_ARC + 8
        if span == 3 and part in (1, last - 1):
            return DIESEL_ORANGE
        base = 0 if part <= 2 else 2 * CAB_ARC + 4 if part >= last - 2 else part - 2
        return FreightDiesel._paint(span, base)

    def _shell(self, m: Model) -> None:
        """The body: its long straight middle, and each cab's roof falling to the windscreen and
        the nose closing in under it to the yellow front; the windscreens mirror the sky and the
        roof is matte."""
        sections = self._sections()
        start = len(m.faces)
        with m.fine():
            _loft(m, sections, self._paint, 0.05)
        with m.coarse():
            _loft(m, self._sections(FAR_BAND), self._paint_far, 0.05)
        finish = {WINDOW: 0.4, DIESEL_ROOF: -1.0}
        m.faces[start:] = [
            replace(face, polish=finish[face.color]) if face.color in finish else face
            for face in m.faces[start:]
        ]
        for (u, points), out in ((sections[0], -1.0), (sections[-1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], WARNING_YELLOW, (out, 0.0, 0.0)))

    def _underframe(self, m: Model) -> None:
        """The frame under the body, a buffer beam with buffers, a hook, air pipes and a plough
        at each end, and the fuel tank slung between the bogies."""
        e, w = self.end, self.width
        with m.polished(-1.0):
            m.box((-e, e), (-w, w), (0.084, self.deck), UNDERFRAME)
        sections = [
            (u, [(v, 0.115 - z) for v, z in _cab_section(0.08, 0.085, 0.03, 0.016, 0.02)])
            for u in (-self.tank, self.tank)
        ]
        tank = (54, 56, 62)
        _loft(m, sections, lambda span, part: tank, 0.06)
        for (u, points), out in ((sections[0], -1.0), (sections[1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], tank, (out, 0.0, 0.0)))
        for end in (1.0, -1.0):
            beam = tuple(sorted((end * (e - 0.004), end * (e + 0.006))))
            m.box(beam, (-w, w), (0.058, 0.106), UNDERFRAME)
            parts.buffers(m, end * (e + 0.018), 0.082, beam=None, width=w, heads=STEEL)
            self._plough(m, end)
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                frame, tank_side = side * (w + 0.0006), side * 0.0806
                parts.plate(m, (-e, e), (0.099, 0.103), frame, shade(UNDERFRAME, 1.7))
                for u in (-0.25, 0.25, -0.6, 0.6):
                    parts.plate(m, (u - 0.012, u + 0.012), (0.087, 0.097), frame, SEAL)
                for u in (-0.13, 0.13):
                    parts.plate(m, (u - 0.006, u + 0.006), (0.032, 0.085), tank_side, BOGIE)
                gauge = side * (0.0806 + parts.LAYER)
                parts.plate(m, (0.04, 0.07), (0.05, 0.066), tank_side, (224, 224, 218))
                parts.plate(m, (0.044, 0.066), (0.054, 0.062), gauge, SEAL)
            for end in (1.0, -1.0):
                for v in (-0.026, 0.026):
                    start = len(m.faces)
                    m.cylinder_up(end * (e + 0.012), 0.0035, (0.046, 0.07), SEAL, 8)
                    m.move(start, 0.0, v)

    def _plough(self, m: Model, end: float) -> None:
        """A plough under the buffer beam: two plates swept back and out over the rails."""
        f = self.end + 0.006
        for side in (1.0, -1.0):
            a = (end * f, side * 0.028)
            b = (end * (f - 0.034), side * 0.1)
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            normal = (end * abs(b[1] - a[1]) / length, side * abs(b[0] - a[0]) / length, 0.0)
            corners = [
                (a[0], a[1], 0.008),
                (b[0], b[1], 0.008),
                (b[0], b[1], 0.056),
                (a[0], a[1], 0.056),
            ]
            m.faces.append(Face(corners, shade(UNDERFRAME, 1.15), normal))
            back = (-normal[0], -normal[1], 0.0)
            m.faces.append(Face(corners[::-1], shade(UNDERFRAME, 0.7), back))

    def _bogies(self, m: Model) -> None:
        """Two three-axle bogies: wheels under side frames with an axle box on coil springs over
        each axle, brake cylinders between the axles and sandboxes at the ends."""
        for c in self.bogies:
            axles = [c - self.axle, c, c + self.axle]
            m.wheels(axles, self.wheel, UNDERFRAME, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, self.wheel, 0.075, UNDERFRAME)
            for v in ((0.082, 0.094), (-0.094, -0.082)):
                m.box((c - 0.135, c + 0.135), v, (0.046, 0.072), BOGIE)
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    outer = tuple(sorted((side * 0.09, side * 0.1)))
                    for u in axles:
                        m.box((u - 0.017, u + 0.017), outer, (0.024, 0.046), shade(BOGIE, 1.3))
                        for du in (-0.011, 0.011):
                            start = len(m.faces)
                            m.cylinder_up(u + du, 0.0062, (0.046, 0.071), SPRING, 8)
                            m.move(start, 0.0, side * 0.096)
                    for u in (c - self.axle / 2, c + self.axle / 2):
                        start = len(m.faces)
                        m.cylinder_along((u - 0.015, u + 0.015), 0.007, 0.06, SEAL, None, 10)
                        m.move(start, 0.0, side * 0.1)
                    for u, out in ((c - 0.135, -1.0), (c + 0.135, 1.0)):
                        box = tuple(sorted((u, u + out * 0.016)))
                        m.box(box, outer, (0.05, 0.072), shade(BOGIE, 1.15))

    def _cab(self, m: Model, end: float) -> None:
        """A cab end: the high lamp over the windscreen and the horns on the roof, the lamp
        clusters and a grab rail on the yellow front, and along both sides the door with its
        grab rails and steps and the sliding window."""
        e, w, top = self.end, self.width, self.top
        lamp = tuple(sorted((end * (e - 0.07), end * (e - 0.05))))
        m.box(lamp, (-0.014, 0.014), (top - 0.008, top + 0.006), DIESEL_GRAPHITE)
        window = tuple(sorted((end * (e - 0.132), end * (e - 0.09))))
        parts.window_frames(m, window, (0.216, 0.262), w + 0.0006, SEAL, WINDOW, 2)
        if not keeping_fine():
            return
        face, out = end * e, end
        door = tuple(sorted((end * (e - 0.178), end * (e - 0.14))))
        with m.fine():
            parts.front_ring(m, end * (e - 0.05) + out * 0.0006, top - 0.001, 0.0062, SEAL, 0.0, 12)
            parts.front_ring(m, end * (e - 0.05) + out * 0.0012, top - 0.001, 0.0042, parts.LAMP)
            for v in (-0.03, 0.03):
                start = len(m.faces)
                horn = tuple(sorted((end * (e - 0.115), end * (e - 0.09))))
                m.cylinder_along(horn, 0.0045, top + 0.007, SPRING, SEAL, 10)
                m.move(start, 0.0, v)
            for v in (-0.052, 0.052):
                parts.front_ring(m, face + out * 0.0006, 0.158, 0.0125, SEAL, v, 14)
                parts.front_ring(m, face + out * 0.0012, 0.158, 0.0085, parts.LAMP, v, 14)
            for v in (-0.074, 0.074):
                parts.front_ring(m, face + out * 0.0012, 0.158, 0.0055, LINING_RED, v, 10)
            rail = face + out * 0.007
            m.cylinder_across(rail, 0.0022, 0.196, (-0.04, 0.04), parts.BRIGHT, parts.BRIGHT, 8)
            for v in (-0.036, 0.036):
                m.box(tuple(sorted((face, rail))), (v - 0.002, v + 0.002), (0.194, 0.198), SEAL)
            for v in (w + 0.0006, -w - 0.0006):
                side = 1.0 if v > 0 else -1.0
                d0, d1 = door
                seams = (
                    ((d0, d0 + 0.0025), (0.118, 0.264)),
                    ((d1 - 0.0025, d1), (0.118, 0.264)),
                    ((d0, d1), (0.2615, 0.264)),
                    ((d0, d1), (0.118, 0.1205)),
                )
                for u, z in seams:
                    parts.plate(m, u, z, v + side * 2 * parts.LAYER, SEAL)
                glass = (d0 + 0.006, d1 - 0.006)
                parts.plate(m, glass, (0.218, 0.256), v + side * 2 * parts.LAYER, WINDOW)
                parts.plate(
                    m,
                    (d1 - 0.009, d1 - 0.005),
                    (0.19, 0.196),
                    v + side * 3 * parts.LAYER,
                    parts.BRIGHT,
                )
                for u in (d0 - 0.006, d1 + 0.006):
                    parts.plate(
                        m, (u - 0.002, u + 0.002), (0.128, 0.246), v + side * 2 * parts.LAYER, SEAL
                    )
                    parts.plate(
                        m,
                        (u - 0.0012, u + 0.0012),
                        (0.13, 0.244),
                        v + side * 3 * parts.LAYER,
                        parts.BRIGHT,
                    )
                treads = tuple(sorted((side * (w - 0.01), side * (w + 0.002))))
                for z in (0.046, 0.068):
                    m.box((d0 + 0.002, d1 - 0.002), treads, (z, z + 0.004), STEEL)
                for u in (d0 + 0.002, d1 - 0.006):
                    m.box((u, u + 0.004), treads, (0.044, 0.084), UNDERFRAME)

    def _livery(self, m: Model) -> None:
        """The signal-orange band low along the engine room, rising under each cab's windows,
        with a white line over it."""
        if not keeping_fine():
            return
        rise, climb, run = self.end - 0.25, 0.05, self.straight - 0.002
        bands = (
            (DIESEL_ORANGE, (0.128, 0.164), (0.172, 0.208), 1),
            (parts.BRIGHT, (0.167, 0.171), (0.211, 0.215), 2),
        )
        with m.fine():
            for v in (self.width + 0.0006, -self.width - 0.0006):
                side = 1.0 if v > 0 else -1.0
                for color, low, high, layer in bands:
                    at = v + side * layer * parts.LAYER
                    parts.plate(m, (-rise, rise), low, at, color)
                    for end in (1.0, -1.0):
                        a, b = end * rise, end * (rise + climb)
                        parts.plate(m, tuple(sorted((b, end * run))), high, at, color)
                        corners = [
                            (a, at, low[0]),
                            (b, at, high[0]),
                            (b, at, high[1]),
                            (a, at, low[1]),
                        ]
                        m.faces.append(Face(corners, color, (0.0, side, 0.0)))

    def _engine_room(self, m: Model) -> None:
        """The engine room's sides: the radiator grille at the back, filter grilles at the
        front and the seams of its doors between."""
        side, rise = self.width + 0.0006, self.end - 0.25
        louvre = shade(DIESEL_GRAPHITE, 1.4)
        parts.louvres(m, (-0.36, -0.2), (0.18, 0.258), side, louvre, 9)
        for u in ((0.06, 0.13), (0.17, 0.24), (-0.16, -0.1)):
            parts.louvres(m, u, (0.214, 0.258), side, louvre, 6, upright=True)
        parts.louvres(m, (0.29, 0.355), (0.19, 0.258), side, louvre, 7)
        seam = shade(DIESEL_GRAPHITE, 0.6)
        parts.lines(m, (-0.2, 0.06), (0.178, 0.262), side, seam, 3, upright=True)
        parts.lines(m, (0.24, 0.29), (0.178, 0.262), side, seam, 1, upright=True)
        parts.lines(m, (-rise, rise), (0.173, 0.266), side, seam, 1)
        parts.lines(m, (-rise, rise), (0.1, 0.266), side, seam, 1)

    def _roof(self, m: Model) -> None:
        """The roof's equipment: the radiator fans over the back of the engine room, the
        silencer with its two exhausts and the grid of the brakes, with seams between."""
        top, roof = self.top, shade(DIESEL_ROOF, 1.2)
        with m.polished(-1.0):
            m.box((-0.43, -0.19), (-0.062, 0.062), (top - 0.004, top + 0.008), roof)
            m.box((0.0, 0.12), (-0.034, 0.034), (top - 0.004, top + 0.02), shade(roof, 0.8))
            m.box((0.17, 0.37), (-0.058, 0.058), (top - 0.004, top + 0.01), roof)
            for u in (-0.37, -0.25):
                parts.roof_fan(m, u, top + 0.008, 0.045, SEAL)
            for u in (0.03, 0.09):
                parts.stack(m, u, (top + 0.02, top + 0.034), 0.009, SEAL)
        if not keeping_fine():
            return
        with m.fine(), m.polished(-1.0):
            for k in range(9):
                u = 0.182 + k * 0.021
                parts.roof_plate(m, (u, u + 0.008), (-0.052, 0.052), top + 0.0106, SEAL)
            for u in (-0.135, 0.152, 0.412, -0.47):
                parts.roof_plate(
                    m, (u, u + 0.004), (-0.05, 0.05), top + 0.0006, shade(DIESEL_ROOF, 0.7)
                )


DE10_RED: RGB = (238, 82, 44)
DE10_GREY: RGB = (132, 137, 142)
DE10_WHITE: RGB = (244, 241, 230)
DE10_SILL: RGB = (255, 253, 244)
DE10_BEAM: RGB = (146, 151, 154)
DE10_TRUCK: RGB = (52, 51, 52)
DE10_WHEEL: RGB = (92, 89, 88)
TREAD: RGB = (70, 68, 68)
HOSE: RGB = (34, 34, 38)
DF_BLUE: RGB = (46, 108, 200)
DF_WHITE: RGB = (246, 247, 242)
DF_GREY: RGB = (134, 145, 150)
DF_TRUCK: RGB = (74, 94, 104)
DF_RED: RGB = (206, 44, 40)

# So slight a polish that all it does is keep the weathering off: paint the depot washes.
WASHED = 0.02

# A hood's paint from its foot up: how high each colour of its sides reaches, and the colour.
type Zones = tuple[tuple[float, RGB], ...]


def _weighed(face: Face, share: float = 0.2) -> Face:
    """A wall painted as if its middle were only `share` of the way up it. Faces are painted in the
    order of their corners' middles, so a rail or a box standing in front of a tall wall would go
    under it: the corners at its foot, or at its head, are counted over to move its middle."""
    heights = [z for _, _, z in face.corners]
    low, high = min(heights), max(heights)
    up = [(z - low) / (high - low) for z in heights]
    total, count = sum(up), len(up)
    if total > share * count:
        level, extra = 0.0, total / share - count
    else:
        level, extra = 1.0, (share * count - total) / (1.0 - share)
    times = 1 + math.ceil(extra / sum(abs(h - level) < 1e-6 for h in up))
    corners = []
    for corner, h in zip(face.corners, up, strict=True):
        corners += [corner] * (times if abs(h - level) < 1e-6 else 1)
    return replace(face, corners=corners)


def _tube(
    m: Model,
    points: list[tuple[float, float, float]],
    radius: float,
    color: RGB,
    sides: int = 4,
) -> None:
    """A matte rail bent through `points`, each a (u, v, z), out of straight lengths of thin tube,
    its upright lengths painted as if they stood at their tops, after the wall behind them."""
    for a, b in itertools.pairwise(points):
        du, dv, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        length = math.sqrt(du * du + dv * dv + dz * dz) or 1.0
        du, dv, dz = du / length, dv / length, dz / length
        flat = math.hypot(du, dv)
        p = (-dv / flat, du / flat, 0.0) if flat > 0.1 else (1.0, 0.0, 0.0)
        q = (dv * p[2] - dz * p[1], dz * p[0] - du * p[2], du * p[1] - dv * p[0])
        ring = []
        for k in range(sides):
            angle = 2 * math.pi * (k + 0.5) / sides
            cos, sin = math.cos(angle), math.sin(angle)
            ring.append(tuple(cos * x + sin * y for x, y in zip(p, q, strict=True)))
        low = 1 if abs(b[2] - a[2]) < 0.01 or a[2] < b[2] else 4
        high = 1 if abs(b[2] - a[2]) < 0.01 or a[2] > b[2] else 4
        for n0, n1 in zip(ring, ring[1:] + ring[:1], strict=True):
            side = [x + y for x, y in zip(n0, n1, strict=True)]
            size = math.sqrt(sum(x * x for x in side))
            corners = []
            for end, out, times in ((a, n0, low), (b, n0, high), (b, n1, high), (a, n1, low)):
                corner = (
                    end[0] + out[0] * radius,
                    end[1] + out[1] * radius,
                    end[2] + out[2] * radius,
                )
                corners += [corner] * times
            normal = (side[0] / size, side[1] / size, side[2] / size)
            m.faces.append(Face(corners, color, normal, polish=-1.0))


def _either_side(
    points: list[tuple[float, float, float]],
) -> tuple[list[tuple[float, float, float]], list[tuple[float, float, float]]]:
    """`points` as they are and on the other side of the model."""
    return points, [(u, -v, z) for u, v, z in points]


def _coil(
    m: Model,
    u: float,
    v: float,
    z: tuple[float, float],
    radius: float,
    color: RGB,
    turns: int,
) -> None:
    """A big coil spring standing at (`u`, `v`): its turns stacked with the dark between them."""
    low, high = z
    step = (high - low) / turns
    start = len(m.faces)
    with m.polished(-1.0):
        for k in range(turns):
            at = low + step * k
            m.cylinder_up(u, radius * 0.72, (at, at + step * 0.36), shade(color, 0.35), 8)
            m.cylinder_up(u, radius, (at + step * 0.36, at + step), color, 8)
    m.move(start, 0.0, v)


def _drum(m: Model, u: tuple[float, float], radius: float, z: float, color: RGB) -> None:
    """The upper half of a big pipe lying along a roof at `z`, closed at its ends."""
    arc = [
        (-radius * math.cos(math.pi * k / 10), z + radius * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    u0, u1 = u
    for (v0, z0), (v1, z1) in itertools.pairwise(arc):
        skin = [(u0, v0, z0), (u1, v0, z0), (u1, v1, z1), (u0, v1, z1)]
        m.faces.append(Face(skin, color, _outward(skin, ((u0 + u1) / 2, 0.0, z - radius))))
    for end, out in ((u0, -1.0), (u1, 1.0)):
        m.faces.append(Face([(end, v, h) for v, h in arc], shade(color, 0.7), (out, 0.0, 0.0)))


def _walkway(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    tread: RGB,
    sill: RGB,
    longest: float,
) -> None:
    """A walkway along both sides of the model from `v[0]` by a hood out to `v[1]`, in lengths no
    longer than `longest`: its top in `tread`, its edge and its ends in `sill`, washed clean."""
    (u0, u1), (inner, outer), (low, high) = u, v, z
    count = max(1, math.ceil((u1 - u0) / longest))
    for side in (1.0, -1.0):
        a, b = side * inner, side * outer
        for k in range(count):
            c, d = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count
            top = [(c, a, high), (d, a, high), (d, b, high), (c, b, high)]
            edge = [(c, b, low), (d, b, low), (d, b, high), (c, b, high)]
            m.faces.append(Face(top, tread, (0.0, 0.0, 1.0), polish=-1.0))
            m.faces.append(Face(edge, sill, (0.0, side, 0.0), polish=WASHED))
        for end, out in ((u0, -1.0), (u1, 1.0)):
            corners = [(end, a, low), (end, b, low), (end, b, high), (end, a, high)]
            m.faces.append(Face(corners, sill, (out, 0.0, 0.0), polish=WASHED))


def _hood(
    m: Model,
    u: tuple[float, float],
    w: float,
    z: tuple[float, float],
    r: float,
    zones: Zones,
    roof: RGB,
    corners: tuple[float, float] = (0.0, 0.0),
    cuts: tuple[float, ...] = (),
    lids: tuple[float, ...] | None = None,
    face: Zones | None = None,
) -> None:
    """A length of a diesel's hood along `u`, `w` either side of the middle, from its foot to its
    top at `z`, its top edges rounded `r` over: its sides painted in `zones`, its top in `roof`,
    matte. An end with a corner in `corners` (the back's, the front's) has its upright corners
    rounded that much and is closed with a flat end painted as the sides are, or as `face` says.
    Up close each side is one wall between the `cuts` along it, with the zones painted on it, so
    what lies on a wall is never painted over, and its top is one lid between the cuts `lids`, or
    in short lengths."""
    if m.skipping:
        return
    (u0, u1), (foot, top) = u, z
    back, front = corners
    a, b = u0 + back, u1 - front
    heights = tuple(height for height, _ in zones[:-1])
    count = len(heights)
    last = 2 * count + 2 * CAB_ARC + 4

    def paint(span: int, part: int) -> RGB:
        side = part if part <= count else last - part
        return zones[side][1] if side <= count else roof

    def section(half: float, high: float) -> list[tuple[float, float]]:
        return _cab_section(half, high, foot, r, 0.004, heights)

    start = len(m.faces)
    with m.coarse():
        _loft(m, [(a, section(w, top)), (b, section(w, top))], paint, 0.05)
    with m.fine():
        _hood_skin(m, (a, b), w, z, r, zones, roof, cuts, lids)
    for corner, end, out in ((back, u0, -1.0), (front, u1, 1.0)):
        if corner:
            turn = []
            for angle in (0.0, math.pi / 6, math.pi / 3, math.pi / 2):
                inset = corner * (1.0 - math.cos(angle))
                at = end - out * corner * (1.0 - math.sin(angle))
                turn.append((at, section(w - inset, top - inset * 0.6)))
            _loft(m, turn if out > 0 else turn[::-1], paint, 0.05)
            _hood_face(m, end, out, turn[-1][1], face or zones, foot)
    m.faces[start:] = [
        replace(face, polish=-0.8) if face.color == roof else face for face in m.faces[start:]
    ]


def _hood_skin(
    m: Model,
    u: tuple[float, float],
    w: float,
    z: tuple[float, float],
    r: float,
    zones: Zones,
    roof: RGB,
    cuts: tuple[float, ...],
    lids: tuple[float, ...] | None,
) -> None:
    """The sides and the rounded top of a length of hood drawn up close (_hood)."""
    (u0, u1), (foot, top) = u, z

    def stops(at: Iterable[float]) -> list[float]:
        return [u0, *(stop for stop in sorted(at) if u0 < stop < u1), u1]

    for side in (1.0, -1.0):
        for a, b in itertools.pairwise(stops(cuts)):
            v, high = side * w, top - r
            wall = [(a, v, foot), (b, v, foot), (b, v, high), (a, v, high)]
            m.faces.append(_weighed(Face(wall, zones[-1][1], (0.0, side, 0.0))))
            low = foot
            for height, color in zones[:-1]:
                if height > foot and color != zones[-1][1]:
                    parts.plate(m, (a, b), (low, height), v + side * parts.LAYER, color)
                low = max(foot, height)
    arc = _cab_section(w, top, foot, r, 0.0)[1 : CAB_ARC + 2]
    count = max(1, math.ceil((u1 - u0) / 0.05))
    for k in range(count):
        a, b = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count
        for (v0, z0), (v1, z1) in itertools.pairwise(arc):
            for side in (1.0, -1.0):
                skin = [
                    (a, side * v0, z0),
                    (b, side * v0, z0),
                    (b, side * v1, z1),
                    (a, side * v1, z1),
                ]
                m.faces.append(Face(skin, roof, _outward(skin, ((a + b) / 2, 0.0, foot))))
    half = w - r
    if lids is None:
        lids = tuple(u0 + (u1 - u0) * k / count for k in range(1, count))
    for a, b in itertools.pairwise(stops(lids)):
        lid = [(a, -half, top), (b, -half, top), (b, half, top), (a, half, top)]
        m.faces.append(Face(lid, roof, (0.0, 0.0, 1.0)))


def _hood_face(
    m: Model,
    u: float,
    out: float,
    profile: list[tuple[float, float]],
    zones: Zones,
    foot: float,
) -> None:
    """The flat end of a hood at `u`, its outline `profile`, painted in the hood's `zones`: in
    patches far out, up close one wall with the zones painted on it."""
    half = max(v for v, _ in profile)
    top_zone = zones[-2][0] if len(zones) > 1 else foot

    def patch(k: int) -> list[tuple[float, float]]:
        low = zones[k - 1][0] if k else foot
        if k < len(zones) - 1:
            return [(-half, low), (-half, zones[k][0]), (half, zones[k][0]), (half, low)]
        return [(v, z) for v, z in profile if z >= low - 1e-9]

    normal = (out, 0.0, 0.0)
    with m.coarse():
        for k, (_, color) in enumerate(zones):
            m.faces.append(_weighed(Face([(u, v, z) for v, z in patch(k)], color, normal)))
    with m.fine():
        wall = [(v, z) for v, z in profile if z < foot + 1e-9 or z > top_zone + 1e-9]
        m.faces.append(_weighed(Face([(u, v, z) for v, z in wall], zones[-1][1], normal)))
        for k, (_, color) in enumerate(zones[:-1]):
            at = u + out * parts.LAYER
            m.faces.append(Face([(at, v, z) for v, z in patch(k)], color, normal))


def _opening(
    m: Model, u: tuple[float, float], z: tuple[float, float], v: float, color: RGB
) -> None:
    """A big dark opening in both sides of a hood as it shows far out, painted after the zones of
    the hood it lies across."""
    (u0, u1), (z0, z1) = u, z
    with m.coarse():
        for side in (1.0, -1.0):
            at = side * (v + parts.LAYER)
            hole = [(u0, at, z0), (u1, at, z0), (u1, at, z1), (u0, at, z1)]
            m.faces.append(_weighed(Face(hole, color, (0.0, side, 0.0)), 0.95))


def _seams(
    m: Model,
    at: Iterable[float],
    z: tuple[float, float],
    v: float,
    zones: Zones,
    width: float = 0.0012,
) -> None:
    """Upright seams between the doors of a hood on both sides at each `at`, from `z[0]` up to
    `z[1]`, each in a darker shade of the zone it crosses."""
    if not keeping_fine():
        return
    with m.fine():
        for side in parts.both(v):
            for u in at:
                foot = z[0]
                for height, color in zones:
                    head = min(height, z[1])
                    if head > foot:
                        line = (u - width / 2, u + width / 2)
                        parts.plate(m, line, (foot, head), side, shade(color, 0.6))
                        foot = head


def _vents(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    zones: Zones,
    count: int = 6,
) -> None:
    """Louvres pressed into a hood's door on both sides: short slots, each lit along its lower
    lip and dark above it, in the shades of the zone they lie in."""
    if not keeping_fine():
        return
    z0, z1 = z
    step = (z1 - z0) / count
    with m.fine():
        for side in parts.both(v):
            out = math.copysign(1.0, side)
            for k in range(count):
                low = z0 + k * step
                color = next((c for height, c in zones if low < height), zones[-1][1])
                slot, lip = (
                    (low + step * 0.3, low + step * 0.95),
                    (low + step * 0.1, low + step * 0.4),
                )
                parts.plate(m, u, slot, side, shade(color, 0.45))
                parts.plate(m, u, lip, side + out * parts.LAYER, shade(color, 1.1))


def _front_letters(
    m: Model, text: str, at: tuple[float, float], u: float, color: RGB, dot: float
) -> None:
    """`text` painted in GLYPHS on an end of the model at `u`, centred at `at` (v, z) and reading
    from outside, each letter seven dots of `dot` tall and a dot apart."""
    if not keeping_fine():
        return
    middle, height = at
    out = math.copysign(1.0, u)
    columns = sum(len(GLYPHS[c][0]) for c in text) + len(text) - 1
    with m.fine():
        column = 0
        for c in text:
            rows = GLYPHS[c]
            for r, row in enumerate(rows):
                z1 = height + dot * (3.5 - r)
                for k, mark in enumerate(row):
                    if mark != "X" or (k and row[k - 1] == "X"):
                        continue
                    run = len(row[k:]) - len(row[k:].lstrip("X"))
                    a = middle - out * (column + k - columns / 2) * dot
                    b = a - out * run * dot
                    parts.front_plate(m, u, (min(a, b), max(a, b)), (z1 - dot, z1), color)
            column += len(rows[0]) + 1


def _locker(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    doors: int,
) -> None:
    """A low box along both walkways beside a hood, from `v[0]` by the hood out to `v[1]`, its lid
    a tread and its side in `doors` doors hinged at the foot."""
    (u0, u1), (inner, outer), (low, high) = u, v, z
    seam = shade(color, 0.6)
    for side in (1.0, -1.0):
        a, b = side * inner, side * outer
        on = b + side * parts.LAYER
        for k in range(doors):
            c, d = u0 + (u1 - u0) * k / doors, u0 + (u1 - u0) * (k + 1) / doors
            wall = [(c, b, low), (d, b, low), (d, b, high), (c, b, high)]
            lid = [(c, a, high), (d, a, high), (d, b, high), (c, b, high)]
            m.faces.append(Face(wall, color, (0.0, side, 0.0)))
            m.faces.append(Face(lid, TREAD, (0.0, 0.0, 1.0), polish=-1.0))
            with m.fine():
                parts.plate(m, (d - 0.0012, d), (low + 0.003, high - 0.0025), on, seam)
                parts.plate(m, (c, d), (high - 0.0025, high), on, TREAD)
                for share in (0.2, 0.8):
                    at = c + (d - c) * share
                    parts.plate(m, (at - 0.0015, at + 0.0015), (low, low + 0.0025), on, seam)
        for end, out in ((u0, -1.0), (u1, 1.0)):
            corners = [(end, a, low), (end, b, low), (end, b, high), (end, a, high)]
            m.faces.append(Face(corners, color, (out, 0.0, 0.0)))


def _fan(m: Model, u: float, z: float, radius: float, color: RGB, plate: bool = False) -> None:
    """A cooling fan flat under its round grille on a roof at `z`: bars both ways across the dark,
    and in the middle its hub, or a pale round `plate`."""

    def disc(size: float, paint: RGB, layer: int) -> None:
        corners = []
        for k in range(28):
            angle = 2 * math.pi * k / 28
            at = (u + size * math.cos(angle), size * math.sin(angle), z + layer * parts.LAYER)
            corners.append(at)
        m.faces.append(Face(corners, paint, (0.0, 0.0, 1.0), polish=-1.0))

    disc(radius, shade(color, 0.74), 0)
    disc(radius * 0.92, (46, 48, 51), 1)
    bar = shade(color, 0.66)
    for k in range(-5, 6):
        at = k * radius * 0.155
        reach = math.sqrt((radius * 0.92) ** 2 - at**2)
        lie, thin = z + 2 * parts.LAYER, (at - 0.0007, at + 0.0007)
        with m.polished(-1.0):
            parts.roof_plate(m, (u - reach, u + reach), thin, lie, bar)
            parts.roof_plate(m, (u + thin[0], u + thin[1]), (-reach, reach), lie, bar)
    disc(radius * 0.3, shade(color, 1.15 if plate else 0.7), 3)
    if plate:
        disc(radius * 0.24, shade(color, 1.4), 4)


@dataclass(frozen=True)
class CabWall:
    """A flat wall of a cab between two edges, each from a (u, v) at its foot to one at its top,
    from the height `z[0]` up to `z[1]`. `panes` are the windows in it and `open` what another
    part stands against, left out: each the shares across the wall it spans and its heights."""

    foot: tuple[tuple[float, float], tuple[float, float]]
    head: tuple[tuple[float, float], tuple[float, float]]
    z: tuple[float, float]
    panes: tuple[tuple[float, float, float, float], ...] = ()
    open: tuple[tuple[float, float, float, float], ...] = ()
    rim: float = 0.0017

    def at(self, share: float, z: float) -> tuple[float, float, float]:
        up = (z - self.z[0]) / (self.z[1] - self.z[0])
        (a, b), (c, d) = self.foot, self.head
        low = (a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share)
        high = (c[0] + (d[0] - c[0]) * share, c[1] + (d[1] - c[1]) * share)
        return (low[0] + (high[0] - low[0]) * up, low[1] + (high[1] - low[1]) * up, z)

    def draw(self, m: Model, color: RGB, rim: RGB, inside: tuple[float, float, float]) -> None:
        """The wall in tiles that meet edge to edge, so none is ever painted over another: the
        windows, up close a rim round each, and the wall round them, facing away from
        `inside`."""
        (a, b), wide = self.foot, self.rim
        rim_share = wide / (math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0)
        rimmed = [
            (s0 - rim_share, s1 + rim_share, z0 - wide, z1 + wide) for s0, s1, z0, z1 in self.panes
        ]
        glints = [
            (s0 + (s1 - s0) * 0.08, s0 + (s1 - s0) * 0.36, z1 - (z1 - z0) * 0.42, z1 - wide * 0.7)
            for s0, s1, z0, z1 in self.panes
        ]
        boxes = [*self.panes, *self.open, *((*rimmed, *glints) if keeping_fine() else ())]
        across = sorted({0.0, 1.0} | {min(1.0, max(0.0, s)) for box in boxes for s in box[:2]})
        low, high = self.z
        up = sorted({low, high} | {min(high, max(low, z)) for box in boxes for z in box[2:]})

        def within(box: tuple[float, float, float, float], share: float, z: float) -> bool:
            return box[0] < share < box[1] and box[2] < z < box[3]

        def tile(share: float, z: float) -> RGB | None:
            if any(within(box, share, z) for box in self.open):
                return None
            if any(within(box, share, z) for box in self.panes):
                lit = keeping_fine() and any(within(box, share, z) for box in glints)
                return shade(WINDOW, 1.5) if lit else WINDOW
            if keeping_fine() and any(within(box, share, z) for box in rimmed):
                return rim
            return color

        for z0, z1 in itertools.pairwise(up):
            if z1 - z0 < 1e-6:
                continue
            row = [
                (s0, s1, tile((s0 + s1) / 2, (z0 + z1) / 2))
                for s0, s1 in itertools.pairwise(across)
                if s1 - s0 > 1e-6
            ]
            for paint, run in itertools.groupby(row, key=lambda one: one[2]):
                span = list(run)
                if paint is None:
                    continue
                s0, s1 = span[0][0], span[-1][1]
                corners = [self.at(s0, z0), self.at(s1, z0), self.at(s1, z1), self.at(s0, z1)]
                polish = 0.4 if paint in (WINDOW, shade(WINDOW, 1.5)) else 0.0
                m.faces.append(Face(corners, paint, _outward(corners, inside), polish=polish))


@dataclass(frozen=True)
class DE10:
    """The Japanese National Railways' DE10 of 1966, the light diesel that took their branch lines
    and yards over from steam: the cab set off the middle, a long hood over the engine in front of
    it with the radiators behind three tall meshes and the fan on its top, a short hood behind it,
    and an exhaust stack against the cab on each. It rides on five axles, three under the long
    hood and two under the short one, their frames inside the wheels, so the pierced discs and
    the big coil springs stand open between the black tank and the steps. Vermilion under a grey
    top with a white band between them all the way round, white sills and handrails, grey ends
    with red lamps, and its `number` between the headlights of both ends and on the cab."""

    half: float = 0.42
    number: str = "DE10 1001"

    deck = 0.1
    sill = 0.0815
    width = 0.097
    hood = 0.078
    top = 0.2385
    edge = 0.019
    long_end = 0.369
    short_end = -0.369
    joints = (0.2095, 0.0386, -0.0715)
    box_front = 0.148
    tread = 0.138
    cab_front = -0.053
    cab_corner = -0.0835
    cab_back = -0.204
    cab_width = 0.0965
    flat = 0.047
    waist = 0.2135
    eave = 0.2785
    bogies = ((0.304, 0.202, 0.1), (-0.19, -0.296))
    wheel = 0.0315
    zones = ((0.195, DE10_RED), (0.2085, DE10_WHITE), (0.3, DE10_GREY))

    @property
    def frame(self) -> float:
        """Where the end plates stand, the couplers just beyond them."""
        return self.half - 0.028

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._bogies(m)
        self._hoods(m)
        self._radiators(m)
        self._cab(m)
        self._cab_paint(m)
        self._stacks(m)
        self._cab_roof(m)
        for end in (1.0, -1.0):
            self._end(m, end)
        self._rails(m)
        return m

    def _underframe(self, m: Model) -> None:
        """The walkways with their white sills, the frame under them and the black fuel tank
        between the bogies with its straps."""
        f, w, deck = self.frame, self.width, self.deck
        _walkway(m, (-0.35, 0.35), (self.hood, w), (self.sill, deck), TREAD, DE10_SILL, 0.05)
        _boxes_along(m, (-f + 0.03, f - 0.03), (-0.066, 0.066), (0.064, self.sill), UNDERFRAME)
        black = (34, 34, 37)
        tank = [
            (u, [(v, 0.108 - z) for v, z in _cab_section(0.088, 0.08, 0.028, 0.02, 0.02)])
            for u in (-0.154, 0.052)
        ]
        _loft(m, tank, lambda span, part: black, 0.05)
        for (u, points), out in ((tank[0], -1.0), (tank[1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], black, (out, 0.0, 0.0)))
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                face = side * (0.088 + parts.LAYER)
                for u in (-0.112, -0.004):
                    parts.plate(m, (u - 0.005, u + 0.005), (0.0485, 0.0795), face, (58, 58, 62))
                    bolts = side * (0.088 + 2 * parts.LAYER)
                    for du in (-0.0028, 0.0028):
                        parts.plate(
                            m, (u + du - 0.0008, u + du + 0.0008), (0.074, 0.0756), bolts, STEEL
                        )

    def _bogies(self, m: Model) -> None:
        """Three axles under the long hood and two under the short one: pierced wheel discs
        outside the frames, the big coil springs between them, the links along them and the
        sandboxes at the ends of each bogie."""
        r = self.wheel
        steel = (98, 96, 96)
        for axles in self.bogies:
            front, back = axles[0], axles[-1]
            middle = (front + back) / 2
            span = (back - 0.02, front + 0.02)
            _boxes_along(m, span, (-0.054, 0.054), (0.026, 0.06), shade(DE10_TRUCK, 0.8), 0.05)
            m.wheels(list(axles), r, DE10_WHEEL, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, r, 0.075, DE10_WHEEL)
            for out, end in ((1.0, front), (-1.0, back)):
                box = tuple(sorted((end + out * 0.02, end + out * 0.042)))
                for v in ((0.07, 0.092), (-0.092, -0.07)):
                    m.box(box, v, (0.052, 0.079), DE10_TRUCK)
            if not keeping_fine():
                continue
            if len(axles) == 3:
                coils = (front - 0.024, back + 0.024)
            else:
                coils = (middle + 0.0125, middle - 0.0125)
            with m.fine(), m.polished(-1.0):
                for side in (1.0, -1.0):
                    for u in axles:
                        for k in range(5):
                            angle = 2 * math.pi * (k + 0.25) / 5
                            hole = (u + 0.56 * r * math.cos(angle), r + 0.56 * r * math.sin(angle))
                            face = side * (0.087 + 2.5 * parts.LAYER)
                            parts.ring(m, *hole, 0.0034, face, (28, 27, 28), 8)
                    for u in coils:
                        _coil(m, u, side * 0.087, (0.018, 0.072), 0.0096, steel, 6)
                        pad = tuple(sorted((side * 0.076, side * 0.098)))
                        m.box((u - 0.0115, u + 0.0115), pad, (0.012, 0.018), DE10_TRUCK)
                    link = tuple(sorted((side * 0.0885, side * 0.0915)))
                    for u0, u1 in itertools.pairwise(sorted(axles)):
                        m.box((u0 + 0.003, u1 - 0.003), link, (r - 0.0062, r - 0.0022), DE10_WHEEL)

    def _hoods(self, m: Model) -> None:
        """Both hoods in lengths between the grey strips over their joints: the radiators at the
        front, the engine's doors with their louvres, half hidden behind the box along the
        walkway that runs on into the cab, the filters' grille by the cab, and the short hood
        behind it with the rungs up its side."""
        w, deck, top, zones = self.hood, self.deck, self.top, self.zones
        a, c, d = self.joints
        b, tread, short = self.box_front, self.tread, self.cab_back
        strip = shade(DE10_GREY, 1.2)
        wide = 0.0018
        doors = tuple(b - 0.0275 * k for k in range(4))
        rear = tuple(short - at for at in (0.03, 0.061, 0.1, 0.1245))
        lengths = (
            ((a + wide, self.long_end), deck, (0.0, 0.016), self._panels()[1:3], ()),
            ((b, a - wide), deck, (0.0, 0.0), (a - 0.029,), ()),
            ((c + wide, b), tread, (0.0, 0.0), doors[1:], ()),
            ((d + wide, c - wide), tread, (0.0, 0.0), (c - 0.052,), ()),
            ((self.short_end, short), deck, (0.016, 0.0), rear, (short - 0.037,)),
        )
        for u, foot, corners, cuts, lids in lengths:
            _hood(m, u, w, (foot, top), self.edge, zones, DE10_GREY, corners, cuts, lids)
        for at, foot in ((a, deck), (c, tread), (d, tread)):
            span, plain = (at - wide, at + wide), ((0.3, strip),)
            _hood(m, span, w + 0.0006, (foot, top + 0.0006), self.edge, plain, strip)
        _locker(m, (self.cab_corner, b), (w, self.cab_width - 0.0005), (deck, tread), DE10_RED, 4)
        side = w + 3 * parts.LAYER
        edge = top - self.edge
        _seams(m, (a - 0.0285,), (deck, edge), side, zones)
        _seams(m, (doors[0] - 0.0006, *(u - 0.0006 for u in doors[1:])), (tread, edge), side, zones)
        _seams(m, (c - 0.0165, c - 0.0514, c - 0.084), (tread, edge), side, zones)
        _seams(m, (*(u + 0.0006 for u in rear), short - 0.146), (deck, edge), side, zones)
        vents = [a - 0.0158, a - 0.0452, *(u - 0.0142 for u in doors[:3]), doors[3] - 0.0118]
        for u in vents:
            _vents(m, (u - 0.0062, u + 0.0062), (0.19, 0.2135), side, zones, 6)
        for u0, u1 in ((0.036, 0.048), (0.066, 0.089), (0.105, 0.115)):
            _vents(m, (short - u1, short - u0), (0.1925, 0.2135), side, zones, 6)
        if not keeping_fine():
            return
        handle = shade(DE10_RED, 0.42)
        with m.fine():
            for v in (side, -side):
                out = math.copysign(1.0, v)
                at = v + out * parts.LAYER
                grille = ((c - 0.0505, c - 0.0178), (c - 0.0828, c - 0.0528))
                for u in grille:
                    parts.plate(m, u, (0.1875, 0.2165), v, shade(DE10_GREY, 0.72))
                    for k in range(8):
                        z = 0.189 + k * 0.0033
                        parts.plate(m, u, (z, z + 0.0021), at, (44, 40, 40))
                for u in (a - 0.0245, a - 0.0325, doors[1] + 0.0035, doors[2] - 0.0045, c - 0.047):
                    parts.plate(m, (u - 0.0009, u + 0.0009), (0.16, 0.168), at, handle)
                for k in range(4):
                    z = 0.122 + k * 0.021
                    parts.plate(m, (short - 0.1185, short - 0.1065), (z, z + 0.0024), at, handle)
            self._hatches(m)

    def _hatches(self, m: Model) -> None:
        """The hatches on top of the hoods over the engine and the heating boiler, with the eyes
        they are lifted by."""
        a, c, d = self.joints
        b = self.box_front
        on = self.top + parts.LAYER
        line, plate = shade(DE10_GREY, 0.72), shade(DE10_GREY, 0.94)
        hatches = (
            (c + 0.006, b - 0.004, 0.05),
            (b + 0.005, a - 0.007, 0.042),
            (d + 0.052, c - 0.007, 0.046),
            (self.short_end + 0.022, self.cab_back - 0.043, 0.048),
        )
        for u0, u1, v in hatches:
            with m.polished(-0.8):
                parts.roof_plate(m, (u0, u1), (-v, v), on, line)
                inner = (u0 + 0.0012, u1 - 0.0012)
                parts.roof_plate(m, inner, (-v + 0.0012, v - 0.0012), on + parts.LAYER, plate)
            for side in (1.0, -1.0):
                for u in (u0 + 0.008, u1 - 0.008):
                    eye = [(u, side * (v - 0.006), on), (u, side * (v - 0.006), on + 0.0045)]
                    _tube(m, eye, 0.0016, line)

    def _panels(self) -> tuple[float, ...]:
        """Where each of the three radiator meshes along the long hood's front starts, and where
        the last one ends."""
        back, front = self.joints[0] + 0.0035, self.long_end - 0.018
        return tuple(back + (front - back) * k / 3 for k in range(4))

    def _radiators(self, m: Model) -> None:
        """Three tall meshes over the radiators in each side of the long hood's front, painted as
        the hood is round them, with the water sprays' slots over them and rails along the roof's
        edges, and the big fan on its top."""
        w, top = self.hood, self.top
        low, high = self.deck + 0.004, top - self.edge
        stops = self._panels()
        for u0, u1 in itertools.pairwise(stops):
            _opening(m, (u0 + 0.002, u1 - 0.002), (low + 0.002, 0.2085), w, (74, 50, 44))
        with m.coarse():
            m.box((0.245, 0.321), (-0.038, 0.038), (top, top + 0.002), shade(DE10_GREY, 0.75))
        if not keeping_fine():
            return
        tall = (low + 0.0014, 0.2122)
        with m.fine():
            _fan(m, (stops[0] + stops[3]) / 2, top + parts.LAYER, 0.05, DE10_GREY, True)
            for side in (1.0, -1.0):
                on = [side * (w + (k + 3) * parts.LAYER) for k in range(4)]
                for u0, u1 in itertools.pairwise(stops):
                    hole = (u0 + 0.0022, u1 - 0.0022)
                    foot = self.deck
                    for height, color in self.zones:
                        part = (max(tall[0], foot), min(tall[1], height))
                        rim = (max(low, foot), min(high, height))
                        foot = height
                        parts.plate(
                            m, (hole[0] - 0.0012, hole[1] + 0.0012), rim, on[0], shade(color, 0.8)
                        )
                        parts.plate(m, hole, part, on[1], (40, 33, 32))
                        self._mesh(m, hole, part, tall[0], on[2], shade(color, 0.48))
                    for share in (0.3, 0.7):
                        at = u0 + (u1 - u0) * share
                        slot = (0.2148, 0.2176)
                        parts.plate(m, (at - 0.003, at + 0.003), slot, on[3], HOSE)
                    rail = [
                        (u0 + 0.004, side * 0.0665, top - 0.003),
                        (u0 + 0.005, side * 0.0665, top + 0.0035),
                        (u1 - 0.005, side * 0.0665, top + 0.0035),
                        (u1 - 0.004, side * 0.0665, top - 0.003),
                    ]
                    _tube(m, rail, 0.0013, shade(DE10_GREY, 1.36))

    @staticmethod
    def _mesh(
        m: Model,
        u: tuple[float, float],
        z: tuple[float, float],
        foot: float,
        v: float,
        color: RGB,
    ) -> None:
        """Expanded metal over a dark opening: thin strands slanting both ways across the part of
        it at the heights `z`, the opening starting at `foot`."""
        (u0, u1), (z0, z1) = u, z
        lean, step = 0.5, 0.0064
        for k in range(math.ceil((u1 - u0 + (z1 - foot) * lean) / step)):
            start = u0 - (z1 - foot) * lean + (k + 0.5) * step
            ends = []
            for at in (z0 + 0.0008, z1 - 0.0008):
                along = start + (z1 - at) * lean
                held = min(u1 - 0.0004, max(u0 + 0.0004, along))
                ends.append((held, at + (along - held) / lean))
            (ua, za), (ub, zb) = ends
            if za >= zb:
                continue
            parts.bar(m, (ua, za), (ub, zb), 0.0011, v, color)
            parts.bar(m, (u0 + u1 - ua, za), (u0 + u1 - ub, zb), 0.0011, v, color)

    def _cab(self, m: Model) -> None:
        """The cab: upright below the white band, its sides leaning in above it, its front
        corners swept back to its sides. Two windows look over each hood either side of the
        stack, a taller one stands in each corner and by each walkway at the back, and three
        panes fill each side."""
        uf, uc, ub, w, flat = (
            self.cab_front,
            self.cab_corner,
            self.cab_back,
            self.cab_width,
            self.flat,
        )
        deck, waist, eave, hood, top = self.deck, self.waist, self.eave, self.hood, self.top
        lean, narrow = w - 0.012, flat - 0.004
        inside = ((uf + ub) / 2, 0.0, 0.2)
        dark = (40, 38, 40)
        arc, shoulder = top - self.edge, hood - self.edge
        met = (hood - flat) / (w - flat)
        under = (shoulder - flat) / (w - flat)
        low, high = 0.2195, 0.2718
        inner = (0.2425, high)
        for side in (1.0, -1.0):
            wall = [
                (ub, side * w, deck),
                (uc, side * w, deck),
                (uc, side * w, waist),
                (ub, side * w, waist),
            ]
            m.faces.append(Face(wall, DE10_RED, (0.0, side, 0.0)))
            third = 1.0 / 3
            panes = tuple(
                (k * third + 0.022, (k + 1) * third - 0.022, 0.2195, 0.2735) for k in range(3)
            )
            CabWall(
                ((ub, side * w), (uc, side * w)),
                ((ub, side * lean), (uc - 0.001, side * lean)),
                (waist, eave),
                panes,
            ).draw(m, DE10_RED, shade(DE10_WHITE, 0.94), inside)
            CabWall(
                ((uf, side * flat), (uc, side * w)),
                ((uf, side * flat), (uc, side * w)),
                (self.tread, waist),
                open=((0.0, met, 0.0, 1.0),),
            ).draw(m, DE10_RED, dark, inside)
            CabWall(
                ((uf, side * flat), (uc, side * w)),
                ((uf, side * narrow), (uc - 0.001, side * lean)),
                (waist, eave),
                ((0.17, 0.86, low, high),),
                ((0.0, met, 0.0, arc), (0.0, under, 0.0, top)),
            ).draw(m, DE10_RED, dark, inside)
        CabWall(
            ((uf, -flat), (uf, flat)),
            ((uf, -narrow), (uf, narrow)),
            (top, eave),
            ((0.06, 0.29, *inner), (0.71, 0.94, *inner)),
        ).draw(m, DE10_RED, dark, inside)
        CabWall(
            ((ub, -w), (ub, w)), ((ub, -w), (ub, w)), (deck, waist), open=(self._behind(w, hood),)
        ).draw(m, DE10_RED, dark, inside)
        doors = (0.02, 0.098)
        CabWall(
            ((ub, -w), (ub, w)),
            ((ub, -lean), (ub, lean)),
            (waist, eave),
            (
                (*doors, low, high),
                (1.0 - doors[1], 1.0 - doors[0], low, high),
                (0.17, 0.4, *inner),
                (0.6, 0.83, *inner),
            ),
            (self._behind(w, hood, arc), self._behind(w, shoulder, top)),
        ).draw(m, DE10_RED, dark, inside)

    @staticmethod
    def _behind(w: float, v: float, z: float = 1.0) -> tuple[float, float, float, float]:
        """The part of the cab's back wall, `w` either side of the middle, that a hood `v` either
        side and `z` high stands against."""
        return (0.5 - v / w / 2, 0.5 + v / w / 2, 0.0, z)

    def _cab_paint(self, m: Model) -> None:
        """What is painted and bolted on the cab below its windows: the white band all round it,
        the number on each side between the pale rubber plates that guard the token catcher, the
        doors of the lockers under it and the builder's plate."""
        w, uf, uc, ub = self.cab_width, self.cab_front, self.cab_corner, self.cab_back
        low, high = self.zones[0][0], self.zones[1][0]
        with m.coarse():
            m.panel((ub, uc), (low, high), w + 0.0006, DE10_WHITE)
        if not keeping_fine():
            return
        seam = shade(DE10_RED, 0.6)
        met = (self.hood - self.flat) / (w - self.flat)
        with m.fine():
            for side in (1.0, -1.0):
                on = [side * (w + (k + 1) * parts.LAYER) for k in range(3)]
                parts.plate(m, (ub, uc), (low, high), on[0], DE10_WHITE)
                for u in (uc - 0.0085, ub + 0.0095):
                    parts.plate(
                        m, (u - 0.0032, u + 0.0032), (0.157, 0.2065), on[1], (204, 206, 206)
                    )
                parts.plate(m, (ub, uc), (0.1378, 0.139), on[0], seam)
                for k in range(1, 5):
                    u = ub + (uc - ub) * k / 5
                    parts.plate(m, (u - 0.0006, u + 0.0006), (self.deck, 0.1378), on[0], seam)
                    parts.plate(m, (u - 0.013, u - 0.011), (0.131, 0.134), on[0], seam)
                parts.plate(
                    m, (ub + 0.005, ub + 0.019), (0.112, 0.124), on[0], shade(DE10_RED, 0.74)
                )
                parts.plate(
                    m, (ub + 0.0062, ub + 0.0178), (0.1132, 0.1228), on[1], shade(DE10_RED, 0.9)
                )
                for u, color in ((uc - 0.021, (46, 92, 160)), (uc - 0.031, (206, 150, 44))):
                    parts.plate(m, (u - 0.004, u + 0.004), (0.1966, 0.207), on[1], (245, 244, 238))
                    parts.plate(m, (u - 0.003, u + 0.003), (0.1977, 0.2059), on[2], color)
                a = (uf + (uc - uf) * met, side * self.hood)
                quad = [(*a, low), (uc, side * w, low), (uc, side * w, high), (*a, high)]
                normal = _outward(quad, ((uf + ub) / 2, 0.0, (low + high) / 2))
                proud = [(u + normal[0] * 0.0008, v + normal[1] * 0.0008, z) for u, v, z in quad]
                m.faces.append(Face(proud, DE10_WHITE, normal))
                strip = tuple(sorted((side * self.hood, side * w)))
                parts.front_plate(m, ub - parts.LAYER, strip, (low, high), DE10_WHITE)
        spot = ((ub + uc) / 2 + 0.001, 0.1765)
        _letters(m, self.number, spot, w + 2 * parts.LAYER, (226, 226, 220), 0.0018)

    def _cab_roof(self, m: Model) -> None:
        """The cab's roof, rounded down to the vermilion over the windows at its front and back
        and grey down to the eaves along its sides, with the ventilator in its middle, the
        horns and the whistle at its front and a rail along each side."""
        uf, uc, ub, w, flat = (
            self.cab_front,
            self.cab_corner,
            self.cab_back,
            self.cab_width,
            self.flat,
        )
        eave = self.eave

        def plan(inset: float, side: float, rise: float) -> list[tuple[float, float, float]]:
            """The roof's outline `rise` over the eaves, drawn in from its ends and its sides."""
            z = eave + rise
            half, middle = w - 0.012 - side, flat - 0.004 - side * 0.35
            a, b, c = uf - inset, uc - 0.001 - inset * 0.7, ub + inset
            return [
                (a, middle, z),
                (b, half, z),
                (c, half, z),
                (c, -half, z),
                (b, -half, z),
                (a, -middle, z),
            ]

        rings = [
            plan(0.0, 0.0, 0.0),
            plan(0.0012, 0.0022, 0.0062),
            plan(0.006, 0.0075, 0.0118),
            plan(0.0145, 0.0185, 0.0172),
            plan(0.028, 0.0375, 0.021),
        ]
        inside = ((uf + ub) / 2, 0.0, 0.2)
        roof = shade(DE10_GREY, 1.06)
        for level, (low, high) in enumerate(itertools.pairwise(rings)):
            for k in range(6):
                j = (k + 1) % 6
                quad = [low[k], low[j], high[j], high[k]]
                color = roof if level >= 2 or k in (1, 3) else DE10_RED
                matte = -0.8 if color == roof else 0.0
                m.faces.append(Face(quad, color, _outward(quad, inside), polish=matte))
        m.faces.append(Face(rings[-1], roof, (0.0, 0.0, 1.0), polish=-0.8))
        if not keeping_fine():
            return
        top = rings[-1][0][2]
        middle = (uf + ub) / 2 - 0.006
        with m.fine(), m.polished(-0.6):
            m.box(
                (middle - 0.013, middle + 0.013),
                (-0.016, 0.016),
                (top, top + 0.002),
                shade(roof, 0.9),
            )
            m.cylinder_up(middle, 0.0072, (top + 0.002, top + 0.015), shade(roof, 0.92), 12)
            for v in (-0.018, -0.03):
                start = len(m.faces)
                m.cylinder_along(
                    (uf - 0.05, uf - 0.028), 0.0034, top + 0.0035, (88, 88, 92), SEAL, 10
                )
                m.move(start, 0.0, v)
            start = len(m.faces)
            m.cylinder_up(uf - 0.037, 0.004, (top - 0.003, top + 0.016), HOSE, 10)
            m.move(start, 0.0, 0.024)
            for rail in _either_side(
                [
                    (ub + 0.026, 0.05, top - 0.003),
                    (ub + 0.027, 0.05, top + 0.0035),
                    (uf - 0.043, 0.05, top + 0.0035),
                    (uf - 0.042, 0.05, top - 0.003),
                ]
            ):
                _tube(m, rail, 0.0012, shade(roof, 1.2))

    def _stacks(self, m: Model) -> None:
        """The grey exhaust stacks, the engine's against the cab's front and the steam heating
        boiler's against its back, each rising from its hood to the roof."""
        pipe = shade(DE10_GREY, 1.1)
        foot, top = self.top - 0.002, self.eave + 0.0185
        for u, inward in ((self.cab_front + 0.0185, -1.0), (self.cab_back - 0.0165, 1.0)):
            radius = 0.0162 if inward < 0 else 0.0142
            wall = self.cab_front if inward < 0 else self.cab_back
            block = tuple(sorted((u, wall)))
            with m.polished(-1.0):
                m.box(block, (-radius * 0.72, radius * 0.72), (foot, top - 0.004), pipe)
                m.cylinder_up(u, radius, (foot, top), pipe, 18)
            if not keeping_fine():
                continue
            with m.fine():
                for k, (size, color) in enumerate(((0.86, shade(pipe, 0.55)), (0.72, SOOT))):
                    mouth = [
                        (
                            u + size * radius * math.cos(2 * math.pi * j / 18),
                            size * radius * math.sin(2 * math.pi * j / 18),
                            top + (k + 1) * parts.LAYER,
                        )
                        for j in range(18)
                    ]
                    m.faces.append(Face(mouth, color, (0.0, 0.0, 1.0), polish=-1.0))

    def _end(self, m: Model, end: float) -> None:
        """An end: the grey plate with its red lamps, jumpers, hoses and coupler, the steps at its
        corners and the black plough under it."""
        f, w, deck = self.frame, self.width, self.deck
        face = end * f
        plate = tuple(sorted((end * (f - 0.024), face)))
        low, behind = 0.051, face - end * 0.024
        for u, way in ((face, end), (behind, -end)):
            wall = [(u, -w, low), (u, w, low), (u, w, deck), (u, -w, deck)]
            m.faces.append(Face(wall, DE10_BEAM, (way, 0.0, 0.0)))
        for side in (1.0, -1.0):
            flank = [
                (behind, side * w, low),
                (face, side * w, low),
                (face, side * w, deck),
                (behind, side * w, deck),
            ]
            m.faces.append(Face(flank, DE10_BEAM, (0.0, side, 0.0)))
        foot = end * (f - 0.024)
        inner = tuple(sorted((end * (self.long_end - 0.017), foot)))
        near = tuple(sorted((end * 0.35, foot)))
        hood = self.hood
        for (u0, u1), (v0, v1) in (
            (plate, (-w, w)),
            (inner, (-hood, hood)),
            (near, (hood, w)),
            (near, (-w, -hood)),
        ):
            lid = [(u0, v0, deck), (u1, v0, deck), (u1, v1, deck), (u0, v1, deck)]
            m.faces.append(Face(lid, TREAD, (0.0, 0.0, 1.0), polish=-1.0))
        parts.coupler(m, face, 0.07)
        self._plough(m, end)
        step = shade(DE10_BEAM, 0.72)
        with m.polished(-1.0):
            for side in (1.0, -1.0):
                out = tuple(sorted((side * 0.068, side * (w + 0.002))))
                recess = tuple(sorted((end * 0.3505, end * (f - 0.024))))
                for z in (0.077, 0.054):
                    m.box(recess, out, (z, z + 0.003), step)
                low = tuple(sorted((side * 0.079, side * (w + 0.007))))
                m.box(tuple(sorted((end * 0.35, end * (f - 0.002)))), low, (0.031, 0.034), step)
                hanger = tuple(sorted((end * (f - 0.007), end * (f - 0.002))))
                m.box(hanger, low, (0.034, 0.053), step)
        if not keeping_fine():
            return
        with m.fine():
            on = [face + end * (k + 1) * parts.LAYER for k in range(4)]
            for v in (-0.0815, 0.0815):
                parts.front_ring(m, on[0], 0.086, 0.0085, shade(DE10_BEAM, 0.55), v, 14)
                parts.front_ring(m, on[1], 0.086, 0.0062, (132, 24, 26), v, 12)
                parts.front_ring(m, on[2], 0.0872, 0.003, parts.TAIL_LAMP, v, 8)
            for v in (-0.0585, 0.0585):
                box = tuple(sorted((face, face + end * 0.005)))
                m.box(box, (v - 0.0075, v + 0.0075), (0.076, 0.0965), shade(DE10_BEAM, 0.74))
                front = face + end * (0.005 + parts.LAYER)
                parts.front_ring(m, front, 0.087, 0.0048, shade(DE10_BEAM, 1.1), v, 10)
            for v, color in ((-0.07, parts.BRIGHT), (-0.046, BRASS), (0.046, parts.BRIGHT)):
                knob = tuple(sorted((face, face + end * 0.007)))
                m.box(knob, (v - 0.0022, v + 0.0022), (0.062, 0.066), color)
            for v in (-0.046, 0.046, 0.07):
                hose = [
                    (face + end * 0.006, v, 0.064),
                    (face + end * 0.014, v * 0.98, 0.054),
                    (face + end * 0.013, v * 0.86, 0.04),
                    (face + end * 0.008, v * 0.74, 0.038),
                ]
                _tube(m, hose, 0.0023, HOSE)
            lever = [
                (face + end * 0.003, -0.094, 0.08),
                (face + end * 0.007, -0.088, 0.1035),
                (face + end * 0.007, -0.02, 0.0985),
                (face + end * 0.007, 0.02, 0.0985),
                (face + end * 0.007, 0.088, 0.1035),
                (face + end * 0.003, 0.094, 0.08),
            ]
            _tube(m, lever, 0.0014, shade(DE10_BEAM, 0.7))
        self._hood_end(m, end)

    def _hood_end(self, m: Model, end: float) -> None:
        """The face of a hood: the white of its band widened up between the headlights for the
        number, the headlights in their square bezels, the doors with their louvres and the grab
        rails over them."""
        u = self.long_end if end > 0 else self.short_end
        on = [u + end * (k + 3) * parts.LAYER for k in range(5)]
        deck, top = self.deck, self.top
        seam = shade(DE10_RED, 0.6)
        with m.fine():
            parts.front_plate(m, on[0], (-0.056, 0.056), (0.2085, 0.2225), DE10_WHITE)
            for v in (-0.0435, 0.0435):
                parts.front_plate(m, on[1], (v - 0.0125, v + 0.0125), (0.193, 0.2235), DE10_WHITE)
                bezel = shade(DE10_BEAM, 0.9)
                parts.front_plate(m, on[2], (v - 0.0108, v + 0.0108), (0.1947, 0.2218), bezel)
                parts.front_ring(m, on[3], 0.2082, 0.0094, (86, 88, 90), v, 14)
                parts.front_ring(m, on[4], 0.2082, 0.0078, parts.LAMP, v, 14)
            for v in (-0.034, 0.0, 0.034):
                parts.front_plate(m, on[0], (v - 0.0006, v + 0.0006), (deck, 0.192), seam)
            for v in (-0.0225, 0.0225) if end > 0 else (-0.048, -0.0165, 0.0165, 0.048):
                for k in range(7):
                    z = 0.112 + k * 0.0038
                    parts.front_plate(m, on[0], (v - 0.0062, v + 0.0062), (z, z + 0.0021), seam)
            for v in (-0.029, 0.029):
                grab = [
                    (u - end * 0.002, v - 0.021, top - 0.006),
                    (u + end * 0.004, v - 0.02, top - 0.006),
                    (u + end * 0.004, v + 0.02, top - 0.006),
                    (u - end * 0.002, v + 0.021, top - 0.006),
                ]
                _tube(m, grab, 0.0012, DE10_WHITE)
        _front_letters(m, self.number, (0.0, 0.2105), on[1], (58, 60, 64), 0.0012)

    def _plough(self, m: Model, end: float) -> None:
        """The black snow plough under an end: two low plates swept back from its middle."""
        f = self.frame - 0.004
        for side in (1.0, -1.0):
            a, b = (end * f, 0.0), (end * (f - 0.02), side * 0.082)
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            normal = (end * abs(b[1] - a[1]) / length, side * abs(b[0] - a[0]) / length, 0.0)
            corners = [(*a, 0.008), (*b, 0.008), (*b, 0.051), (*a, 0.051)]
            m.faces.append(Face(corners, (42, 41, 43), normal))
            back = (-normal[0], -normal[1], 0.0)
            m.faces.append(Face(corners[::-1], (28, 27, 29), back))

    def _rails(self, m: Model) -> None:
        """The white handrails: two bent rails either side of each end with a chain between them,
        a hoop over the walkway by each end of the hoods and by the cab's back doors, and a grab
        rail up each corner of the cab."""
        if not keeping_fine():
            return
        deck, v, w = self.deck, self.width - 0.004, self.cab_width
        rail, thick = deck + 0.062, 0.0018
        with m.fine():
            for end in (1.0, -1.0):
                u = end * (self.frame - 0.002)
                foot = u + end * 0.004
                bent = [
                    (foot, 0.099, 0.06),
                    (foot, 0.099, 0.084),
                    (u, 0.0775, rail),
                    (u, 0.0385, rail),
                    (u, 0.034, deck),
                ]
                for points in (
                    *_either_side(bent),
                    *_either_side([(u, 0.0655, deck), (u, 0.0655, rail)]),
                ):
                    _tube(m, points, thick, DE10_WHITE)
                chain = [
                    (u, 0.0385 - 0.077 * k / 6, rail - 0.007 - 0.011 * math.sin(math.pi * k / 6))
                    for k in range(7)
                ]
                _tube(m, chain, 0.0009, (150, 146, 138))
            for u0, u1 in ((0.3095, 0.345), (-0.236, -0.2075), (-0.345, -0.313)):
                lean = 0.004 if u0 > 0 else -0.004
                hoop = [
                    (u0 - lean, v, deck),
                    (u0, v, rail + 0.008),
                    (u1, v, rail + 0.008),
                    (u1, v, deck),
                ]
                for points in _either_side(hoop):
                    _tube(m, points, thick, DE10_WHITE)
            for u in (self.cab_corner + 0.0015, self.cab_back - 0.0015):
                for points in _either_side([(u, w + 0.001, 0.219), (u, w - 0.0065, 0.262)]):
                    _tube(m, points, 0.0012, DE10_WHITE)


@dataclass(frozen=True)
class DF7:
    """The Dongfeng 7 of 1982, the heavy shunter of China's big marshalling yards: a short hood in
    front with a drum of a headlight on its top, the cab behind it under a roof sloping down over
    its side windows, and a long hood as tall as the cab, with the big shutters of its radiators
    at its back, the silencers' drums along its roof and louvred doors by the cab, on six axles
    in two bogies with white tyres. In its railways' blue under a grey roof, with a white band
    along the sides that turns down into a V on each end, white sills and two-rail handrails,
    striped end plates over red ploughs, and its `number` on the ends, the hood and the cab."""

    half: float = 0.53
    number: str = "0140"

    deck = 0.11
    sill = 0.0905
    width = 0.1
    hood = 0.066
    top = 0.31
    edge = 0.022
    nose_top = 0.264
    nose_edge = 0.02
    long_end = -0.478
    nose_end = 0.4615
    joints = (-0.406, -0.191, 0.001, 0.093)
    locker = (0.1, 0.1265)
    cab = (0.259, 0.368)
    cab_width = 0.096
    waist = 0.2125
    eave = 0.2657
    ridge = 0.05
    crown = 0.3135
    walk = (-0.458, 0.468)
    bogies = (-0.293, 0.259)
    axle = 0.1
    wheel = 0.034
    rail = 0.072
    zones = ((0.198, DF_BLUE), (0.2105, DF_WHITE), (0.4, DF_BLUE))

    @property
    def frame(self) -> float:
        """Where the end plates stand, the couplers just beyond them."""
        return self.half - 0.028

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._bogies(m)
        self._long_hood(m)
        self._radiators(m)
        self._doors(m)
        self._hood_roof(m)
        self._nose(m)
        self._cab(m)
        self._cab_roof(m)
        for end in (1.0, -1.0):
            self._hood_end(m, end)
            self._end(m, end)
        self._rails(m)
        return m

    def _underframe(self, m: Model) -> None:
        """The walkways with their white sills, deeper between the bogies, the frame under them,
        and the fuel tank with the battery boxes along its sides."""
        deck, w = self.deck, self.width
        back, front = self.walk
        _walkway(m, (back, front), (self.hood, w), (self.sill, deck), TREAD, DF_WHITE, 0.06)
        _boxes_along(m, (back, front), (-0.07, 0.07), (0.07, self.sill), shade(DF_TRUCK, 0.6))
        tank = [
            (u, [(v, 0.114 - z) for v, z in _cab_section(0.088, 0.088, 0.03, 0.02, 0.02)])
            for u in (-0.1, 0.094)
        ]
        _loft(m, tank, lambda span, part: DF_TRUCK, 0.05)
        for (u, points), out in ((tank[0], -1.0), (tank[1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], DF_TRUCK, (out, 0.0, 0.0)))
        for side in (1.0, -1.0):
            v = side * w
            belly = [
                (-0.175, v, self.sill),
                (-0.145, v, 0.0835),
                (0.12, v, 0.0835),
                (0.15, v, self.sill),
            ]
            m.faces.append(Face(belly, DF_WHITE, (0.0, side, 0.0), polish=WASHED))
        if not keeping_fine():
            return
        seam = shade(DF_TRUCK, 0.6)
        with m.fine():
            for side in (1.0, -1.0):
                on = side * (0.088 + parts.LAYER)
                parts.plate(m, (-0.096, 0.07), (0.0475, 0.0825), on, shade(DF_TRUCK, 1.16))
                for k in range(6):
                    u = -0.096 + 0.166 * k / 5
                    line = (u - 0.0007, u + 0.0007)
                    parts.plate(m, line, (0.0475, 0.0825), on + side * parts.LAYER, seam)
                    if k < 5:
                        latch = (u + 0.014, u + 0.019)
                        parts.plate(m, latch, (0.0775, 0.0795), on + side * parts.LAYER, seam)
                works = [
                    (-0.028, 0.0985),
                    (-0.016, 0.0985),
                    (-0.013, 0.1015),
                    (-0.016, 0.1045),
                    (-0.028, 0.1045),
                    (-0.031, 0.1015),
                ]
                badge = [(u, side * (w + parts.LAYER), z) for u, z in works]
                m.faces.append(Face(badge, DF_RED, (0.0, side, 0.0)))

    def _bogies(self, m: Model) -> None:
        """Two three-axle bogies in the grey-green of the running gear: white tyres, round axle
        boxes between pairs of coil springs under the frames, brake cylinders, sandboxes and
        the bracket each bogie pulls the engine by."""
        a, r = self.axle, self.wheel
        light, dark = shade(DF_TRUCK, 1.2), shade(DF_TRUCK, 0.62)
        for c in self.bogies:
            axles = [c - a, c, c + a]
            _boxes_along(
                m, (c - a - 0.02, c + a + 0.02), (-0.056, 0.056), (0.028, 0.062), dark, 0.05
            )
            m.wheels(axles, r, dark, 0.075)
            for u in axles:
                self._wheel(m, u)
            with m.polished(-1.0):
                for v in ((0.0885, 0.0965), (-0.0965, -0.0885)):
                    _boxes_along(
                        m, (c - a - 0.034, c + a + 0.034), v, (0.0635, 0.078), DF_TRUCK, 0.09
                    )
            if not keeping_fine():
                continue
            with m.fine(), m.polished(-1.0):
                for side in (1.0, -1.0):
                    outer = tuple(sorted((side * 0.0885, side * 0.1)))
                    for u in axles:
                        m.box((u - 0.0095, u + 0.0095), outer, (0.0235, 0.0635), light)
                        on = side * (0.1 + parts.LAYER)
                        parts.ring(m, u, r, 0.0088, on, shade(DF_TRUCK, 0.9), 12)
                        parts.ring(m, u, r, 0.0062, on + side * parts.LAYER, light, 12)
                        for du in (-0.0175, 0.0175):
                            self._spring(m, u + du, side)
                    for u in (c - a / 2, c + a / 2):
                        start = len(m.faces)
                        m.cylinder_along((u - 0.019, u + 0.013), 0.0068, 0.07, dark, light, 10)
                        m.move(start, 0.0, side * 0.0995)
                    for end in (-1.0, 1.0):
                        box = tuple(sorted((c + end * (a + 0.022), c + end * (a + 0.044))))
                        m.box(box, outer, (0.042, 0.066), light)
                    bracket = [
                        (-0.024, self.sill),
                        (-0.024, 0.07),
                        (-0.008, 0.055),
                        (0.007, 0.055),
                        (0.012, 0.072),
                        (0.026, 0.083),
                        (0.026, self.sill),
                    ]
                    v = side * 0.1015
                    plate = [(c + u, v, z) for u, z in bracket]
                    m.faces.append(Face(plate, light, (0.0, side, 0.0)))
                    parts.ring(m, c - 0.008, 0.077, 0.0048, v + side * parts.LAYER, DF_RED, 10)
                    parts.ring(m, c - 0.008, 0.077, 0.0032, v + side * 2 * parts.LAYER, SEAL, 10)

    def _wheel(self, m: Model, u: float) -> None:
        """The face of a wheel on both sides: a white tyre round a dark disc."""
        if not keeping_fine():
            return
        r = self.wheel
        with m.fine():
            for side in (1.0, -1.0):
                rings = (
                    (0.98, DF_WHITE),
                    (0.84, shade(DF_TRUCK, 0.6)),
                    (0.5, shade(DF_TRUCK, 0.8)),
                )
                for k, (size, color) in enumerate(rings):
                    parts.ring(m, u, r, r * size, side * (0.087 + (k + 1) * parts.LAYER), color, 20)

    @staticmethod
    def _spring(m: Model, u: float, side: float) -> None:
        """A coil spring beside an axle box: its turns in stripes across a dark core."""
        v = tuple(sorted((side * 0.0885, side * 0.0985)))
        m.box((u - 0.0058, u + 0.0058), v, (0.0315, 0.0635), shade(DF_TRUCK, 0.45))
        for k in range(4):
            z = 0.0335 + k * 0.0078
            turn = [
                (u - 0.0058, z),
                (u + 0.0058, z + 0.0022),
                (u + 0.0058, z + 0.0058),
                (u - 0.0058, z + 0.0036),
            ]
            at = side * (0.0985 + parts.LAYER)
            m.faces.append(
                Face([(a, at, b) for a, b in turn], shade(DF_TRUCK, 1.1), (0.0, side, 0.0))
            )

    def _long_hood(self, m: Model) -> None:
        """The long hood in lengths between its joints: the compressors at the back, the
        radiators, the engine, the filters and, over the box along the walkway, the electrical
        gear by the cab."""
        w, deck, top, zones = self.hood, self.deck, self.top, self.zones
        a, b, c, d = self.joints
        back = self.cab[0]
        step = self.locker[1]
        plain = ((1.0, DF_BLUE),)
        lengths = (
            ((self.long_end, a), deck, (0.016, 0.0), (), ()),
            ((a, b), deck, (0.0, 0.0), (-0.315, -0.2265), ()),
            (
                (b, c),
                deck,
                (0.0, 0.0),
                (-0.1445, -0.047),
                tuple(b + (c - b) * k / 4 for k in (1, 2, 3)),
            ),
            ((c, d), deck, (0.0, 0.0), (0.0625,), ()),
            (
                (d, back),
                step,
                (0.0, 0.0),
                (0.111, 0.1405, 0.17, 0.1995, 0.229),
                (0.112, 0.16, 0.208),
            ),
        )
        for u, foot, corners, cuts, lids in lengths:
            _hood(m, u, w, (foot, top), self.edge, zones, DF_GREY, corners, cuts, lids, plain)
        if not keeping_fine():
            return
        side = w + 3 * parts.LAYER
        edge = top - self.edge
        with m.fine():
            for v in parts.both(side):
                for u in self.joints:
                    foot = step if u == d else deck
                    for du in (-0.0008, 0.0008):
                        line = (u + du - 0.0008, u + du + 0.0008)
                        parts.plate(m, line, (foot, edge), v, shade(DF_BLUE, 0.62))
            rib = shade(DF_GREY, 0.62)
            for u in (a, b, c, d, (b + c) / 2, 0.16):
                band = [
                    (u + du, _cab_section(w + 0.0008, top + 0.0008, deck, self.edge, 0.004))
                    for du in (-0.001, 0.001)
                ]
                start = len(m.faces)
                _loft(m, band, lambda span, part: rib, 0.05)
                m.faces[start:] = [face for face in m.faces[start:] if face.normal[2] > 0.05]

    def _radiators(self, m: Model) -> None:
        """The two big shutters over the radiators on each side, dark slats in blue frames with a
        bar across their middles, the small doors under them, and the compressors' louvres."""
        w = self.hood
        a, b, _, _ = self.joints
        frames = ((a + 0.0016, -0.315), (-0.315, -0.2281))
        low, high = 0.179, 0.276
        dark = (30, 40, 58)
        _opening(m, (a + 0.004, -0.23), (low, high), w, dark)
        side = w + 3 * parts.LAYER
        seam = shade(DF_BLUE, 0.62)
        zones = self.zones
        for u in ((-0.452, -0.436), (-0.43, -0.414)):
            _vents(m, u, (0.19, 0.244), side, zones, 10)
        _vents(m, (-0.441, -0.4215), (0.259, 0.282), side, zones, 5)
        _seams(m, (-0.4545, -0.433, -0.4115), (self.deck, 0.25), side, zones)
        _seams(
            m,
            (a + 0.026, a + 0.048, -0.2935, -0.271, -0.2495),
            (self.deck + 0.004, 0.17),
            side,
            zones,
        )
        _seams(m, (b - 0.0185,), (self.deck, 0.262), side, zones)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                out = math.copysign(1.0, v)
                on = [v + out * k * parts.LAYER for k in range(5)]
                parts.plate(m, (-0.4545, -0.4115), (0.25, 0.2514), on[0], seam)
                parts.plate(m, (a + 0.004, -0.2285), (0.17, 0.1714), on[0], seam)
                for u0, u1 in frames:
                    parts.plate(m, (u0, u1), (low, high), on[0], shade(DF_BLUE, 0.78))
                    hole, tall = (u0 + 0.0024, u1 - 0.0024), (low + 0.002, high - 0.002)
                    parts.plate(m, hole, tall, on[1], (18, 23, 36))
                    for k in range(15):
                        u = hole[0] + (hole[1] - hole[0]) * (k + 0.5) / 15
                        parts.plate(m, (u - 0.0011, u + 0.0011), tall, on[2], (50, 67, 98))
                    bar = (low + high) / 2 + 0.006
                    parts.plate(m, hole, (bar - 0.0011, bar + 0.0011), on[3], shade(DF_BLUE, 0.78))

    def _doors(self, m: Model) -> None:
        """The engine's doors along the long hood with their handles, the number over them, the
        filters' plate pierced with round holes, and the louvred doors of the electrical gear
        over the box by the cab."""
        side, zones, deck = self.hood + 3 * parts.LAYER, self.zones, self.deck
        _, b, c, d = self.joints
        seams = tuple(b + (c - b) * k / 8 for k in range(1, 8))
        _seams(m, seams, (deck + 0.004, 0.252), side, zones)
        _seams(m, (c + 0.032,), (deck + 0.004, 0.198), side, zones)
        _seams(
            m,
            (0.1112, 0.1407, 0.1702, 0.1997, 0.2292),
            (self.locker[1] + 0.004, 0.272),
            side,
            zones,
        )
        for u in (0.126, 0.1555, 0.185, 0.2145):
            _vents(m, (u - 0.0102, u + 0.0102), (0.214, 0.266), side, zones, 10)
        _locker(
            m,
            (d + 0.004, self.cab[0]),
            (self.hood, self.cab_width),
            (deck, self.locker[1]),
            DF_BLUE,
            4,
        )
        _letters(m, self.number, (-0.0958, 0.269), side, (196, 210, 230), 0.0023)
        if not keeping_fine():
            return
        seam = shade(DF_BLUE, 0.62)
        with m.fine():
            for v in (side, -side):
                out = math.copysign(1.0, v)
                at = v + out * parts.LAYER
                for u0, u1 in ((b, -0.1445), (-0.1445, -0.047), (-0.047, c)):
                    parts.plate(m, (u0, u1), (0.252, 0.2534), v, seam)
                for k in range(8):
                    u = b + (c - b) * (k + (0.82 if k % 2 == 0 else 0.18)) / 8
                    parts.plate(
                        m, (u - 0.0008, u + 0.0008), (0.165, 0.173), at, shade(DF_BLUE, 0.4)
                    )
                parts.plate(m, (c + 0.004, 0.061), (0.2135, 0.281), v, shade(DF_BLUE, 0.84))
                for i in range(4):
                    for k in range(4):
                        u = c + 0.0115 + i * 0.0125 + (0.002 if i > 1 else 0.0)
                        z = 0.2215 + k * 0.0172
                        parts.ring(m, u, z, 0.0046, at, shade(DF_BLUE, 0.62), 10)
                        parts.ring(m, u, z, 0.0034, at + out * parts.LAYER, (18, 24, 38), 10)
                parts.plate(m, (c + 0.07, c + 0.0845), (0.225, 0.2455), v, DF_WHITE)
                parts.plate(m, (c + 0.0725, c + 0.082), (0.229, 0.2415), at, (206, 190, 180))

    def _hood_roof(self, m: Model) -> None:
        """On the long hood's roof: the two big radiator fans in a railed frame, the silencers'
        drums lying along it over the engine, the raised lid of the electrical gear, and the
        headlight's drum over its back end."""
        a, b, c, _ = self.joints
        top = self.top
        drum = (122, 116, 108)
        start = len(m.faces)
        with m.coarse():
            m.box((a + 0.02, b - 0.02), (-0.04, 0.04), (top, top + 0.003), shade(DF_GREY, 0.6))
        for k in range(4):
            u0, u1 = b + (c - b) * k / 4, b + (c - b) * (k + 1) / 4
            _drum(m, (u0 + 0.0015, u1 - 0.0035), 0.017, top, drum)
            _drum(m, (u1 - 0.0035, u1 - 0.0015), 0.0182, top, shade(drum, 0.7))
        lid = shade(DF_GREY, 0.74)
        for u0, u1 in ((0.112, 0.16), (0.16, 0.208)):
            m.box((u0, u1), (-0.034, 0.034), (top, top + 0.0085), lid)
        m.faces[start:] = [replace(face, polish=-0.8) for face in m.faces[start:]]
        if not keeping_fine():
            return
        with m.fine():
            for u in (a + 0.0555, b - 0.0595):
                _fan(m, u, top + parts.LAYER, 0.0425, DF_GREY)
            rail = [
                (a + 0.008, -0.0435, top + 0.0055),
                (b - 0.012, -0.0435, top + 0.0055),
                (b - 0.012, 0.0435, top + 0.0055),
                (a + 0.008, 0.0435, top + 0.0055),
                (a + 0.008, -0.0435, top + 0.0055),
            ]
            _tube(m, rail, 0.0013, (58, 62, 66))
            for u in (a + 0.008, (a + b) / 2, b - 0.012):
                for post in _either_side([(u, 0.0435, top), (u, 0.0435, top + 0.0055)]):
                    _tube(m, post, 0.0013, (58, 62, 66))
            for bar in _either_side(
                [
                    (0.112, 0.03, top + 0.0125),
                    (0.16, 0.03, top + 0.0125),
                    (0.208, 0.03, top + 0.0125),
                ]
            ):
                _tube(m, bar, 0.0012, DF_GREY)
            m.cylinder_up(c + 0.045, 0.006, (top, top + 0.01), drum, 10)

    def _nose(self, m: Model) -> None:
        """The short hood in front of the cab, lower than it, with three louvred doors on each
        side under its grey roof."""
        w, deck, top = self.hood, self.deck, self.nose_top
        back, end = self.cab[1], self.nose_end
        cuts = (back + 0.0245, back + 0.0475)
        _hood(
            m,
            (back, end),
            w,
            (deck, top),
            self.nose_edge,
            self.zones,
            DF_GREY,
            (0.0, 0.016),
            cuts,
            None,
            ((1.0, DF_BLUE),),
        )
        side = w + 3 * parts.LAYER
        _seams(
            m,
            (back + 0.0015, cuts[0] + 0.0006, cuts[1] + 0.0006, back + 0.0705),
            (deck + 0.004, 0.24),
            side,
            self.zones,
        )
        for u in (back + 0.013, back + 0.036, back + 0.059):
            _vents(m, (u - 0.0088, u + 0.0088), (0.1905, 0.2385), side, self.zones, 9)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                at = v + math.copysign(parts.LAYER, v)
                for u in (cuts[0] - 0.003, cuts[0] + 0.004):
                    parts.plate(
                        m, (u - 0.0008, u + 0.0008), (0.168, 0.177), at, shade(DF_BLUE, 0.4)
                    )

    def _hood_end(self, m: Model, end: float) -> None:
        """The end of a hood: the band turning down into a V, two louvred doors under the roof's
        edge, a white lamp over a red one either side, and the headlight in its big drum on top;
        on the long hood's the railway's emblem, a rail in a ring."""
        front = end > 0
        u = self.nose_end if front else self.long_end
        top = self.nose_top if front else self.top
        edge = top - (self.nose_edge if front else self.edge)
        half = self.hood - 0.016
        high = self.zones[1][0]
        chevron = [
            (-half, high),
            (0.0, 0.1535),
            (half, high),
            (half, 0.198),
            (0.0, 0.141),
            (-half, 0.198),
        ]
        with m.coarse():
            at = u + end * parts.LAYER
            m.faces.append(Face([(at, v, z) for v, z in chevron], DF_WHITE, (end, 0.0, 0.0)))
        lamp = tuple(sorted((u - end * 0.04, u + end * 0.007)))
        height = top + 0.0045
        with m.polished(-0.6):
            m.cylinder_along(lamp, 0.0215, height, DF_GREY, shade(DF_GREY, 0.5), 18)
        if not keeping_fine():
            return
        on = [u + end * (k + 1) * parts.LAYER for k in range(4)]
        seam = shade(DF_BLUE, 0.6)
        with m.fine():
            for v in (-0.0245, 0.0, 0.0245):
                parts.front_plate(
                    m, on[0], (v - 0.0006, v + 0.0006), (self.deck + 0.004, edge - 0.005), seam
                )
            parts.front_plate(m, on[0], (-0.0245, 0.0245), (edge - 0.005, edge - 0.0038), seam)
            for v in (-0.0122, 0.0122):
                for k in range(8):
                    z = 0.1905 + k * 0.0056
                    parts.front_plate(
                        m, on[0], (v - 0.0084, v + 0.0084), (z, z + 0.0032), shade(DF_BLUE, 0.5)
                    )
            m.faces.append(Face([(on[1], v, z) for v, z in chevron], DF_WHITE, (end, 0.0, 0.0)))
            for v in (-0.036, 0.036):
                parts.front_plate(
                    m, on[1], (v - 0.0058, v + 0.0058), (0.1245, 0.1495), (172, 174, 174)
                )
                parts.front_ring(m, on[2], 0.1432, 0.0044, (214, 214, 204), v, 12)
                parts.front_ring(m, on[2], 0.1308, 0.0044, parts.TAIL_LAMP, v, 12)
            face = u + end * (0.007 + parts.LAYER)
            parts.front_ring(m, face, height, 0.0185, (40, 46, 58), 0.0, 20)
            parts.front_ring(m, face + end * parts.LAYER, height, 0.015, (196, 198, 196), 0.0, 20)
            parts.front_ring(m, face + end * 2 * parts.LAYER, height, 0.0125, parts.LAMP, 0.0, 18)
        if not front:
            self._emblem(m, on, 0.2685)

    @staticmethod
    def _emblem(m: Model, on: list[float], z: float) -> None:
        """China Railway's emblem in white: a ring open at its foot round a rail's section."""
        head = ((-0.0052, 0.0052), (z + 0.001, z + 0.0046))
        web = ((-0.0016, 0.0016), (z - 0.0118, z + 0.001))
        foot = ((-0.0078, 0.0078), (z - 0.0135, z - 0.0118))
        with m.fine():
            parts.front_ring(m, on[1], z, 0.0135, DF_WHITE, 0.0, 20)
            parts.front_ring(m, on[2], z, 0.0098, DF_BLUE, 0.0, 18)
            parts.front_plate(m, on[2], (-0.006, 0.006), (z - 0.0137, z - 0.008), DF_BLUE)
            for across, up in (head, web, foot):
                parts.front_plate(m, on[3], across, up, DF_WHITE)

    def _cab(self, m: Model) -> None:
        """The cab: three windows in a row in each side over the number, two in its front over the
        short hood, and beside each hood a door's window by the walkway, its front and back
        walls rising to the slopes of the roof."""
        back, front = self.cab
        w, deck, waist, eave = self.cab_width, self.deck, self.waist, self.eave
        ridge, crown = self.ridge, self.crown
        inside = ((back + front) / 2, 0.0, 0.2)
        dark = (30, 34, 42)
        low, high = self.zones[0][0], self.zones[1][0]
        for side in (1.0, -1.0):
            v = side * w
            wall = [(back, v, deck), (front, v, deck), (front, v, waist), (back, v, waist)]
            m.faces.append(Face(wall, DF_BLUE, (0.0, side, 0.0)))
            edges = ((back, v), (front, v))
            panes = (
                (0.055, 0.335, 0.2172, 0.2585),
                (0.385, 0.665, 0.2152, 0.2592),
                (0.7, 0.87, 0.2172, 0.2585),
            )
            under = eave - 0.0045
            CabWall(edges, edges, (waist, under), panes, rim=0.0019).draw(m, DF_BLUE, dark, inside)
            with m.coarse():
                m.faces.append(
                    Face(
                        [
                            (back, v + side * 0.0006, low),
                            (front, v + side * 0.0006, low),
                            (front, v + side * 0.0006, high),
                            (back, v + side * 0.0006, high),
                        ],
                        DF_WHITE,
                        (0.0, side, 0.0),
                    )
                )
        nose = (0.5 - self.hood / w / 2, 0.5 + self.hood / w / 2)
        shoulder = (self.hood - self.nose_edge) / w / 2
        level = ((front, -w), (front, w))
        tall = (0.05, 0.145)
        CabWall(
            level,
            level,
            (deck, eave),
            ((*tall, 0.2155, 0.2555), (1.0 - tall[1], 1.0 - tall[0], 0.2155, 0.2555)),
            (
                (*nose, 0.0, self.nose_top - self.nose_edge),
                (0.5 - shoulder, 0.5 + shoulder, 0.0, self.nose_top),
            ),
        ).draw(m, DF_BLUE, dark, inside)
        level = ((front, -ridge), (front, ridge))
        CabWall(
            level,
            level,
            (eave, crown),
            ((0.08, 0.455, 0.2725, 0.3025), (0.545, 0.92, 0.2725, 0.3025)),
        ).draw(m, DF_BLUE, dark, inside)
        level = ((back, -w), (back, w))
        CabWall(
            level,
            level,
            (deck, eave),
            ((0.035, 0.14, 0.2155, 0.2555), (0.86, 0.965, 0.2155, 0.2555)),
            ((*nose, 0.0, 1.0),),
        ).draw(m, DF_BLUE, dark, inside)
        for side in (1.0, -1.0):
            gable = [
                (front, side * ridge, eave),
                (front, side * w, eave),
                (front, side * ridge, crown),
            ]
            m.faces.append(Face(gable, DF_BLUE, (1.0, 0.0, 0.0)))
            arc = self.top - self.edge
            slope = w - (arc - eave) / (crown - eave) * (w - ridge)
            h = self.hood
            for strip in (
                [
                    (back, side * h, eave),
                    (back, side * w, eave),
                    (back, side * slope, arc),
                    (back, side * h, arc),
                ],
                [
                    (back, side * h, arc),
                    (back, side * slope, arc),
                    (back, side * ridge, crown),
                    (back, side * (h - self.edge), self.top),
                ],
            ):
                m.faces.append(Face(strip, DF_BLUE, (-1.0, 0.0, 0.0)))
        self._cab_paint(m)

    def _cab_paint(self, m: Model) -> None:
        """The white band across the cab's sides and front, the white plate with the number in red
        under the windows, and DF7 with the number in big white letters under the band."""
        if not keeping_fine():
            return
        back, front = self.cab
        w, deck = self.cab_width, self.deck
        low, high = self.zones[0][0], self.zones[1][0]
        middle = (back + front) / 2
        with m.fine():
            for side in (1.0, -1.0):
                on = [side * (w + (k + 1) * parts.LAYER) for k in range(4)]
                parts.plate(m, (back, front), (low, high), on[0], DF_WHITE)
                parts.plate(
                    m, (middle - 0.0175, middle + 0.0175), (0.1955, 0.2095), on[1], (44, 48, 56)
                )
                parts.plate(
                    m, (middle - 0.0165, middle + 0.0165), (0.1965, 0.2085), on[2], (238, 234, 222)
                )
                for u in (back + 0.0008, front - 0.0008):
                    parts.plate(
                        m, (u - 0.0008, u + 0.0008), (deck, 0.212), on[1], shade(DF_BLUE, 0.7)
                    )
                beside = tuple(sorted((side * self.hood, side * w)))
                for end, out in ((front, 1.0), (back, -1.0)):
                    parts.front_plate(m, end + out * parts.LAYER, beside, (low, high), DF_WHITE)
        name = f"DF7 {self.number}"
        _letters(m, name, (middle, 0.2025), w + 4 * parts.LAYER, DF_RED, 0.00068)
        _letters(m, name, (middle, 0.164), w + parts.LAYER, DF_WHITE, 0.0021)

    def _cab_roof(self, m: Model) -> None:
        """The cab's roof: a flat top with a grey slope down each side, reaching out over the side
        windows like an awning, the air conditioner at its back, and the horns and the lamps at
        its front."""
        back, front = self.cab
        u0, u1 = back - 0.016, front + 0.0035
        ridge, crown = self.ridge, self.crown
        lift = 0.0022
        eave, out = self.eave - 0.0045, self.cab_width + 0.0045
        start = len(m.faces)
        for k in range(3):
            a, b = u0 + (u1 - u0) * k / 3, u0 + (u1 - u0) * (k + 1) / 3
            high, low = crown + lift, eave - 0.0022
            flat = [(a, -ridge, high), (b, -ridge, high), (b, ridge, high), (a, ridge, high)]
            m.faces.append(Face(flat, DF_GREY, (0.0, 0.0, 1.0)))
            for side in (1.0, -1.0):
                up, down = side * ridge, side * out
                slope = [(a, up, high), (b, up, high), (b, down, eave), (a, down, eave)]
                normal = _outward(slope, ((a + b) / 2, 0.0, 0.2))
                m.faces.append(Face(slope, DF_GREY, normal))
                edge = [(a, down, low), (b, down, low), (b, down, eave), (a, down, eave)]
                m.faces.append(Face(edge, shade(DF_GREY, 0.7), (0.0, side, 0.0)))
        for u, way in ((u0, -1.0), (u1, 1.0)):
            rim = [
                (-out, eave),
                (-ridge, crown + lift),
                (ridge, crown + lift),
                (out, eave),
                (out, eave - 0.0026),
                (ridge, crown - 0.0012),
                (-ridge, crown - 0.0012),
                (-out, eave - 0.0026),
            ]
            m.faces.append(Face([(u, v, z) for v, z in rim], shade(DF_GREY, 0.75), (way, 0.0, 0.0)))
        top = crown + lift
        unit = (u0 + 0.004, u0 + 0.0385)
        m.box(unit, (-0.029, 0.029), (top, top + 0.017), shade(DF_GREY, 1.1))
        m.faces[start:] = [replace(face, polish=-0.8) for face in m.faces[start:]]
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                grille = (unit[0] + 0.003, unit[1] - 0.003)
                parts.plate(
                    m,
                    grille,
                    (top + 0.003, top + 0.014),
                    side * (0.029 + parts.LAYER),
                    (54, 58, 62),
                )
                for k in range(4):
                    z = top + 0.0045 + k * 0.0025
                    parts.plate(
                        m, grille, (z, z + 0.0009), side * (0.029 + 2 * parts.LAYER), DF_GREY
                    )
            parts.front_plate(
                m, unit[0] - parts.LAYER, (-0.025, 0.025), (top + 0.003, top + 0.014), (54, 58, 62)
            )
            brass = (126, 120, 104)
            for v in (-0.034, 0.02):
                begin = len(m.faces)
                m.box((front - 0.016, front - 0.006), (-0.003, 0.003), (top, top + 0.003), SEAL)
                m.cylinder_along(
                    (front - 0.022, front + 0.006), 0.0032, top + 0.0062, brass, SEAL, 10
                )
                m.cylinder_along(
                    (front + 0.004, front + 0.0085), 0.0052, top + 0.0062, brass, SEAL, 10
                )
                m.move(begin, 0.0, v)
            begin = len(m.faces)
            m.cylinder_up(front - 0.012, 0.0022, (top, top + 0.014), HOSE, 8)
            m.move(begin, 0.0, -0.006)

    def _end(self, m: Model, end: float) -> None:
        """An end: the blue plate under the white edge of the walkway with the number between its
        lights and two white stripes slanting down either side, the coupler, its lever and a
        hose, the red plough with its slots, and the stairs up both corners."""
        f, w, deck = self.frame, self.width, self.deck
        face = end * f
        near = self.walk[1] if end > 0 else self.walk[0]
        hood = self.nose_end if end > 0 else self.long_end
        low, high, out, part = 0.04, 0.0995, 0.095, 0.0355
        ahead, behind = (end, 0.0, 0.0), face - end * 0.012
        with m.polished(WASHED):
            for v0, v1 in ((-out, -part), (-part, part), (part, out)):
                panel = [(face, v0, low), (face, v1, low), (face, v1, high), (face, v0, high)]
                wall = Face(panel, DF_BLUE, ahead)
                m.faces.append(wall if v0 == -part else _weighed(wall, 0.65))
            for side in (1.0, -1.0):
                v = side * out
                flank = [(behind, v, low), (face, v, low), (face, v, high), (behind, v, high)]
                m.faces.append(Face(flank, DF_BLUE, (0.0, side, 0.0)))
            panel = [
                (behind, -out, low),
                (behind, out, low),
                (behind, out, high),
                (behind, -out, high),
            ]
            m.faces.append(Face(panel, shade(DF_BLUE, 0.7), (-end, 0.0, 0.0)))
            edge = tuple(sorted((face - end * 0.01, face + end * 0.0015)))
            m.box(edge, (-w, w), (high, deck), DF_WHITE)
        bed = tuple(sorted((near, face)))
        inner = tuple(sorted((hood - end * 0.017, face)))
        for u, v in (
            (bed, (self.hood, w)),
            (bed, (-w, -self.hood)),
            (inner, (-self.hood, self.hood)),
        ):
            (u0, u1), (v0, v1) = u, v
            lid = [(u0, v0, deck), (u1, v0, deck), (u1, v1, deck), (u0, v1, deck)]
            m.faces.append(Face(lid, TREAD, (0.0, 0.0, 1.0), polish=-1.0))
        self._stairs(m, (near, face - end * 0.0125))
        self._plough(m, end)
        parts.coupler(m, face, 0.064)
        if not keeping_fine():
            return
        with m.fine():
            on = [face + end * (k + 1) * parts.LAYER for k in range(3)]
            for side in (1.0, -1.0):
                for stripe in (
                    ((0.0775, 0.0985), (0.0875, 0.0885), (0.0505, 0.0405), (0.0365, 0.0405)),
                    ((0.0945, 0.0815), (0.0945, 0.0655), (0.0765, 0.0405), (0.0635, 0.0405)),
                ):
                    corners = [(on[0], side * v, z) for v, z in stripe]
                    m.faces.append(Face(corners, DF_WHITE, ahead, polish=WASHED))
                v = side * 0.063
                parts.front_ring(m, on[1], 0.0895, 0.0082, (46, 50, 58), v, 14)
                parts.front_ring(m, on[2], 0.0895, 0.0062, parts.LAMP, v, 12)
            for v, color in ((0.021, parts.BRIGHT), (0.029, DF_RED)):
                cock = tuple(sorted((face, face + end * 0.006)))
                m.box(cock, (v - 0.0022, v + 0.0022), (0.066, 0.0705), color)
            hose = [
                (face + end * 0.005, 0.024, 0.067),
                (face + end * 0.016, 0.026, 0.056),
                (face + end * 0.017, 0.033, 0.038),
                (face + end * 0.02, 0.044, 0.0335),
            ]
            _tube(m, hose, 0.0025, HOSE)
            lever = [
                (face + end * 0.002, 0.093, 0.062),
                (face + end * 0.0065, 0.091, 0.0775),
                (face + end * 0.0065, part, 0.0775),
                (face + end * 0.0065, 0.0, 0.0775),
            ]
            for bent in _either_side(lever):
                _tube(m, bent, 0.0013, shade(DF_BLUE, 0.85))
        name = f"DF7 {self.number}"
        _front_letters(m, name, (0.0, 0.0895), face + end * 2 * parts.LAYER, DF_WHITE, 0.0015)

    def _stairs(self, m: Model, u: tuple[float, float]) -> None:
        """Four treads up each corner between the end plate and the walkway, against a dark wall."""
        u0, u1 = sorted(u)
        steel = shade(DF_TRUCK, 0.95)
        for side in (1.0, -1.0):
            inner = side * 0.07
            wall = [
                (u0, inner, 0.026),
                (u1, inner, 0.026),
                (u1, inner, 0.0995),
                (u0, inner, 0.0995),
            ]
            m.faces.append(_weighed(Face(wall, shade(DF_TRUCK, 0.45), (0.0, side, 0.0))))
            for k, z in enumerate((0.0895, 0.0695, 0.0495, 0.0295)):
                outer = side * (self.width - 0.004 + k * 0.0022)
                tread = [(u0, inner, z), (u1, inner, z), (u1, outer, z), (u0, outer, z)]
                edge = [
                    (u0, outer, z - 0.003),
                    (u1, outer, z - 0.003),
                    (u1, outer, z),
                    (u0, outer, z),
                ]
                m.faces.append(Face(tread, steel, (0.0, 0.0, 1.0), polish=-1.0))
                m.faces.append(Face(edge, shade(steel, 0.8), (0.0, side, 0.0)))

    def _plough(self, m: Model, end: float) -> None:
        """The red plough under an end plate: upright along its slotted top, then swept forward to
        a ridge in its middle."""
        f = end * self.frame
        for side in (1.0, -1.0):
            upper = [
                (f, 0.0, 0.0405),
                (f, side * 0.095, 0.0405),
                (f, side * 0.094, 0.026),
                (f + end * 0.002, 0.0, 0.03),
            ]
            lower = [
                (f + end * 0.002, 0.0, 0.03),
                (f, side * 0.094, 0.026),
                (f + end * 0.004, side * 0.08, 0.008),
                (f + end * 0.017, 0.0, 0.008),
            ]
            inside = (f - end * 0.05, side * 0.04, 0.026)
            for quad in (upper, lower):
                m.faces.append(Face(quad, DF_RED, _outward(quad, inside), polish=WASHED))
                turned = tuple(-n for n in _outward(quad, inside))
                m.faces.append(Face(quad[::-1], shade(DF_RED, 0.5), turned))
            if not keeping_fine():
                continue
            with m.fine():
                for k in range(4):
                    v = side * (0.04 + k * 0.0135)
                    strip = tuple(sorted((v - 0.0021, v + 0.0021)))
                    parts.front_plate(m, f + end * 0.0024, strip, (0.0285, 0.0385), (52, 18, 18))

    def _rails(self, m: Model) -> None:
        """The white handrails in two rails on posts: along both walkways, a step higher over the
        box by the cab, round the corner of the short hood, and across both ends, their ends
        bent down to the stairs."""
        if not keeping_fine():
            return
        deck, v = self.deck, self.width - 0.004
        high, low = deck + self.rail, deck + self.rail * 0.5
        rise = self.locker[1] - deck
        thick = 0.0016
        back, front = self.walk
        runs = (
            (tuple(back + 0.006 + (0.084 - back) * k / 9 for k in range(10)), 0.0),
            ((0.106, 0.15, 0.196, 0.24), rise),
            ((0.378, 0.42, 0.461), 0.0),
        )
        with m.fine():
            for posts, lift in runs:
                for a, b in itertools.pairwise(posts):
                    for z in (high + lift, low + lift):
                        for points in _either_side([(a, v, z), (b, v, z)]):
                            _tube(m, points, thick, DF_WHITE)
                for u in posts:
                    for points in _either_side([(u, v, deck + lift), (u, v, high + lift)]):
                        _tube(m, points, thick, DF_WHITE)
            for end in (1.0, -1.0):
                corner = (front if end > 0 else back) - end * 0.004
                for points in _either_side(
                    [(corner, v + 0.003, high), (corner, v + 0.0045, 0.056)]
                ):
                    _tube(m, points, thick, DF_WHITE)
                u = end * (self.frame - 0.002)
                for points in _either_side(
                    [
                        (u, 0.0, high),
                        (u, 0.039, high),
                        (u, 0.078, high),
                        (u + end * 0.003, 0.1, 0.124),
                        (u + end * 0.003, 0.101, 0.064),
                        (u + end * 0.003, 0.094, 0.057),
                    ]
                ):
                    _tube(m, points, thick, DF_WHITE)
                for points in _either_side([(u, 0.0, low), (u, 0.039, low), (u, 0.078, low)]):
                    _tube(m, points, thick, DF_WHITE)
                for at in (0.0, 0.039, -0.039, 0.078, -0.078):
                    _tube(m, [(u, at, deck), (u, at, high)], thick, DF_WHITE)


UP_YELLOW: RGB = (228, 178, 42)
UP_GREY: RGB = (148, 152, 154)
UP_RED: RGB = (184, 34, 32)
UP_TRUCK: RGB = (170, 172, 172)
UP_BLUE: RGB = (36, 56, 124)
GG1_GREEN: RGB = (30, 50, 40)
GG1_GOLD: RGB = (214, 172, 72)
KEYSTONE_RED: RGB = (176, 34, 34)
E8_BROWN: RGB = (70, 44, 34)
E8_ORANGE: RGB = (226, 104, 34)
E8_GOLD: RGB = (234, 190, 66)
E8_GREEN: RGB = (64, 130, 60)


def _side_disc(m: Model, u: float, z: float, radius: float, v: float, color: RGB) -> None:
    """A round plate on both sides of the model `v` out: a porthole, a badge."""
    if not keeping_fine():
        return
    with m.fine():
        for side in parts.both(v):
            parts.ring(m, u, z, radius, side, color)


def _boxes_along(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    longest: float = 0.12,
) -> None:
    """A box cut into lengths no longer than `longest` along the track, so each length is painted
    by where it lies and a long frame under a body never paints over the body's sides."""
    count = max(1, math.ceil((u[1] - u[0]) / longest))
    for k in range(count):
        a = u[0] + (u[1] - u[0]) * k / count
        b = u[0] + (u[1] - u[0]) * (k + 1) / count
        m.box((a, b), v, z, color)


def _steps(m: Model, u: float, v: float, z: tuple[float, float], color: RGB) -> None:
    """A ladder of steps hanging at `u` on both sides `v` out, from `z[0]` up to `z[1]`."""
    if not keeping_fine():
        return
    low, high = z
    with m.fine():
        for side in (v, -v):
            out = tuple(sorted((side, side * 0.9)))
            for k in range(3):
                at = low + (high - low) * k / 3
                m.box((u - 0.014, u + 0.014), out, (at, at + 0.004), color)
            for du in (-0.014, 0.012):
                m.box((u + du, u + du + 0.003), out, (low, high), color)


@dataclass(frozen=True)
class Centennial:
    """Union Pacific's DDA40X "Centennial" of 1969, the longest diesel engine ever built: a wide
    cab with a full-width nose at the front and, behind it, a long hood over its two engines with
    walkways and white handrails along both sides, the radiators and dynamic brakes under a grey
    band of grilles along the top of its back two thirds, the exhaust stacks of both engines and
    the radiator fans on its roof; on two four-axle bogies, each two trucks under a span bolster,
    with the long fuel tank between them. Armour yellow under a Harbor Mist grey roof, a red line
    along the frame, UNION PACIFIC in big red letters along the hood, the shield on the nose and
    the number under the cab windows and on the number boards."""

    half: float = 0.76
    number: str = "6936"

    deck = 0.104
    width = 0.099
    hood = 0.074
    hood_top = 0.262
    band = 0.2
    cab = (0.4, 0.56)
    cab_width = 0.095
    cab_top = 0.302
    bogies = (0.455, -0.47)
    axle = 0.068
    wheel = 0.034

    @property
    def frame(self) -> float:
        """Where the frame ends, the pilot just beyond it."""
        return self.half - 0.026

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._bogies(m)
        self._hood(m)
        self._cab(m)
        self._nose(m)
        self._rails(m)
        return m

    def _underframe(self, m: Model) -> None:
        """The frame under the walkways, yellow with a red line along its foot, a pilot at each
        end with a coupler and air hoses, steps up to the walkways at the corners, and the long
        grey fuel tank between the bogies."""
        f, w, deck = self.frame, self.width, self.deck
        with m.polished(-1.0):
            for v in ((self.hood, w), (-w, -self.hood)):
                _boxes_along(m, (-f, f), v, (0.09, deck), UP_YELLOW)
            _boxes_along(m, (-f + 0.02, f - 0.02), (-0.07, 0.07), (0.072, 0.09), UNDERFRAME)
        tank = [
            (u, [(v, 0.12 - z) for v, z in _cab_section(0.08, 0.09, 0.03, 0.022, 0.02)])
            for u in (-0.28, 0.24)
        ]
        _loft(m, tank, lambda span, part: UP_GREY, 0.06)
        for (u, points), out in ((tank[0], -1.0), (tank[1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], UP_GREY, (out, 0.0, 0.0)))
        for end in (1.0, -1.0):
            pilot = tuple(sorted((end * f, end * (f + 0.02))))
            m.box(pilot, (-w, w), (0.05, deck), UP_YELLOW)
            parts.coupler(m, end * (f + 0.02), 0.07)
        if not keeping_fine():
            return
        with m.fine():
            for side in (w + 0.0006, -w - 0.0006):
                parts.plate(m, (-f, f), (0.0905, 0.0955), side, UP_RED)
            for end in (1.0, -1.0):
                face = end * (f + 0.0206)
                parts.front_plate(m, face, (-w, w), (0.091, 0.096), UP_RED)
                for v in (-0.04, -0.03, 0.03, 0.04):
                    start = len(m.faces)
                    m.cylinder_up(end * (f + 0.024), 0.003, (0.046, 0.07), SEAL, 8)
                    m.move(start, 0.0, v)
            for u in (self.frame - 0.03, -self.frame + 0.03, self.cab[0] - 0.02):
                _steps(m, u, w - 0.002, (0.04, 0.09), parts.BRIGHT)
            for side in (0.0806, -0.0806):
                for u in (-0.12, 0.08):
                    parts.plate(
                        m, (u - 0.006, u + 0.006), (0.034, 0.088), side, shade(UP_GREY, 0.7)
                    )
                parts.plate(m, (0.12, 0.17), (0.05, 0.068), side, (224, 224, 218))

    def _bogies(self, m: Model) -> None:
        """Two four-axle bogies, each two two-axle trucks under a span bolster: wheels under side
        frames with an axle box on coil springs over each axle, all in Harbor Mist grey."""
        a = self.axle
        for c in self.bogies:
            axles = [c - 1.5 * a, c - 0.5 * a, c + 0.5 * a, c + 1.5 * a]
            m.wheels(axles, self.wheel, UNDERFRAME, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, self.wheel, 0.075, UNDERFRAME)
            for v in ((0.082, 0.094), (-0.094, -0.082)):
                for pair in ((c - 2 * a + 0.014, c - 0.01), (c + 0.01, c + 2 * a - 0.014)):
                    m.box(pair, v, (0.044, 0.068), UP_TRUCK)
            span = (c - 1.5 * a, c + 1.5 * a)
            m.box(span, (-0.078, 0.078), (0.068, 0.08), shade(UP_TRUCK, 0.85))
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    outer = tuple(sorted((side * 0.094, side * 0.102)))
                    for u in axles:
                        m.box((u - 0.015, u + 0.015), outer, (0.024, 0.044), shade(UP_TRUCK, 1.15))
                        for du in (-0.009, 0.009):
                            start = len(m.faces)
                            m.cylinder_up(u + du, 0.0055, (0.044, 0.066), SPRING, 8)
                            m.move(start, 0.0, side * 0.098)
                    for u in (c - a, c + a):
                        start = len(m.faces)
                        m.cylinder_along((u - 0.012, u + 0.012), 0.006, 0.058, SEAL, None, 10)
                        m.move(start, 0.0, side * 0.1)

    def _hood(self, m: Model) -> None:
        """The long hood: yellow sides with doors along them, its back two thirds under a grey
        band of radiator and brake grilles, its roof grey with the fans and stacks on it, and
        UNION PACIFIC in big red letters along it with the shield at its back."""
        f, deck, w, top = self.frame, self.deck, self.hood, self.hood_top
        back, split, front = -f + 0.016, self.cab[0] - 0.36, self.cab[0]
        sections = [
            (u, _cab_section(w, top, deck, 0.016, 0.004, (self.band,)))
            for u in (back, split, front)
        ]
        high = (1, 2 * CAB_ARC + 5)

        def paint(span: int, part: int) -> RGB:
            if 2 <= part <= 2 * CAB_ARC + 4 or (span == 0 and part in high):
                return UP_GREY
            return UP_YELLOW

        _loft(m, sections, paint, 0.05)
        m.faces.append(Face([(back, v, z) for v, z in sections[0][1]], UP_YELLOW, (-1.0, 0.0, 0.0)))
        with m.coarse():
            m.box((back + 0.04, back + 0.36), (-0.06, 0.06), (top - 0.004, top + 0.012), UP_GREY)
        for u in (back + 0.08, back + 0.18, back + 0.28):
            parts.roof_fan(m, u, top + 0.012, 0.042, shade(UP_GREY, 0.8))
        with m.fine():
            m.box((back + 0.04, back + 0.36), (-0.06, 0.06), (top - 0.004, top + 0.012), UP_GREY)
        for u in (split - 0.2, split - 0.1):
            parts.roof_fan(m, u, top, 0.034, shade(UP_GREY, 0.8))
        for u in (front - 0.13, front - 0.17, split - 0.04, split - 0.0):
            parts.stack(m, u, (top, top + 0.018), 0.008, UNDERFRAME)
        side = w + 0.0006
        slats = shade(UP_GREY, 0.62)
        parts.louvres(
            m, (back + 0.02, back + 0.37), (self.band + 0.006, top - 0.02), side, slats, 7
        )
        parts.louvres(
            m, (back + 0.4, split - 0.02), (self.band + 0.006, top - 0.02), side, slats, 7
        )
        seam = shade(UP_YELLOW, 0.66)
        parts.lines(
            m, (split + 0.01, front - 0.01), (deck + 0.01, top - 0.024), side, seam, 5, upright=True
        )
        parts.lines(
            m,
            (back + 0.02, split - 0.01),
            (deck + 0.01, self.band - 0.008),
            side,
            seam,
            9,
            upright=True,
        )
        _letters(
            m, "UNION PACIFIC", ((back + split) / 2, 0.152), side + parts.LAYER, UP_RED, 0.0094
        )
        if not keeping_fine():
            return
        with m.fine():
            parts.front_plate(m, back - 0.0006, (-0.03, 0.03), (0.21, 0.226), parts.BRIGHT)
            parts.front_ring(m, back - 0.0012, 0.236, 0.008, SEAL)
            parts.front_ring(m, back - 0.0018, 0.236, 0.0055, parts.LAMP)
            for v in (side + parts.LAYER, -side - parts.LAYER):
                shield = back + 0.05
                parts.plate(m, (shield - 0.012, shield + 0.012), (0.14, 0.17), v, parts.BRIGHT)
                parts.plate(m, (shield - 0.012, shield + 0.012), (0.164, 0.17), v * 1.0003, UP_BLUE)
                for k in range(3):
                    z = 0.144 + k * 0.007
                    parts.plate(
                        m, (shield - 0.011, shield + 0.011), (z, z + 0.0035), v * 1.0003, UP_RED
                    )

    def _cab(self, m: Model) -> None:
        """The cab: yellow under a grey roof, two windows in each side with the number in red
        under them, the windscreen in two panes over the nose, number boards either side of
        the headlight over it, a beacon and the horns on its roof."""
        (back, front), cw, top, deck = self.cab, self.cab_width, self.cab_top, self.deck
        side = cw + 0.0006
        m.body((back, front), (-cw, cw), (deck, top), UP_YELLOW, round=0.012)
        with m.coarse():
            m.box(
                (back - 0.004, front + 0.004), (-cw - 0.003, cw + 0.003), (top, top + 0.01), UP_GREY
            )
        with m.fine():
            m.vault((back - 0.006, front + 0.006), cw + 0.004, (top - 0.002, top + 0.014), UP_GREY)
        frame = shade(UP_YELLOW, 0.5)
        parts.window_frames(
            m, (back + 0.076, front - 0.012), (top - 0.074, top - 0.02), side, frame, WINDOW, 2
        )
        parts.window_frames(
            m, (back + 0.016, back + 0.062), (top - 0.074, top - 0.02), side, frame, WINDOW, 1
        )
        _letters(
            m, self.number, ((back + front) / 2, top - 0.108), side + parts.LAYER, UP_RED, 0.0042
        )
        if not keeping_fine():
            return
        with m.fine():
            face = front + 0.0006
            for v in ((-0.086, -0.006), (0.006, 0.086)):
                parts.front_plate(m, face, v, (0.226, top - 0.016), frame)
                pane = (v[0] + 0.004, v[1] - 0.004)
                parts.front_plate(m, face + 0.0006, pane, (0.23, top - 0.02), WINDOW)
            for v in (-0.064, 0.064):
                board = (v - 0.022, v + 0.022)
                parts.front_plate(m, face + 0.0006, board, (top - 0.012, top + 0.004), parts.BRIGHT)
            parts.front_ring(m, face + 0.0012, top - 0.004, 0.008, SEAL)
            parts.front_ring(m, face + 0.0018, top - 0.004, 0.0055, parts.LAMP)
            m.cylinder_up(front - 0.02, 0.007, (top + 0.01, top + 0.026), LINING_RED, 10)
            for v in (-0.028, 0.028):
                start = len(m.faces)
                m.cylinder_along((back + 0.03, back + 0.06), 0.0045, top + 0.02, SPRING, SEAL, 10)
                m.move(start, 0.0, v)
            for v in ((-cw, -cw + 0.004), (cw - 0.004, cw)):
                for u in (back + 0.004, front - 0.004):
                    m.box((u - 0.002, u + 0.002), v, (deck + 0.02, top - 0.03), parts.BRIGHT)

    def _nose(self, m: Model) -> None:
        """The full-width nose in front of the cab, its top falling a little to the front:
        two headlights and the shield on its front over the pilot, UNION PACIFIC in small red
        letters along its sides and grab rails up its corners."""
        back, front, cw, deck = self.cab[1], self.frame + 0.006, self.cab_width, self.deck
        sections = [
            (back, _cab_section(cw, 0.218, deck, 0.022, 0.004)),
            (front - 0.03, _cab_section(cw, 0.208, deck, 0.026, 0.004)),
            (front, _cab_section(cw - 0.006, 0.196, deck, 0.03, 0.004)),
        ]
        _loft(m, sections, lambda span, part: UP_YELLOW, 0.05)
        m.faces.append(
            Face([(front, v, z) for v, z in sections[-1][1]], UP_YELLOW, (1.0, 0.0, 0.0))
        )
        side = cw + 0.0006
        _letters(m, "UNION PACIFIC", (back + 0.09, 0.182), side + parts.LAYER, UP_RED, 0.0019)
        _letters(m, self.number, (back + 0.09, 0.163), side + parts.LAYER, UP_RED, 0.0024)
        if not keeping_fine():
            return
        with m.fine():
            face = front + 0.0006
            for v in (-0.026, 0.026):
                parts.front_ring(m, face, 0.172, 0.011, SEAL, v, 12)
                parts.front_ring(m, face + 0.0006, 0.172, 0.008, parts.LAMP, v, 12)
            parts.front_plate(m, face, (-0.016, 0.016), (0.118, 0.158), parts.BRIGHT)
            parts.front_plate(m, face + 0.0006, (-0.016, 0.016), (0.148, 0.158), UP_BLUE)
            for k in range(3):
                z = 0.122 + k * 0.008
                parts.front_plate(m, face + 0.0006, (-0.014, 0.014), (z, z + 0.004), UP_RED)
            for v in (-cw + 0.006, cw - 0.006):
                start = len(m.faces)
                m.cylinder_up(front + 0.006, 0.0022, (deck, 0.19), parts.BRIGHT, 8)
                m.move(start, 0.0, v)

    def _rails(self, m: Model) -> None:
        """White handrails on posts along both walkways from the cab to the back, and across the
        back end."""
        if not keeping_fine():
            return
        deck, v = self.deck, self.width - 0.004
        rail = deck + 0.062
        u0, u1 = -self.frame + 0.008, self.cab[0] - 0.006
        with m.fine():
            for side in (v, -v):
                start = len(m.faces)
                m.cylinder_along((u0, u1), 0.0024, rail, parts.BRIGHT, parts.BRIGHT, 8)
                m.move(start, 0.0, side)
                posts = max(2, round((u1 - u0) / 0.08) + 1)
                for k in range(posts):
                    at = u0 + (u1 - u0) * k / (posts - 1)
                    start = len(m.faces)
                    m.cylinder_up(at, 0.002, (deck, rail), parts.BRIGHT, 8)
                    m.move(start, 0.0, side)
            m.cylinder_across(u0, 0.0024, rail, (-v, v), parts.BRIGHT, parts.BRIGHT, 8)


@dataclass(frozen=True)
class GG1:
    """The Pennsylvania Railroad's GG1 of 1935, an electric for its expresses between New York
    and Washington: one long welded shell styled by Raymond Loewy, the cab standing taller in its
    middle and a hood running from it to each round nose, a headlight on top of each nose over
    the red keystone with its number; under it two frames hinged together, each a two-axle pony
    truck under the nose and three big driving wheels; a diamond pantograph on each hood.
    Brunswick green with five gold stripes along its sides that sweep down and meet at each nose,
    PENNSYLVANIA in spaced gold letters and its number along the sides."""

    half: float = 0.62
    number: str = "4935"

    width = 0.094
    base = 0.1
    top = 0.262
    cab_top = 0.298
    cab = 0.13
    nose = 0.47
    drivers = (0.075, 0.175, 0.275)
    driver = 0.041
    pony = (0.415, 0.5)
    pony_wheel = 0.026
    pantographs = (0.34, -0.34)
    stripes = (0.146, 0.15, 0.158, 0.162, 0.17, 0.174, 0.182, 0.186, 0.194, 0.198)

    @property
    def tip(self) -> float:
        """Where each nose's front is."""
        return self.half - 0.012

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._running_gear(m)
        self._shell(m)
        self._cab(m)
        for end in (1.0, -1.0):
            self._nose_end(m, end)
        for u in self.pantographs:
            self._pantograph(m, u)
        self._lettering(m)
        return m

    def _sections(self) -> list[tuple[float, list[tuple[float, float]]]]:
        """The shell's cross-sections from the back nose to the front one: the noses rounding
        in and down, the hoods, and the cab rising over them with its end windows in the slope,
        the stripes as heights along the sides, sweeping down and together at each nose."""
        w, base = self.width, self.base
        low = 0.112

        def at(t: float, top: float, half: float, r: float) -> list[tuple[float, float]]:
            bands = tuple(
                low + (z - low) * (1 - t) + 0.0008 * k * t for k, z in enumerate(self.stripes)
            )
            return _cab_section(half, top, base, r, 0.004, bands)

        front = [
            (0.0, at(0.0, self.cab_top, w, 0.032)),
            (self.cab - 0.004, at(0.0, self.cab_top, w, 0.032)),
            (self.cab + 0.03, at(0.0, self.top, w, 0.03)),
            (self.nose, at(0.0, self.top - 0.006, w, 0.03)),
            (self.nose + 0.06, at(0.3, self.top - 0.014, w - 0.004, 0.034)),
            (self.nose + 0.1, at(0.62, self.top - 0.03, w - 0.014, 0.038)),
            (self.nose + 0.125, at(0.85, self.top - 0.05, w - 0.03, 0.036)),
            (self.tip, at(1.0, self.top - 0.074, w - 0.05, 0.03)),
        ]
        return [(-u, points) for u, points in reversed(front[1:])] + front[1:]

    def _paint(self, span: int, part: int) -> RGB:
        """Gold for the five stripes, glass for the cab's end windows in the slope up to its
        roof, Brunswick green for the rest."""
        bands = len(self.stripes)
        last = 2 * bands + 2 * CAB_ARC + 4
        side = part if part <= bands else last - part
        if side <= bands and side % 2 == 1:
            return GG1_GOLD
        slopes = (5, 7)
        top = bands + 1 <= part <= last - bands - 1
        if span in slopes and top and part != bands + CAB_ARC + 2:
            return WINDOW
        return GG1_GREEN

    def _shell(self, m: Model) -> None:
        """The welded shell lofted from nose to nose, its noses capped, gleaming as varnished
        paint does."""
        sections = self._sections()
        start = len(m.faces)
        _loft(m, sections, self._paint, 0.05)
        m.faces[start:] = [
            replace(face, polish=0.45 if face.color == WINDOW else 0.12) for face in m.faces[start:]
        ]
        for (u, points), out in ((sections[0], -1.0), (sections[-1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], GG1_GREEN, (out, 0.0, 0.0)))
        m.box(
            (-self.cab, self.cab),
            (-0.05, 0.05),
            (self.cab_top - 0.002, self.cab_top + 0.006),
            shade(GG1_GREEN, 1.2),
        )

    def _running_gear(self, m: Model) -> None:
        """Two frames under the shell, each with three big driving wheels and a two-axle pony
        truck under the nose, and a pilot with a coupler and steps at each end."""
        _boxes_along(
            m,
            (-self.tip + 0.02, self.tip - 0.02),
            (-0.066, 0.066),
            (0.046, self.base - 0.01),
            UNDERFRAME,
        )
        for end in (1.0, -1.0):
            drivers = [end * u for u in self.drivers]
            m.wheels(drivers, self.driver, UNDERFRAME, 0.072)
            for u in drivers:
                parts.disc_wheel(m, u, self.driver, 0.072, UNDERFRAME)
            ponies = [end * u for u in self.pony]
            m.wheels(ponies, self.pony_wheel, UNDERFRAME, 0.072)
            for u in ponies:
                parts.disc_wheel(m, u, self.pony_wheel, 0.072, UNDERFRAME)
            middle = end * (self.pony[0] + self.pony[1]) / 2
            parts.bogie_frame(m, middle, 0.06, 0.04, 0.08, shade(UNDERFRAME, 1.2))
            pilot = tuple(sorted((end * (self.tip - 0.02), end * (self.tip + 0.012))))
            m.box(pilot, (-0.06, 0.06), (0.03, 0.08), UNDERFRAME)
            parts.coupler(m, end * (self.tip + 0.012), 0.062)
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    for u in drivers:
                        box = (u - 0.012, u + 0.012)
                        m.box(
                            box,
                            tuple(sorted((side * 0.08, side * 0.088))),
                            (0.03, 0.054),
                            shade(UNDERFRAME, 1.3),
                        )
                _steps(m, end * (self.tip - 0.04), 0.07, (0.03, 0.1), shade(UNDERFRAME, 1.6))

    def _cab(self, m: Model) -> None:
        """The cab's side: a door with its window and three windows along it, framed in black."""
        side = self.width + 0.0006
        frame = shade(GG1_GREEN, 0.5)
        z = (self.cab_top - 0.07, self.cab_top - 0.024)
        for u in ((-0.1, -0.052), (-0.04, 0.008), (0.02, 0.068)):
            parts.window_frames(m, u, z, side, frame, WINDOW, 1)
        if not keeping_fine():
            return
        with m.fine():
            door = (0.078, self.cab - 0.012)
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                for u in ((door[0], door[0] + 0.003), (door[1] - 0.003, door[1])):
                    parts.plate(m, u, (0.21, self.cab_top - 0.018), v + out * parts.LAYER, frame)
                parts.plate(m, (door[0] + 0.006, door[1] - 0.006), z, v + out * parts.LAYER, WINDOW)
            for u in ((0.16, 0.22), (-0.22, -0.16), (0.24, 0.3), (-0.3, -0.24)):
                parts.louvres(m, u, (0.21, 0.244), side, shade(GG1_GREEN, 1.5), 5, upright=True)

    def _nose_end(self, m: Model, end: float) -> None:
        """A nose: the headlight on its top under a visor, number boards beside it, the red
        keystone with the number on its front and grab rails up it."""
        tip, top = end * self.tip, self.top - 0.074
        lamp = end * (self.tip - 0.03)
        m.cylinder_along(
            tuple(sorted((lamp - end * 0.012, lamp + end * 0.012))),
            0.016,
            top + 0.03,
            GG1_GREEN,
            GG1_GREEN,
            14,
        )
        if not keeping_fine():
            return
        with m.fine():
            face = lamp + end * 0.0126
            parts.front_ring(m, face, top + 0.03, 0.0125, SEAL)
            parts.front_ring(m, face + end * 0.0006, top + 0.03, 0.0095, parts.LAMP)
            visor = tuple(sorted((lamp, lamp + end * 0.022)))
            m.box(visor, (-0.017, 0.017), (top + 0.046, top + 0.049), GG1_GREEN)
            out = tip + end * 0.0006
            parts.front_plate(m, out, (-0.013, 0.013), (0.13, 0.162), GG1_GOLD)
            parts.front_plate(m, out + end * 0.0006, (-0.011, 0.011), (0.132, 0.16), KEYSTONE_RED)
            parts.front_plate(m, out + end * 0.0012, (-0.006, 0.006), (0.128, 0.132), GG1_GOLD)
            for v in (-0.03, 0.03):
                start = len(m.faces)
                m.cylinder_up(tip - end * 0.012, 0.0022, (0.12, 0.17), GG1_GOLD, 8)
                m.move(start, 0.0, v)

    def _pantograph(self, m: Model, u: float) -> None:
        """A diamond pantograph on a hood, on its base and insulators."""
        top = self.top - 0.006
        m.box((u - 0.06, u + 0.06), (-0.036, 0.036), (top - 0.004, top + 0.004), SEAL)
        with m.coarse():
            _pantograph(m, u, top + 0.006)
        parts.pantograph(m, u, top + 0.006, PANTOGRAPH)

    def _lettering(self, m: Model) -> None:
        """PENNSYLVANIA in spaced gold letters along the cab and hoods under the stripes, and the
        number on the front hood."""
        side = self.width + 0.0006 + parts.LAYER
        _letters(m, "P E N N S Y L V A N I A", (-0.06, 0.126), side, GG1_GOLD, 0.0034)
        _letters(m, self.number, (0.36, 0.126), side, GG1_GOLD, 0.0042)


@dataclass(frozen=True)
class E8:
    """General Motors' EMD E8 of 1949, a diesel for expresses: one long car body with a cab at
    the front behind a rounded bulldog nose with a headlight on top of it, round portholes and a
    band of grilles high along its sides, two engines under its roof with their stacks and
    radiator fans, on two three-axle bogies whose middle axles only carry. In the Illinois
    Central's chocolate and orange: brown over an orange band along its lower sides between gold
    lines, running on round its lower nose, the railroad's green and yellow diamond on the nose
    and ILLINOIS CENTRAL along the band."""

    half: float = 0.58
    number: str = "4025"

    deck = 0.1
    width = 0.097
    top = 0.282
    straight = 0.3
    bogies = (0.36, -0.36)
    axle = 0.09
    wheel = 0.034
    bands = (0.11, 0.114, 0.176, 0.18)

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._underframe(m)
        self._shell(m)
        self._sides(m)
        self._front(m)
        self._roof(m)
        return m

    def _sections(self) -> list[tuple[float, list[tuple[float, float]]]]:
        """The body's cross-sections from its flat back end to the tip of its nose: the straight
        body, the cab's roof falling to the windscreen and the nose bulging forward and down."""
        w, d, s = self.width, self.deck, self.straight
        shape = (
            (-self.half + 0.012, w, self.top, 0.036),
            (s, w, self.top, 0.036),
            (s + 0.04, w, self.top - 0.002, 0.036),
            (s + 0.07, w - 0.002, self.top - 0.012, 0.04),
            (s + 0.1, w - 0.004, 0.238, 0.044),
            (s + 0.15, w - 0.008, 0.224, 0.046),
            (s + 0.195, w - 0.016, 0.205, 0.048),
            (s + 0.23, w - 0.03, 0.182, 0.046),
            (s + 0.255, w - 0.048, 0.157, 0.04),
            (s + 0.27, w - 0.064, 0.132, 0.03),
        )
        count = len(self.bands)
        sections = []
        for u, half, top, r in shape:
            bands = tuple(
                max(d + 0.001 * (k + 1), min(z, top - r - 0.003 * (count - k)))
                for k, z in enumerate(self.bands)
            )
            sections.append((u, _cab_section(half, top, d, r, 0.004, bands)))
        return sections

    def _paint(self, span: int, part: int) -> RGB:
        """Chocolate brown over the orange band between its gold lines, the nose orange under its
        top and the windscreen glass; the roof brown."""
        count = len(self.bands)
        last = 2 * count + 2 * CAB_ARC + 4
        side = part if part <= count else last - part
        top = count + 1 <= part <= last - count - 1
        if span == 3 and top and part != count + CAB_ARC + 2:
            return WINDOW
        if top or side >= 4:
            return E8_BROWN
        if side == 3:
            return E8_GOLD
        if span >= 4 or side == 2:
            return E8_ORANGE
        return E8_GOLD if side == 1 else E8_BROWN

    def _shell(self, m: Model) -> None:
        sections = self._sections()
        start = len(m.faces)
        _loft(m, sections, self._paint, 0.05)
        m.faces[start:] = [
            replace(
                face,
                polish=0.45 if face.color == WINDOW else 0.12,
            )
            for face in m.faces[start:]
        ]
        back, front = sections[0], sections[-1]
        m.faces.append(Face([(back[0], v, z) for v, z in back[1]], E8_BROWN, (-1.0, 0.0, 0.0)))
        m.faces.append(Face([(front[0], v, z) for v, z in front[1]], E8_ORANGE, (1.0, 0.0, 0.0)))

    def _underframe(self, m: Model) -> None:
        """The frame, the fuel and water tanks between the bogies, the pilot under the nose with a
        coupler, and two three-axle bogies with coil springs over their axle boxes."""
        h, w = self.half, self.width
        _boxes_along(
            m, (-h + 0.012, h - 0.04), (-0.07, 0.07), (0.074, self.deck - 0.01), UNDERFRAME
        )
        for v in ((w - 0.014, w - 0.006), (-w + 0.006, -w + 0.014)):
            _boxes_along(m, (-h + 0.012, h - 0.04), v, (0.074, self.deck), UNDERFRAME)
        _boxes_along(m, (-0.22, 0.22), (-0.07, 0.07), (0.036, 0.074), shade(UNDERFRAME, 1.25))
        pilot = (self.straight + 0.22, self.straight + 0.272)
        m.box(pilot, (-0.06, 0.06), (0.03, self.deck), E8_ORANGE)
        parts.coupler(m, self.straight + 0.272, 0.064)
        parts.coupler(m, -h + 0.012, 0.064)
        for c in self.bogies:
            axles = [c - self.axle, c, c + self.axle]
            m.wheels(axles, self.wheel, UNDERFRAME, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, self.wheel, 0.075, UNDERFRAME)
            for v in ((0.08, 0.092), (-0.092, -0.08)):
                m.box((c - 0.13, c + 0.13), v, (0.044, 0.07), BOGIE)
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    outer = tuple(sorted((side * 0.088, side * 0.098)))
                    for u in axles:
                        m.box((u - 0.016, u + 0.016), outer, (0.024, 0.044), shade(BOGIE, 1.3))
                        for du in (-0.01, 0.01):
                            start = len(m.faces)
                            m.cylinder_up(u + du, 0.0058, (0.044, 0.068), SPRING, 8)
                            m.move(start, 0.0, side * 0.093)

    def _sides(self, m: Model) -> None:
        """Along the sides: the band of grilles high up, three square windows, the engine room's
        doors, the cab's door and sliding window, and ILLINOIS CENTRAL along the orange band."""
        side = self.width + 0.0006
        s = self.straight
        parts.louvres(m, (-0.5, s - 0.06), (0.22, 0.242), side, shade(E8_BROWN, 1.6), 3)
        parts.window_frames(m, (s + 0.012, s + 0.058), (0.198, 0.24), side, SEAL, WINDOW, 1)
        for u in (-0.34, 0.06, 0.2):
            parts.window_frames(m, (u - 0.018, u + 0.018), (0.19, 0.214), side, SEAL, WINDOW, 1)
        _letters(m, "ILLINOIS CENTRAL", (-0.13, 0.145), side + parts.LAYER, E8_BROWN, 0.0034)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                at = v + out * 2 * parts.LAYER
                for u in ((-0.36 + 0.06, -0.26 + 0.06), (s - 0.04, s - 0.004)):
                    for edge in (u[0], u[1] - 0.0025):
                        parts.plate(
                            m, (edge, edge + 0.0025), (0.116, 0.174), at, shade(E8_ORANGE, 0.6)
                        )

    def _front(self, m: Model) -> None:
        """The nose: the headlight on its top with the number boards either side of it, and the
        Illinois Central's diamond, green inside gold, on its front."""
        tip = self.straight + 0.27
        nose_top = 0.226
        lamp = self.straight + 0.12
        m.cylinder_along((lamp, lamp + 0.03), 0.013, nose_top - 0.004, E8_BROWN, E8_BROWN, 14)
        if not keeping_fine():
            return
        with m.fine():
            parts.front_ring(m, lamp + 0.0306, nose_top - 0.004, 0.009, parts.LAMP)
            for v in (-0.03, 0.03):
                board = (v - 0.012, v + 0.012)
                parts.front_plate(
                    m, lamp + 0.03, board, (nose_top - 0.02, nose_top - 0.006), parts.BRIGHT
                )
            for k, (size, color) in enumerate(((0.017, E8_GOLD), (0.012, E8_GREEN))):
                u, z = tip + 0.0006 * (k + 1), 0.118
                diamond = [(u, 0.0, z + size), (u, size, z), (u, 0.0, z - size), (u, -size, z)]
                m.faces.append(Face(diamond, color, (1.0, 0.0, 0.0)))

    def _roof(self, m: Model) -> None:
        """The two engines' stacks and the radiator fans under their hatches towards the back, and
        the horn on the cab roof."""
        top = self.top
        housing = shade(E8_BROWN, 1.15)
        with m.coarse():
            m.box((-0.52, -0.18), (-0.06, 0.06), (top - 0.004, top + 0.008), housing)
        with m.fine():
            m.box((-0.52, -0.18), (-0.06, 0.06), (top - 0.004, top + 0.008), housing)
        for u in (-0.48, -0.4, -0.3, -0.22):
            parts.roof_fan(m, u, top + 0.008, 0.03, SEAL)
        for u in (0.02, 0.2):
            parts.stack(m, u, (top, top + 0.014), 0.009, SEAL)
        if not keeping_fine():
            return
        with m.fine():
            start = len(m.faces)
            m.cylinder_along(
                (self.straight + 0.02, self.straight + 0.05), 0.005, top + 0.01, SPRING, SEAL, 10
            )
            m.move(start, 0.0, 0.03)


CHN_BLUE: RGB = (30, 98, 200)
CHN_WHITE: RGB = (234, 236, 234)
CHN_GREEN: RGB = (38, 150, 84)
CHN_RED: RGB = (204, 40, 40)
CHN_FACE: RGB = (58, 62, 70)
CHN_ROOF: RGB = (150, 154, 160)
HAZARD: RGB = (238, 196, 36)
IC_GREY: RGB = (198, 202, 206)
IC_BLUE: RGB = (34, 70, 166)
IC_RED: RGB = (204, 38, 46)
IC_UNDER: RGB = (74, 76, 82)
IC_ROOF: RGB = (170, 174, 180)


@dataclass(frozen=True)
class ShenSection:
    """One section of the Shen 24 of 2020, the most powerful electric engine in the world, six of
    them in one engine hauling ten thousand tonnes of coal: a long box on two two-axle bogies,
    white with a green band along it over a blue foot, a single-arm pantograph and the breakers
    on its grey roof, grilles high along its sides. With a `cab` at its front its end is blue,
    a flat face under a visor of lamps with the windscreen in a blue frame, a dark panel with the
    red badge of China Energy under it, a green line across, a blue bulge round the headlights
    and a black pilot striped yellow under it; without one, its ends carry the gangway bellows
    to the next section."""

    cab: bool
    half: float = 0.4

    width = 0.1
    deck = 0.11
    top = 0.292
    bogies = (0.23, -0.23)
    axle = 0.068
    wheel = 0.034
    bands = (0.132, 0.164, 0.176)

    @property
    def chimney(self) -> None:
        return None

    @property
    def end(self) -> float:
        """Where the body ends, its front face if it has a cab."""
        return self.half - 0.014

    def model(self) -> Model:
        m = Model()
        self._running_gear(m)
        self._shell(m)
        self._sides(m)
        self._roof(m)
        if self.cab:
            self._front(m)
        else:
            self._gangway(m, self.end)
        self._gangway(m, -self.end)
        return m

    def _paint(self, span: int, part: int) -> RGB:
        """Blue under the band, a green band, white above it, the roof grey; at a cab end the
        whole of the last length blue."""
        count = len(self.bands)
        last = 2 * count + 2 * CAB_ARC + 4
        side = part if part <= count else last - part
        if self.cab and span == 1:
            return CHN_ROOF if count + 2 <= part <= last - count - 2 else CHN_BLUE
        if count + 1 <= part <= last - count - 1:
            return CHN_ROOF
        if side == 0:
            return CHN_BLUE
        if side == 2:
            return CHN_GREEN
        return CHN_WHITE

    def _shell(self, m: Model) -> None:
        e, w, d = self.end, self.width, self.deck
        front = e - 0.1 if self.cab else e
        sections = [
            (-e, _cab_section(w, self.top, d, 0.022, 0.004, self.bands)),
            (front, _cab_section(w, self.top, d, 0.022, 0.004, self.bands)),
        ]
        if self.cab:
            sections.append(
                (e, _cab_section(w - 0.004, self.top - 0.006, d, 0.028, 0.004, self.bands))
            )
        _loft(m, sections, self._paint, 0.05)
        back, tip = sections[0], sections[-1]
        m.faces.append(
            Face(
                [(back[0], v, z) for v, z in back[1]],
                CHN_BLUE if self.cab else CHN_WHITE,
                (-1.0, 0.0, 0.0),
            )
        )
        m.faces.append(
            Face(
                [(tip[0], v, z) for v, z in tip[1]],
                CHN_BLUE if self.cab else CHN_WHITE,
                (1.0, 0.0, 0.0),
            )
        )
        if self.cab:
            rise = e - 0.1
            for side in (w + 0.0006, -w - 0.0006):
                out = 1.0 if side > 0 else -1.0
                sweep = [
                    (rise, side, self.bands[0]),
                    (rise - 0.07, side, self.bands[0]),
                    (rise, side, self.top - 0.03),
                ]
                with m.fine():
                    m.faces.append(Face(sweep, CHN_BLUE, (0.0, out, 0.0)))

    def _running_gear(self, m: Model) -> None:
        """Two two-axle bogies with coil springs and dampers, the frame between them with the
        transformer slung under it, and a coupler at each end."""
        e = self.end
        _boxes_along(m, (-e, e), (-0.07, 0.07), (0.08, self.deck - 0.006), UNDERFRAME)
        for v in (
            (self.width - 0.012, self.width - 0.004),
            (-self.width + 0.004, -self.width + 0.012),
        ):
            _boxes_along(m, (-e, e), v, (0.084, self.deck), shade(CHN_BLUE, 0.6))
        _boxes_along(m, (-0.12, 0.12), (-0.07, 0.07), (0.036, 0.08), shade(UNDERFRAME, 1.25))
        for c in self.bogies:
            axles = [c - self.axle, c + self.axle]
            m.wheels(axles, self.wheel, UNDERFRAME, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, self.wheel, 0.075, UNDERFRAME)
            parts.bogie_frame(m, c, self.axle + 0.04, 0.05, 0.084, BOGIE)
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    for u in axles:
                        for du in (-0.01, 0.01):
                            start = len(m.faces)
                            m.cylinder_up(u + du, 0.0055, (0.05, 0.07), SPRING, 8)
                            m.move(start, 0.0, side * 0.096)
                    start = len(m.faces)
                    m.cylinder_along((c - 0.02, c + 0.02), 0.006, 0.07, SEAL, None, 10)
                    m.move(start, 0.0, side * 0.1)

    def _sides(self, m: Model) -> None:
        """Grilles high along the sides, light grey with dark slats, and the seams of their
        panels; at a cab its door and window, and SHEN 24 along the band."""
        side = self.width + 0.0006
        if keeping_fine():
            with m.fine():
                for v in (side, -side):
                    out = 1.0 if v > 0 else -1.0
                    for a, b in ((-0.3, -0.16), (-0.12, 0.02), (0.06, 0.2)):
                        parts.plate(m, (a, b), (0.214, 0.262), v, CHN_ROOF)
                        for k in range(14):
                            u = a + 0.004 + k * (b - a - 0.008) / 13
                            parts.plate(
                                m,
                                (u - 0.0012, u + 0.0012),
                                (0.217, 0.259),
                                v + out * parts.LAYER,
                                shade(CHN_ROOF, 0.55),
                            )
        parts.lines(
            m,
            (-self.end + 0.02, self.end - 0.12),
            (0.18, 0.266),
            side,
            shade(CHN_WHITE, 0.82),
            5,
            upright=True,
        )
        if not self.cab:
            return
        e = self.end
        parts.window_frames(m, (e - 0.07, e - 0.02), (0.214, 0.262), side, CHN_FACE, WINDOW, 1)
        _letters(m, "SHEN 24", (e - 0.27, 0.148), side + parts.LAYER, CHN_BLUE, 0.003)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                door = (e - 0.1, e - 0.074)
                for u in ((door[0], door[0] + 0.002), (door[1] - 0.002, door[1])):
                    parts.plate(m, u, (0.12, 0.27), v + out * parts.LAYER, shade(CHN_BLUE, 0.6))
                parts.plate(
                    m,
                    (door[0] + 0.005, door[1] - 0.005),
                    (0.22, 0.262),
                    v + out * parts.LAYER,
                    WINDOW,
                )

    def _roof(self, m: Model) -> None:
        """A single-arm pantograph on its insulators, the breaker and the roof's hatches."""
        top = self.top
        u = -0.12 if self.cab else 0.0
        m.box((u - 0.08, u + 0.08), (-0.05, 0.05), (top - 0.004, top + 0.006), shade(CHN_ROOF, 0.9))
        _single_arm(m, u, top + 0.006)
        m.box((u + 0.14, u + 0.2), (-0.03, 0.03), (top - 0.004, top + 0.022), shade(CHN_ROOF, 0.8))
        if not keeping_fine():
            return
        with m.fine():
            for at in (-0.28, 0.12, 0.3):
                parts.roof_plate(
                    m, (at, at + 0.004), (-0.07, 0.07), top + 0.0006, shade(CHN_ROOF, 0.7)
                )
            for v in (-0.02, 0.02):
                start = len(m.faces)
                m.cylinder_up(u + 0.17, 0.006, (top + 0.022, top + 0.042), (230, 230, 220), 8)
                m.move(start, 0.0, v)

    def _front(self, m: Model) -> None:
        """The cab's face: a visor of lamps over the windscreen in its blue frame, the dark panel
        under it with the badge and a green line across, the headlights either side, and the
        black pilot striped yellow with the coupler and hoses."""
        e = self.end
        face = e + 0.0006
        top = self.top - 0.006
        m.box((e - 0.02, e + 0.008), (-0.07, 0.07), (top - 0.012, top + 0.004), CHN_BLUE)
        pilot = (e - 0.01, e + 0.02)
        m.box(pilot, (-0.09, 0.09), (0.03, self.deck), (34, 34, 36))
        parts.coupler(m, e + 0.02, 0.07)
        if not keeping_fine():
            return
        with m.fine():
            parts.front_plate(m, face, (-0.082, 0.082), (0.212, top - 0.016), CHN_FACE)
            parts.front_plate(m, face + 0.0006, (-0.076, 0.076), (0.222, top - 0.02), WINDOW)
            parts.front_plate(
                m, face + 0.0012, (-0.07, -0.02), (top - 0.034, top - 0.026), shade(WINDOW, 1.7)
            )
            parts.front_plate(m, face, (-0.082, 0.082), (0.15, 0.212), CHN_FACE)
            parts.front_plate(m, face + 0.0006, (-0.082, 0.082), (0.15, 0.156), CHN_GREEN)
            parts.front_plate(m, face + 0.0006, (-0.016, 0.016), (0.172, 0.2), CHN_RED)
            parts.front_plate(m, face + 0.0012, (-0.01, 0.01), (0.18, 0.192), CHN_WHITE)
            for k in range(3):
                parts.front_ring(
                    m, e + 0.0086, top - 0.004, 0.005, parts.LAMP, -0.02 + 0.02 * k, 10
                )
            for v in (-0.07, 0.07):
                parts.front_ring(m, face + 0.0006, 0.176, 0.012, CHN_BLUE, v, 12)
                parts.front_ring(m, face + 0.0012, 0.176, 0.008, parts.LAMP, v, 12)
            beam = e + 0.0206
            for k in range(6):
                v0 = -0.09 + k * 0.03
                color = HAZARD if k % 2 == 0 else (34, 34, 36)
                parts.front_plate(m, beam, (v0, v0 + 0.03), (0.034, 0.05), color)
            for v in (-0.04, -0.028, 0.028, 0.04):
                start = len(m.faces)
                m.cylinder_up(e + 0.024, 0.003, (0.05, 0.074), SEAL, 8)
                m.move(start, 0.0, v)

    def _gangway(self, m: Model, end: float) -> None:
        """The rubber bellows joining the end at `end` to the next section."""
        out = 1.0 if end > 0 else -1.0
        span = tuple(sorted((end, end + out * 0.014)))
        m.box(span, (-0.055, 0.055), (0.12, 0.25), (40, 40, 42))
        parts.coupler(m, end + out * 0.014, 0.07)


@dataclass(frozen=True)
class Taurus:
    """Siemens' ES64U4 Taurus as PKP Intercity's EU44 Husarz of 2008, built for 230 km/h: a
    smooth body on two two-axle bogies with a cab at each end, each nose bulging forward under a
    windscreen raked back, two single-arm pantographs and the breakers on its roof, grilles high
    along its sides. Silver grey with each cab under a blue helmet that sweeps down its front
    corners to the headlights, a blue band low along each half of the sides, a white line along
    the foot and a red one under the roof, the IC badge with PKP INTERCITY in the middle of the
    sides and on the noses, and the number on its cab sides; buffers, screw couplings and
    ploughs at both ends."""

    half: float = 0.48
    number: str = "EU44-002"

    width = 0.098
    deck = 0.108
    top = 0.276
    straight = 0.34
    bogies = (0.25, -0.25)
    axle = 0.07
    wheel = 0.036
    bands = (0.118, 0.124, 0.142, 0.19, 0.238, 0.243)

    @property
    def tip(self) -> float:
        return self.half - 0.03

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._running_gear(m)
        self._shell(m)
        self._sides(m)
        self._roof(m)
        for end in (1.0, -1.0):
            self._front(m, end)
        return m

    def _sections(self) -> list[tuple[float, list[tuple[float, float]]]]:
        """Nose to nose: each nose's top falling to its windscreen and the face under it bulging
        forward to its foot, the straight body between in three lengths for its livery."""
        w, d, s = self.width, self.deck, self.straight
        count = len(self.bands)
        shape = (
            (s, w, self.top, 0.024),
            (s + 0.03, w - 0.002, self.top - 0.004, 0.028),
            (s + 0.06, w - 0.006, self.top - 0.018, 0.034),
            (s + 0.09, w - 0.014, 0.218, 0.036),
            (s + 0.11, w - 0.024, 0.186, 0.034),
            (self.tip, w - 0.034, 0.152, 0.03),
        )
        front = []
        for u, half, top, r in shape:
            bands = tuple(min(z, top - r - 0.003 * (count - k)) for k, z in enumerate(self.bands))
            front.append((u, _cab_section(half, top, d, r, 0.004, bands)))
        middle = _cab_section(w, self.top, d, 0.024, 0.004, self.bands)
        body = [(-0.12, middle), (0.12, middle)]
        return [(-u, points) for u, points in reversed(front)] + body + front

    def _paint(self, span: int, part: int) -> RGB:
        """Grey with a dark foot, a white line along it and a red one under the roof; a blue band
        along each end of the straight body; each cab's roof and the corners of its nose blue
        down to the lamps, its windscreen glass either side of a blue pillar."""
        count = len(self.bands)
        last = 2 * count + 2 * CAB_ARC + 4
        side = part if part <= count else last - part
        roof = count + 1 <= part <= last - count - 1
        arc = roof and not count + CAB_ARC + 1 <= part <= count + CAB_ARC + 3
        reach = span if span <= 4 else 12 - span if span >= 8 else None
        if reach is not None and roof:
            if reach == 2:
                return IC_BLUE if part == count + CAB_ARC + 2 else WINDOW
            return IC_BLUE if reach >= 3 or arc else IC_GREY
        if roof:
            return IC_ROOF
        if side == 0:
            return IC_UNDER
        if side == 1:
            return parts.BRIGHT
        if side == 5:
            return IC_RED
        if reach is not None and reach <= 1 and side >= 2:
            return IC_BLUE
        if side == 3 and span != 6:
            return IC_BLUE
        return IC_GREY

    def _shell(self, m: Model) -> None:
        sections = self._sections()
        start = len(m.faces)
        _loft(m, sections, self._paint, 0.05)
        m.faces[start:] = [
            replace(face, polish=0.45) if face.color == WINDOW else face for face in m.faces[start:]
        ]
        for (u, points), out in ((sections[0], -1.0), (sections[-1], 1.0)):
            m.faces.append(Face([(u, v, z) for v, z in points], IC_GREY, (out, 0.0, 0.0)))

    def _running_gear(self, m: Model) -> None:
        """Two bogies with big welded frames, coil springs and dampers, the frame under the body,
        and at each end a buffer beam with buffers, a screw coupling and a plough."""
        t = self.tip
        _boxes_along(m, (-t + 0.01, t - 0.01), (-0.07, 0.07), (0.08, self.deck - 0.006), UNDERFRAME)
        for v in (
            (self.width - 0.012, self.width - 0.004),
            (-self.width + 0.004, -self.width + 0.012),
        ):
            _boxes_along(m, (-t + 0.01, t - 0.01), v, (0.086, self.deck), IC_UNDER)
        for c in self.bogies:
            axles = [c - self.axle, c + self.axle]
            m.wheels(axles, self.wheel, UNDERFRAME, 0.075)
            for u in axles:
                parts.disc_wheel(m, u, self.wheel, 0.075, UNDERFRAME)
            parts.bogie_frame(m, c, self.axle + 0.044, 0.052, 0.084, IC_UNDER)
            if not keeping_fine():
                continue
            with m.fine():
                for side in (1.0, -1.0):
                    for u in axles:
                        for du in (-0.01, 0.01):
                            start = len(m.faces)
                            m.cylinder_up(u + du, 0.0055, (0.05, 0.072), SPRING, 8)
                            m.move(start, 0.0, side * 0.096)
        for end in (1.0, -1.0):
            beam = tuple(sorted((end * (t - 0.01), end * (t + 0.006))))
            m.box(beam, (-self.width + 0.01, self.width - 0.01), (0.06, 0.104), IC_UNDER)
            parts.buffers(m, end * (t + 0.006), 0.082, beam=None, width=self.width, heads=STEEL)
            for side in (1.0, -1.0):
                a = (end * (t + 0.006), side * 0.03)
                b = (end * (t - 0.024), side * 0.098)
                length = math.hypot(b[0] - a[0], b[1] - a[1])
                normal = (end * abs(b[1] - a[1]) / length, side * abs(b[0] - a[0]) / length, 0.0)
                corners = [
                    (a[0], a[1], 0.01),
                    (b[0], b[1], 0.01),
                    (b[0], b[1], 0.056),
                    (a[0], a[1], 0.056),
                ]
                m.faces.append(Face(corners, IC_UNDER, normal))
                m.faces.append(
                    Face(corners[::-1], shade(IC_UNDER, 0.7), (-normal[0], -normal[1], 0.0))
                )

    def _sides(self, m: Model) -> None:
        """Grilles high along the sides, a door with its window and a side window at each cab,
        the IC badge with PKP INTERCITY in the middle and the number at each end."""
        side = self.width + 0.0006
        grille = shade(IC_GREY, 0.62)
        for u in ((-0.24, -0.1), (-0.06, 0.06), (0.1, 0.24)):
            parts.louvres(m, u, (0.2, 0.232), side, grille, 8, upright=True)
        _letters(m, "PKP INTERCITY", (0.035, 0.164), side + parts.LAYER, IC_BLUE, 0.0022)
        s = self.straight
        for end in (1.0, -1.0):
            window = tuple(sorted((end * (s - 0.012), end * (s + 0.026))))
            parts.window_frames(m, window, (0.2, 0.236), side, IC_UNDER, WINDOW, 1)
        _letters(m, self.number, (-0.27, 0.162), side + 2 * parts.LAYER, parts.BRIGHT, 0.0024)
        if not keeping_fine():
            return
        with m.fine():
            for v in (side, -side):
                out = 1.0 if v > 0 else -1.0
                at = v + out * 2 * parts.LAYER
                badge = -0.075
                parts.plate(m, (badge - 0.026, badge + 0.026), (0.148, 0.184), at, parts.BRIGHT)
                parts.plate(
                    m, (badge - 0.022, badge - 0.004), (0.152, 0.18), at + out * parts.LAYER, IC_RED
                )
                parts.plate(
                    m,
                    (badge + 0.002, badge + 0.022),
                    (0.152, 0.18),
                    at + out * parts.LAYER,
                    IC_BLUE,
                )
                for end in (1.0, -1.0):
                    door = tuple(sorted((end * (s - 0.05), end * (s - 0.022))))
                    for u in ((door[0], door[0] + 0.002), (door[1] - 0.002, door[1])):
                        parts.plate(m, u, (0.126, 0.24), at, IC_UNDER)
                    parts.plate(m, (door[0] + 0.005, door[1] - 0.005), (0.2, 0.236), at, WINDOW)

    def _roof(self, m: Model) -> None:
        """Two single-arm pantographs over the cabs, the breaker and insulators between them on a
        raised roof, and the hatches."""
        top = self.top
        for u in (0.22, -0.22):
            m.box(
                (u - 0.06, u + 0.06),
                (-0.045, 0.045),
                (top - 0.004, top + 0.006),
                shade(IC_ROOF, 0.85),
            )
            _single_arm(m, u, top + 0.006)
        m.box((-0.12, 0.12), (-0.05, 0.05), (top - 0.004, top + 0.012), shade(IC_ROOF, 0.9))
        if not keeping_fine():
            return
        with m.fine():
            for u in (-0.06, 0.0, 0.06):
                for v in (-0.025, 0.025):
                    start = len(m.faces)
                    m.cylinder_up(u, 0.006, (top + 0.012, top + 0.034), (230, 230, 220), 8)
                    m.move(start, 0.0, v)
            m.cylinder_along((-0.07, 0.07), 0.004, top + 0.036, STEEL, None, 8)

    def _front(self, m: Model, end: float) -> None:
        """A nose's face: the high headlight over the windscreen, the lamp clusters low on its
        corners in the blue, the IC badge and PKP INTERCITY on it, and grab rails."""
        tip = end * self.tip
        face = tip + end * 0.0006
        if not keeping_fine():
            return
        with m.fine():
            for v in (-0.044, 0.044):
                parts.front_plate(m, face, (v - 0.012, v + 0.012), (0.12, 0.15), IC_BLUE)
                parts.front_plate(
                    m, face + end * 0.0006, (v - 0.008, v + 0.008), (0.126, 0.144), parts.LAMP
                )
            parts.front_plate(m, face, (-0.018, 0.018), (0.128, 0.146), parts.BRIGHT)
            parts.front_plate(m, face + end * 0.0006, (-0.016, -0.002), (0.13, 0.144), IC_RED)
            parts.front_plate(m, face + end * 0.0006, (0.002, 0.016), (0.13, 0.144), IC_BLUE)
            lamp = end * (self.straight + 0.062)
            parts.front_ring(m, lamp + end * 0.002, self.top - 0.014, 0.007, parts.LAMP)


@dataclass(frozen=True)
class Streak:
    """How a train with a nose at each end is shaped and painted: its nose `length` long; the
    colours of its body, roof and nose tip, and below its skirt line, the first of the heights
    its sides are parted at (`splits`). Its windscreen lies over `glass` of the way along the
    nose, and its windows, and its coaches', between the heights `panes`."""

    length: float
    body: RGB
    roof: RGB
    skirt: RGB
    tip: RGB
    splits: tuple[float, ...]
    glass: tuple[float, float]
    panes: tuple[float, float]


# Where along a high-speed train's nose its cross-sections are, from the cab (0) to the tip (1).
NOSE_STEPS = (0.0, 0.05, 0.1, 0.17, 0.25, 0.34, 0.44, 0.55, 0.66, 0.76, 0.85, 0.92, 0.97, 0.99, 1.0)


def _upright(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    color: RGB,
    edges: list[float],
) -> None:
    """A patch on a side `v` out, cut at the heights in `edges` where the side under it is
    parted, so each piece lies on one part."""
    low, high = z
    out = 1.0 if v > 0 else -1.0
    cuts = [low, *(edge for edge in edges if low < edge < high), high]
    for a, b in itertools.pairwise(cuts):
        corners = [(u[0], v, a), (u[1], v, a), (u[1], v, b), (u[0], v, b)]
        m.faces.append(Face(corners, color, (0.0, out, 0.0)))


@dataclass(frozen=True)
class HighSpeed:
    """The leading car of a train with a nose at each end: its body runs on skirts down nearly to
    the rails over two bogies, rounded along its roof, with a gangway at the back, and its coaches
    are the same body without a nose. Each kind draws its nose (_shape), its paint, its face and
    what stands on its roof itself, in the colours of its `streak`."""

    streak: Streak
    half: float

    width = 0.098
    top = 0.262
    chin = 0.06
    pillar = 0.004
    bogies = (0.3, -0.36)

    @property
    def nose(self) -> float:
        return self.streak.length

    @property
    def tip(self) -> float:
        return self.half - 0.008

    @property
    def start(self) -> float:
        """Where the nose starts falling from the roof."""
        return self.tip - self.nose

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        self._running_gear(m, (-self.half + 0.02, self.start), self.bogies)
        self._shell(m)
        self._sides(m)
        self._roof(m)
        return m

    def coach(self, half: float, kind: str) -> Model:
        """A coach `half` long each way behind this leading car, in its look, one of COACH_KINDS:
        the straight body of the leading car closed at both ends round a gangway, on two bogies,
        with its doors and windows (_coach_sides) and hatches on its roof."""
        m = Model()
        end = half - 0.012
        self._running_gear(m, (-half + 0.02, half - 0.02), (half - 0.18, -half + 0.18))
        body = self._section(0.0)

        def paint(span: int, part: int) -> RGB:
            return self._paint(None, part, (body[part][1] + body[part + 1][1]) / 2)

        _loft(m, [(-end, body), (end, body)], paint, 0.05)
        for u in (-end, end):
            out = 1.0 if u > 0 else -1.0
            cap = [(u, v, z) for v, z in body]
            m.faces.append(Face(cap, shade(self.streak.body, 0.85), (out, 0.0, 0.0)))
            gangway = (u, u + out * 0.012)
            m.box((min(gangway), max(gangway)), (-0.055, 0.055), (0.07, 0.235), (48, 48, 52))
        self._coach_sides(m, end, kind)
        self._fittings(m, (-end, end))
        return m

    def _shape(self, t: float) -> tuple[float, float, float, float]:
        """The nose `t` of the way from where it starts to its tip: the height of its top, its
        half width, the height of its chin and how round its top edges are."""
        raise NotImplementedError

    def _paint(self, t: float | None, part: int, z: float) -> RGB:
        """The colour of a part of the body `t` along the nose, or on the straight body if none,
        its middle `z` high."""
        raise NotImplementedError

    def _face(self, m: Model, tip: float, end: list[tuple[float, float]]) -> None:
        """What is on the nose's flat tip, `end` its outline."""
        raise NotImplementedError

    def _roof(self, m: Model) -> None:
        """What stands on the roof."""
        raise NotImplementedError

    def _section(self, t: float) -> list[tuple[float, float]]:
        """The cross-section `t` along the nose: from its bottom left corner up its side, parted
        at the streak's heights, as many as fit under its rounded edge, up round that edge in
        three parts and down the other side."""
        top, half, chin, r = self._shape(t)
        edge = top - r
        r = min(r, half - self.pillar - 0.002)
        foot = min(edge + 0.0002, top - r - 0.0002)
        edge = min(edge, foot - 0.0002)
        splits = self.streak.splits
        low, high = chin + 0.001, edge - 0.001 * (len(splits) + 1)
        parted = [min(max(z, low + 0.001 * k), high + 0.001 * k) for k, z in enumerate(splits)]
        arc = [
            (-half + r + r * math.cos(angle), top - r + r * math.sin(angle))
            for angle in (math.pi - math.pi / 2 * k / CAB_ARC for k in range(CAB_ARC + 1))
        ]
        left = [
            (-half, chin),
            *((-half, z) for z in parted),
            (-half, edge),
            (-half, foot),
            *arc,
            (-self.pillar, top),
        ]
        return left + [(-v, z) for v, z in reversed(left)]

    def _sections(self) -> list[tuple[float, list[tuple[float, float]]]]:
        """The body's cross-sections from its back to the tip of its nose."""
        body = self._section(0.0)
        nose = [(self.start + self.nose * t, self._section(t)) for t in NOSE_STEPS]
        return [(-self.half + 0.012, body), *nose]

    def _edges(self) -> list[float]:
        """The heights the straight sides are parted at, up to where the roof curves over."""
        count = len(self.streak.splits) + 4
        return [z for _, z in self._section(0.0)[:count]]

    def _shell(self, m: Model) -> None:
        """The body lofted from its back to the tip of its nose, the windscreen mirroring the
        sky, with its back closed behind the gangway and its tip capped."""
        sections = self._sections()

        def paint(span: int, part: int) -> RGB:
            (ua, pa), (ub, pb) = sections[span], sections[span + 1]
            z = (pa[part][1] + pa[part + 1][1] + pb[part][1] + pb[part + 1][1]) / 4
            t = None if span == 0 else ((ua + ub) / 2 - self.start) / self.nose
            return self._paint(t, part, z)

        start = len(m.faces)
        _loft(m, sections, paint, 0.05)
        m.faces[start:] = [
            replace(face, polish=0.45) if face.color == WINDOW else face for face in m.faces[start:]
        ]
        (back, body), (tip, end) = sections[0], sections[-1]
        m.faces.append(
            Face([(back, v, z) for v, z in body], shade(self.streak.body, 0.85), (-1.0, 0.0, 0.0))
        )
        m.faces.append(
            Face([(tip, v, z) for v, z in end], shade(self.streak.tip, 1.15), (1.0, 0.0, 0.0))
        )
        m.box((-self.half, -self.half + 0.012), (-0.055, 0.055), (0.07, 0.235), (48, 48, 52))
        self._face(m, tip, end)

    def _running_gear(self, m: Model, span: tuple[float, float], bogies: tuple[float, ...]) -> None:
        """Bogies at `bogies` under the skirts, their wheels showing below them, and the dark
        underframe over `span` between."""
        m.box(span, (-0.08, 0.08), (0.03, self.chin), FRAME)
        for c in bogies:
            wheels = [c - 0.05, c + 0.05]
            m.wheels(wheels, 0.03, FRAME, 0.07)
            for u in wheels:
                parts.disc_wheel(m, u, 0.03, 0.07, FRAME)
            parts.bogie_frame(m, c, 0.08, 0.036, 0.082)

    def _sides(self, m: Model) -> None:
        """What is painted on the straight sides: the passenger windows and a door."""
        if not keeping_fine():
            return
        back, front = -self.half + 0.02, self.start - 0.004
        door = (front - 0.06, front - 0.034)
        count = int((door[0] - 0.02 - back) // 0.042)
        panes = [(u, u + 0.03) for u in (back + 0.012 + k * 0.042 for k in range(count))]
        with m.fine():
            for v in (self.width + 0.0006, -self.width - 0.0006):
                self._doors(m, [door], v, True)
                self._panes(m, panes, v, WINDOW)

    def _coach_sides(self, m: Model, end: float, kind: str) -> None:
        """A coach's sides up to `end` each way: a door near each end and a row of windows
        between, with people at them when it is full and tables laid at a dining car's wider
        ones; or a mail car's wide loading door in its middle with a few small windows either
        side."""
        if not keeping_fine():
            return
        w = self.width + 0.0006
        if kind == "mail":
            doors = [(-0.04, 0.04)]
            panes = [(u - 0.015, u + 0.015) for u in (-0.22, -0.16, 0.16, 0.22)]
        else:
            doors = [(-end + 0.012, -end + 0.038), (end - 0.038, end - 0.012)]
            step, width = (0.064, 0.05) if kind == "dining" else (0.042, 0.03)
            count = int((doors[1][0] - doors[0][1] - 0.03 - width) // step) + 1
            first = -((count - 1) * step + width) / 2
            panes = [(first + k * step, first + k * step + width) for k in range(count)]
        glass = INSIDE if kind in ("full", "dining") else WINDOW
        with m.fine():
            for v in (w, -w):
                self._doors(m, doors, v, kind != "mail")
                self._panes(m, panes, v, glass)
        low, high = self.streak.panes
        seats = [(span, (low + 0.004, high - 0.004)) for span in panes]
        if kind == "full":
            _passengers(m, seats, w)
        elif kind == "dining":
            _diners(m, seats, w)

    def _doors(self, m: Model, doors: list[tuple[float, float]], v: float, glazed: bool) -> None:
        """Plug doors on the side `v` out: their edges up the side and, if `glazed`, a window."""
        s, edges = self.streak, self._edges()
        low, high = s.panes
        on = v + math.copysign(2 * parts.LAYER, v)
        for a, b in doors:
            for u in ((a, a + 0.002), (b - 0.002, b)):
                _upright(m, u, (0.12, edges[-1] - 0.004), on, shade(s.body, 0.6), edges)
            if glazed:
                parts.plate(m, (a + 0.005, b - 0.005), (low + 0.002, high - 0.002), on, WINDOW)

    def _panes(self, m: Model, panes: list[tuple[float, float]], v: float, glass: RGB) -> None:
        """Windows on the side `v` out, of `glass`, a glint in each one with no one behind it."""
        low, high = self.streak.panes
        out = math.copysign(1.0, v)
        for a, b in panes:
            parts.plate(m, (a, b), (low, high), v + out * 2 * parts.LAYER, glass)
            if glass == WINDOW:
                parts.plate(
                    m,
                    (a + 0.003, a + 0.012),
                    (high - 0.009, high - 0.003),
                    v + out * 3 * parts.LAYER,
                    shade(WINDOW, 1.8),
                )

    def _fittings(
        self, m: Model, span: tuple[float, float], hatches: tuple[float, ...] = ()
    ) -> None:
        """Hatches across the roof, at `hatches` or else on a length of it (_loft) in from each
        end and in its middle."""
        if not keeping_fine():
            return
        top, roof = self.top, shade(self.streak.roof, 0.92)
        back, front = span
        count = max(1, math.ceil((front - back) / 0.05))
        length = (front - back) / count
        if not hatches:
            hatches = tuple(back + (k + 0.5) * length - 0.002 for k in (1, count // 2, count - 2))
        with m.fine():
            for at in hatches:
                parts.roof_plate(
                    m, (at, at + 0.004), (-0.06, 0.06), top + 0.0006, shade(roof, 0.75)
                )


HST_YELLOW: RGB = (236, 196, 36)
EXEC_GREY: RGB = (64, 66, 72)
EXEC_LIGHT: RGB = (212, 208, 196)
EXEC_RED: RGB = (196, 40, 44)
KML_SILVER: RGB = (204, 208, 212)
KML_ROOF: RGB = (168, 172, 178)
KML_YELLOW: RGB = (242, 196, 30)
KML_BLUE: RGB = (28, 70, 168)
KML_DARK: RGB = (52, 54, 60)
KML_STRIPES: tuple[RGB, ...] = (
    (214, 40, 52),
    (240, 140, 30),
    (242, 196, 30),
    (60, 160, 70),
    (40, 110, 200),
)


def _region(splits: int, part: int) -> str:
    """Where a part of a HighSpeed body's cross-section with `splits` heights along its sides
    lies: up its sides, the canopy's foot, the rounded edges, the top or the pillar in the
    top's middle."""
    n = splits + 2
    if part == n + CAB_ARC + 2:
        return "pillar"
    if n + CAB_ARC + 1 <= part <= n + CAB_ARC + 3:
        return "top"
    if n + 1 <= part <= n + CAB_ARC or n + CAB_ARC + 4 <= part <= n + 2 * CAB_ARC + 3:
        return "arc"
    if part in (n, n + 2 * CAB_ARC + 4):
        return "canopy"
    return "side"


# The sides of a prism: a point (u, v, z) lies within one where a * u + b * v + c * z is at least d.
type Planes = list[tuple[float, float, float, float]]
# A part of a curved shell: its corners and the way it faces.
type Facet = tuple[list[tuple[float, float, float]], tuple[float, float, float]]

# How far proud of a curved shell each layer of paint on it lies.
SKIN = 0.0011


def _prism(outline: Iterable[tuple[float, float]], axes: tuple[int, int]) -> Planes:
    """The sides of the prism standing on a convex `outline` drawn in two of the three axes along,
    across and up (0, 1 and 2) and running right through the model the third way."""
    points = list(outline)
    middle = [sum(p[k] for p in points) / len(points) for k in (0, 1)]
    planes: Planes = []
    for (a0, b0), (a1, b1) in zip(points, points[1:] + points[:1], strict=True):
        na, nb = b0 - b1, a1 - a0
        if na * (middle[0] - a0) + nb * (middle[1] - b0) < 0:
            na, nb = -na, -nb
        sides = [0.0, 0.0, 0.0]
        sides[axes[0]], sides[axes[1]] = na, nb
        planes.append((sides[0], sides[1], sides[2], na * a0 + nb * b0))
    return planes


def _streak(points: list[tuple[float, float]], width: float, axes: tuple[int, int]) -> list[Planes]:
    """A line `width` wide through `points` drawn in two of the three axes, as the prism each of
    its lengths is cut out with."""
    lengths = []
    for (a0, b0), (a1, b1) in itertools.pairwise(points):
        size = math.hypot(a1 - a0, b1 - b0) or 1.0
        na, nb = -(b1 - b0) / size * width / 2, (a1 - a0) / size * width / 2
        edges = [(a0 - na, b0 - nb), (a1 - na, b1 - nb), (a1 + na, b1 + nb), (a0 + na, b0 + nb)]
        lengths.append(_prism(edges, axes))
    return lengths


def _cut_to(
    corners: list[tuple[float, float, float]], planes: Planes
) -> list[tuple[float, float, float]]:
    """The part of a flat face within a prism."""
    for a, b, c, d in planes:
        heights = [a * u + b * v + c * z - d for u, v, z in corners]
        kept = []
        for k, (p, fp) in enumerate(zip(corners, heights, strict=True)):
            q, fq = corners[(k + 1) % len(corners)], heights[(k + 1) % len(corners)]
            if fp >= 0:
                kept.append(p)
            if (fp >= 0) != (fq >= 0):
                share = fp / (fp - fq)
                kept.append(
                    (
                        p[0] + (q[0] - p[0]) * share,
                        p[1] + (q[1] - p[1]) * share,
                        p[2] + (q[2] - p[2]) * share,
                    )
                )
        corners = kept
        if len(corners) < 3:
            return []
    return corners


def _lay(
    m: Model,
    shell: Iterable[Facet],
    planes: Planes,
    color: RGB,
    layer: int = 1,
    polish: float = WASHED,
    under: bool = False,
    over: bool = False,
) -> None:
    """Paint on a curved shell within a prism, cut where the shell bends so that every piece lies
    flat on one part of it, `layer` layers proud. What has more paint over it lies `under`: its
    lowest corners count several times over, as the foot of a _facet does. Where little of a piece
    stands above the foot of its part, its highest corners can count so to bring it `over` it."""
    lift = layer * SKIN
    for corners, (nu, nv, nz) in shell:
        piece = _cut_to(corners, planes)
        if not piece:
            continue
        raised = [(u + nu * lift, v + nv * lift, z + nz * lift) for u, v, z in piece]
        if under or over:
            mark = (min if under else max)(z for _, _, z in raised)
            raised = [p for p in raised for _ in range(12 if abs(p[2] - mark) < 1e-6 else 1)]
        m.faces.append(Face(raised, color, (nu, nv, nz), polish=polish))


def _part_way(
    p: tuple[float, float, float], q: tuple[float, float, float], share: float
) -> tuple[float, float, float]:
    """The point `share` of the way from one to another."""
    return (
        p[0] + (q[0] - p[0]) * share,
        p[1] + (q[1] - p[1]) * share,
        p[2] + (q[2] - p[2]) * share,
    )


def _moved(
    p: tuple[float, float, float], way: tuple[float, float, float], far: float
) -> tuple[float, float, float]:
    """A point moved `far` along a way."""
    return p[0] + way[0] * far, p[1] + way[1] * far, p[2] + way[2] * far


def _raised(normal: tuple[float, float, float], soft: float) -> tuple[float, float, float]:
    """A way out of a curved shell turned up by `soft`, so that the shell is shaded as softly as
    under an overcast sky and its flats don't show."""
    nu, nv, nz = normal
    size = math.hypot(nu, nv, nz + soft)
    return nu / size, nv / size, (nz + soft) / size


def _facet(
    m: Model,
    corners: list[tuple[float, float, float]],
    color: RGB,
    inside: tuple[float, float, float],
    foot: int = 0,
    polish: float = WASHED,
    soft: float = 0.0,
) -> Facet:
    """A part of a shell facing away from `inside`. Its first `foot` corners, the lowest or the
    foremost, count several times over in where it stands in the painter's order, so that what
    lies anywhere on it is painted after it."""
    normal = _raised(_outward(corners, inside), soft)
    counted = [c for c in corners[:foot] for _ in range(12)] + corners[foot:]
    m.faces.append(Face(counted, color, normal, polish=polish))
    return corners, normal


def _knotted(
    corners: list[tuple[float, float, float]], stops: Iterable[float]
) -> list[tuple[float, float, float]]:
    """A face with a corner more wherever an edge of it passes one of the `stops` along, so that
    it meets the faces beside it, which are cut there, without a gap of a pixel."""
    knots = sorted(set(stops))
    found = []
    for p, q in zip(corners, corners[1:] + corners[:1], strict=True):
        found.append(p)
        low, high = min(p[0], q[0]) + 1e-6, max(p[0], q[0]) - 1e-6
        passed = [u for u in knots if low < u < high]
        for u in passed if p[0] < q[0] else reversed(passed):
            share = (u - p[0]) / (q[0] - p[0])
            found.append((u, p[1] + (q[1] - p[1]) * share, p[2] + (q[2] - p[2]) * share))
    return found


TGV_ORANGE: RGB = (250, 116, 40)
TGV_BELLY: RGB = (222, 102, 40)
TGV_BAND: RGB = (62, 66, 76)
TGV_MESH: RGB = (42, 44, 50)
TGV_WHITE: RGB = (242, 238, 228)
TGV_ROOF: RGB = (126, 128, 134)
TGV_GUTTER: RGB = (172, 174, 178)
TGV_FRAME: RGB = (112, 116, 122)
TGV_SMOOTH: RGB = (142, 145, 150)
TGV_DARK: RGB = (34, 35, 39)
TGV_SLAT: RGB = (66, 68, 73)
TGV_TRUCK: RGB = (62, 64, 69)
TGV_DAMPER: RGB = (146, 164, 180)
TGV_SPRING: RGB = (232, 222, 190)
TGV_INSULATOR: RGB = (128, 66, 46)
TGV_REFLECTOR: RGB = (196, 202, 206)
POST_YELLOW: RGB = (248, 202, 40)
POST_BLUE: RGB = (36, 74, 156)

# The logo on a TGV's sides, as patches of each letter in a square its height, upright.
TGV_LOGO: tuple[tuple[tuple[tuple[float, float], ...], ...], ...] = (
    (
        ((0.0, 0.76), (0.94, 0.76), (0.94, 1.0), (0.0, 1.0)),
        ((0.33, 0.0), (0.62, 0.0), (0.62, 0.78), (0.33, 0.78)),
    ),
    (
        ((0.0, 0.76), (0.92, 0.76), (0.92, 1.0), (0.0, 1.0)),
        ((0.0, 0.0), (0.28, 0.0), (0.28, 0.78), (0.0, 0.78)),
        ((0.26, 0.0), (0.92, 0.0), (0.92, 0.22), (0.26, 0.22)),
        ((0.64, 0.2), (0.92, 0.2), (0.92, 0.52), (0.64, 0.52)),
    ),
    (
        ((0.0, 1.0), (0.3, 1.0), (0.56, 0.0), (0.34, 0.0)),
        ((0.34, 0.0), (0.58, 0.0), (0.96, 1.0), (0.66, 1.0)),
    ),
)


def _raised_arm(m: Model, u: float, floor: float) -> None:
    """The single-arm pantograph raised at `u` on a roof `floor` high: a frame of two bars on
    insulators, a lower arm rising forward to the knee, an upper arm of two tubes back over
    it, and the two strips of its head with their horns."""
    knee, head = (u + 0.06, floor + 0.066), (u - 0.012, floor + 0.12)
    steel, strip = (106, 108, 116), (150, 152, 158)
    with m.coarse():
        m.slope((u - 0.04, floor + 0.01), knee, (-0.012, 0.012), PANTOGRAPH)
        m.slope(knee, head, (-0.008, 0.008), PANTOGRAPH)
        m.box(
            (head[0] - 0.012, head[0] + 0.012),
            (-0.07, 0.07),
            (head[1], head[1] + 0.006),
            PANTOGRAPH,
        )
    if not keeping_fine():
        return
    bar = floor + 0.016
    with m.fine():
        for v in (0.032, -0.032):
            parts.pipe(m, [(u - 0.054, v, bar), (u + 0.054, v, bar)], 0.0034, steel, 4)
            for at in (u - 0.046, u + 0.046):
                start = len(m.faces)
                m.cylinder_up(at, 0.006, (floor, bar), TGV_INSULATOR, 8)
                m.move(start, 0.0, v)
        for at in (u - 0.046, u + 0.046):
            parts.pipe(m, [(at, -0.032, bar), (at, 0.032, bar)], 0.0034, steel, 4)
        parts.pipe(m, [(u - 0.046, 0.0, bar), (knee[0], 0.0, knee[1])], 0.0068, steel, 6)
        rod = [(u - 0.026, 0.014, bar), (knee[0] - 0.008, 0.008, knee[1] - 0.004)]
        parts.pipe(m, rod, 0.002, parts.BRIGHT, 4)
        for v in (0.022, -0.022):
            arm = [(knee[0], v * 0.25, knee[1]), (head[0], v, head[1])]
            parts.pipe(m, arm, 0.0034, steel, 4)
        for at in (head[0] - 0.0095, head[0] + 0.0095):
            high = head[1] + 0.005
            m.box((at - 0.0042, at + 0.0042), (-0.052, 0.052), (high - 0.004, high), strip)
            for side in (1.0, -1.0):
                horn = [(at, side * 0.052, high - 0.002), (at, side * 0.068, high - 0.005)]
                horn.append((at, side * 0.079, high - 0.015))
                parts.pipe(m, horn, 0.0028, strip, 4)


@dataclass(frozen=True)
class SudEst:
    """A power car of the first TGV, SNCF's TGV Sud-Est of 1981, in its first colours, as set 16
    that ran at 380 km/h wears them again: orange with a white band along its whole length and
    over it a dark one, edged in white and ending on a slant at the cab door. Its nose is a long
    bonnet sloping from two raked windscreens to a blunt front, a pair of lamps either side of a
    grille low on it, SNCF on the ribbed cover of its coupler and a plough below. The cab's grey
    roof runs up over a ramp to the louvres of its resistors and a smooth hood ahead of the
    pantograph's well. Its bogies stand in the open between deep skirts. Its coaches share a
    bogie between every two, a cream coil spring standing on it in the gap either side, and a
    high-voltage line runs along their ribbed roofs from one power car to the other."""

    half: float = 0.57
    number: str = "16"

    width = 0.098
    foot = 0.05
    sill = 0.2
    eave = 0.246
    lean = 0.0915
    seam = 0.245
    cab = 0.33
    louvred = (0.418, 0.755)
    well = 0.935
    # How long its power car is drawn from, and from how far behind the tip a shorter one is drawn
    # in closer.
    long = 1.14
    fold = 0.42

    @property
    def chimney(self) -> None:
        return None

    @property
    def bogies(self) -> tuple[float, float]:
        """Where its bogies are, the same from either end however long it is."""
        return (self.half - 0.32, 0.14 - self.half)

    def model(self) -> Model:
        m = Model()
        h = self.half
        self._trucks(m, [(c, (-0.074, 0.074), (-0.104, 0.104)) for c in self.bogies])
        for c in self.bogies:
            self._underframe(m, (c - 0.135, c + 0.125))
        belly = (self.bogies[1] + 0.112, self.bogies[0] - 0.112)
        self._belly(m, belly)
        stops = [-h, h - 0.87, h - 0.5, h - self.seam]
        knots = [*self._cuts((-h, h - 0.315), 0.07), *self._cuts(belly, 0.11), *stops]
        self._flank(m, stops, knots)
        self._crest(m, (-h, h - 0.315), (h - 0.366, h - 0.333))
        self._power_sides(m, stops)
        self._front_end(m)
        self._cab_top(m)
        self._raised_roof(m)
        return m

    def coach(self, half: float, kind: str) -> Model:
        """A coach of the set, articulated with the next: half a bogie under each end, and at its
        back end the springs of the one it shares. A door near its front end and a row of big
        windows behind it; a bar car has its tables laid and says so; a mail car has no windows
        but a wide loading door in its middle, POSTES in white and the post's bird on yellow."""
        m = Model()
        ends = [(half + 0.02, (-0.08,), (-0.112, 0.0)), (-half - 0.02, (0.08,), (0.0, 0.112))]
        self._trucks(m, ends)
        for out in (1.0, -1.0):
            self._underframe(m, _span(out, half - 0.14, half))
        belly = (-half + 0.125, half - 0.125)
        self._belly(m, belly)
        windows = self._windows(half)
        stops = [-half, (windows[1][1] + windows[2][0]) / 2, windows[-1][1] + 0.008, half]
        if kind == "mail":
            stops = [-half, -0.19, 0.19, half]
        knots = [*self._cuts((-half, half), 0.07), *self._cuts(belly, 0.11), *stops]
        self._flank(m, stops, knots)
        self._crest(m, (-half, half), None if kind == "mail" else self._door(half))
        self._ribbed_roof(m, (-half, half))
        self._coach_flanks(m, half, kind, stops)
        self._joint(m, half)
        return m

    def _back_from_tip(self, s: float) -> float:
        """Where along the power car lies what is `s` behind the tip of its nose."""
        if s <= self.fold:
            return self.half - s
        drawn_in = (2 * self.half - self.fold) / (self.long - self.fold)
        return self.half - self.fold - (s - self.fold) * drawn_in

    @staticmethod
    def _cuts(span: tuple[float, float], length: float) -> list[float]:
        """Where `span` is cut into lengths of about `length`, both its ends among them."""
        back, front = span
        count = max(1, round((front - back) / length))
        return [back + (front - back) * k / count for k in range(count + 1)]

    def _trucks(
        self, m: Model, trucks: list[tuple[float, tuple[float, ...], tuple[float, float]]]
    ) -> None:
        """Bogies, or the halves of shared ones, each its middle, where its axles and how far its
        frame reaches from there: solid wheels inside a dark frame with axle boxes and springs,
        a pale damper along it and the bracket it pulls on."""
        radius = 0.033
        for c, axles, reach in trucks:
            wheels = [c + a for a in axles]
            m.wheels(wheels, radius, FRAME, 0.07)
            for u in wheels:
                parts.disc_wheel(m, u, radius, 0.07, (86, 88, 92))
            if not keeping_fine():
                continue
            low, high = c + reach[0], c + reach[1]
            with m.fine():
                for side in (1.0, -1.0):
                    m.box((low, high), _span(side, 0.083, 0.09), (0.032, 0.041), TGV_TRUCK)
                    for u in wheels:
                        m.box(
                            (u - 0.012, u + 0.012),
                            _span(side, 0.083, 0.0935),
                            (0.023, 0.039),
                            shade(TGV_TRUCK, 1.25),
                        )
                        for turn in range(3):
                            z = 0.041 + 0.0032 * turn
                            m.box(
                                (u - 0.009, u + 0.009),
                                _span(side, 0.085, 0.092),
                                (z, z + 0.002),
                                parts.STEEL,
                            )
                    start = len(m.faces)
                    toward = 1.0 if axles[0] < 0 else -1.0
                    damper = sorted((c - toward * 0.058, c - toward * 0.004))
                    m.cylinder_along((damper[0], damper[1]), 0.0048, 0.029, TGV_DAMPER, None, 8)
                    m.move(start, 0.0, side * 0.0945)
                    bracket = c - toward * 0.004
                    _flat(
                        m,
                        side * 0.0962,
                        [
                            (bracket - 0.009, 0.048),
                            (bracket + 0.009, 0.048),
                            (bracket + 0.004, 0.022),
                            (bracket - 0.004, 0.022),
                        ],
                        shade(TGV_DAMPER, 0.95),
                    )

    def _underframe(self, m: Model, span: tuple[float, float]) -> None:
        """The dark behind the bogies, in short lengths."""
        back, front = span
        count = math.ceil((front - back) / 0.07)
        for k in range(count):
            a, b = back + (front - back) * k / count, back + (front - back) * (k + 1) / count
            for v in (0.064, -0.064):
                corners = [(a, v, 0.016), (b, v, 0.016), (b, v, 0.052), (a, v, 0.052)]
                m.faces.append(Face(corners, (30, 30, 33), (0.0, math.copysign(1.0, v), 0.0)))

    def _belly(self, m: Model, span: tuple[float, float]) -> None:
        """The deep skirts between the bogies, narrowing to their foot and cut back to it on a
        slant at both ends, in panels."""
        w, foot, low, narrow = self.width, self.foot, 0.016, 0.085
        cuts = self._cuts(span, 0.11)
        feet = [cuts[0] + 0.016, *cuts[1:-1], cuts[-1] - 0.016]
        for side in (1.0, -1.0):
            shell = []
            for (a, b), (c, d) in zip(
                itertools.pairwise(cuts), itertools.pairwise(feet), strict=True
            ):
                corners = [
                    (c, side * narrow, low),
                    (d, side * narrow, low),
                    (b, side * w, foot),
                    (a, side * w, foot),
                ]
                shell.append(_facet(m, corners, TGV_BELLY, (0.0, 0.0, 0.06), 2))
            if not keeping_fine():
                continue
            with m.finest():
                for at in cuts[1:-1]:
                    for planes in _streak([(at, 0.0), (at, 0.07)], 0.0016, (0, 2)):
                        _lay(m, shell, planes, shade(TGV_BELLY, 0.62))

    def _flank(self, m: Model, stops: list[float], knots: list[float]) -> None:
        """The upright sides up to the sill, far out in three broad bands, white, dark and orange,
        and up close one wall to each length between the `stops`, short enough to be painted
        after the bogies under them, knotted to the orange over it and the skirts under it."""
        w, foot = self.width, self.foot
        bands = (
            (foot, 0.108, TGV_WHITE),
            (0.108, 0.182, TGV_BAND),
            (0.182, self.sill, TGV_ORANGE),
        )
        for side in (1.0, -1.0):
            v, out = side * w, (0.0, side, 0.0)
            for a, b in itertools.pairwise(stops):
                with m.coarse():
                    for low, high, color in bands:
                        strip = [(a, v, low), (b, v, low), (b, v, high), (a, v, high)]
                        m.faces.append(Face(strip, color, out, polish=WASHED))
                if not keeping_fine():
                    continue
                with m.fine():
                    wall = [(a, v, foot), (b, v, foot), (b, v, self.sill), (a, v, self.sill)]
                    m.faces.append(Face(_knotted(wall, knots), TGV_ORANGE, out, polish=WASHED))

    @staticmethod
    def _strip(
        m: Model,
        stops: list[float],
        u: tuple[float, float],
        z: tuple[float, float],
        v: float,
        color: RGB,
    ) -> None:
        """A patch on the side `v` out, cut where the wall under it is."""
        low, high = u
        cuts = [low, *(at for at in stops if low < at < high), high]
        for a, b in itertools.pairwise(cuts):
            parts.plate(m, (a, b), z, v, color)

    def _crest(self, m: Model, span: tuple[float, float], door: tuple[float, float] | None) -> None:
        """The orange over the bands, leaning in to the roof, with the top of the `door` cut in
        it under its gutter, and the pale rim along its top."""
        for side in (1.0, -1.0):
            shell = []
            for a, b in itertools.pairwise(self._cuts(span, 0.07)):
                for (v0, z0), (v1, z1), color in (
                    ((self.width, self.sill), (self.lean, self.eave), TGV_ORANGE),
                    ((self.lean, self.eave), (0.0865, 0.2503), TGV_GUTTER),
                ):
                    corners = [
                        (a, side * v0, z0),
                        (b, side * v0, z0),
                        (b, side * v1, z1),
                        (a, side * v1, z1),
                    ]
                    patch = _facet(m, corners, color, (a, 0.0, 0.1), 2)
                    if color == TGV_ORANGE:
                        shell.append(patch)
            if door is None or not keeping_fine():
                continue
            low, high = door
            seam = shade(TGV_ORANGE, 0.42)
            joint = [(low, 0.2), (low, 0.2315), (high, 0.2315), (high, 0.2)]
            with m.finest():
                for planes in _streak(joint, 0.0012, (0, 2)):
                    _lay(m, shell, planes, seam, 3)
                for planes in _streak(
                    [(low - 0.016, 0.2395), (high + 0.02, 0.2395)], 0.0018, (0, 2)
                ):
                    _lay(m, shell, planes, seam, 3)

    def _banded(self, m: Model, v: float, stops: list[float], front: float, slant: float) -> None:
        """The white band along the side `v` out, and the dark one over it with its white edge up
        to `front`, ending `slant` further back at its top."""
        out = v + math.copysign(parts.LAYER, v)
        back = stops[0]
        self._strip(m, stops, (back, stops[-1]), (0.063, 0.106), out, TGV_WHITE)
        last = max(at for at in stops if at < front - slant)
        if last > back:
            self._strip(m, stops, (back, last), (0.106, 0.1925), out, TGV_BAND)
            self._strip(m, stops, (back, last), (0.1925, self.sill), out, TGV_WHITE)
        edge = 0.0085 if slant else 0.0
        top, high = front - slant, front - slant + edge
        dark = [(last, 0.106), (front, 0.106), (top, 0.1925), (last, 0.1925)]
        line = [(last, 0.1925), (top, 0.1925), (high, self.sill), (last, self.sill)]
        strip = [(front, 0.106), (front + edge, 0.106), (high, self.sill), (top, 0.1925)]
        _flat(m, out, dark, TGV_BAND)
        _flat(m, out, line, TGV_WHITE)
        if slant:
            _flat(m, out, strip, TGV_WHITE)

    def _joints(self, m: Model, v: float, at: Iterable[float], z: tuple[float, float]) -> None:
        """Upright joints at each `at` on the side `v` out, as thin as they come, each in a darker
        shade of the bands it crosses."""
        low, high = z
        bands = (
            (self.foot, 0.063, TGV_ORANGE),
            (0.063, 0.106, TGV_WHITE),
            (0.106, 0.1925, TGV_BAND),
            (0.1925, self.sill, TGV_WHITE),
        )
        with m.finest():
            for u in at:
                for foot, head, color in bands:
                    a, b = max(low, foot), min(high, head)
                    if a < b:
                        parts.plate(m, (u, u), (a, b), v, shade(color, 0.55))

    def _power_sides(self, m: Model, stops: list[float]) -> None:
        """What is painted and let into a power car's sides: the bands, the mesh over its
        transformer, the logo behind it, SNCF, the cab door between its handrails and the number
        on the hatch ahead of it."""
        if not keeping_fine():
            return
        at = self._back_from_tip
        with m.fine():
            for side in (1.0, -1.0):
                v = side * self.width
                layer = side * parts.LAYER
                self._banded(m, v, stops, at(0.36), 0.025)
                mesh = (at(0.925), at(0.425))
                self._strip(m, stops, mesh, (0.1135, 0.1865), v + 2 * layer, TGV_MESH)
                strands = 34
                with m.finest():
                    for k in range(strands):
                        u = mesh[0] + (mesh[1] - mesh[0]) * (k + 0.5) / strands
                        strand = (u - 0.0022, u + 0.0022)
                        parts.plate(m, strand, (0.116, 0.184), v + 3 * layer, shade(TGV_MESH, 1.22))
                vent = (at(1.112), at(1.084))
                parts.plate(m, vent, (0.1135, 0.1865), v + 2 * layer, TGV_MESH)
                with m.finest():
                    joint = (at(0.4), at(0.4))
                    parts.plate(m, joint, (0.108, 0.191), v + 2 * layer, shade(TGV_BAND, 0.7))
                self._logo(m, v + 2 * layer, at(1.0045), (0.1215, 0.1775))
                parts.plate(m, (at(0.64), at(0.618)), (0.081, 0.091), v + 2 * layer, TGV_SLAT)
                parts.plate(m, (at(0.39), at(0.373)), (0.0515, 0.059), v + 2 * layer, TGV_DARK)
                for s in (0.334, 0.366):
                    with m.finest():
                        for low, high, color in (
                            (0.068, 0.106, TGV_WHITE),
                            (0.106, 0.199, TGV_ORANGE),
                        ):
                            joint = (at(s), at(s))
                            parts.plate(m, joint, (low, high), v + 3 * layer, shade(color, 0.55))
                rail = (at(0.3262) - 0.0012, at(0.3262) + 0.0012)
                parts.plate(m, rail, (0.076, 0.158), v + 3 * layer, TGV_DARK)
        out = self.width + 3 * parts.LAYER
        with m.finest():
            _letters(m, "SNCF", (at(0.455), 0.0845), out, TGV_BAND, 0.0024)
            self._number(m, out, at(0.2825), (0.13, 0.1566))

    def _logo(self, m: Model, v: float, middle: float, z: tuple[float, float]) -> None:
        """TGV in leaning white letters on the side `v` out, reading from either side."""
        low, high = z
        tall, wide = high - low, 0.0425
        way = math.copysign(1.0, v)
        begin = -1.4 * wide - 0.006
        for k, letter in enumerate(TGV_LOGO):
            for patch in letter:
                points = [
                    (middle + way * (begin + wide * (k + x * 0.8) + 0.012 * y), low + tall * y)
                    for x, y in patch
                ]
                _flat(m, v, points, TGV_WHITE)

    def _number(self, m: Model, out: float, middle: float, z: tuple[float, float]) -> None:
        """The set's number in leaning white figures on both sides, `out` from the middle."""
        low, high = z
        dot = (high - low) / 7
        columns = 6 * len(self.number) - 1
        with m.fine():
            for side in (1.0, -1.0):
                for place, figure in enumerate(self.number):
                    for r, row in enumerate(GLYPHS[figure]):
                        z1 = high - dot * r
                        slip = 0.28 * (z1 - low)
                        for k, mark in enumerate(row):
                            if mark != "X" or (k and row[k - 1] == "X"):
                                continue
                            run = len(row[k:]) - len(row[k:].lstrip("X"))
                            a = (6 * place + k - columns / 2) * dot + slip
                            u = (middle + side * a, middle + side * (a + run * dot))
                            parts.plate(m, (min(u), max(u)), (z1 - dot, z1), side * out, TGV_WHITE)

    def _front_end(self, m: Model) -> None:
        """The nose ahead of the cab: its sides drawing in, its bonnet and front, the jaw under
        them and the plough, with everything painted on them up close."""
        white = [(0.0385, 0.0585), (0.0425, 0.088), (self.seam, 0.106), (self.seam, 0.063)]
        for side in (1.0, -1.0):
            shells = self._nose_skin(m, side)
            at = self._back_from_tip
            _lay(m, shells["side"], _prism([(at(s), z) for s, z in white], (0, 2)), TGV_WHITE)
            if keeping_fine():
                with m.fine():
                    self._nose_paint(m, side, shells)
        self._cover(m)
        self._plough(m)

    def _nose_skin(self, m: Model, side: float) -> dict[str, list[Facet]]:
        """One side of the nose's shell in orange, as patches of its `side`, `jaw`, `bonnet` and
        `front`: every station how far it lies behind the tip, how far out and how high."""

        def to(points: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
            return [(self.half - s, side * v, z) for s, v, z in points]

        inside = (self.half - 0.2, 0.0, 0.1)
        crease = (
            (0.02, 0.0745, 0.0885),
            (0.055, 0.0836, 0.1103),
            (0.09, 0.0896, 0.1295),
            (0.125, 0.0938, 0.147),
            (0.165, 0.0965, 0.1655),
            (0.205, 0.0978, 0.183),
            (0.245, 0.098, 0.2),
        )
        fold = [
            (0.0205 if k == 0 else s, v - (0.0005 if k == 0 else 0.0), 0.057 - 0.007 * s / 0.245)
            for k, (s, v, _) in enumerate(crease)
        ]
        under = (
            (0.034, 0.0705, 0.0385),
            (0.06, 0.0775, 0.0335),
            (0.09, 0.083, 0.029),
            (0.125, 0.0872, 0.0235),
            (0.165, 0.0893, 0.018),
            (0.2, 0.0898, 0.015),
        )
        middle = (
            (0.0, 0.0, 0.0925),
            (0.055, 0.0, 0.132),
            (0.09, 0.0, 0.1535),
            (0.125, 0.0, 0.174),
            (0.165, 0.0, 0.1955),
        )
        shoulder = (
            (0.0, 0.04, 0.092),
            (0.055, 0.0445, 0.1297),
            (0.09, 0.05, 0.1507),
            (0.125, 0.054, 0.1702),
        )
        corner = ((0.0, 0.058, 0.0913), (0.0065, 0.068, 0.0902))
        sill = ((0.183, 0.037, 0.197), (0.2, 0.072, 0.1985), (0.245, 0.098, 0.2))
        shells: dict[str, list[Facet]] = {"side": [], "jaw": [], "bonnet": [], "front": []}

        def skin(zone: str, points: list[tuple[float, float, float]], foot: int = 2) -> None:
            shells[zone].append(_facet(m, to(points), TGV_ORANGE, inside, foot))

        for k in range(6):
            skin("side", [fold[k], fold[k + 1], crease[k + 1], crease[k]])
        for k in range(5):
            skin("jaw", [under[k], under[k + 1], fold[k + 1], fold[k]], 0)
        skin("jaw", [under[5], fold[6], fold[5]], 0)
        for k in range(3):
            skin("bonnet", [middle[k], shoulder[k], shoulder[k + 1], middle[k + 1]])
            if k:
                skin("bonnet", [shoulder[k], crease[k], crease[k + 1], shoulder[k + 1]])
        skin("bonnet", [shoulder[0], *corner, crease[0], crease[1], shoulder[1]], 4)
        skin("bonnet", [middle[3], shoulder[3], sill[0], middle[4]])
        skin("bonnet", [shoulder[3], sill[1], sill[0]], 1)
        skin("bonnet", [shoulder[3], crease[3], crease[4], sill[1]])
        skin("bonnet", [crease[4], crease[5], sill[2], sill[1]])
        low = ((0.0, 0.0, 0.057), (0.0, 0.058, 0.057), (0.007, 0.0675, 0.057), fold[0])
        head = (middle[0], corner[0], corner[1], crease[0])
        chin = ((0.026, 0.0, 0.036), (0.026, 0.052, 0.036), (0.0285, 0.062, 0.037), under[0])
        for k in range(3):
            if k:
                skin("front", [low[k], low[k + 1], head[k + 1], head[k]])
            skin("jaw", [chin[k], chin[k + 1], low[k + 1], low[k]], 0)
        return shells

    def _nose_paint(self, m: Model, side: float, shells: dict[str, list[Facet]]) -> None:
        """The nose's lamps, grilles, letters and joints on one side of it."""
        at = self._back_from_tip
        seam = shade(TGV_ORANGE, 0.5)

        def plan(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
            return [(at(s), side * v) for s, v in points]

        def lines(
            zone: str, points: list[tuple[float, float]], axes: tuple[int, int], color: RGB
        ) -> None:
            with m.finest():
                for planes in _streak(points, 0.0012, axes):
                    _lay(m, shells[zone], planes, color, 4)

        bonnet = shells["bonnet"]
        lines(
            "bonnet",
            plan([(0.064, 0.0855), (0.0685, 0.06), (0.073, 0.03), (0.0745, 0.0)]),
            (0, 1),
            seam,
        )
        lines(
            "bonnet",
            plan([(0.0295, 0.0785), (0.0225, 0.055), (0.0205, 0.028), (0.0205, 0.0)]),
            (0, 1),
            seam,
        )
        lines("bonnet", plan([(0.0, 0.0), (0.0205, 0.0)]), (0, 1), seam)
        lamp = [
            (0.0235, 0.0165),
            (0.0235, 0.047),
            (0.0325, 0.066),
            (0.0445, 0.0675),
            (0.0518, 0.058),
            (0.0468, 0.0165),
        ]
        glass = [
            (0.0252, 0.018),
            (0.0252, 0.0463),
            (0.0335, 0.0642),
            (0.0438, 0.0654),
            (0.0501, 0.0572),
            (0.0452, 0.018),
        ]
        _lay(m, bonnet, _prism(plan(lamp), (0, 1)), shade(TGV_REFLECTOR, 1.1), 1, WASHED, True)
        _lay(m, bonnet, _prism(plan(glass), (0, 1)), (112, 120, 128), 2, WASHED, True)
        for s, v, size, tint in (
            (0.0352, 0.0285, 0.0056, (150, 36, 32)),
            (0.0382, 0.0533, 0.0072, LENS),
        ):
            for radius, color, layer in ((size, (72, 76, 82), 3), (size * 0.78, tint, 4)):
                disc = [
                    (
                        s + radius * math.cos(math.tau * k / 12),
                        v + radius * 1.3 * math.sin(math.tau * k / 12),
                    )
                    for k in range(12)
                ]
                with m.finest():
                    _lay(m, bonnet, _prism(plan(disc), (0, 1)), color, layer)
        vent = [(0.0235, 0.0), (0.0235, 0.0125), (0.0465, 0.0125), (0.0465, 0.0)]
        _lay(m, bonnet, _prism(plan(vent), (0, 1)), shade(TGV_ORANGE, 0.82), 1, WASHED, True)
        for k in range(3):
            v = 0.0018 + 0.0038 * k
            slit = [(0.0262, v), (0.0262, v + 0.0017), (0.0443, v + 0.0017), (0.0443, v)]
            with m.finest():
                _lay(m, bonnet, _prism(plan(slit), (0, 1)), shade(TGV_ORANGE, 0.26), 2)
        wall = shells["side"]
        hatch = [
            (0.139, 0.0775),
            (0.139, 0.1495),
            (0.083, 0.1215),
            (0.083, 0.0775),
            (0.139, 0.0775),
        ]
        lines("side", [(at(s), z) for s, z in hatch], (0, 2), seam)
        lines("side", [(at(0.0735), 0.05), (at(0.0735), 0.119)], (0, 2), seam)
        lines("side", [(at(0.0385), 0.052), (at(0.0425), 0.1)], (0, 2), seam)
        lines("side", [(at(0.2435), 0.05), (at(0.2435), 0.2)], (0, 2), seam)
        for s, z in ((0.0665, 0.1), (0.154, 0.118)):
            slot = [
                (at(s + 0.0025), z),
                (at(s), z),
                (at(s), z + 0.012),
                (at(s + 0.0025), z + 0.012),
            ]
            with m.finest():
                _lay(m, wall, _prism(slot, (0, 2)), shade(TGV_ORANGE, 0.45), 4)

    def _cover(self, m: Model) -> None:
        """The flat front of the cover over the coupler, in two halves, SNCF in white on the dark
        ribs across it and the hand rope's hook under them."""
        tip, half = self.half, 0.058
        outline = [(-half, 0.057), (half, 0.057), (half, 0.0913), (0.04, 0.092), (0.0, 0.0925)]
        outline += [(-0.04, 0.092), (-half, 0.0913)]
        face = Face([(tip, v, z) for v, z in outline], TGV_ORANGE, (1.0, 0.0, 0.0), polish=WASHED)
        m.faces.append(face)
        if not keeping_fine():
            return
        with m.fine():
            on = tip + parts.LAYER
            parts.front_plate(m, on, (0.0, 0.0), (0.057, 0.0915), shade(TGV_ORANGE, 0.45))
            parts.front_plate(
                m, on + parts.LAYER, (-0.0545, 0.0545), (0.0605, 0.0855), (66, 68, 71)
            )
        with m.finest():
            for k in range(4):
                z = 0.0632 + 0.0056 * k
                parts.front_plate(
                    m, on + 2 * parts.LAYER, (-0.0525, 0.0525), (z, z + 0.0024), (40, 41, 45)
                )
            _front_letters(m, "SNCF", (0.0, 0.0731), on + 3 * parts.LAYER, TGV_WHITE, 0.0029)
            m.box((tip, tip + 0.006), (-0.002, 0.002), (0.0545, 0.0575), TGV_DARK)

    def _plough(self, m: Model) -> None:
        """The steel plough under the jaw, its lip standing out ahead at its foot."""
        top = (
            (0.026, 0.0, 0.035),
            (0.027, 0.04, 0.035),
            (0.038, 0.068, 0.035),
            (0.196, 0.087, 0.015),
        )
        low = (
            (0.004, 0.0, 0.011),
            (0.009, 0.043, 0.011),
            (0.027, 0.077, 0.011),
            (0.196, 0.087, 0.0105),
        )
        inside = (self.half - 0.2, 0.0, 0.03)
        for side in (1.0, -1.0):
            for k in range(3):
                corners = [
                    (self.half - s, side * v, z)
                    for s, v, z in (low[k], low[k + 1], top[k + 1], top[k])
                ]
                _facet(m, corners, (146, 150, 154), inside)

    def _cab_top(self, m: Model) -> None:
        """The cab's two raked windscreens either side of a pillar and the windows in its sides,
        in grey frames, the orange strip over them and the grey dome of its roof behind it."""

        def to(
            side: float, points: list[tuple[float, float, float]]
        ) -> list[tuple[float, float, float]]:
            return [(self.half - s, side * v, z) for s, v, z in points]

        sill = (
            (0.165, 0.0, 0.1955),
            (0.2, 0.072, 0.1985),
            (0.245, 0.098, 0.2),
            (0.315, 0.098, 0.2),
        )
        head = (
            (0.213, 0.0, 0.2415),
            (0.2395, 0.0625, 0.2412),
            (0.262, 0.0875, 0.24),
            (0.315, 0.0925, 0.24),
        )
        rim = (
            (0.2225, 0.0, 0.2478),
            (0.2495, 0.0605, 0.2475),
            (0.271, 0.0843, 0.2465),
            (0.315, 0.0915, 0.246),
        )
        ridge = (
            (0.262, 0.0, 0.2568),
            (0.28, 0.056, 0.2543),
            (0.298, 0.0745, 0.2518),
            (self.cab, 0.0865, 0.2503),
        )
        back = (
            (self.cab, 0.0, 0.262),
            (self.cab, 0.056, 0.2597),
            (self.cab, 0.0745, 0.2562),
        )
        inside = (self.half - 0.35, 0.0, 0.15)
        for side in (1.0, -1.0):
            for k, panes in ((0, 1), (1, 1), (2, 2)):
                quad = (sill[k], sill[k + 1], head[k + 1], head[k])
                self._glazed(m, to(side, list(quad)), inside, panes, k == 0)
            for k in range(3):
                _facet(m, to(side, [head[k], head[k + 1], rim[k + 1], rim[k]]), TGV_ORANGE, inside)
                _facet(
                    m,
                    to(side, [rim[k], rim[k + 1], ridge[k + 1], ridge[k]]),
                    TGV_ROOF,
                    inside,
                    0,
                    -0.7,
                )
            _facet(m, to(side, [ridge[0], ridge[1], back[1], back[0]]), TGV_ROOF, inside, 0, -0.7)
            _facet(m, to(side, [ridge[1], ridge[2], back[2], back[1]]), TGV_ROOF, inside, 0, -0.7)
            _facet(m, to(side, [ridge[2], ridge[3], back[2]]), TGV_ROOF, inside, 0, -0.7)

    def _glazed(
        self,
        m: Model,
        quad: list[tuple[float, float, float]],
        inside: tuple[float, float, float],
        panes: int,
        wiped: bool,
    ) -> None:
        """A window of the cab over a flat part of it, its corners along its foot and back along
        its head: the frame in strips round each pane, the sky in the glass, and on a windscreen
        its wiper."""
        corners = tuple(quad)
        if not keeping_fine():
            _facet(m, quad, WINDOW, inside, 2)
            return
        normal = _outward(quad, inside)

        def part(a: float, b: float, c: float, d: float, color: RGB, polish: float) -> None:
            feet = [_bilinear(corners, x, c) for x in (a, b)]
            heads = [_bilinear(corners, x, d) for x in (b, a)]
            counted = [point for point in feet for _ in range(12)] + heads
            m.faces.append(Face(counted, color, normal, polish=polish))

        rim, low, high = 0.075 / panes, 0.12, 0.9
        with m.fine():
            part(0.0, 1.0, 0.0, low, TGV_FRAME, WASHED)
            part(0.0, 1.0, high, 1.0, TGV_FRAME, WASHED)
            for k in range(panes):
                a, b = k / panes, (k + 1) / panes
                part(a, a + rim, low, high, TGV_FRAME, WASHED)
                part(b - rim, b, low, high, TGV_FRAME, WASHED)
                part(a + rim, b - rim, low, high, WINDOW, 0.42)
            if wiped:
                blade = ((0.24, 0.1), (0.29, 0.09), (0.6, 0.72), (0.57, 0.74))
                points = [_bilinear(corners, x, y) for x, y in blade]
                raised = [
                    tuple(p + n * SKIN for p, n in zip(q, normal, strict=True)) for q in points
                ]
                m.faces.append(Face(raised, TGV_DARK, normal, polish=WASHED))

    def _raised_roof(self, m: Model) -> None:
        """What stands on a power car's roof from the cab back: a ramp with a hatch in it, the
        louvres of the braking resistors down both sides under a ribbed top, a smooth hood that
        begins in a tongue on it, and behind it the pantograph in a well between low walls."""
        at = self._back_from_tip
        first, last = self.louvred
        end = self.long
        inside = (0.0, 0.0, 0.2)
        foot, crown = (0.0865, 0.2503), (0.0745, 0.2925)
        flat, top = 0.062, 0.3005
        ramp = {
            "front": [
                (0.34, 0.0, 0.262),
                (0.34, 0.052, 0.2605),
                (0.409, flat, top),
                (0.409, 0.0, top),
            ],
            "corner": [
                (0.34, 0.052, 0.2605),
                (0.353, 0.075, 0.2565),
                (first, *crown),
                (0.409, flat, top),
            ],
            "side": [(0.353, 0.075, 0.2565), (first, *foot), (first, *crown)],
        }
        for side in (1.0, -1.0):
            apron = [
                (self.cab, 0.0, 0.262),
                (self.cab, 0.056, 0.2597),
                (0.34, 0.052, 0.2605),
                (0.34, 0.0, 0.262),
            ]
            _facet(m, [(at(s), side * v, z) for s, v, z in apron], TGV_SLAT, inside, 0, -0.7)
            wing = [
                (self.cab, 0.056, 0.2597),
                (self.cab, 0.0865, 0.2503),
                (first, *foot),
                (0.353, 0.075, 0.2565),
                (0.34, 0.052, 0.2605),
            ]
            _facet(m, [(at(s), side * v, z) for s, v, z in wing], TGV_ROOF, inside, 0, -0.7)
            for points in ramp.values():
                _facet(m, [(at(s), side * v, z) for s, v, z in points], TGV_ROOF, inside, 2, -0.7)
            self._resistors(m, side, foot, crown)
            shoulder = [(first, *crown), (0.409, flat, top), (last, flat, top), (last, *crown)]
            corners = [(at(s), side * v, z) for s, v, z in shoulder]
            _facet(m, _knotted(corners, map(at, self._ribs_cut())), TGV_ROOF, inside, 0, -0.7)
            low = 0.278
            wall = [(last, *foot), (end, *foot), (end, 0.0795, low), (last, 0.0795, low)]
            _facet(m, [(at(s), side * v, z) for s, v, z in wall], TGV_FRAME, inside, 0, -0.7)
            hood = [
                (last, 0.077, low),
                (self.well, 0.077, low),
                (self.well, 0.0735, 0.293),
                (last, *crown),
            ]
            _facet(m, [(at(s), side * v, z) for s, v, z in hood], TGV_SMOOTH, inside, 0, -0.7)
            bevel = [
                (last, *crown),
                (self.well, 0.0735, 0.293),
                (self.well, flat, top),
                (last, flat, top),
            ]
            corners = [(at(s), side * v, z) for s, v, z in bevel]
            _facet(m, _knotted(corners, map(at, (0.815, 0.875))), TGV_SMOOTH, inside, 0, -0.7)
            lining = [
                (self.well, -side * 0.078, 0.263),
                (end, -side * 0.078, 0.263),
                (end, -side * 0.0795, low),
                (self.well, -side * 0.0795, low),
            ]
            corners = [(at(s), v, z) for s, v, z in lining]
            m.faces.append(Face(corners, shade(TGV_FRAME, 0.55), (0.0, side, 0.0)))
        self._ribbed_top(m, flat, top)
        self._pantograph_well(m)

    def _resistors(
        self, m: Model, side: float, foot: tuple[float, float], crown: tuple[float, float]
    ) -> None:
        """The louvres down one side of the raised roof: nine dark bays of slats between posts."""
        first, last = self.louvred
        at = self._back_from_tip
        inside = (0.0, 0.0, 0.2)

        def wall(s0: float, s1: float, t0: float, t1: float, color: RGB) -> None:
            corners = []
            for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1)):
                v = foot[0] + (crown[0] - foot[0]) * t
                corners.append((at(s), side * v, foot[1] + (crown[1] - foot[1]) * t))
            m.faces.append(Face(corners, color, _outward(corners, inside)))

        if not keeping_fine():
            wall(first, last, 0.0, 1.0, TGV_DARK)
            return
        bays = 9
        pitch, post = (last - first) / bays, 0.0075
        with m.fine():
            for k in range(bays):
                s = first + pitch * k
                wall(s, s + post, 0.0, 1.0, TGV_SMOOTH)
                wall(s + post, s + pitch, 0.0, 0.1, TGV_FRAME)
                wall(s + post, s + pitch, 0.92, 1.0, TGV_FRAME)
                for j in range(9):
                    low, high = 0.1 + 0.82 * j / 9, 0.1 + 0.82 * (j + 1) / 9
                    wall(s + post, s + pitch, low, high, TGV_SLAT if j % 2 else TGV_DARK)

    def _ribs_cut(self) -> list[float]:
        """Where the ribs of the raised roof are cut, close together along the hood's tongue."""
        last = self.louvred[1]
        return [0.409, 0.46, 0.51, 0.56, 0.61, *(0.65 + (last - 0.65) * k / 7 for k in range(8))]

    def _ribbed_top(self, m: Model, flat: float, top: float) -> None:
        """The top of the raised roof: ribs along it over the louvres as far as the hood's tongue,
        then the hood, smooth, with holes let into it."""
        at = self._back_from_tip
        up = (0.0, 0.0, 1.0)
        last = self.louvred[1]
        strips = 14 if keeping_fine() else 1
        stops = self._ribs_cut()
        for k in range(strips):
            v0, v1 = -flat + 2 * flat * k / strips, -flat + 2 * flat * (k + 1) / strips
            share = abs(v0 + v1) / 2 / flat
            tongue = last - 0.105 * (1.0 - share) ** 0.7 if strips > 1 else last
            ribbed = TGV_ROOF if k % 2 else shade(TGV_ROOF, 0.86)
            for s0, s1 in itertools.pairwise(stops):
                paint = ribbed if (s0 + s1) / 2 < tongue else TGV_SMOOTH
                corners = [(at(s), v, top) for s, v in ((s1, v0), (s0, v0), (s0, v1), (s1, v1))]
                m.faces.append(Face(corners, paint, up, polish=-0.6))
        seam = [(at(last), -flat + 2 * flat * k / strips, top) for k in range(strips + 1)]
        for s0, s1 in itertools.pairwise((last, 0.815, 0.875, self.well)):
            near = seam if s0 == last else [(at(s0), -flat, top), (at(s0), flat, top)]
            corners = [(at(s1), -flat, top), *near, (at(s1), flat, top)]
            m.faces.append(Face(corners, TGV_SMOOTH, up, polish=-0.6))
        low = 0.278
        mouth = [
            (-0.077, low),
            (-0.0735, 0.293),
            (-flat, top),
            (flat, top),
            (0.0735, 0.293),
            (0.077, low),
        ]
        m.faces.append(Face([(at(self.well), v, z) for v, z in mouth], TGV_DARK, (-1.0, 0.0, 0.0)))
        if not keeping_fine():
            return
        with m.fine():
            for s, v, radius in ((0.845, 0.0, 0.011), (0.9, 0.028, 0.0065), (0.9, -0.022, 0.0065)):
                hole = [
                    (
                        at(s) + radius * math.cos(math.tau * k / 14),
                        v + radius * 1.25 * math.sin(math.tau * k / 14),
                        top + parts.LAYER,
                    )
                    for k in range(14)
                ]
                m.faces.append(Face(hole, TGV_DARK, up))
            hatch = [
                (0.3665, -0.027),
                (0.3665, 0.027),
                (0.369, 0.03),
                (0.386, 0.03),
                (0.3885, 0.027),
                (0.3885, -0.027),
                (0.386, -0.03),
                (0.369, -0.03),
            ]
            rise = (top - 0.262) / (0.409 - 0.34)
            size = math.hypot(1.0, rise)
            glass = [(at(s), v, 0.262 + (s - 0.34) * rise + 0.001) for s, v in hatch]
            m.faces.append(Face(glass, (70, 78, 88), (rise / size, 0.0, 1.0 / size), polish=0.3))

    def _pantograph_well(self, m: Model) -> None:
        """The dark floor of the well with the pantograph up, insulators and a busbar in it, and
        the car's flat back end."""
        at = self._back_from_tip
        floor, half, end = 0.263, 0.078, -self.half
        for j in range(4):
            a, b = end + (at(self.well) - end) * j / 4, end + (at(self.well) - end) * (j + 1) / 4
            for k in range(4):
                v0, v1 = -half + 2 * half * k / 4, -half + 2 * half * (k + 1) / 4
                tile = [(a, v0, floor), (b, v0, floor), (b, v1, floor), (a, v1, floor)]
                m.faces.append(Face(tile, (56, 57, 61), (0.0, 0.0, 1.0), polish=-1.0))
        _raised_arm(m, end + 0.092, floor)
        back = [
            (-0.098, self.foot),
            (-0.098, self.sill),
            (-self.lean, self.eave),
            (-0.0865, 0.2503),
            (-0.0795, 0.278),
            (-0.078, floor),
        ]
        outline = [*back, *((-v, z) for v, z in reversed(back))]
        m.faces.append(
            Face([(end, v, z) for v, z in outline], (84, 86, 91), (-1.0, 0.0, 0.0), polish=WASHED)
        )
        if not keeping_fine():
            return
        with m.fine():
            for u, v in (
                (0.02, 0.058),
                (0.02, -0.058),
                (0.165, 0.055),
                (0.165, -0.055),
                (0.185, 0.0),
            ):
                _coil(m, end + u, v, (floor, floor + 0.019), 0.0068, TGV_INSULATOR, 2)
            bar = floor + 0.021
            for v in (0.058, -0.058):
                parts.pipe(
                    m, [(end + 0.02, v, bar), (end + 0.165, v * 0.95, bar)], 0.0016, parts.STEEL, 4
                )
            parts.pipe(
                m,
                [(end + 0.165, 0.055, bar), (end + 0.185, 0.0, bar), (end + 0.165, -0.055, bar)],
                0.0016,
                parts.STEEL,
                4,
            )

    def _ribbed_roof(self, m: Model, span: tuple[float, float]) -> None:
        """A coach's roof, ribbed along it, and the high-voltage line on its posts along one side
        with a loop standing over each end."""
        back, front = span
        arc = [(-0.0865, 0.2503), (-0.0745, 0.2562), (-0.056, 0.2597), (0.0, 0.262)]
        arc += [(-v, z) for v, z in reversed(arc[:-1])]
        ribs = 3 if keeping_fine() else 1
        stops = self._cuts(span, 0.07)
        for (v0, z0), (v1, z1) in itertools.pairwise(arc):
            splits = ribs + (3 if ribs > 1 and abs(v1 - v0) > 0.05 else 0)
            for j in range(splits):
                a, b = j / splits, (j + 1) / splits
                for k, (u0, u1) in enumerate(itertools.pairwise(stops)):
                    if not keeping_fine() and k:
                        break
                    if not keeping_fine():
                        u0, u1 = back, front
                    strip = [
                        (u, v0 + (v1 - v0) * t, z0 + (z1 - z0) * t)
                        for u, t in ((u0, a), (u1, a), (u1, b), (u0, b))
                    ]
                    color = TGV_ROOF if j % 2 else shade(TGV_ROOF, 0.88)
                    m.faces.append(
                        Face(strip, color, _outward(strip, ((u0 + u1) / 2, 0.0, 0.1)), polish=-0.6)
                    )
        if not keeping_fine():
            return
        line, high = -0.034, 0.2705
        with m.fine():
            for u0, u1 in itertools.pairwise(stops):
                parts.pipe(m, [(u0, line, high), (u1, line, high)], 0.0022, TGV_DARK, 4)
                at = (u0 + u1) / 2
                m.box(
                    (at - 0.004, at + 0.004),
                    (line - 0.006, line + 0.006),
                    (0.2595, 0.2685),
                    TGV_INSULATOR,
                )
            for end, out in ((front, 1.0), (back, -1.0)):
                loop = [
                    (
                        end + out * (0.004 - 0.016 * math.cos(angle)),
                        line,
                        high + 0.026 * math.sin(angle),
                    )
                    for angle in (math.pi * k / 6 for k in range(7))
                ]
                parts.pipe(m, loop, 0.0028, TGV_DARK, 5)

    def _coach_flanks(self, m: Model, half: float, kind: str, stops: list[float]) -> None:
        """What is on a coach's sides: the bands, its windows and door, and on its skirts the
        grilles of the air conditioning."""
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                v = side * self.width
                layer = side * parts.LAYER
                self._banded(m, v, stops, half, 0.0)
                if kind == "mail":
                    self._mail_side(m, v, half)
                else:
                    self._saloon_side(m, v, half, kind)
                for end in (-half + 0.012, half - 0.012):
                    parts.plate(m, (end, end), (0.052, 0.199), v + 2 * layer, (52, 48, 48))
        if kind in ("full", "dining"):
            low, high = 0.1335, 0.1775
            seats = [((a + 0.003, b - 0.003), (low, high)) for a, b in self._windows(half)]
            (_diners if kind == "dining" else _passengers)(m, seats, self.width + 0.0012)

    @staticmethod
    def _windows(half: float) -> list[tuple[float, float]]:
        """Where a coach's windows lie along it, from its back end up to its door."""
        back, front = -half + 0.04, half - 0.234
        count = int((front - back + 0.018) // 0.068)
        pitch = (front - back + 0.018) / count
        return [(back + pitch * k, back + pitch * (k + 1) - 0.018) for k in range(count)]

    @staticmethod
    def _door(half: float) -> tuple[float, float]:
        """Where a coach's door is along it."""
        return half - 0.212, half - 0.164

    def _saloon_side(self, m: Model, v: float, half: float, kind: str) -> None:
        """A passenger coach's windows with rounded corners, its door with the class beside its
        small window, and past it the arms of a town on a shield or, on the bar car, BAR."""
        layer = math.copysign(parts.LAYER, v)
        glass = WINDOW if kind == "empty" else INSIDE
        for a, b in self._windows(half):
            _pane(m, v + 2 * layer, (a, b), (0.1305, 0.1805), shade(TGV_BAND, 0.6), 0.004)
            _pane(m, v + 3 * layer, (a + 0.002, b - 0.002), (0.1325, 0.1785), glass, 0.003)
            if kind == "empty":
                _glint(m, v + 4 * layer, a + 0.007, (0.1345, 0.1765), 0.005)
        door = self._door(half)
        self._joints(m, v + 3 * layer, door, (0.066, 0.199))
        _pane(m, v + 3 * layer, (door[0] + 0.026, door[1] - 0.005), (0.128, 0.176), TGV_DARK, 0.005)
        _pane(m, v + 4 * layer, (door[0] + 0.0275, door[1] - 0.0065), (0.13, 0.174), WINDOW, 0.004)
        middle = half - 0.088
        if kind == "dining":
            self._words(m, v + 4 * layer, "BAR", middle, 0.1495, 0.0076)
        else:
            shield = [(-0.011, 0.17), (-0.011, 0.148), (0.0, 0.134), (0.011, 0.148), (0.011, 0.17)]
            _flat(m, v + 2 * layer, [(middle + u, z) for u, z in shield], TGV_WHITE)
            inner = [
                (-0.009, 0.1685),
                (-0.009, 0.149),
                (0.0, 0.1365),
                (0.009, 0.149),
                (0.009, 0.1685),
            ]
            _flat(m, v + 3 * layer, [(middle + u, z) for u, z in inner], (196, 36, 40))
            parts.plate(
                m, (middle - 0.009, middle + 0.009), (0.1595, 0.1685), v + 4 * layer, (44, 74, 160)
            )
            parts.plate(
                m, (middle - 0.0035, middle + 0.0035), (0.144, 0.157), v + 4 * layer, (238, 206, 92)
            )
        mark = "1" if kind == "dining" else "2"
        self._words(m, v + 4 * layer, mark, door[0] + 0.0135, 0.152, 0.0036)

    def _mail_side(self, m: Model, v: float, half: float) -> None:
        """A mail coach's blank side: a wide door on its rails in the middle, POSTES behind it
        and the post's bird on a yellow oval ahead of it."""
        layer = math.copysign(parts.LAYER, v)
        way = math.copysign(1.0, v)
        door = (-0.062, 0.062)
        parts.plate(m, door, (0.0665, 0.1955), v + 2 * layer, shade(TGV_BAND, 1.35))
        for at in (*door, 0.0):
            parts.plate(m, (at, at), (0.0665, 0.1955), v + 3 * layer, TGV_DARK)
        for z in (0.1955, 0.0665):
            parts.plate(
                m,
                (door[0] - 0.02, door[1] + 0.06),
                (z - 0.0012, z + 0.0012),
                v + 3 * layer,
                TGV_SLAT,
            )
        for u in (-0.008, 0.005):
            parts.plate(m, (u, u + 0.003), (0.118, 0.134), v + 3 * layer, parts.BRIGHT)
        self._words(m, v + 2 * layer, "POSTES", way * -0.355, 0.1495, 0.0074)
        middle = way * 0.3
        for size, color, lift in ((1.0, shade(POST_YELLOW, 0.75), 2), (0.92, POST_YELLOW, 3)):
            oval = [
                (
                    middle + 0.043 * size * math.cos(math.tau * k / 20),
                    0.15 + 0.034 * size * math.sin(math.tau * k / 20),
                )
                for k in range(20)
            ]
            _flat(m, v + lift * layer, oval, color)
        bird = (
            [(-0.026, 0.158), (0.004, 0.164), (0.03, 0.158), (0.006, 0.153)],
            [(-0.032, 0.134), (0.0, 0.15), (0.03, 0.156), (0.008, 0.147)],
        )
        for wing in bird:
            _flat(m, v + 4 * layer, [(middle + way * u, z) for u, z in wing], POST_BLUE)

    def _words(
        self, m: Model, v: float, text: str, middle: float, height: float, dot: float
    ) -> None:
        """`text` in white on the side `v` out alone, centred at `middle` along and `height` up."""
        start = len(m.faces)
        _letters(m, text, (middle, height), abs(v), TGV_WHITE, dot)
        side = math.copysign(1.0, v)
        m.faces[start:] = [face for face in m.faces[start:] if face.normal[1] * side > 0]

    def _joint(self, m: Model, half: float) -> None:
        """A coach's ends: a dark frame round each, the bellows reaching half way to the next
        coach, and at its back end a cream spring standing in the gap at either side."""
        edge = [(-0.098, self.sill), (-self.lean, self.eave), (-0.0865, 0.2503), (-0.056, 0.2597)]
        over = [*edge, (0.0, 0.262), *((-v, z) for v, z in reversed(edge))]
        outline = [(-0.098, self.foot), *over, (0.098, self.foot)]
        for end, out in ((half, 1.0), (-half, -1.0)):
            wall = [(end, v, z) for v, z in outline]
            face = Face(wall, (112, 115, 120), (out, 0.0, 0.0), polish=WASHED)
            m.faces.append(_weighed(face, 0.06))
            start = len(m.faces)
            reach = sorted((end, end + out * 0.02))
            m.box((reach[0], reach[1]), (-0.064, 0.064), (0.06, 0.228), (40, 40, 44))
            sides = [_weighed(face, 0.06) for face in m.faces[start + 1 :]]
            m.faces[start + 1 :] = sides
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                u, v = -half - 0.02, side * 0.0825
                for k in range(5):
                    z = 0.056 + 0.0155 * k
                    start = len(m.faces)
                    m.cylinder_up(u, 0.0095, (z, z + 0.0095), shade(TGV_SPRING, 0.5), 8)
                    m.cylinder_up(u, 0.0125, (z + 0.0055, z + 0.0145), TGV_SPRING, 10)
                    m.move(start, 0.0, v)
                start = len(m.faces)
                m.cylinder_up(u, 0.0135, (0.1335, 0.142), TGV_TRUCK, 10)
                m.move(start, 0.0, v)


SMT_WHITE: RGB = (244, 246, 246)
SMT_BLUE: RGB = (24, 114, 160)
SMT_ORANGE: RGB = (250, 112, 46)
SMT_GLAZING: RGB = (50, 58, 92)
SMT_FRAME: RGB = (25, 27, 35)
SMT_WINDOW: RGB = (86, 95, 104)
SMT_BAND: RGB = (58, 60, 68)
SMT_PANE: RGB = (94, 91, 98)
SMT_SKIRT: RGB = (84, 92, 98)
SMT_ROOF: RGB = (225, 229, 232)
SMT_GAP: RGB = (30, 32, 36)
SMT_SEAM: RGB = (188, 193, 197)
SMT_PEACH: RGB = (246, 206, 180)
SMT_AQUA: RGB = (184, 216, 226)

# The nose of the Transrapid: at each station how far behind its tip it is, how high its middle,
# how far out the flat of its top reaches and its side stands, and how high that side is.
SMT_NOSE: tuple[tuple[float, float, float, float, float], ...] = (
    (0.0127, 0.0613, 0.0878, 0.0878, 0.0613),
    (0.0176, 0.0711, 0.0882, 0.0953, 0.0613),
    (0.0269, 0.0875, 0.0885, 0.1022, 0.0628),
    (0.0416, 0.1107, 0.0889, 0.1083, 0.0688),
    (0.0611, 0.1406, 0.0892, 0.1137, 0.0808),
    (0.0831, 0.172, 0.0892, 0.1178, 0.0987),
    (0.1037, 0.1945, 0.0892, 0.1205, 0.1182),
    (0.1271, 0.2124, 0.0872, 0.1226, 0.1391),
    (0.1565, 0.2274, 0.0831, 0.1243, 0.1586),
    (0.1956, 0.2394, 0.0776, 0.1253, 0.1765),
    (0.2592, 0.2479, 0.0711, 0.126, 0.1915),
    (0.268, 0.2483, 0.0708, 0.126, 0.1922),
    (0.3154, 0.2505, 0.0695, 0.126, 0.196),
)
# How far back its screen reaches, and from where on its sides are straight.
SMT_SCREEN = 0.1037
SMT_STRAIGHT = 0.2592
# How softly its roof and the top of its nose are shaded.
SMT_SOFT = 0.8
# The cab's side window: how far behind the tip, and how high there its foot and its top are.
SMT_CAB_WINDOW: tuple[tuple[float, float, float], ...] = (
    (0.0905, 0.0945, 0.0946),
    (0.101, 0.0948, 0.1078),
    (0.1122, 0.0952, 0.1232),
    (0.1236, 0.0955, 0.1347),
    (0.1396, 0.096, 0.1461),
    (0.1565, 0.0965, 0.1573),
    (0.174, 0.0971, 0.1663),
    (0.192, 0.1035, 0.1744),
    (0.216, 0.1127, 0.1808),
    (0.24, 0.1162, 0.1858),
    (0.2592, 0.115, 0.189),
)
# The stripes along its straight sides.
SMT_STRIPES: tuple[tuple[tuple[float, float], RGB], ...] = (
    ((0.0652, 0.0742), SMT_ORANGE),
    ((0.0782, 0.0972), SMT_BLUE),
)
# The stripes sweeping down along the nose: how far behind the tip, and how high there the foot
# and the top of the orange one and those of the blue one are.
SMT_SWEEP: tuple[tuple[float, float, float, float, float], ...] = (
    (0.0, 0.0205, 0.0297, 0.0328, 0.0421),
    (0.05, 0.0187, 0.028, 0.0312, 0.0404),
    (0.101, 0.0172, 0.0265, 0.0298, 0.0384),
    (0.1271, 0.0192, 0.0282, 0.0322, 0.0409),
    (0.149, 0.0234, 0.0326, 0.0375, 0.0492),
    (0.174, 0.0372, 0.0467, 0.0516, 0.0654),
    (0.192, 0.0496, 0.0586, 0.0626, 0.0782),
    (0.216, 0.0588, 0.0678, 0.0718, 0.0898),
    (0.24, 0.0632, 0.0722, 0.0762, 0.0948),
    (0.2592, 0.0652, 0.0742, 0.0782, 0.0972),
)
# The dark line round the train over its lower panels, sinking back from the top of the flap.
SMT_GROOVE: tuple[tuple[float, float], ...] = (
    (0.0, 0.0613),
    (0.0127, 0.0611),
    (0.027, 0.0605),
    (0.05, 0.0572),
    (0.08, 0.0547),
    (0.11, 0.0541),
    (0.2592, 0.0537),
)


@dataclass(frozen=True)
class Transrapid:
    """An end section of the Transrapid 08 of Shanghai's line from Longyang Road to Pudong
    Airport of 2004: white and as high as it is wide, its roof falling in one curve to a flat
    sloping front, nearly all of it a navy screen with two windows in it, and SMT's sign on the
    flap below. A blue and an orange stripe start either side of the flap and sweep up behind it
    under the cab's side window, a dark fin, to run on under the passengers' windows with SMT
    in a gap of them. A door with a tall oval window near each end, a cone of an aerial over the
    cab, and on the roof a pale field of blue and peach with SMT in white. It floats: its dark
    skirts, in panels, hang down round both edges of the guideway."""

    half: float = 0.66

    width = 0.126
    top = 0.2505
    eave = 0.196
    gap = 0.0537
    foot = 0.0105
    flat = 0.0695
    panes = (0.1235, 0.1915)

    @property
    def chimney(self) -> None:
        return None

    def model(self) -> Model:
        m = Model()
        h = self.half
        stops = [-h, -h / 3, h / 5, h - SMT_STRAIGHT]
        self._hull(m, stops, True)
        self._roofing(m, (-h, h - SMT_NOSE[-1][0]), (h - 0.337, h - 0.685, -h + 0.07), stops)
        self._skirts(m, (-h, h - 0.105), True)
        self._snout(m)
        if keeping_fine():
            with m.fine():
                self._stripes(m, stops, (-h, h - SMT_STRAIGHT), -0.064)
                self._band(m, stops, (-h + 0.088, h - 0.3154), "empty")
                for door in ((h - 0.3154, h - 0.2616), (-h + 0.0147, -h + 0.0685)):
                    self._oval_door(m, door)
        self._aerial(m, h - 0.2836, 0.249)
        self._back_end(m, -h, -1.0)
        return self._washed(m)

    def coach(self, half: float, kind: str) -> Model:
        """A section between the two ends: the same body with a door near each end of it, a wide
        loading door and an envelope for mail, or tables laid behind its windows."""
        m = Model()
        stops = [-half, -half / 3, half / 3, half]
        self._hull(m, stops, False)
        self._roofing(m, (-half, half), (half - 0.05, half - 0.05, -half + 0.05), stops)
        self._skirts(m, (-half, half), False)
        if keeping_fine():
            with m.fine():
                self._stripes(m, stops, (-half, half), 0.0)
                self._band(m, stops, (-half + 0.088, half - 0.088), kind)
                for door in ((half - 0.0685, half - 0.0147), (-half + 0.0147, -half + 0.0685)):
                    self._oval_door(m, door)
        for end, out in ((half, 1.0), (-half, -1.0)):
            self._back_end(m, end, out)
        return self._washed(m)

    @staticmethod
    def _washed(m: Model) -> Model:
        """The model with its paint kept clean: it never touches rail or ballast."""
        m.faces = [replace(face, polish=WASHED) if face.polish == 0.0 else face for face in m.faces]
        return m

    def _arch(self, top: float, flat: float, half: float, side: float) -> list[tuple[float, float]]:
        """Half of a cross-section from the middle of its top out over its shoulder to the top of
        its upright side, as (v, z) points."""
        drop = min(0.0045, (top - side) * 0.12)
        points = [(0.0, top), (flat * 0.62, top), (flat, top - drop)]
        for k in range(1, 7):
            angle = math.pi / 2 * k / 6
            points.append(
                (
                    flat + (half - flat) * math.sin(angle) ** 0.89,
                    side + (top - drop - side) * max(0.0, math.cos(angle)) ** 0.89,
                )
            )
        return points

    def _hull(self, m: Model, stops: list[float], nose: bool) -> None:
        """The upright sides: far out in strips of their colours, up close a wall over lower
        panels to each length between `stops`, the foremost of a `nose` running on under the
        falling roof."""
        strips = (
            (self.foot, 0.0652, SMT_WHITE),
            (0.0652, 0.0762, SMT_ORANGE),
            (0.0762, 0.0972, SMT_BLUE),
            (0.0972, 0.1185, SMT_WHITE),
            (0.1185, self.eave, SMT_BAND),
        )
        for side in (1.0, -1.0):
            v, out = side * self.width, (0.0, side, 0.0)
            over = [(self.half - s, high) for s, *_, high in SMT_NOSE if s >= SMT_STRAIGHT]
            with m.coarse():
                straight = self.half - SMT_NOSE[-1][0] if nose else stops[-1]
                for low, high, color in strips:
                    strip = [(stops[0], low), (straight, low), (straight, high), (stops[0], high)]
                    m.faces.append(Face([(u, v, z) for u, z in strip], color, out))
                if nose:
                    front = [(straight, self.foot), (stops[-1], self.foot), *over]
                    m.faces.append(_weighed(Face([(u, v, z) for u, z in front], SMT_WHITE, out)))
            if not keeping_fine():
                continue
            with m.fine():
                for k, (a, b) in enumerate(itertools.pairwise(stops)):
                    top = over if nose and k == len(stops) - 2 else [(b, self.eave)]
                    wall = [(a, self.gap), (b, self.gap), *top, (a, self.eave)]
                    panel = [(a, self.foot), (b, self.foot), (b, self.gap), (a, self.gap)]
                    for part in (wall, panel):
                        m.faces.append(Face([(u, v, z) for u, z in part], SMT_WHITE, out))

    def _roofing(
        self,
        m: Model,
        span: tuple[float, float],
        field: tuple[float, float, float],
        knots: list[float],
    ) -> None:
        """The white roof over the straight part, knotted to the walls under it, and along the
        flat of it the painted field from `field[0]` back to `field[2]`: pale blue as far as
        `field[1]`, with SMT in it in big white letters, and peach behind, fading out at its back
        end."""
        back, front = span
        arch = self._arch(self.top, self.flat, self.width, self.eave)
        wide, high = arch[1]
        up = (0.0, 0.0, 1.0)
        fore, turn, aft = field
        for side in (1.0, -1.0):
            for (v0, z0), (v1, z1) in itertools.pairwise(arch[1:]):
                strip = [(back, v1, z1), (front, v1, z1), (front, v0, z0), (back, v0, z0)]
                corners = _knotted([(u, side * v, z) for u, v, z in strip], knots)
                normal = _outward([corners[0], *corners[-3:]], ((back + front) / 2, 0.0, 0.1))
                m.faces.append(Face(corners, SMT_ROOF, _raised(normal, SMT_SOFT), polish=-0.7))
        lid = [(back, v, high) for v in (wide, 0.0, -wide)]
        lid += [(front, v, high) for v in (-wide, 0.0, wide)]
        m.faces.append(Face(_knotted(lid, knots), SMT_ROOF, up, polish=-0.7))
        if not keeping_fine():
            return
        with m.fine():
            fades = [aft + 0.22 * k / 4 for k in range(5)]
            for a, b in itertools.pairwise(sorted({*fades, turn, fore})):
                color = SMT_AQUA if (a + b) / 2 > turn else SMT_PEACH
                paint = _mix(SMT_ROOF, color, min(1.0, 0.2 + 0.8 * ((a + b) / 2 - aft) / 0.22))
                tile = [(a, -0.0385), (b, -0.0385), (b, 0.0385), (a, 0.0385)]
                corners = [(u, v, high + parts.LAYER) for u, v in tile]
                m.faces.append(Face(corners, paint, up, polish=-0.7))
            if fore - turn < 0.1:
                return
            wide, tall = 0.0138, 0.0108
            for place, letter in enumerate("SMT"):
                for r, row in enumerate(GLYPHS[letter]):
                    for k, mark in enumerate(row):
                        if mark != "X" or (k and row[k - 1] == "X"):
                            continue
                        run = len(row[k:]) - len(row[k:].lstrip("X"))
                        b = turn + 0.249 - (6 * place + k) * wide
                        a, v = b - run * wide, (3.5 - r) * tall * 0.72
                        dots = [(a, v - tall * 0.72), (b, v - tall * 0.72), (b, v), (a, v)]
                        corners = [(u, w, high + 2 * parts.LAYER) for u, w in dots]
                        m.faces.append(Face(corners, (252, 253, 253), up, polish=-0.7))

    def _skirts(self, m: Model, span: tuple[float, float], nose: bool) -> None:
        """The dark skirts over the magnets, hanging round the guideway's edges and curving in
        under them, in panels with darker joints, drawing in with a nose to a bow at its front."""
        back, front = span
        rows = (
            (0.1262, self.foot),
            (0.1288, -0.01),
            (0.1268, -0.036),
            (0.1185, -0.055),
            (0.106, -0.063),
        )
        bow = (0.0, 0.006, 0.02, 0.04, 0.06) if nose else (0.0,) * 5
        straight = self.half - 0.1956 if nose else front
        count = max(1, round((straight - back) / 0.13))
        cuts = [(back + (straight - back) * k / count, 1.0) for k in range(count + 1)]
        if nose:
            places, halves = [s for s, *_ in SMT_NOSE], [half for *_, half, _ in SMT_NOSE]
            for s in (0.1565, 0.1271, self.half - front):
                cuts.append((self.half - s, float(np.interp(s, places, halves)) / self.width))
        joint = shade(SMT_SKIRT, 0.5)
        for side in (1.0, -1.0):
            for row, ((v0, z0), (v1, z1)) in enumerate(itertools.pairwise(rows)):
                for k, ((a, near), (b, far)) in enumerate(itertools.pairwise(cuts)):
                    last = nose and k == len(cuts) - 2
                    b0, b1 = (b - bow[row], b - bow[row + 1]) if last else (b, b)
                    corners = [
                        (a, side * v1 * near, z1),
                        (b1, side * v1 * far, z1),
                        (b0, side * v0 * far, z0),
                        (a, side * v0 * near, z0),
                    ]
                    normal = _outward(corners, ((a + b) / 2, 0.0, -0.02))
                    m.faces.append(Face(corners, SMT_SKIRT, normal, polish=0.06))
                    if 0 < k <= count and keeping_fine():
                        with m.finest():
                            line = [
                                (a - 0.001, side * (v1 * near + 0.0006), z1),
                                (a + 0.001, side * (v1 * near + 0.0006), z1),
                                (a + 0.001, side * (v0 * near + 0.0006), z0),
                                (a - 0.001, side * (v0 * near + 0.0006), z0),
                            ]
                            m.faces.append(Face(line, joint, normal, polish=WASHED))
            if nose:
                share = cuts[-1][1]
                tip = [
                    (front - cut, side * v * share, z)
                    for cut, (v, z) in zip(bow, rows, strict=True)
                ]
                inner = [
                    (front - cut - 0.03, side * 0.104 * share, z)
                    for cut, (_, z) in zip(bow, rows, strict=True)
                ]
                for k in range(4):
                    corners = [tip[k + 1], inner[k + 1], inner[k], tip[k]]
                    normal = _outward(corners, (front - 0.2, side * 0.112, -0.02))
                    m.faces.append(Face(corners, shade(SMT_SKIRT, 0.8), normal, polish=WASHED))

    def _snout(self, m: Model) -> None:
        """The nose: its top falling from the roof, dark where the screen is, its sides drawing in
        to the flap, and everything on them."""

        def at(side: float, s: float, v: float, z: float) -> tuple[float, float, float]:
            return (self.half - s, side * v, z)

        def between(rows: Iterable[tuple[float, ...]], s: float) -> list[float]:
            places, *columns = zip(*rows, strict=True)
            return [float(np.interp(s, places, column)) for column in columns]

        # Up close the flanks are cut wherever what is painted on them is, and closely where the
        # stripes cross the line, so that paint comes after its part whichever way they face.
        marks = {s for s, *_ in SMT_NOSE}
        if keeping_fine():
            marks |= {s for s, *_ in (*SMT_SWEEP, *SMT_CAB_WINDOW)}
            marks |= {round(0.158 + 0.006 * k, 4) for k in range(8)}
        cuts = sorted(s for s in marks if SMT_NOSE[0][0] <= s <= SMT_STRAIGHT)
        inside = (self.half - 0.3, 0.0, 0.08)
        flanks: dict[float, list[Facet]] = {1.0: [], -1.0: []}
        joints: list[tuple[Facet, bool]] = []
        for side in (1.0, -1.0):
            for near, far in itertools.pairwise(SMT_NOSE):
                (s0, *one), (s1, *two) = near, far
                low, high = self._arch(*one), self._arch(*two)
                for k in range(len(low) - 1):
                    if k < 2 and s1 <= SMT_SCREEN:
                        continue
                    ends = [
                        at(side, s0, *low[k]),
                        at(side, s0, *low[k + 1]),
                        at(side, s1, *high[k + 1]),
                        at(side, s1, *high[k]),
                    ]
                    if s1 > SMT_STRAIGHT:
                        patch = _facet(m, ends, SMT_ROOF, inside, 0, -0.7, SMT_SOFT)
                        if s0 == SMT_STRAIGHT or k == 4:
                            joints.append((patch, s0 == SMT_STRAIGHT))
                    else:
                        _facet(m, ends, SMT_ROOF, inside, 2, -0.7, SMT_SOFT)
            for s0, s1 in itertools.pairwise(cuts):
                (*_, v0, head0), (*_, v1, head1) = (between(SMT_NOSE, s) for s in (s0, s1))
                (line0,), (line1,) = (between(SMT_GROOVE, s) for s in (s0, s1))
                for z in ((line0, line1, head1, head0), (self.foot, self.foot, line1, line0)):
                    places = ((s0, v0), (s1, v1), (s1, v1), (s0, v0))
                    corners = [at(side, s, v, up) for (s, v), up in zip(places, z, strict=True)]
                    # Counted from its foot a flank is shaded as if it lay lower than it does.
                    flanks[side].append(_facet(m, corners, (255, 255, 255), inside, 2))
            edge = [
                at(side, 0.0, 0.0858, self.foot),
                at(side, 0.0127, 0.0878, self.foot),
                at(side, 0.0127, 0.0878, 0.0611),
            ]
            flanks[side].append(_facet(m, edge, (255, 255, 255), inside, 2))
        flap = [
            at(1.0, 0.0, 0.0858, self.foot),
            at(-1.0, 0.0, 0.0858, self.foot),
            at(-1.0, 0.0127, 0.0878, 0.0613),
            at(1.0, 0.0127, 0.0878, 0.0613),
        ]
        front = [_facet(m, flap, (255, 255, 255), inside, 2)]
        for side in (1.0, -1.0):
            for (s0, *one), (s1, *two) in itertools.pairwise(SMT_SWEEP):
                for k, color in ((0, SMT_ORANGE), (2, SMT_BLUE)):
                    stripe = [(s0, one[k]), (s1, two[k]), (s1, two[k + 1]), (s0, one[k + 1])]
                    outline = [(self.half - s, z) for s, z in stripe]
                    _lay(m, flanks[side], _prism(outline, (0, 2)), color, 1, over=True)
            for (s0, *one), (s1, *two) in itertools.pairwise(SMT_CAB_WINDOW):
                pane = [(s0, one[0]), (s1, two[0]), (s1, two[1]), (s0, one[1])]
                outline = [(self.half - s, z) for s, z in pane]
                _lay(m, flanks[side], _prism(outline, (0, 2)), SMT_FRAME, 1)
        self._runner(m)
        self._screen(m)
        if keeping_fine():
            with m.fine():
                self._seams(m, front, flanks, joints)
                self._sign(m, front)

    def _seams(
        self,
        m: Model,
        front: list[Facet],
        flanks: dict[float, list[Facet]],
        joints: list[tuple[Facet, bool]],
    ) -> None:
        """The joints of the nose: the dark line over its lower panels and the top of its flap,
        those either side of the flap and behind its corners, and along the middle of the given
        parts of its roof the fine one across it where it joins the body and the slot over each
        door."""
        h = self.half
        line = [(h - s, z - 0.0016) for s, z in SMT_GROOVE]
        for side in (1.0, -1.0):
            for planes in _streak(line, 0.0032, (0, 2)):
                _lay(m, flanks[side], planes, SMT_GAP, 3)
            with m.finest():
                for cut in (
                    ((0.1076, self.foot), (0.1076, 0.0525)),
                    ((0.0006, self.foot), (0.0131, 0.059)),
                ):
                    points = [(h - s, z) for s, z in cut]
                    for planes in _streak(points, 0.0014, (0, 2)):
                        _lay(m, flanks[side], planes, SMT_GAP, 3)
                for planes in _streak(
                    [(side * 0.0855, 0.0105), (side * 0.0872, 0.059)], 0.0014, (1, 2)
                ):
                    _lay(m, front, planes, SMT_GAP, 2)

        with m.finest():
            for ((a, b, c, d), normal), across in joints:
                rails = ((a, d), (b, c)) if across else ((a, b), (d, c))
                one, two, three, four = (
                    _moved(_part_way(*rail, share), normal, SKIN)
                    for rail in rails
                    for share in (0.42, 0.58)
                )
                color = SMT_SEAM if across else (62, 66, 72)
                m.faces.append(Face([one, two, four, three], color, normal, polish=-1.0))
        rim = [(v, 0.0597) for v in (-0.0878, 0.0878)]
        for planes in _streak(rim, 0.0032, (1, 2)):
            _lay(m, front, planes, SMT_GAP, 3)

    def _runner(self, m: Model) -> None:
        """The dark under the nose, where it floats over the guideway."""
        for side in (1.0, -1.0):
            for a, b in ((0.02, 0.08), (0.08, 0.14)):
                corners = [
                    (self.half - b, side * 0.098, 0.0),
                    (self.half - a, side * 0.085, 0.0),
                    (self.half - a, side * 0.085, 0.012),
                    (self.half - b, side * 0.098, 0.012),
                ]
                normal = _outward(corners, (self.half - 0.1, 0.0, 0.006))
                m.faces.append(Face(corners, SMT_GAP, normal))

    def _screen(self, m: Model) -> None:
        """The navy screen over the front in tiles that meet edge to edge, with two windows in it
        either side of a broad pillar in near black frames, and the lamps low behind them."""
        inside = (self.half - 0.3, 0.0, 0.08)
        stations = [station for station in SMT_NOSE if station[0] <= SMT_SCREEN + 1e-9]
        places, tops, flats = ([station[k] for station in stations] for k in range(3))
        drops = [min(0.0045, (station[1] - station[4]) * 0.12) for station in stations]
        near, far = (0.0305, 0.034), (0.088, 0.0912)
        stops = sorted({*places, *near, *far})
        across = (0.0, 0.195, 0.26, 0.62, 0.785, 0.848, 1.0)

        def at(side: float, s: float, share: float) -> tuple[float, float, float]:
            wide, high, drop = (float(np.interp(s, places, row)) for row in (flats, tops, drops))
            sunk = max(0.0, (share - 0.62) / 0.38) * drop
            return (self.half - s, side * share * wide, high - sunk)

        panes: dict[float, list[Facet]] = {1.0: [], -1.0: []}
        for side in (1.0, -1.0):
            for s0, s1 in itertools.pairwise(stops):
                for a, b in itertools.pairwise(across):
                    s, share = (s0 + s1) / 2, (a + b) / 2
                    color, polish = SMT_GLAZING, WASHED
                    if near[0] < s < far[1] and across[1] < share < across[5]:
                        color = SMT_FRAME
                    glass = near[1] < s < far[0] and across[2] < share < across[4]
                    if glass:
                        color, polish = SMT_WINDOW, 0.08
                    corners = [at(side, s0, a), at(side, s0, b), at(side, s1, b), at(side, s1, a)]
                    patch = _facet(m, corners, color, inside, 2, polish)
                    if glass:
                        panes[side].append(patch)
        if not keeping_fine():
            return
        with m.fine():
            for side in (1.0, -1.0):
                desk = [(self.half - s, side * v) for s, v in ((0.034, 0.023), (0.034, 0.07))]
                desk += [(self.half - s, side * v) for s, v in ((0.0475, 0.07), (0.051, 0.023))]
                _lay(m, panes[side], _prism(desk, (0, 1)), (62, 67, 76), 1, WASHED, True)
                with m.finest():
                    for v, radius, color in ((0.0575, 0.0078, LENS), (0.037, 0.005, (196, 44, 38))):
                        for size, tint, layer in (
                            (radius, (48, 52, 60), 2),
                            (radius * 0.76, color, 4),
                        ):
                            disc = [
                                (
                                    self.half - 0.0425 - size * 0.72 * math.cos(math.tau * k / 12),
                                    side * v + size * math.sin(math.tau * k / 12),
                                )
                                for k in range(12)
                            ]
                            _lay(
                                m,
                                panes[side],
                                _prism(disc, (0, 1)),
                                tint,
                                layer,
                                WASHED,
                                layer == 2,
                            )

    def _sign(self, m: Model, front: list[Facet]) -> None:
        """SMT's sign on the flap, on its left as the train faces: two swept strokes over the
        letters."""
        for points in self._strokes(0.06, 0.0195):
            outline = [(-0.011 - a, 0.0425 + b) for a, b in points]
            _lay(m, front, _prism(outline, (1, 2)), SMT_BLUE, 1)
        dot = 0.0019
        for place, letter in enumerate("SMT"):
            for r, row in enumerate(GLYPHS[letter]):
                z1 = 0.0302 - dot * r
                for k, mark in enumerate(row):
                    if mark != "X" or (k and row[k - 1] == "X"):
                        continue
                    run = len(row[k:]) - len(row[k:].lstrip("X"))
                    a = 0.0087 + (6 * place + k) * dot
                    b = a + run * dot
                    with m.finest():
                        box = [(-a, z1 - dot), (-b, z1 - dot), (-b, z1), (-a, z1)]
                        _lay(m, front, _prism(box, (1, 2)), SMT_BLUE, 1)

    @staticmethod
    def _strokes(wide: float, tall: float) -> list[list[tuple[float, float]]]:
        """The two strokes of SMT's sign in convex pieces, `wide` by `tall`, read left to right
        from their middle: a long one curling round from a point and a short one over it, both cut
        off upright at their right end."""
        pieces = (
            ((0.27, 0.67), (0.57, 0.927), (0.617, 0.815)),
            ((0.57, 0.927), (1.0, 1.0), (1.0, 0.82), (0.617, 0.815)),
            ((0.617, 0.685), (1.0, 0.71), (1.0, 0.37), (0.617, 0.435)),
            ((0.3, 0.58), (0.617, 0.685), (0.617, 0.435), (0.3, 0.4)),
            ((0.077, 0.435), (0.3, 0.58), (0.3, 0.4), (0.12, 0.3)),
            ((0.0, 0.26), (0.077, 0.435), (0.12, 0.3), (0.113, 0.2)),
            ((0.0, 0.26), (0.113, 0.2), (0.077, 0.097)),
            ((0.077, 0.097), (0.113, 0.2), (0.257, 0.0)),
        )
        return [[((x - 0.5) * wide, (y - 0.5) * tall) for x, y in piece] for piece in pieces]

    def _oval_door(self, m: Model, u: tuple[float, float]) -> None:
        """A plug door on both sides over `u`, the stripes running on across it, its tall window
        an oval in a light ring."""
        (a, b), middle = u, sum(u) / 2
        for side in (1.0, -1.0):
            with m.finest():
                for at in (a, b):
                    parts.plate(
                        m,
                        (at, at),
                        (self.gap, 0.1905),
                        side * (self.width + 5 * parts.LAYER),
                        (116, 120, 124),
                    )
            for size, color, layer in ((1.0, (176, 181, 185), 4), (0.78, (32, 35, 43), 5)):
                oval = [
                    (
                        middle + 0.0148 * size * math.cos(math.tau * k / 18),
                        0.1505 + (0.0415 - 0.0045 * (size < 1)) * math.sin(math.tau * k / 18),
                    )
                    for k in range(18)
                ]
                _flat(m, side * (self.width + layer * parts.LAYER), oval, color)

    def _stripes(
        self, m: Model, stops: list[float], span: tuple[float, float], middle: float
    ) -> None:
        """The stripes along the sides over `span`, with SMT in a gap of them at `middle`, where
        they fade out on its left and start again on its right, the dark line over the lower
        panels and the grilles in them."""
        first, last = span
        for side in (1.0, -1.0):
            v, layer = side * (self.width + parts.LAYER), side * parts.LAYER
            left, right = middle - side * 0.05, middle + side * 0.05
            behind, ahead = span if side > 0 else (last, first)
            for z, color in SMT_STRIPES:
                lengths = [(right, ahead, 1.0), (behind, left - side * 0.04, 1.0)]
                lengths += [
                    (left - side * 0.01 * (4 - k), left - side * 0.01 * (3 - k), 0.8 - 0.2 * k)
                    for k in range(4)
                ]
                for a, b, share in lengths:
                    paint = _mix(SMT_WHITE, color, share)
                    self._hull_strip(m, stops, (min(a, b), max(a, b)), z, v, paint)
            for z in ((self.gap - 0.0032, self.gap), (self.foot, self.foot + 0.003)):
                self._hull_strip(m, stops, span, z, v + layer, SMT_GAP)
            with m.finest():
                start = len(m.faces)
                _letters(m, "SMT", (middle, 0.0835), abs(v + layer), SMT_BLUE, 0.0052)
                m.faces[start:] = [f for f in m.faces[start:] if f.normal[1] * side > 0]
            for at in (first + (last - first) * 0.24, first + (last - first) * 0.8):
                parts.plate(
                    m, (at - 0.012, at + 0.012), (0.0215, 0.0375), v + layer, (168, 172, 175)
                )
                with m.finest():
                    for k in range(3):
                        z = 0.0235 + 0.0047 * k
                        slit = (z, z + 0.0022)
                        parts.plate(
                            m, (at - 0.0105, at + 0.0105), slit, v + 2 * layer, (112, 117, 122)
                        )

    @staticmethod
    def _hull_strip(
        m: Model,
        stops: list[float],
        u: tuple[float, float],
        z: tuple[float, float],
        v: float,
        color: RGB,
    ) -> None:
        """A patch on the side `v` out, cut where the wall under it is."""
        low, high = u
        cuts = [low, *(at for at in stops if low < at < high), high]
        for a, b in itertools.pairwise(cuts):
            parts.plate(m, (a, b), z, v, color)

    def _band(self, m: Model, stops: list[float], span: tuple[float, float], kind: str) -> None:
        """The dark band over `span` along the sides with the windows in it, three and three
        either side of a blind one with a slot; or a mail section's loading door, and an envelope
        on either side of it."""
        back, front = span
        low, high = self.panes
        tall = (0.1185, 0.1945)
        middle = (front + back) / 2
        pitch = (front - back) / 7
        seats = []
        for side in (1.0, -1.0):
            v = side * self.width
            layer = side * parts.LAYER
            self._hull_strip(m, stops, span, tall, v + layer, SMT_BAND)
            if kind == "mail":
                door = (middle - 0.08, middle + 0.08)
                parts.plate(m, door, (0.0545, 0.1945), v + 3 * layer, shade(SMT_WHITE, 0.93))
                for at in (*door, middle):
                    parts.plate(
                        m, (at - 0.0012, at + 0.0012), (0.0545, 0.1945), v + 4 * layer, SMT_GAP
                    )
                for at in (middle - 0.011, middle + 0.008):
                    parts.plate(m, (at, at + 0.003), (0.11, 0.128), v + 4 * layer, SMT_GAP)
                for letter in (middle - 0.26, middle + 0.26):
                    parts.plate(
                        m,
                        (letter - 0.034, letter + 0.034),
                        (0.133, 0.182),
                        v + 2 * layer,
                        SMT_WHITE,
                    )
                    for edge in (letter - 0.034, letter + 0.034):
                        parts.bar(
                            m, (edge, 0.1805), (letter, 0.1525), 0.0028, v + 3 * layer, SMT_BLUE
                        )
                continue
            for k in range(7):
                a, b = back + pitch * (k + 0.1), back + pitch * (k + 0.9)
                if k == 3:
                    at = (a + b) / 2
                    parts.plate(m, (a, b), (low, high), v + 2 * layer, shade(SMT_BAND, 1.15))
                    slot = (low + 0.012, high - 0.012)
                    parts.plate(m, (at - 0.004, at + 0.004), slot, v + 3 * layer, SMT_GAP)
                    continue
                glass = SMT_PANE if kind == "empty" else INSIDE
                for c, d in itertools.pairwise(sorted({a, b, *(at for at in stops if a < at < b)})):
                    parts.plate(m, (c, d), (low, high), v + 2 * layer, glass)
                if kind == "empty":
                    wide = (b - a) * 0.13
                    _glint(m, v + 3 * layer, a + (b - a) * 0.12, (low + 0.002, high - 0.002), wide)
                elif side > 0:
                    half = (a + b) / 2
                    seats += [((a + 0.002, half), (low, high)), ((half, b - 0.002), (low, high))]
        if seats:
            (_diners if kind == "dining" else _passengers)(m, seats, self.width + 0.0006)

    def _aerial(self, m: Model, u: float, base: float) -> None:
        """The blunt cone of the radio aerial on the roof over the cab."""
        rings = (
            (0.0265, 0.0),
            (0.0245, 0.003),
            (0.0205, 0.012),
            (0.0167, 0.022),
            (0.0128, 0.032),
            (0.0088, 0.0395),
            (0.0045, 0.043),
        )
        sides = 24 if keeping_fine() else 8
        low = base - 0.001
        for (r0, z0), (r1, z1) in itertools.pairwise(rings):
            for k in range(sides):
                a, b = math.tau * k / sides, math.tau * (k + 1) / sides
                corners = [
                    (u + r * math.cos(angle), 0.86 * r * math.sin(angle), low + z)
                    for r, z, angle in ((r0, z0, a), (r0, z0, b), (r1, z1, b), (r1, z1, a))
                ]
                normal = _raised(_outward(corners, (u, 0.0, low + z0 - 0.02)), 2 * SMT_SOFT)
                m.faces.append(Face(corners, SMT_ROOF, normal, polish=-0.9))
        cap = [
            (
                u + 0.0045 * math.cos(math.tau * k / sides),
                0.0039 * math.sin(math.tau * k / sides),
                low + 0.043,
            )
            for k in range(sides)
        ]
        m.faces.append(Face(cap, SMT_ROOF, (0.0, 0.0, 1.0), polish=-0.9))

    def _back_end(self, m: Model, end: float, out: float) -> None:
        """The flat end of a section where the next one joins it: white like the sides round a
        dark gangway reaching half way over the gap, over the dark magnets."""
        arch = self._arch(self.top, self.flat, self.width, self.eave)
        over = [(-v, z) for v, z in reversed(arch)] + arch[1:]
        wall = [*[(-self.width, self.foot)] * 9, *over, *[(self.width, self.foot)] * 9]
        m.faces.append(Face([(end, v, z) for v, z in wall], (196, 200, 202), (out, 0.0, 0.0)))
        under = [(-0.118, -0.055), (0.118, -0.055), (0.126, self.foot), (-0.126, self.foot)]
        m.faces.append(
            Face([(end, v, z) for v, z in under], shade(SMT_SKIRT, 0.8), (out, 0.0, 0.0))
        )
        reach = sorted((end, end + out * 0.02))
        m.box((reach[0], reach[1]), (-0.056, 0.056), (0.03, 0.2), (58, 61, 67))


# A shell in parts, each in its colour and polish. It is painted by parting it (_dye), so that no
# part of it lies over another.
type Dyed = list[tuple[Facet, RGB, float]]

# Paint that catches little light, so that a roof or a nose keeps its shape in the sun.
LOW_GLOSS = -0.75


def _eased(places: Sequence[float], heights: Sequence[float], at: Iterable[float]) -> list[float]:
    """The heights `at` some places of a smooth curve through the given ones, which rises and
    falls only where they do."""
    x, y, q = (np.asarray(list(row), dtype=np.float64) for row in (places, heights, at))
    step = np.diff(x)
    rise = np.diff(y) / step
    slope = np.concatenate([rise[:1], np.zeros(len(x) - 2), rise[-1:]])
    for k in range(1, len(x) - 1):
        if rise[k - 1] * rise[k] > 0:
            one, two = 2 * step[k] + step[k - 1], step[k] + 2 * step[k - 1]
            slope[k] = (one + two) / (one / rise[k - 1] + two / rise[k])
    k = np.clip(np.searchsorted(x, q, side="right") - 1, 0, len(step) - 1)
    t = (q - x[k]) / step[k]
    found = (
        (1 + 2 * t) * (1 - t) ** 2 * y[k]
        + t * (1 - t) ** 2 * step[k] * slope[k]
        + t**2 * (3 - 2 * t) * y[k + 1]
        + t**2 * (t - 1) * step[k] * slope[k + 1]
    )
    return found.tolist()


def _dye(shell: Dyed, planes: Planes, color: RGB, polish: float = WASHED) -> Dyed:
    """The shell with what of it lies within a prism painted, every part the prism's sides run
    through parted along them."""
    counts = [len(corners) for (corners, _), _, _ in shell]
    flat = np.array([corner for (corners, _), _, _ in shell for corner in corners])
    sides = np.array(planes)
    heights = (flat[:, None] * sides[None, :, :3]).sum(axis=2) - sides[:, 3]
    starts = np.cumsum([0, *counts[:-1]])
    reached = (np.maximum.reduceat(heights, starts, axis=0) > -1e-9).all(axis=1).tolist()
    found: Dyed = []
    for ((corners, normal), paint, shine), near in zip(shell, reached, strict=True):
        inside = _cut_to(corners, planes) if near else []
        if not inside:
            found.append(((corners, normal), paint, shine))
            continue
        rest = corners
        for a, b, c, d in planes:
            spare = _cut_to(rest, [(-a, -b, -c, -d)])
            if spare:
                found.append(((spare, normal), paint, shine))
            rest = _cut_to(rest, [(a, b, c, d)])
        found.append(((inside, normal), color, polish))
    return found


def _bore(
    middle: tuple[float, float, float],
    way: tuple[float, float, float],
    radius: float,
    sides: int = 12,
) -> Planes:
    """The sides of a round prism along a `way` through `middle`, stopping a little behind it."""
    size = math.hypot(*way)
    ahead = (way[0] / size, way[1] / size, way[2] / size)
    up = (0.0, 0.0, 1.0) if abs(ahead[2]) < 0.9 else (1.0, 0.0, 0.0)
    one = np.cross(ahead, up)
    one = one / np.linalg.norm(one)
    two = np.cross(ahead, one)
    planes: Planes = []
    for k in range(sides):
        angle = math.tau * k / sides
        side = -(one * math.cos(angle) + two * math.sin(angle))
        planes.append((*(float(c) for c in side), float(side @ np.array(middle)) - radius))
    planes.append((*ahead, sum(a * p for a, p in zip(ahead, middle, strict=True)) - 0.03))
    return planes


def _sewn(shell: Dyed, bare: Dyed) -> Dyed:
    """A painted shell with a corner more in every part's edge where a part beside it, cut
    otherwise than it was `bare`, ends, so that they meet without a gap of a pixel."""
    known = {corner for (corners, _), _, _ in bare for corner in corners}
    made = {corner for (corners, _), _, _ in shell for corner in corners} - known
    if not made:
        return shell
    points = np.array(sorted(made))
    boxes = np.array(
        [
            [(min(axis), max(axis)) for axis in zip(*corners, strict=True)]
            for (corners, _), _, _ in shell
        ]
    )
    near = (points[None] > boxes[:, None, :, 0] - 1e-6) & (
        points[None] < boxes[:, None, :, 1] + 1e-6
    )
    found: Dyed = []
    for ((corners, normal), color, polish), beside in zip(shell, near.all(axis=2), strict=True):
        close = [p for p in map(tuple, points[beside].tolist()) if p not in corners]
        if not close:
            found.append(((corners, normal), color, polish))
            continue
        sewn = []
        for p, q in itertools.pairwise([*corners, corners[0]]):
            way = [b - a for a, b in zip(p, q, strict=True)]
            long = max(sum(w * w for w in way), 1e-18)
            passed = []
            for c in close:
                away = [b - a for a, b in zip(p, c, strict=True)]
                share = sum(a * w for a, w in zip(away, way, strict=True)) / long
                off = sum((a - share * w) ** 2 for a, w in zip(away, way, strict=True))
                if off < 1e-12 and 1e-6 < share < 1 - 1e-6:
                    passed.append((share, c))
            sewn += [p, *(c for _, c in sorted(passed))]
        found.append(((sewn, normal), color, polish))
    return found


def _put(m: Model, shell: Dyed) -> None:
    """Puts a painted shell on a model."""
    for (corners, normal), color, polish in shell:
        m.faces.append(Face(corners, color, normal, polish=polish))


@dataclass(frozen=True)
class Shinkansen:
    """What the Shinkansen drawn after photos share: a broad body, its sides upright from the
    top of its skirts, the `sill`, up to its `eave` and its roof rounded over from there along
    its `crown`, in strips each of its colour (`tiles`); a nose lofted through cross-sections and
    painted by parting it; two bogies showing below the skirts; and coaches of the same body
    closed at both ends round a gangway. Each kind gives its own crown and tiles, its `paint`
    and its `skirts`' and where its windows (`panes`) and its `bogies` are."""

    half: float

    width = 0.112
    foot = 0.045
    sill = 0.0928
    eave = 0.2175
    tuck = 0.106
    # Where a mail car's walls are parted, clear of its door and of its envelopes.
    mail_stops = 0.2

    @property
    def chimney(self) -> None:
        return None

    def _trucks(self, m: Model, places: Iterable[float], span: tuple[float, float]) -> None:
        """Bogies at `places`, their solid wheels and frames showing below the skirts, and the
        dark underframe over `span`."""
        back, front = span
        count = math.ceil((front - back) / 0.1)
        cuts = [back + (front - back) * k / count for k in range(count + 1)]
        for a, b in itertools.pairwise(cuts):
            m.box((a, b), (-0.08, 0.08), (0.03, 0.06), FRAME)
        for c in places:
            wheels = [c - 0.05, c + 0.05]
            m.wheels(wheels, 0.033, FRAME, 0.07)
            for u in wheels:
                parts.disc_wheel(m, u, 0.033, 0.07, (92, 94, 98))
            if self.foot > 0.03:
                parts.bogie_frame(m, c, 0.085, 0.026, 0.078, (70, 72, 78))

    def _skirting(
        self, m: Model, span: tuple[float, float], ahead: Iterable[tuple[float, float]] = ()
    ) -> None:
        """The skirts over `span`, drawing in to their foot, in panels, and on under a nose by
        the points `ahead` of their top edge, each how far along and how far out."""
        back, front = span
        count = max(1, round((front - back) / 0.1))
        cuts = [back + (front - back) * k / count for k in range(count + 1)]
        line = [(at, self.width) for at in cuts] + list(ahead)
        tuck = self.width - self.tuck
        for side in (1.0, -1.0):
            shell = []
            for (a, near), (b, far) in itertools.pairwise(line):
                # Counted from their top, the skirts are painted after the wheels behind them.
                corners = [
                    (b, side * far, self.sill),
                    (a, side * near, self.sill),
                    (a, side * (near - tuck), self.foot),
                    (b, side * (far - tuck), self.foot),
                ]
                shell.append(_facet(m, corners, self.skirts, (0.0, 0.0, 0.07), 2))
            if keeping_fine():
                with m.finest():
                    for at in cuts[1:-1]:
                        for planes in _streak([(at, 0.0), (at, self.sill)], 0.0014, (0, 2)):
                            _lay(m, shell, planes, shade(self.skirts, 0.7), over=True)

    @staticmethod
    def _wall_stops(span: tuple[float, float], panes: list[tuple[float, float]]) -> list[float]:
        """Where the walls over `span` are parted, in about three lengths, between the `panes`."""
        back, front = span
        gaps = [
            (a[1] + b[0]) / 2 for a, b in itertools.pairwise(sorted(panes)) if b[0] - a[1] > 0.001
        ]
        stops = [back, front]
        for share in (1 / 3, 2 / 3):
            if gaps:
                stops.append(min(gaps, key=lambda u: abs(u - back - (front - back) * share)))
        return sorted(set(stops))

    def _walls(
        self,
        m: Model,
        stops: list[float],
        strips: Iterable[tuple[float, float, RGB]],
        color: RGB,
        knots: list[float],
    ) -> None:
        """The upright sides: far out in `strips` of their colours, up close one wall to each
        length between the `stops`, knotted to the roof over it."""
        for side in (1.0, -1.0):
            v, out = side * self.width, (0.0, side, 0.0)
            with m.coarse():
                for low, high, paint in strips:
                    strip = [(stops[0], low), (stops[-1], low), (stops[-1], high), (stops[0], high)]
                    m.faces.append(Face([(u, v, z) for u, z in strip], paint, out))
            if not keeping_fine():
                continue
            with m.fine():
                for a, b in itertools.pairwise(stops):
                    wall = [(a, self.sill), (b, self.sill), (b, self.eave), (a, self.eave)]
                    corners = _knotted([(u, v, z) for u, z in wall], knots)
                    m.faces.append(Face(corners, color, out, polish=WASHED))

    def _strip(
        self,
        m: Model,
        stops: list[float],
        u: tuple[float, float],
        z: tuple[float, float],
        color: RGB,
        layer: int = 1,
    ) -> None:
        """Paint on both sides, cut where the walls under it are."""
        low, high = u
        cuts = [low, *(at for at in stops if low < at < high), high]
        for a, b in itertools.pairwise(cuts):
            for side in (1.0, -1.0):
                parts.plate(m, (a, b), z, side * (self.width + layer * parts.LAYER), color)

    def _on_sides(
        self, m: Model, points: Iterable[tuple[float, float]], color: RGB, layer: int = 1
    ) -> None:
        """A convex patch on both sides through `points`, each how far along and how high."""
        outline = list(points)
        for side in (1.0, -1.0):
            _flat(m, side * (self.width + layer * parts.LAYER), outline, color)

    def _crowned(
        self,
        m: Model,
        span: tuple[float, float],
        knots: list[float],
        soft: float = 0.35,
        panels: dict[int, tuple[float, float, RGB]] | None = None,
        parted_at: tuple[float, ...] = (),
    ) -> list[float]:
        """The roof over `span`, a strip of its `tiles` colours to each length of its `crown`
        from the middle out, knotted to the walls under it and parted at `parted_at`, so that
        what stands on a part is painted after it; `panels` set into a strip, each how far apart
        they are, how long and their colour, are parts of it. Returns its knots."""
        back, front = span
        inside = ((back + front) / 2, 0.0, 0.12)
        parted: dict[int, list[float]] = {}
        for k, (apart, long, _) in (panels or {}).items() if keeping_fine() else ():
            count = int((front - back) // apart)
            first = back + (front - back - count * apart + apart - long) / 2
            places = [first + apart * n for n in range(count)]
            parted[k] = [back, *(u for at in places for u in (at, at + long)), front]
        knots = [*knots, *parted_at, *(u for edges in parted.values() for u in edges)]
        whole = [back, *parted_at, front]
        for k, ((v0, z0), (v1, z1)) in enumerate(itertools.pairwise(self.crown)):
            for side in (1.0, -1.0):
                for n, (a, b) in enumerate(itertools.pairwise(parted.get(k, whole))):
                    paint = panels[k][2] if panels and k in panels and n % 2 else self.tiles[k]
                    strip = [(a, v1, z1), (b, v1, z1), (b, v0, z0), (a, v0, z0)]
                    corners = _knotted([(u, side * v, z) for u, v, z in strip], knots)
                    normal = _outward([(u, side * v, z) for u, v, z in strip], inside)
                    if normal[2] > 0.6:
                        normal = _raised(normal, soft)
                    m.faces.append(Face(corners, paint, normal, polish=LOW_GLOSS))
        return knots

    def _glazing(
        self,
        m: Model,
        panes: list[tuple[float, float]],
        z: tuple[float, float],
        kind: str,
        cut: float,
        layer: int = 2,
    ) -> None:
        """A row of windows on both sides, their corners cut off `cut` deep: with the light caught
        in them, or with people behind them and the tables of a dining car."""
        low, high = z
        glass = INSIDE if kind in ("full", "dining") else WINDOW
        for a, b in panes:
            for side in (1.0, -1.0):
                at = side * (self.width + layer * parts.LAYER)
                _pane(m, at, (a, b), z, glass, cut)
                if glass == WINDOW and b - a > 0.02:
                    lift = at + side * parts.LAYER
                    _glint(m, lift, a + (b - a) * 0.16, (low + 0.002, high - 0.002), (b - a) * 0.14)
        if glass == INSIDE:
            seats = []
            for a, b in panes:
                count = max(1, round((b - a) / 0.03))
                width = (b - a - 0.004) / count
                seats += [
                    ((a + 0.002 + width * k, a + 0.002 + width * (k + 1)), (low + 0.002, high))
                    for k in range(count)
                ]
            (_diners if kind == "dining" else _passengers)(m, seats, self.width + 0.0008)

    @staticmethod
    def _spun(
        rows: Sequence[tuple[float, ...]], places: Iterable[float], shares: Iterable[float]
    ) -> list[tuple[float, list[tuple[float, float]]]]:
        """Cross-sections at `places` behind the tip of a nose, on smooth curves through the given
        ones. Each row is how far behind the tip it is and the points of half a cross-section,
        from the middle of its top down, each how far out and how high; a section found has its
        points at `shares` of the way from point to point."""
        stations, *columns = zip(*rows, strict=True)
        at = list(places)
        curves = [_eased(stations, column, at) for column in columns]
        count = len(curves) // 2
        wanted = list(shares)
        found = []
        for k, s in enumerate(at):
            outs = _eased(range(count), [curves[2 * n][k] for n in range(count)], wanted)
            ups = _eased(range(count), [curves[2 * n + 1][k] for n in range(count)], wanted)
            found.append((s, list(zip(outs, ups, strict=True))))
        return found

    @staticmethod
    def _rounded(
        rows: Iterable[tuple[float, ...]],
    ) -> list[tuple[float, list[tuple[float, float]]]]:
        """Round cross-sections of a nose, each given by how far behind the tip it is, how high its
        top, how far out its side is and how high up it is widest, how square it is from there
        to its top, and how far out and how high its foot is."""
        around, under = (9, 4) if keeping_fine() else (4, 2)
        found = []
        for s, top, half, wide, square, low, foot in rows:
            ring = []
            for k in range(around + 1):
                a = math.pi / 2 * (1 - k / around)
                out = half * max(0.0, math.cos(a)) ** (2 / square)
                ring.append((out, wide + (top - wide) * math.sin(a) ** (2 / square)))
            for k in range(1, under + 1):
                a = math.pi / 2 * k / under
                out = low + (half - low) * math.cos(a)
                ring.append((out, wide - (wide - foot) * math.sin(a)))
            found.append((s, ring))
        return found

    def _sheathed(
        self,
        rings: list[tuple[float, list[tuple[float, float]]]],
        paint: Callable[[int, int], RGB],
        soft: float = 0.25,
    ) -> Dyed:
        """The shell of a nose through cross-sections `rings`, each how far behind the tip and half
        of it from the middle of its top down, a part between each two points of each two of
        them in the colour `paint` gives it by the numbers of both, closed at the tip."""
        inside = (self.half - rings[-1][0] * 0.8, 0.0, 0.13)
        shell: Dyed = []
        for k, ((s0, near), (s1, far)) in enumerate(itertools.pairwise(rings)):
            a, b = self.half - s0, self.half - s1
            for n, ((p, q), (c, d)) in enumerate(
                zip(itertools.pairwise(near), itertools.pairwise(far), strict=True)
            ):
                for side in (1.0, -1.0):
                    corners = [
                        (a, side * p[0], p[1]),
                        (a, side * q[0], q[1]),
                        (b, side * d[0], d[1]),
                        (b, side * c[0], c[1]),
                    ]
                    nu, nv, nz = _outward(corners, inside)
                    normal = _raised((nu, nv, max(0.0, nz)), soft)
                    shell.append(((corners, normal), paint(k, n), LOW_GLOSS))
        s, ring = rings[0]
        tip = [(self.half - s, v, z) for v, z in ring]
        tip += [(self.half - s, -v, z) for v, z in reversed(ring) if v > 0]
        shell.append(((tip, (1.0, 0.0, 0.0)), paint(0, 0), LOW_GLOSS))
        return shell

    def _doorway(self, m: Model, u: tuple[float, float], wide: float, layer: int = 2) -> None:
        """A door over `u` on both sides, its edges up the side, with a slim window `wide`."""
        (a, b), middle = u, sum(u) / 2
        low, high = self.panes
        edge = shade(self.paint, 0.73)
        for at in (a, b):
            span = (self.sill + 0.0175, self.eave - 0.0015)
            self._strip(m, [], (at - 0.0007, at + 0.0007), span, edge, layer)
        for side in (1.0, -1.0):
            at = side * (self.width + (layer + 1) * parts.LAYER)
            along = (middle - wide / 2, middle + wide / 2)
            _pane(m, at, along, (low - 0.001, high + 0.0015), WINDOW, 0.003)

    def _mailed(
        self, m: Model, half: float, stops: list[float], door: RGB, letter: RGB, flap: RGB
    ) -> None:
        """What a mail car has for windows: a wide loading `door` in its middle and an envelope
        either side of it, its `flap` drawn on it."""
        dark = shade(door, 0.45)
        tall = (self.sill + 0.012, self.eave - 0.0015)
        self._strip(m, stops, (-0.075, 0.075), tall, door, 2)
        for at in (-0.075, 0.0, 0.075):
            self._strip(m, stops, (at - 0.0011, at + 0.0011), tall, dark, 3)
        handle = (self.sill + 0.046, self.sill + 0.066)
        for at in (-0.012, 0.009):
            self._strip(m, stops, (at, at + 0.003), handle, dark, 3)
        z = sum(self.panes) / 2
        for middle in (-0.3, 0.3):
            self._strip(
                m, stops, (middle - 0.034, middle + 0.034), (z - 0.021, z + 0.021), letter, 2
            )
            for side in (1.0, -1.0):
                v = side * (self.width + 3 * parts.LAYER)
                for edge in (middle - 0.034, middle + 0.034):
                    parts.bar(m, (edge, z + 0.019), (middle, z - 0.004), 0.003, v, flap)

    def _closed(self, m: Model, end: float, out: float, color: RGB) -> None:
        """The flat end of a car where the next joins it, round a gangway half way over the gap."""
        over = [(-v, z) for v, z in reversed(self.crown)] + list(self.crown[1:])
        foot = [(-self.tuck, self.foot), (-self.width, self.sill)]
        outline = [*foot, *over, *((-v, z) for v, z in reversed(foot))]
        # Its foot counts several times over, so that the gangway is painted after it.
        wall = [(end, v, z) for v, z in [outline[0]] * 8 + outline + [outline[-1]] * 8]
        m.faces.append(Face(wall, color, (out, 0.0, 0.0), polish=WASHED))
        reach = sorted((end, end + out * 0.02))
        m.box((reach[0], reach[1]), (-0.06, 0.06), (0.06, 0.236), (46, 46, 50))


S0_IVORY: RGB = (250, 246, 232)
S0_BLUE: RGB = (48, 90, 176)
S0_SILVER: RGB = (184, 191, 196)
S0_PANEL: RGB = (218, 223, 226)
S0_FRAME: RGB = (168, 171, 172)
S0_GLASS: RGB = (46, 54, 62)
S0_SEAM: RGB = (176, 173, 162)
S0_AMBER: RGB = (255, 208, 112)

# The nose of the 0 series: at each station how far behind its tip it is, how high its top, how
# far out its side is and how high up it is widest, how square it is from there to its top, and
# how far out and how high its foot is. Its first stations are the round cap over its coupler.
S0_NOSE: tuple[tuple[float, ...], ...] = (
    (0.0008, 0.1634, 0.0135, 0.1486, 2.0, 0.0, 0.1338),
    (0.0026, 0.1752, 0.0243, 0.1486, 2.0, 0.0, 0.1221),
    (0.0062, 0.1882, 0.0362, 0.1486, 2.0, 0.0, 0.109),
    (0.0114, 0.1991, 0.0461, 0.1486, 2.0, 0.0, 0.0982),
    (0.0182, 0.2067, 0.0531, 0.1486, 2.0, 0.0, 0.0905),
    (0.026, 0.2095, 0.0557, 0.1486, 2.0, 0.0, 0.0877),
    (0.0268, 0.2113, 0.0573, 0.1486, 2.0, 0.0259, 0.0928),
    (0.0322, 0.2189, 0.0716, 0.1486, 2.1, 0.0517, 0.0928),
    (0.0426, 0.2255, 0.0815, 0.1486, 2.1, 0.065, 0.0928),
    (0.0572, 0.232, 0.0902, 0.1493, 2.15, 0.0762, 0.0928),
    (0.078, 0.2371, 0.0978, 0.1522, 2.2, 0.0875, 0.0928),
    (0.104, 0.2411, 0.1038, 0.1595, 2.25, 0.0975, 0.0928),
    (0.1248, 0.2436, 0.1067, 0.1704, 2.3, 0.1028, 0.0928),
    (0.1456, 0.2625, 0.1087, 0.1812, 2.35, 0.1061, 0.0928),
    (0.1664, 0.2798, 0.1101, 0.1921, 2.35, 0.1081, 0.0928),
    (0.1872, 0.2849, 0.1111, 0.203, 2.3, 0.1097, 0.0928),
    (0.2236, 0.2885, 0.112, 0.2175, 2.2, 0.112, 0.0928),
)
# The foot of its plough: how far behind the tip, how far out and how high.
S0_PLOUGH: tuple[tuple[float, float, float], ...] = (
    (0.004, 0.0, 0.02),
    (0.006, 0.03, 0.02),
    (0.014, 0.058, 0.02),
    (0.028, 0.078, 0.0205),
    (0.048, 0.092, 0.021),
    (0.075, 0.1015, 0.022),
    (0.104, 0.1065, 0.023),
    (0.126, 0.1085, 0.0245),
    (0.142, 0.1075, 0.045),
)


@dataclass(frozen=True)
class Series0(Shinkansen):
    """The leading car of the 0 series, the Shinkansen of 1964 that opened the Tokaido line:
    ivory, with a blue band round its windows, which ends in a rounded head before the cab door,
    and blue skirts running into a plough. Its nose is a round dome with the cap over its coupler
    set in it and a pair of lamps stacked behind a round glass either side; the windscreen's two
    panes are wrapped round by small side windows under an overhanging cab roof, with an aerial's
    fin behind. A silver casing over the air conditioning runs along its roof, light panels down
    both edges of it and a thin blue line under it, as far as a diamond pantograph between two
    louvred shields."""

    half: float = 0.5

    crown = (
        (0.0, 0.2885),
        (0.0331, 0.2864),
        (0.057, 0.2813),
        (0.0776, 0.2719),
        (0.0965, 0.2574),
        (0.1084, 0.2436),
        (0.1084, 0.2378),
        (0.112, 0.2175),
    )
    tiles = (S0_SILVER, S0_SILVER, S0_SILVER, S0_SILVER, S0_SILVER, S0_BLUE, S0_IVORY)
    paint = S0_IVORY
    skirts = S0_BLUE
    band_at = (0.156, 0.2165)
    panes = (0.1655, 0.2085)
    bogies = (0.2, -0.36)

    def model(self) -> Model:
        m = Model()
        h = self.half
        straight = h - S0_NOSE[-1][0]
        panes = [(h - 0.349, h - 0.326)]
        panes += [(h - 0.415 - 0.068 * k, h - 0.361 - 0.068 * k) for k in range(8)]
        stops = self._wall_stops((-h, straight), panes)
        self._trucks(m, self.bogies, (-h + 0.02, h - 0.16))
        ahead = [(h - s, low) for s, *_, low, _ in reversed(S0_NOSE[13:-1])]
        self._skirting(m, (-h, straight), ahead)
        self._plough(m)
        knots = self._casing(m, (-h, straight), straight - 0.014, stops)
        self._walls(m, stops, self._strips(), S0_IVORY, knots)
        _put(m, self._nose())
        self._aerial(m, h - 0.196)
        self._collector(m, -h + 0.082)
        self._closed(m, -h, -1.0, shade(S0_IVORY, 0.85))
        if keeping_fine():
            with m.fine():
                head = h - 0.255
                self._strip(m, stops, (-h, head), self.band_at, S0_BLUE)
                low, high = self.band_at
                middle, tall = (low + high) / 2, (high - low) / 2
                arc = [(math.pi * k / 16 - math.pi / 2) for k in range(17)]
                self._on_sides(
                    m,
                    [(head + 0.03 * math.cos(a), middle + tall * math.sin(a)) for a in arc],
                    S0_BLUE,
                )
                self._doorway(m, (h - 0.2735, h - 0.2495), 0.011)
                self._doorway(m, (h - 0.312, h - 0.281), 0.013)
                self._doorway(m, (-h + 0.03, -h + 0.061), 0.013)
                self._glazing(m, panes, self.panes, "empty", 0.006)
        return m

    def coach(self, half: float, kind: str) -> Model:
        """A coach of the set: the band and the casing along its whole length, a door near each
        end and big windows between them; a mail car has a wide loading door in its middle, a few
        windows and an envelope either side of it."""
        m = Model()
        count = int((2 * half - 0.16) // 0.068)
        first = -(count * 0.068 - 0.014) / 2
        panes = [(first + 0.068 * k, first + 0.068 * k + 0.054) for k in range(count)]
        stops = self._wall_stops((-half, half), panes)
        if kind == "mail":
            stops = [-half, -self.mail_stops, self.mail_stops, half]
        self._trucks(m, (half - 0.17, -half + 0.17), (-half + 0.02, half - 0.02))
        self._skirting(m, (-half, half))
        knots = self._casing(m, (-half, half), half, stops)
        self._walls(m, stops, self._strips(), S0_IVORY, knots)
        for end, out in ((half, 1.0), (-half, -1.0)):
            self._closed(m, end, out, shade(S0_IVORY, 0.85))
        if not keeping_fine():
            return m
        with m.fine():
            self._strip(m, stops, (-half, half), self.band_at, S0_BLUE)
            for out in (1.0, -1.0):
                ends = sorted((out * (half - 0.061), out * (half - 0.03)))
                self._doorway(m, (ends[0], ends[1]), 0.013)
            if kind == "mail":
                self._mailed(m, half, stops, shade(S0_IVORY, 0.94), S0_IVORY, S0_BLUE)
            else:
                self._glazing(m, panes, self.panes, kind, 0.006)
        return m

    def _strips(self) -> list[tuple[float, float, RGB]]:
        low, high = self.band_at
        return [
            (self.sill, low, S0_IVORY),
            (low, high, S0_BLUE),
            (high, self.eave, S0_IVORY),
        ]

    def _casing(
        self, m: Model, span: tuple[float, float], front: float, stops: list[float]
    ) -> list[float]:
        """The roof over `span`: the silver casing up to `front` with light panels down its edges
        and ivory ahead of it. Returns its knots."""
        back, end = span
        light = {3: (0.048, 0.033, S0_PANEL), 2: (0.048, 0.033, shade(S0_PANEL, 0.96))}
        parted = () if front == end else (back + 0.17,)
        knots = self._crowned(m, (back, front), [*stops, front], 0.35, light, parted)
        if front < end:
            for k, ((v0, z0), (v1, z1)) in enumerate(itertools.pairwise(self.crown)):
                for side in (1.0, -1.0):
                    strip = [(front, v1, z1), (end, v1, z1), (end, v0, z0), (front, v0, z0)]
                    corners = [(u, side * v, z) for u, v, z in strip]
                    normal = _outward(corners, (front, 0.0, 0.12))
                    color = S0_FRAME if k < 2 else S0_IVORY
                    m.faces.append(Face(corners, color, _raised(normal, 0.35), polish=LOW_GLOSS))
        return knots

    def _nose(self) -> Dyed:
        """The dome and the cab over it, with the windscreen, the side windows and the lamps."""
        rings = self._rounded(S0_NOSE)
        shell = self._sheathed(rings, lambda k, _: S0_SEAM if k == 5 else S0_IVORY)
        return _sewn(self._dressed(shell), shell)

    def _dressed(self, shell: Dyed) -> Dyed:
        """The nose's glass and lamps."""
        h = self.half
        above = (0.0, 0.0, 1.0, 0.236)
        for side in (1.0, -1.0):
            for outline, color in (
                (((0.1255, 0.0), (0.1365, 0.0705), (0.1705, 0.061), (0.1655, 0.0)), S0_FRAME),
                (((0.1285, 0.002), (0.1385, 0.066), (0.167, 0.0575), (0.1625, 0.002)), S0_GLASS),
            ):
                plan = [(h - s, side * v) for s, v in outline]
                shell = _dye(shell, [*_prism(plan, (0, 1)), above], color, 0.12)
            off = (0.0, side, 0.0, 0.05)
            for outline, color in (
                (
                    (
                        (0.1445, 0.2405),
                        (0.194, 0.2378),
                        (0.194, 0.2625),
                        (0.176, 0.265),
                        (0.162, 0.264),
                    ),
                    S0_FRAME,
                ),
                (((0.1485, 0.2422), (0.173, 0.2407), (0.173, 0.2628), (0.1625, 0.262)), S0_GLASS),
                (
                    ((0.1765, 0.2405), (0.1915, 0.2396), (0.1915, 0.2605), (0.1765, 0.2625)),
                    S0_GLASS,
                ),
            ):
                plan = [(h - s, z) for s, z in outline]
                shell = _dye(shell, [*_prism(plan, (0, 2)), off], color, 0.12)
            lamp, way = (h - 0.053, side * 0.0885, 0.1486), (0.514, side * 0.857, 0.0)
            for radius, color in ((0.0168, S0_FRAME), (0.0138, S0_AMBER)):
                shell = _dye(shell, _bore(lamp, way, radius), color, WASHED)
            if keeping_fine():
                for z in (0.1428, 0.1544):
                    bulb = _bore((lamp[0], lamp[1], z), way, 0.0046, 8)
                    shell = _dye(shell, bulb, (255, 244, 214), WASHED)
        return shell

    def _plough(self, m: Model) -> None:
        """The blue plough under the nose, flaring to its foot, its front folded down in a V."""
        h = self.half
        tops = [(0.031, 0.0), *((s, low) for s, *_, low, _ in S0_NOSE[6:14])]
        for side in (1.0, -1.0):
            shell = []
            for (a, b), (c, d) in zip(
                itertools.pairwise(tops), itertools.pairwise(S0_PLOUGH), strict=True
            ):
                corners = [
                    (h - c[0], side * c[1], c[2]),
                    (h - d[0], side * d[1], d[2]),
                    (h - b[0], side * b[1], self.sill),
                    (h - a[0], side * a[1], self.sill),
                ]
                shell.append(_facet(m, corners, S0_BLUE, (h - 0.12, 0.0, 0.08), 2, 0.08))
            if keeping_fine():
                with m.fine():
                    fold = [(0.0, 0.062), (side * 0.062, 0.0865)]
                    for planes in _streak(fold, 0.0035, (1, 2)):
                        _lay(m, shell[:4], planes, shade(S0_BLUE, 0.6))

    def _aerial(self, m: Model, u: float) -> None:
        """The fin of the aerial leaning back on the cab's roof."""
        outline = [(u, 0.283), (u - 0.027, 0.283), (u - 0.024, 0.321), (u - 0.016, 0.323)]
        for side in (1.0, -1.0):
            corners = [(a, side * 0.0045, z) for a, z in outline]
            m.faces.append(Face(corners, S0_IVORY, (0.0, side, 0.0)))
        for (a, y), (b, z) in itertools.pairwise([*outline[1:], outline[0]]):
            corners = [(a, 0.0045, y), (b, 0.0045, z), (b, -0.0045, z), (a, -0.0045, y)]
            m.faces.append(Face(corners, S0_IVORY, _outward(corners, (u - 0.016, 0.0, 0.3))))

    def _collector(self, m: Model, u: float) -> None:
        """The diamond pantograph over the car's back end on its tray, between two ivory shields
        with louvres in them, and the ribbed insulators behind it."""
        top = self.crown[0][1]
        for side in (1.0, -1.0):
            outline = [
                (u - 0.072, 0.262),
                (u + 0.056, 0.262),
                (u + 0.05, 0.27),
                (u - 0.046, 0.308),
                (u - 0.072, 0.308),
            ]
            for v, out in ((0.088, side), (0.079, -side)):
                corners = [(a, side * v, z) for a, z in outline]
                m.faces.append(Face(corners, S0_IVORY, (0.0, out, 0.0)))
            for (a, y), (b, z) in itertools.pairwise([*outline[1:], outline[0]]):
                corners = [
                    (a, side * 0.088, y),
                    (b, side * 0.088, z),
                    (b, side * 0.079, z),
                    (a, side * 0.079, y),
                ]
                middle = (u - 0.02, side * 0.0835, 0.275)
                m.faces.append(Face(corners, S0_IVORY, _outward(corners, middle)))
            if keeping_fine():
                with m.fine():
                    for k in range(4):
                        a = u - 0.062 + 0.017 * k
                        slats = [(a, 0.27), (a + 0.013, 0.27), (a + 0.013, 0.286), (a, 0.286)]
                        _flat(m, side * (0.088 + parts.LAYER), slats, (92, 94, 92))
        with m.coarse():
            _pantograph(m, u, top + 0.004)
        if not keeping_fine():
            return
        steel = (176, 180, 180)
        floor = top + 0.0065
        with m.fine():
            m.box((u - 0.04, u + 0.044), (-0.036, 0.036), (top, floor), shade(S0_IVORY, 0.9))
            for side in (1.0, -1.0):
                v = side * 0.026
                for way in (1.0, -1.0):
                    knee = (u + way * 0.045, v * 1.15, floor + 0.04)
                    arm = [(u + way * 0.008, v, floor + 0.004), knee]
                    parts.pipe(m, arm, 0.0036, steel, 4)
                    parts.pipe(
                        m, [knee, (u + way * 0.007, v * 0.8, floor + 0.082)], 0.003, steel, 4
                    )
            for way in (1.0, -1.0):
                at = u + way * 0.007
                high = floor + 0.086
                m.box(
                    (at - 0.004, at + 0.004), (-0.052, 0.052), (high - 0.004, high), (206, 208, 206)
                )
                for side in (1.0, -1.0):
                    horn = [(at, side * 0.052, high - 0.002), (at, side * 0.066, high - 0.006)]
                    horn.append((at, side * 0.074, high - 0.018))
                    parts.pipe(m, horn, 0.0028, (206, 208, 206), 4)
            for a, v in ((u - 0.058, 0.03), (u - 0.058, -0.03), (u + 0.058, 0.034)):
                for k in range(4):
                    start = len(m.faces)
                    m.cylinder_up(
                        a, 0.0088, (top + 0.006 * k, top + 0.006 * k + 0.0038), (226, 219, 198), 8
                    )
                    m.move(start, 0.0, v)


N7_WHITE: RGB = (246, 248, 248)
N7_ROOF: RGB = (206, 211, 216)
N7_BELLY: RGB = (150, 155, 162)
N7_SKIRT: RGB = (176, 181, 187)
N7_BLUE: RGB = (30, 76, 176)
N7_GLASS: RGB = (54, 70, 76)
N7_FRAME: RGB = (32, 35, 41)
N7_SEAM: RGB = (206, 210, 213)
N7_HOOD: RGB = (204, 199, 186)
N7_SHIELD: RGB = (226, 228, 226)

# The nose of the N700: at each station how far behind its tip it is, then how far out and how
# high half of its cross-section is in the middle of its top, at the shoulder of the canopy over
# the cab, in the hollow beside it, on the crest of the wing beyond, where it is widest, at the
# top of its grey belly and at its foot.
N7_NOSE: tuple[tuple[float, ...], ...] = (
    (
        0.002,
        0.0,
        0.0812,
        0.0099,
        0.0805,
        0.0186,
        0.0776,
        0.0252,
        0.0725,
        0.0278,
        0.0653,
        0.0252,
        0.0565,
        0.0133,
        0.0449,
    ),
    (
        0.012,
        0.0,
        0.0986,
        0.0199,
        0.0972,
        0.0365,
        0.0928,
        0.0517,
        0.0834,
        0.057,
        0.071,
        0.0544,
        0.058,
        0.0331,
        0.0326,
    ),
    (
        0.028,
        0.0,
        0.1102,
        0.0239,
        0.108,
        0.0464,
        0.1029,
        0.0663,
        0.0928,
        0.0756,
        0.0761,
        0.0729,
        0.0594,
        0.053,
        0.0254,
    ),
    (
        0.052,
        0.0,
        0.1218,
        0.0265,
        0.1196,
        0.053,
        0.1138,
        0.0762,
        0.1029,
        0.0902,
        0.0812,
        0.0882,
        0.0609,
        0.0729,
        0.0217,
    ),
    (
        0.088,
        0.0,
        0.1348,
        0.0278,
        0.1319,
        0.0564,
        0.1247,
        0.0829,
        0.1145,
        0.1001,
        0.087,
        0.0994,
        0.0623,
        0.0895,
        0.0217,
    ),
    (
        0.128,
        0.0,
        0.1493,
        0.0298,
        0.1443,
        0.0564,
        0.1327,
        0.0862,
        0.1247,
        0.1061,
        0.0943,
        0.1061,
        0.0638,
        0.0981,
        0.0217,
    ),
    (
        0.168,
        0.0,
        0.1653,
        0.0331,
        0.158,
        0.0583,
        0.1392,
        0.0875,
        0.1341,
        0.1094,
        0.1029,
        0.1094,
        0.0653,
        0.1021,
        0.0217,
    ),
    (
        0.2,
        0.0,
        0.1812,
        0.0385,
        0.1725,
        0.0617,
        0.145,
        0.0882,
        0.1428,
        0.1107,
        0.1124,
        0.1107,
        0.066,
        0.1041,
        0.0217,
    ),
    (
        0.232,
        0.0,
        0.2102,
        0.0451,
        0.1972,
        0.0663,
        0.1559,
        0.0895,
        0.1537,
        0.1114,
        0.1232,
        0.1114,
        0.0667,
        0.1048,
        0.0217,
    ),
    (
        0.264,
        0.0,
        0.2334,
        0.053,
        0.2175,
        0.0716,
        0.174,
        0.0915,
        0.1689,
        0.1114,
        0.1363,
        0.1114,
        0.0667,
        0.1054,
        0.0217,
    ),
    (
        0.296,
        0.0,
        0.2465,
        0.0597,
        0.2306,
        0.0782,
        0.1958,
        0.0941,
        0.1885,
        0.1114,
        0.1522,
        0.1114,
        0.0667,
        0.1061,
        0.0217,
    ),
    (
        0.336,
        0.0,
        0.2537,
        0.0663,
        0.2414,
        0.0862,
        0.2189,
        0.0988,
        0.2088,
        0.1114,
        0.1725,
        0.1114,
        0.0667,
        0.1061,
        0.0217,
    ),
    (
        0.38,
        0.0,
        0.2588,
        0.0729,
        0.2494,
        0.0928,
        0.2349,
        0.1034,
        0.2218,
        0.1114,
        0.1885,
        0.1114,
        0.0667,
        0.1061,
        0.0217,
    ),
    (
        0.428,
        0.0,
        0.261,
        0.0762,
        0.2537,
        0.0961,
        0.2414,
        0.1061,
        0.2262,
        0.1114,
        0.1994,
        0.1114,
        0.0667,
        0.1061,
        0.0217,
    ),
)
N7_SHARES = (0.0, 0.5, 1.0, 1.35, 1.7, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 5.5, 6.0)


@dataclass(frozen=True)
class N700(Shinkansen):
    """The leading car of the N700, the Shinkansen of 2007 of the Tokaido and Sanyo lines: white
    over a grey belly, with a broad blue stripe under its small windows, drawn out to a point on
    the nose, and a thin one below it. Its long flat bill spreads either side of the canopy over
    the cab into two wings with a lamp in the crest of each; the windscreen and the side windows
    are one dark glass wrapped round the canopy. N700 stands on its side behind the last door, a
    pantograph between low shields on its roof, and its cars are joined by hoods as big as
    they are."""

    half: float = 0.54

    width = 0.1114
    foot = 0.0217
    sill = 0.0667
    eave = 0.1994
    tuck = 0.1061
    paint = N7_WHITE
    skirts = N7_SKIRT
    tiles = (N7_ROOF, N7_ROOF, N7_ROOF, N7_WHITE, N7_WHITE, N7_WHITE, N7_WHITE, N7_WHITE, N7_WHITE)
    stripes = ((0.1189, 0.1428), (0.1059, 0.1117))
    panes = (0.153, 0.192)
    bogies = (0.1, -0.37)

    @property
    def crown(self) -> tuple[tuple[float, float], ...]:
        """Half of its roof's cross-section, as the nose's is where it ends."""
        ((_, ring),) = self._spun(N7_NOSE, (N7_NOSE[-1][0],), N7_SHARES[:10])
        return tuple(ring)

    def model(self) -> Model:
        m = Model()
        h = self.half
        straight = h - N7_NOSE[-1][0]
        panes = [(h - 0.5215 - 0.0385 * k, h - 0.507 - 0.0385 * k) for k in range(11)]
        stops = self._wall_stops((-h, straight), panes)
        self._trucks(m, self.bogies, (-h + 0.02, h - 0.3))
        self._skirting(m, (-h, straight))
        knots = self._crowned(m, (-h, straight), stops, parted_at=(-h + 0.28,))
        self._walls(m, stops, self._strips(), N7_WHITE, knots)
        _put(m, self._nose())
        self._collector(m, -h + 0.16)
        self._closed(m, -h, -1.0, N7_WHITE)
        if keeping_fine():
            with m.fine():
                thick, thin = self.stripes
                self._strip(m, stops, (-h, straight), thick, N7_BLUE)
                self._strip(m, stops, (-h, h - 0.505), thin, N7_BLUE)
                low, high = thin
                end = [(h - 0.505, low), (h - 0.494, low), (h - 0.505, high)]
                self._on_sides(m, end, N7_BLUE)
                self._doorway(m, (h - 0.449, h - 0.4325), 0.0075)
                self._doorway(m, (h - 0.485, h - 0.457), 0.0105)
                self._doorway(m, (-h + 0.104, -h + 0.132), 0.0105)
                self._glazing(m, panes, self.panes, "empty", 0.005)
                _letters(
                    m, "N700", (-h + 0.054, 0.1655), self.width + 2 * parts.LAYER, N7_BLUE, 0.0041
                )
        return m

    def coach(self, half: float, kind: str) -> Model:
        """A coach of the set: a door near each end and a row of small windows between them; a
        mail car has a wide loading door in its middle and an envelope either side of it."""
        m = Model()
        wide = 0.026 if kind == "dining" else 0.0145
        count = int((2 * half - 0.19) // 0.0385)
        first = -(count * 0.0385 - 0.0385 + wide) / 2
        panes = [(first + 0.0385 * k, first + 0.0385 * k + wide) for k in range(count)]
        stops = self._wall_stops((-half, half), panes)
        if kind == "mail":
            stops = [-half, -self.mail_stops, self.mail_stops, half]
        self._trucks(m, (half - 0.17, -half + 0.17), (-half + 0.02, half - 0.02))
        self._skirting(m, (-half, half))
        knots = self._crowned(m, (-half, half), stops)
        self._walls(m, stops, self._strips(), N7_WHITE, knots)
        for end, out in ((half, 1.0), (-half, -1.0)):
            self._closed(m, end, out, N7_WHITE)
        if not keeping_fine():
            return m
        with m.fine():
            for z in self.stripes:
                self._strip(m, stops, (-half, half), z, N7_BLUE)
            for out in (1.0, -1.0):
                a, b = sorted((out * (half - 0.072), out * (half - 0.044)))
                self._doorway(m, (a, b), 0.0105)
            if kind == "mail":
                self._mailed(m, half, stops, shade(N7_WHITE, 0.95), N7_BLUE, N7_WHITE)
            else:
                self._glazing(m, panes, self.panes, kind, 0.005)
        return m

    def _strips(self) -> list[tuple[float, float, RGB]]:
        (low, high), _ = self.stripes
        return [
            (self.sill, low, N7_WHITE),
            (low, high, N7_BLUE),
            (high, self.panes[0], N7_WHITE),
            (*self.panes, _mix(N7_WHITE, N7_FRAME, 0.4)),
            (self.panes[1], self.eave, N7_WHITE),
        ]

    def _nose(self) -> Dyed:
        """The bill, its wings and the canopy, with the glass, the lamps and the stripe's point."""
        h = self.half
        stations = [row[0] for row in N7_NOSE]
        shares = list(N7_SHARES)
        if keeping_fine():
            stations = sorted({*stations, *((a + b) / 2 for a, b in itertools.pairwise(stations))})
        else:
            shares = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        belly = shares.index(5.0)
        bare = self._sheathed(
            self._spun(N7_NOSE, stations, shares), lambda _, n: N7_BELLY if n >= belly else N7_WHITE
        )
        shell = _dye(
            bare,
            [(1.0, 0.0, 0.0, h - 0.0556), (-1.0, 0.0, 0.0, 0.054 - h), (0.0, 0.0, 1.0, 0.085)],
            N7_SEAM,
        )
        for side in (1.0, -1.0):
            for outline, color in (
                (
                    (
                        (0.1935, 0.0),
                        (0.1985, 0.041),
                        (0.2135, 0.0545),
                        (0.262, 0.0515),
                        (0.2585, 0.0),
                    ),
                    N7_FRAME,
                ),
                (
                    (
                        (0.2075, 0.047),
                        (0.23, 0.062),
                        (0.264, 0.0695),
                        (0.289, 0.067),
                        (0.2905, 0.0585),
                        (0.262, 0.0475),
                    ),
                    N7_FRAME,
                ),
                (((0.199, 0.0), (0.2035, 0.0372), (0.2525, 0.0405), (0.2545, 0.0)), N7_GLASS),
                (
                    (
                        (0.2145, 0.0505),
                        (0.232, 0.0597),
                        (0.2635, 0.0663),
                        (0.285, 0.0645),
                        (0.284, 0.0585),
                        (0.26, 0.05),
                    ),
                    shade(N7_GLASS, 0.8),
                ),
            ):
                plan = [(h - s, side * v) for s, v in outline]
                planes = [*_prism(plan, (0, 1)), (0.0, 0.0, 1.0, 0.15)]
                shell = _dye(shell, planes, color, 0.12)
            for outline, color in (
                (
                    ((0.074, 0.068), (0.086, 0.0885), (0.105, 0.0855), (0.101, 0.071)),
                    (112, 117, 124),
                ),
                (((0.078, 0.0705), (0.0875, 0.0862), (0.1025, 0.0838), (0.099, 0.0728)), LENS),
            ):
                plan = [(h - s, side * v) for s, v in outline]
                planes = [*_prism(plan, (0, 1)), (0.0, 0.0, 1.0, 0.09)]
                shell = _dye(shell, planes, color, 0.12)
            point = [
                (h - s, z)
                for s, z in ((0.428, 0.1189), (0.428, 0.1428), (0.404, 0.1415), (0.318, 0.1192))
            ]
            shell = _dye(shell, [*_prism(point, (0, 2)), (0.0, side, 0.0, 0.05)], N7_BLUE)
        return _sewn(shell, bare)

    def _collector(self, m: Model, u: float) -> None:
        """A single-arm pantograph over the car's back end between two low white shields."""
        top = self.crown[0][1]
        for side in (1.0, -1.0):
            outline = [(u - 0.1, 0.2545), (u + 0.1, 0.2545), (u + 0.07, 0.279), (u - 0.07, 0.279)]
            for v, out in ((0.068, side), (0.06, -side)):
                corners = [(a, side * v, z) for a, z in outline]
                m.faces.append(Face(corners, N7_SHIELD, (0.0, out, 0.0), polish=WASHED))
            for (a, y), (b, z) in itertools.pairwise(outline[1:] + outline[:1]):
                corners = [
                    (a, side * 0.068, y),
                    (b, side * 0.068, z),
                    (b, side * 0.06, z),
                    (a, side * 0.06, y),
                ]
                normal = _outward(corners, (u, side * 0.064, 0.258))
                m.faces.append(Face(corners, N7_SHIELD, normal, polish=WASHED))
        _raised_arm(m, u, top)

    def _closed(self, m: Model, end: float, out: float, color: RGB) -> None:
        """The end of a car and the hood over the gap to the next, as big as the car itself."""
        edge = [(self.tuck, self.foot), (self.width, self.sill), *reversed(self.crown)]
        outline = edge + [(-v, z) for v, z in reversed(edge[:-1])]
        wall = [(end, v, z) for v, z in [outline[0]] * 12 + outline + [outline[-1]] * 12]
        m.faces.append(Face(wall, color, (out, 0.0, 0.0), polish=WASHED))
        hood = [(v * 0.965, 0.13 + (z - 0.13) * 0.965) for v, z in outline]
        far = end + out * 0.0175
        for (va, za), (vb, zb) in itertools.pairwise(hood):
            corners = [(end, va, za), (end, vb, zb), (far, vb, zb), (far, va, za)]
            normal = _outward(corners, (end, 0.0, 0.13))
            m.faces.append(Face(corners, N7_HOOD, normal, polish=WASHED))
        lid = [(far, v, z) for v, z in hood]
        m.faces.append(Face(lid, shade(N7_HOOD, 0.8), (out, 0.0, 0.0), polish=WASHED))


S5_WHITE: RGB = (248, 246, 248)
S5_SKIRT: RGB = (212, 211, 218)
S5_PINK: RGB = (240, 132, 186)
S5_RIBBON: RGB = (226, 82, 150)
S5_BLUSH: RGB = (250, 190, 216)
S5_GLASS: RGB = (74, 86, 102)
S5_FRAME: RGB = (34, 33, 41)

# The nose of the 500 series, its stations as those of the 0 series.
S5_NOSE: tuple[tuple[float, ...], ...] = (
    (0.0011, 0.087, 0.008, 0.0783, 2.0, 0.004, 0.0696),
    (0.0056, 0.0943, 0.0186, 0.0783, 2.0, 0.0106, 0.0623),
    (0.015, 0.1029, 0.0305, 0.079, 2.0, 0.0186, 0.0536),
    (0.0338, 0.1124, 0.0451, 0.0798, 2.0, 0.0298, 0.0435),
    (0.06, 0.1225, 0.0577, 0.0812, 2.0, 0.0411, 0.0348),
    (0.0938, 0.1356, 0.0709, 0.0834, 2.0, 0.0544, 0.0275),
    (0.1313, 0.1486, 0.0815, 0.087, 2.0, 0.0663, 0.0232),
    (0.1687, 0.1624, 0.0902, 0.0921, 2.0, 0.0762, 0.0217),
    (0.195, 0.1762, 0.0948, 0.0964, 2.0, 0.0822, 0.0217),
    (0.2213, 0.1943, 0.0988, 0.1015, 2.0, 0.0869, 0.0217),
    (0.2512, 0.2124, 0.1021, 0.1087, 2.0, 0.0915, 0.0217),
    (0.285, 0.2269, 0.1048, 0.1174, 2.0, 0.0948, 0.0217),
    (0.33, 0.2407, 0.1077, 0.1305, 2.0, 0.0981, 0.0217),
    (0.3825, 0.253, 0.1101, 0.1486, 2.0, 0.1014, 0.0217),
    (0.4425, 0.2617, 0.1114, 0.1667, 2.0, 0.1034, 0.0217),
    (0.5062, 0.2675, 0.112, 0.1885, 2.0, 0.1061, 0.0217),
)
# What is painted on the top of it, in plan: how far behind the tip and how far out.
S5_PLAN: tuple[tuple[tuple[tuple[float, float], ...], RGB], ...] = (
    (
        (
            (0.0, 0.0),
            (0.0, 0.0066),
            (0.015, 0.0159),
            (0.1762, 0.0544),
            (0.195, 0.0544),
            (0.195, 0.0),
        ),
        S5_PINK,
    ),
    (
        (
            (0.285, 0.0),
            (0.285, 0.0398),
            (0.3375, 0.063),
            (0.4125, 0.0796),
            (0.5063, 0.0858),
            (0.5063, 0.0),
        ),
        S5_PINK,
    ),
    (
        (
            (0.1706, 0.0),
            (0.1762, 0.0278),
            (0.2025, 0.0491),
            (0.2362, 0.057),
            (0.2775, 0.053),
            (0.3225, 0.0365),
            (0.3525, 0.0133),
            (0.3563, 0.0),
        ),
        S5_FRAME,
    ),
    (((0.1987, 0.0), (0.2044, 0.0345), (0.2456, 0.0438), (0.2531, 0.0)), S5_GLASS),
    (
        (
            (0.225, 0.0477),
            (0.2531, 0.0504),
            (0.2812, 0.0464),
            (0.2775, 0.0331),
            (0.2569, 0.0411),
        ),
        shade(S5_GLASS, 0.85),
    ),
    (
        ((0.177, 0.0053), (0.18, 0.0252), (0.1931, 0.0411), (0.195, 0.0345), (0.1875, 0.0053)),
        LENS,
    ),
)
# And on its sides: how far behind the tip and how high.
S5_SIDE: tuple[tuple[tuple[tuple[float, float], ...], RGB], ...] = (
    (((0.2625, 0.1638), (0.3713, 0.1827), (0.3563, 0.161), (0.3375, 0.1595)), S5_RIBBON),
    (((0.3713, 0.1827), (0.3488, 0.1595), (0.3075, 0.0943), (0.3244, 0.0943)), S5_RIBBON),
    (((0.4631, 0.2393), (0.4988, 0.2393), (0.45, 0.0217), (0.4125, 0.0217)), S5_RIBBON),
    (
        (
            (0.5018, 0.2393),
            (0.5063, 0.2393),
            (0.5063, 0.2102),
            (0.4669, 0.0217),
            (0.4535, 0.0217),
        ),
        S5_BLUSH,
    ),
)


@dataclass(frozen=True)
class Series500(Shinkansen):
    """The leading car of the 500 series, the fastest Shinkansen of its day, in the pink and white
    one of its sets has worn since 2018: a needle of a nose over half as long as the car, pink
    along its top as far as a dark canopy like a fighter's, with the lamps behind its glass, and
    its roof pink from there on. A ribbon's end points back along its white side, two ribbons
    run down from the roof by its door and bows are tied between its windows. A pantograph
    stands on a tall pink fairing over its back end. No character is drawn on it."""

    half: float = 0.54

    foot = 0.0217
    sill = 0.069
    eave = 0.1885
    tuck = 0.1061
    paint = S5_WHITE
    skirts = S5_SKIRT
    panes = (0.1465, 0.181)
    bogies = (0.04, -0.37)

    @property
    def crown(self) -> tuple[tuple[float, float], ...]:
        """Half of its roof's cross-section, as the nose's is where it ends."""
        ((_, ring),) = self._rounded(S5_NOSE[-1:])
        return tuple(point for point in ring if point[1] >= self.eave - 1e-6)

    @property
    def tiles(self) -> tuple[RGB, ...]:
        """The roof's colours, pink down to where the nose's is."""
        return tuple(
            S5_PINK if (a[0] + b[0]) / 2 < 0.084 else S5_WHITE
            for a, b in itertools.pairwise(self.crown)
        )

    def model(self) -> Model:
        m = Model()
        h = self.half
        straight = h - S5_NOSE[-1][0]
        panes = [(-0.0465 - 0.0385 * k, -0.0285 - 0.0385 * k) for k in range(4)]
        panes += [(-0.2565 - 0.0385 * k, -0.2385 - 0.0385 * k) for k in range(5)]
        stops = self._wall_stops((-h, straight), panes)
        self._trucks(m, self.bogies, (-h + 0.02, straight))
        self._skirting(m, (-h, straight))
        knots = self._crowned(m, (-h, straight), stops, parted_at=(-h + 0.3,))
        self._walls(m, stops, self._strips(), S5_WHITE, knots)
        _put(m, self._nose())
        self._collector(m, -h + 0.17)
        self._closed(m, -h, -1.0, shade(S5_WHITE, 0.85))
        if keeping_fine():
            with m.fine():
                self._doorway(m, (-0.014, 0.014), 0.0105)
                self._doorway(m, (-h + 0.036, -h + 0.064), 0.0105)
                self._ribboned(m, stops, (panes[0], panes[3]))
                self._ribboned(m, stops, (panes[4], panes[8]))
                self._bow(m, -0.2)
                self._glazing(m, panes, self.panes, "empty", 0.005, 3)
        return m

    def coach(self, half: float, kind: str) -> Model:
        """A coach of the set: its windows in a pink panel between two bows, a door near each
        end; a mail car has a wide loading door in its middle and an envelope either side."""
        m = Model()
        wide = 0.027 if kind == "dining" else 0.018
        count = int((2 * half - 0.4) // 0.0385)
        first = -(count * 0.0385 - 0.0385 + wide) / 2
        panes = [(first + 0.0385 * k, first + 0.0385 * k + wide) for k in range(count)]
        stops = self._wall_stops((-half, half), panes)
        if kind == "mail":
            stops = [-half, -self.mail_stops, self.mail_stops, half]
        self._trucks(m, (half - 0.17, -half + 0.17), (-half + 0.02, half - 0.02))
        self._skirting(m, (-half, half))
        knots = self._crowned(m, (-half, half), stops)
        self._walls(m, stops, self._strips(), S5_WHITE, knots)
        for end, out in ((half, 1.0), (-half, -1.0)):
            self._closed(m, end, out, shade(S5_WHITE, 0.85))
        if not keeping_fine():
            return m
        with m.fine():
            for out in (1.0, -1.0):
                a, b = sorted((out * (half - 0.064), out * (half - 0.036)))
                self._doorway(m, (a, b), 0.0105)
                self._bow(m, out * (half - 0.125))
            if kind == "mail":
                self._mailed(m, half, stops, S5_PINK, S5_RIBBON, S5_WHITE)
            else:
                self._ribboned(m, stops, (panes[0], panes[-1]))
                self._glazing(m, panes, self.panes, kind, 0.005, 3)
        return m

    def _strips(self) -> list[tuple[float, float, RGB]]:
        low, high = self.panes
        return [
            (self.sill, low, S5_WHITE),
            (low, high, S5_PINK),
            (high, self.eave, S5_WHITE),
        ]

    def _nose(self) -> Dyed:
        """The needle, with the canopy over the cab and everything painted on it."""
        h = self.half
        bare = self._sheathed(self._rounded(S5_NOSE), lambda _, n: S5_WHITE)
        shell = bare
        for outline, color in S5_PLAN:
            glazed = color not in (S5_PINK,)
            for side in (1.0, -1.0):
                plan = [(h - s, side * v) for s, v in outline]
                planes = [*_prism(plan, (0, 1)), (0.0, 0.0, 1.0, 0.0785)]
                shell = _dye(shell, planes, color, 0.1 if glazed else LOW_GLOSS)
        for outline, color in S5_SIDE:
            flat = [(h - s, z) for s, z in outline]
            for side in (1.0, -1.0):
                planes = [*_prism(flat, (0, 2)), (0.0, side, 0.0, 0.06)]
                shell = _dye(shell, planes, color, LOW_GLOSS)
        return _sewn(shell, bare)

    def _ribboned(
        self, m: Model, stops: list[float], ends: tuple[tuple[float, float], tuple[float, float]]
    ) -> None:
        """A pink panel with rounded ends behind a row of windows from one to another."""
        (first, _), (_, last) = sorted(ends)
        low, high = 0.1385, 0.1865
        middle, tall = (low + high) / 2, (high - low) / 2
        back, front = first + 0.004, last - 0.004
        self._strip(m, stops, (back, front), (low, high), S5_PINK)
        for at, out in ((front, 1.0), (back, -1.0)):
            arc = [math.pi * k / 12 - math.pi / 2 for k in range(13)]
            points = [(at + out * 0.018 * math.cos(t), middle + tall * math.sin(t)) for t in arc]
            self._on_sides(m, points, S5_PINK)

    def _bow(self, m: Model, u: float) -> None:
        """A bow tied on both sides at `u`: two loops, a lighter one in each, two tails and the
        knot over them."""
        z = 0.152
        for way in (1.0, -1.0):
            tail = [(u, z), (u + way * 0.012, z - 0.038), (u + way * 0.027, z - 0.032)]
            self._on_sides(m, tail, S5_RIBBON, 2)
            for size, color, layer in ((1.0, S5_RIBBON, 3), (0.55, S5_BLUSH, 4)):
                loop = []
                for k in range(14):
                    t = math.tau * k / 14
                    along, up = 0.0185 * size * math.cos(t), 0.0125 * size * math.sin(t)
                    loop.append(
                        (
                            u + way * (0.0195 + along * 0.94 - up * 0.34),
                            z + 0.008 + along * 0.4 + up,
                        )
                    )
                self._on_sides(m, loop, color, layer)
        knot = [
            (u + 0.006 * math.cos(t), z + 0.0075 * math.sin(t))
            for t in (math.tau * k / 10 for k in range(10))
        ]
        self._on_sides(m, knot, shade(S5_RIBBON, 0.86), 5)

    def _collector(self, m: Model, u: float) -> None:
        """A single-arm pantograph on a tall pink fairing over the car's back end."""
        low, high = 0.2545, 0.293
        foot = [(u + 0.125, 0.064), (u - 0.125, 0.064), (u - 0.125, -0.064), (u + 0.125, -0.064)]
        top = [(u + 0.078, 0.05), (u - 0.078, 0.05), (u - 0.078, -0.05), (u + 0.078, -0.05)]
        for k in range(4):
            n = (k + 1) % 4
            corners = [(*foot[k], low), (*foot[n], low), (*top[n], high), (*top[k], high)]
            normal = _raised(_outward(corners, (u, 0.0, 0.26)), 0.2)
            m.faces.append(Face(corners, S5_PINK, normal, polish=LOW_GLOSS))
        lid = [(*p, high) for p in top]
        m.faces.append(Face(lid, shade(S5_PINK, 0.9), (0.0, 0.0, 1.0), polish=LOW_GLOSS))
        _raised_arm(m, u, high)


@dataclass(frozen=True)
class PowerCar(HighSpeed):
    """A power car of British Rail's InterCity 125 of 1976, one at each end of its seven Mark 3
    coaches: its long nose slopes from the cab under a wide windscreen down to a front lit by a
    black band of lamps; along its sides the cab door, the louvres of its engine room high up
    and the radiator's big grille at the back, and on its roof the exhaust and the radiator fan
    of its diesel. In the InterCity Executive colours: dark grey along the top over a white line,
    yellow under it and over its whole nose but the dark band round the windscreen; its coaches
    (`coaching`) light grey under a red and a white line, dark grey round their windows and
    over their roofs."""

    coaching: bool = False

    def coach(self, half: float, kind: str) -> Model:
        """A Mark 3 coach in the power car's colours, its sides parted only for its own lines."""
        streak = replace(self.streak, splits=self.streak.splits[:4])
        return HighSpeed.coach(replace(self, coaching=True, streak=streak), half, kind)

    def _shape(self, t: float) -> tuple[float, float, float, float]:
        """The power car's nose: the cab's roof, the windscreen raked back and the bonnet sloping
        on down, gently, to a rounded front."""
        w = self.width
        top = float(
            np.interp(
                t,
                (0.0, 0.1, 0.44, 0.62, 0.86, 0.96, 1.0),
                (self.top, 0.256, 0.206, 0.19, 0.17, 0.152, 0.14),
            )
        )
        half = w * (1 - 0.22 * max(0.0, (t - 0.55) / 0.45) ** 2)
        chin = self.chin + 0.016 * t**2
        r = min(0.03 + 0.03 * t, (top - chin) / 2.2, half * 0.9)
        return top, half, chin, r

    def _paint(self, t: float | None, part: int, z: float) -> RGB:
        s = self.streak
        region = _region(len(s.splits), part)
        if self.coaching:
            if region != "side" or z >= 0.172:
                return EXEC_GREY
            if z >= 0.166:
                return EXEC_RED
            if z >= 0.16:
                return parts.BRIGHT
            return EXEC_LIGHT if z >= s.splits[0] else EXEC_GREY
        if t is not None and s.glass[0] <= t <= s.glass[1] and region != "side":
            return EXEC_GREY if region == "pillar" else WINDOW
        if t is not None:
            if region == "side" and 0.2 <= z <= 0.228 and t <= 0.5:
                return EXEC_GREY
            return HST_YELLOW
        if region != "side" or z >= 0.205:
            return EXEC_GREY
        if z >= 0.2:
            return parts.BRIGHT
        return HST_YELLOW if z >= s.splits[0] else EXEC_GREY

    def _face(self, m: Model, tip: float, end: list[tuple[float, float]]) -> None:
        """The front: a black band across it with a lamp cluster at each end, the number on the
        nose over it and the drawgear's cover under it."""
        if not keeping_fine():
            return
        half = max(v for v, _ in end)
        chin = min(z for _, z in end)
        with m.fine():
            face = tip + parts.LAYER
            parts.front_plate(
                m, face, (-half + 0.006, half - 0.006), (chin + 0.03, chin + 0.046), SEAL
            )
            for v in (-half + 0.024, half - 0.024):
                parts.front_ring(m, face + parts.LAYER, chin + 0.038, 0.0075, parts.LAMP, v, 10)
                parts.front_ring(
                    m,
                    face + parts.LAYER,
                    chin + 0.038,
                    0.004,
                    LINING_RED,
                    v + (0.013 if v > 0 else -0.013),
                    8,
                )
            parts.front_plate(m, face, (-0.018, 0.018), (chin, chin + 0.02), SEAL)

    def _sides(self, m: Model) -> None:
        """The cab door with its window behind the nose, louvres along the top of the engine
        room and the radiator's big grille at its back end, and InterCity 125 along it."""
        if not keeping_fine():
            return
        w = self.width + 0.0006
        back, front = -self.half + 0.02, self.start - 0.004
        door = (front - 0.05, front - 0.024)
        with m.fine():
            for v in (w, -w):
                self._doors(m, [door], v, True)
                out = 1.0 if v > 0 else -1.0
                on = v + out * 2 * parts.LAYER
                parts.plate(m, (back + 0.02, back + 0.13), (0.208, 0.228), on, SEAL)
                for k in range(9):
                    u = back + 0.025 + k * 0.0115
                    parts.plate(
                        m,
                        (u, u + 0.005),
                        (0.21, 0.226),
                        on + out * parts.LAYER,
                        shade(EXEC_GREY, 1.4),
                    )
                parts.plate(m, (back + 0.15, back + 0.3), (0.21, 0.226), on, shade(EXEC_GREY, 0.6))
                for k in range(12):
                    u = back + 0.154 + k * 0.012
                    parts.plate(
                        m,
                        (u, u + 0.004),
                        (0.212, 0.224),
                        on + out * parts.LAYER,
                        shade(EXEC_GREY, 1.3),
                    )
        side = self.width + 2 * parts.LAYER
        _letters(m, "INTERCITY 125", (front - 0.2, 0.216), side, parts.BRIGHT, 0.0022)

    def _roof(self, m: Model) -> None:
        """The diesel's exhaust and the radiator fan under its grille at the back of the roof,
        the hatches along it."""
        top = self.top
        roof = shade(EXEC_GREY, 1.1)
        back = -self.half + 0.03
        m.box((back, back + 0.16), (-0.06, 0.06), (top - 0.004, top + 0.006), roof)
        parts.roof_fan(m, back + 0.08, top + 0.006, 0.04, SEAL)
        parts.stack(m, back + 0.22, (top, top + 0.016), 0.008, SEAL, 0.02)
        parts.stack(m, back + 0.22, (top, top + 0.016), 0.008, SEAL, -0.02)
        self._fittings(m, (-self.half + 0.012, self.start), (back + 0.3, self.start - 0.07))


@dataclass(frozen=True)
class Impuls(HighSpeed):
    """Newag's Impuls of 2012 from Nowy Sącz, as Koleje Małopolskie run it: an electric unit
    whose end cars have a short rounded nose under a big windscreen, the cars between them
    alike without one, all on low floors over bogies at their ends. Silver with yellow doors,
    each end in the operator's colours: the cab's roof and the frame round the windscreen
    yellow, sweeping down the front's corners to the black lamp clusters, the nose under them
    blue, a stripe of many colours by the first door and MALOPOLSKA along the sides."""

    def _shape(self, t: float) -> tuple[float, float, float, float]:
        """The Impuls's nose: the windscreen falling steeply from the cab's roof and the nose
        under it rounding forward and down to the coupler's cover."""
        w = self.width
        top = float(
            np.interp(
                t, (0.0, 0.14, 0.6, 0.78, 0.92, 1.0), (self.top, 0.256, 0.19, 0.17, 0.152, 0.136)
            )
        )
        half = w * (1 - 0.34 * max(0.0, (t - 0.4) / 0.6) ** 1.6)
        chin = self.chin + 0.012 * t
        r = min(0.034 + 0.03 * t, (top - chin) / 2.2, half * 0.9)
        return top, half, chin, r

    def _paint(self, t: float | None, part: int, z: float) -> RGB:
        s = self.streak
        region = _region(len(s.splits), part)
        if t is not None:
            if s.glass[0] <= t <= s.glass[1] and region != "side":
                return KML_YELLOW if region == "arc" else WINDOW
            if region != "side":
                return KML_YELLOW if t < s.glass[0] else KML_BLUE if t > 0.8 else KML_SILVER
            if z < 0.16 and t >= 0.42:
                return KML_BLUE
            if t >= 0.36 and z >= 0.16:
                return KML_YELLOW
        if region != "side":
            return s.roof
        return s.skirt if z < s.splits[0] else s.body

    def _face(self, m: Model, tip: float, end: list[tuple[float, float]]) -> None:
        """The front: a black lamp cluster in each lower corner and the coupler's black cover
        in the middle under them."""
        if not keeping_fine():
            return
        half = max(v for v, _ in end)
        chin = min(z for _, z in end)
        with m.fine():
            face = tip + parts.LAYER
            parts.front_plate(m, face, (-0.016, 0.016), (chin, chin + 0.034), SEAL)
            for v in (-half + 0.012, half - 0.012):
                parts.front_ring(m, face, chin + 0.05, 0.01, SEAL, v, 12)
                parts.front_ring(m, face + parts.LAYER, chin + 0.05, 0.006, parts.LAMP, v, 10)

    def _doors(self, m: Model, doors: list[tuple[float, float]], v: float, glazed: bool) -> None:
        """Yellow plug doors with their windows, and by the first one a stripe of many colours."""
        out = math.copysign(1.0, v)
        on = v + out * parts.LAYER
        low, high = self.streak.panes
        for a, b in doors:
            parts.plate(m, (a, b), (0.092, 0.244), on, KML_YELLOW)
            parts.plate(
                m,
                ((a + b) / 2 - 0.0008, (a + b) / 2 + 0.0008),
                (0.092, 0.244),
                on + out * parts.LAYER,
                shade(KML_YELLOW, 0.6),
            )
            if glazed:
                for c, d in ((a + 0.004, (a + b) / 2 - 0.003), ((a + b) / 2 + 0.003, b - 0.004)):
                    parts.plate(
                        m, (c, d), (low + 0.01, high - 0.004), on + out * parts.LAYER, WINDOW
                    )

    def _sides(self, m: Model) -> None:
        HighSpeed._sides(self, m)
        if not keeping_fine():
            return
        w = self.width + 0.0006
        front = self.start - 0.004
        with m.fine():
            for v in (w, -w):
                out = 1.0 if v > 0 else -1.0
                for k, color in enumerate(KML_STRIPES):
                    u = front - 0.078 - k * 0.006
                    parts.plate(
                        m, (u - 0.003, u + 0.003), (0.1, 0.24), v + out * 2 * parts.LAYER, color
                    )
        _letters(
            m, "MALOPOLSKA", (front - 0.2, 0.142), self.width + 2 * parts.LAYER, KML_BLUE, 0.0022
        )

    def _roof(self, m: Model) -> None:
        """A single-arm pantograph and the boxes of the air conditioning along the roof."""
        top = self.top
        u = self.bogies[1] + 0.06
        m.box(
            (u - 0.07, u + 0.07), (-0.05, 0.05), (top - 0.004, top + 0.006), shade(KML_ROOF, 0.85)
        )
        _single_arm(m, u, top + 0.006)
        for at in (u + 0.24, u + 0.44):
            m.body(
                (at - 0.07, at + 0.07),
                (-0.055, 0.055),
                (top - 0.004, top + 0.02),
                shade(KML_ROOF, 0.95),
                round=0.01,
            )
        self._fittings(m, (-self.half + 0.012, self.start), (u + 0.14, self.start - 0.07))


HST_STREAK = Streak(
    0.22,
    EXEC_LIGHT,
    EXEC_GREY,
    EXEC_GREY,
    HST_YELLOW,
    (0.095, 0.16, 0.166, 0.172, 0.2, 0.205),
    (0.12, 0.44),
    (0.18, 0.226),
)
IMPULS_STREAK = Streak(
    0.24,
    KML_SILVER,
    KML_ROOF,
    KML_DARK,
    KML_BLUE,
    (0.095, 0.112),
    (0.14, 0.6),
    (0.158, 0.222),
)


class Look(Enum):
    ENGINE = "engine"
    TENDER = "tender"
    TAIL = "tail"
    DINING = "dining"
    SECTION = "section"
    COACH = "coach"
    UNIT = "unit"


@dataclass(frozen=True)
class EngineModel:
    """One engine of the catalogue: how to build it, its tender if it has one and the second
    engine at the back of its train if it has one, their half lengths in model cells, and where
    its chimney is (model cells ahead of its middle and above the rails) if it makes smoke; and
    other `liveries` it may come in, each a name, the chance a train wears it and how to build
    it so; and the further `sections` of an engine of several coupled right behind it, each how
    to build it and its half length. On the map each model cell is SCALE cells."""

    engine: Callable[[], Model]
    half: float
    tender: Callable[[], Model] | None = None
    tender_half: float = 0.0
    chimney: tuple[float, float] | None = None
    tail: Callable[[], Model] | None = None
    tail_half: float = 0.0
    liveries: tuple[tuple[str, float, Callable[[], Model]], ...] = ()
    sections: tuple[tuple[Callable[[], Model], float], ...] = ()


# Bare metal and glossy paint, and how much of what is round them they mirror up close.
SHINY: dict[RGB, float] = {BRASS: 0.45, COPPER: 0.4, GLOSS_BLACK: 0.14, GARTER_BLUE: 0.16}
# What weathering leaves clean: glass, lamps, the sooty mouths of chimneys and the paint of the
# Shinkansen, which are washed every other day.
CLEAN: frozenset[RGB] = frozenset(
    {WINDOW, LIT_WINDOW, GLASS, LENS, SOOT, parts.LAMP, parts.TAIL_LAMP, LAMP_WHITE}
    | {S0_IVORY, S0_BLUE, S0_SEAM, N7_WHITE, N7_BELLY, N7_SKIRT, N7_SEAM, N7_BLUE}
    | {S5_WHITE, S5_SKIRT, S5_PINK, S5_RIBBON, S5_BLUSH}
)


def _mix(a: RGB, b: RGB, share: float) -> RGB:
    """`a` with `share` of the way to `b`."""
    return (
        round(a[0] + (b[0] - a[0]) * share),
        round(a[1] + (b[1] - a[1]) * share),
        round(a[2] + (b[2] - a[2]) * share),
    )


def _weathered(m: Model, chimney: tuple[float, float] | None) -> None:
    """Dirties an engine's model as service does, in eighths: grime browning every face low down,
    from none at GRIME_HEIGHT to GRIME_SHARE at the rails, and with a chimney soot on every face
    turned up, SOOT_SHARE of it and SOOT_NEAR more beside the chimney, fading out SOOT_REACH
    along. Polished faces and CLEAN colours stay as they are."""
    mixed: dict[tuple[RGB, int, int], RGB] = {}
    faces = []
    for face in m.faces:
        if face.polish > 0 or face.color in CLEAN:
            faces.append(face)
            continue
        count = len(face.corners)
        height = sum(c[2] for c in face.corners) / count
        grime = round(8 * GRIME_SHARE * max(0.0, 1.0 - height / GRIME_HEIGHT))
        soot = 0
        if chimney is not None and face.normal[2] > 0.3:
            along = abs(sum(c[0] for c in face.corners) / count - chimney[0])
            near = max(0.0, 1.0 - along / SOOT_REACH)
            soot = round(8 * (SOOT_SHARE + SOOT_NEAR * near))
        if not grime and not soot:
            faces.append(face)
            continue
        key = (face.color, grime, soot)
        if key not in mixed:
            mixed[key] = _mix(_mix(face.color, GRIME, grime / 8), SOOT_FALL, soot / 8)
        faces.append(replace(face, color=mixed[key]))
    m.faces = faces


def _finished(
    make: Callable[[], Model], chimney: tuple[float, float] | None = None, weathered: bool = True
) -> Callable[[], Model]:
    """Builds a model with `make`, its faces of SHINY colours polished and, unless kept clean,
    weathered round its `chimney`."""

    def build() -> Model:
        m = make()
        m.faces = [
            replace(face, polish=SHINY[face.color]) if face.color in SHINY else face
            for face in m.faces
        ]
        if weathered:
            _weathered(m, chimney)
        return m

    return build


def _entry(
    engine: Pioneer
    | Steam
    | Streamlined
    | SideTank
    | Pannier
    | PlanetType
    | Unit
    | Class08
    | Railcar
    | Shunter
    | FreightDiesel
    | DE10
    | DF7
    | HighSpeed
    | SudEst
    | Transrapid
    | Shinkansen
    | Centennial
    | GG1
    | E8
    | ShenSection
    | Taurus,
    tender: Tender | Turned | None = None,
    weathered: bool = True,
) -> EngineModel:
    look = _finished(engine.model, engine.chimney, weathered)
    if tender is None:
        return EngineModel(look, engine.half, chimney=engine.chimney)
    return EngineModel(
        look, engine.half, _finished(tender.model, None, weathered), tender.half, engine.chimney
    )


def _pair(unit: Unit | HighSpeed | SudEst | Transrapid | Shinkansen) -> EngineModel:
    """A unit with a second one turned round at the back of its train, behind its cars, so a
    nose leads whichever way it runs."""
    tail = Turned(unit)
    return replace(_entry(unit), tail=_finished(tail.model), tail_half=tail.half)


def _twin(unit: Unit) -> EngineModel:
    """A pair of units coupled back to back, the second drawn as the tender."""
    return _entry(unit, Turned(unit))


# Each engine of railroads.sim.trains.ENGINES, its tender if it has one, and where its chimney is.
ENGINES: dict[str, EngineModel] = {
    "penydarren": _entry(
        Pioneer(
            0.24,
            (70, 70, 76),
            DARK_OAK,
            ((0.12, 0.045), (-0.1, 0.045)),
            flywheel=True,
            chimney_at=-0.07,
            slide=True,
            cogs=True,
        )
    ),
    "catch_me": _entry(
        Pioneer(
            0.25,
            (44, 62, 98),
            FRAME,
            ((0.12, 0.05), (-0.1, 0.05)),
            WHEEL_RED,
            uprights=(-0.08,),
            crossheads=True,
        )
    ),
    "salamanca": _entry(
        Pioneer(
            0.27,
            OAK,
            DARK_OAK,
            ((0.14, 0.045), (-0.14, 0.045)),
            STEEL,
            uprights=(-0.04, 0.08),
            crossheads=True,
            rack=True,
            hoops=BLACK_IRON,
            hoop_count=6,
            upright=OAK,
            column=OAK,
            back_end=BLACK_IRON,
        ),
    ),
    "puffing_billy": _entry(
        Pioneer(
            0.3,
            LAGGING,
            DARK_OAK,
            ((0.16, 0.05), (-0.12, 0.05)),
            BLACK_IRON,
            chimney_top=0.5,
            beams=True,
            hoops=BLACK_IRON,
            hoop_count=5,
            back_end=BLACK_IRON,
            spokes=8,
        ),
        Tender(0.17, WOOD, (0.09, -0.09), top=0.11, trim=None, tank=BLACK_IRON, wheel=BLACK_IRON),
    ),
    "locomotion": _entry(
        Pioneer(
            0.3,
            BLACK_IRON,
            FRAME,
            ((0.16, 0.05), (-0.04, 0.05), (-0.2, 0.05)),
            BRASS,
            rods=True,
            uprights=(-0.1, 0.1),
            crossheads=True,
        ),
        Tender(0.17, WOOD, (0.09, -0.09), top=0.11, trim=None, barrel=(150, 104, 62)),
    ),
    "rocket": _entry(
        Pioneer(
            0.3,
            ROCKET_YELLOW,
            FRAME,
            ((0.14, 0.075), (-0.18, 0.042)),
            ROCKET_YELLOW,
            chimney_color=(250, 250, 246),
            chimney_top=0.56,
            flue=0.026,
            radius=0.06,
            slanted=True,
            firebox=BLACK_IRON,
            front=BLACK_IRON,
            hoops=BLACK_IRON,
            crown=True,
            tubes=COPPER,
            tyre=(46, 44, 44),
        ),
        Tender(
            0.16,
            ROCKET_YELLOW,
            (0.08, -0.08),
            top=0.11,
            trim=None,
            barrel=ROCKET_YELLOW,
            wheel=ROCKET_YELLOW,
            slats=True,
            tyre=(46, 44, 44),
        ),
    ),
    "lion": _entry(
        Pioneer(
            0.32,
            (52, 112, 64),
            CAB_RED,
            ((0.17, 0.055), (0.02, 0.055), (-0.22, 0.035)),
            rods=True,
            firebox=COPPER,
            haystack=True,
        ),
        Tender(0.2, (52, 112, 64), (0.11, -0.11), top=0.17),
    ),
    "planet": _entry(
        PlanetType(),
        Tender(
            0.2,
            PLANET_GREEN,
            (0.11, -0.11),
            top=0.16,
            trim=None,
            width=0.08,
            wheel=PLANET_GREEN,
            tyre=PLANET_TYRE,
            outside=True,
            lattice=PLANET_LINE,
            rail=BRASS,
        ),
    ),
    "tank": _entry(SideTank(0.3, BRIGHT_BLUE, LINING_RED, (0.15, 0.04, -0.07)), weathered=False),
    "goods": _entry(
        Steam(
            0.38,
            BLACK_IRON,
            BLACK_IRON,
            ((0.16, 0.04, -0.08),),
            0.048,
            BLACK_IRON,
            radius=0.074,
            cab=0.15,
            cab_style=CabStyle.WEATHERBOARD,
            lining=LINING_RED,
            valance=BLACK_IRON,
            domes=(0.03,),
            dome_color=BRASS,
            valves=Valves.SALTER,
            stack=0.115,
            inside=True,
            smokebox_length=0.07,
        ),
        Tender(
            0.24,
            BLACK_IRON,
            (0.15, 0.0, -0.15),
            top=0.2,
            trim=None,
            lining=LINING_RED,
            outside=True,
            wheel=BLACK_IRON,
        ),
    ),
    "single": _entry(
        Steam(
            0.4,
            EXPRESS_OCHRE,
            (42, 42, 38),
            ((-0.03,),),
            0.094,
            EXPRESS_OCHRE,
            leading=(0.3, 0.215),
            trailing=(-0.27,),
            lead=0.034,
            trailing_radius=0.038,
            radius=0.07,
            cab=0.15,
            lining=LINING,
            valance=CLARET,
            frames=CLARET,
            edge=OLIVE,
            domes=(),
            valves=Valves.TRUMPET,
            stack=0.105,
            cylinders=0.258,
            slots=True,
            bands=4,
            plate=BRASS,
        ),
        Tender(
            0.24,
            EXPRESS_OCHRE,
            (0.15, 0.0, -0.15),
            top=0.19,
            trim=None,
            lining=LINING,
            outside=True,
            wheel=EXPRESS_OCHRE,
            frames=CLARET,
        ),
    ),
    "american": _entry(
        Steam(
            0.4,
            GLOSS_BLACK,
            ROOF_RED,
            ((0.03, -0.12),),
            0.06,
            VERMILION,
            leading=(0.27, 0.19),
            radius=0.066,
            cab=0.2,
            cab_color=VERMILION,
            cab_style=CabStyle.WOODEN,
            trim=GLOSS_BLACK,
            smokebox=GLOSS_BLACK,
            cylinder=GLOSS_BLACK,
            cylinder_head=parts.BRIGHT,
            domes=(0.07, -0.1),
            dome=(0.033, 0.066),
            dome_color=BRASS,
            dome_drum=GLOSS_BLACK,
            stack=0.17,
            chimney_style=Stack.BALLOON,
            lamps=Lamps.OIL,
            headlight=GLOSS_BLACK,
            cowcatcher=VERMILION,
            bell=0.17,
            beam=VERMILION,
            bands=4,
            valves=Valves.DOME,
            beading=None,
            tyres=WHITE_TYRE,
            splashers=WHITE_TYRE,
            fenders=True,
            small_wheels=GLOSS_BLACK,
            rails=BRASS,
            edge=WHITE_TYRE,
            door_plate=VERMILION,
            name_plate=VERMILION,
        ),
        Tender(
            0.24,
            GLOSS_BLACK,
            (0.17, 0.09, -0.09, -0.17),
            top=0.19,
            load=LOG,
            trim=None,
            lining=BRASS,
            trucks=True,
            wheel=GLOSS_BLACK,
            truck_frames=WHITE_TYRE,
            lettering="P&P.W",
        ),
    ),
    "mogul": _entry(
        Steam(
            0.42,
            RUSSIA_IRON,
            MOGUL_ROOF,
            ((0.12, 0.0, -0.12),),
            0.052,
            MOGUL_GREEN,
            leading=(0.31,),
            radius=0.07,
            cab=0.21,
            cab_color=MOGUL_GREEN,
            cab_style=CabStyle.WOODEN,
            smokebox=BLACK_IRON,
            cylinder=RUSSIA_IRON,
            domes=(0.1, -0.05),
            dome_color=BRASS,
            stack=0.14,
            chimney_style=Stack.DIAMOND,
            lamps=Lamps.OIL,
            headlight=MOGUL_GREEN,
            cowcatcher=WOOD,
            bell=0.025,
            bands=4,
        ),
        Tender(
            0.25,
            MOGUL_GREEN,
            (0.17, 0.09, -0.09, -0.17),
            top=0.2,
            trim=BRASS,
            trucks=True,
            wheel=MOGUL_GREEN,
        ),
    ),
    "light_tank": _entry(
        Steam(
            0.4,
            GWR_GREEN,
            GWR_GREEN,
            ((0.18, 0.06, -0.06),),
            0.05,
            GWR_GREEN,
            trailing=(-0.29,),
            lead=0.036,
            radius=0.074,
            cab=0.25,
            bunker=0.1,
            tanks=0.29,
            lining=GWR_ORANGE,
            valance=FRAME,
            domes=(),
            valves=Valves.BONNET,
            stack=0.075,
            chimney_style=Stack.COPPER,
            inside=True,
            belpaire=0.11,
            smokebox_length=0.07,
            plate=BRASS,
        )
    ),
    "atlantic": _entry(
        Steam(
            0.44,
            UMBER,
            DARK_UMBER,
            ((0.05, -0.1),),
            0.07,
            UMBER,
            leading=(0.33, 0.25),
            trailing=(-0.29,),
            lead=0.032,
            trailing_radius=0.036,
            radius=0.084,
            cab=0.2,
            cab_style=CabStyle.WINDOWED,
            lining=GOLD_LINE,
            valance=DARK_UMBER,
            frames=DARK_UMBER,
            cylinder=UMBER,
            domes=(0.03,),
            stack=0.075,
            valves=Valves.TRUMPET,
            bands=4,
            plate=BRASS,
        ),
        Tender(
            0.28,
            UMBER,
            (0.19, 0.0, -0.19),
            top=0.23,
            trim=None,
            lining=GOLD_LINE,
            wheel=UMBER,
            frames=DARK_UMBER,
        ),
    ),
    "mallet": _entry(
        Steam(
            0.52,
            SLATE,
            SLATE_ROOF,
            ((0.27, 0.18, 0.09), (-0.07, -0.16, -0.25)),
            0.042,
            BLACK_IRON,
            leading=(0.43,),
            trailing=(-0.37,),
            radius=0.086,
            cab=0.21,
            cab_style=CabStyle.STEEL,
            smokebox=(84, 84, 92),
            cylinder=SLATE,
            trim=SLATE_ROOF,
            domes=(0.04, -0.12),
            dome_color=SLATE,
            stack=0.07,
            chimney_style=Stack.SHORT,
            lamps=Lamps.ELECTRIC,
            cowcatcher=BLACK_IRON,
            slats=False,
            bell=0.14,
            pumps=True,
            compound=1.45,
            walschaerts=True,
            beam=BLACK_IRON,
        ),
        Tender(
            0.28,
            SLATE,
            (0.2, 0.12, -0.12, -0.2),
            top=0.24,
            trim=None,
            trucks=True,
            wheel=BLACK_IRON,
            oil=True,
            lettering="SOUTHERN PACIFIC",
            lettering_color=SP_WHITE,
        ),
    ),
    "pacific": _entry(
        Steam(
            0.46,
            APPLE_GREEN,
            BLACK_IRON,
            ((0.13, -0.01, -0.15),),
            0.066,
            APPLE_GREEN,
            leading=(0.37, 0.29),
            trailing=(-0.32,),
            lead=0.032,
            trailing_radius=0.036,
            radius=0.088,
            cab=0.19,
            cab_style=CabStyle.WINDOWED,
            lining=LINING,
            valance=BLACK_IRON,
            cylinder=APPLE_GREEN,
            domes=(0.05,),
            dome=(0.034, 0.032),
            dome_color=APPLE_GREEN,
            stack=0.055,
            chimney_style=Stack.SHORT,
            deflectors=BLACK_IRON,
            walschaerts=True,
            deck=0.12,
            bands=4,
            round_windows=False,
        ),
        Tender(
            0.3,
            APPLE_GREEN,
            (0.21, 0.07, -0.07, -0.21),
            top=0.24,
            trim=None,
            lining=LINING,
            width=0.09,
            wheel=APPLE_GREEN,
        ),
    ),
    "boxcab": EngineModel(boxcab, BOXCAB_HALF),
    "railbus": _entry(
        Unit(
            0.3,
            (176, 48, 40),
            (176, 48, 40),
            (0.17, -0.17),
            axles=1,
            top=0.24,
            nose=0.04,
            tip=0.2,
            band=DINER_CREAM,
            windows=4,
        )
    ),
    "streamliner": _entry(
        Streamlined(),
        Tender(
            0.32,
            GARTER_BLUE,
            (0.22, 0.13, -0.13, -0.22),
            top=0.255,
            trim=None,
            shroud=True,
            width=0.092,
            wheel=A4_WHEEL,
            lettering="P&P.W",
            lettering_outline=A4_SHADE,
        ),
    ),
    "ty2": _entry(
        Steam(
            0.55,
            GLOSS_BLACK,
            GLOSS_BLACK,
            ((0.2, 0.075, -0.05, -0.175, -0.3),),
            0.053,
            VERMILION,
            leading=(0.4,),
            lead=0.032,
            radius=0.068,
            cab=0.2,
            cab_style=CabStyle.CONTINENTAL,
            round_windows=False,
            trim=GLOSS_BLACK,
            smokebox=GLOSS_BLACK,
            frames=VERMILION,
            cylinder=GLOSS_BLACK,
            beam=VERMILION,
            domes=(0.1, -0.06),
            dome=(0.032, 0.05),
            dome_color=GLOSS_BLACK,
            stack=0.042,
            chimney_style=Stack.STOVEPIPE,
            lamps=Lamps.CONTINENTAL,
            deflectors=GLOSS_BLACK,
            wagner=True,
            pumps=True,
            walschaerts=True,
            beading=None,
            tyres=WHITE_TYRE,
            small_wheels=VERMILION,
            edge=VERMILION,
            emblem=parts.BRIGHT,
            number="TY2-559",
            deck=0.12,
            pitch=0.057,
            underside=GLOSS_BLACK,
            cab_rise=0.02,
            pipes=VERMILION,
            plough=VERMILION,
        ),
        Tender(
            0.33,
            GLOSS_BLACK,
            (0.24, 0.15, -0.15, -0.24),
            top=0.28,
            trim=None,
            trucks=True,
            wheel=VERMILION,
            tyre=WHITE_TYRE,
            frames=VERMILION,
            truck_frames=VERMILION,
            lettering="P&P.W",
        ),
    ),
    "big_boy": _entry(
        Steam(
            0.6,
            UP_DARK_GREY,
            shade(UP_DARK_GREY, 0.75),
            ((0.3, 0.21, 0.12, 0.03), (-0.145, -0.235, -0.325, -0.415)),
            0.045,
            BLACK_IRON,
            leading=(0.53, 0.45),
            trailing=(-0.5,),
            radius=0.098,
            cab=0.2,
            cab_style=CabStyle.STEEL,
            smokebox=UP_GRAPHITE,
            smokebox_length=0.26,
            cylinder=UP_DARK_GREY,
            trim=shade(UP_DARK_GREY, 0.8),
            domes=(0.08, -0.08),
            dome=(0.04, 0.045),
            dome_color=UP_DARK_GREY,
            stack=0.06,
            chimney_style=Stack.SHORT,
            lamps=Lamps.ELECTRIC,
            cowcatcher=BLACK_IRON,
            slats=False,
            pumps=True,
            walschaerts=True,
            beam=BLACK_IRON,
            edge=UP_YELLOW,
            band=Band(UP_LIGHT_GREY, UP_YELLOW, (0.13, 0.19)),
        ),
        Tender(
            0.36,
            UP_DARK_GREY,
            (0.28, 0.19, 0.1, -0.1, -0.19, -0.28),
            top=0.26,
            trim=None,
            width=0.092,
            trucks=True,
            wheel=BLACK_IRON,
            lettering="UNION PACIFIC",
            lettering_color=UP_YELLOW,
            lettering_outline=UP_RED,
            band=Band(UP_LIGHT_GREY, UP_YELLOW, (0.13, 0.19)),
        ),
    ),
    "sm42": replace(
        _entry(Shunter(SM42_LIVERIES["green"])),
        liveries=(("yellow", 0.25, _finished(Shunter(SM42_LIVERIES["yellow"]).model)),),
    ),
    "mixed_diesel": _entry(
        Unit(
            0.42,
            (186, 190, 198),
            (176, 40, 40),
            (0.25, -0.25),
            top=0.26,
            nose=0.13,
            tip=0.13,
            both=False,
            ends=(176, 40, 40),
            vents=3,
            bulldog=True,
            portholes=3,
        )
    ),
    "heavy_diesel": _entry(
        Unit(0.48, (214, 170, 52), (150, 36, 36), (0.29, -0.29), axles=3, hood=True, vents=4)
    ),
    "bullet": _pair(Series0()),
    "express": EngineModel(express, EXPRESS_HALF),
    "sprinter": _entry(
        Unit(
            0.42,
            (224, 226, 230),
            (40, 84, 170),
            (0.27, -0.27),
            nose=0.05,
            tip=0.21,
            ends=(236, 200, 40),
            windows=6,
            roof=SILVER_ROOF,
        )
    ),
    "high_speed": replace(
        _pair(SudEst(0.54)),
        liveries=(
            ("wing", 0.45, _finished(N700().model)),
            ("pink", 0.1, _finished(Series500().model)),
        ),
    ),
    "twin_diesel": _twin(
        Unit(
            0.5,
            (40, 62, 120),
            (236, 196, 40),
            (0.3, -0.3),
            axles=3,
            hood=True,
            vents=4,
            wings=True,
            wide_cab=True,
        )
    ),
    "modern_electric": _entry(
        Unit(
            0.46,
            (196, 32, 40),
            (236, 236, 236),
            (0.25, -0.25),
            top=0.26,
            nose=0.05,
            tip=0.21,
            pantographs=(-0.2, 0.2),
            single_arm=True,
        )
    ),
    "super_diesel": _entry(FreightDiesel()),
    "consolidation": _entry(
        Steam(
            0.46,
            OXIDE_RED,
            OXIDE_ROOF,
            ((0.2, 0.09, -0.02, -0.13),),
            0.046,
            BLACK_IRON,
            leading=(0.335,),
            radius=0.08,
            cab=0.09,
            cab_color=OXIDE_RED,
            cab_style=CabStyle.WOODEN,
            smokebox=BLACK_IRON,
            cylinder=OXIDE_RED,
            domes=(0.16, 0.02),
            dome_color=OXIDE_RED,
            stack=0.11,
            lamps=Lamps.OIL,
            cowcatcher=BLACK_IRON,
            bell=0.09,
            pumps=True,
            trim=BRASS,
            bands=4,
            belpaire=0.18,
            camelback=0.13,
        ),
        Tender(
            0.27,
            OXIDE_RED,
            (0.19, 0.11, -0.11, -0.19),
            top=0.22,
            trim=None,
            trucks=True,
            wheel=BLACK_IRON,
            lettering="READING",
        ),
    ),
    "ten_wheeler": _entry(
        Steam(
            0.42,
            CRIMSON_LAKE,
            BLACK_IRON,
            ((0.12, -0.01, -0.14),),
            0.064,
            CRIMSON_LAKE,
            leading=(0.33, 0.255),
            lead=0.032,
            radius=0.076,
            cab=0.19,
            cab_style=CabStyle.WINDOWED,
            lining=LMS_YELLOW,
            valance=CRIMSON_LAKE,
            cylinder=CRIMSON_LAKE,
            domes=(0.03,),
            stack=0.06,
            chimney_style=Stack.SHORT,
            belpaire=0.1,
            taper=0.012,
            walschaerts=True,
            deck=0.12,
            round_windows=False,
        ),
        Tender(
            0.26,
            CRIMSON_LAKE,
            (0.17, 0.0, -0.17),
            top=0.22,
            trim=None,
            lining=LMS_YELLOW,
            wheel=CRIMSON_LAKE,
        ),
    ),
    "mikado": _entry(
        Steam(
            0.5,
            BLACK_IRON,
            (40, 46, 40),
            ((0.21, 0.105, 0.0, -0.105),),
            0.048,
            WHEEL_RED,
            leading=(0.37,),
            trailing=(-0.34,),
            lead=0.028,
            trailing_radius=0.034,
            radius=0.09,
            cab=0.22,
            cab_color=PT47_GREEN,
            cab_style=CabStyle.CONTINENTAL,
            round_windows=False,
            trim=(60, 60, 66),
            smokebox=BLACK_IRON,
            frames=WHEEL_RED,
            valance=WHEEL_RED,
            cylinder=BLACK_IRON,
            tyres=WHITE_TYRE,
            domes=(),
            casing=(-0.1, 0.13),
            stack=0.055,
            chimney_style=Stack.STOVEPIPE,
            lamps=Lamps.CONTINENTAL,
            deflectors=PT47_GREEN,
            big_deflectors=True,
            walschaerts=True,
        ),
        Tender(
            0.32,
            PT47_GREEN,
            (0.22, 0.13, -0.13, -0.22),
            top=0.25,
            trim=None,
            width=0.09,
            wheel=WHEEL_RED,
            tyre=WHITE_TYRE,
            frames=WHEEL_RED,
            trucks=True,
        ),
    ),
    "universal_diesel": _entry(
        Unit(
            0.46,
            SU46_MINT,
            SU46_GREEN,
            (0.29, -0.29),
            axles=3,
            top=0.26,
            lower=SU46_GREEN,
            vents=3,
            roof=(96, 100, 96),
        )
    ),
    "modern_diesel": _entry(
        Unit(
            0.48,
            (40, 62, 132),
            (196, 200, 208),
            (0.28, -0.28),
            top=0.265,
            nose=0.06,
            tip=0.21,
            ends=(236, 200, 40),
            vents=2,
        )
    ),
    "branch_tank": _entry(
        Steam(
            0.4,
            BLACK_IRON,
            BLACK_IRON,
            ((0.11, 0.0, -0.11),),
            0.045,
            WHEEL_RED,
            radius=0.07,
            pitch=0.045,
            deck=0.1,
            cab=0.16,
            tanks=0.075,
            cab_style=CabStyle.CONTINENTAL,
            frames=WHEEL_RED,
            valance=WHEEL_RED,
            cylinder=BLACK_IRON,
            domes=(0.07, -0.05),
            dome=(0.03, 0.062),
            dome_color=BLACK_IRON,
            valves=Valves.DOME,
            stack=0.13,
            chimney_style=Stack.STOVEPIPE,
            lamps=Lamps.CONTINENTAL,
            bell=0.33,
            walschaerts=True,
            trim=(64, 64, 70),
        )
    ),
    "railmotor": _entry(
        Unit(
            0.4,
            GWR_CREAM,
            GWR_CHOCOLATE,
            (0.22, -0.22),
            top=0.255,
            lower=GWR_CHOCOLATE,
            windows=6,
            stack=0.07,
            engine_bogie=True,
            roof=(118, 116, 112),
        )
    ),
    "diesel_railcar": _entry(
        Unit(
            0.4,
            (190, 194, 200),
            (90, 94, 102),
            (0.24, -0.24),
            top=0.255,
            nose=0.03,
            tip=0.22,
            windows=6,
            roof=SILVER_ROOF,
            flutes=True,
        )
    ),
    "light_unit": _entry(
        Unit(
            0.42,
            (196, 34, 42),
            (230, 230, 232),
            (0.26, -0.26),
            top=0.255,
            nose=0.08,
            tip=0.17,
            windows=6,
        )
    ),
    "interurban": _entry(
        Unit(
            0.34,
            (52, 86, 58),
            (40, 40, 44),
            (0.2, -0.2),
            top=0.255,
            band=DINER_CREAM,
            windows=5,
            pole=True,
            clerestory=True,
            roof=(74, 64, 56),
        )
    ),
    "suburban": _entry(
        Unit(
            0.4,
            S_BAHN_OCHRE,
            S_BAHN_RED,
            (0.25, -0.25),
            top=0.255,
            lower=S_BAHN_RED,
            windows=6,
            pantographs=(0.12,),
            roof=(96, 92, 90),
        )
    ),
    "emu": _entry(
        Unit(
            0.44,
            EN57_CREAM,
            EN57_RED,
            (0.28, -0.28),
            top=0.255,
            lower=EN57_RED,
            windows=7,
            pantographs=(0.0,),
            roof=(120, 118, 116),
        )
    ),
    "modern_unit": _entry(
        Unit(
            0.44,
            (236, 236, 238),
            (30, 120, 70),
            (0.28, -0.28),
            top=0.255,
            nose=0.1,
            tip=0.15,
            ends=(240, 196, 36),
            windows=7,
            pantographs=(0.1,),
            roof=SILVER_ROOF,
            single_arm=True,
        )
    ),
    "maglev": _pair(
        Unit(
            0.66,
            (226, 232, 238),
            (0, 150, 160),
            top=0.22,
            nose=0.3,
            tip=0.05,
            both=False,
            band=(36, 44, 58),
            windows=6,
            glass=LIT_WINDOW,
            floats=True,
            roof=SILVER_ROOF,
        )
    ),
}

# Engines drawn ahead of being sold: real ones the roster is to take on, as ENGINES has them,
# waiting for their place in railroads.sim.trains.ENGINES.
AHEAD: dict[str, EngineModel] = {
    "de10": _entry(DE10()),
    "df7": _entry(DF7()),
    "centennial": _entry(Centennial()),
    "gg1": _entry(GG1()),
    "e8": _entry(E8()),
    "shen24": replace(
        _entry(ShenSection(True)),
        sections=(
            *((_finished(ShenSection(False).model), ShenSection(False).half),) * 4,
            (_finished(Turned(ShenSection(True)).model), ShenSection(True).half),
        ),
    ),
    "eu44": _entry(Taurus()),
    "tgv": _pair(SudEst()),
    "transrapid": _pair(Transrapid()),
    "hst": _pair(PowerCar(HST_STREAK, 0.46)),
    "impuls": _pair(Impuls(IMPULS_STREAK, 0.54)),
    "pannier": _entry(Pannier()),
    "class08": _entry(Class08()),
    "vt98": replace(
        _entry(Uerdingen()),
        tail=_finished(Turned(Uerdingen(trailer=True)).model),
        tail_half=Uerdingen(trailer=True).half,
    ),
    "kiha40": _entry(KiHa40()),
}

# The engines whose coaches run in their own look, by the engine and its livery (None for its
# own look): the streak the coaches are painted in. Coaches are built so from the generation of
# the first of them on; older ones a stop asks for stay as they were built.
COACHES: dict[tuple[str, str | None], str] = {
    ("bullet", None): "series0",
    ("high_speed", None): "tgv",
    ("high_speed", "wing"): "n700",
    ("high_speed", "pink"): "series500",
}
COACH_GENERATIONS = range(6, GENERATIONS + 1)
# What a coach in an engine's look is: for passengers, full or empty, for mail, or a dining car.
COACH_KINDS = ("full", "empty", "mail", "dining")


# The leading car each look of coaches is built after, by the name COACHES gives it.
CARS: dict[str, HighSpeed | SudEst | Transrapid | Shinkansen] = {
    "series0": Series0(),
    "n700": N700(),
    "series500": Series500(),
    "tgv": SudEst(),
    "transrapid": Transrapid(),
    "hst": PowerCar(HST_STREAK, 0.46),
    "impuls": Impuls(IMPULS_STREAK, 0.54),
}


def _coach(streak: str, kind: str, generation: int) -> Callable[[], Model]:
    """How to build a coach of a generation in a leading car's look (CARS), weathered as the
    leading car is."""
    half = car_half(Good.PASSENGERS, generation)
    return _finished(lambda: CARS[streak].coach(half, kind))


# Every look: each engine and tender and the second engine at the back of a train, in each of
# its liveries, each car for a good, loaded or not, and each dining car, of every generation of
# wagons, each part a full plane wagon may carry, the sections in a maglev's look its cars take
# behind it, and the coaches in their own look of the engines that have them.
MODELS: dict[object, Callable[[], Model]] = {
    **{(Look.ENGINE, name): model.engine for name, model in ENGINES.items()},
    **{(Look.TENDER, name): model.tender for name, model in ENGINES.items() if model.tender},
    **{(Look.TAIL, name): model.tail for name, model in ENGINES.items() if model.tail},
    **{
        (Look.UNIT, name, index): make
        for name, model in ENGINES.items()
        for index, (make, _) in enumerate(model.sections)
    },
    **{
        (Look.TAIL, name, livery): (lambda make=make: _turned_round(make()))
        for name, model in ENGINES.items()
        if model.tail
        for livery, _, make in model.liveries
    },
    **{
        (Look.ENGINE, name, livery): make
        for name, model in ENGINES.items()
        for livery, _, make in model.liveries
    },
    **{
        (Look.DINING, generation): (lambda n=generation: dining(n))
        for generation in range(1, GENERATIONS + 1)
    },
    **{
        (good, full, generation): (lambda g=good, f=full, n=generation: car(g, f, n))
        for generation in range(1, GENERATIONS + 1)
        for good in Good
        for full in (True, False)
    },
    **{
        (Good.PLANES, True, part, generation): (lambda p=part, n=generation: plane_part(p, n))
        for generation in range(1, GENERATIONS + 1)
        for part in PLANE_PARTS
    },
    (Look.SECTION, Look.DINING): lambda: section(None, True),
    **{
        (Look.SECTION, good, full): (lambda g=good, f=full: section(g, f))
        for good in SECTION_GOODS
        for full in (True, False)
    },
    **{
        (Look.COACH, streak, kind, generation): _coach(streak, kind, generation)
        for streak in dict.fromkeys(COACHES.values())
        for kind in COACH_KINDS
        for generation in COACH_GENERATIONS
    },
}


def liveries_of(engine: str) -> list[tuple[str | None, float]]:
    """The looks an engine comes in and the share of its trains that wear each: its own, as
    None, and then its other liveries."""
    others = ENGINES[engine].liveries
    own = 1.0 - sum(chance for _, chance, _ in others)
    return [(None, own), *((livery, chance) for livery, chance, _ in others)]


def engine_look(engine: str, name: str) -> tuple[object, ...]:
    """The look of an engine of a train called `name`: the engine's own, or one of its other
    liveries, picked by their chances from the name, so a train keeps its colours."""
    digest = hashlib.blake2b(name.encode(), digest_size=8).digest()
    roll = int.from_bytes(digest) / 2**64
    for livery, chance, _ in ENGINES[engine].liveries:
        if roll < chance:
            return (Look.ENGINE, engine, livery)
        roll -= chance
    return (Look.ENGINE, engine)


def coach_look(
    engine: tuple[object, ...], good: Good, full: bool, diner: bool, generation: int
) -> tuple[object, ...] | None:
    """The look of a car of a generation behind an engine wearing the look `engine`
    (engine_look), for `good`, `full` or not, or the dining car if `diner`: a coach in the
    engine's own look where its coaches have one (COACHES), for passengers, mail or dining, of a
    generation built so; else None."""
    livery = engine[2] if len(engine) > 2 else None
    streak = COACHES.get((str(engine[1]), livery if isinstance(livery, str) else None))
    if streak is None or generation not in COACH_GENERATIONS:
        return None
    if diner:
        kind = "dining"
    elif good == Good.MAIL:
        kind = "mail"
    elif good == Good.PASSENGERS:
        kind = "full" if full else "empty"
    else:
        return None
    return (Look.COACH, streak, kind, generation)


def generation_of(look: object) -> int | None:
    """The generation of wagons a car's look is of, or None for an engine's or a tender's."""
    if isinstance(look, tuple) and isinstance(look[-1], int) and not isinstance(look[-1], bool):
        return look[-1]
    return None


@dataclass(frozen=True)
class _Sight:
    """How models.draw_model sees models on one map projection, worked out the way it does: the
    plane-to-picture matrix, how many picture pixels tall a cell of height is, the ways to the
    viewer and to the light, and the empty margins it leaves round a model."""

    scale: FloatArray
    up: float
    view: FloatArray
    light: FloatArray
    shine: FloatArray
    pad: int
    edge: int

    @classmethod
    def of(cls, matrix: FloatArray, pixels: float) -> Self:
        scale = matrix * pixels
        towards = np.linalg.solve(matrix, np.array([0.0, 1.0]))
        towards = towards / np.hypot(*towards)
        light_plane = np.linalg.solve(matrix, np.array([-1.0, -1.0]))
        light_plane = light_plane / np.hypot(*light_plane)
        pad = max(2, round(2 * pixels))
        view = np.array([towards[0] * TILT, towards[1] * TILT, HEIGHT_PER_WIDTH])
        light = np.array([*light_plane * 0.6, 0.8])
        return cls(
            scale=scale,
            up=float(np.hypot(*scale[:, 0])) * HEIGHT_PER_WIDTH,
            view=view,
            light=light,
            shine=halfway(light, view),
            pad=pad,
            edge=pad + max(1, round(pixels)),
        )

    def on_picture(self, points: Points) -> tuple[FloatArray, FloatArray]:
        """Where turned points land in the picture, in pixels from the model's origin."""
        x, y, z = points
        (a, b), (c, d) = self.scale
        return a * x + b * y, c * x + d * y - z * self.up

    def frame(self, xs: FloatArray, ys: FloatArray) -> tuple[int, int, int, int]:
        """Left, top, width and height of the picture round points, margins and all."""
        left, top = math.floor(xs.min()) - self.pad, math.floor(ys.min()) - self.pad
        width = math.ceil(xs.max()) - left + self.edge
        height = math.ceil(ys.max()) - top + self.edge
        return left, top, width, height


@dataclass(frozen=True)
class _Faces:
    """A model's faces as arrays: their normals, the corners of all of them one face after
    another, where each face's corners start and end, each face's colour in every shade, and the
    faces grouped by how many corners they have."""

    normals: FloatArray
    corners: FloatArray
    counts: IntArray
    starts: list[int]
    shades: list[list[RGB]]
    groups: list[tuple[IntArray, IntArray]]
    decals: list[tuple[int, int]]
    # Drawn fine: each face's colour, how high its middle is and how polished it is, for
    # models.fine_shades.
    colors: FloatArray | None = None
    lows: FloatArray | None = None
    polish: FloatArray | None = None

    @classmethod
    def of(cls, model: Model, fine: bool = False, finest: bool = False) -> Self:
        faces = [face for face in model.faces if face.drawn(fine, finest)]
        counts = np.array([len(face.corners) for face in faces])
        starts = np.concatenate([[0], np.cumsum(counts)])
        groups = []
        for k in np.unique(counts).tolist():
            alike = np.flatnonzero(counts == k)
            groups.append((alike, starts[alike, None] + np.arange(k)))
        shaded = {
            color: [shade(color, level) for level in SHADES]
            for color in {face.color for face in faces}
        }
        corners = np.array([c for face in faces for c in face.corners], dtype=np.float64)
        made = cls(
            normals=np.array([face.normal for face in faces], dtype=np.float64),
            corners=corners,
            counts=counts,
            starts=starts.tolist(),
            shades=[shaded[face.color] for face in faces],
            groups=groups,
            decals=decals(faces) if fine else [],
        )
        if not fine:
            return made
        return replace(
            made,
            colors=np.array([face.color for face in faces], dtype=np.float64),
            lows=made.means(corners[:, 2]),
            polish=np.array([face.polish for face in faces], dtype=np.float64),
        )

    def means(self, values: FloatArray) -> FloatArray:
        """Each face's mean of values given at every corner, taken as np.mean takes one face's."""
        means = np.empty(len(self.counts))
        for faces, corners in self.groups:
            means[faces] = values[corners].mean(axis=1)
        return means


def _pictures(
    model: Model, sight: _Sight, fine: bool = False, indices: Iterable[int] = range(HEADINGS)
) -> list[Sprite]:
    """The model running each of the HEADINGS headings, or those of them given, drawn as
    models.draw_model draws it but without the outline."""
    faces = _Faces.of(model, fine)
    return [_picture(faces, sight, 2 * math.pi * index / HEADINGS) for index in indices]


def _picture(faces: _Faces, sight: _Sight, heading: float) -> Sprite:
    """One heading of _pictures: every face turned, culled, shaded and placed at once, with the
    same sums in the same order as draw_model works them out one face at a time."""
    cos, sin = math.cos(heading), math.sin(heading)
    normals, corners = _turned(faces.normals, cos, sin), _turned(faces.corners, cos, sin)
    facing = _along(normals, sight.view)
    shown = facing > 1e-6
    lit = np.clip(_along(normals, sight.light), 0, 1)
    levels = np.minimum(len(SHADES) - 1, (lit * len(SHADES)).astype(np.int64)).tolist()
    depth = faces.means(_along(corners, sight.view))
    for index, under in faces.decals:
        depth[index] = depth[under] + 1e-6
    order = np.flatnonzero(shown)[np.argsort(depth[shown], kind="stable")].tolist()
    xs, ys = sight.on_picture(corners)
    on = np.repeat(shown, faces.counts)
    left, top, width, height = sight.frame(xs[on], ys[on])
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    paint = ImageDraw.Draw(image)
    px, py = (xs - left).tolist(), (ys - top).tolist()
    if faces.colors is not None and faces.lows is not None and faces.polish is not None:
        shine = _along(normals, sight.shine)
        mirror = 2 * facing * normals[2] - sight.view[2]
        rgbs = fine_shades(
            faces.colors[order],
            lit[order],
            shine[order],
            faces.lows[order],
            faces.polish[order],
            mirror[order],
        )
        colors = [(r, g, b, 255) for r, g, b in rgbs]
    else:
        colors = [(*faces.shades[f][levels[f]], 255) for f in order]
    for f, color in zip(order, colors, strict=True):
        span = slice(faces.starts[f], faces.starts[f + 1])
        paint.polygon(list(zip(px[span], py[span], strict=True)), fill=color)
    return Sprite(image, (-left, -top))


def _turned(points: FloatArray, cos: float, sin: float) -> Points:
    """Points given along a model, across it and up, turned round to the map's x and y and up."""
    u, v, z = points.T
    return u * cos - v * sin, u * sin + v * cos, z


def _along(points: Points, way: FloatArray) -> FloatArray:
    """How far each point lies along `way`, summed in the order numpy sums `point @ way`."""
    x, y, z = points
    return x * way[0] + y * way[1] + z * way[2]


@dataclass(frozen=True)
class TrainSprites:
    """Every look of every engine and car, packed into one picture: where each sits in it."""

    image: npt.NDArray[np.uint8]
    places: dict[tuple[object, int], tuple[int, int, int, int, int, int]]

    def place(self, look: object, heading: float) -> tuple[int, int, int, int, int, int]:
        """x, y, width, height and anchor of the look running closest to `heading` radians."""
        return self.places[(look, turned(heading))]


class FinePainter:
    """Draws a look's pictures `times` as many pixels each way as on the sheet, with its fine
    details and an outline about half as wide as the sheet's blown up, one heading at a time: for
    the close zooms, whose pictures would otherwise be the sheet's blown up. Its model and faces
    are made once, when it is made."""

    def __init__(
        self, matrix_key: tuple[float, float, float, float], look: object, times: int
    ) -> None:
        matrix = np.array(matrix_key, dtype=np.float64).reshape(2, 2)
        self._sight = _Sight.of(matrix, DETAIL * SCALE * times)
        self._faces = _Faces.of(MODELS[look](), fine=True, finest=times >= FINEST_FROM)
        self.outline_drawing = max(1, times // 2)

    def picture(self, index: int) -> Sprite:
        """The look running heading `index` of HEADINGS."""
        picture = _picture(self._faces, self._sight, 2 * math.pi * index / HEADINGS)
        outline_drawing(picture.image, self.outline_drawing)
        return picture


def fine_pictures(
    matrix_key: tuple[float, float, float, float],
    look: object,
    times: int,
    indices: Iterable[int] = range(HEADINGS),
) -> list[Sprite]:
    """A look every way round, or running the headings given, drawn by a FinePainter."""
    painter = FinePainter(matrix_key, look, times)
    return [painter.picture(index) for index in indices]


def page_of(
    pictures: list[Sprite], width: int
) -> tuple[npt.NDArray[np.uint8], dict[int, tuple[int, int, int, int, int, int]]]:
    """A look's pictures every way round packed in rows on one page at least `width` pixels
    wide: its RGBA pixels, and each picture's x, y, width, height and anchor on it."""
    width = max(width, *(p.image.size[0] for p in pictures))
    spots = {}
    x = y = row = 0
    for index, picture in enumerate(pictures):
        w, h = picture.image.size
        if x + w > width:
            x, y, row = 0, y + row + 1, 0
        spots[index] = (x, y, w, h, *picture.anchor)
        x += w + 1
        row = max(row, h)
    pixels = np.zeros((y + row, width, 4), dtype=np.uint8)
    for index, picture in enumerate(pictures):
        x, y, w, h, _, _ = spots[index]
        pixels[y : y + h, x : x + w] = np.asarray(picture.image)
    return pixels, spots


def turned(heading: float) -> int:
    """Which of the HEADINGS pictures of a look runs closest to `heading` radians."""
    return round(heading / (2 * math.pi) * HEADINGS) % HEADINGS


@cache
def train_sprites(matrix_key: tuple[float, float, float, float]) -> TrainSprites:
    """All the train looks for a map projection, given as its matrix's four numbers, packed
    on a roughly square sheet so it stays within MAX_TEXTURE when blown up for the closest zoom.
    The looks go on without their outline, which is drawn round the whole sheet at once: each
    keeps an empty margin round its model, so every outline pixel lands where draw_model puts it."""
    matrix = np.array(matrix_key, dtype=np.float64).reshape(2, 2)
    sight = _Sight.of(matrix, DETAIL * SCALE)
    with without_fine():
        models = {look: make() for look, make in MODELS.items()}
    sprites = {
        (look, index): sprite
        for look, model in models.items()
        for index, sprite in enumerate(_pictures(model, sight))
    }
    area = sum(sprite.image.size[0] * (sprite.image.size[1] + 1) for sprite in sprites.values())
    width = math.ceil(math.sqrt(area * 1.15) / 64) * 64
    x = y = row = 0
    places = {}
    for key, sprite in sprites.items():
        w, h = sprite.image.size
        if x + w > width:
            x, y, row = 0, y + row + 1, 0
        places[key] = (x, y, w, h, *sprite.anchor)
        x += w + 1
        row = max(row, h)
    sheet = Image.new("RGBA", (width, y + row), (0, 0, 0, 0))
    for key, sprite in sprites.items():
        sheet.paste(sprite.image, places[key][:2])
    outline_drawing(sheet)
    return TrainSprites(np.asarray(sheet).copy(), places)


@cache
def _far_sight(matrix_key: tuple[float, float, float, float]) -> _Sight:
    return _Sight.of(np.array(matrix_key, dtype=np.float64).reshape(2, 2), DETAIL * SCALE)


def far_pictures(matrix_key: tuple[float, float, float, float], look: object) -> Iterator[Sprite]:
    """A look every way round as train_sprites puts it on its sheet, drawn one at a time as they
    are taken, each with its own outline, which is the sheet's: the margin round each model keeps
    outlines apart."""
    with without_fine():
        model = MODELS[look]()
    faces, sight = _Faces.of(model), _far_sight(matrix_key)
    for index in range(HEADINGS):
        picture = _picture(faces, sight, 2 * math.pi * index / HEADINGS)
        outline_drawing(picture.image)
        yield picture


# How wide the sheet of looks drawn as they are wanted is, in pixels: as wide as train_sprites'
# sheet of every look or so, which keeps it within MAX_TEXTURE tall.
SHEET_WIDTH = 2432


class GrownTrainSprites:
    """Looks of engines and cars packed into one picture as train_sprites packs them, each drawn
    only once it is first wanted or, a few at a time, ahead of being wanted: drawing every look
    at once would hold up loading a game. Ahead go every engine and tender, and the cars of each
    generation of wagons once one of its cars is wanted: the others may never run."""

    def __init__(
        self, matrix_key: tuple[float, float, float, float], looks: Iterable[object] = ()
    ) -> None:
        self._matrix_key = matrix_key
        self.image = np.zeros((0, SHEET_WIDTH, 4), dtype=np.uint8)
        self.places: dict[tuple[object, int], tuple[int, int, int, int, int, int]] = {}
        # Where the next picture goes, and how tall the row it goes in is so far.
        self._x = self._y = self._row = 0
        self._ahead = deque(look for look in MODELS if generation_of(look) is None)
        self._generations: set[int] = set()
        # The look being drawn ahead, with the pictures of it drawn and those to come.
        self._drawing: tuple[object, list[Sprite], Iterator[Sprite]] | None = None
        for look in looks:
            self.draw(look)

    @property
    def height(self) -> int:
        """How many rows of the picture hold looks."""
        return self._y + self._row

    def has(self, look: object) -> bool:
        return (look, 0) in self.places

    def place(self, look: object, heading: float) -> tuple[int, int, int, int, int, int]:
        """x, y, width, height and anchor of the look running closest to `heading` radians,
        drawing the look first if it is not drawn yet."""
        self.draw(look)
        return self.places[(look, turned(heading))]

    def draw(self, look: object) -> None:
        """Draws a look on the picture unless it is there already."""
        if self.has(look):
            return
        generation = generation_of(look)
        if generation is not None and generation not in self._generations:
            self._generations.add(generation)
            self._ahead.extend(other for other in MODELS if generation_of(other) == generation)
        self._put(look, far_pictures(self._matrix_key, look))

    def _put(self, look: object, pictures: Iterable[Sprite]) -> None:
        """Puts a look's pictures every way round on the picture."""
        for index, picture in enumerate(pictures):
            w, h = picture.image.size
            if self._x + w > SHEET_WIDTH:
                self._x, self._y, self._row = 0, self._y + self._row + 1, 0
            if self._y + h > len(self.image):
                grown = np.zeros(
                    (max(len(self.image) + 512, self._y + h), SHEET_WIDTH, 4), np.uint8
                )
                grown[: len(self.image)] = self.image
                self.image = grown
            self.image[self._y : self._y + h, self._x : self._x + w] = np.asarray(picture.image)
            self.places[(look, index)] = (self._x, self._y, w, h, *picture.anchor)
            self._x += w + 1
            self._row = max(self._row, h)

    def draw_ahead(self, until: float) -> None:
        """Draws looks not wanted yet, one picture after another while time.perf_counter() is
        before `until`, going on with a look half drawn from where it was left."""
        while (self._drawing or self._ahead) and time.perf_counter() < until:
            if self._drawing is None:
                look = self._ahead.popleft()
                if not self.has(look):
                    self._drawing = (look, [], far_pictures(self._matrix_key, look))
                continue
            look, drawn, coming = self._drawing
            picture = next(coming, None)
            if picture is not None:
                drawn.append(picture)
                continue
            self._drawing = None
            if not self.has(look):
                self._put(look, drawn)

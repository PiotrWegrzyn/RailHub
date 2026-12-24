"""Goods wagons from the 1870s on that carry their load in sight or are built round it: flats with stakes, low sides and
bulkheads, pens for stock, casks and vats on frames, jars of acid, gas in cylinders, a removal van and lorry trailers on
flats, sheeted wagons and decks for cars. The closed ones are in `car_bodies`."""

from __future__ import annotations

import math
import random
from itertools import pairwise

from car_bodies import (
    FONT,
    Look,
    bent_to,
    cut_across,
    cut_flat,
    door_gear,
    end_wall,
    ladder,
    named,
    open_wagon,
    roof,
)
from car_parts import (
    BLACK,
    CHALK,
    CREAM,
    IRONWORK,
    LEAD,
    RUBBER,
    SOOTY,
    Era,
    medal,
    patch,
    planks,
    plate,
    sign_board,
    small_print,
    width_of,
    written,
)
from goods_kit import cask, sheet_over
from mathutils import Vector
from train_kit import STEEL, Paint, Train, arc, circle, patches, ribbon
from wagon_kit import Bed

DECKING = Paint((116, 94, 72), "matte")
RAIL = 0.29
"""How deep the rail along a flat's side is, which its name is painted on."""


def deck(t: Train, e: Era, paint: Paint, seed: int, wide: float = 0.0) -> float:
    """The planked floor of a flat wagon inside a rail along its edge. Gives how high it lies."""
    wide = wide or e.wide
    top = e.floor
    t.box((-e.half + 0.02, e.half - 0.02), (-wide + 0.04, wide - 0.04), (top - 0.06, top - 0.01), DECKING.shaded(0.7))  # fmt: skip
    planks(t, "top", top, (-e.half + 0.02, e.half - 0.02), (-wide + 0.04, wide - 0.04), round(e.half * 2 / 0.21), DECKING, seed, True, 0.9, 0.12, 0.007, 0.4)  # fmt: skip
    with t.both_sides():
        t.box((-e.half, e.half), (wide - 0.05, wide), (top - RAIL, top + 0.02), paint, 0.008)
    for w in (-1, 1):
        t.box(tuple(sorted((w * (e.half - 0.05), w * e.half))), (-wide, wide), (e.sill[1] - 0.02, top + 0.02), paint, 0.008)  # fmt: skip
    return top


def side_name(
    t: Train, look: Look, e: Era, rail: Paint, most: float, wide: float = 0.0, *more: str
) -> None:
    """The good's name on the rail along a flat's side, no longer than `most`, and its number and small print at the left end."""
    wide = wide or e.wide
    ink = CHALK if sum(rail.rgb) < 400 else SOOTY
    z = e.floor - RAIL / 2 + 0.01
    written(t, look.name, wide + 0.001, 0.0, z, 0.19, ink, FONT[e.n], most=most)
    small_print(t, (f"No {look.number}", *more), wide + 0.001, -e.half + 0.16, z + 0.05, 0.058, ink)


def staked_flat(t: Train, e: Era, look: Look, high: float, bolsters: bool = True, ends: bool = False) -> Bed:  # fmt: skip
    """A flat with iron stakes along its sides for timber and steel, and, if it has `ends`, bulkheads that hold a tall load."""
    seed = random.Random(look.good).randrange(99)
    paint = look.paint if e.n < 6 else look.paint.towards(Paint((128, 60, 44)), 0.4)
    z = deck(t, e, paint, seed)
    n = {3: 4, 4: 4, 5: 6, 6: 8, 7: 10}[e.n]
    xs = [-e.half + 0.42 + (2 * e.half - 0.84) * k / (n - 1) for k in range(n)]
    iron = IRONWORK if e.n < 5 else BLACK
    with t.both_sides():
        for x in xs:
            t.box((x - 0.045, x + 0.045), (e.wide - 0.085, e.wide - 0.015), (z - 0.04, high), iron, 0.008)  # fmt: skip
            t.box((x - 0.075, x + 0.075), (e.wide - 0.1, e.wide + 0.03), (z - 0.16, z + 0.05), iron, 0.008)  # fmt: skip
            with t.fine():
                t.bolts([(x + u, e.wide + 0.03, z - 0.06) for u in (-0.045, 0.045)], (0, 1, 0), IRONWORK, 0.014)  # fmt: skip
    if bolsters:
        for x in xs:
            t.box((x - 0.07, x + 0.07), (-e.wide + 0.1, e.wide - 0.1), (z, z + 0.09), DECKING.shaded(0.8), 0.01)  # fmt: skip
    inner = e.half - 0.06
    if ends:
        for w in (-1, 1):
            a, b = sorted((w * (e.half - 0.22), w * (e.half - 0.02)))
            for y in (-e.wide + 0.1, -0.5, 0.5, e.wide - 0.1):
                t.sheet("side", [(w * (e.half - 0.03), z), (w * (e.half - 0.24), z), (w * (e.half - 0.13), high + 0.12), (w * (e.half - 0.03), high + 0.12)], (y - 0.05, y + 0.05), paint)  # fmt: skip
            planks(t, "front" if w < 0 else "back", w * (e.half - 0.24), (-e.wide + 0.06, e.wide - 0.06), (z, high + 0.12), 8, DECKING, seed + 3)  # fmt: skip
            plate(t, "back" if w < 0 else "front", w * (e.half - 0.2), (-e.wide + 0.06, e.wide - 0.06), (z, high + 0.12), paint, seed)  # fmt: skip
            t.box((a, b), (-e.wide + 0.02, e.wide - 0.02), (high + 0.1, high + 0.18), paint, 0.012)
            ladder(t, w * (e.half - 0.04), w * (e.wide - 0.32), (z - 0.2, high), w, IRONWORK)
        inner = e.half - 0.3
        for w, side in ((1, "front"), (-1, "back")):
            t.lettering(look.name, side, w * (e.half + 0.0), (0, high - 0.35), 0.34, look.ink if sum(look.ink.rgb) > 380 else CHALK, FONT[e.n], min(1.7, width_of(look.name, FONT[e.n], 0.34)))  # fmt: skip
    side_name(t, look, e, paint, xs[1] - xs[0] - 0.2)
    return Bed(inner, e.wide - 0.14, z + (0.09 if bolsters else 0.0), z)


def low_sided(t: Train, e: Era, look: Look, full: bool, tall: float = 0.42) -> Bed:
    """A wagon with low sides let down on hinges, of boards or of steel, for bricks, castings and machines."""
    seed = random.Random(look.good).randrange(99)
    z = deck(t, e, look.dark, seed)
    top, at = z + tall, e.wide
    n = {3: 3, 4: 3, 5: 4, 6: 5, 7: 6}[e.n]
    iron = IRONWORK if e.n < 5 else BLACK
    xs = [-e.half + 0.03 + (2 * e.half - 0.06) * k / n for k in range(n + 1)]
    lettered = (n // 2,) if n % 2 else (n // 2 - 1, n // 2)
    with t.both_sides():
        for k, (a, b) in enumerate(pairwise(xs)):
            if e.n < 6:
                planks(t, "left", at, (a + 0.03, b - 0.03), (z - 0.02, top), 2 if e.n < 5 else 3, look.paint, seed)  # fmt: skip
                planks(t, "right", at - 0.055, (a + 0.03, b - 0.03), (z, top), 2 if e.n < 5 else 3, look.paint.shaded(0.7), seed + 3)  # fmt: skip
            else:
                plate(t, "left", at, (a + 0.03, b - 0.03), (z - 0.02, top), look.paint, seed + a)
                plate(t, "right", at - 0.055, (a + 0.03, b - 0.03), (z, top), look.paint.shaded(0.7), seed + a)  # fmt: skip
                for u in (a + (b - a) / 3, a + 2 * (b - a) / 3) if k not in lettered else ():
                    t.box((u - 0.04, u + 0.04), (at, at + 0.03), (z, top - 0.03), look.paint.shaded(0.88), 0.01)  # fmt: skip
            t.box((a + 0.03, b - 0.03), (at - 0.055, at + 0.004), (top - 0.004, top + 0.014), iron)
            for u in (a + 0.35, b - 0.35):
                t.box((u - 0.03, u + 0.03), (at, at + 0.012), (z - 0.12, top - 0.03), iron)
                t.tube((u - 0.06, at + 0.016, z - 0.05), (u + 0.06, at + 0.016, z - 0.05), 0.02, iron, 8)  # fmt: skip
        for u in xs:
            t.box(
                (u - 0.035, u + 0.035), (at - 0.07, at + 0.02), (z - 0.16, top + 0.05), iron, 0.008
            )
    for w, name in ((-1, "back"), (1, "front")):
        u = w * e.half
        planks(t, name, u, (-at, at), (z - 0.02, top), 2, look.paint, seed + 9)
        planks(t, "front" if w < 0 else "back", u - w * 0.055, (-at + 0.05, at - 0.05), (z, top), 2, look.paint.shaded(0.7), seed + 5)  # fmt: skip
        t.box(tuple(sorted((u - w * 0.055, u))), (-at, at), (top - 0.004, top + 0.014), iron)
        for y in (-0.6, 0.6):
            t.box(tuple(sorted((u, u + w * 0.05))), (y - 0.04, y + 0.04), (z - 0.15, top - 0.02), iron, 0.006)  # fmt: skip
    plain = Look(look.good, look.name, look.paint, look.ink, None, look.number)
    panels = [((a + b) / 2, b - a) for a, b in pairwise(xs)]
    for x, room in [panels[k] for k in lettered]:
        most, big = room - 0.84, 0.62 * tall
        big *= max(0.62, min(1.0, most / width_of(look.name, FONT[e.n], big)))
        written(
            t, look.name, at + 0.002, x, z + tall / 2 - 0.02, big, plain.ink, FONT[e.n], most=most
        )
    small_print(t, (f"No {look.number}", "LOAD 15 t"), at + 0.002, xs[0] + 0.12, z + tall - 0.12, 0.07, look.print)  # fmt: skip
    return Bed(e.half - 0.08, at - 0.08, top if full else z, z)


def stock_van(t: Train, e: Era, look: Look, decks: int) -> tuple[Bed, float]:
    """A roofed pen: slats on posts with air between them, a door in the middle of each side, on two decks for small stock. Gives
    where the animals stand and how far over the bed's edge the upper deck is."""
    seed = random.Random(look.good).randrange(99)
    rng = random.Random(seed)
    foot, top, x1, at = e.floor - 0.04, e.eaves, e.half, e.wide - 0.02
    z = deck(t, e, look.dark, seed)
    frame = look.dark if e.timber else BLACK.towards(look.paint, 0.4)
    steel = e.n >= 5
    d = 0.7
    band = top - 0.42
    slats = []
    v = foot + 0.02
    if decks == 1:
        slats = [(v + 0.185 * k, v + 0.185 * k + 0.178) for k in range(5)]
        rest = band - slats[-1][1]
        slats += [
            (slats[-1][1] + rest * f - 0.045, slats[-1][1] + rest * f + 0.045) for f in (0.5,)
        ]
    else:
        first, step, thick = (0.26, 0.215, 0.1) if not steel else (0.3, 0.24, 0.11)
        slats.append((v, v + first))
        v += first + (step - thick)
        while v + thick < band - 0.02:
            slats.append((v, v + thick))
            v += step
    n = {3: 6, 4: 6, 5: 8, 6: 10, 7: 12}[e.n]
    posts = [-x1 + 0.05 + (2 * x1 - 0.1) * k / n for k in range(n + 1)]
    with t.both_sides():
        for a, b in slats:
            for u0, u1 in ((-x1, -d), (d, x1)):
                t.box(
                    (u0, u1), (at - 0.05, at - 0.018), (a, b), look.paint.varied(rng, 0.07), 0.005
                )
            t.box((-d, d), (at - 0.018, at + 0.012), (a + 0.02, b + 0.01), look.paint.varied(rng, 0.05).shaded(1.05), 0.005)  # fmt: skip
        planks(t, "left", at, (-x1, x1), (band, top), 2, look.paint, seed + 2)
        t.box((-x1, x1), (at - 0.06, at + 0.012), (top - 0.05, top), frame, 0.006)
        t.box((-x1, x1), (at - 0.06, at + 0.012), (foot - 0.05, foot + 0.03), frame, 0.006)
        for u in posts:
            if abs(abs(u) - d) > 0.12:
                t.box(
                    (u - 0.04, u + 0.04), (at - 0.03, at + 0.022), (foot, band + 0.02), frame, 0.007
                )
        for u in (-d, d):
            t.box((u - 0.05, u + 0.05), (at - 0.03, at + 0.03), (foot, top - 0.02), frame, 0.007)
        for s in (-1, 1):
            t.sheet("side", ribbon([(s * (d - 0.06), foot + 0.06), (0.0, band - 0.06), ], [0.06, 0.06]), (at + 0.012, at + 0.026), frame)  # fmt: skip
        for a, b in ((posts[0], posts[1]), (posts[-1], posts[-2])):
            t.sheet("side", ribbon([(a, slats[4][1] if decks == 1 else band), (b, foot + 0.05)], [0.07, 0.07]), (at - 0.016, at + 0.006), frame)  # fmt: skip
        door_gear(t, (-d, d), (foot + 0.03, band - 0.03), at + 0.01, 1.2, IRONWORK)
    for w in (-1, 1):
        u = w * x1
        for a, b in slats:
            t.box(tuple(sorted((u - w * 0.04, u - w * 0.008))), (-at, at), (a, b), look.paint.varied(rng, 0.07), 0.005)  # fmt: skip
        end_wall(t, e, w, u - w * 0.004, look.paint, band, at)
        for y in (-at + 0.04, -0.45, 0.45, at - 0.04):
            t.box(tuple(sorted((u - w * 0.02, u + w * 0.05))), (y - 0.04, y + 0.04), (foot, top), frame, 0.007)  # fmt: skip
    t.box((-x1 + 0.06, x1 - 0.06), (-at + 0.07, at - 0.07), (band - 0.02, band), SOOTY)
    above = 0.0
    if decks > 1:
        level = (z + band) / 2 + 0.02
        t.box((-x1 + 0.05, x1 - 0.05), (-at + 0.05, at - 0.05), (level - 0.05, level), DECKING.shaded(0.8))  # fmt: skip
        with t.both_sides():
            t.box(
                (-x1, x1), (at - 0.055, at - 0.012), (level - 0.07, level + 0.05), look.dark, 0.006
            )
        above = level - (z + 0.5)
    roof(t, e, LEAD, seams=1.0, ribs=e.n == 6, seed=seed)
    left, right = (-x1 + 0.1, -d - 0.1), (d + 0.1, x1 - 0.1)
    for room in (left, right):
        named(t, look, e, at + 0.002, room, (band + top) / 2 - 0.02, 0.27, False)
    small_print(t, (f"No {look.number}", "LARGE" if e.n < 5 else "TARE 11 t"), at + 0.002, left[0], foot + 0.24, 0.07, look.print)  # fmt: skip
    medal(t, look.good, at + 0.03, 0.0, foot + 0.56 if decks == 1 else (foot + band) / 2 + 0.05, 0.46 if e.n < 6 or decks == 1 else 0.56, look.rim)  # fmt: skip
    return Bed(x1 - 0.12, at - 0.12, z + 0.5, z), above


# Casks, vats, jars and cylinders ---------------------------------------------------------------


def frame_deck(t: Train, e: Era, look: Look) -> float:
    return deck(t, e, look.dark, random.Random(look.good).randrange(99), e.wide - 0.06)


def round_name(t: Train, words: str, x: float, z: float, r: float, up: float, tall: float, ink: Paint, font: str, most: float) -> None:  # fmt: skip
    start = len(t.faces)
    written(t, words, r, x, z + up, tall, ink, font, most=most)
    cut_flat(t, start, 0.14)
    bent_to(t, start, z, r)


def great_casks(t: Train, e: Era, look: Look) -> None:
    """Two great casks lying along the wagon on cradles, staves in iron hoops, as wine went by rail in France for a hundred
    years, each with the name on its flank."""
    rng = random.Random(look.good)
    z0 = frame_deck(t, e, look)
    r = {3: 0.9, 4: 0.96, 5: 1.04}[e.n]
    long = e.half - 0.2
    wood = look.paint.towards(Paint((150, 98, 54), "matte"), 0.45).as_("matte")
    dark = look.dark.as_("matte")
    z = z0 + 0.16 + r
    for w in (-1, 1):
        a, b = sorted((w * 0.08, w * long))
        hoops = ((0.0, 0.07), (0.1, 0.05), (0.22, 0.05), (0.37, 0.05))
        cask(t, (a, 0, z), (b, 0, z), r, wood, wood.shaded(1.1), rng, IRONWORK, 30, 0.1, hoops, False, 0.012, 9)  # fmt: skip
        m = (a + b) / 2
        for u in (m - 0.72, m + 0.72) if e.n < 5 else (m - 1.0, m + 1.0):
            line = arc(0, z, r * 0.985, 208, 332, 12)
            t.sheet("front", [(-0.98 * r, z0), *line, (0.98 * r, z0)], (u - 0.08, u + 0.08), dark)
            with t.fine():
                ring = [(u, (r + 0.012) * math.cos(c), z + (r + 0.012) * math.sin(c)) for c in [math.radians(-30 + 240 * k / 16) for k in range(17)]]  # fmt: skip
                t.pipe(ring, 0.014, IRONWORK, 5, 0)
        t.turned((m, 0, z + r - 0.02), (m, 0, 9), [(0, 0.16), (0.08, 0.15), (0.1, 0.09), (0.16, 0.08), (0.17, 0)], IRONWORK, 14, caps=False)  # fmt: skip
        ink = look.ink if sum(look.ink.rgb) > 420 else CREAM
        round_name(
            t, look.name, m, z, r + 0.006, 0.2, 0.42, ink, "slab" if e.n < 5 else "roman", 1.3
        )
    for w in (-1, 1):
        u = w * (e.half - 0.08)
        t.box(tuple(sorted((u, u - w * 0.09))), (-0.5, 0.5), (z0, z0 + 0.5), dark, 0.01)
    side_name(t, look, e, look.dark, 1.6, e.wide - 0.06, "2 x 7000 l")


def vats(t: Train, e: Era, look: Look) -> None:
    """Three upright vats of staves under board lids on a flat, the name round each: how pickles, soy sauce and miso went."""
    rng = random.Random(look.good)
    z0 = frame_deck(t, e, look)
    n = 3
    step = 2 * (e.half - 0.1) / n
    r = min(step / 2 - 0.05, e.wide - 0.18)
    high = {3: 1.4, 4: 1.5, 5: 1.7}[e.n]
    wood = look.paint.towards(Paint((164, 112, 66), "matte"), 0.4).as_("matte")
    for k in range(n):
        x = -e.half + 0.1 + step * (k + 0.5)
        sides = 26
        wide = lambda h: r * (1 - 0.13 * h / high)
        tones = [wood.varied(rng, 0.09) for _ in range(sides)]
        with t.tinted(patches(0.3, 0.12, k * 3.1)):
            for i in range(sides):
                a, b = math.tau * i / sides, math.tau * (i + 1) / sides
                for h0, h1 in pairwise((0.0, high / 3, 2 * high / 3, high)):
                    p = [(x + wide(h) * math.cos(c), wide(h) * math.sin(c), z0 + 0.03 + h) for h, c in ((h0, a), (h0, b), (h1, b), (h1, a))]  # fmt: skip
                    t.face(p, tones[i], (math.cos((a + b) / 2), math.sin((a + b) / 2), 0.1))
        for h in (0.08, 0.34, 0.66 * high, high - 0.1):
            t.turned((x, 0, z0 + 0.03 + h), (x, 0, 9), [(-0.028, wide(h) + 0.002), (-0.028, wide(h) + 0.012), (0.028, wide(h) + 0.01), (0.028, wide(h))], IRONWORK, sides, caps=False)  # fmt: skip
        lid = z0 + 0.03 + high
        t.turned((x, 0, lid - 0.02), (x, 0, 9), [(0, wide(high) + 0.03), (0.06, wide(high) + 0.03), (0.06, 0)], wood.shaded(1.08), sides, caps=False)  # fmt: skip
        with t.fine():
            for j in range(-4, 5):
                y = j * wide(high) / 4.6
                half = math.sqrt(max(0.0, wide(high) ** 2 - y * y))
                t.face([(x - half, y - 0.004, lid + 0.042), (x + half, y - 0.004, lid + 0.042), (x + half, y + 0.004, lid + 0.042), (x - half, y + 0.004, lid + 0.042)], wood.shaded(0.4), (0, 0, 1))  # fmt: skip
        for y in (-0.42, 0.42):
            t.box((x - 0.7 * r, x + 0.7 * r), (y - 0.05, y + 0.05), (lid + 0.04, lid + 0.09), wood.shaded(0.8), 0.008)  # fmt: skip
        t.turned((x, 0, lid + 0.04), (x, 0, 9), [(0, 0.17), (0.05, 0.17), (0.06, 0.14), (0.06, 0)], IRONWORK, 14, caps=False)  # fmt: skip
        ink = look.ink if sum(look.ink.rgb) > 420 else CREAM
        for side, way in (("right", -1), ("left", 1)):
            start = len(t.faces)
            t.lettering(look.name, side, 0.0, (0.0, 0.0), 0.34, ink, "slab", min(1.05 * r, width_of(look.name, "slab", 0.34)), curves=3)  # fmt: skip
            level = z0 + 0.03 + 0.5 * high
            for i in range(start, len(t.faces)):
                points, paint, fine = t.faces[i]
                spots = []
                for p in points:
                    far = wide(0.5 * high + p.z) + 0.012
                    turn = p.x / far
                    spots.append(Vector((x + far * math.sin(turn), way * far * math.cos(turn), level + p.z)))  # fmt: skip
                t.faces[i] = (spots, paint, fine)
        with t.fine():
            for s in (-1, 1):
                t.tube((x - 0.6 * step + 0.1, s * 0.5, z0 + 0.02), (x, s * (wide(high) * 0.6), lid + 0.05), 0.011, IRONWORK, 5)  # fmt: skip
    side_name(t, look, e, look.dark, 1.6, e.wide - 0.06, "3 x 3000 l")


def jars(t: Train, e: Era, look: Look) -> None:
    """Twelve or so big stoneware jars of acid in two rows, held in a frame of beams and crossed irons, a walkway between them."""
    rng = random.Random(look.good)
    z0 = frame_deck(t, e, look)
    n = 5 if e.n == 3 else 6
    step = 2 * (e.half - 0.16) / n
    r = min(0.46, step / 2 - 0.03)
    high = 1.12
    ware = Paint((150, 104, 74), "gloss")
    rail = look.dark
    for k in range(n):
        for s in (-1, 1):
            x, y = -e.half + 0.16 + step * (k + 0.5), s * (e.wide - 0.24 - r)
            tone = ware.varied(rng, 0.14)
            t.turned((x, y, z0), (x, y, 9), [(0, 0.8 * r), (0.12, 0.93 * r), (0.45, r), (0.78, 0.96 * r), (0.96, 0.7 * r), (1.02, 0.52 * r), (high, 0.5 * r), (high, 0.56 * r), (high + 0.05, 0.56 * r), (high + 0.05, 0.3 * r), (high + 0.09, 0.26 * r), (high + 0.1, 0)], tone, 18, caps=False)  # fmt: skip
            with t.fine():
                t.turned((x, y, z0 + 0.3), (x, y, 9), [(0, 0.985 * r), (0.0, r * 0.995), (0.02, r * 1.0), (0.02, 0.985 * r)], tone.shaded(0.7), 18, caps=False)  # fmt: skip
    t.box(
        (-e.half + 0.1, e.half - 0.1), (-0.13, 0.13), (z0 + high - 0.02, z0 + high + 0.02), DECKING
    )
    top = z0 + 0.92
    with t.both_sides():
        y = e.wide - 0.16
        for v in (z0 + 0.42, top):
            t.box((-e.half + 0.06, e.half - 0.06), (y, y + 0.06), (v - 0.05, v + 0.05), rail, 0.01)
        for k in range(n // 2 + 1):
            u = -e.half + 0.1 + (2 * e.half - 0.2) * k / (n // 2)
            t.box((u - 0.05, u + 0.05), (y - 0.01, y + 0.075), (z0 - 0.02, top + 0.08), rail, 0.01)
        for k in range(n // 2):
            a = -e.half + 0.1 + (2 * e.half - 0.2) * k / (n // 2)
            b = -e.half + 0.1 + (2 * e.half - 0.2) * (k + 1) / (n // 2)
            for p, q in (((a, z0 + 0.42), (b, top)), ((a, top), (b, z0 + 0.42))):
                t.sheet("side", ribbon([p, q], [0.05, 0.05]), (y + 0.06, y + 0.07), rail)
    for w in (-1, 1):
        u = w * (e.half - 0.1)
        for y in (-e.wide + 0.16, 0.0, e.wide - 0.16):
            t.box((u - 0.05, u + 0.05), (y - 0.05, y + 0.05), (z0, top + 0.45), rail, 0.01)
        for v in (z0 + 0.42, top, top + 0.42):
            t.box(tuple(sorted((u, u + w * 0.05))), (-e.wide + 0.12, e.wide - 0.12), (v - 0.05, v + 0.05), rail, 0.01)  # fmt: skip
    sign_board(t, e.wide - 0.09, (-1.0, 1.0), (z0 + 0.03, z0 + 0.37), look.board or CREAM, look.ink, 0.02, 0.02)  # fmt: skip
    written(t, look.name, e.wide - 0.07, -0.18, z0 + 0.2, 0.21, look.ink, FONT[e.n], most=1.2)
    medal(t, look.good, e.wide - 0.08, e.half - 0.66, z0 + 0.5, 0.42, look.ink)
    side_name(t, look, e, look.dark, 1.6, e.wide - 0.06, "NO NAKED LIGHTS")


def cylinders(t: Train, e: Era, look: Look) -> None:
    """Three long cylinders of gas, two below and one on them, strapped to the frame, white at their ends."""
    z0 = frame_deck(t, e, look)
    r = 0.52 if e.n == 3 else 0.56
    x1 = e.half - 0.22
    white = Paint((228, 228, 222))
    paint = look.paint
    n = 5
    spots = [(-r - 0.03, z0 + 0.12 + r), (r + 0.03, z0 + 0.12 + r), (0.0, z0 + 0.12 + r + 1.76 * r)]
    for y, z in spots:
        cuts = [-x1 + 0.34 + (2 * x1 - 0.68) * k / n for k in range(n + 1)]
        with t.tinted(patches(0.6, 0.1, 5 * y + z)):
            for a, b in pairwise(cuts):
                t.turned((0, y, z), (1, y, z), [(a, r), (b, r)], paint, 30, caps=False)
        for w in (-1, 1):
            t.turned((0, y, z), (w, y, z), [(x1 - 0.34, r), (x1 - 0.18, 0.93 * r), (x1 - 0.06, 0.66 * r), (x1 - 0.01, 0.3 * r), (x1, 0)], white, 30, caps=False)  # fmt: skip
            t.turned((0, y, z), (w, y, z), [(x1 - 0.42, r + 0.004), (x1 - 0.34, r + 0.004)], white, 30, caps=False)  # fmt: skip
            t.turned((0, y, z), (w, y, z), [(x1 - 0.02, 0.07), (x1 + 0.07, 0.07), (x1 + 0.07, 0)], Paint((190, 152, 76), "metal"), 10, caps=False)  # fmt: skip
        for u in cuts[1:-1]:
            t.turned((0, y, z), (1, y, z), [(u - 0.03, r), (u - 0.03, r + 0.008), (u + 0.03, r + 0.008), (u + 0.03, r)], paint.shaded(0.84), 30, caps=False)  # fmt: skip
    for u in (-0.6 * x1, 0.0, 0.6 * x1):
        t.box((u - 0.09, u + 0.09), (-2 * r - 0.06, 2 * r + 0.06), (z0, z0 + 0.2), SOOTY, 0.01)
        loop = [(u, -2 * r - 0.05, z0 + 0.1), (u, -2 * r - 0.06, spots[0][1] + 0.1), (u, -r * 0.92, spots[2][1] + 0.62 * r), (u, -0.3 * r, spots[2][1] + r + 0.02), (u, 0.3 * r, spots[2][1] + r + 0.02), (u, r * 0.92, spots[2][1] + 0.62 * r), (u, 2 * r + 0.06, spots[0][1] + 0.1), (u, 2 * r + 0.05, z0 + 0.1)]  # fmt: skip
        t.bar(loop, 0.07, 0.014, IRONWORK, (1, 0, 0))
    round_flank(
        t,
        look.name,
        -0.35 * x1,
        spots[0][1],
        r,
        2 * r + 0.03 - r,
        0.42,
        CHALK,
        "slab" if e.n == 3 else "block",
    )
    round_flank(
        t,
        look.name,
        0.35 * x1,
        spots[0][1],
        r,
        2 * r + 0.03 - r,
        0.42,
        CHALK,
        "slab" if e.n == 3 else "block",
    )
    side_name(t, look, e, look.dark, 1.6, e.wide - 0.06, "PRESSURE 150 LB")


def round_flank(t: Train, words: str, x: float, z: float, r: float, out: float, tall: float, ink: Paint, font: str) -> None:  # fmt: skip
    """Words on the outer flanks of cylinders whose middles lie `out` from the wagon's."""
    start = len(t.faces)
    written(t, words, r + 0.006, x, z + 0.12, tall, ink, font)
    cut_flat(t, start, 0.12)
    done = []
    for points, paint, fine in t.faces[start:]:
        s = 1 if points[0].y > 0 else -1
        moved = []
        for p in points:
            turn, far = (p.z - z) / r, abs(p.y)
            moved.append(Vector((p.x, s * (out + far * math.cos(turn)), z + far * math.sin(turn))))
        done.append((moved, paint, fine))
    t.faces[start:] = done


# Vans on flats, sheets and decks of cars ---------------------------------------------------------


def removal_van(t: Train, e: Era, look: Look) -> None:
    """A removal van of the road, its shafts taken off, chained down on a flat: panels, a well, small front wheels."""
    z0 = frame_deck(t, e, look)
    red = Paint((150, 34, 32))
    half, wide, foot, top = 2.2 if e.n == 3 else 2.5, 1.02, z0 + 0.52, z0 + 2.3
    cream = Paint((232, 216, 176))
    with t.both_sides():
        plate(t, "left", wide, (-half, half), (foot, top), red, 4.0, 0.5, 0.06, 0.04)
        for v in (foot + 0.03, foot + 0.42, top - 0.42, top - 0.03):
            t.box((-half, half), (wide - 0.01, wide + 0.02), (v - 0.025, v + 0.025), cream, 0.004)
        for u in (-half + 0.03, half - 0.03):
            t.box((u - 0.03, u + 0.03), (wide - 0.01, wide + 0.02), (foot, top), cream, 0.004)
        t.sheet("side", [(-half + 0.9, foot), (half - 1.3, foot), (half - 1.45, foot - 0.26), (-half + 1.05, foot - 0.26)], (wide - 0.12, wide - 0.04), red.shaded(0.7))  # fmt: skip
        for u, r in ((-half + 0.48, 0.48), (half - 0.62, 0.36)):
            t.turned((u, wide - 0.16, z0 + r), (u, 9, z0 + r), [(0, r), (0.09, r), (0.09, r - 0.05), (0, r - 0.05)], IRONWORK, 22, closed=True)  # fmt: skip
            t.turned((u, wide - 0.16, z0 + r), (u, 9, z0 + r), [(0, 0.08), (0.13, 0.08), (0.13, 0)], cream, 10, caps=False)  # fmt: skip
            for k in range(10):
                a = math.tau * k / 10
                t.bar([(u, wide - 0.11, z0 + r), (u + (r - 0.04) * math.cos(a), wide - 0.11, z0 + r + (r - 0.04) * math.sin(a))], 0.05, 0.035, cream, (0, 1, 0))  # fmt: skip
            t.box((u + r + 0.02, u + r + 0.2), (wide - 0.2, wide - 0.02), (z0, z0 + 0.16), DECKING, 0.01)  # fmt: skip
        with t.fine():
            for u in (-half - 0.2, half + 0.2):
                t.tube((u, wide + 0.02, z0), (u * 0.86, wide - 0.1, foot + 0.1), 0.012, IRONWORK, 5)
    for w in (-1, 1):
        t.box(
            tuple(sorted((w * half, w * (half - 0.03)))),
            (-wide, wide),
            (foot, top),
            red.shaded(0.94),
        )
        for y in (-wide + 0.04, 0.0, wide - 0.04):
            t.box(tuple(sorted((w * half, w * (half + 0.02)))), (y - 0.03, y + 0.03), (foot, top), cream, 0.004)  # fmt: skip
    t.box((-half, half), (-wide, wide), (foot - 0.02, foot), SOOTY)
    small = Era(e.n, half, wide, 0, 0, (0, 0), 0, (0, 0), top + 0.02, 0.24)
    roof(t, small, Paint((206, 200, 182), "matte"), lip=0.05, seams=1.1)
    gold = look.ink
    written(t, look.name, wide + 0.002, -0.42, (foot + top) / 2 - 0.02, 0.42, gold, "clarendon" if e.n == 3 else "slab", 2 * half - 1.7, red.shaded(0.5))  # fmt: skip
    medal(t, look.good, wide, half - 0.66, (foot + top) / 2 - 0.02, 0.46, gold.shaded(0.8))
    written(t, "PACKED & STORED", wide + 0.022, 0.0, top - 0.22, 0.13, gold, "slab", curves=2)
    side_name(t, Look(look.good, "FURNITURE", look.paint, CHALK, None, look.number), e, look.dark, 1.8, e.wide - 0.06)  # fmt: skip


def sheeted(t: Train, e: Era, look: Look, high: float) -> None:
    """An open wagon heaped with bales under a tarpaulin roped down over a ridge, the name on the sheet and its picture."""
    rng = random.Random(look.good)
    open_wagon(t, e, look, high, True, named=False)
    peak = 0.78
    x1, wide = e.half - 0.04, e.wide + 0.02
    soft = lambda x, y: (
        high
        + 0.05
        + peak * (1 - (abs(y) / wide) ** 2.1) ** 0.72 * (0.8 + 0.2 * (1 - abs(x / x1) ** 5))
        if abs(y) < wide
        else high + 0.05
    )
    sheet = {"cotton": (96, 106, 104), "wool": (110, 104, 86), "hops": (82, 92, 66), "leather": (92, 80, 64), "flax": (84, 92, 108), "rubber": (74, 76, 72)}.get(look.good, (92, 96, 88))  # fmt: skip
    canvas = Paint(sheet, "matte")
    sheet_over(
        t, (-x1, x1), soft, wide, 0.3, canvas, rng, 4 if e.n == 3 else 5, step=0.2, folds=0.03
    )
    r = 0.44
    long = min(2.4, width_of(look.name, FONT[e.n], 0.44))
    level = 0.58 * wide
    for s in (-1, 1):
        start = len(t.faces)
        t.lettering(look.name, "top", 0.0, (-r - 0.1, 0.0), 0.44, Paint((226, 222, 204), "matte"), FONT[e.n], long, curves=2)  # fmt: skip
        x = long / 2 + 0.12
        flat = circle(x, 0.0, r, 28)
        t.picture(look.good, "top", flat, 0.0, (x - r, x + r, -r, r))
        cut_across(t, start, 0.13)
        for i in range(start, len(t.faces)):
            points, paint, fine = t.faces[i]
            spots = [Vector((-s * p.x, s * (level - p.y), 0)) for p in points]
            for p in spots:
                p.z = soft(p.x, p.y) + 0.045
            t.faces[i] = (spots, paint, fine)


def trailers(t: Train, e: Era, look: Look) -> None:
    """A lorry's trailer riding on a flat, chocked and held by its pin, painted all over with the good."""
    z0 = deck(t, e, BLACK, 3)
    x0, x1 = -e.half + 0.3, e.half - 0.35
    if e.n == 7:
        x0, x1 = -e.half + 0.35, e.half - 0.4
    wide, foot, top = 1.24, z0 + 0.98, z0 + 3.0 if e.n == 7 else z0 + 2.85
    paint, white = look.paint, Paint((226, 224, 216))
    main = white if sum(look.paint.rgb) > 330 else paint
    with t.both_sides():
        plate(t, "left", wide, (x0, x1), (foot, top), main, 2.0, 0.7, 0.05, 0.03)
        n = round((x1 - x0) / 0.62)
        for k in range(1, n):
            u = x0 + (x1 - x0) * k / n
            t.box((u - 0.012, u + 0.012), (wide - 0.004, wide + 0.006), (foot + 0.05, top - 0.06), main.shaded(0.9))  # fmt: skip
        for v in (foot + 0.04, top - 0.03):
            t.box((x0, x1), (wide - 0.05, wide + 0.012), (v - 0.045, v + 0.045), Paint((176, 178, 178), "metal"), 0.006)  # fmt: skip
        for u in (x0 + 0.03, x1 - 0.03):
            t.box((u - 0.03, u + 0.03), (wide - 0.05, wide + 0.012), (foot, top), Paint((176, 178, 178), "metal"), 0.006)  # fmt: skip
        for u in (x0 + 1.0, x0 + 2.1):
            for y in (0.68, 1.0):
                r = 0.47
                t.turned((u, y - 0.12, z0 + r), (u, 9, z0 + r), [(0, 0.5 * r), (0, 0.92 * r), (0.03, r), (0.2, r), (0.23, 0.92 * r), (0.23, 0.56 * r), (0.16, 0.5 * r), (0.2, 0.2 * r), (0.2, 0)], RUBBER, 20, caps=False)  # fmt: skip
            t.turned((u, 1.08, z0 + 0.47), (u, 9, z0 + 0.47), [(0, 0.25), (0.03, 0.22), (0.05, 0.1), (0.06, 0)], Paint((190, 188, 180), "metal"), 14, caps=False)  # fmt: skip
        t.box((x1 - 2.4, x1 - 2.28), (0.72, 0.84), (z0, foot), IRONWORK, 0.01)
        t.box((x1 - 2.46, x1 - 2.22), (0.66, 0.9), (z0, z0 + 0.04), IRONWORK, 0.006)
        with t.fine():
            for a, b in ((x1 - 1.4, x1 - 0.7), (x0 + 0.2, x0 + 0.7)):
                t.tube((a, 1.2, z0 + 0.02), (b, 0.9, foot), 0.012, IRONWORK, 5)
    for w, u in ((-1, x0), (1, x1)):
        t.box(tuple(sorted((u, u + w * 0.02))), (-wide + 0.03, wide - 0.03), (foot + 0.03, top - 0.03), main.shaded(0.96), 0.01)  # fmt: skip
    for y in (-0.6, 0.6):
        for v in (-0.28, 0.28):
            t.tube((x0 - 0.05, y + v, foot + 0.1), (x0 - 0.05, y + v, top - 0.1), 0.016, STEEL, 6)
    t.box(
        (x0, x1),
        (-wide + 0.02, wide - 0.02),
        (top - 0.02, top + 0.01),
        Paint((214, 214, 208), "matte"),
    )
    t.box((x0 + 0.1, x1 - 0.1), (-0.4, 0.4), (foot - 0.22, foot), SOOTY)
    t.box((x1 - 1.2, x1 - 0.6), (-0.4, 0.4), (z0, foot - 0.05), BLACK, 0.02)
    r = 0.76
    ink = look.ink if main is paint else (look.ink if sum(look.ink.rgb) < 400 else look.paint)
    named(t, Look(look.good, look.name, main, ink, None, look.number), e, wide + 0.006, (x0 + 0.5, x1 - 2 * r - 0.8), (foot + top) / 2, 0.95, False, "block", 0.9)  # fmt: skip
    medal(t, look.good, wide + 0.006, x1 - 0.5 - r, (foot + top) / 2, r, look.rim, 0.004, 0.07)
    if main is white:
        patch(t, wide + 0.006, (x0 + 0.1, x1 - 0.1), (foot + 0.16, foot + 0.3), look.paint, 0.001)
    small_print(t, (f"TRLR {look.number}", "GVW 32 t"), wide + 0.006, x0 + 0.2, foot + 0.46, 0.08, SOOTY if main is white else CHALK)  # fmt: skip


def car_flat(t: Train, e: Era, look: Look) -> tuple[Bed, list[float]]:
    """A wagon for motor cars: a plain flat in the 1920s, later two decks on slim posts with rails along them. Gives where the
    cars stand and how high each deck is."""
    seed = 7
    paint = look.paint
    if e.n == 4:
        z = deck(t, e, paint, seed)
        with t.both_sides():
            t.box((-e.half, e.half), (e.wide - 0.06, e.wide), (z, z + 0.14), paint, 0.01)
        side_name(t, look, e, paint, 2.0)
        return Bed(e.half - 0.05, e.wide - 0.1, z, z), [z + 0.005]
    z = e.floor - (0.0 if e.n < 7 else 0.18)
    upper = z + {5: 1.62, 6: 1.6, 7: 1.68}[e.n]
    steel = paint.shaded(0.9)
    for level in (z, upper):
        for y in (-0.66, 0.66):
            t.box((-e.half + 0.05, e.half - 0.05), (y - 0.26, y + 0.26), (level - 0.05, level), Paint((112, 110, 108), "iron"))  # fmt: skip
            with t.fine():
                for k in range(round(e.half * 2 / 0.4)):
                    u = -e.half + 0.2 + 0.4 * k
                    t.box(
                        (u - 0.012, u + 0.012),
                        (y - 0.25, y + 0.25),
                        (level, level + 0.008),
                        IRONWORK,
                    )
        for k in range(round(e.half) + 1):
            u = -e.half + 0.1 + (2 * e.half - 0.2) * k / round(e.half)
            t.box((u - 0.03, u + 0.03), (-e.wide + 0.05, e.wide - 0.05), (level - 0.1, level - 0.04), steel)  # fmt: skip
        with t.both_sides():
            t.box((-e.half + 0.03, e.half - 0.03), (e.wide - 0.07, e.wide), (level - 0.12, level + 0.06), paint, 0.01)  # fmt: skip
    n = {5: 5, 6: 6, 7: 7}[e.n]
    with t.both_sides():
        for k in range(n):
            u = (e.half - 0.12) * (2 * k / (n - 1) - 1)
            t.box((u - 0.04, u + 0.04), (e.wide - 0.06, e.wide - 0.005), (z, upper + 0.62), paint, 0.008)  # fmt: skip
            if k < n - 1:
                b = (e.half - 0.12) * (2 * (k + 1) / (n - 1) - 1)
                pair = ((u, z + 0.1), (b, upper - 0.14)) if k < (n - 1) / 2 else ((u, upper - 0.14), (b, z + 0.1))  # fmt: skip
                if e.n != 7 or k in (0, n - 2):
                    t.sheet("side", ribbon(list(pair), [0.05, 0.05]), (e.wide - 0.05, e.wide - 0.036), steel)  # fmt: skip
        for v in (upper + 0.3, upper + 0.6):
            t.tube(
                (-e.half + 0.1, e.wide - 0.03, v), (e.half - 0.1, e.wide - 0.03, v), 0.016, steel, 6
            )
        t.tube((-e.half + 0.1, e.wide - 0.03, z + 0.5), (e.half - 0.1, e.wide - 0.03, z + 0.5), 0.014, steel, 6)  # fmt: skip
    half = 1.5 if e.n == 5 else 2.1
    sign_board(t, e.wide, (-half, half), (upper - 0.17, upper + 0.17), SOOTY if e.n < 7 else paint.shaded(0.7), None, 0.02)  # fmt: skip
    written(t, look.name, e.wide + 0.02, -0.2, upper, 0.24, CHALK, FONT[e.n])
    small_print(t, (f"No {look.number}", "TARE 24 t"), e.wide + 0.003, -e.half + 0.3, z - 0.02, 0.055, CHALK)  # fmt: skip
    return Bed(e.half - 0.16, e.wide - 0.12, z, z), [z + 0.004, upper + 0.004]


def tank_flat(t: Train, e: Era, look: Look) -> Bed:
    """A heavy flat for tanks and guns: a bare deck, short stakes, chains and the name along its side."""
    z = deck(t, e, look.paint, 5)
    n = {3: 4, 4: 4, 5: 6, 6: 6, 7: 8}[e.n]
    with t.both_sides():
        for k in range(n):
            x = -e.half + 0.4 + (2 * e.half - 0.8) * k / (n - 1)
            t.box(
                (x - 0.05, x + 0.05),
                (e.wide - 0.06, e.wide + 0.03),
                (z - 0.18, z + 0.2),
                BLACK,
                0.01,
            )
    side_name(t, look, e, look.paint, (2 * e.half - 0.8) / (n - 1) - 0.2, 0.0, "LOAD 40 t")
    return Bed(e.half - 0.05, e.wide - 0.08, z, z)


def coil_flat(t: Train, e: Era, look: Look) -> Bed:
    """A flat with cradles for coils of steel; today's has a hood of three shells that slide over one another, half open here."""
    seed = 9
    paint = look.paint
    z = deck(t, e, paint, seed)
    with t.both_sides():
        t.box((-e.half + 0.1, e.half - 0.1), (0.72, 0.86), (z, z + 0.34), paint, 0.015)
        t.box((-e.half + 0.04, e.half - 0.04), (e.wide - 0.06, e.wide), (z - 0.02, z + 0.24), paint, 0.01)  # fmt: skip
    half = 1.7
    sign_board(t, e.wide, (-half, half), (z - 0.1, z + 0.26), look.board or paint.shaded(0.7), None, 0.02)  # fmt: skip
    written(t, look.name, e.wide + 0.02, 0.0, z + 0.08, 0.26, CHALK, FONT[e.n])
    if e.n < 7:
        return Bed(e.half - 0.3, 0.7, z, z)
    foot, top = z + 0.05, 3.55
    line = [(-e.wide + 0.02, foot), (-e.wide + 0.02, top - 0.75), (-0.62 * e.wide, top - 0.1), (0.0, top), (0.62 * e.wide, top - 0.1), (e.wide - 0.02, top - 0.75), (e.wide - 0.02, foot)]  # fmt: skip
    cloth = Paint((44, 78, 132))
    a, b = -e.half + 0.1, -0.35
    n = 9
    for k in range(n):
        u, v = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        for (y0, z0), (y1, z1) in pairwise(line):
            t.face([(u, y0, z0), (v, y0, z0), (v, y1, z1), (u, y1, z1)], cloth.shaded(0.96 + 0.05 * (k % 2)), (0, (y0 + y1) / 2, (z0 + z1) / 2 - 2.0))  # fmt: skip
        for (y0, z0), (y1, z1) in pairwise(line):
            grow = lambda y, h: (y * 1.012, h + (0.02 if h > 3 else 0))
            p, q = grow(y0, z0), grow(y1, z1)
            t.face([(v - 0.04, *p), (v + 0.04, *p), (v + 0.04, *q), (v - 0.04, *q)], cloth.shaded(0.84), (0, (y0 + y1) / 2, (z0 + z1) / 2 - 2.0))  # fmt: skip
    for u, w in ((a, -1), (b, 1)):
        t.face([(u, *p) for p in line], cloth.shaded(0.8), (w, 0, 0))
    z0 = (foot + top) / 2 - 0.25
    middle = (a + b) / 2
    for s in (-1, 1):
        flat = circle(middle, z0, 0.72, 36)
        side = "left" if s > 0 else "right"
        inner = circle(middle, z0, 0.66, 36)
        at = s * (e.wide - 0.002)
        for i in range(36):
            j = (i + 1) % 36
            t.face([(flat[i][0], at, flat[i][1]), (flat[j][0], at, flat[j][1]), (inner[j][0], at, inner[j][1]), (inner[i][0], at, inner[i][1])], CHALK, (0, s, 0))  # fmt: skip
        t.picture(look.good, side, inner, at, (middle - 0.66, middle + 0.66, z0 - 0.66, z0 + 0.66))
        t.lettering(look.name, side, at, (middle - 1.75, z0), 0.5, CHALK, "block", min(1.7, width_of(look.name, "block", 0.5)))  # fmt: skip
    return Bed((e.half - 0.15) / 2, 0.7, z, z, (e.half - 0.15) / 2)

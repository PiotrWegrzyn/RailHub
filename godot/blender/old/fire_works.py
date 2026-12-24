"""Works of fire taking half a cell: foundries, brick, tile and glass works and potteries, and the parts they share with the
crafts that make their things: what is nailed on a wall lies flat on it, heaps are heaps and glass cones round."""

import itertools
import math

import numpy as np
import old_art as o
from old import works_kit as kit

from railroads.ui.pixel.art import crafts, grand_fire, half_works, industry, parts

M = kit.M
FURNACE = (
    crafts.MOLTEN,
    crafts.WHITE_HOT,
    (255, 255, 235),
    (255, 200, 90),
    (255, 236, 176),
    (255, 200, 96),
    (255, 220, 120),
    (255, 220, 130),
    (255, 210, 110),
    (255, 214, 120),
    (214, 110, 48),
    industry.BRICK_GLOW,
    industry.GLASS_GLOW,
    industry.GLASS_HOT,
)
"""What glows: iron, glass and fire."""


@o.catches(crafts._craft_beam)
def _beam(p, a, b, start, end, wide, colour) -> None:
    """A bar on a wall lies flat on it."""
    foot, far = kit.spot(*a), kit.spot(*b)
    along = (far - foot) / (np.linalg.norm(far - foot) or 1.0)
    one, two = (kit.spot(*parts._on_wall(a, b, *q)) for q in (start, end))
    way = two - one
    long = np.linalg.norm(way)
    if long < 1e-6:
        return
    out = np.cross(along, kit.Z)
    over = np.cross(out, way) / long * float(wide) / M / 2
    o.note(
        "strip",
        at=[tuple(q) for q in (one - over, two - over, two + over, one + over)],
        n=tuple(out),
        wide=float(wide) / M,
        rgb=o.rgb(colour),
    )


@o.catches(crafts._craft_mound)
def _mound(p, x, y, half, tall, colour) -> None:
    dark = max(colour) < 90
    kit.made(
        kit.heap(
            kit.spot(x, y),
            half / (o.ROUND * M) * 1.08,
            tall / M,
            [c * k for c, k in zip(o.rgb(colour), (1.0, 0.95, 0.88), strict=True)],
            "coal" if dark else "earth",
            round(half * 10),
            lumps=9,
        )
    )


@o.catches(crafts._craft_cogwheel)
def _cogwheel(p, x, y, r, teeth=14) -> None:
    """A cast wheel standing on edge, its rim on the ground if it was drawn there."""
    at, big = kit.spot(x, y), r / M
    if at[2] < big:
        at = at + o.TOWARDS * (big - at[2]) / o.TOWARDS[2]
    kit.made(kit.cogwheel(at, np.array([0.3, -0.954, 0.0]), big, crafts.CAST_IRON, teeth))


VAULT = parts._vault


@o.catches(parts._vault)
def _vault(p, top, rise, roof, wall, ribs=(0.25, 0.5, 0.75), rib=None) -> None:
    """A vault with its iron ribs as thick as they were painted."""
    VAULT(p, top, rise, roof, wall, ribs=(), rib=rib)
    left, front, right, back = (kit.spot(*q) for q in top)
    high = rise / M
    colour = o.rgb(rib or roof)
    for t in ribs:
        near, far = left + (front - left) * t, back + (right - back) * t
        way = (front - left) / np.linalg.norm(front - left) * 0.14
        arc = [
            near + (far - near) * s + kit.Z * (high * math.sin(math.pi * s) + 0.05)
            for s in np.linspace(0, 1, 11)
        ]
        kit.made(
            o.Part(
                [a - way, a + way, b + way, b - way],
                colour,
                soft=True,
                out=kit.Z * 2 + (0, -0.1, 0),
            )
            for a, b in itertools.pairwise(arc)
        )


@o.catches(half_works.stack)
def _stack(p, f, u, v, tall, brick, band, rng, base=1.0) -> None:
    kit.made(
        kit.chimney(
            kit.spot(*f.at(u, v)),
            tall + 0.6,
            base,
            base * 0.62,
            brick,
            band,
            hoops=(0.3, 0.62, 0.86),
            hoop_paint=[c * 0.86 for c in band],
            hoop_wide=0.34,
            square=3.2,
            half=base + 0.45,
        )
    )


@o.catches(grand_fire._fire_siding)
def _siding(p, a, b) -> None:
    kit.track(kit.spot(*a), kit.spot(*b))


@o.catches(grand_fire._fire_narrow_gauge)
def _tramway(p, a, b) -> None:
    kit.track(kit.spot(*a), kit.spot(*b), 0.6, None, 0.6)


@o.catches(grand_fire._fire_crane_rail)
def _crane_rail(p, a, b) -> None:
    a, b = kit.spot(*a), kit.spot(*b)
    kit.track(a, b, 0.02, None, 0.9)


@o.catches(crafts._craft_bottle_kiln)
def _bottle_kiln(p, x, y, size=1.0, smoking=True) -> None:
    """A bottle kiln bound with hoops, sooted at its neck, a fire in its mouth."""
    at, brick = kit.spot(x, y), crafts.KILN_BRICK
    k = size / math.sqrt(2)
    belly = [(0, 2.8 * k), (1.6 * size, 2.95 * k), (3.4 * size, 2.75 * k), (5.2 * size, 2.0 * k)]
    neck = [(5.2 * size, 2.0 * k), (6.6 * size, 1.15 * k), (8.2 * size, 0.85 * k)]
    rim = [
        (8.2 * size, 0.85 * k),
        (8.2 * size, 0.98 * k),
        (8.6 * size, 0.98 * k),
        (8.6 * size, 0.7 * k),
    ]
    found = kit.lathe(at, belly, brick, "brick", 20)
    found += kit.lathe(at, neck, [c * 0.7 for c in brick], "brick", 20)
    found += kit.lathe(at, [*rim, (8.0 * size, 0.66 * k)], [c * 0.5 for c in brick], sides=20)
    found.append(kit.disc(at + kit.Z * 8.1 * size, 0.68 * k, (30, 25, 24), 20))
    for h in (1.0, 2.4, 3.8):
        r = np.interp(h, *zip(*((q / size, w) for q, w in belly), strict=True))
        found += kit.hoop(at, h * size, r, 0.17, (64, 60, 62), 20)
    out = np.array([0.35, -0.94, 0.0])
    found += kit.mouth(at + out * 2.86 * k, out, [c * 0.8 for c in brick], 0.8, 1.25, 1.0, 0.25)
    kit.made(found)


@o.catches(industry._glass_cone)
def _glass_cone(p, x, y, r, tall) -> None:
    """A cone of brick, round, sooted towards its open top, with the furnace mouth in a deep arch at its foot."""
    at, wide, high = kit.spot(x, y), r / (o.ROUND * M), tall / M
    shape = [(0, 1.0), (0.1, 0.97), (0.3, 0.82), (0.55, 0.6), (0.8, 0.42), (1.0, 0.32)]
    brick, soot = industry.GLASS_BRICK, industry.GLASS_SOOT
    body = [(h * high, w * wide) for h, w in shape]
    found = kit.lathe(at, body[:5], brick, "brick", 24)
    found += kit.lathe(at, body[4:], soot, "brick", 24)
    for h in (0.25, 0.45, 0.65):
        found += kit.hoop(
            at, h * high, wide * np.interp(h, *zip(*shape, strict=True)), 0.16, (58, 48, 46), 24
        )
    top = wide * 0.32
    lip = [
        (high - 0.05, top),
        (high - 0.05, top + 0.16),
        (high + 0.25, top + 0.16),
        (high + 0.25, top - 0.1),
    ]
    found += kit.lathe(at, [*lip, (high - 0.5, top - 0.14)], [c * 1.3 for c in soot], sides=24)
    found.append(kit.disc(at + kit.Z * (high - 0.45), top - 0.12, (30, 25, 25), 24))
    turn = math.radians(118)
    out = kit.ground(x + r * math.cos(turn), y + r / 2 * math.sin(turn)) - at
    out /= np.linalg.norm(out)
    found += kit.mouth(at + out * wide, out, brick, 1.5, 2.7)
    kit.made(found)
    industry._glass_gathers(p, *o.pinned(at + out * (wide + 0.4)))


PACKING = industry._glass_packing


@o.catches(industry._glass_packing)
def _packing(p, x, y, length, depth) -> None:
    """The show window's bottles and vases as they show from afar."""
    PACKING(p, x, y, length, depth)
    middle, long, deep, high = kit.spot(x, y), length / M, depth / M, 4.0
    corner = middle + (-long / 2, -deep / 2 - 0.16, 0)
    colours = (
        industry.GLASS_COBALT, industry.GLASS_RUBY, industry.GLASS_AMBER,
        industry.GLASS_GREEN, industry.GLASS_AQUA, industry.GLASS_SEA,
    )  # fmt: skip
    found = []
    for row, shelf in enumerate((1.75, 2.75)):
        for k in range(5):
            foot = corner + ((0.1 + 0.33 * (k + 0.5) / 5) * long, 0, high - shelf)
            tall = 0.62 + 0.18 * ((k + row) % 2)
            colour = colours[(k + 2 * row) % len(colours)]
            shape = [(0, 0.13), (0.3, 0.2), (0.62, 0.17), (0.8, 0.06), (1.0, 0.07)]
            found += [
                q
                for q in kit.lathe(foot, [(h * tall, w) for h, w in shape], colour, "paint", 8)
                if q.n @ o.TOWARDS > 0
            ]
    kit.made(found)


def _flower(at, along, size: float, colour) -> o.Part:
    up = kit.Z * size
    side = along * size
    return o.Part([at - up, at + side, at + up, at - side], colour, out=np.cross(along, kit.Z))


@o.catches(grand_fire._fire_tile_facade)
def _facade(p, a, b, length, drop) -> None:
    """White tiles, every other one with a blue flower, between blue corners."""
    parts._patch(p, a, b, (0, 1), drop, crafts.TILE_WHITE)
    foot, far = kit.spot(*a), kit.spot(*b)
    along, long = (far - foot) / np.linalg.norm(far - foot), np.linalg.norm(far - foot)
    d0, d1 = (d / M for d in drop)
    cols, rows = max(2, round(long / 0.6)), max(2, round((d1 - d0) / 0.6))
    kit.made(
        _flower(
            foot + along * long * (i + 0.5) / cols - kit.Z * (d0 + (d1 - d0) * (j + 0.5) / rows),
            along,
            0.14,
            crafts.COBALT,
        )
        for i in range(cols)
        for j in range(rows)
        if (i + j) % 2
    )
    rim = 0.3 * M / length
    for t in (rim, 1 - rim):
        crafts._craft_beam(p, a, b, (t, drop[0]), (t, drop[1]), 0.55 * M, crafts.COBALT)


@o.catches(crafts._craft_tile_panel)
def _panel(p, a, b, length, span, drop) -> None:
    """A sampler of painted tiles in a blue frame."""
    parts._patch(p, a, b, span, drop, crafts.COBALT)
    foot, far = kit.spot(*a), kit.spot(*b)
    long = np.linalg.norm(far - foot)
    along = (far - foot) / long
    s0, s1 = span[0] * long + 0.18, span[1] * long - 0.18
    d0, d1 = drop[0] / M + 0.18, drop[1] / M - 0.18
    out = np.cross(along, kit.Z)

    def at(s: float, d: float) -> np.ndarray:
        return foot + along * s - kit.Z * d

    found = [o.Part([at(s0, d1), at(s1, d1), at(s1, d0), at(s0, d0)], crafts.TILE_WHITE, out=out)]
    cols, rows = max(2, round((s1 - s0) / 0.6)), max(2, round((d1 - d0) / 0.6))
    for i in range(cols):
        for j in range(rows):
            middle = at(s0 + (s1 - s0) * (i + 0.5) / cols, d0 + (d1 - d0) * (j + 0.5) / rows)
            found.append(_flower(middle + out * 0.012, along, 0.25, crafts.COBALT))
            if (i + j) % 2:
                found.append(_flower(middle + out * 0.024, along, 0.12, crafts.TILE_WHITE))
    kit.made(found)


def lit_within(parts_: list) -> list:
    """Windows that the furnaces light from inside."""
    for part in parts_:
        low, high = part.at.min(axis=0), part.at.max(axis=0)
        tall, wide = high[2] - low[2], math.hypot(*(high - low)[:2])
        if (
            part.finish == "matte"
            and abs(part.n[2]) < 0.1
            and low[2] > 0.4
            and 0.7 < wide < 2.2 < tall < 7.0
            and any(
                kit.near(part.rgb, [c * k for c in lit], 7)
                for lit in (crafts.FURNACE_GLOW, industry.GLASS_GLOW)
                for k in (1.0, 0.95, 0.9, 0.85, 0.8, 0.765, 0.7)
            )
        ):
            part.finish, part.rgb = "glow", (200, 74, 30) if part.rgb[0] < 160 else (238, 124, 38)
    return parts_


@o.mends(
    "tile_works", "foundry", "big_potter", "big_tile_works", "big_foundry", "big_brickworks", "big_glassworks",
    "mega_foundry", "mega_glassworks", "mega_potter", "mega_tile_works", "mega_brickworks",
)  # fmt: skip
def _fired(name: str, parts_: list) -> list:
    kit.glow(parts_, *FURNACE)
    kit.cover(
        parts_, "brick", industry.BRICK_KILN, crafts.KILN_BRICK, grand_fire.STACK_BRICK, least=0.3
    )
    if name == "mega_potter":
        return kit.slim(parts_)
    return lit_within(parts_) if "foundry" in name or "glass" in name else parts_

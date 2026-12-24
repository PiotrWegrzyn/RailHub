"""Gasworks and power plants: crowns, shells and globes that are round, heaps of coal, and gas that burns blue."""

import itertools
import math

import numpy as np
import old_art as o
from old import works_kit as kit

from railroads.ui.pixel.art import gas_works, power_plants
from railroads.ui.pixel.art.painter import shade

M = kit.M


def _site(u: float, v: float, z: float = 0.0) -> np.ndarray:
    return kit.spot(*power_plants._pw_at(u, v, z))


@o.catches(gas_works._gas_dome)
def _dome(p, f, u, v, r, z, rise, colour, rings=9, sectors=36) -> None:
    """The crown of a gasholder in one smooth sheet with two seams round it."""
    at = kit.spot(*f.at(u, v, z))
    shape = [(rise * (1 - rho * rho), r * rho) for rho in (1.0, 0.8, 0.55, 0.28, 0.0)]
    found = kit.lathe(at, shape, colour, "metal", 28)
    for rho in (0.45, 0.78):
        lift = rise * (1 - rho * rho) + 0.02
        found += kit.lathe(
            at,
            [(lift, r * rho + 0.05), (lift + 0.01, r * rho - 0.05)],
            shade(colour, 0.8),
            sides=28,
        )
    kit.made(found)


HOOP = gas_works._gas_hoop


@o.catches(gas_works._gas_hoop)
def _hoop(p, f, u, v, r, z, wide, colour) -> None:
    """A seam round a round wall; the courses of brick are the wall's own."""
    if wide >= 0.05:
        kit.made(_front(f, u, v, r + 0.03, z - wide / 2, z + wide / 2, colour, 16))


def _front(f, u, v, r, z0, z1, colour, steps, finish="matte") -> list:
    """The half of a round wall that faces the viewer."""
    found = []
    ts = np.linspace(-0.27 * math.pi - math.pi / 2, 0.27 * math.pi, steps + 1)
    for a, b in itertools.pairwise(ts):
        spots = [(a, z0), (b, z0), (b, z1), (a, z1)]
        corners = [kit.spot(*f.at(u + r * math.cos(t), v + r * math.sin(t), z)) for t, z in spots]
        out = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0.0)
        found.append(o.Part(corners, colour, finish, soft=True, out=out))
    return found


@o.catches(gas_works._gas_heap)
def _gas_heap(p, f, u, v, ru, rv, high, colour, rng, glints, base=0.0) -> None:
    at = kit.spot(*f.at(u, v, base))
    finish = "coal" if max(colour) < 90 else "gravel"
    kit.made(kit.heap(at, ru, high, colour, finish, round(u * 7 + v), 8, glints, deep=rv))


@o.catches(power_plants._pw_heap)
def _heap(p, u, v, r, high, colour) -> None:
    finish = "coal" if max(colour) < 90 else "gravel"
    kit.made(kit.heap(_site(u, v), r, high, colour, finish, round(u * 7 + v), 12))


@o.catches(power_plants._pw_sphere)
def _sphere(p, centre, r, colour, gloss=0.35, rings=12) -> None:
    at = _site(*centre)
    turns = np.linspace(-math.pi / 2, math.pi / 2, 9)
    shape = [(r * math.sin(t), max(0.0, r * math.cos(t))) for t in turns]
    kit.made(kit.lathe(at, shape, colour, "paint", 20))


@o.catches(power_plants._pw_coal_cooling_tower)
def _cooling_tower(p, u, v, r, high, rng) -> None:
    """A shell of concrete waisted like the real ones, on crossed legs over its pond, open at its top."""
    at, legs = _site(u, v), 2.0
    waist, a = 0.76 * high, 0.6 * r
    c = waist / math.sqrt((r / a) ** 2 - 1)

    def girth(z: float) -> float:
        return a * math.sqrt(1 + ((z - waist) / c) ** 2)

    paint = power_plants.PW_COAL_TOWER
    found = kit.lathe(
        at, [(0.0, r + 1.4), (0.3, r + 1.4), (0.3, r + 1.1)], shade(paint, 0.78), sides=28
    )
    found.append(kit.disc(at + kit.Z * 0.24, r + 1.1, (58, 72, 76), 28, "glass"))
    found += kit.lathe(at, [(0.2, r - 1.0), (legs, girth(legs) - 1.0)], (34, 38, 40), sides=20)
    levels = np.linspace(legs, high, 10)
    found += kit.lathe(at, [(z, girth(z)) for z in levels], paint, "concrete", 32)
    lip = girth(high)
    found += kit.lathe(
        at, [(high - 1.5, girth(high - 1.5)), (high - 1.5, lip + 0.16), (high + 0.1, lip + 0.16), (high + 0.1, lip - 0.35)],
        shade(paint, 0.74), sides=32,
    )  # fmt: skip
    inner = [
        (high + 0.1, lip - 0.35),
        (high - 3.0, girth(high - 3) - 0.35),
        (high - 7.0, girth(high - 7) - 0.35),
    ]
    found += kit.lathe(at, inner[:2], shade(paint, 0.62), sides=32)
    found += kit.lathe(at, inner[1:], shade(paint, 0.34), sides=32)
    found.append(kit.disc(at + kit.Z * (high - 7.0), girth(high - 7), (28, 30, 32), 28))
    count = 18
    for k in range(count):
        t = 2 * math.pi * k / count
        if math.cos(t) - math.sin(t) < -0.3:
            continue
        head = at + (girth(legs) * math.cos(t), girth(legs) * math.sin(t), legs + 0.1)
        for side in (-0.16, 0.16):
            foot = at + (r * math.cos(t + side), r * math.sin(t + side), 0.3)
            found += kit.rod(foot, head, 0.17, shade(paint, 0.92), sides=4)
    for _ in range(22):
        t, top = rng.uniform(-0.72, 0.2) * math.pi, high - rng.uniform(1.4, 2.4)
        long, wide = rng.uniform(0.15, 0.55) * high, rng.uniform(0.05, 0.12)
        along = np.array([-math.sin(t), math.cos(t), 0.0]) * wide
        out = np.array([math.cos(t), math.sin(t), 0.0])
        stops = [top - long * k / 3 for k in range(4)]
        line = [at + out * (girth(z) + 0.05) + kit.Z * z for z in stops]
        tone = shade(paint, rng.uniform(0.74, 0.86))
        for k, (one, two) in enumerate(itertools.pairwise(line)):
            near, far = along * (1 - k / 3), along * (1 - (k + 1) / 3)
            found.append(o.Part([one - near, two - far, two + far, one + near], tone, out=out))
    kit.made(found)


FIRE = (gas_works.GAS_RETORT_GLOW, gas_works.GAS_WHITE_HEAT)
BLUE = (gas_works.GAS_FLAME, gas_works.GAS_FLAME_CORE)


def _slimmed(parts: list) -> list:
    """Without the far sides of what is as thin as a lattice's bars, which nobody ever sees."""
    return kit.without(
        parts, lambda q: q.n @ o.TOWARDS < -0.05 and min(np.sort(np.ptp(q.at, axis=0))[1:]) < 0.35
    )


@o.mends("gasworks", "big_gasworks", "mega_gasworks")
def _gas(name: str, parts: list) -> list:
    kit.glow(parts, *FIRE, *BLUE)
    kit.clad(parts, "brick", gas_works.GAS_TANK_BRICK, least=0.3)
    return _slimmed(parts)


@o.mends("power_plant", "gas_power_plant", "diesel_power_plant")
def _power(name: str, parts: list) -> list:
    kit.clad(parts, "brick", power_plants.PW_COAL_BRICK, least=0.6)
    return _slimmed(parts)

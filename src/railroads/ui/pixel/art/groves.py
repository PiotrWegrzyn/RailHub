"""What grows in rows in orchards and on plantations, every one a model of its own standing on the
ground (railroads.ui.pixel.groves): apple, orange, mulberry, cocoa and rubber trees, date palms
and banana plants, and the rows of vines on their trellis, hops on their poles, coffee bushes and
clipped tea, each drawn a stretch at a time, as long as the next stands from it along the row
(LONG), so the stretches of a row join.

Everything is measured in metres at the scale of the buildings (parts.METRE), like the fruit trees
of the gardens (railroads.ui.pixel.art.fillers), but fruit is drawn bigger than life so it can be
seen."""

import itertools
import math
import random
from collections.abc import Callable

import numpy as np
from PIL import Image

from railroads.ui.pixel.art.fillers import _fill_dome, _fill_foliage, _fill_hash, _fill_ppm
from railroads.ui.pixel.art.nature import PALM_TALL, Greens, Tree, _on_shadow, palm
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, drawn_at, fineness, shade
from railroads.ui.pixel.art.parts import METRE, SCALE, _bar
from railroads.ui.pixel.ground_palette import GROVES, ROW_TURNS
from railroads.ui.pixel.noise import noise

M = METRE
# How many of these metres an art pixel is across.
METRES = 1 / (METRE * SCALE)

# The way the rows run on the ground: along the edges of the hex on the upper right and the lower
# left.
ROW = (math.cos(ROW_TURNS[0]), math.sin(ROW_TURNS[0]))

BARK: RGB = (98, 76, 56)
GREY_BARK: RGB = (150, 140, 122)
POST: RGB = (142, 118, 88)
WIRE: RGB = (120, 118, 112)

APPLE: Greens = ((28, 50, 24), (58, 92, 38), (116, 148, 64))
ORANGE: Greens = ((20, 44, 24), (42, 82, 38), (92, 128, 56))
MULBERRY: Greens = ((40, 72, 24), (82, 128, 40), (150, 184, 78))
COCOA: Greens = ((24, 44, 22), (52, 84, 36), (104, 130, 56))
RUBBER: Greens = ((26, 50, 28), (54, 92, 46), (106, 142, 70))
DATE: Greens = ((46, 64, 42), (88, 110, 68), (150, 164, 108))
COFFEE: Greens = ((18, 42, 24), (38, 78, 38), (92, 128, 60))
TEA: Greens = ((28, 60, 26), (58, 108, 42), (112, 154, 64))
VINE: Greens = ((44, 70, 26), (86, 124, 44), (150, 174, 78))
HOP: Greens = ((36, 70, 28), (74, 122, 44), (136, 170, 72))
BANANA: Greens = ((30, 66, 30), (70, 128, 48), (142, 184, 84))

RED: RGB = (200, 44, 36)
RUSSET: RGB = (206, 96, 44)
YELLOW: RGB = (222, 196, 70)
ORANGES: RGB = (244, 142, 36)
CHERRY: RGB = (194, 40, 36)
GRAPES: RGB = (84, 44, 112)
CONES: RGB = (204, 222, 130)
DATES: tuple[RGB, RGB] = ((168, 92, 36), (206, 150, 58))
PODS: tuple[RGB, ...] = ((232, 178, 52), (220, 118, 38), (184, 52, 38), (150, 158, 60))


def _metres(draw: Callable[[], Sprite]) -> Sprite:
    """What `draw` draws in metres at the scale of the buildings, in art pixels."""
    with drawn_at(fineness() * SCALE):
        return draw()


def _fruit(
    rng: random.Random,
    middle: float,
    reach: tuple[float, float],
    many: int,
    size: float,
    colours: tuple[RGB, ...],
):
    """Hangs `many` fruits `size` metres round in `colours` over a crown reaching `reach` metres
    across and up from its middle, `middle` metres over the ground: each lit on its upper left and
    shaded like the leaves round it (the `extra` of fillers._fill_foliage)."""
    spots = []
    while len(spots) < many:
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if u * u + v * v < 0.86:
            spots.append((u, v, rng.choice(colours), rng.uniform(0.85, 1.15)))

    def hang(rgba, jj, ii, solid, lam) -> None:
        ppm = _fill_ppm()
        x, y = jj / ppm, ii / ppm
        for u, v, colour, grown in spots:
            cx, cy, r = u * reach[0], -middle + v * reach[1], size * grown
            near = np.hypot(x - cx, y - cy) < r
            if not near.any() or not solid[near].all():
                continue
            lit = 0.82 + 0.3 * np.clip((cx - x + cy - y)[near] / r + 0.35, -0.5, 1)
            tone = 0.78 + 0.34 * float(lam[near].mean())
            rgba[near, :3] = np.clip(np.asarray(colour) * (lit * tone)[:, None], 0, 255)

    return hang


def _crowned(
    look: int,
    greens: Greens,
    radius: float,
    stem: float,
    fruit: tuple[tuple[RGB, ...], int, float] | None,
    lumps: int = 12,
    squash: float = 0.85,
    half: float = 0.17,
    bark: RGB = BARK,
    lime: float = 0.0,
) -> Sprite:
    """A small broadleaved tree: a crown `radius` metres round heaped from `lumps` clumps of
    leaves, flattened by `squash`, on a trunk `half` a metre either side of its middle and `stem`
    metres high, limewashed up to `lime`, hung with `fruit` (its colours, how many and how big)."""
    rng = random.Random(look)
    radius *= rng.uniform(0.93, 1.07)
    middle = stem + radius * squash
    crown = _fill_dome(rng, radius, middle, lumps=lumps, squash=squash)
    hang = None
    if fruit is not None:
        colours, many, size = fruit
        hang = _fruit(rng, middle, (radius * 0.92, radius * 0.9 * squash), many, size, colours)
    trunk = (half, middle, bark, lime)
    tree = _fill_foliage(crown, greens, rng.randrange(1000), trunk=trunk, extra=hang)
    return tree


def apple_tree(look: int) -> Sprite:
    """An apple tree on its limewashed trunk, its crown hung with red, russet or yellow fruit."""
    colours = ((RED,), (RED, RUSSET), (YELLOW, RUSSET), (RED,))[look % 4]
    tree = _metres(
        lambda: _crowned(301 + look, APPLE, 3.9, 1.6, (colours, 40, 0.28), lime=1.1, half=0.24)
    )
    return _on_shadow(tree, 1.25)


def orange_tree(look: int) -> Sprite:
    """An orange tree, a dense dark ball of leaves nearly to the ground, dotted with oranges."""
    tree = _metres(
        lambda: _crowned(
            331 + look,
            ORANGE,
            3.2,
            0.8,
            ((ORANGES,), 34, 0.29),
            lumps=16,
            squash=0.95,
            lime=0.9,
            half=0.18,
        )
    )
    return _on_shadow(tree, 1.05)


def mulberry(look: int) -> Sprite:
    """A mulberry grown for silkworms: a thick short trunk lopped year after year to a knob, and
    a ball of big fresh leaves on the young shoots above it, with a few dark berries."""
    tree = _metres(
        lambda: _crowned(
            361 + look,
            MULBERRY,
            3.3,
            1.8,
            (((70, 28, 58),), 14, 0.22),
            lumps=15,
            squash=0.9,
            half=0.34,
            bark=(112, 92, 70),
        )
    )
    return _on_shadow(tree, 1.05)


def cocoa_tree(look: int) -> Sprite:
    """A cocoa tree: a broad low crown of big drooping leaves on a short pale trunk, with the pods
    in yellow, orange and red that cocoa bears straight on its trunk and boughs."""
    rng = random.Random(391 + look)

    def grown() -> Sprite:
        tree = _crowned(
            391 + look, COCOA, 3.9, 2.0, None, lumps=15, squash=0.6, half=0.16, bark=GREY_BARK
        )
        p = Painter(12, 12, (6, 10))
        for dx, up in ((-0.14, 0.55), (0.16, 1.0), (-0.16, 1.45), (0.14, 1.9)):
            _pod(p, dx, up, rng.choice(PODS))
        for _ in range(6):
            _pod(p, rng.uniform(-2.6, 2.6), rng.uniform(2.2, 3.0), rng.choice(PODS))
        return _laid_over(tree, p.sprite())

    return _on_shadow(_metres(grown), 1.25)


def _pod(p: Painter, x: float, up: float, colour: RGB) -> None:
    """A cocoa pod, twice its size, hanging `up` metres over the ground and `x` metres across."""
    half, long = 0.2 * M, 0.34 * M
    x, y = x * M, -up * M
    p.blob(x - half, y - long, x + half, y + long, shade(colour, 0.72))
    p.blob(x - half, y - long, x + half * 0.5, y + long * 0.8, colour)
    p.blob(x - half * 0.7, y - long * 0.6, x - half * 0.1, y, shade(colour, 1.3))


def rubber_tree(look: int) -> Sprite:
    """A rubber tree: a straight smooth pale trunk with a slanting cut where it is tapped and a
    cup of white latex under it, and a high crown of glossy leaves."""

    def grown() -> Sprite:
        tree = _crowned(
            421 + look,
            RUBBER,
            3.7,
            6.4,
            None,
            lumps=13,
            squash=0.85,
            half=0.19,
            bark=(172, 162, 144),
        )
        p = Painter(4, 8, (2, 6))
        _bar(p, (-0.2 * M, -1.75 * M), (0.2 * M, -1.35 * M), 0.12 * M, (112, 84, 60))
        _bar(p, (0.16 * M, -1.35 * M), (0.1 * M, -1.0 * M), 0.07 * M, (236, 232, 220))
        p.blob(-0.1 * M, -1.1 * M, 0.34 * M, -0.72 * M, (146, 92, 60))
        p.blob(-0.04 * M, -1.1 * M, 0.28 * M, -0.92 * M, (244, 240, 228))
        return _laid_over(tree, p.sprite())

    return _on_shadow(_metres(grown), 1.2)


def date_palm(look: int) -> Sprite:
    """A date palm: a tall trunk rough with the stumps of old fronds under a crown of stiff
    grey-green ones, and bunches of amber dates hanging under it."""
    tree = Tree((1.85, 2.05, 1.95)[look % 3], DATE, 451 + look)
    return _on_shadow(palm(tree, DATES, PALM_TALL * 0.9, 9), tree.radius * 0.8)


def banana_plant(look: int) -> Sprite:
    """A banana plant: a thick stem of wrapped leaf stalks, great torn leaves rising out of its
    top and arching over, and a bunch of bananas hanging from its heart over a purple flower,
    with a young plant springing up at its foot."""
    rng = random.Random(481 + look)

    def grown() -> Sprite:
        p = Painter(16, 18, (8, 14))
        side = (-1, 1, 1)[look % 3]
        _banana_leaves(p, rng, (-side * 1.3, -0.2), 0.8, 2.0, 6)
        tall = rng.uniform(2.7, 3.1)
        _bar(p, (0, 0.05 * M), (0.04 * M, -tall * M), 0.56 * M, (122, 130, 72))
        _bar(p, (0.15 * M, 0.05 * M), (0.17 * M, -tall * M), 0.24 * M, (82, 88, 50))
        for k in range(4):
            up = tall * (0.12 + 0.2 * k)
            _bar(p, (-0.26 * M, -up * M), (0.04 * M, -(up + 0.4) * M), 0.08 * M, (134, 100, 60))
        _banana_leaves(p, rng, (0.04, 0.0), tall, 4.9, 11, lambda: _bananas(p, 0.55 * side, tall))
        return p.sprite()

    return _on_shadow(_metres(grown), 1.15)


def _banana_leaves(
    p: Painter,
    rng: random.Random,
    foot: tuple[float, float],
    up: float,
    long: float,
    many: int,
    heart: Callable[[], None] = lambda: None,
) -> None:
    """The crown of a banana plant standing at `foot`, in metres across and down the ground:
    `many` paddle leaves about `long` metres long springing from `up` metres over it, the young
    ones upright and the old ones arching over to hang, each lit along the half of its blade
    towards the light and dark along the other, its edge torn into strips. What hangs from its
    `heart` is drawn before the leaves nearest the viewer, which stand aside to show it."""
    leaves = []
    start = rng.uniform(0, math.tau)
    for n in range(many):
        turn = start + math.tau * (n + rng.uniform(-0.2, 0.2)) / many
        old = rng.uniform(0.75, 1.0) if n % 2 else rng.uniform(0.3, 0.55)
        leaves.append((math.sin(turn), math.cos(turn), old, long * rng.uniform(0.85, 1.05)))
    shown = False
    for down, aside, old, reach in sorted(leaves):
        if down > 0.25 and not shown:
            heart()
            shown = True
        if down > 0.8 and abs(aside) < 0.6:
            aside = math.copysign(0.75, aside)
            down = 0.66

        def at(t: float, reach=reach, aside=aside, down=down, old=old) -> tuple[float, float]:
            out = reach * t * (0.35 + 0.5 * old)
            high = up + reach * ((1.35 - 0.25 * old) * t - (0.25 + 1.25 * old) * t * t)
            return foot[0] + out * aside, (foot[1] + out * down) / 2 - high

        steps = 10
        rib = [at(0.05 + 0.95 * k / steps) for k in range(steps + 1)]
        light = 0.52 - 0.3 * aside - 0.12 * down + 0.12 * (1 - old) + rng.uniform(-0.05, 0.05)
        for half in (1, -1):
            for k, ((x0, y0), (x1, y1)) in enumerate(itertools.pairwise(rib)):
                t = (k + 0.5) / steps
                wide = 0.16 * reach * min(1.0, 4 * t) * math.sqrt(max(1 - t**3, 0.0))
                dx, dy = x1 - x0, y1 - y0
                length = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / length * wide * half, dx / length * wide * half + 0.12 * wide
                torn = rng.uniform(0.6, 0.85) if rng.random() < 0.28 else 1.0
                blade = [(x0, y0), (x1, y1), (x1 + nx * torn, y1 + ny * torn), (x0 + nx, y0 + ny)]
                facing = 0.15 if nx + ny < 0 else -0.15
                colour = _toned(BANANA, light + facing + rng.uniform(-0.06, 0.06))
                p.polygon([(a * M, b * M) for a, b in blade], colour)
        for (x0, y0), (x1, y1) in itertools.pairwise(rib):
            _bar(p, (x0 * M, y0 * M), (x1 * M, y1 * M), 0.08 * M, _toned(BANANA, light + 0.42))
    if not shown:
        heart()


def _bananas(p: Painter, x: float, up: float) -> None:
    """A bunch of bananas hanging `x` metres aside from `up` metres over the ground: hands of
    yellow fingers round its stalk, and the purple flower at its end."""
    m = M
    _bar(p, (0, -up * m), (x * m, -(up - 0.15) * m), 0.1 * m, (112, 130, 66))
    _bar(p, (x * m, -(up - 0.15) * m), (x * m, -(up - 1.75) * m), 0.08 * m, (112, 130, 66))
    for k in range(4):
        y = -(up - 0.35 - 0.27 * k) * m
        wide = (0.42 - 0.05 * k) * m
        for n in range(5):
            dx = (n / 2 - 1) * wide + x * m
            tone = 1.08 - 0.09 * n
            p.blob(
                dx - 0.1 * m, y - 0.14 * m, dx + 0.1 * m, y + 0.2 * m, shade((232, 200, 62), tone)
            )
    y = -(up - 1.75) * m
    p.blob(x * m - 0.16 * m, y - 0.1 * m, x * m + 0.16 * m, y + 0.34 * m, (112, 40, 74))


def _toned(greens: Greens, light: float) -> RGB:
    """The colour `light` of the way, 0 to 1, from the darkest of `greens` to the lightest."""
    share = min(max(light, 0.0), 1.0) * 2
    low, high = greens[:2] if share < 1 else greens[1:]
    part = share if share < 1 else share - 1
    r, g, b = (round(a + (c - a) * part) for a, c in zip(low, high, strict=True))
    return r, g, b


# How long a stretch of each kind of row is, in metres, as far as the next stands from it, and how
# far past its end each runs on, under the next.
LONG = {grove.plant: grove.gap * METRES for grove in GROVES.values()}
LAP = 0.2


def _by_row(along: float, up: float = 0.0, out: float = 0.0) -> Point:
    """Painter units of the point `along` metres down a row from its stretch's middle, `out`
    metres aside from it towards the viewer and `up` metres over the ground."""
    x = along * ROW[0] - out * ROW[1]
    y = along * ROW[1] + out * ROW[0]
    return x * M, (y / 2 - up) * M


def _row_lumps(
    rng: random.Random, long: float, step: float, size: float, up: float, loose: float = 0.1
) -> list[tuple[float, float, float, float]]:
    """Clumps of leaves every `step` metres along a stretch of a row, about `size` metres round
    with their middles `up` metres over the ground, `loose` of their size out of line."""
    many = max(1, round(long / step))
    lumps = []
    for n in range(many + 1):
        along = -long / 2 + long * n / many
        out = rng.uniform(-loose, loose) * size
        x, y = along * ROW[0] - out * ROW[1], along * ROW[1] + out * ROW[0]
        lumps.append((x, y, up + rng.uniform(-loose, loose) * size, size * rng.uniform(0.9, 1.1)))
    return lumps


def tea_row(look: int) -> Sprite:
    """A stretch of a row of tea, its bushes plucked flat and grown together into a low hedge,
    flushed with pale young leaves on top; now and then a picker stands behind it with a basket
    on her back."""
    rng = random.Random(511 + look)
    long = LONG["tea_row"] + 2 * LAP

    def grown() -> Sprite:
        lumps = []
        for out, up in ((-0.62, 0.78), (0.0, 0.88), (0.62, 0.72)):
            for x, y, z, r in _row_lumps(rng, long, 0.62, 0.74, up, 0.07):
                lumps.append((x - out * ROW[1], y + out * ROW[0], z, r))

        def flush(rgba, jj, ii, solid, lam) -> None:
            ppm = _fill_ppm()
            fresh = solid & (lam > 0.5)
            speck = _fill_hash(jj / 2, ii / 2, 7 + look)[fresh]
            share = np.clip((lam[fresh] - 0.5) * 1.7, 0, 0.8) * (0.55 + 0.6 * speck)
            young = np.asarray((176, 204, 98), np.float32)
            rgba[fresh, :3] += (young - rgba[fresh, :3]) * share[:, None]
            rows = noise(jj / ppm, ii / ppm, 0.5, 13) - 0.5
            rgba[solid, :3] *= (1 + 0.14 * rows[solid])[:, None]

        return _fill_foliage(lumps, TEA, 520 + look, grain=0.22, ragged=0.12, extra=flush)

    return _metres(grown)


def coffee_row(look: int) -> Sprite:
    """A stretch of a row of coffee: glossy dark bushes shoulder to shoulder, strung along their
    boughs with red cherries."""
    rng = random.Random(541 + look)
    long = LONG["coffee_row"]

    def grown() -> Sprite:
        lumps = []
        for x, y, z, r in _row_lumps(rng, long - 1.2, 2.2, 1.12, 1.25, 0.08):
            lumps += [(x, y, z, r)]
            for _ in range(5):
                a = rng.uniform(0, math.tau)
                up = rng.uniform(-0.5, 0.75)
                lumps.append(
                    (
                        x + 0.62 * math.cos(a),
                        y + 0.62 * math.sin(a),
                        z + up,
                        r * rng.uniform(0.5, 0.7),
                    )
                )
        spots = [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(46)]

        def cherries(rgba, jj, ii, solid, lam) -> None:
            ppm = _fill_ppm()
            for u, v in spots:
                along = u * long / 2
                cx, cy = along * ROW[0], along * ROW[1] / 2 - 1.25 + v * 1.1
                near = np.hypot(jj / ppm - cx, ii / ppm - cy) < 0.17
                if near.any() and solid[near].all():
                    tone = 0.7 + 0.5 * float(lam[near].mean())
                    rgba[near, :3] = np.clip(np.asarray(CHERRY) * tone, 0, 255)

        return _fill_foliage(lumps, COFFEE, 550 + look, grain=0.26, ragged=0.2, extra=cherries)

    return _metres(grown)


def vine_row(look: int) -> Sprite:
    """A stretch of a row of vines: gnarled stems up to wires strung between posts, their leaves
    trained along them, and bunches of dark grapes hanging under the leaves."""
    rng = random.Random(571 + look)
    long = LONG["vine_row"]

    def grown() -> Sprite:
        p = Painter(16, 12, (8, 8))
        post = -long / 2 + 0.3
        for up in (1.0, 1.75):
            _bar(p, _by_row(-long / 2 - LAP, up), _by_row(long / 2 + LAP, up), 0.05 * M, WIRE)
        _bar(p, _by_row(post), _by_row(post, 2.05), 0.16 * M, POST)
        _bar(p, _by_row(post + 0.05), _by_row(post + 0.05, 2.05), 0.06 * M, shade(POST, 0.7))
        for k in range(4):
            along = -long / 2 + long * (k + 0.5) / 4
            _bar(p, _by_row(along - 0.1), _by_row(along + 0.08, 0.55), 0.14 * M, BARK)
            _bar(p, _by_row(along + 0.08, 0.55), _by_row(along - 0.04, 1.1), 0.11 * M, BARK)
        lumps = _row_lumps(rng, long, 0.5, 0.5, 1.35, 0.3)
        lumps += _row_lumps(rng, long, 0.62, 0.4, 1.8, 0.4)
        leaves = _fill_foliage(lumps, VINE, 580 + look, grain=0.2, ragged=0.4)
        row = _laid_over(p.sprite(), leaves)
        q = Painter(16, 12, (8, 8))
        for k in range(6):
            along = -long / 2 + long * (k + rng.uniform(0.25, 0.75)) / 6
            _bunch(q, _by_row(along, rng.uniform(0.95, 1.2), 0.3))
        return _laid_over(row, q.sprite())

    return _metres(grown)


def _bunch(p: Painter, at: Point) -> None:
    """A bunch of grapes hanging from `at`, bigger than life."""
    x, y = at
    for row, many in enumerate((3, 3, 2, 1)):
        for n in range(many):
            cx = x + (n - (many - 1) / 2) * 0.17 * M
            cy = y + row * 0.14 * M
            r = 0.105 * M
            tone = 1.25 - 0.22 * n - 0.06 * row
            p.blob(cx - r, cy - r, cx + r, cy + r, shade(GRAPES, tone))


def hop_row(look: int) -> Sprite:
    """A stretch of a row of hops: a tall pole and the wires strung along the poles' tops, and from
    every plant two bines trained up strings that lean apart, thin at their feet and grown together
    under the wires into a green curtain hung all over with pale cones."""
    rng = random.Random(601 + look)
    long = LONG["hop_row"]
    tall, hills = 6.0, 5

    def grown() -> Sprite:
        p = Painter(20, 20, (10, 16))
        pole = -long / 2 + long * 0.1
        for up, out in ((tall, 0.0), (tall - 0.25, 0.14)):
            _bar(
                p,
                _by_row(-long / 2 - LAP, up, out),
                _by_row(long / 2 + LAP, up, out),
                0.06 * M,
                WIRE,
            )
        _bar(p, _by_row(pole), _by_row(pole, tall + 0.4), 0.24 * M, POST)
        _bar(p, _by_row(pole + 0.07), _by_row(pole + 0.07, tall + 0.4), 0.08 * M, shade(POST, 0.7))
        lumps = []
        apart = long / hills
        for hill in range(hills):
            foot = -long / 2 + apart * (hill + 0.5)
            lumps.append((foot * ROW[0], foot * ROW[1], 0.35, 0.42))
            for side in (-1, 1):
                reach = side * apart * rng.uniform(0.2, 0.3)
                top = _by_row(foot + reach, tall)
                _bar(p, _by_row(foot), top, 0.05 * M, (186, 170, 130))
                for n in range(12):
                    t = (n + rng.uniform(0.2, 0.8)) / 12
                    along = foot + reach * t + rng.uniform(-0.12, 0.12)
                    out = rng.uniform(-0.16, 0.16)
                    size = (0.34 + 0.36 * t**0.8) * rng.uniform(0.85, 1.2)
                    x, y = along * ROW[0] - out * ROW[1], along * ROW[1] + out * ROW[0]
                    lumps.append((x, y, 0.3 + (tall - 0.45) * t, size))
        spots = [(rng.uniform(-1, 1), 1 - 0.85 * rng.random() ** 1.6) for _ in range(300)]

        def cones(rgba, jj, ii, solid, lam) -> None:
            ppm = _fill_ppm()
            for u, v in spots:
                along = u * long / 2
                cx, cy = along * ROW[0], along * ROW[1] / 2 - v * tall
                near = np.hypot((jj / ppm - cx) / 0.11, (ii / ppm - cy) / 0.19) < 1
                if near.any() and solid[near].all():
                    lit = 0.74 + 0.36 * float(lam[near].mean()) + 0.5 * (cx - jj[near] / ppm)
                    rgba[near, :3] = np.clip(np.asarray(CONES) * lit[:, None], 0, 255)

        bines = _fill_foliage(lumps, HOP, 610 + look, grain=0.22, ragged=0.42, extra=cones)
        return _laid_over(p.sprite(), bines)

    return _metres(grown)


def _laid_over(under: Sprite, over: Sprite) -> Sprite:
    """`over` laid on `under`, foot to foot, on a canvas holding both."""
    (ux, uy), (ox, oy) = under.anchor, over.anchor
    left, top = max(ux, ox), max(uy, oy)
    right = max(under.image.width - ux, over.image.width - ox)
    below = max(under.image.height - uy, over.image.height - oy)
    picture = Image.new("RGBA", (left + right, top + below), (0, 0, 0, 0))
    picture.alpha_composite(under.image, (left - ux, top - uy))
    picture.alpha_composite(over.image, (left - ox, top - oy))
    return Sprite(picture, (left, top))


# Every plant of the groves by the name its sprites start with, with how many looks it has.
GROVE_PLANTS: dict[str, tuple[Callable[[int], Sprite], int]] = {
    "apple_tree": (apple_tree, 4),
    "orange_tree": (orange_tree, 3),
    "mulberry": (mulberry, 3),
    "cocoa_tree": (cocoa_tree, 3),
    "rubber_tree": (rubber_tree, 3),
    "date_palm": (date_palm, 3),
    "banana_plant": (banana_plant, 3),
    "vine_row": (vine_row, 3),
    "hop_row": (hop_row, 3),
    "coffee_row": (coffee_row, 3),
    "tea_row": (tea_row, 3),
}

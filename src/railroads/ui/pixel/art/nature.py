"""Trees and rocks. The trees of the woods (railroads.ui.pixel.woods) and those standing alone are
the same model trees, made as a model railway's are: broadleaved crowns heaped from clumps of
matte leaves, spruces of whorl on whorl of drooping boughs, flat-topped acacias, the deep green
giants of the jungle and palms, each on its trunk and its own soft shadow."""

import itertools
import math
import random
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from railroads.ui.pixel.art.fillers import _fill_dome, _fill_foliage
from railroads.ui.pixel.art.painter import (
    RGB,
    ROCK,
    Painter,
    Sprite,
    drawn_at,
    fineness,
    shade,
)
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.noise import noise

type Greens = tuple[RGB, RGB, RGB]


def rocks() -> Sprite:
    p = Painter(14, 10, (7, 7))
    p.shadow(5, 1.5)
    p.polygon([(-6, 1), (-4, -4), (0, -6), (3, -2), (2, 1)], ROCK, shade(ROCK, 0.55))
    p.polygon([(-4, -4), (0, -6), (-1, -2)], shade(ROCK, 1.25))
    p.polygon([(1, 1), (3, -3), (6, -1), (5, 2)], shade(ROCK, 0.9), shade(ROCK, 0.5))
    return p.sprite()


# The greens of the trees, from shaded to lit: of each kind in the plain of its woods, and darker
# and more golden ones standing among them.
LEAFY: Greens = ((36, 56, 28), (72, 100, 46), (124, 150, 72))
LEAFY_DARK: Greens = ((26, 48, 30), (56, 86, 48), (98, 130, 72))
LEAFY_GOLDEN: Greens = ((46, 60, 24), (92, 112, 44), (150, 164, 74))
SPRUCE: Greens = ((22, 40, 32), (44, 70, 50), (82, 112, 76))
SPRUCE_DARK: Greens = ((18, 36, 34), (34, 60, 50), (66, 98, 78))
JUNGLE: Greens = ((18, 42, 26), (44, 88, 46), (98, 146, 68))
JUNGLE_PALE: Greens = ((32, 52, 24), (74, 110, 46), (134, 164, 76))
ACACIA: Greens = ((52, 58, 26), (102, 110, 46), (158, 160, 78))
PALM: Greens = ((36, 66, 30), (74, 118, 48), (134, 168, 76))

BARK: RGB = (88, 66, 46)
GREY_BARK: RGB = (104, 92, 76)


@dataclass(frozen=True)
class Tree:
    """One look of a kind of tree: how many art pixels round its crown is, or as much as a
    broadleaved crown as big as it is, its greens, and what its leaves and boughs are picked by."""

    radius: float
    greens: Greens
    seed: int


# How many of the buildings' metres an art pixel is across.
METRES = 1 / (METRE * SCALE)

# How big the trees of the woods are: the radius of the crown of a young tree, a grown one and an
# old one (railroads.ui.pixel.woods picks each by the age of its stand). They are measured by the
# houses, as the trees of the parks and gardens are: a grown broadleaved tree stands as high as a
# house and a grown spruce a third higher.
YOUNG, GROWN, OLD = 1.15, 1.55, 2.0

# Every look of each kind of tree, the sprites named by their kind and place here.
TREES: dict[str, tuple[Tree, ...]] = {
    "leafy": tuple(
        Tree(radius, greens, 11 + 7 * n)
        for n, (radius, greens) in enumerate(
            (radius, greens)
            for radius in (YOUNG, GROWN, OLD)
            for greens in (LEAFY, LEAFY, LEAFY_DARK, LEAFY_GOLDEN)
        )
    ),
    "pine": tuple(
        Tree(radius, greens, 5 + 9 * n)
        for n, (radius, greens) in enumerate(
            (radius, greens)
            for radius in (YOUNG, GROWN, OLD)
            for greens in (SPRUCE, SPRUCE, SPRUCE_DARK)
        )
    ),
    "acacia": tuple(Tree(radius, ACACIA, 3 + n) for n, radius in enumerate((YOUNG, GROWN, OLD))),
    "jungle": tuple(
        Tree(radius, greens, 31 + 5 * n)
        for n, (radius, greens) in enumerate(
            (radius, greens)
            for radius in (YOUNG, GROWN, OLD)
            for greens in (JUNGLE, JUNGLE, JUNGLE_PALE)
        )
    ),
    "palm": tuple(Tree(radius, PALM, 8 + n) for n, radius in enumerate((YOUNG, GROWN, OLD))),
}


def woods_tree(kind: str, look: int) -> Sprite:
    """A tree of the woods in one of its kind's looks (TREES), on its shadow."""
    return grown_tree(kind, TREES[kind][look])


def stand_tree(p: Painter, x: float, y: float, draw: Callable[[], Sprite]) -> None:
    """Stands what `draw` draws in art pixels, such as a tree of the map, on (x, y) of a building's
    picture, as big there as it is on the map."""
    k = fineness()
    with drawn_at(k / SCALE):
        tree = draw()
    dx = round(p.anchor[0] + x * k) - tree.anchor[0]
    dy = round(p.anchor[1] + y * k) - tree.anchor[1]
    image = tree.image
    if dx < 0 or dy < 0:
        image = image.crop((max(0, -dx), max(0, -dy), image.width, image.height))
        dx, dy = max(0, dx), max(0, dy)
    p.image.alpha_composite(image, (dx, dy))


def grown_tree(kind: str, tree: Tree, trunk: float | None = None, shadow: bool = True) -> Sprite:
    """A tree of `kind` looking as `tree`, its trunk `trunk` art pixels long below its crown if
    given, none for a bush; standing on its soft shadow if `shadow`."""
    draw = {"pine": _spruce, "acacia": _acacia, "palm": _palm}.get(kind, _broadleaved)
    grown = draw(tree, trunk)
    return _on_shadow(grown, tree.radius) if shadow else grown


def _broadleaved(tree: Tree, trunk: float | None) -> Sprite:
    """A rounded crown heaped from clumps of leaves, a little ragged, on a short trunk."""
    rng = random.Random(tree.seed)
    radius = tree.radius * METRES
    stem = radius * rng.uniform(0.4, 0.55) if trunk is None else trunk * METRES
    lumps = round(11 + 2.4 * tree.radius)
    crown = _fill_dome(rng, radius, stem + radius * 0.85, lumps=lumps, squash=0.85)
    bole = None if stem <= 0 else (0.055 * radius, stem + radius * 0.6, BARK, 0.0)
    with drawn_at(fineness() * SCALE):
        return _fill_foliage(crown, tree.greens, rng.randrange(1000), trunk=bole)


def _acacia(tree: Tree, _trunk: float | None) -> Sprite:
    """An umbrella of leaves, wide and flat, on a trunk forking under it."""
    rng = random.Random(tree.seed)
    radius = tree.radius * METRES
    high = radius * 2.1
    crown = []
    for k in range(26):
        turn = k * 2.4 + rng.uniform(-0.3, 0.3)
        out = radius * 1.15 * math.sqrt((k + 0.5) / 26)
        lump = radius * rng.uniform(0.22, 0.3)
        rise = 0.14 * (1 - k / 26) + rng.uniform(0, 0.05)
        crown.append((out * math.cos(turn), out * math.sin(turn), high + rise * radius, lump))
    with drawn_at(fineness() * SCALE):
        leaves = _fill_foliage(crown, tree.greens, rng.randrange(1000))
    k = fineness()
    forks = Image.new("RGBA", leaves.image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(forks)
    ax, ay = leaves.anchor
    unit = tree.radius * k
    knee = (ax + 0.05 * unit, ay - 0.75 * unit)
    for reach, rise in ((-0.8, 2.0), (-0.28, 2.1), (0.35, 2.1), (0.85, 1.98)):
        tip = (ax + reach * unit, ay - rise * unit)
        lit = GREY_BARK if reach < 0 else shade(GREY_BARK, 0.75)
        draw.line([knee, tip], fill=lit, width=max(1, round(0.085 * unit)))
    draw.polygon(
        [
            (ax - 0.13 * unit, ay),
            (ax + 0.13 * unit, ay),
            (knee[0] + 0.08 * unit, knee[1]),
            (knee[0] - 0.08 * unit, knee[1]),
        ],
        fill=shade(GREY_BARK, 0.92),
    )
    rows = max(leaves.image.height, ay + 1)
    picture = Image.new("RGBA", (leaves.image.width, rows), (0, 0, 0, 0))
    picture.alpha_composite(forks)
    picture.alpha_composite(leaves.image)
    return Sprite(picture, leaves.anchor)


def _toned(greens: Greens, light: float) -> tuple[int, int, int]:
    """The colour `light` of the way, 0 to 1, from the darkest of `greens` to the lightest."""
    share = min(max(light, 0.0), 1.0) * 2
    low, high = greens[:2] if share < 1 else greens[1:]
    part = share - math.floor(share) if share < 2 else 1.0
    r, g, b = (round(a + (c - a) * part) for a, c in zip(low, high, strict=True))
    return r, g, b


# How tall a spruce stands and how far its lowest boughs reach out, by the radius of a broadleaved
# crown as big as it is, and how many boughs each of its whorls has.
SPRUCE_TALL = 3.1
SPRUCE_WIDE = 0.92
BOUGHS = 11


def _spruce(tree: Tree, _trunk: float | None) -> Sprite:
    """A spire of whorl on whorl of drooping boughs round a straight trunk, the boughs facing
    the light lit and those turned away dark, needled in a fine grain."""
    rng = random.Random(tree.seed)
    k = fineness()
    tall = tree.radius * SPRUCE_TALL * rng.uniform(0.94, 1.08)
    half = tree.radius * SPRUCE_WIDE * rng.uniform(0.94, 1.06)
    width, height = math.ceil((2 * half + 2) * k), math.ceil((tall + half + 2) * k)
    x, foot = width / 2, (tall + 1) * k
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    thick = 0.055 * tree.radius * k
    top = foot - 0.9 * tall * k
    draw.polygon(
        [(x - thick, foot), (x + thick, foot), (x + thick / 3, top), (x - thick / 3, top)],
        fill=BARK,
    )
    whorls = round(tall / 0.4)
    for i in range(whorls):
        up = i / whorls
        level = foot - (0.13 + 0.85 * up) * tall * k
        reach = (half * (1 - up) ** 0.85 + 0.1) * k * rng.uniform(0.86, 1.08)
        boughs = []
        for n in range(BOUGHS):
            turn = 2 * math.pi * (n + rng.uniform(-0.3, 0.3)) / BOUGHS + i * 0.9
            boughs.append((math.sin(turn), math.cos(turn), reach * rng.uniform(0.76, 1.0)))
        for down, aside, long in sorted(boughs):
            tip = (x + long * aside, level + 0.34 * long * down + 0.28 * long)
            bend = (x + 0.55 * long * aside, level + 0.19 * long * down + 0.07 * long)
            deep = 0.17 * long + 0.1 * k
            light = 0.42 - 0.41 * aside - 0.2 * down + rng.uniform(-0.08, 0.08)
            colour = shade(_toned(tree.greens, light), 0.82 + 0.28 * up)
            root, under = (x, level - 0.5 * deep), (x, level + 0.45 * deep)
            over = (bend[0], bend[1] - 0.55 * deep)
            draw.polygon(
                [root, over, tip, (bend[0], bend[1] + 0.4 * deep), under], fill=shade(colour, 0.62)
            )
            draw.polygon([root, over, tip, (bend[0], bend[1]), (x, level)], fill=colour)
    pixels = np.asarray(image, dtype=np.float32).copy()
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32) / k
    grain = (noise(xx, yy * 0.7, 0.1, 5 + tree.seed) - 0.5) * 0.5
    grain += (noise(xx, yy, 0.28, 9 + tree.seed) - 0.5) * 0.35
    pixels[..., :3] *= (1 + grain)[..., None]
    grained = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGBA")
    return Sprite(grained, (round(x), round(foot)))


# How tall a palm stands by the radius of a broadleaved crown as big as it is, how many fronds it
# has and how many leaflets along either side of each.
PALM_TALL = 2.3
FRONDS = 13
LEAFLETS = 15


def _palm(tree: Tree, _trunk: float | None) -> Sprite:
    return palm(tree)


def palm(
    tree: Tree, fruit: tuple[RGB, ...] = (), tall: float = PALM_TALL, upright: int = 0
) -> Sprite:
    """A leaning ringed trunk, `tall` times as high as the radius of a broadleaved crown as big as
    it is, under a star of arching fronds, each feathered with leaflets, with `upright` younger
    ones standing up out of it and bunches of `fruit` hanging under them."""
    rng = random.Random(tree.seed)
    k = fineness()
    unit = tree.radius * k
    tall, lean = tall * unit, rng.uniform(-0.35, 0.35) * unit
    reach = 1.25 * unit
    width, height = math.ceil(2 * reach + abs(lean) + 4 * k), math.ceil(tall + reach + 3 * k)
    x, foot = width / 2 - lean / 2, height - k
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    steps = 14
    spine = [(x + lean * (n / steps) ** 2, foot - tall * n / steps) for n in range(steps + 1)]
    for n, ((x0, y0), (x1, y1)) in enumerate(itertools.pairwise(spine)):
        wide = (0.1 - 0.035 * n / steps) * unit
        ring = shade(GREY_BARK, 1.05 if n % 2 else 0.85)
        draw.polygon([(x0 - wide, y0), (x0, y0), (x1, y1), (x1 - wide, y1)], fill=ring)
        draw.polygon([(x0, y0), (x0 + wide, y0), (x1 + wide, y1), (x1, y1)], fill=shade(ring, 0.7))
    heart_x, heart_y = spine[-1]
    fronds = []
    for n in range(FRONDS):
        turn = 2 * math.pi * (n + rng.uniform(-0.25, 0.25)) / FRONDS
        fronds.append((math.sin(turn), math.cos(turn), reach * rng.uniform(0.82, 1.0), False))
    young = []
    for n in range(upright):
        turn = 2 * math.pi * (n + rng.uniform(0.2, 0.8)) / upright
        long = reach * rng.uniform(0.8, 0.95)
        young.append((0.8 * math.sin(turn), 0.8 * math.cos(turn), long, True))
    hung = not fruit
    for down, aside, long, steep in sorted(fronds) + sorted(young):
        if not hung and down > 0.45:
            _hang_bunches(draw, rng, (heart_x, heart_y), unit, fruit)
            hung = True
        light = 0.5 - 0.3 * aside - 0.16 * down + rng.uniform(-0.06, 0.06)

        def along(t: float, aside=aside, down=down, long=long, steep=steep) -> tuple[float, float]:
            if steep:
                rise = t * (0.95 - 0.5 * t)
            else:
                rise = 0.3 * math.sin(math.pi * min(t * 1.25, 1.0)) - 0.55 * max(t - 0.35, 0.0)
            return heart_x + long * aside * t, heart_y + long * (0.42 * down * t - rise)

        for n in range(LEAFLETS):
            t = 0.12 + 0.86 * n / LEAFLETS
            (px, py), (qx, qy) = along(t), along(min(t + 0.09, 1.0))
            blade = 0.2 * unit * math.sin(math.pi * min(0.2 + 0.75 * t, 1.0))
            for side in (-1, 1):
                tip = (qx + side * blade * down * 0.5 + 0.3 * blade * aside, qy + blade * 0.8)
                tone = _toned(tree.greens, light + (0.12 if side < 0 else -0.14))
                draw.polygon([(px, py), (qx, qy), tip], fill=tone)
        rib = [along(n / 10) for n in range(11)]
        draw.line(rib, fill=_toned(tree.greens, light + 0.25), width=max(1, round(0.03 * unit)))
    return Sprite(image, (round(x), round(foot)))


# How many bunches hang under a fruiting palm's crown and how many dates each shows.
BUNCHES = 6
DATES_EACH = 34


def _hang_bunches(
    draw: ImageDraw.ImageDraw,
    rng: random.Random,
    heart: tuple[float, float],
    unit: float,
    fruit: tuple[RGB, ...],
) -> None:
    """Bunches of `fruit` on orange stalks hanging round the trunk from a palm's `heart`, `unit`
    pixels round a broadleaved crown as big as it is."""
    hx, hy = heart
    r = 0.045 * unit
    for n in range(BUNCHES):
        aside = (2 * (n + 0.5) / BUNCHES - 1) * rng.uniform(0.9, 1.1)
        colour = fruit[rng.randrange(len(fruit))]
        x, y = hx + 0.42 * unit * aside, hy + (0.3 + 0.12 * (1 - aside * aside)) * unit
        elbow = (hx + 0.3 * unit * aside, hy - 0.02 * unit)
        draw.line([heart, elbow, (x, y)], fill=(204, 140, 62), width=max(1, round(0.03 * unit)))
        for _ in range(DATES_EACH):
            t = rng.random()
            dx = rng.uniform(-1, 1) * 0.12 * unit * math.sin(math.pi * (0.2 + 0.7 * t))
            dy = t * 0.36 * unit
            tone = 1.15 - 0.35 * (dx / (0.12 * unit) + 1) / 2 - 0.15 * t + rng.uniform(-0.1, 0.1)
            box = (x + dx - r, y + dy - r, x + dx + r, y + dy + r * 1.3)
            draw.ellipse(box, fill=shade(colour, tone))


# A tree's shadow on the ground, falling away from the light on its upper left: how far across and
# down the picture its middle lies from the tree's foot and how far it reaches out from there, by
# the radius of the tree's crown; its colour, how deep it is and how soft its rim.
SHADOW_MIDDLE = (0.5, 0.1)
SHADOW_REACH = (1.05, 0.5)
SHADOW_COLOUR = (18, 26, 34)
SHADOW_DEPTH = 0.34
SHADOW_RIM = 2.4


def _on_shadow(tree: Sprite, radius: float) -> Sprite:
    """The tree standing on its shadow, `radius` art pixels round its crown."""
    k = fineness()
    ax, ay = tree.anchor
    (dx, dy), (across, down) = (
        (a * radius * k, b * radius * k) for a, b in (SHADOW_MIDDLE, SHADOW_REACH)
    )
    left = max(0, math.ceil(across - dx - ax))
    right = max(0, math.ceil(ax + dx + across - tree.image.width)) + 1
    above = max(0, math.ceil(down - dy - ay))
    below = max(0, math.ceil(ay + dy + down - tree.image.height)) + 1
    width, height = left + tree.image.width + right, above + tree.image.height + below
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32) + 0.5
    off = ((xx - left - ax - dx) / across) ** 2 + ((yy - above - ay - dy) / down) ** 2
    shadow = np.zeros((height, width, 4), dtype=np.float32)
    shadow[..., :3] = SHADOW_COLOUR
    shadow[..., 3] = 255 * SHADOW_DEPTH * np.clip((1 - off) * SHADOW_RIM, 0, 1)
    picture = Image.fromarray(shadow.round().astype(np.uint8), "RGBA")
    picture.alpha_composite(tree.image, (left, above))
    return Sprite(picture, (ax + left, ay + above))

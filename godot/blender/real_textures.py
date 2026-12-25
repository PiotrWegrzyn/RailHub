"""Draws what `build_textures.py` has no picture of and the buildings of `build_real.py` are covered with: thatch, fieldstone,
limewashed plaster, sheet iron, turf, loose sand and the worked faces of a sand pit and a clay pit.

Run from the repository's root: uv run python godot/blender/real_textures.py [NAME ...]

As there, a texture is what a paint is multiplied by, it comes again every so many metres and holds nothing big enough to show
that from afar.
"""

import sys
from pathlib import Path

import build_textures
import numpy as np
from build_textures import COVERS, OUT, Sheet
from PIL import Image

COVERS |= {
    "thatch": (4.0, 4.0),
    "fieldstone": (4.0, 4.0),
    "plaster": (6.0, 6.0),
    "sandface": (8.0, 8.0),
    "clayface": (8.0, 8.0),
    "sand": (6.0, 6.0),
    "turf": (6.0, 6.0),
    "sheet": (4.0, 4.0),
    "potatoes": (2.4, 2.4),
}


def swept(sheet: Sheet, across: int, up: int, by: np.ndarray, down: np.ndarray) -> np.ndarray:
    """`Sheet.clouds` looked at from where `by` and `down` lie, in metres, so that streaks may bend."""
    x, y = sheet.x, sheet.y
    sheet.x, sheet.y = (x + by) % sheet.wide, (y + down) % sheet.high
    found = sheet.clouds(across, up)
    sheet.x, sheet.y = x, y
    return found


def thatch() -> Image.Image:
    """Reed combed even down a slope, its stalks lying a little this way and that, grey with years."""
    sheet = Sheet("thatch", 71)
    bend = 0.018 * sheet.clouds(5) + 0.006 * sheet.clouds(26)
    still = 0 * bend
    reeds = 0.8 * swept(sheet, 250, 6, bend, still) + 0.7 * swept(sheet, 130, 4, bend, still) + 0.5 * swept(sheet, 52, 3, bend, still)  # fmt: skip
    tone = 0.80 + 0.085 * reeds + 0.05 * sheet.clouds(5) + 0.035 * sheet.clouds(15, 11)
    return sheet.done(tone, 0.10 * sheet.clouds(6) + 0.07 * reeds)


def _round_things(sheet: Sheet, side: int, squat: tuple[float, float], sizes: tuple[float, float]):
    """Rounded things lying close, `side` of them across: which each spot is on, how far it is from the next one and which way
    from the middle of its own."""
    rng = sheet.rng
    spots = (np.stack(np.meshgrid(np.arange(side), np.arange(side)), -1) + 0.5 + rng.uniform(-0.3, 0.3, (side, side, 2)))  # fmt: skip
    size = rng.uniform(*sizes, (side, side))
    squash = rng.uniform(*squat, (side, side))
    gx, gy = sheet.x / sheet.wide * side, sheet.y / sheet.high * side
    best, other = np.full(gx.shape, 9e9), np.full(gx.shape, 9e9)
    which = np.zeros(gx.shape, int)
    lean_x, lean_y = np.zeros(gx.shape), np.zeros(gx.shape)
    cx, cy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    rough = 0.05 * sheet.clouds(48)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            col, row = (cx + i) % side, (cy + j) % side
            at = spots[row, col]
            dx = gx - (at[..., 0] + (cx + i - col))
            dy = (gy - (at[..., 1] + (cy + j - row))) * squash[row, col]
            away = (np.abs(dx) ** 2.4 + np.abs(dy) ** 2.4) ** (1 / 2.4) / size[row, col] + rough
            nearer = away < best
            other = np.where(nearer, best, np.minimum(other, away))
            best = np.where(nearer, away, best)
            which = np.where(nearer, row * side + col, which)
            lean_x, lean_y = np.where(nearer, dx, lean_x), np.where(nearer, dy, lean_y)
    return which, other - best, best, lean_x, lean_y


def fieldstone() -> Image.Image:
    """Boulders gathered off the fields, round and of every size and colour, in wide joints of lime."""
    sheet = Sheet("fieldstone", 72)
    rng, many = sheet.rng, 169
    which, gap, _, lean_x, lean_y = _round_things(sheet, 13, (0.85, 1.35), (0.78, 1.16))
    stone = 0.80 + rng.uniform(-0.17, 0.13, many)[which] + 0.05 * sheet.clouds(70)
    stone *= 1.0 + 0.16 * np.clip(lean_y, -0.6, 0.6) - 0.10 * np.clip(lean_x, -0.6, 0.6)
    stone *= 1.0 - 0.3 * np.clip(1 - (gap - 0.12) / 0.16, 0, 1)
    joint = np.clip((0.13 - gap) / 0.03, 0, 1)
    tone = stone * (1 - joint) + joint * (0.74 + 0.04 * sheet.clouds(60))
    tint = rng.choice([-0.10, -0.03, 0.0, 0.06, 0.16, 0.24], many)[which] * (1 - joint) + 0.05 * joint  # fmt: skip
    return sheet.done(tone, tint)


def potatoes() -> Image.Image:
    """Potatoes heaped up as they were dug, earth still on some."""
    sheet = Sheet("potatoes", 79)
    rng, many = sheet.rng, 24 * 24
    which, gap, off, lean_x, lean_y = _round_things(sheet, 24, (0.7, 1.5), (0.8, 1.2))
    tone = 0.84 + rng.uniform(-0.13, 0.12, many)[which] + 0.03 * sheet.clouds(90)
    tone *= 1.0 + 0.26 * np.clip(lean_y, -0.6, 0.6) - 0.16 * np.clip(lean_x, -0.6, 0.6)
    tone *= 1.0 - 0.46 * np.clip(1 - gap / 0.24, 0, 1) - 0.2 * np.clip(off - 0.45, 0, 1)
    muddy = rng.random(many)[which] < 0.22
    tone = np.where(muddy, tone * 0.78, tone)
    return sheet.done(tone, rng.uniform(-0.05, 0.10, many)[which])


def plaster() -> Image.Image:
    """Lime plaster under many coats of wash: brushed this way and that, a hair crack here and there."""
    sheet = Sheet("plaster", 73)
    tone = 0.93 + 0.022 * sheet.clouds(7) + 0.014 * sheet.clouds(40, 14) + 0.012 * sheet.clouds(15, 44) + 0.012 * sheet.clouds(130)  # fmt: skip
    vein = np.abs(sheet.clouds(9) + 0.35 * sheet.clouds(31))
    where = np.clip(sheet.clouds(4) * 2.2 - 0.55, 0, 1)
    tone *= 1 - 0.14 * np.clip(1 - vein / 0.012, 0, 1) * where
    return sheet.done(tone, 0.03 * sheet.clouds(5))


def plate() -> Image.Image:
    """Iron that has stood outside for years: rust run down it in streaks, mottled and pitted."""
    sheet = Sheet("sheet", 74)
    bend = 0.03 * sheet.clouds(9)
    streaks = swept(sheet, 60, 3, bend, 0 * bend) + 0.6 * swept(sheet, 130, 5, bend, 0 * bend)
    mottled = sheet.clouds(18) + 0.6 * sheet.clouds(55)
    tone = 0.84 + 0.09 * streaks + 0.07 * mottled + 0.03 * sheet.clouds(170)
    tint = 0.20 * streaks + 0.16 * sheet.clouds(11)
    return sheet.done(tone, np.clip(tint, -0.14, 0.26))


def sand() -> Image.Image:
    """Loose sand, blown a little and trodden a little."""
    sheet = Sheet("sand", 75)
    grain = sheet.rng.normal(0, 1, (sheet.n // 3, sheet.n // 3)).repeat(3, 0).repeat(3, 1)
    dents = sheet.clouds(26)
    tone = 0.89 + 0.035 * sheet.clouds(5) + 0.035 * dents + 0.02 * sheet.clouds(90) + 0.026 * grain
    tone -= 0.05 * np.clip(dents - 0.45, 0, 1) * 2
    return sheet.done(tone, 0.03 * sheet.clouds(8))


def sandface() -> Image.Image:
    """A bank of sand as it was laid down: beds of every thickness, each combed aslant its own way, some rusty with iron, some pale
    and coarse, the lines between them broken where sand has run down."""
    sheet = Sheet("sandface", 76)
    rng = sheet.rng
    bow = 0.16 * sheet.clouds(2, 3) + 0.05 * sheet.clouds(9, 5)
    beds = np.cumsum(rng.uniform(0.25, 1.25, 11))
    beds = beds / beds[-1] * sheet.high
    many = len(beds)
    up = (sheet.y + bow) % sheet.high
    bed = np.searchsorted(beds, up.ravel()).reshape(up.shape) % many
    low = np.concatenate([[0.0], beds])[bed]
    into = up - low
    shade = rng.uniform(-0.085, 0.06, many)[bed]
    warm = rng.uniform(-0.03, 0.12, many)[bed]
    # the comb of each bed: whole turns over the sheet, so that it runs on where the picture comes again
    turns = rng.choice([-34, -26, -18, 14, 22, 30], many)[bed]
    comb = np.sin(
        (sheet.x / sheet.wide * turns + sheet.y / sheet.high * 62 + 0.8 * sheet.clouds(5))
        * 2
        * np.pi
    )
    laid = 0.020 * comb * rng.uniform(0.3, 1.0, many)[bed]
    grain = rng.normal(0, 1, (sheet.n // 3, sheet.n // 3)).repeat(3, 0).repeat(3, 1)
    tone = (
        0.86
        + shade
        + laid
        + 0.05 * sheet.clouds(6)
        + 0.035 * sheet.clouds(17, 11)
        + 0.03 * sheet.clouds(64)
        + 0.024 * grain
    )
    rust = np.zeros_like(tone)
    for _ in range(7):
        at, thick = rng.uniform(0, sheet.high), rng.uniform(0.02, 0.09)
        wave = at + 0.10 * swept(sheet, 6, 1, rng.uniform(0, 8) + 0 * bow, 0 * bow)
        off = np.abs((up - wave + sheet.high / 2) % sheet.high - sheet.high / 2)
        there = np.clip(1.4 * sheet.clouds(7, 2) + 0.75, 0, 1)
        rust = np.maximum(rust, np.clip(1 - off / thick, 0, 1) * there)
    tone -= 0.18 * rust + 0.05 * np.clip(1 - into / 0.05, 0, 1)
    # here and there it has run
    bend = 0.25 * sheet.clouds(5) + 0.08 * sheet.clouds(19)
    run = np.clip(swept(sheet, 22, 3, bend, 0 * bend) * 1.5 - 0.35, 0, 1) * np.clip(
        sheet.clouds(4) * 2.0 + 0.2, 0, 1
    )
    plain = 0.89 + 0.03 * sheet.clouds(40, 9) + 0.022 * grain
    tone = tone * (1 - 0.75 * run) + plain * 0.75 * run
    return sheet.done(tone, warm + 0.20 * rust * (1 - run) + 0.02 * sheet.clouds(9))


def clayface() -> Image.Image:
    """Clay cut with the spade: hollows as tall as its blade side by side, smeared smooth, with a rim where one cut met the next, and
    cracks where it dried."""
    sheet = Sheet("clayface", 77)
    rng, side = sheet.rng, 30
    which, gap, off, lean_x, lean_y = _round_things(sheet, side, (0.42, 0.62), (0.85, 1.15))
    many = side * side
    tone = 0.80 + rng.uniform(-0.055, 0.055, many)[which]
    tone *= 1.0 + 0.07 * np.clip(lean_x, -0.7, 0.7) + 0.05 * np.clip(lean_y, -0.9, 0.9)
    met = np.clip(1 - gap / 0.10, 0, 1) * np.clip(0.75 + sheet.clouds(9), 0, 1)
    tone *= 1.0 - 0.075 * met
    smear = swept(sheet, 60, 9, 0.05 * sheet.clouds(8), 0 * off)
    tone += (
        0.055 * smear
        + 0.055 * sheet.clouds(4)
        + 0.03 * sheet.clouds(21)
        + 0.018 * sheet.clouds(130)
    )
    crack = np.abs(sheet.clouds(13) + 0.4 * sheet.clouds(37))
    dry = np.clip(1.6 * sheet.clouds(5) - 0.1, 0, 1)
    tone *= 1.0 - 0.34 * np.clip(1 - crack / 0.022, 0, 1) * dry
    return sheet.done(
        tone + 0.04 * dry, 0.07 * sheet.clouds(6) + rng.uniform(-0.03, 0.03, many)[which]
    )


def turf() -> Image.Image:
    """Short grass seen from above: blades every which way, greener and drier in patches."""
    sheet = Sheet("turf", 78)
    n = sheet.n
    tone = np.full((n, n), 0.52)
    warm = np.zeros((n, n))
    rng = sheet.rng
    for _ in range(26000):
        x, y = rng.integers(0, n, 2)
        long = int(rng.integers(8, 24))
        way = rng.normal(0, 0.55)
        light, dry = rng.uniform(0.5, 1.0), rng.uniform(-0.16, 0.22)
        steps = np.arange(long)
        xs = (x + (np.sin(way) * steps)).astype(int) % n
        ys = (y - (np.cos(way) * steps)).astype(int) % n
        shade = light * (0.72 + 0.28 * steps / long)
        for k in range(3):
            tone[ys, (xs + k) % n] = shade
            warm[ys, (xs + k) % n] = dry
    tone = tone * (1.0 + 0.10 * sheet.clouds(5))
    return sheet.done(tone, warm + 0.08 * sheet.clouds(4))


def lamplit() -> Image.Image:
    """Every sixteenth step of every colour, a little square each, for what stands in lamplight to be lit in (`real_kit.File`)."""
    steps = np.arange(16) * 17
    cube = np.zeros((64, 64, 3), np.uint8)
    for blue in range(16):
        x, y = 16 * (blue % 4), 16 * (blue // 4)
        cube[y : y + 16, x : x + 16, 0] = steps[None, :]
        cube[y : y + 16, x : x + 16, 1] = steps[:, None]
        cube[y : y + 16, x : x + 16, 2] = steps[blue]
    return Image.fromarray(cube.repeat(4, 0).repeat(4, 1))


DRAWN = {
    "thatch": thatch,
    "fieldstone": fieldstone,
    "plaster": plaster,
    "sheet": plate,
    "sand": sand,
    "sandface": sandface,
    "clayface": clayface,
    "turf": turf,
    "potatoes": potatoes,
    "lamplit": lamplit,
}


def main() -> None:
    build_textures.COVERS = COVERS
    for name in sys.argv[1:] or DRAWN:
        image = DRAWN[name]()
        light = (np.asarray(image, float) / 255).mean()
        if name != "lamplit":
            image = image.quantize(128, dither=Image.Dither.NONE)
        image.save(OUT / f"{name}.png", optimize=True)
        print(name, image.size, (OUT / f"{name}.png").stat().st_size, f"light {light:.2f}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()

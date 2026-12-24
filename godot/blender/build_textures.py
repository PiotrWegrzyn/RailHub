"""Draws the textures that the buildings share: brick, roofs, boards, stone and the ground of yards, for whatever is too big to lay
piece by piece.

Run from the repository's root: uv run python godot/blender/build_textures.py

A texture is what a wall's paint is multiplied by, so one brick serves walls of any colour. It repeats every `building_kit.BRICKWORK`
metres both ways, and holds nothing bigger than a brick, or the repeat would show from afar.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "textures"
SIZE = 1024
FINER = 3
"""How many times finer than the texture it is drawn, for smooth edges."""
PAIRS, COURSES = 11, 48
"""How many times a stretcher and a header lie across it, and how many courses it is high: 25 by 8 cm for 4 m of wall."""
SPAN = 4.0
JOINT = 0.011


def scattered(rng: np.random.Generator, share: float, apart: float) -> np.ndarray:
    """Which bricks to pick out so that about a `share` of them are, no two nearer than `apart` metres: any that lay together
    would show as a stain, and again every few metres of wall."""
    picked = np.zeros((COURSES, 2 * PAIRS), bool)
    spots: list[tuple[float, float]] = []
    for one in rng.permutation(picked.size):
        row, which = divmod(int(one), 2 * PAIRS)
        spot = ((which / 2 + 0.5 * (row % 2)) * SPAN / PAIRS, row * SPAN / COURSES)
        across, up = np.abs(np.array(spots or [(SPAN, SPAN)]) - spot).T
        if (
            not spots
            or np.hypot(np.minimum(across, SPAN - across), np.minimum(up, SPAN - up)).min() > apart
        ):
            spots.append(spot)
            picked[row, which] = True
        if len(spots) >= share * picked.size:
            break
    return picked


def brick() -> Image.Image:
    """Flemish bond: a long brick and a short one in turn, the short over the middle of the long, every brick a shade of its
    own, a few burnt darker, its top edge catching the light and its foot in the shade, in joints of darker mortar."""
    n = SIZE * FINER
    rng = np.random.default_rng(1874)
    metres = (np.arange(n) + 0.5) * SPAN / n
    x = np.broadcast_to(metres, (n, n))
    up = np.broadcast_to(SPAN - metres[:, None], (n, n))
    high, pair = SPAN / COURSES, SPAN / PAIRS
    long = pair * 0.655
    row = np.floor(up / high).astype(int) % COURSES
    v = up - np.floor(up / high) * high
    along = (x + np.where(row % 2, pair / 2, 0.0) + long / 2) % SPAN
    one = np.floor(along / pair).astype(int) % PAIRS
    u = along - np.floor(along / pair) * pair
    header = u > long
    wide = np.where(header, pair - long, long)
    u = np.where(header, u - long, u)
    which = 2 * one + header

    def each(low: float, high_: float) -> np.ndarray:
        return rng.uniform(low, high_, (COURSES, 2 * PAIRS))[row, which]

    tone = each(0.9, 0.985) - 0.02 * header
    tone = np.where(scattered(rng, 0.07, 0.36)[row, which], tone * 0.86, tone)
    warm = each(-0.03, 0.03)
    colour = np.stack([tone * (1 + 0.3 * warm), tone * (1 + warm), tone * (1 - 0.5 * warm)], -1)
    rim = 0.009
    top = np.clip(1 - (high - JOINT / 2 - v) / rim, 0, 1)
    foot = np.clip(1 - (v - JOINT / 2) / rim, 0, 1)
    colour *= (1 + 0.05 * top - 0.13 * foot)[..., None]
    side = np.minimum(u, wide - u)
    lie = np.minimum(v, high - v)
    joint = (side < JOINT / 2) | (lie < JOINT / 2)
    colour = np.where(joint[..., None], np.array([0.66, 0.64, 0.62]), colour)
    colour = np.clip(colour, 0, 1) ** 2.2
    small = colour.reshape(SIZE, FINER, SIZE, FINER, 3).mean((1, 3))
    print("brick: a wall comes out", np.round((small.mean((0, 1))) ** (1 / 2.2), 3), "of its paint")
    return Image.fromarray(np.uint8(np.round(small ** (1 / 2.2) * 255)))


COVER = 512
"""How many pixels across the textures below are. Each covers `COVERS` metres both ways, across and up, and then comes again."""
COVERS = {
    "tiles": (4.2, 4.2),
    "pantiles": (4.32, 4.2),
    "slates": (4.2, 4.2),
    "seams": (4.2, 4.2),
    "shingles": (4.2, 4.2),
    "boards": (4.0, 4.0),
    "clapboard": (4.0, 4.0),
    "planks": (4.0, 4.0),
    "ashlar": (4.0, 4.0),
    "rubble": (4.0, 4.0),
    "ribbed": (3.2, 3.2),
    "concrete": (8.0, 8.0),
    "setts": (6.0, 6.0),
    "flags": (6.0, 6.0),
    "asphalt": (8.0, 8.0),
    "gravel": (6.0, 6.0),
    "earth": (8.0, 8.0),
    "cinders": (6.0, 6.0),
    "leaves": (4.0, 4.0),
    "coal": (4.0, 4.0),
}


class Sheet:
    """A texture being drawn, `FINER` times finer than it comes out: where each of its spots lies, in metres."""

    def __init__(self, name: str, seed: int) -> None:
        self.wide, self.high = COVERS[name]
        self.n = COVER * FINER
        self.rng = np.random.default_rng(seed)
        spots = (np.arange(self.n) + 0.5) / self.n
        self.x = np.broadcast_to(spots * self.wide, (self.n, self.n))
        self.y = np.broadcast_to((1 - spots[:, None]) * self.high, (self.n, self.n))

    def rows(
        self, across: int, up: int, bond: float = 0.5, wander: float = 0.0
    ) -> tuple[np.ndarray, ...]:
        """Pieces laid in rows: which each spot is in, how far it is from its left end and its foot, and how big they are."""
        high, long = self.high / up, self.wide / across
        row = np.floor(self.y / high).astype(int) % up
        shift = (bond * (np.arange(up) % 2) + wander * self.rng.random(up)) * long
        along = (self.x + shift[row]) % self.wide
        one = np.floor(along / long).astype(int) % across
        return (
            one,
            row,
            along - np.floor(along / long) * long,
            self.y - np.floor(self.y / high) * high,
            long,
            high,
        )

    def each(self, one: np.ndarray, row: np.ndarray, low: float, high: float) -> np.ndarray:
        """A number of its own for every piece."""
        return self.rng.uniform(low, high, (row.max() + 1, one.max() + 1))[row, one]

    def clouds(self, across: int, up: int | None = None) -> np.ndarray:
        """Soft patches from -1 to 1, so many across, that run on where the texture comes again."""
        up = up or across
        found = np.zeros((self.n, self.n))
        for k, share in ((1, 0.62), (2, 0.38)):
            grid = self.rng.uniform(-1, 1, (up * k, across * k))
            gx, gy = self.x / self.wide * across * k, self.y / self.high * up * k
            x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
            fx, fy = gx - x0, gy - y0
            fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

            def at(i: int, j: int, x0=x0, y0=y0, grid=grid, k=k) -> np.ndarray:
                return grid[(y0 + j) % (up * k), (x0 + i) % (across * k)]

            low = at(0, 0) * (1 - fx) + at(1, 0) * fx
            top = at(0, 1) * (1 - fx) + at(1, 1) * fx
            found += share * (low * (1 - fy) + top * fy)
        return found

    def done(self, tone: np.ndarray, tint: np.ndarray | None = None) -> Image.Image:
        """Every spot as light as `tone` says, 0 to 1, and as warm as `tint`, brought down to size."""
        colour = np.repeat(tone[..., None], 3, axis=-1)
        if tint is not None:
            colour = colour * (1 + tint[..., None] * np.array([0.5, 0.0, -0.6]))
        colour = np.clip(colour, 0, 1) ** 2.2
        small = colour.reshape(COVER, FINER, COVER, FINER, 3).mean((1, 3))
        return Image.fromarray(np.uint8(np.round(small ** (1 / 2.2) * 255)))


def _roof(name: str, across: int, up: int, bond: float, spread: float, seed: int) -> Image.Image:
    """Courses of tiles or slates, each its own shade, darker under the lap of the next, with a line at every joint."""
    sheet = Sheet(name, seed)
    one, row, u, v, long, high = sheet.rows(across, up, bond)
    tone = 0.86 + sheet.each(one, row, -spread, spread)
    odd = sheet.each(one, row, 0, 1)
    tone = np.where(odd > 0.93, tone * 0.86, tone)
    tone *= 1.04 - 0.16 * v / high
    tone *= 1 - 0.42 * np.clip(1 - v / 0.035, 0, 1)
    if name == "pantiles":
        tone *= 0.80 + 0.27 * np.sin(np.pi * np.clip(u / long, 0, 1)) ** 0.7
    else:
        tone *= 1 - 0.34 * np.clip(1 - np.minimum(u, long - u) / 0.012, 0, 1)
    return sheet.done(tone, sheet.each(one, row, -0.04, 0.04))


def seams() -> Image.Image:
    """Sheets of metal between standing seams."""
    sheet = Sheet("seams", 5)
    one, row, u, _, long, _ = sheet.rows(7, 1, 0.0)
    tone = 0.9 + sheet.each(one, row, -0.035, 0.035) + 0.03 * sheet.clouds(4)
    tone *= 1 + 0.09 * np.clip(1 - np.abs(u - 0.05) / 0.03, 0, 1)
    tone *= 1 - 0.4 * np.clip(1 - np.abs(u - long + 0.03) / 0.035, 0, 1)
    return sheet.done(tone)


def boards(name: str = "boards") -> Image.Image:
    """Boards on end, or weatherboards one over the next, or planks butted end to end."""
    sheet = Sheet(name, {"boards": 11, "clapboard": 12, "planks": 13}[name])
    if name == "boards":
        one, row, u, _, long, _ = sheet.rows(16, 1, 0.0)
        gap, grain = np.minimum(u, long - u), sheet.clouds(120, 5)
        lap = np.zeros_like(u)
    else:
        one, row, u, v, long, high = sheet.rows(1, 16, 0.0, 1.0)
        gap = np.minimum(v, high - v) if name == "planks" else np.full_like(v, 1.0)
        gap = np.minimum(gap, np.minimum(u, long - u))
        lap = v / high if name == "clapboard" else np.zeros_like(v)
        grain = sheet.clouds(5, 120)
    tone = 0.86 + sheet.each(one, row, -0.075, 0.075) + 0.05 * grain
    tone *= 1 - 0.5 * np.clip(1 - gap / 0.014, 0, 1)
    if name == "clapboard":
        tone *= 1.05 - 0.08 * lap
        tone *= 1 - 0.42 * np.clip(1 - (1 - lap) / 0.12, 0, 1)
    return sheet.done(tone, sheet.each(one, row, -0.04, 0.04))


def ashlar() -> Image.Image:
    sheet = Sheet("ashlar", 21)
    one, row, u, v, long, high = sheet.rows(4, 8)
    tone = 0.89 + sheet.each(one, row, -0.05, 0.05) + 0.03 * sheet.clouds(9)
    joint = np.minimum(np.minimum(u, long - u), np.minimum(v, high - v))
    tone *= 1 - 0.32 * np.clip(1 - joint / 0.016, 0, 1)
    return sheet.done(tone, sheet.each(one, row, -0.03, 0.03))


def rubble() -> Image.Image:
    """Rough stones bedded in lime, no two alike."""
    sheet = Sheet("rubble", 22)
    nearest, second, which = _stones(sheet, 144)
    tone = 0.83 + sheet.rng.uniform(-0.12, 0.12, 144)[which] + 0.03 * sheet.clouds(16)
    tone = np.where(second - nearest < 0.045, 0.62, tone)
    return sheet.done(tone, sheet.rng.uniform(-0.07, 0.07, 144)[which])


def _stones(sheet: Sheet, many: int) -> tuple[np.ndarray, ...]:
    """Spots strewn over the texture, one in each square of a grid: how far each place is from the nearest and the next, and
    which is nearest."""
    side = max(2, round(many**0.5))
    jitter = sheet.rng.random((2, side, side))
    gx, gy = sheet.x / sheet.wide * side, sheet.y / sheet.high * side
    cx, cy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    nearest, second = np.full(gx.shape, 9e9), np.full(gx.shape, 9e9)
    which = np.zeros(gx.shape, int)
    size = sheet.wide / side
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            col, row = (cx + i) % side, (cy + j) % side
            dx = cx + i + jitter[0][row, col] - gx
            dy = cy + j + jitter[1][row, col] - gy
            away = np.hypot(dx, 1.25 * dy) * size
            closer = away < nearest
            second = np.where(closer, nearest, np.minimum(second, away))
            nearest = np.where(closer, away, nearest)
            which = np.where(closer, row * side + col, which)
    return nearest, second, which


def ribbed() -> Image.Image:
    """Corrugated sheet."""
    sheet = Sheet("ribbed", 31)
    one, row, _, v, _, _ = sheet.rows(4, 1, 0.0)
    tone = 0.86 + 0.09 * np.sin(sheet.x / 0.16 * 2 * np.pi) + sheet.each(one, row, -0.025, 0.025)
    tone *= 1 - 0.25 * np.clip(1 - v / 0.02, 0, 1)
    return sheet.done(tone + 0.02 * sheet.clouds(5))


def concrete() -> Image.Image:
    sheet = Sheet("concrete", 41)
    one, row, u, v, long, high = sheet.rows(2, 2, 0.0)
    tone = (
        0.9
        + sheet.each(one, row, -0.025, 0.025)
        + 0.045 * sheet.clouds(6)
        + 0.02 * sheet.clouds(60)
    )
    joint = np.minimum(np.minimum(u, long - u), np.minimum(v, high - v))
    return sheet.done(tone * (1 - 0.3 * np.clip(1 - joint / 0.03, 0, 1)))


def setts(name: str = "setts") -> Image.Image:
    """Setts in rows, or flagstones, each its own shade in darker joints."""
    sheet = Sheet(name, 51 if name == "setts" else 52)
    one, row, u, v, long, high = sheet.rows(*((20, 30) if name == "setts" else (6, 8)), 0.5, 0.35)
    tone = 0.84 + sheet.each(one, row, -0.09, 0.09) + 0.04 * sheet.clouds(5)
    edge = np.minimum(np.minimum(u, long - u), np.minimum(v, high - v))
    tone *= 1 - 0.42 * np.clip(1 - edge / (0.028 if name == "setts" else 0.022), 0, 1)
    return sheet.done(tone, sheet.each(one, row, -0.05, 0.05))


def loose(name: str) -> Image.Image:
    """What lies loose: gravel, cinders, coal, trodden earth, asphalt, leaves."""
    seed, grains, patches, grain, patch = {
        "gravel": (61, 900, 4, 0.13, 0.05),
        "cinders": (62, 900, 5, 0.2, 0.12),
        "coal": (63, 400, 3, 0.3, 0.05),
        "earth": (64, 400, 6, 0.05, 0.12),
        "asphalt": (65, 400, 4, 0.02, 0.07),
        "leaves": (66, 484, 7, 0.22, 0.16),
    }[name]
    sheet = Sheet(name, seed)
    nearest, second, which = _stones(sheet, grains)
    tone = 0.8 + sheet.rng.uniform(-grain, grain, grains)[which] + patch * sheet.clouds(patches)
    tone += 0.05 * sheet.clouds(70)
    if name in ("gravel", "cinders", "coal", "leaves"):
        tone *= 1 - 0.3 * np.clip(1 - (second - nearest) / 0.05, 0, 1)
    tint = 0.05 * sheet.clouds(patches + 2) if name in ("earth", "gravel") else None
    return sheet.done(tone, tint)


DRAWN = {
    "brick": brick,
    "tiles": lambda: _roof("tiles", 14, 16, 0.5, 0.075, 1),
    "pantiles": lambda: _roof("pantiles", 12, 10, 0.0, 0.06, 2),
    "slates": lambda: _roof("slates", 10, 14, 0.5, 0.07, 3),
    "shingles": lambda: _roof("shingles", 14, 10, 0.37, 0.12, 4),
    "seams": seams,
    "boards": boards,
    "clapboard": lambda: boards("clapboard"),
    "planks": lambda: boards("planks"),
    "ashlar": ashlar,
    "rubble": rubble,
    "ribbed": ribbed,
    "concrete": concrete,
    "setts": setts,
    "flags": lambda: setts("flags"),
    **{
        name: (lambda name=name: loose(name))
        for name in ("gravel", "cinders", "coal", "earth", "asphalt", "leaves")
    },
}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or DRAWN:
        image = DRAWN[name]().quantize(256 if name == "brick" else 64, dither=Image.Dither.NONE)
        image.save(OUT / f"{name}.png", optimize=True)
        print(name, image.size, (OUT / f"{name}.png").stat().st_size)


if __name__ == "__main__":
    main()

"""The ground under a building that is not grass, laid as a textured surface.

Grass is never painted: where a sprite leaves the ground bare, the map's own grass shows through,
so every building stands in the one grass of the map. Only the rest is laid here: trodden earth,
gravel, setts, flagstones, asphalt, concrete, sand, cinders and mud.

Each surface has its own grain measured in metres on the ground, so it reads the same at every
zoom it is shrunk to. It has no sides, since a yard is not a slab. Its edge either frays into the
grass, with tufts of the grass growing in it, or ends at a kerb."""

from collections.abc import Callable, Sequence

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.painter import Painter, fineness, turned_back
from railroads.ui.pixel.art.parts import METRE
from railroads.ui.pixel.noise import noise, table_hash

type Floats = npt.NDArray[np.float32]
type Texture = Callable[[Floats, Floats, int], tuple[Floats, Floats]]

# How far into the grass a frayed edge reaches, in metres, and how many of the tufts near it the
# grass keeps: a share of the strip FRAY_TUFTS metres in from the edge.
FRAY = 0.9
FRAY_TUFTS = 1.6
# A kerb's width in metres and its stone.
KERB = 0.28
KERB_STONE = (190, 186, 176)


def _mix(a: Floats, colour: Sequence[float], share: Floats) -> Floats:
    """`a` turned `share` of the way to `colour` at every pixel."""
    target = np.asarray(colour, dtype=np.float32)
    return a + (target - a) * share[..., None]


def _toned(colour: Sequence[float], tone: Floats) -> Floats:
    return np.asarray(colour, dtype=np.float32) * tone[..., None]


def _grain(u: Floats, v: Floats, seed: int, size: float = 0.07) -> Floats:
    """A fine random grain about `size` metres across, from -0.5 to 0.5."""
    return table_hash(np.floor(u / size), np.floor(v / size), seed) - 0.5


def _patches(u: Floats, v: Floats, size: float, seed: int) -> Floats:
    """Soft patches about `size` metres across, from -0.5 to 0.5."""
    return noise(u, v, size, seed) * 0.65 + noise(u, v, size / 2.7, seed + 1) * 0.35 - 0.5


def _cells(u: Floats, v: Floats, long: float, wide: float, stagger: float) -> tuple[Floats, ...]:
    """Bricks of `long` by `wide` metres laid in rows along u, each row moved `stagger` of a brick
    along: each pixel's row, its brick in the row, and how far across the brick it lies, 0 to 1,
    along and across."""
    row = np.floor(v / wide)
    along = u / long + row * stagger
    brick = np.floor(along)
    return row, brick, along - brick, v / wide - row


def earth(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Trodden earth: dry and damp patches, pebbles and the odd tuft."""
    tone = 1 + _patches(u, v, 3.2, seed) * 0.22 + _grain(u, v, seed + 2) * 0.12
    rgb = _toned((148, 122, 86), tone)
    rgb = _mix(rgb, (172, 150, 112), np.clip(_patches(u, v, 2.2, seed + 3) * 2.2, 0, 0.7))
    rgb = _mix(rgb, (104, 84, 58), np.clip(-_patches(u, v, 1.4, seed + 4) * 2.4 - 0.25, 0, 0.6))
    iu, iv = np.floor(u / 0.28), np.floor(v / 0.28)
    stones = table_hash(iu, iv, seed + 6) > 0.94
    rgb[stones] = _toned((176, 170, 156), 0.9 + 0.2 * table_hash(iu, iv, seed + 7))[stones]
    tufts = np.where(noise(u, v, 0.45, seed + 8) > 0.78, 1.0, 0.0).astype(np.float32)
    return rgb, tufts * (noise(u, v, 3.0, seed + 9) > 0.55)


def gravel(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Loose gravel of grey and buff stones, raked into patches, with weeds in the odd corner."""
    stone = 0.18
    iu, iv = np.floor(u / stone + 0.5 * np.floor(v / stone)), np.floor(v / stone)
    hue = table_hash(iu, iv, seed)
    rgb = _toned((150, 144, 132), 0.84 + 0.3 * table_hash(iu, iv, seed + 1))
    rgb = _mix(rgb, (168, 150, 120), np.clip(hue * 1.6 - 0.9, 0, 0.6))
    rgb *= (1 + _patches(u, v, 2.6, seed + 2) * 0.16 + _grain(u, v, seed + 3) * 0.1)[..., None]
    weeds = (noise(u, v, 0.35, seed + 4) > 0.8) & (noise(u, v, 4.0, seed + 5) > 0.62)
    return rgb, weeds.astype(np.float32)


def setts(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Granite setts in rows along u, each its own shade, lit along their up-left edges, set in
    dark joints."""
    row, brick, fu, fv = _cells(u, v, 0.8, 0.6, 0.5)
    tone = 0.8 + 0.3 * table_hash(brick, row, seed)
    rgb = _toned((132, 128, 120), tone)
    rgb = _mix(rgb, (138, 124, 104), np.clip(table_hash(brick, row, seed + 1) * 2 - 1.4, 0, 0.6))
    bevel = 1 + (0.5 - fu) * 0.22 + (fv - 0.5) * 0.12
    rgb *= bevel[..., None]
    joint = (fu < 0.1) | (fv < 0.12)
    rgb[joint] = _toned((70, 68, 64), 1 + _grain(u, v, seed + 2)[joint] * 0.2)
    rgb *= (1 + _patches(u, v, 3.0, seed + 3) * 0.12)[..., None]
    return rgb, np.zeros_like(u)


def flagstones(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Sandstone flags of uneven lengths in rows, each its own shade, worn and mossy at the joints."""
    wide = 1.05
    row = np.floor(v / wide)
    long = 0.9 + 0.6 * table_hash(row, row * 3 + 1, seed)
    along = u / long + table_hash(row, row, seed + 1)
    flag = np.floor(along)
    fu, fv = along - flag, v / wide - row
    rgb = _toned((180, 172, 154), 0.86 + 0.2 * table_hash(flag, row, seed + 2))
    rgb *= (1 + _grain(u, v, seed + 3, 0.09) * 0.08 + _patches(u, v, 2.4, seed + 4) * 0.12)[
        ..., None
    ]
    joint = (fu < 0.05) | (fv < 0.06)
    rgb[joint] = _toned((96, 92, 80), np.ones(int(joint.sum()), np.float32))
    moss = joint & (noise(u, v, 1.5, seed + 5) > 0.6)
    rgb[moss] = np.asarray((84, 98, 58), np.float32)
    return rgb, np.zeros_like(u)


def asphalt(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Asphalt with a fine grain, paler worn patches, darker patched repairs, cracks and oil."""
    rgb = _toned(
        (84, 84, 86), 1 + _grain(u, v, seed, 0.06) * 0.16 + _patches(u, v, 4.0, seed + 1) * 0.16
    )
    cell_u, cell_v = np.floor(u / 2.6), np.floor(v / 1.8)
    patched = table_hash(cell_u, cell_v, seed + 2) > 0.86
    rgb[patched] *= 0.84
    crack = (1 - np.abs(2 * noise(u, v, 2.2, seed + 3) - 1)) > 0.978
    rgb[crack] *= 0.78
    oil = np.clip((noise(u, v, 0.9, seed + 4) - 0.74) * 5, 0, 0.5)
    return _mix(rgb, (58, 54, 50), oil), np.zeros_like(u)


def concrete(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Pale concrete slabs three metres a side, each poured its own shade, with stains and joints."""
    row, slab, fu, fv = _cells(u, v, 3.0, 3.0, 0.0)
    rgb = _toned((186, 184, 176), 0.92 + 0.1 * table_hash(slab, row, seed))
    rgb *= (1 + _grain(u, v, seed + 1, 0.05) * 0.07 + _patches(u, v, 2.0, seed + 2) * 0.1)[
        ..., None
    ]
    rgb = _mix(rgb, (140, 134, 122), np.clip((noise(u, v, 1.1, seed + 3) - 0.7) * 3, 0, 0.45))
    joint = (fu < 0.025) | (fv < 0.025)
    rgb[joint] = (120, 118, 112)
    return rgb, np.zeros_like(u)


def sand(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Pale sand, rippled and trodden, with a fine grain."""
    ripple = np.sin((u + v * 0.3 + noise(u, v, 2.0, seed) * 1.2) * 9.0) * 0.04
    tone = 1 + ripple + _grain(u, v, seed + 1, 0.05) * 0.1 + _patches(u, v, 2.8, seed + 2) * 0.12
    return _toned((214, 194, 144), tone), np.zeros_like(u)


def cinders(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Black cinders and coal dust, flecked with ash and clinker."""
    rgb = _toned(
        (70, 66, 62), 1 + _grain(u, v, seed, 0.08) * 0.3 + _patches(u, v, 2.4, seed + 1) * 0.3
    )
    fleck = table_hash(np.floor(u / 0.14), np.floor(v / 0.14), seed + 2)
    rgb[fleck > 0.9] = (138, 130, 120)
    rgb[fleck < 0.06] = (40, 38, 38)
    return rgb, np.zeros_like(u)


def mud(u: Floats, v: Floats, seed: int) -> tuple[Floats, Floats]:
    """Dark wet mud, churned by hooves, with puddles catching the sky."""
    rgb = _toned(
        (104, 84, 60), 1 + _patches(u, v, 1.8, seed) * 0.26 + _grain(u, v, seed + 1, 0.12) * 0.2
    )
    hoof = table_hash(np.floor(u / 0.3), np.floor(v / 0.3), seed + 2) > 0.86
    rgb[hoof] *= 0.76
    wet = noise(u, v, 1.6, seed + 3)
    rgb = _mix(rgb, (78, 64, 48), np.clip((wet - 0.62) * 5, 0, 0.7))
    rgb = _mix(rgb, (118, 124, 122), np.clip((wet - 0.78) * 8, 0, 0.6))
    return rgb, np.zeros_like(u)


SURFACES: dict[str, Texture] = {
    "earth": earth,
    "gravel": gravel,
    "setts": setts,
    "flagstones": flagstones,
    "asphalt": asphalt,
    "concrete": concrete,
    "sand": sand,
    "cinders": cinders,
    "mud": mud,
}


def lay(
    p: Painter,
    outline: Sequence[tuple[float, float]],
    surface: str,
    *,
    kerb: bool = False,
    fray: float = FRAY,
    seed: int = 0,
) -> None:
    """Lays `surface` over the polygon `outline` in painter units, its edge frayed `fray` metres
    into the grass with tufts of it growing in, or ending at a kerb; its stones lie along the
    walls of the models drawn now, turned with them (painter.turned_on_ground)."""
    k = fineness()
    ax, ay = p.anchor
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon([(ax + x * k, ay + y * k) for x, y in outline], fill=255)
    box = mask.getbbox()
    if box is None:
        return
    pad = round(fray * METRE * k) + 2
    x0, y0 = max(box[0] - pad, 0), max(box[1] - pad, 0)
    x1, y1 = min(box[2] + pad, p.image.width), min(box[3] + pad, p.image.height)
    part = mask.crop((x0, y0, x1, y1))
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    x = (px + 0.5 - ax) / (k * METRE)
    y = (py + 0.5 - ay) / (k * METRE)
    u, v = turned_back((x + 2 * y) / 2, (x - 2 * y) / 2)
    rgb, tufts = SURFACES[surface](u, v, seed)
    inside = np.asarray(part, dtype=np.float32) / 255
    if kerb:
        alpha = inside
        core = part.filter(ImageFilter.MinFilter(_odd(KERB * METRE * k * 2)))
        band = (inside > 0.5) & (np.asarray(core, dtype=np.float32) < 128)
        stone = (
            np.asarray(KERB_STONE, np.float32) * (1 + _grain(u, v, seed + 40, 0.3) * 0.1)[..., None]
        )
        rgb[band] = stone[band]
    else:
        metre = METRE * k
        soft = np.asarray(part.filter(ImageFilter.GaussianBlur(fray * metre)), np.float32) / 255
        far = np.asarray(part.filter(ImageFilter.GaussianBlur(FRAY_TUFTS * metre)), np.float32)
        wobble = noise(u, v, 0.9, seed + 41) * 0.6 + noise(u, v, 0.3, seed + 42) * 0.4 - 0.5
        alpha = np.clip((soft - 0.5 + wobble * 0.7) * 8, 0, 1)
        deep = np.clip((1 - far / 255) * 2.2, 0, 1) ** 1.5
        edge_tufts = (noise(u, v, 0.32, seed + 43) > 1 - 0.5 * deep).astype(np.float32)
        alpha *= 1 - np.clip(edge_tufts * (deep > 0.05) + tufts, 0, 1)
    pixels = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    layer = Image.new("RGBA", p.image.size, (0, 0, 0, 0))
    layer.paste(Image.fromarray(pixels, "RGBA"), (x0, y0))
    p.image.alpha_composite(layer)


def lay_ground(
    p: Painter,
    f: Frame,
    corners: Sequence[tuple[float, float]],
    surface: str,
    *,
    kerb: bool = False,
    fray: float = FRAY,
    seed: int = 0,
) -> None:
    """Lays `surface` over the ground inside `corners` (u, v in metres of the frame `f`)."""
    lay(p, [f.at(u, v) for u, v in corners], surface, kerb=kerb, fray=fray, seed=seed)


def _odd(n: float) -> int:
    return max(3, int(n) | 1)

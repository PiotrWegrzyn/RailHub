"""Pictures of what grows on the farms of the old game, for the map of the new one: the crops of its fields as strips that run
along their rows, and the plants of its groves each on a sheet of its own.

    PYTHONPATH=src uv run python godot/blender/build_crops.py

writes `godot/textures/crops.webp`, a strip under the other, each going on where it begins; `godot/textures/groves.webp`; and
`godot/models/crops.json`, which says where on them each lies, how big it stands and how far apart, in metres, and what grows on
each kind of farm, where it is hot and where it is not."""

import json
import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
import potato_row
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art import groves, stands
from railroads.ui.pixel.art.crops import CROPS, MILD_CROPS
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.painter import Sprite, drawn_at
from railroads.ui.pixel.crops import TUFT_GAP
from railroads.ui.pixel.ground_palette import GROVES

GODOT = Path(__file__).resolve().parents[1]
ACROSS = CELL_METRES / PIXEL_CELL_WIDTH
"""How many metres of the ground an art pixel of the old game is across, and how many metres up (`groves.METRES`)."""
UP = groves.METRES
SLOPE = math.tan(stands.ROW_TURNS[0]) * TILT
"""How far down the old picture a row runs for every step to the right."""
FINE = 96
STALKS = {"wheat", "rice", "flax"}
"""Crops drawn stalk by stalk, a dot wide each, which only look right at about the size they were drawn for."""
STALK_FINE = 56
PHOTOGRAPHED = {"potato": potato_row}
"""Crops grown leaf by leaf in Blender and photographed, each by a script of its own that says which `PICTURE` it is, `WIDE` dots across,
how many metres of a row that shows (`LONG`), how high it stands (`TALL`), how far apart its rows are (`APART`) and how else they
stand (`STANDS`), as `game/map/crops.gd` reads it."""
WIDE, DENSE = 1024, 28.0
"""How wide the sheet of strips is, and how many dots a metre up takes on either."""
PAD = 4
LOOKS = 3


def no_ground(self: stands.Stand, under: object, cut: object) -> None:
    """The earth a crop stands on is the field's business."""


def pasted(sheet: np.ndarray, picture: np.ndarray, left: float, top: float) -> None:
    """Lays a picture over a strip that goes on where it begins."""
    x0, y0 = round(left), round(top)
    high, wide = picture.shape[:2]
    rows = np.arange(high) + y0
    inside = (rows >= 0) & (rows < sheet.shape[0])
    cols = (np.arange(wide) + x0) % sheet.shape[1]
    part = picture[inside]
    here = np.ix_(rows[inside], cols)
    sheet[here] = part + sheet[here] * (1 - part[..., 3:])


def level(sprite: Sprite, fine: float, across: float) -> tuple[np.ndarray, float, float]:
    """A stretch of a row as seen square from its side: its picture with the row laid level, `across` dots to a metre along it and
    DENSE up, and where on it the middle of the stretch lies."""
    image = np.asarray(sprite.image.convert("RGBA"), np.float32) / 255
    image[..., :3] *= image[..., 3:]
    ax, ay = sprite.anchor
    along = fine / ACROSS * math.cos(stands.ROW_TURNS[0])
    grow_x, grow_y = across / along, DENSE * UP / fine
    drop = abs(SLOPE) * image.shape[1]
    wide, high = math.ceil(image.shape[1] * grow_x), math.ceil((image.shape[0] + 2 * drop) * grow_y)
    foot = ay + drop
    layers = []
    for k in range(4):
        layer = Image.fromarray(image[..., k])
        # finer first, so that shrinking it afterwards leaves its edges smooth
        size = (wide * 2, high * 2)
        a, e = 1 / grow_x / 2, 1 / grow_y / 2
        matrix = (a, 0.0, 0.0, SLOPE * a, e, -SLOPE * ax - drop)
        layers.append(
            np.asarray(
                layer.transform(size, Image.Transform.AFFINE, matrix, Image.Resampling.BILINEAR)
            )
        )
    big = np.stack(layers, axis=-1)
    small = big.reshape(high, 2, wide, 2, 4).mean(axis=(1, 3))
    return small, ax * grow_x, foot * grow_y


def strip(
    draw: Callable[[int], Sprite], looks: int, many: int, gap: float, tall: float, fine: float
) -> tuple[np.ndarray, float]:
    """A strip of `many` stretches of a row `gap` art pixels apart, as high as `tall` metres, and how long it is in metres."""
    long = many * gap * ACROSS
    across = WIDE / long
    sheet = np.zeros((math.ceil(tall * DENSE), WIDE, 4), np.float32)
    with drawn_at(fine):
        pictures = [level(draw(k), fine, across) for k in range(looks)]
    for k in range(many):
        picture, ax, ay = pictures[k % looks]
        pasted(sheet, picture, (k + 0.5) * gap * ACROSS * across - ax, sheet.shape[0] - ay)
    return sheet, long


def photographed(path: Path) -> np.ndarray:
    """A strip photographed in Blender, its colours multiplied by how much a dot covers."""
    picture = Image.open(path).convert("RGBA")
    sheet = np.asarray(picture, np.float32) / 255
    return np.dstack([sheet[..., :3] * sheet[..., 3:], sheet[..., 3]])


def cropped(sheet: np.ndarray) -> np.ndarray:
    """A strip without the empty rows over it."""
    used = np.flatnonzero(sheet[..., 3].max(axis=1) > 0.02)
    return sheet[max(0, used[0] - 1) :]


def plant(draw: Callable[[int], Sprite], look: int) -> tuple[np.ndarray, dict]:
    with drawn_at(FINE):
        sprite = draw(look)
    image = np.asarray(sprite.image.convert("RGBA"), np.float32) / 255
    image[..., :3] *= image[..., 3:]
    used = image[..., 3] > 0.02
    rows, cols = np.flatnonzero(used.any(axis=1)), np.flatnonzero(used.any(axis=0))
    top, bottom, left, right = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    ax, ay = sprite.anchor
    stands_ = {
        "left": round((left - ax) / FINE * ACROSS, 3),
        "right": round((right - ax) / FINE * ACROSS, 3),
        "low": round((ay - bottom) / FINE * UP, 3),
        "high": round((ay - top) / FINE * UP, 3),
    }
    size = (
        math.ceil((stands_["right"] - stands_["left"]) * DENSE),
        math.ceil((stands_["high"] - stands_["low"]) * DENSE),
    )
    cut = image[top:bottom, left:right]
    layers = [
        np.asarray(Image.fromarray(cut[..., k]).resize(size, Image.Resampling.BOX))
        for k in range(4)
    ]
    return np.stack(layers, axis=-1), stands_


def saved(sheet: np.ndarray, path: Path) -> None:
    """Writes a sheet whose colours are multiplied by how much a dot covers, each as it is, and beside what covers nothing the
    colour of what is next to it, so that nothing dark shows round a plant from afar."""
    cover = sheet[..., 3:]
    rgb, seen = sheet[..., :3].copy(), cover.copy()
    for _ in range(6):
        around = sum(
            np.roll(np.dstack([rgb, seen]), way, axis=(0, 1))
            for way in ((0, 1), (0, -1), (1, 0), (-1, 0))
        )
        bare = seen[..., 0] < 0.02
        rgb[bare], seen[bare] = around[bare][:, :3], around[bare][:, 3:]
        most = np.maximum(seen, 1.0)
        rgb, seen = rgb / most, seen / most
    plain = np.where(seen > 1e-3, rgb / np.maximum(seen, 1e-3), 0.0)
    rgba = np.clip(np.round(np.dstack([plain, cover]) * 255), 0, 255).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(path, quality=92, method=6, exact=True)
    print(path.name, rgba.shape[1], "x", rgba.shape[0], f"{path.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    stands.Stand.lay = no_ground
    groves._on_shadow = lambda tree, radius: tree
    strips: list[tuple[str, np.ndarray, float, float]] = []
    own = {}
    for crop in (*CROPS.values(), *MILD_CROPS.values()):
        if crop.name in PHOTOGRAPHED:
            row = PHOTOGRAPHED[crop.name]
            strips.append((crop.name, photographed(row.PICTURE), row.LONG, row.APART))
            own[crop.name] = {"tall": round(row.TALL, 3)} | row.STANDS
            continue
        fine = STALK_FINE if crop.name in STALKS else FINE
        sheet, long = strip(crop.tuft, 6, 6, TUFT_GAP, crop.tall * UP * 1.6 + 1.0, fine)
        strips.append((crop.name, cropped(sheet), long, crop.pitch * ACROSS))
    trees = []
    for grove in GROVES.values():
        draw, looks = groves.GROVE_PLANTS[grove.plant]
        if grove.soil is None:
            trees += [(grove.plant, *plant(draw, look)) for look in range(min(looks, LOOKS))]
            continue
        many = round(6 * TUFT_GAP / grove.gap)
        sheet, long = strip(draw, looks, many, grove.gap, grove.tall * UP + 3.0, FINE)
        strips.append((grove.plant, cropped(sheet), long, grove.pitch * CELL_METRES))
    high = sum(len(strip[1]) + PAD for strip in strips) + PAD
    high += -high % 4
    farms = {
        kind.value: [crop.name, MILD_CROPS.get(kind, crop).name] for kind, crop in CROPS.items()
    }
    farms |= {kind.value: [grove.plant] * 2 for kind, grove in GROVES.items()}
    whole, at, told = (
        np.zeros((high, WIDE, 4), np.float32),
        PAD,
        {"farms": farms, "rows": {}, "plants": {}},
    )
    for name, sheet, long, apart in strips:
        whole[at : at + len(sheet)] = sheet
        told["rows"][name] = {
            "top": round(at / high, 5),
            "bottom": round((at + len(sheet)) / high, 5),
            "tall": round(len(sheet) / DENSE, 3),
            "long": round(long, 3),
            "apart": round(apart, 3),
        } | own.get(name, {})
        at += len(sheet) + PAD
    saved(whole, GODOT / "textures" / "crops.webp")
    trees.sort(key=lambda one: -one[1].shape[0])
    x = y = PAD
    row, spots = 0, []
    for _, picture, _ in trees:
        if x + picture.shape[1] + PAD > WIDE:
            x, y, row = PAD, y + row + PAD, 0
        spots.append((x, y))
        x, row = x + picture.shape[1] + PAD, max(row, picture.shape[0])
    high = y + row + PAD
    high += -high % 4
    whole = np.zeros((high, WIDE, 4), np.float32)
    for (name, picture, stood), (left, top) in zip(trees, spots, strict=True):
        tall, wide = picture.shape[:2]
        whole[top : top + tall, left : left + wide] = picture
        place = [left / WIDE, top / high, wide / WIDE, tall / high]
        told["plants"].setdefault(name, {"looks": []})["looks"].append(
            stood | {"place": [round(c, 5) for c in place]}
        )
    for grove in GROVES.values():
        if grove.soil is None:
            told["plants"][grove.plant]["apart"] = round(grove.gap * ACROSS, 3)
    saved(whole, GODOT / "textures" / "groves.webp")
    (GODOT / "models" / "crops.json").write_text(json.dumps(told, indent=1) + "\n")


if __name__ == "__main__":
    main()

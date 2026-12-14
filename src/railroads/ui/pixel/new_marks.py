"""The glow round the buildings that came up over the year behind: light in the colour of each
one's rarity, running round its shape and cut away where anything stands before it, so it hides
nothing.

Each glow is a picture worked out once for the zoom it shows at, from the building's own sprite
and those standing before it, and laid over the map see-through as it fades, so it costs a frame
no more than a building's picture does. Pictures are made a few a frame (BUDGET_S), and again only
once what stands before their building changed. Zoomed out to the board, where buildings are
badges, it is a ring round the badge."""

import math
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cache

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image, ImageFilter

from railroads.sim.constructions import BuildingKind, Constructions
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.ports import TIER_COLOURS, Tier
from railroads.sim.rarity import RARITY
from railroads.sim.summaries import NewBuildings
from railroads.ui.building_spots import cell_spots
from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.before_trains import sprite_pixels
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import Scenery, buildings_drawn
from railroads.ui.pixel.stand_shader import sheet_for
from railroads.ui.pixel.world import PixelWorld
from railroads.ui.theme import rgba_u32

type Box = tuple[int, int, int, int]
# The buildings a month put up, as its card lists them.
type Group = tuple[NewBuildings, ...]
# The months marked, newest first, each with how strongly its buildings glow, from 0 to 1.
type Marked = Sequence[tuple[Group, float]]

# The finest a glow is worked out, in pixels to an art pixel: light needs no more.
FINEST = 12
# How fine what stands before a building is cut out of its glow, in pixels to an art pixel.
COVER = 4
# How long a frame may spend on working glows out, in seconds: one at least is done.
BUDGET_S = 0.004
# How far round a building its glow reaches and how wide its bright edge is, in points on the
# screen, at the furthest of the close zooms and at the closest.
REACH = (10.0, 24.0)
EDGE = (1.8, 3.0)
CLOSEST = 12
# How much whiter than the colour of the rarity the bright edge is.
WHITER = 0.25
# How far from where a building stands the scenery may have moved it, off track or a river, in art
# pixels.
MOVED = 14.0
# How much further down the map than a building something must stand to stand before it, in art
# pixels.
STANDS_BEFORE = 0.75
# How much of a glow behind a mountain shows, as through the mist the building shows through.
IN_MIST = 0.5
# How far from a building's parts its glow still runs round rather than between them, in art pixels.
GAP = 3
# On the board: the ring's picture, in pixels across, and how much of it across is the hole the
# badge shows through; how big the hole is, in points: at no width of a cell and for each point of
# it, so the rings of cells side by side in a crowded town stay apart; and from how wide a cell
# every new building has a ring of its own rather than its cell one for the rarest.
RING = 96
HOLE = 0.5
HOLE_POINTS = (1.0, 0.25)
RINGS_APART_FROM = 16
RARER = {tier: n for n, tier in enumerate(Tier)}


@dataclass(frozen=True, eq=False)
class _Spot:
    """A glowing building as it is drawn: which month's it is, its sprite, the art pixel it shows
    at, how far the ground lifts it there, its rarity and whether it stands behind peaks."""

    group: Group
    sprite: int
    x: float
    y: float
    lift: float
    tier: Tier
    behind: bool

    @property
    def place(self) -> tuple[int, float, float]:
        return self.sprite, self.x, self.y


@dataclass(frozen=True)
class _Picture:
    """A glow at one zoom: its texture, the box of art pixels it fills and what stood before its
    building when it was made."""

    texture: hello_imgui.TextureGpu
    box: Box
    before: bytes


class NewMarks:
    """The glow of the new buildings close up."""

    def __init__(self, world: PixelWorld) -> None:
        self._world = world
        # The months and the scenery the spots were found in, and the spots of those that
        # changed being found, over several frames.
        self._found: tuple[tuple[Group, ...], Scenery | None] = ((), None)
        self._finding: Iterator[list[_Spot] | None] | None = None
        self._spots: list[_Spot] = []
        # The pictures for the zooms shown last, by the screen pixels to an art pixel and the
        # building's place, and those known to be as the scenery is now.
        self._pictures: dict[int, dict[tuple[int, float, float], _Picture]] = {}
        self._checked: set[tuple[int, tuple[int, float, float]]] = set()

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        marked: Marked,
        origin: tuple[int, int],
        scale: int,
        density: int,
        clip: tuple[Vec2, Vec2],
    ) -> bool:
        """Lays the glow round the buildings on screen over the map drawn from `origin`, `scale`
        points to an art pixel; returns whether all of it was ready."""
        until = time.perf_counter() + BUDGET_S
        ready = self._find(tuple(group for group, _ in marked), until)
        shows = {id(group): rgba_u32((1.0, 1.0, 1.0, share)) for group, share in marked}
        device = scale * density
        pictures = self._pictures.pop(device, {})
        self._pictures[device] = pictures
        while len(self._pictures) > 2:
            del self._pictures[next(iter(self._pictures))]
        left, top = (clip[0][0] - origin[0]) / scale, (clip[0][1] - origin[1]) / scale
        right, bottom = (clip[1][0] - origin[0]) / scale, (clip[1][1] - origin[1]) / scale
        made = False
        for spot in self._spots:
            tint = shows.get(id(spot.group))
            if tint is None:
                continue
            x0, y0, x1, y1 = box = _reach(self._world, spot, scale)
            if x1 < left or x0 > right or y1 < top or y0 > bottom:
                continue
            picture = pictures.get(spot.place)
            if (device, spot.place) not in self._checked:
                if made and time.perf_counter() > until:
                    ready = False
                else:
                    made = True
                    fresh = self._made(spot, box, picture, scale, density, until)
                    ready &= fresh is not None
                    if fresh is not None:
                        picture = pictures[spot.place] = fresh
                        self._checked.add((device, spot.place))
            if picture is None:
                continue
            draw_list.add_image(
                imgui.ImTextureRef(picture.texture.texture_id()),
                (origin[0] + x0 * scale, origin[1] + y0 * scale),
                (origin[0] + x1 * scale, origin[1] + y1 * scale),
                (0.0, 0.0),
                (1.0, 1.0),
                tint,
            )
        return ready

    def _find(self, groups: tuple[Group, ...], until: float) -> bool:
        """Finds where the buildings stand once the months marked or the scenery changed, until
        time.perf_counter() is at `until`, the spots found before showing meanwhile; returns
        whether all are found."""
        if self._found[0] != groups or self._found[1] is not self._world.scenery:
            self._found = groups, self._world.scenery
            self._finding = _finding(self._world, groups)
        if self._finding is None:
            return True
        for spots in self._finding:
            if spots is not None:
                self._spots, self._finding = spots, None
                self._checked.clear()
                places = {spot.place for spot in spots}
                for device, pictures in self._pictures.items():
                    self._pictures[device] = {
                        place: kept for place, kept in pictures.items() if place in places
                    }
                return True
            if time.perf_counter() > until:
                break
        return False

    def _made(
        self,
        spot: _Spot,
        box: Box,
        kept: _Picture | None,
        scale: int,
        density: int,
        until: float,
    ) -> _Picture | None:
        """The picture of a glow as the scenery is now: the one `kept` if the same stands before
        the building as when it was made, or a new one; None until what stands there is worked
        out."""
        scenery = self._world.scenery
        before = _before(self._world, spot, scenery, box)
        stands = np.stack(
            [scenery.sprite[before], scenery.x[before], scenery.y[before] - scenery.lift[before]]
        ).tobytes()
        if kept is not None and kept.before == stands:
            return kept
        stood = _stood(self._world, box, until)
        if stood is None:
            return None
        return _picture(self._world, spot, box, stood, scale, density, stands)


def newest(
    marked: Sequence[Group], count: Mapping[tuple[Cell, BuildingKind], int]
) -> list[tuple[Group, NewBuildings, list[int]]]:
    """Which of the buildings the months marked, newest first, put up still stand: each with
    which of its kind in its cell they are, `count` of them there now. Those of a kind in a cell
    stand in the order they were built, and one going leaves the last place empty."""
    taken: set[tuple[Cell, BuildingKind, int]] = set()
    found = []
    for group in marked:
        for one in group:
            last = min(one.stood + one.count, count.get((one.cell, one.kind), 0))
            theirs = [n for n in range(one.stood, last) if (one.cell, one.kind, n) not in taken]
            taken |= {(one.cell, one.kind, n) for n in theirs}
            if theirs:
                found.append((group, one, theirs))
    return found


def _standing(
    constructions: Constructions, groups: Sequence[Group]
) -> list[tuple[Group, NewBuildings, list[int]]]:
    """The marked buildings that still stand (newest)."""
    count: dict[tuple[Cell, BuildingKind], int] = {}
    for cell in {one.cell for group in groups for one in group}:
        for building in constructions.buildings_at(cell):
            count[cell, building.kind] = count.get((cell, building.kind), 0) + 1
    return newest(groups, count)


def _finding(world: PixelWorld, groups: tuple[Group, ...]) -> Iterator[list[_Spot] | None]:
    """Where the marked buildings stand in the world's scenery, None for each looked for and all
    of them at the end. One not drawn yet is left out until the scenery is put up anew."""
    constructions, scenery, projection = world.constructions, world.scenery, world.projection
    spots = []
    for group, one, theirs in _standing(constructions, groups):
        drawn = [
            d for d in buildings_drawn(constructions, one.cell, world.sheet) if d[0] == one.kind
        ]
        for n in theirs:
            _, x, y, sprite = drawn[n]
            px, py = (float(v) for v in projection.to_pixels(x, y))
            same = np.flatnonzero(scenery.sprite == sprite)
            away = np.hypot(scenery.x[same] - px, (scenery.y[same] - py) * 2)
            if away.size and away.min() <= MOVED:
                at = int(same[away.argmin()])
                lift = float(scenery.lift[at])
                shown = float(scenery.x[at]), float(scenery.y[at]) - lift
                behind = bool(scenery.behind_peaks[at])
                spots.append(_Spot(group, sprite, *shown, lift, RARITY[one.kind], behind))
        yield None
    yield spots


def _reach(world: PixelWorld, spot: _Spot, scale: int) -> Box:
    """The box of art pixels a glow may fill."""
    ax, ay = world.sheet.anchors[spot.sprite].tolist()
    wide, tall = world.sheet_sizes[spot.sprite].tolist()
    room = _at_zoom(REACH, scale) / scale + 1
    left, top = spot.x - ax, spot.y - ay
    return (
        math.floor(left - room),
        math.floor(top - room),
        math.ceil(left + wide + room),
        math.ceil(top + tall + room),
    )


def _at_zoom(sizes: tuple[float, float], scale: int) -> float:
    """A size in points at a zoom, between that at the furthest and the closest."""
    share = math.log(scale) / math.log(CLOSEST)
    return sizes[0] + (sizes[1] - sizes[0]) * share


def _before(world: PixelWorld, spot: _Spot, scenery: Scenery, box: Box) -> npt.NDArray[np.intp]:
    """Which of what stands in a scenery may hide a glow filling `box`."""
    left, top, right, bottom = box
    ax, ay = world.sheet.anchors[scenery.sprite].T
    wide, tall = world.sheet_sizes[scenery.sprite].T
    x, y = scenery.x - ax, scenery.y - scenery.lift - ay
    near = scenery.y > spot.y + spot.lift + STANDS_BEFORE
    near &= (x < right) & (x + wide > left) & (y < bottom) & (y + tall > top)
    return np.flatnonzero(near & ~scenery.flat & ~scenery.under_track)


def _stood(world: PixelWorld, box: Box, until: float) -> list[Scenery] | None:
    """What stands in the chunks a box of art pixels lies in; None until all of it is worked
    out."""
    across, down = world.projection.chunks
    chunks = [
        (cx, cy)
        for cy in range(max(0, box[1] // CHUNK), min(down - 1, box[3] // CHUNK) + 1)
        for cx in range(max(0, box[0] // CHUNK), min(across - 1, box[2] // CHUNK) + 1)
    ]
    if not all(world.scenery_ready(chunk, until) for chunk in chunks):
        return None
    return [world.scenery_in(*chunk) for chunk in chunks]


def _picture(
    world: PixelWorld,
    spot: _Spot,
    box: Box,
    stood: list[Scenery],
    scale: int,
    density: int,
    before: bytes,
) -> _Picture:
    fine = sheet_for(scale * density)
    while fine > FINEST:
        fine = sheet_for(fine // 2)
    left, top, right, bottom = box
    size = (bottom - top) * fine, (right - left) * fine
    # How many pixels of the picture a point on the screen is.
    point = fine / scale
    own = np.zeros(size, dtype=np.uint8)
    _lay(own, spot.sprite, spot.x - left, spot.y - top, fine)
    own = own.astype(np.float32) / 255
    shape = _filled(np.clip((own - 0.45) / 0.35, 0.0, 1.0), fine)
    line, light = _glow(shape, _at_zoom(REACH, scale) * point, _at_zoom(EDGE, scale) * point)
    shows = np.maximum(line, light) * (1 - np.maximum(own, shape))
    shows *= 1 - _hidden(world, spot, stood, box, size)
    if spot.behind and world.through_mist(spot.x, spot.y - 3) is not None:
        shows *= IN_MIST
    texture = hello_imgui.create_texture_gpu_from_rgba_data(_coloured(spot.tier, line, shows))
    return _Picture(texture, box, before)


def _glow(shape: FloatArray, reach: float, edge: float) -> tuple[FloatArray, FloatArray]:
    """The bright edge round a shape and the light fading away from it, `edge` and `reach` pixels
    wide."""
    line = np.clip(_blurred(shape, edge * 0.6) * 3.2, 0.0, 1.0)
    return line, np.clip(_blurred(line, reach * 0.42) * 1.35, 0.0, 1.0) * 0.85


def _coloured(tier: Tier, line: FloatArray, shows: FloatArray) -> npt.NDArray[np.uint8]:
    """A glow's RGBA bytes: its rarity's colour as bright as it goes, whiter along the edge."""
    pixels = np.empty((*shows.shape, 4), dtype=np.uint8)
    brightest = max(TIER_COLOURS[tier])
    for channel, value in enumerate(TIER_COLOURS[tier]):
        lit = 255 * value / brightest
        pixels[..., channel] = lit + (255 - lit) * WHITER * line
    pixels[..., 3] = 255 * np.clip(shows, 0.0, 1.0)
    return pixels


def _hidden(
    world: PixelWorld, spot: _Spot, stood: list[Scenery], box: Box, size: tuple[int, int]
) -> FloatArray:
    """How much of each pixel of a glow's picture of this `size` what stands before its building
    hides: worked out at COVER pixels to an art pixel, from a sheet always at hand."""
    left, top, right, bottom = box
    hidden = np.zeros(((bottom - top) * COVER, (right - left) * COVER), dtype=np.uint8)
    seen = {spot.place}
    for scenery in stood:
        for i in _before(world, spot, scenery, box).tolist():
            x, y = float(scenery.x[i]), float(scenery.y[i] - scenery.lift[i])
            place = int(scenery.sprite[i]), x, y
            if place not in seen:
                seen.add(place)
                _lay(hidden, place[0], x - left, y - top, COVER)
    picture = Image.fromarray(hidden).resize((size[1], size[0]), Image.Resampling.BILINEAR)
    return np.asarray(picture, dtype=np.float32) / 255


def _lay(on: npt.NDArray[np.uint8], sprite: int, x: float, y: float, fine: int) -> None:
    """Lays how opaque a sprite standing at art pixel (x, y) is `on` a picture."""
    pixels, (ax, ay) = sprite_pixels(sprite, fine)
    left, top = round(x * fine) - int(ax), round(y * fine) - int(ay)
    tall, wide = pixels.shape[:2]
    x0, x1 = max(0, left), min(on.shape[1], left + wide)
    y0, y1 = max(0, top), min(on.shape[0], top + tall)
    if x0 < x1 and y0 < y1:
        part = on[y0:y1, x0:x1]
        np.maximum(part, pixels[y0 - top : y1 - top, x0 - left : x1 - left, 3], out=part)


def _filled(shape: FloatArray, fine: int) -> FloatArray:
    """A building's shape with the gaps between its parts filled, such as those between the huts
    and trees of a camp, so light runs round all of it rather than into them."""
    tall, wide = shape.shape[0] // fine, shape.shape[1] // fine
    solid = shape.reshape(tall, fine, wide, fine).mean(axis=(1, 3)) > 0.5
    closed = ~_grown(~_grown(np.pad(solid, GAP)))[GAP:-GAP, GAP:-GAP]
    picture = Image.fromarray(closed.astype(np.uint8) * 255)
    smooth = picture.resize((shape.shape[1], shape.shape[0]), Image.Resampling.BICUBIC)
    soft = np.asarray(smooth.filter(ImageFilter.GaussianBlur(fine)), dtype=np.float32) / 255
    return np.maximum(shape, np.clip((soft - 0.5) * fine + 0.5, 0.0, 1.0))


def _grown(solid: npt.NDArray[np.bool_]) -> npt.NDArray[np.bool_]:
    """A shape grown by GAP pixels every way."""
    out = solid.copy()
    for dy in range(-GAP, GAP + 1):
        for dx in range(-GAP, GAP + 1):
            if 0 < dx * dx + dy * dy <= GAP * GAP + 1:
                out |= np.roll(solid, (dy, dx), axis=(0, 1))
    return out


def _blurred(values: FloatArray, radius: float) -> FloatArray:
    picture = Image.fromarray(np.rint(values * 255).astype(np.uint8))
    return np.asarray(picture.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255


@dataclass(frozen=True, eq=False)
class _Ring:
    """A marked building on the board: its month, its rarity, where its badge lies, in cells, and
    whether it is the rarest of those marked in its cell."""

    group: Group
    tier: Tier
    x: float
    y: float
    rarest: bool


class BoardMarks:
    """The rings round the badges of the new buildings on the zoomed-out board."""

    def __init__(self) -> None:
        self._found: tuple[tuple[Group, ...], int] | None = None
        self._rings: list[_Ring] = []

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        constructions: Constructions,
        camera: IsoCamera,
        marked: Marked,
        center: Vec2,
        clip: tuple[Vec2, Vec2],
    ) -> None:
        groups = tuple(group for group, _ in marked)
        if self._found != (groups, constructions.version):
            self._found = groups, constructions.version
            self._rings = _rings(constructions, groups)
        if not self._rings:
            return
        shows = {id(group): rgba_u32((1.0, 1.0, 1.0, share)) for group, share in marked}
        half = (HOLE_POINTS[0] + HOLE_POINTS[1] * camera.cell_width) / HOLE
        apart = camera.cell_width >= RINGS_APART_FROM
        (left, top), (right, bottom) = clip
        xs, ys = camera.to_screen(
            np.array([ring.x for ring in self._rings]),
            np.array([ring.y for ring in self._rings]),
            center,
        )
        for ring, x, y in zip(self._rings, xs.tolist(), ys.tolist(), strict=True):
            if not (left - half < x < right + half and top - half < y < bottom + half):
                continue
            if not apart and not ring.rarest:
                continue
            draw_list.add_image(
                imgui.ImTextureRef(_ring_texture(ring.tier).texture_id()),
                (x - half, y - half),
                (x + half, y + half),
                (0.0, 0.0),
                (1.0, 1.0),
                shows[id(ring.group)],
            )


def _rings(constructions: Constructions, groups: tuple[Group, ...]) -> list[_Ring]:
    """A ring for each marked building that still stands, the rarest last, over the others."""
    rings, crowned = [], set()
    standing = _standing(constructions, groups)
    for group, one, theirs in sorted(standing, key=lambda found: -RARER[RARITY[found[1].kind]]):
        x, y, kinds, *_ = cell_spots(constructions, one.cell)
        places = [(x[n], y[n]) for n, kind in enumerate(kinds) if kind == one.kind]
        for n in theirs:
            rings.append(_Ring(group, RARITY[one.kind], *places[n], one.cell not in crowned))
            crowned.add(one.cell)
    return rings[::-1]


@cache
def _ring_texture(tier: Tier) -> hello_imgui.TextureGpu:
    """A glowing ring in the colour of a rarity, clear inside."""
    along = (np.arange(RING) + 0.5) / (RING / 2) - 1
    away = np.hypot(along[:, None], along[None, :])
    out = np.clip((away - HOLE) / (1 - HOLE), 0.0, 1.0)
    edge = np.clip((away - HOLE) * RING / 2 + 0.5, 0.0, 1.0)
    line = np.clip(1.6 - out * 5, 0.0, 1.0) * edge
    light = 0.7 * (1 - out) ** 2 * edge
    return hello_imgui.create_texture_gpu_from_rgba_data(
        np.ascontiguousarray(_coloured(tier, line, np.maximum(line, light)))
    )

"""How the crops of fields are drawn, each field a model filling its hex before the farmyard
(railroads.ui.pixel.crops) with no fence round it: ploughed in lands with a furrow between them
along an edge of the hex, the crop sown in rows along them (Stand), thinning out into the grass of
the meadow round it at its edge, where poppies, cornflowers and daisies grow. In some fields the harvest has begun: the lands
at the front are bare, with what was brought in standing on them and people at work at the edge of
the crop still standing.

A crop of fine stalks, such as wheat or flax, is worked out at once for all the pixels of its field,
a slice of the stalks at a time from the ground up (Stand.stalks): at any pixel the slice furthest
up belongs to the stalk nearest the viewer. A crop of plants big enough to tell apart, such as maize
or potatoes, is set plant by plant along its rows (Stand.planted).

Where a minor river runs through a farm its crop stands in tufts instead, each a stretch of one row
(TUFT_LONG), which the map sets along the rows of the field up to the river's banks."""

import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import partial

import numpy as np
import numpy.typing as npt
from PIL import Image

from railroads.ui.building_spots import FARMSTEAD_HEADLAND, FARMSTEAD_OUT
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.fillers import _fill_paste, _fill_person
from railroads.ui.pixel.art.groves import M, _metres
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import _bar
from railroads.ui.pixel.ground_palette import ROW_TURNS
from railroads.ui.pixel.noise import noise

type Floats = npt.NDArray[np.float32]
type Mask = npt.NDArray[np.bool_]
# Something standing on a field: where, in art pixels on the ground from the middle of its cell, and
# its sprite.
type Thing = tuple[float, float, Sprite]

# How far a field reaches from the middle of its cell towards each edge, in art pixels, up to where
# a fence would stand and the farmyard, and how far its edge frays.
REACH = (0.5 - FENCE_INSET) * PIXEL_CELL_WIDTH - 0.6
BACK = (FARMSTEAD_OUT - FARMSTEAD_HEADLAND) * PIXEL_CELL_WIDTH - 0.5
FRAY = 0.2
# A field thins out into the meadow round it: over its last EDGE_THIN art pixels its crop stands
# less thickly, down to THINNEST of its full stand at the very edge, the earth under it fades into
# the grass over its last EDGE_EARTH, and EDGE_FLOWERS flowers of EDGE_BLOOMS, poppies, cornflowers
# and daisies, grow along that edge up to EDGE_BLOOM_HIGH art pixels over the ground.
EDGE_THIN = 1.4
THINNEST = 0.1
EDGE_EARTH = 1.1
EDGE_FLOWERS = 160
POPPY: RGB = (206, 50, 38)
CORNFLOWER: RGB = (86, 108, 196)
DAISY: RGB = (238, 236, 224)
EDGE_BLOOMS: tuple[RGB, ...] = (POPPY, CORNFLOWER, POPPY, DAISY)
EDGE_BLOOM_HIGH = 0.5
# How tall a crop may stand, in art pixels, with its field reaching all the way back.
LOW = 0.6
# How many lands it is ploughed in either side of the one in the middle, and how wide each is and
# the furrows between them, in art pixels on the ground.
LANDS = 3
LAND = 3.6
FURROW = 0.12
# A tuft of a crop by a river is TUFT_LONG art pixels of a row, thinning out over TUFT_FRAY at
# either end and bare of soil there, so that where two meet they grow into each other, grown as at
# each of TUFTS in a whole field: how far down the field its row runs, from the back to the front,
# and how far along it, both as shares of the way out from the middle.
TUFT_LONG = 4.0
TUFT_FRAY = 1.3
TUFTS = (
    (-0.22, -0.4),
    (0.2, -0.16),
    (0.42, 0.24),
    (-0.46, 0.3),
    (0.04, 0.46),
    (0.6, 0.0),
    (-0.14, 0.08),
    (0.28, -0.5),
)


@dataclass(frozen=True)
class Look:
    """One look of a field: how likely a field is to show it against the others, which way its
    lands run (ROW_TURNS), how many of them are cut, from the front of the field back, and whether
    people are at work on them."""

    share: float
    way: int
    cut: int = 0
    hands: bool = False


# The looks of most crops: the whole field standing, its lands running either way, and fields partly
# brought in.
LOOKS = (
    Look(3, 0),
    Look(3, 1),
    Look(1, 0, 2, True),
    Look(1, 1, 3),
    Look(1, 1, 1, True),
    Look(1, 0, 1),
)


@dataclass(frozen=True)
class Crop:
    """A crop: what its sprites are named after, how many rows of it are sown in a land, how a whole
    field of it is drawn in a look with a seed for everything left to chance, how a tuft of it is,
    how tall it stands in art pixels, the looks its fields have, and the name of the field with its
    surprise (railroads.ui.building_spots.EASTER_EGG_ODDS) and how that is drawn, if it has one."""

    name: str
    rows: int
    whole: Callable[[Look, int], Sprite]
    tuft: Callable[[int], Sprite]
    tall: float = 0.5
    looks: tuple[Look, ...] = LOOKS
    surprise: str | None = None
    surprised: Callable[[], Sprite] | None = None

    @property
    def pitch(self) -> float:
        """How far apart its rows are, in art pixels on the ground."""
        return LAND / self.rows

    @property
    def back(self) -> float:
        """How far back its fields reach from the middle of their cell, in art pixels on the ground:
        as much further short of the farmyard as it stands taller than LOW, so it never hides it."""
        return BACK - max(0.0, self.tall - LOW) / TILT

    @property
    def fields(self) -> str:
        """What its whole fields are named, but for the look's number."""
        return f"{self.name}_field"

    @property
    def tufts(self) -> str:
        """What its tufts are named, but for their number."""
        return f"{self.name}_tuft"

    def sprites(self) -> dict[str, Callable[[], Sprite]]:
        """Every sprite of the crop, by name."""
        return {
            **{
                f"{self.fields}_{n}": partial(self.whole, look, 900 + n)
                for n, look in enumerate(self.looks)
            },
            **({self.surprise: self.surprised} if self.surprise and self.surprised else {}),
            **{f"{self.tufts}_{n}": partial(self.tuft, n) for n in range(len(TUFTS))},
        }


def on_rows[N: (float, Floats)](along: N, across: N, way: int) -> tuple[N, N]:
    """Where on the ground, in art pixels from the middle of the cell, points `along` a field's
    rows and `across` them towards the front of the field lie, the rows running `way`."""
    turn = ROW_TURNS[way]
    ax, ay = math.cos(turn), math.sin(turn)
    sign = -1 if way else 1
    return along * ax - across * ay * sign, along * ay + across * ax * sign


def field_room(x: Floats, y: Floats, back: float = BACK) -> Floats:
    """How far inside the edge of a field reaching `back` art pixels back points (`x`, `y`) art
    pixels on the ground from the middle of its cell lie, below 0 outside it."""
    half, high = x / 2, y * math.sqrt(3) / 2
    out = np.maximum(np.abs(x), np.maximum(np.abs(half + high), np.abs(half - high)))
    return np.minimum(REACH - out, y + back)


def tuft_spot(index: int, pitch: float) -> tuple[float, float]:
    """Where in a whole field tuft `index` of a crop in rows `pitch` apart is grown as: how far
    along the rows and across them, in the middle of one."""
    down, along = TUFTS[index]
    return along * REACH, (math.floor(down * REACH / pitch) + 0.5) * pitch


class Patch:
    """A piece of ground round the middle of a cell as it is drawn, worked out for all its pixels at
    once: a spot on the ground to each pixel of its picture, the colours of what shows there and
    what stands on it."""

    def __init__(self, seed: int, k: float, reach: tuple[float, float, float]) -> None:
        """Ground reaching `reach` art pixels of the picture to either side of the middle, up it and
        down it, `k` pixels to an art pixel, everything left to chance on it picked by `seed`."""
        self.k, self.seed = k, seed
        self.rng = np.random.default_rng(seed)
        wide, up, down = (math.ceil(far * k) for far in reach)
        self.foot = (wide, up)
        yy, xx = np.mgrid[-up:down, -wide:wide].astype(np.float32) + 0.5
        self.x, self.y = xx / k, 2 * yy / k
        self.rgb = np.zeros((*xx.shape, 3), dtype=np.float32)
        self.alpha = np.zeros(xx.shape, dtype=np.float32)

    def noise(self, size: float, seed: int) -> Floats:
        """Noise over the ground varying over `size` art pixels."""
        return noise(self.x / size, self.y / size, 1.0, seed).astype(np.float32)

    def random(self) -> Floats:
        return self.rng.random(self.x.shape, dtype=np.float32)

    def earth(self, soil: RGB, size: float = 0.5) -> Floats:
        """Earth of `soil`, lighter and darker in clods about `size` art pixels across."""
        clods = 0.84 + 0.3 * self.noise(size, 3) + 0.14 * (self.random() - 0.5)
        return np.asarray(soil, np.float32) * clods[..., None]

    def stalks(
        self,
        rooted: Mask,
        tall: Floats,
        light: Floats,
        ramp: Sequence[RGB],
        nod: float,
        heads: tuple[float, Floats] | None = None,
        warmth: Floats | float = 1.0,
        head_from: float = 0.66,
    ) -> None:
        """Stands a stalk on every pixel `rooted`, `tall` pixels high, coloured by `ramp` from foot
        to tip and lit by `light` (each colour by `warmth` of it), its tip `nod` pixels aside and
        its head, from `head_from` of the way up, twice as thick: of the stalk's own colour, or on
        as many of the stalks as `heads` says, in one of its colours, picked by chance."""
        colours = np.asarray(ramp, dtype=np.float32)
        rows, cols = np.nonzero(rooted)
        order = np.argsort(rows, kind="stable")
        rows, cols = rows[order], cols[order]
        high, bright = tall[rows, cols], light[rows, cols]
        headed = np.ones(len(rows), dtype=bool)
        flowers = None
        if heads is not None:
            share, kinds = heads
            headed = self.rng.random(len(rows)) < np.broadcast_to(share, rooted.shape)[rows, cols]
            flowers = kinds[self.rng.integers(len(kinds), size=len(rows))]
        width = rooted.shape[1]
        for up in range(math.ceil(float(high.max(initial=0))) + 1):
            here = high >= up
            part = up / np.maximum(high[here], 1)
            at = part * (len(ramp) - 1)
            low = np.minimum(at.astype(np.int64), len(ramp) - 2)
            colour = colours[low] + (colours[low + 1] - colours[low]) * (at - low)[:, None]
            head = (part > head_from) & headed[here]
            if flowers is not None:
                facing = 0.84 + 0.5 * (part[head] - head_from)
                colour[head] = flowers[here][head] * facing[:, None]
            colour = colour * bright[here][:, None] ** warmth
            y = rows[here] - up
            x = cols[here] + np.rint(nod * part**2).astype(np.int64)
            for aside, dim, those in ((1, 0.8, head), (0, 1.0, np.ones(len(x), dtype=bool))):
                ok = those & (y >= 0) & (x + aside >= 0) & (x + aside < width)
                self.rgb[y[ok], x[ok] + aside] = colour[ok] * dim
                self.alpha[y[ok], x[ok] + aside] = 1

    def fleck(self, colours: Sequence[RGB], many: int, at: Mask, high: float) -> None:
        """Flecks `many` flowers in `colours` in turn over the spots `at`, up to `high` art pixels
        over the ground."""
        rng = random.Random(self.seed + 20)
        rows, cols = np.nonzero(at)
        if not len(rows):
            return
        size = max(1, round(self.k / 11))
        for n in range(many):
            spot = rng.randrange(len(rows))
            y, x = rows[spot] - round(rng.uniform(0.5, 1.0) * high * self.k), cols[spot]
            colour = np.asarray(colours[n % len(colours)], np.float32)
            self.rgb[y : y + size, x : x + size] = colour * rng.uniform(0.85, 1.2)
            self.alpha[y : y + size, x : x + size] = 1
            self.rgb[y + size - 1, x : x + size] = colour * 0.7

    def picture(self, things: Iterable[Thing] = ()) -> Sprite:
        """The field's picture with `things` standing on it, the nearest the viewer last."""
        pixels = np.concatenate([np.clip(self.rgb, 0, 255), self.alpha[..., None] * 255], axis=-1)
        image = Image.fromarray(np.rint(pixels).astype(np.uint8), "RGBA")
        for x, y, thing in sorted(things, key=lambda one: one[1]):
            _fill_paste(image, thing, self.foot[0] + x * self.k, self.foot[1] + y * TILT * self.k)
        return Sprite(image, self.foot)


class Stand(Patch):
    """A field of a crop as it is drawn: where the crop stands on it and where it is cut."""

    def __init__(self, look: Look, seed: int, crop: Crop, tuft: int | None = None) -> None:
        front = REACH / math.cos(math.pi / 6) / 2 + 1
        super().__init__(seed, fineness(), (REACH + 1.5, BACK / 2 + 2.5, front))
        self.look, self.crop = look, crop
        self.pitch = crop.pitch
        # A disc the crop is pressed flat in: where its middle lies on the ground, and its radius.
        self.pressed: tuple[float, float, float] | None = None
        turn = ROW_TURNS[look.way]
        self.along = self.x * math.cos(turn) + self.y * math.sin(turn)
        self.across = self.y * math.cos(turn) - self.x * math.sin(turn)
        if look.way:
            self.across = -self.across
        fray = (self.noise(0.9, 1) - 0.5) * 2 * FRAY + (self.noise(0.2, 2) - 0.5) * FRAY
        self.inside = field_room(self.x, self.y, crop.back) + fray
        land = self.across / LAND + 0.5
        self.land = np.clip(np.floor(land), -LANDS, LANDS).astype(np.int64)
        off = np.clip(land - self.land, 0, 1)
        self.from_furrow = np.minimum(off, 1 - off) * LAND
        self.in_row = (off * crop.rows) % 1
        self.thick = np.clip(self.inside / EDGE_THIN, THINNEST, 1).astype(np.float32)
        self.ground = sown = self.inside > 0
        self.tuft = None if tuft is None else tuft_spot(tuft, self.pitch)
        if self.tuft is not None:
            middle, row = self.tuft
            ends = TUFT_LONG / 2 - np.abs(self.along - middle)
            self.thick = np.clip(ends / TUFT_FRAY, 0, 1)
            sown = (ends > 0) & (np.abs(self.across - row) < self.pitch * 0.56)
            self.ground = sown & (ends > TUFT_FRAY * (0.8 + 0.4 * self.noise(0.25, 8)))
        cut = self.land > LANDS - look.cut
        self.cut = self.ground & cut
        self.standing = sown & ~cut & (self.from_furrow > FURROW)

    def picture(self, things: Iterable[Thing] = ()) -> Sprite:
        """The field's picture with `things` standing on it, and a whole field's flowers of the
        meadow along its edge."""
        if self.tuft is None:
            edge = (self.inside > 0) & (self.inside < EDGE_THIN)
            self.fleck(EDGE_BLOOMS, EDGE_FLOWERS, edge, EDGE_BLOOM_HIGH)
        return super().picture(things)

    @property
    def cut_lands(self) -> range:
        """The lands that are cut, the one beside the crop still standing first."""
        return range(LANDS - self.look.cut + 1, LANDS + 1)

    def wind(self) -> Floats:
        """How far the crop leans into the light where the wind runs through it, from 0 to 1, in
        long waves across the field; a tuft stands still in the middle, so tufts are all alike."""
        if self.tuft is not None:
            return np.full(self.x.shape, 0.5, dtype=np.float32)
        broad = noise(self.x / 9, self.y / 4.5, 1.0, self.seed + 4)
        return (0.7 * broad + 0.3 * noise(self.x / 3.4, self.y / 1.8, 1.0, self.seed + 7)).astype(
            np.float32
        )

    def ridges(self, soil: RGB, lit: float, dark: float) -> Floats:
        """Earth of `soil` drawn up in a ridge under every row, its side towards the light `lit`
        lighter than the other and the furrow between two ridges `dark` as bright as their tops."""
        across = (self.across / self.pitch) % 1
        top = 1 - np.abs(across - 0.5) * 2
        tone = (dark + (1 - dark) * np.sqrt(top)) * (1 + lit * (0.5 - across) * 2)
        return self.earth(soil) * tone[..., None]

    def lay(self, under: Floats, cut: Floats) -> None:
        """Lays the ground the field stands on, `under` the crop and `cut` where it is brought in,
        and the shade the crop standing throws to its right on the ground and the grass beside
        it."""
        self.rgb[:] = np.where(self.cut[..., None], cut, under)
        fading = 1.0 if self.tuft is not None else np.clip(self.inside / EDGE_EARTH, 0, 1)
        self.alpha[:] = self.ground * fading
        step = round(0.5 * self.k)
        shaded = np.zeros(self.ground.shape, dtype=np.float32)
        for n in range(1, step + 1):
            moved = np.roll(self.standing, (n // 4, n), axis=(0, 1))
            shaded = np.maximum(shaded, moved * (1 - 0.6 * n / step))
        shaded *= ~self.standing
        self.rgb *= (1 - 0.4 * shaded)[..., None]
        grass = ~self.ground & (shaded > 0)
        self.rgb[grass] = (20, 26, 16)
        self.alpha[grass] = 0.34 * shaded[grass]

    def planted(self, plants: Sequence[Sprite], gap: float, room: float = 0.3) -> list[Thing]:
        """A plant of `plants` every `gap` art pixels along every row of the crop still standing,
        each a little out of line and those of every other row in the gaps of the next, `room`
        inside the field's edge, fewer of them over the last EDGE_THIN art pixels of a whole
        field."""
        rng = random.Random(self.seed + 30)
        many, most = math.ceil(LANDS * LAND / self.pitch) + 2, math.ceil((REACH + 2) / gap)
        found = []
        for row in range(-many, many):
            middle = (row + 0.5) * self.pitch
            land = math.floor(middle / LAND + 0.5)
            for n in range(-most, most + 1):
                along = (n + 0.5 * (row % 2) + rng.uniform(-0.14, 0.14)) * gap
                across = middle + rng.uniform(-0.06, 0.06) * self.pitch
                plant = rng.choice(plants)
                thin = 1.0
                if self.tuft is None:
                    thin = min(max((self.room(along, middle) - room) / EDGE_THIN, THINNEST), 1)
                if self._grows(along, middle, land, room) and rng.random() < thin:
                    x, y = on_rows(along, across, self.look.way)
                    found.append((x, y, plant))
        return found

    def _grows(self, along: float, across: float, land: int, room: float) -> bool:
        """Whether a plant `along` the row `across` the field in `land` is in the crop standing."""
        if self.tuft is not None:
            middle, row = self.tuft
            near = abs(along - middle) < (TUFT_LONG - TUFT_FRAY) / 2
            return near and abs(across - row) < self.pitch / 2
        if land > LANDS - self.look.cut:
            return False
        if self.pressed is not None:
            x, y = on_rows(along, across, self.look.way)
            middle_x, middle_y, radius = self.pressed
            if math.hypot(x - middle_x, y - middle_y) < radius:
                return False
        return self.room(along, across) > room

    def room(self, along: float, across: float) -> float:
        """How far inside the field's edge the spot `along` its rows and `across` them lies."""
        x, y = on_rows(along, across, self.look.way)
        return float(field_room(np.float32(x), np.float32(y), self.crop.back))

    def in_lands(
        self,
        lands: Iterable[int],
        gap: float,
        off: float,
        make: Callable[[int], Callable[[], Sprite]],
        room: float = 1.3,
    ) -> list[Thing]:
        """What `make` draws for a seed, in metres, every `gap` art pixels along each of `lands`,
        `off` of a land towards the front from its middle, those of every other land in the gaps of
        the next."""
        rng = random.Random(self.seed + 40)
        found = []
        for land in lands:
            for step in range(-math.ceil(REACH / gap) - 1, math.ceil(REACH / gap) + 2):
                along = (step + 0.5 * (land % 2)) * gap + rng.uniform(-0.06, 0.06) * gap
                seed = rng.randrange(1000)
                across = (land + off) * LAND
                if self.room(along, across) > room:
                    x, y = on_rows(along, across, self.look.way)
                    found.append((x, y, _metres(make(seed))))
        return found

    def at_work(
        self, people: Sequence[Callable[[], Sprite]], spots: Sequence[float] = (-3.4, -0.2, 3.1)
    ) -> list[Thing]:
        """People at work at the edge of the crop still standing, if the look has any, each at one
        of `spots` along it."""
        if not self.look.hands:
            return []
        across = (self.cut_lands[0] - 0.33) * LAND
        return [
            (*on_rows(along, across, self.look.way), _metres(person))
            for along, person in zip(spots, people, strict=False)
        ]

    def tuft_picture(self, things: Iterable[Thing] = ()) -> Sprite:
        """The picture of the tuft alone, standing round the middle of its stretch of a row."""
        assert self.tuft is not None
        image = self.picture(things).image
        left, top, right, bottom = image.getbbox() or (0, 0, 1, 1)
        x, y = on_rows(*self.tuft, self.look.way)
        foot = (
            self.foot[0] + round(x * self.k) - left,
            self.foot[1] + round(y * TILT * self.k) - top,
        )
        return Sprite(image.crop((left, top, right, bottom)), foot)


def person(
    seed: int, kind: str, tool: Callable[[Painter], None] | None = None
) -> Callable[[], Sprite]:
    """A man or woman of the 1850s at work in the fields, with the `tool` in their hands drawn by
    it."""

    def drawn() -> Sprite:
        figure = _fill_person(0, 0, random.Random(seed), kind).sprite
        if tool is None:
            return figure
        p = Painter(8, 6, (4, 5))
        tool(p)
        picture = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        _fill_paste(picture, figure, 48, 72)
        _fill_paste(picture, p.sprite(), 48, 72)
        return Sprite(picture, (48, 72))

    return drawn


def scythe(p: Painter) -> None:
    """A scythe held low in front of a mower."""
    _bar(p, (0.35 * M, -1.25 * M), (-0.95 * M, -0.12 * M), 0.07 * M, (126, 94, 60))
    blade = [(-0.95, -0.14), (-0.5, 0.06), (0.1, 0.12), (-0.45, 0.16), (-1.0, 0.0)]
    p.polygon([(x * M, y * M) for x, y in blade], (196, 202, 206))


def hoe(p: Painter) -> None:
    """A hoe swung down into the ground."""
    _bar(p, (0.3 * M, -1.3 * M), (-0.75 * M, -0.1 * M), 0.07 * M, (136, 102, 66))
    _bar(p, (-0.95 * M, -0.2 * M), (-0.7 * M, 0.02 * M), 0.16 * M, (120, 122, 126))


def basket(p: Painter, x: float, y: float, full: RGB, rng: random.Random) -> None:
    """A wicker basket standing at (`x`, `y`) metres, heaped with what is `full` coloured."""
    wide, high = 0.42 * M, 0.42 * M
    left, foot = x * M, y * M
    p.polygon(
        [
            (left - wide * 0.8, foot),
            (left + wide * 0.8, foot),
            (left + wide, foot - high),
            (left - wide, foot - high),
        ],
        (168, 126, 74),
    )
    p.polygon(
        [
            (left + wide * 0.1, foot),
            (left + wide * 0.8, foot),
            (left + wide, foot - high),
            (left + wide * 0.1, foot - high),
        ],
        (134, 98, 58),
    )
    for _ in range(9):
        cx = left + rng.uniform(-0.8, 0.8) * wide
        cy = foot - high - rng.uniform(-0.04, 0.24) * M
        r = 0.12 * M
        p.blob(cx - r, cy - r, cx + r, cy + r, shade(full, rng.uniform(0.82, 1.16)))

"""What is laid out on the empty sixths of town cells (railroads.ui.pixel.town_fillers): gardens,
parks, squares and markets, each thing on them a sprite of its own
(railroads.ui.pixel.art.plot_things), so they stand before and behind one another, and behind and
before the buildings of their cell, as they would.

A layout (railroads.ui.pixel.plot_layouts) says what stands where on one sixth of a cell, or on two
side by side. Each cell takes its layouts in an order of its own, none of them twice, the ones the
kind of its plot has most of likeliest first (_chosen), each turned to its sixth and some of them
mirrored. Where a layout leaves a thing to chance, such as what grows in a bed, every bed of a
cell gets another (Laid.shares). Along the road each sixth is fenced by lengths of the fence of
its cell (FENCES).

Which layouts a cell takes is worked out when what stands in it changes (laid), and where everything
on them stands a chunk at a time as it is drawn (things_in), as a big town has tens of thousands."""

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import numpy.typing as npt

from railroads.sim.constructions import CELL_SPACE
from railroads.sim.grids import Cell, FloatArray, Grid, IntArray
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.plot_things import PLOT_THINGS, thing_name
from railroads.ui.pixel.art.street_life import FACINGS, PASSERS, SIDES, passer_name, road_heading
from railroads.ui.pixel.kerbside import WALKING
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.plot_layouts import FENCES, FOLK_OF, LAYOUTS, NATURE, Layout, Put
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.woods import Trees

type BoolArray = npt.NDArray[np.bool_]

# How far from its cell's middle anything on a plot shows, in art pixels: aside, up the picture and
# down it.
REACH_ASIDE = 24
REACH_UP = 20
REACH_DOWN = 12
# How much earlier than the rest of its cell what lies flat on a plot is drawn, in art pixels down
# the picture: after the ground of the cell's sixths (railroads.ui.pixel.scenery.GROUND_FIRST).
FLAT_FIRST = 0.25
# How much later than the rest of its cell the fence along the sides nearest the viewer is drawn.
FRONT_LAST = 0.1
# How far apart the numbers things are picked by lie: from one thing of a cell to the next, so that
# no two of it are alike, and from a cell to the next down the map and across it.
APART = 0.6180339887
CELLS_APART = (0.7548776662, 0.5698402910)
# How far from the middle of a cell what is laid out there reaches, in metres, and how many of the
# cell's sixths must lie free side by side for something to be.
MIDDLE_REACH = 12.5
MIDDLE_SIXTHS = 4
# How far out from the middle of its cell the foot of a building of one sixth stands, in metres,
# and how near before it, and beside it, something tall hides it.
FEET_OUT = 0.25 * CELL_METRES
HIDES = (13.0, 7.5)


@dataclass(frozen=True)
class Laid:
    """The layouts of a map's plots, one a row: which of EVERY_LAYOUT, the sixth it starts from,
    whether it is mirrored, its place among those of its cell, the cell's own number, where the
    cell's middle lies in art pixels, which of its sixths hold buildings, as bits, whether
    something is laid out in its middle or a river runs through it, and whether it is drawn under
    the track."""

    layout: IntArray
    side: IntArray
    mirrored: IntArray
    part: IntArray
    cell: IntArray
    x: FloatArray
    y: FloatArray
    built: IntArray
    centred: BoolArray
    under: BoolArray
    age: int

    def shares(self, which: IntArray, places: IntArray, salt: IntArray) -> FloatArray:
        """For each of the layouts `which` and each of the `places` of things in it, a number from
        0 to 1 to pick by, as far as can be from those of the things like it in the same cell."""
        row, col = np.divmod(self.cell[which], 1 << 16)
        down, across = CELLS_APART
        base = down * row + across * col + 0.2 * np.asarray(table_hash(row, col, 811), np.float64)
        nth = self.part[which][:, None] * 8 + places[None, :]
        return (base[:, None] + salt[None, :] * 0.317 + nth * APART) % 1.0

    def rolls(self, which: IntArray, things: int, salt: int) -> FloatArray:
        """A random number from 0 to 1 for each of the layouts `which` and each thing in it."""
        seed = self.cell[which] * 31 + self.side[which] * 7 + self.part[which]
        return np.asarray(
            table_hash(seed[:, None], np.arange(things)[None, :] + 64 * salt, 821), np.float64
        )


# Every layout there is, the fences among them, by its number.
EVERY_LAYOUT: tuple[Layout, ...] = (*LAYOUTS.values(), *FENCES.values())
_NAMES = (*LAYOUTS, *FENCES)
_NUMBERS = {name: number for number, name in enumerate(_NAMES)}
# A number for each choice of things the layouts leave to chance, so that a cell picks from it alike
# wherever it comes up and no two of it are the same (Laid.shares).
_SALTS = {
    what: number
    for number, what in enumerate(
        dict.fromkeys(one.what for lay in EVERY_LAYOUT for one in lay.puts)
    )
}


def laid(
    grid: Grid,
    projection: PixelProjection,
    sixths: Mapping[Cell, list[str | None]],
    on_track: Mapping[Cell, frozenset[int]],
    age: int,
) -> Laid:
    """The layouts of every plot of a map, given what each sixth of its town cells holds
    (railroads.ui.pixel.town_fillers.cell_sixths) and which of their corners lie on track, in an
    age of the streets."""
    found = [
        _cell_rows(row, col, tuple(kinds), on_track.get((row, col), NO_CORNERS), age)
        for (row, col), kinds in sixths.items()
        if not PLOTS.isdisjoint(kinds)
    ]
    rows = np.concatenate(found) if found else np.zeros((0, 8), dtype=np.int64)
    layout, side, mirrored, part, number, built, centred, under = rows.T
    x, y = projection.to_pixels(*grid.center(*np.divmod(number, 1 << 16)))
    return Laid(layout, side, mirrored, part, number, x, y, built, centred > 0, under > 0, age)


NO_CORNERS: frozenset[int] = frozenset()


@lru_cache(maxsize=1 << 14)
def _cell_rows(
    row: int, col: int, kinds: tuple[str | None, ...], on_track: frozenset[int], age: int
) -> IntArray:
    """The layouts of one cell as the numbers Laid holds of each, but where the cell lies."""
    chosen = _chosen(kinds, row, col, age)
    built = sum(1 << side for side, kind in enumerate(kinds) if kind not in PLOTS)
    centred = BANKS in kinds or any(EVERY_LAYOUT[layout].middle for layout, *_ in chosen)
    return np.array(
        [
            (
                *(layout, side, mirrored, part, row * (1 << 16) + col, built, centred),
                layout >= len(LAYOUTS) and not on_track.isdisjoint((side, (side + 1) % CELL_SPACE)),
            )
            for layout, side, mirrored, part in chosen
        ],
        dtype=np.int64,
    ).reshape(-1, 8)


PLOTS = frozenset(kind for layout in LAYOUTS.values() for kind in layout.often)
# The kind of the sixths a minor river runs out through, which no fence crosses.
BANKS = "riverside"


def _chosen(
    kinds: tuple[str | None, ...], row: int, col: int, age: int
) -> tuple[tuple[int, int, int, int], ...]:
    """The layouts of one cell, each with the sixth it starts from, whether it is mirrored and its
    place among them, and the fences along its plots."""
    order = _order(row, col, age)
    out: list[tuple[int, int, int, int]] = []
    used: set[str] = set()
    starred = False
    for run in _runs(kinds):
        at = 0
        middle = kinds[run[len(run) // 2]]
        if len(run) >= MIDDLE_SIXTHS and middle is not None and BANKS not in kinds:
            name = next((one for one in order[middle] if LAYOUTS[one].middle), None)
            if name is not None:
                starred |= LAYOUTS[name].star
                out.append((_NUMBERS[name], run[len(run) // 2], 0, len(out)))
        while at < len(run):
            side, kind = run[at], kinds[run[at]]
            assert kind is not None
            room = 1
            while at + room < len(run) and kinds[run[at + room]] == kind:
                room += 1
            suits = [
                name
                for name in order[kind]
                if LAYOUTS[name].sixths <= room
                and not LAYOUTS[name].middle
                and not (starred and LAYOUTS[name].star)
            ]
            if not suits:
                at += 1
                continue
            name = next((one for one in suits if one not in used), None)
            if name is None:
                used -= set(suits)
                name = suits[0]
            used.add(name)
            layout = LAYOUTS[name]
            starred |= layout.star
            mirrored = int(float(table_hash(row * 7 + side, col, 831)) < 0.5)
            out.append((_NUMBERS[name], side, mirrored, len(out)))
            fence = _fence("garden" if kind == BANKS else kind, row, col, age)
            if fence is not None:
                for n in range(layout.sixths):
                    gated = layout.gate and n == (layout.sixths - 1) * mirrored
                    form = "_banks" if kind == BANKS else "_gate" if gated else ""
                    out.append((_NUMBERS[fence + form], run[at + n], 0, 0))
            at += layout.sixths
    return tuple(out)


def _runs(kinds: tuple[str | None, ...]) -> list[list[int]]:
    """The sixths of a cell with plots on them, parted where a building stands between, each
    stretch in order round the cell."""
    free = [side for side in range(CELL_SPACE) if kinds[side] in PLOTS]
    if len(free) == CELL_SPACE:
        return [free]
    runs = []
    for side in free:
        if (side - 1) % CELL_SPACE in free:
            continue
        run = [side]
        while (run[-1] + 1) % CELL_SPACE in free:
            run.append((run[-1] + 1) % CELL_SPACE)
        runs.append(run)
    return runs


def _order(row: int, col: int, age: int) -> dict[str, list[str]]:
    """The layouts of each kind of plot in the order a cell takes them, the commoner ones
    likeliest first."""
    ranks = np.asarray(table_hash(row * 59 + col, np.arange(len(LAYOUTS)), 841), np.float64)
    out: dict[str, list[tuple[float, str]]] = {kind: [] for kind in PLOTS}
    for rank, (name, layout) in zip(ranks.tolist(), LAYOUTS.items(), strict=True):
        if layout.ages[0] <= age <= layout.ages[1]:
            for kind, often in layout.often.items():
                out[kind].append((-math.log(max(rank, 1e-6)) / often, name))
    return {kind: [name for _, name in sorted(ranked)] for kind, ranked in out.items()}


def _fence(kind: str, row: int, col: int, age: int) -> str | None:
    """The fence round the plots of a kind in a cell, or None if they lie open to the road."""
    suits = [
        (name, often)
        for name, fence in FENCES.items()
        for of, often in fence.often.items()
        if of == kind and fence.ages[0] <= age <= fence.ages[1]
    ]
    total = sum(often for _, often in suits)
    roll = float(table_hash(row, col, 851)) * total
    for name, often in suits:
        roll -= often
        if roll < 0:
            return name
    return suits[-1][0] if suits else None


@dataclass(frozen=True)
class _Choice:
    """What a spot of a layout may hold: every look, each as its sprites by the way it is turned,
    and whether they are people from the roads, lie flat, have a front to be seen and rise
    high."""

    looks: list[tuple[int, ...]]
    folk: bool
    flat: bool
    front: bool
    tall: bool


@dataclass(frozen=True)
class _Kit:
    """A layout ready to set down: where each of its things stands from the middle of its cell, in
    metres across the map and down it, by the sixth it starts from and whether it is mirrored; the
    way each is turned there, or -1 for any; its sprites, by its looks and the way it is turned,
    and how many looks it has; how often it is there and how far it strays; whether it lies flat,
    rises high and stands where something in the middle of the cell would; whether the layout is
    such a middle itself, or a fence; and what each is picked by: its place among the things like
    it, and a number those share."""

    x: FloatArray
    y: FloatArray
    way: IntArray
    sprites: IntArray
    looks: IntArray
    often: FloatArray
    strays: FloatArray
    flat: BoolArray
    tall: BoolArray
    inner: BoolArray
    middle: bool
    fence: bool
    place: IntArray
    salt: IntArray


def _turned(
    puts: list[Put], choices: list[_Choice], sixths: int
) -> tuple[FloatArray, FloatArray, IntArray]:
    """Where each thing of a layout over so many `sixths` stands and the way it is turned, by the
    sixth the layout starts from and whether it is mirrored."""
    out, across, down, turn = (
        np.array([getattr(put, name) for put in puts], dtype=np.float64)
        for name in ("out", "across", "down", "turning")
    )
    folk, front = (np.array([getattr(one, name) for one in choices]) for name in ("folk", "front"))
    x, y, way = [], [], []
    for side in range(CELL_SPACE):
        for mirrored in (False, True):
            # Mirrored, a layout over two sixths starts from the second of them.
            first = side + (sixths - 1) * mirrored
            a = math.radians(60 * first)
            c, n = math.cos(a), math.sin(a)
            aside = -across if mirrored else across
            # People are drawn the six ways roads run, half a sixth on from everything else.
            turned = np.where(folk, -turn - 1, -turn) if mirrored else turn
            turned = (turned + first) % CELL_SPACE
            # What has a front never turns its back to the viewer.
            turned = np.where(front & (turned > CELL_SPACE // 2), turned - 3, turned)
            x.append(out * c - aside * n)
            y.append(out * n + aside * c + down)
            way.append(np.where(turn < 0, -1, turned))
    shape = (CELL_SPACE, 2, len(puts))
    return (
        np.array(x).reshape(shape),
        np.array(y).reshape(shape),
        np.array(way).reshape(shape).astype(np.int64),
    )


class PlotLooks:
    """The sprites of everything on the plots of a map, and its layouts ready to set down."""

    def __init__(self, sheet: SpriteSheet) -> None:
        self._sheet = sheet
        self._kits: dict[tuple[int, int], _Kit | None] = {}
        self._choices: dict[tuple[tuple[str, ...], int], _Choice] = {}

    def __getstate__(self) -> dict[str, object]:
        return self.__dict__ | {"_kits": {}, "_choices": {}}

    def kit(self, layout: int, age: int) -> _Kit | None:
        key = (layout, age)
        if key not in self._kits:
            self._kits[key] = self._made(EVERY_LAYOUT[layout], layout >= len(LAYOUTS), age)
        return self._kits[key]

    def _made(self, layout: Layout, fence: bool, age: int) -> _Kit | None:
        found = [(put, self._choice(put.what, age)) for put in layout.puts]
        found = [(put, choice) for put, choice in found if choice.looks]
        if not found:
            return None
        puts = [put for put, _ in found]
        choices = [choice for _, choice in found]
        sprites = np.zeros(
            (len(found), max(len(one.looks) for one in choices), CELL_SPACE), np.int64
        )
        for n, choice in enumerate(choices):
            sprites[n, : len(choice.looks)] = choice.looks
        alike: dict[tuple[str, ...], int] = {}
        place = []
        for put in puts:
            place.append(alike.get(put.what, 0))
            alike[put.what] = place[-1] + 1
        x, y, way = _turned(puts, choices, layout.sixths)
        return _Kit(
            x,
            y,
            way,
            sprites,
            np.array([len(one.looks) for one in choices]),
            np.array([put.often for put in puts]),
            np.array([put.strays for put in puts]),
            np.array([one.flat for one in choices]),
            np.array([one.tall for one in choices]),
            np.array([math.hypot(put.out, put.across) < MIDDLE_REACH for put in puts]),
            layout.middle,
            fence,
            np.array(place),
            np.array([_SALTS[put.what] for put in puts]),
        )

    def _choice(self, what: tuple[str, ...], age: int) -> _Choice:
        """Every look of the things named that belong to an age."""
        key = (what, age)
        if key not in self._choices:
            self._choices[key] = self._chosen_from(what, age)
        return self._choices[key]

    def _chosen_from(self, what: tuple[str, ...], age: int) -> _Choice:
        looks: list[tuple[int, ...]] = []
        folk = flat = front = tall = False
        for name in what:
            if name in PLOT_THINGS:
                thing = PLOT_THINGS[name]
                flat, front, tall = thing.flat, thing.front, thing.tall
                if thing.ages[0] <= age <= thing.ages[1]:
                    looks += [
                        tuple(
                            self._sheet.index(thing_name(name, look, way))
                            for way in range(CELL_SPACE)
                        )
                        for look in range(thing.looks)
                    ]
            elif name in NATURE:
                family, some, tall = NATURE[name]
                every = self._sheet.variants(family)
                looks += [(every[k],) * CELL_SPACE for k in (some or range(len(every)))]
            else:
                folk = True
                looks += [
                    tuple(self._sheet.index(one) for one in self._walking(kind, look))
                    for kind in ((name,) if name in PASSERS else _walkers(name, age))
                    for look in range(PASSERS[kind].looks)
                ]
        return _Choice(looks, folk, flat, front, tall)

    def _walking(self, kind: str, look: int) -> list[str]:
        """Someone of the roads by the way they are turned, the first of them 30 degrees round."""
        ways = [""] * CELL_SPACE
        for side in SIDES:
            for facing in FACINGS:
                ways[round((road_heading(side, facing) - 30) / 60) % CELL_SPACE] = passer_name(
                    kind, look, side, facing
                )
        return ways


def _walkers(name: str, age: int) -> Iterable[str]:
    """Who of the people on the roads (railroads.ui.pixel.kerbside.WALKING) is about on plots in an
    age, by the name of their kind in FOLK_OF: those of its roads, but for the ones it leaves out."""
    roads, only, but = FOLK_OF[name]
    seen = []
    for comes in WALKING:
        here = comes.ages[0] <= age <= comes.ages[1] and not roads.isdisjoint(comes.roads)
        if here and comes.kind not in but and (not only or comes.kind in only):
            seen.append(comes.kind)
    return dict.fromkeys(seen)


def things_in(
    plots: Laid, looks: PlotLooks, left: int, top: int, width: int, rows: int
) -> list[tuple[Trees, bool]]:
    """Everything on the plots showing on the art pixels `width` across and `rows` down from
    (`left`, `top`), what is drawn under the track apart from the rest."""
    here = np.flatnonzero(
        (plots.x >= left - REACH_ASIDE)
        & (plots.x < left + width + REACH_ASIDE)
        & (plots.y >= top - REACH_DOWN)
        & (plots.y < top + rows + REACH_UP)
    )
    parts: dict[bool, list[tuple[FloatArray, ...]]] = {False: [], True: []}
    for number in np.unique(plots.layout[here]).tolist():
        kit = looks.kit(number, plots.age)
        if kit is None:
            continue
        which = here[plots.layout[here] == number]
        under = plots.under[which]
        for below in (False, True):
            if len(some := which[under == below]):
                parts[below].append(_set_down(plots, kit, some))
    return [(_stood(some), below) for below, some in parts.items() if some]


def _set_down(plots: Laid, kit: _Kit, which: IntArray) -> tuple[FloatArray, ...]:
    """The things of one layout where each of `which` lays it out: where each stands in art
    pixels, its sprite, where its cell's middle is and how far down the picture it is drawn."""
    things = len(kit.looks)
    side, mirrored = plots.side[which], plots.mirrored[which]
    share = plots.shares(which, kit.place, kit.salt)
    look = np.minimum((share * kit.looks).astype(np.int64), kit.looks - 1)
    way = kit.way[side, mirrored]
    way = np.where(way < 0, (plots.rolls(which, things, 1) * CELL_SPACE).astype(np.int64), way)
    sprite = kit.sprites[np.arange(things)[None, :], look, way]
    strays = kit.strays[None, :]
    x = kit.x[side, mirrored] + strays * (2 * plots.rolls(which, things, 2) - 1)
    y = kit.y[side, mirrored] + strays * (2 * plots.rolls(which, things, 3) - 1)
    there = plots.rolls(which, things, 4) < kit.often[None, :]
    if not kit.middle and kit.inner.any():
        there &= ~(kit.inner[None, :] & plots.centred[which][:, None])
    if kit.tall.any():
        there &= ~(kit.tall[None, :] & _hiding(plots.built[which], x, y))
    middle_x, middle_y = (np.repeat(at[which][:, None], things, 1) for at in (plots.x, plots.y))
    depth = middle_y - np.where(kit.flat, FLAT_FIRST, 0.0)
    if kit.fence:
        depth = depth + np.where(np.isin(side, (1, 2)), FRONT_LAST, 0.0)[:, None]
    # Everything of a cell lies from the pixel nearest its middle, as its buildings do.
    px = np.rint(middle_x) + x * (PIXEL_CELL_WIDTH / CELL_METRES)
    py = np.rint(middle_y) + y * (PIXEL_CELL_WIDTH * TILT / CELL_METRES)
    return tuple(
        np.asarray(one, dtype=np.float64)[there]
        for one in (px, py, sprite, middle_x, middle_y, depth)
    )


def _hiding(built: IntArray, x: FloatArray, y: FloatArray) -> BoolArray:
    """Whether something high standing at each of these points, in metres from its cell's middle,
    hides a building of the cell behind it."""
    hidden = np.zeros(x.shape, dtype=bool)
    before, beside = HIDES
    for side in range(CELL_SPACE):
        a = math.radians(60 * side)
        foot_x, foot_y = FEET_OUT * math.cos(a), FEET_OUT * math.sin(a)
        stands = (built >> side & 1 > 0)[:, None]
        hidden |= stands & (y > foot_y) & (y < foot_y + before) & (np.abs(x - foot_x) < beside)
    return hidden


def _stood(parts: list[tuple[FloatArray, ...]]) -> Trees:
    x, y, sprite, level_x, level_y, depth = (
        np.concatenate(part) for part in zip(*parts, strict=True)
    )
    wild = np.zeros(len(x), dtype=bool)
    return Trees(x, y, sprite.astype(np.int64), level_x, level_y, depth, wild)

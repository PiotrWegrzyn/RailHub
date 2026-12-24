"""What is laid out on the empty sixths of town cells (railroads.ui.pixel.town_fillers): gardens,
parks, squares and markets, each thing on them a sprite of its own
(railroads.ui.pixel.art.plot_things), so they stand before and behind one another, and behind and
before the buildings of their cell, as they would.

A layout (railroads.ui.pixel.plot_layouts) says what stands where on one sixth of a cell, or on two
side by side. Each cell takes its layouts in an order of its own, none of them twice, the ones the
kind of its plot has most of likeliest first (_chosen), each turned to its sixth and some of them
mirrored. Where a layout leaves a thing to chance, such as what grows in a bed, every bed of a
cell gets another (Laid.shares), but for those meant to be alike. Along the road each sixth is
fenced by lengths of the fence of its cell (FENCES), and in some cells one garden is parted from
the next by the same (PARTINGS).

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
from railroads.ui.pixel.kerbside import DRIVING, WAITING, WALKING
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.plot_layouts import (
    FENCES,
    FOLK_OF,
    LAYOUTS,
    NATURE,
    PARTINGS,
    WHEELS_OF,
    Layout,
    Put,
)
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
# The kinds of plots parted by fences, the share of their cells that are, and of the sides between
# two of them there.
PARTED = frozenset(("garden", "vegetables"))
PARTED_CELLS = 0.4
PARTED_SIDES = 0.75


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
        """A number from 0 to 1 to pick each thing by, given which layout it is of and its place
        among those like it there, as far as can be from those of the things like it in the same
        cell."""
        row, col = np.divmod(self.cell[which], 1 << 16)
        down, across = CELLS_APART
        base = down * row + across * col + 0.2 * np.asarray(table_hash(row, col, 811), np.float64)
        return (base + salt * 0.317 + (self.part[which] * 8 + places) * APART) % 1.0

    def rolls(self, which: IntArray, nth: IntArray, salt: int) -> FloatArray:
        """A random number from 0 to 1 for each thing, given which layout it is of and the how
        many-th of it."""
        seed = self.cell[which] * 31 + self.side[which] * 7 + self.part[which]
        return np.asarray(table_hash(seed, nth + 64 * salt, 821), np.float64)


# Every layout there is, the fences last, by its number.
EVERY_LAYOUT: tuple[Layout, ...] = (*LAYOUTS.values(), *FENCES.values(), *PARTINGS.values())
_NAMES = tuple(LAYOUTS)
_NUMBERS = {name: number for number, name in enumerate(LAYOUTS)}
_FENCE_NUMBERS = {name: number for number, name in enumerate(FENCES, len(LAYOUTS))}
_PARTING_NUMBERS = {
    name: number for number, name in enumerate(PARTINGS, len(LAYOUTS) + len(FENCES))
}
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
    place among them, and the fences along its plots and between them."""
    order = {kind: _order(kind, row, col, age) for kind in PLOTS.intersection(kinds)}
    out: list[tuple[int, int, int, int]] = []
    used: set[str] = set()
    starred = False
    parted = float(table_hash(row, col, 861)) < PARTED_CELLS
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
                    out.append((_FENCE_NUMBERS[fence + form], run[at + n], 0, 0))
            at += layout.sixths
            last = run[at - 1]
            beside = kinds[run[at]] if at < len(run) else None
            divided = parted and fence in PARTINGS and kind in PARTED and beside in PARTED
            if divided and float(table_hash(row * 7 + last, col, 871)) < PARTED_SIDES:
                out.append((_PARTING_NUMBERS[fence], last, 0, 0))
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


@lru_cache(maxsize=256)
def _offered(kind: str, age: int) -> tuple[IntArray, FloatArray]:
    """The layouts a kind of plot may take in an age, by their numbers, and how often each."""
    found = [
        (number, layout.often[kind])
        for number, layout in enumerate(LAYOUTS.values())
        if layout.often.get(kind) and layout.ages[0] <= age <= layout.ages[1]
    ]
    return np.array([number for number, _ in found]), np.array([often for _, often in found])


def _order(kind: str, row: int, col: int, age: int) -> list[str]:
    """The layouts of a kind of plot in the order a cell takes them, the commoner ones likeliest
    first."""
    numbers, often = _offered(kind, age)
    ranks = np.asarray(table_hash(row * 59 + col, numbers, 841), np.float64)
    first = np.argsort(-np.log(np.maximum(ranks, 1e-6)) / often)
    return [_NAMES[number] for number in numbers[first].tolist()]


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
class _Table:
    """Every layout ready to set down in an age of the streets. By its number in EVERY_LAYOUT: the
    first of its things and how many it has, and whether it is a middle of its cell or a fence
    along the road. And of each thing: where it stands from the middle of its cell, in metres
    across the map and down it, and the way it is turned, or -1 for any, by the sixth its layout
    starts from and whether that is mirrored; which of `sprites`, each a look by the way it is
    turned, is the first of its looks and how many it has; how often it is there and how far it
    strays; whether it lies flat, rises high and stands where something in the middle of the cell
    would; and what it is picked by: its place among the things like it, and a number those
    share."""

    first: IntArray
    many: IntArray
    middle: BoolArray
    fence: BoolArray
    x: FloatArray
    y: FloatArray
    way: IntArray
    sprites: IntArray
    look: IntArray
    looks: IntArray
    often: FloatArray
    strays: FloatArray
    flat: BoolArray
    tall: BoolArray
    inner: BoolArray
    place: IntArray
    salt: IntArray


def _turned(
    puts: list[Put], choices: list[_Choice], sixths: IntArray
) -> tuple[FloatArray, FloatArray, IntArray]:
    """Where each thing stands and the way it is turned, given over how many `sixths` its layout
    lies, by the sixth that starts from and whether it is mirrored."""
    out, across, down, turn = (
        np.array([getattr(put, name) for put in puts], dtype=np.float64)
        for name in ("out", "across", "down", "turning")
    )
    folk, front = (np.array([getattr(one, name) for one in choices]) for name in ("folk", "front"))
    shape = (len(puts), CELL_SPACE, 2)
    x, y, way = np.empty(shape), np.empty(shape), np.empty(shape, dtype=np.int64)
    for side in range(CELL_SPACE):
        for mirrored in (0, 1):
            # Mirrored, a layout over two sixths starts from the second of them.
            first = side + (sixths - 1) * mirrored
            a = np.radians(60 * first)
            c, n = np.cos(a), np.sin(a)
            aside = -across if mirrored else across
            # People are drawn the six ways roads run, half a sixth on from everything else.
            turned = np.where(folk, -turn - 1, -turn) if mirrored else turn
            turned = (turned + first) % CELL_SPACE
            # What has a front never turns its back to the viewer.
            turned = np.where(front & (turned > CELL_SPACE // 2), turned - 3, turned)
            x[:, side, mirrored] = out * c - aside * n
            y[:, side, mirrored] = out * n + aside * c + down
            way[:, side, mirrored] = np.where(turn < 0, -1, turned)
    return x, y, way


class PlotLooks:
    """The sprites of everything on the plots of a map, and its layouts ready to set down."""

    def __init__(self, sheet: SpriteSheet) -> None:
        self._sheet = sheet
        self._tables: dict[int, _Table] = {}
        self._choices: dict[tuple[tuple[str, ...], int], _Choice] = {}

    def __getstate__(self) -> dict[str, object]:
        return self.__dict__ | {"_tables": {}, "_choices": {}}

    def table(self, age: int) -> _Table:
        if age not in self._tables:
            self._tables[age] = self._made(age)
        return self._tables[age]

    def _made(self, age: int) -> _Table:
        puts, choices, sixths, place, many = [], [], [], [], []
        for layout in EVERY_LAYOUT:
            alike: dict[tuple[str, ...], int] = {}
            before = len(puts)
            for put in layout.puts:
                choice = self._choice(put.what, age)
                if not choice.looks:
                    continue
                puts.append(put)
                choices.append(choice)
                sixths.append(layout.sixths)
                place.append(alike.get(put.what, 0) if put.like is None else put.like)
                alike[put.what] = place[-1] + 1
            many.append(len(puts) - before)
        # Each choice's looks once, however many things pick from them.
        start: dict[int, int] = {}
        sprites: list[tuple[int, ...]] = []
        for choice in choices:
            if id(choice) not in start:
                start[id(choice)] = len(sprites)
                sprites += choice.looks
        x, y, way = _turned(puts, choices, np.array(sixths))
        return _Table(
            np.cumsum([0, *many[:-1]]),
            np.array(many),
            np.array([layout.middle for layout in EVERY_LAYOUT]),
            np.isin(np.arange(len(EVERY_LAYOUT)), list(_FENCE_NUMBERS.values())),
            x,
            y,
            way,
            np.array(sprites),
            np.array([start[id(choice)] for choice in choices]),
            np.array([len(choice.looks) for choice in choices]),
            np.array([put.often for put in puts]),
            np.array([put.strays for put in puts]),
            np.array([choice.flat for choice in choices]),
            np.array([choice.tall for choice in choices]),
            np.array([math.hypot(put.out, put.across) < MIDDLE_REACH for put in puts]),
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
                flat, front, tall = flat | thing.flat, front | thing.front, tall | thing.tall
                if thing.ages[0] <= age <= thing.ages[1]:
                    looks += [
                        tuple(
                            self._sheet.index(thing_name(name, look, way))
                            for way in range(CELL_SPACE)
                        )
                        for look in range(thing.looks)
                    ]
            elif name in NATURE:
                family, some, high = NATURE[name]
                tall |= high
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
    """Who and what of all that is on the roads (railroads.ui.pixel.kerbside) is about on plots in
    an age, by the name of their kind: the wheels of WHEELS_OF, or people of FOLK_OF, those of its
    roads but for the ones it leaves out."""
    if name in WHEELS_OF:
        return dict.fromkeys(
            comes.kind
            for comes in (*WAITING, *DRIVING)
            if comes.kind in WHEELS_OF[name] and comes.ages[0] <= age <= comes.ages[1]
        )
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
    here = here[np.argsort(plots.layout[here], kind="stable")]
    table = looks.table(plots.age)
    layout = plots.layout[here]
    many = table.many[layout].astype(np.intp)
    # Which of the plots each thing is of, the how many-th of its layout it is, and its row.
    which = np.repeat(here, many)
    nth = np.arange(len(which)) - np.repeat(np.cumsum(many) - many, many)
    row = np.repeat(table.first[layout], many) + nth
    there = plots.rolls(which, nth, 4) < table.often[row]
    layout = plots.layout[which]
    there &= table.middle[layout] | ~(table.inner[row] & plots.centred[which])
    which, nth, row, layout = which[there], nth[there], row[there], layout[there]
    side, mirrored = plots.side[which], plots.mirrored[which]
    strays = table.strays[row]
    x = table.x[row, side, mirrored] + strays * (2 * plots.rolls(which, nth, 2) - 1)
    y = table.y[row, side, mirrored] + strays * (2 * plots.rolls(which, nth, 3) - 1)
    share = plots.shares(which, table.place[row], table.salt[row])
    look = np.minimum((share * table.looks[row]).astype(np.int64), table.looks[row] - 1)
    way = table.way[row, side, mirrored]
    way = np.where(way < 0, (plots.rolls(which, nth, 1) * CELL_SPACE).astype(np.int64), way)
    sprite = table.sprites[table.look[row] + look, way]
    middle_x, middle_y = plots.x[which], plots.y[which]
    front = table.fence[layout] & ((side == 1) | (side == 2))
    depth = middle_y - np.where(table.flat[row], FLAT_FIRST, 0.0) + np.where(front, FRONT_LAST, 0.0)
    # Everything of a cell lies from the pixel nearest its middle, as its buildings do.
    px = np.rint(middle_x) + x * (PIXEL_CELL_WIDTH / CELL_METRES)
    py = np.rint(middle_y) + y * (PIXEL_CELL_WIDTH * TILT / CELL_METRES)
    wild = np.zeros(len(row), dtype=bool)
    seen = ~(table.tall[row] & _hiding(plots.built[which], x, y))
    under = plots.under[which]
    return [
        (Trees(*(one[some] for one in (px, py, sprite, middle_x, middle_y, depth, wild))), below)
        for below, some in ((False, seen & ~under), (True, seen & under))
        if some.any()
    ]


def _hiding(built: IntArray, x: FloatArray, y: FloatArray) -> BoolArray:
    """Whether something high standing at each of these points, in metres from its cell's middle,
    hides a building of the cell behind it."""
    hidden = np.zeros(x.shape, dtype=bool)
    before, beside = HIDES
    for side in range(CELL_SPACE):
        a = math.radians(60 * side)
        foot_x, foot_y = FEET_OUT * math.cos(a), FEET_OUT * math.sin(a)
        stands = built >> side & 1 > 0
        hidden |= stands & (y > foot_y) & (y < foot_y + before) & (np.abs(x - foot_x) < beside)
    return hidden

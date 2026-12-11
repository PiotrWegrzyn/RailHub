"""What shows in the open door of a covered van: boots on shelves, loaves, bundles of newspapers,
hams hung from the ceiling, each small thing drawn once and set side by side until the door is
full (STOCKS).

A thing is drawn row by row from its top, a letter for each dot, a pixel of the closest zoom on a
sharp screen, and "." where it shows nothing; its letters' colours come with it.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, shade
from railroads.ui.pixel.wagon_bodies import DOT, PEN, on_dots
from railroads.ui.pixel.wagon_shapes import on_side

type Tints = Mapping[str, RGB]

DARK: RGB = (38, 32, 30)
SHELF: RGB = (150, 112, 74)
RAIL: RGB = (130, 126, 122)
WHITE: RGB = (250, 248, 240)
ICE: Tints = {"i": (214, 236, 248), "j": (176, 212, 232), "k": (236, 246, 252)}


@dataclass(frozen=True)
class Thing:
    """One thing in a door: its drawing and the colours of its letters."""

    drawing: str
    tints: Tints

    @property
    def size(self) -> tuple[int, int]:
        rows = self.drawing.split()
        return len(rows[0]), len(rows)


@dataclass(frozen=True)
class Stock:
    """What fills a door: things set side by side, on shelves one over another or `hung` from a
    rail under the ceiling over what stands `below` them."""

    things: tuple[Thing, ...]
    hung: bool = False
    below: tuple[Thing, ...] = ()
    shelf: RGB = SHELF


# A patch of a drawing: its first and last column and row, and its letter.
type Patch = tuple[int, int, int, int, str]


@cache
def patches(drawing: str) -> tuple[Patch, ...]:
    """A drawing as upright rectangles of one letter each."""
    rows = drawing.split()
    open_: dict[tuple[int, int, str], int] = {}
    found = []
    for r, row in enumerate([*rows, "." * len(rows[0])]):
        runs, start = set(), 0
        for c in range(1, len(row) + 1):
            if c == len(row) or row[c] != row[start]:
                if row[start] != ".":
                    runs.add((start, c - 1, row[start]))
                start = c
        for run in [run for run in open_ if run not in runs]:
            found.append((run[0], run[1], open_.pop(run), r - 1, run[2]))
        for run in runs:
            open_.setdefault(run, r)
    return tuple(sorted(found))


def show(
    m: Model, stock: Stock, half: float, z: tuple[float, float], wide: float, back: RGB = DARK
) -> None:
    """Fills a door `half` wide each way, from `z[0]` up to `z[1]`, with a stock standing `wide`
    out on both sides, dark behind it."""
    for out in (1.0, -1.0):
        on_side(m, (-half, half), z, out * wide, out, back)
    columns, rows = int(2 * half / DOT[0]), int((z[1] - z[0]) / DOT[1])
    if stock.hung:
        tall = max(thing.size[1] for thing in stock.things)
        _row(m, stock.things, half, z[0] + (rows - tall - 1) * DOT[1], wide, columns, 0)
        _strip(m, half, z[0] + (rows - 1) * DOT[1], wide, RAIL)
        if stock.below:
            _row(m, stock.below, half, z[0], wide, columns, 1)
        return
    tall = max(thing.size[1] for thing in stock.things) + 1
    for k in range(1 + (rows - 2) // tall):
        low = z[0] + k * tall * DOT[1]
        if k:
            _strip(m, half, low - DOT[1], wide, stock.shelf)
        _row(m, stock.things, half, low, wide, columns, k, rows - k * tall)


def _strip(m: Model, half: float, z: float, wide: float, color: RGB) -> None:
    for out in (1.0, -1.0):
        on_side(m, (-half, half), (z, z + PEN[1]), out * (wide + 0.0004), out, color)


def _row(
    m: Model,
    things: tuple[Thing, ...],
    half: float,
    low: float,
    wide: float,
    columns: int,
    start: int,
    most: int = 99,
) -> None:
    """Things side by side from `low` up, each in turn from the `start`th on, as many as fit, and
    no more of them than the `most` rows there is room for."""
    row, taken = [], 0
    while taken + things[(start + len(row)) % len(things)].size[0] <= columns:
        thing = things[(start + len(row)) % len(things)]
        row.append(thing)
        taken += thing.size[0] + 1
    spare = (columns - taken + 1) / max(1, len(row))
    at = spare / 2
    for thing in row:
        picture(m, thing, (-half + at * DOT[0], low), wide + 0.0006, most)
        at += thing.size[0] + 1 + spare


def picture(
    m: Model,
    thing: Thing,
    at: tuple[float, float],
    v: float,
    most: float = 99,
    size: int = 1,
) -> None:
    """A thing drawn on both sides `v` out with its lower back corner `at`, (u, z), read from
    each side the same way, its top cut off over `most` rows, each dot `size` pixels."""
    (u, low), tall = on_dots(*at, v), thing.size[1]
    wide, high = DOT[0] * size, DOT[1] * size
    along, up = DOT[0] * (size - 1) + PEN[0], DOT[1] * (size - 1) + PEN[1]
    for c0, c1, top, r1, letter in patches(thing.drawing):
        r0 = max(top, math.ceil(tall - most))
        if r0 > r1:
            continue
        a, b = u + c0 * wide, u + c1 * wide + along
        c, d = low + (tall - 1 - r1) * high, low + (tall - 1 - r0) * high + up
        for out in (1.0, -1.0):
            span = (a, b) if out > 0 else (-b, -a)
            on_side(m, span, (c, d), out * v, out, thing.tints[letter])


def _in(drawing: str, *tints: Tints) -> tuple[Thing, ...]:
    """The same thing in a few colours."""
    return tuple(Thing(drawing, each) for each in tints)


def _two(a: RGB, dark: float = 0.7, light: float = 1.25) -> Tints:
    """A thing of one colour, `a`, with its shade `b` and its light `c`."""
    return {"a": a, "b": shade(a, dark), "c": shade(a, light)}


BOOT = "aac... aab... aab... aaab.. aaaaac baaaaa kk.kkk"
LOAF = ".cacac. aaaaaab baaaabb"
BAGUETTES = "a.c.a a.a.a aaaca acaaa wwwww wvwvw"
BUNDLE = "wwwwwwww wkkkkkww wwwwwwww rggwwggr wwwwwwww rggwwggr"
HAM = "..h... ..h... ..w... .fww.. .affa. aaffab aaafab aaaabb .aabb."
LINKS = "h. aa ab .h aa ab .h aa ab .h aa ab"
PELT = "..aa.. ..aa.. aaaaaa .abba. .abba. .abba. .abba. aaaaaa a.ab.a ...a.. ...c.."
DRESS = "..k.. .aaa. aaaab .aab. .ttt. .aab. aaaab aaaab aacab aacab"
SACK = "..kkkk.. .kkjkkk. .sssssb. sssssssb sstttsbb sstttsbb sssssbbb"
CRATE = "llllllll laaaaaab abaaaaba aabaabaa aaabbaaa aabaabaa abaaaaba bbbbbbbb"
BOTTLES = "r..r..r. g..g..g. gg.gg.gg ww.ww.ww rr.rr.rr gb.gb.gb cccccccc"
COLAS = "k..k..k. k..k..k. kk.kk.kk ww.ww.ww aaaaaaaa awwwwwwa aaaaaaab"
FISH = "..ssssc..... .ssssssss..s eksssssssss. .wwwwwwww..s iiiiiiiiiiii"
BLOCKS = ".wwwww. wwwwwwv wwwwwwv aaaaaaa"
CANDLES = "w.w.w w.w.w w.w.w ccccc w.w.w w.w.w"
WAXES = "ccccccc aaaaaab aaaaaab aaaaaab"
TOOL_HAMMER = "mmmm. mmmmm .tt.. .tt.. .tt.. .tt.. .tt.."
TOOL_SPADE = ".t. .t. .t. .t. mmm mmm .m."
TOOL_SAW = "tt..... ttmmmmm ttmmmm. ttmmm.. tt....."
RADIO = "aaaaaaaa abbbabca abbbabba abbbabca aaaaaaaa"
SCREEN = "aaaaaaaa accccbba accccbta accccbba aaaaaaaa .k....k."
WASHER = "wwwwww wkwwrw wwwwww wvggvw wgccgw wgccgw wvggvw wwwwww"
FRIDGE = "wwwww wwwkw wwwww vvvvv wwwkw wwwww wwwww wwwww wwwww"
TUB = "ccccccc aaaaaab aaaaaab .aaaab. .aaaab."
JARS = ".kkk. .aab. aaaab awwwb aaaab aaaab"
CHEST = "gggggggg aaaggaaa aaakkaaa aaaggaaa gaaaaaag gggggggg"

LEATHERS = (
    {**_two((176, 104, 58)), "k": (56, 36, 26)},
    {**_two((84, 60, 50)), "k": (40, 30, 26)},
    {**_two((214, 152, 92)), "k": (72, 46, 30)},
)
JUTE = {
    "s": (222, 186, 128),
    "b": (176, 142, 92),
    "k": (92, 54, 32),
    "j": (126, 78, 46),
    "t": (120, 66, 36),
}
STEEL = {"m": (206, 214, 224), "t": (196, 136, 74)}

STOCKS: dict[Good, Stock] = {
    Good.SHOES: Stock(_in(BOOT, *LEATHERS)),
    Good.BREAD: Stock(
        _in(LOAF, _two((216, 140, 66)), _two((196, 116, 50)), _two((232, 166, 92)))
        + (Thing(BAGUETTES, {**_two((226, 158, 80)), "w": (190, 140, 82), "v": (146, 100, 56)}),)
    ),
    Good.NEWSPAPERS: Stock(
        _in(BUNDLE, {"w": WHITE, "k": (36, 34, 36), "g": (150, 148, 146), "r": (196, 130, 70)})
    ),
    Good.MEAT: Stock(
        _in(
            HAM,
            {**_two((238, 92, 80)), "f": (255, 226, 206), "w": (255, 244, 226), "h": RAIL},
            {**_two((216, 70, 64)), "f": (255, 214, 190), "w": (255, 244, 226), "h": RAIL},
        ),
        hung=True,
        below=_in("iijiikij kiijiiji iijikiij", ICE),
    ),
    Good.SAUSAGES: Stock(
        _in(
            LINKS,
            {**_two((226, 96, 64)), "h": RAIL},
            {**_two((186, 66, 48)), "h": RAIL},
            {**_two((240, 130, 84)), "h": RAIL},
        ),
        hung=True,
        below=_in("iijiikij kiijiiji", ICE),
    ),
    Good.FURS: Stock(
        _in(
            PELT,
            _two((206, 112, 56), 0.72),
            _two((150, 144, 146), 0.7),
            _two((120, 78, 52), 0.64, 2.0),
            _two((240, 232, 216), 0.78, 0.3),
        ),
        hung=True,
    ),
    Good.CLOTHES: Stock(
        _in(
            DRESS,
            *(
                {**_two(color, 0.74, 0.86), "k": RAIL, "t": belt}
                for color, belt in (
                    ((246, 140, 180), WHITE),
                    ((96, 146, 220), (252, 214, 96)),
                    ((252, 212, 92), (196, 84, 60)),
                    ((120, 190, 130), WHITE),
                    ((226, 80, 76), (60, 56, 70)),
                )
            ),
        ),
        hung=True,
        below=_in("ccccccc aabaaba aabaaba", _two((196, 152, 104))),
    ),
    Good.COFFEE: Stock(_in(SACK, JUTE)),
    Good.GOODS: Stock(
        _in(
            CRATE,
            {**_two((96, 138, 222), 0.62), "l": (148, 182, 244)},
            {**_two((208, 160, 98), 0.62), "l": (236, 196, 136)},
            {**_two((96, 138, 222), 0.62), "l": (148, 182, 244)},
        )
    ),
    Good.VODKA: Stock(
        _in(
            BOTTLES,
            {
                "r": (224, 46, 50),
                "g": (206, 234, 250),
                "b": (148, 186, 210),
                "w": (252, 252, 252),
                "c": (208, 168, 112),
            },
        )
    ),
    Good.COLA: Stock(
        _in(
            COLAS,
            {"k": (104, 52, 36), "w": (255, 250, 240), "a": (226, 40, 44), "b": (160, 26, 32)},
        )
    ),
    Good.FISH: Stock(
        _in(
            FISH,
            {
                "s": (150, 196, 226),
                "c": (206, 232, 246),
                "e": (60, 92, 120),
                "k": (40, 44, 52),
                "w": (240, 248, 252),
                "i": (222, 240, 250),
            },
            {
                "s": (236, 150, 124),
                "c": (250, 190, 168),
                "e": (120, 60, 50),
                "k": (40, 44, 52),
                "w": (252, 230, 220),
                "i": (222, 240, 250),
            },
        )
    ),
    Good.TOFU: Stock(
        _in(BLOCKS, {"w": (255, 252, 240), "v": (206, 204, 196), "a": (92, 138, 182)})
    ),
    Good.WAX: Stock(
        (
            Thing(WAXES, _two((250, 222, 132), 0.8, 1.1)),
            Thing(CANDLES, {"w": (255, 248, 226), "c": (206, 70, 60)}),
        )
    ),
    Good.TOOLS: Stock(_in(TOOL_HAMMER, STEEL) + _in(TOOL_SAW, STEEL) + _in(TOOL_SPADE, STEEL)),
    Good.ELECTRONICS: Stock(
        (
            Thing(RADIO, {"a": (176, 116, 66), "b": (232, 206, 150), "c": (255, 236, 170)}),
            Thing(
                SCREEN,
                {
                    "a": (116, 84, 62),
                    "c": (130, 220, 236),
                    "b": (84, 62, 50),
                    "t": (240, 90, 70),
                    "k": (70, 60, 56),
                },
            ),
        )
    ),
    Good.APPLIANCES: Stock(
        (
            Thing(
                WASHER,
                {
                    "w": (250, 252, 252),
                    "v": (190, 198, 206),
                    "k": (90, 96, 104),
                    "r": (230, 70, 60),
                    "g": (130, 146, 160),
                    "c": (110, 184, 226),
                },
            ),
            Thing(FRIDGE, {"w": (250, 252, 252), "v": (170, 178, 186), "k": (90, 96, 104)}),
        )
    ),
    Good.PLASTICS: Stock(
        _in(
            TUB,
            _two((240, 84, 92)),
            _two((70, 150, 226)),
            _two((252, 206, 72)),
            _two((92, 190, 110)),
        )
    ),
    Good.HONEY: Stock(
        _in(JARS, {**_two((250, 178, 52), 0.8), "k": (232, 214, 160), "w": (255, 250, 232)})
    ),
    Good.LUXURIES: Stock(
        _in(
            CHEST,
            {"a": (160, 84, 184), "g": (255, 214, 104), "k": (70, 40, 84)},
            {"a": (190, 60, 80), "g": (255, 214, 104), "k": (84, 30, 40)},
        )
    ),
}

"""The letters painted on wagons and carriages: tall thin ones, each stroke a line a pixel thick at
the closest zoom on a sharp screen, and square block ones, which can be painted twice the size."""

from functools import cache

from railroads.ui.pixel.models import RGB, Model
from railroads.ui.pixel.wagon_bodies import CHALK, DOT, PEN, on_dots
from railroads.ui.pixel.wagon_shapes import on_side

type Alphabet = dict[str, str]

# Each letter row by row from its top, a dot where it is painted.
TALL: Alphabet = {
    "A": ".XX. X..X X..X XXXX X..X X..X X..X",
    "B": "XXX. X..X X..X XXX. X..X X..X XXX.",
    "C": ".XX X.. X.. X.. X.. X.. .XX",
    "D": "XXX. X..X X..X X..X X..X X..X XXX.",
    "E": "XXX X.. X.. XX. X.. X.. XXX",
    "F": "XXX X.. X.. XX. X.. X.. X..",
    "G": ".XXX X... X... X.XX X..X X..X .XXX",
    "H": "X..X X..X X..X XXXX X..X X..X X..X",
    "I": "X X X X X X X",
    "J": "..XX ...X ...X ...X ...X X..X .XX.",
    "K": "X..X X..X X.X. XX.. X.X. X..X X..X",
    "L": "X.. X.. X.. X.. X.. X.. XXX",
    "M": "X...X XX.XX X.X.X X.X.X X...X X...X X...X",
    "N": "X..X XX.X XX.X X.XX X.XX X..X X..X",
    "O": ".XX. X..X X..X X..X X..X X..X .XX.",
    "P": "XXX. X..X X..X XXX. X... X... X...",
    "Q": ".XX. X..X X..X X..X X..X X.XX .XXX",
    "R": "XXX. X..X X..X XXX. X.X. X..X X..X",
    "S": ".XX X.. X.. .X. ..X ..X XX.",
    "T": "XXX .X. .X. .X. .X. .X. .X.",
    "U": "X..X X..X X..X X..X X..X X..X .XX.",
    "V": "X...X X...X X...X .X.X. .X.X. ..X.. ..X..",
    "W": "X...X X...X X...X X.X.X X.X.X XX.XX X...X",
    "X": "X...X .X.X. ..X.. ..X.. ..X.. .X.X. X...X",
    "Y": "X...X .X.X. ..X.. ..X.. ..X.. ..X.. ..X..",
    "Z": "XXXX ...X ..X. .X.. X... X... XXXX",
    "&": ".XX.. X..X. X..X. .XX.. X.X.X X..X. .XX.X",
    "-": "... ... ... XXX ... ... ...",
    ".": ". . . . . . X",
    " ": ".. .. .. .. .. .. ..",
    "0": ".XX. X..X X..X X..X X..X X..X .XX.",
    "1": ".X XX .X .X .X .X .X",
    "2": ".XX. X..X ...X ..X. .X.. X... XXXX",
    "3": "XXX. ...X ...X .XX. ...X ...X XXX.",
    "4": "X..X X..X X..X XXXX ...X ...X ...X",
    "5": "XXXX X... XXX. ...X ...X ...X XXX.",
    "6": ".XX. X... X... XXX. X..X X..X .XX.",
    "7": "XXXX ...X ..X. ..X. .X.. .X.. .X..",
    "8": ".XX. X..X X..X .XX. X..X X..X .XX.",
    "9": ".XX. X..X X..X .XXX ...X ...X .XX.",
}
BLOCK: Alphabet = {
    "A": ".X. X.X XXX X.X X.X",
    "B": "XX. X.X XX. X.X XX.",
    "C": "XXX X.. X.. X.. XXX",
    "D": "XX. X.X X.X X.X XX.",
    "E": "XXX X.. XX. X.. XXX",
    "F": "XXX X.. XX. X.. X..",
    "G": "XXX X.. X.X X.X XXX",
    "H": "X.X X.X XXX X.X X.X",
    "I": "X X X X X",
    "J": "..X ..X ..X X.X XXX",
    "K": "X.X X.X XX. X.X X.X",
    "L": "X.. X.. X.. X.. XXX",
    "M": "X...X XX.XX X.X.X X...X X...X",
    "N": "X..X XX.X X.XX X..X X..X",
    "O": "XXX X.X X.X X.X XXX",
    "P": "XXX X.X XXX X.. X..",
    "Q": "XXX X.X X.X XXX ..X",
    "R": "XXX X.X XX. X.X X.X",
    "S": "XXX X.. XXX ..X XXX",
    "T": "XXX .X. .X. .X. .X.",
    "U": "X.X X.X X.X X.X XXX",
    "V": "X.X X.X X.X X.X .X.",
    "W": "X...X X...X X.X.X XX.XX X...X",
    "X": "X.X X.X .X. X.X X.X",
    "Y": "X.X X.X .X. .X. .X.",
    "Z": "XXX ..X .X. X.. XXX",
    "&": ".X. X.X .X. X.X .XX",
    "-": "... ... XXX ... ...",
    ".": ". . . . X",
    " ": ".. .. .. .. ..",
    "0": "XXX X.X X.X X.X XXX",
    "1": ".X. XX. .X. .X. XXX",
    "2": "XXX ..X XXX X.. XXX",
    "3": "XXX ..X .XX ..X XXX",
    "4": "X.X X.X XXX ..X ..X",
    "5": "XXX X.. XXX ..X XXX",
    "6": "XXX X.. XXX X.X XXX",
    "7": "XXX ..X .X. .X. .X.",
    "8": "XXX X.X XXX X.X XXX",
    "9": "XXX X.X XXX ..X XXX",
}

# A stroke of a letter: the row and column it starts in and those it ends in.
type Stroke = tuple[int, int, int, int]
# From where to where along a side each letter of a name lies.
type Reaches = tuple[tuple[float, float], ...]


@cache
def strokes(letter: str, block: bool = False) -> tuple[int, int, tuple[Stroke, ...]]:
    """How many dots wide and tall a letter is, and as few straight strokes, across and down, as
    cover it."""
    rows = (BLOCK if block else TALL)[letter].split()
    left = {(r, c) for r, row in enumerate(rows) for c, mark in enumerate(row) if mark == "X"}
    lines = []
    for r, c in sorted(left):
        for down, right in ((0, 1), (1, 0)):
            if (r - down, c - right) in left:
                continue
            length = 1
            while (r + down * length, c + right * length) in left:
                length += 1
            lines.append([(r + down * k, c + right * k) for k in range(length)])
    found = []
    while left:
        line = max(lines, key=lambda dots: len(left.intersection(dots)))
        found.append((*line[0], *line[-1]))
        left = left.difference(line)
    return len(rows[0]), len(rows), tuple(found)


def width(text: str, block: bool = False, bold: bool = False) -> int:
    """How many dots wide a text is."""
    return sum(strokes(letter, block)[0] + (2 if bold else 1) for letter in text) - 1


@cache
def spread(name: str, reach: float, seam: tuple[float, float], size: int = 2) -> Reaches:
    """From where to where along a side each of a name's block letters lies, `size` pixels a dot:
    evenly spaced over `reach` each way of the middle, or as near to that as keeps them clear of
    the `seam` on either side of it, given from its near edge to its far one, by a pixel if there
    is room."""
    halves = [strokes(letter, True)[0] * size * DOT[0] / 2 for letter in name]
    even, least = 2 * reach / len(name), 2 * max(halves) + DOT[0]
    for clear in (DOT[0], DOT[0] / 2, 0.0):
        near, far = seam[0] - clear, seam[1] + clear
        for step in sorted(range(-200, 201), key=abs):
            pitch = even + step * DOT[0] / 8
            middles = [(k - (len(name) - 1) / 2) * pitch for k in range(len(name))]
            spans = [(u - half, u + half) for u, half in zip(middles, halves, strict=True)]
            if pitch >= least and all(_fits(span, reach, near, far) for span in spans):
                return tuple(spans)
    raise ValueError(f"no room for {name}")


def _fits(span: tuple[float, float], reach: float, near: float, far: float) -> bool:
    """Whether a letter lies within `reach` of the middle and off the seams either side of it."""
    a, b = span
    return max(-a, b) <= reach and all(b <= c or a >= d for c, d in ((near, far), (-far, -near)))


def lettering(
    m: Model,
    text: str,
    middle: tuple[float, float],
    v: float,
    color: RGB = CHALK,
    size: int = 1,
    block: bool = False,
    gap: int = 1,
    bold: bool = False,
    only: float = 0.0,
) -> None:
    """`text` painted on both sides `v` out round `middle`, (u, z), so it reads right from each,
    or on the `only` one that looks the way it says: in TALL letters or BLOCK ones `gap` dots
    apart, each dot `size` pixels of the closest zoom, their upright strokes a dot thicker when
    `bold`. Letters twice the size show from further off, the rest only up close."""
    start = len(m.faces)
    with m.fine() if size > 1 else m.finest():
        _letters(m, text, middle, v, color, size, block, gap, bold)
    if only:
        m.faces[start:] = [face for face in m.faces[start:] if face.normal[1] * only > 0]


def _letters(
    m: Model,
    text: str,
    middle: tuple[float, float],
    v: float,
    color: RGB,
    size: int,
    block: bool,
    gap: int,
    bold: bool,
) -> None:
    (u, z), wide, high = middle, DOT[0] * size, DOT[1] * size
    thick = (DOT[0] * (size - 1 + bold) + PEN[0], DOT[1] * (size - 1) + PEN[1])
    gap += bold
    long = sum(strokes(letter, block)[0] + gap for letter in text) - gap + bold
    for out in (1.0, -1.0):
        tall = strokes(text[0], block)[1]
        start, foot = on_dots(
            out * u - (long * wide - DOT[0]) / 2, z - (tall * high - DOT[1]) / 2, v
        )
        for letter in text:
            columns, rows, lines = strokes(letter, block)
            for r0, c0, r1, c1 in lines:
                a, b = start + c0 * wide, start + c1 * wide + thick[0]
                low, top = foot + (rows - 1 - r1) * high, foot + (rows - 1 - r0) * high + thick[1]
                span = (a, b) if out > 0 else (-b, -a)
                on_side(m, span, (low, top), out * v, out, color)
            start += (columns + gap) * wide

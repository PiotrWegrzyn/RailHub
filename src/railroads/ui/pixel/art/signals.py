"""The signals beside the track (railroads.ui.pixel.signal_layer), built as lit models in metres
(railroads.ui.pixel.art.lit_scene) at the scale of the stations they stand by. A semaphore is a mast
banded red and white over a black lattice foot, with a ladder up its back, a white finial and the
wire that pulls it down its front; its arm, red with a white stripe and a round end, carries a red
and a green glass round before a lantern. Beside a maglev guideway stands a slim steel post with a
black board of two lamps. A signal on a bridge or a guideway stands on a bracket off its side.

A signal is drawn in parts laid over one another: its mast, as tall as it has arms, and each arm,
turned every way track runs (WAYS) and risen every step (STEPS) from danger to clear, with the
shadow each casts in a picture of its own. A mast is as tall as a real one, under nine metres, no
taller than the smallest station's chimneys or the trusses of a steel bridge; its arm and its
glasses are drawn bigger than they are, as at their true size neither could be read on the map."""

import itertools
import math
from collections.abc import Iterator, Sequence
from functools import cache

import numpy as np
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    SUN,
    Paint,
    Part,
    Scene,
    Stuff,
    drawn,
    lit,
)
from railroads.ui.pixel.art.painter import Sprite, drawn_at

type Spot = tuple[float, float, float]

# How many art pixels a metre is across the picture and how far up it one of height shows.
ACROSS = PIXEL_CELL_WIDTH / CELL_METRES
UPWARDS = ACROSS * math.sqrt(1 - TILT**2)
# How many pixels an art pixel of the signals' pictures is drawn in: as fine as the map is seen.
FINENESS = 24

RED = Paint((190, 38, 30))
WHITE = Paint((240, 236, 224))
CREAM = Paint((255, 234, 184))
IRON = Paint((46, 50, 60))
CONCRETE = Paint((150, 145, 134), Stuff.CONCRETE)
STONES = Paint((98, 90, 77), Stuff.YARD, wide=1.0)
CHROME = Paint((206, 210, 214))
RED_GLASS = Paint((112, 22, 18))
GREEN_GLASS = Paint((16, 96, 60))
STEEL = Paint((176, 181, 186))
BOARD = Paint((30, 32, 36))

# The most arms on a mast, how high the top one hangs over the ground on a mast of one and how much
# higher for each arm more, and how far under it the next hangs: however many arms it has, a mast
# stands little taller.
MOST_ARMS = 3
TOP_ARM, HIGHER, NEXT_ARM = 6.6, 0.75, 2.15
# How far over its highest arm a mast ends, where its lattice foot ends and its post begins, how
# wide the post is and how high each of its bands.
OVER_ARM = 0.74
FOOT = 2.35
POST, BANDS = 0.225, 0.97
# An arm: how far it reaches behind its pivot and before it, how high its blade is each way; the
# middle of its round end and its size; how far in front of the mast it turns.
BEHIND, REACH, BLADE = 0.65, 2.41, 0.27
END, END_ROUND = 2.78, 0.54
BEFORE_MAST = 0.40
# The glasses: how far from the pivot they turn, their size, the rim and the plate round them, and
# where each hangs at danger, in degrees up from the way the arm reaches. The red one hangs before
# the lantern then, and the green one comes there as the arm rises.
GLASSES, GLASS = 1.33, 0.34
RIM, BACKING = 0.073, 0.175
RED_AT, GREEN_AT = -47.0, -92.0
# How far an arm rises at clear, in degrees, and in how many steps it is drawn.
RISE = RED_AT - GREEN_AT
STEPS = 16
# The ways an arm reaches as it is seen, in degrees the way the hands of a clock go from the right
# of the map: across it, or up to 30 degrees towards the viewer or away.
WAYS = (0, 30, 150, 180, 210, 330)
# The ways a bracket reaches back to what it hangs on: square to every way track runs.
BRACKETS = (0, 30, 90, 150, 180, 210, 270, 330)
# How far from the middle of a signal on a bracket the side of the bridge or guideway lies.
BRACKET = 1.0
# A board of lamps: how high over the guideway the top one's middle is on a post of one and how much
# higher for each board more, how far under it the next one's is, how wide and high a board is each
# way, how big its lamps are and how far over and under its middle they shine, the red one over the
# green one, and how far before the post.
TOP_BOARD, HIGHER_BOARD, NEXT_BOARD = 6.0, 1.2, 2.9
BOARD_WIDE, BOARD_HIGH = 0.65, 1.30
LAMP, LAMPS = 0.36, 0.62
BEFORE_POST = 0.29


def faces_left(way: float) -> bool:
    """Whether an arm reaching this way reaches to the left of the picture."""
    return 90 < way % 360 < 270


def arm_height(arms: int, index: int) -> float:
    """How high the arm `index` places from the top hangs on a mast with so many."""
    return TOP_ARM + (arms - 1) * HIGHER - index * NEXT_ARM


def board_height(boards: int, index: int) -> float:
    """How high the middle of the board `index` places from the top hangs on a post of so many."""
    return TOP_BOARD + (boards - 1) * HIGHER_BOARD - index * NEXT_BOARD


def on_picture(way: float, spot: Spot) -> tuple[float, float]:
    """How far across and down the picture, in art pixels, a spot of something turned `way` lies
    from its middle: along the way it reaches, towards the viewer and up, in metres."""
    u, v, z = spot
    c, s = math.cos(math.radians(way)), math.sin(math.radians(way))
    if faces_left(way):
        v = -v
    x, y = u * c - v * s, u * s + v * c
    return x * ACROSS, y * ACROSS * TILT - z * UPWARDS


@cache
def lantern_at(way: float) -> tuple[float, float]:
    """Where the lantern of an arm shines, from its pivot, on the picture (on_picture)."""
    turn = math.radians(RED_AT)
    spot = (GLASSES * math.cos(turn), BEFORE_MAST + 0.06, GLASSES * math.sin(turn))
    return on_picture(way, spot)


@cache
def lamps_at(way: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the red and the green lamp of a board shine, from its middle, on the picture."""
    front = BEFORE_POST + 0.135
    return on_picture(way, (0.0, front, LAMPS)), on_picture(way, (0.0, front, -LAMPS))


@cache
def shadow_of(height: float) -> tuple[float, float]:
    """How far across and down the picture the shadow of something `height` metres up falls from
    the ground under it."""
    reach = height * ACROSS / float(SUN[2])
    return -float(SUN[0]) * reach, -float(SUN[1]) * reach * TILT


# Putting them together.


def mast(arms: int) -> Scene:
    """A semaphore's mast on its foot, with no arms on it: its wire on the left, its ladder on the
    right."""
    scene = Scene()
    scene.bounce = 0.05
    top, out = arm_height(arms, 0) + OVER_ARM, 1.35
    with scene.lying():
        ground = [(-out, -out, 0), (out, -out, 0), (out, out, 0), (-out, out, 0)]
        scene.face(ground, STONES, (0, 0, 1))
    with scene.placed(turn=45.0):
        scene.box((-0.62, 0.62), (-0.62, 0.62), (0.0, 0.19), CONCRETE)
        _lattice(scene, (0.19, FOOT), (0.46, 0.28))
        scene.box((-0.34, 0.34), (-0.34, 0.34), (FOOT, FOOT + 0.14), IRON)
    low, red = FOOT + 0.14, False
    while low < top - 1e-6:
        high = low + BANDS if low + 1.4 * BANDS < top else top
        scene.post(0.0, 0.0, (low, high), POST, RED if red else WHITE, sides=14)
        low, red = high, not red
    _finial(scene, top)
    _ladder(scene, (0.27, arm_height(arms, 0) - 0.68))
    _wire(scene, arm_height(arms, arms - 1) - 1.08)
    return scene


def _lattice(scene: Scene, z: tuple[float, float], half: tuple[float, float]) -> None:
    """Four legs leaning in from `half[0]` out at their feet to `half[1]`, laced crosswise."""
    panels = 3
    at = [z[0] + (z[1] - z[0]) * k / panels for k in range(panels + 1)]
    out = [half[0] + (half[1] - half[0]) * k / panels for k in range(panels + 1)]
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for a, b in corners:
        scene.bar((a * half[0], b * half[0], z[0]), (a * half[1], b * half[1], z[1]), 0.115, IRON)
    with scene.thin():
        for (a, b), (c, d) in zip(corners, (*corners[1:], corners[0]), strict=True):
            for k in range(panels):
                low, high = (at[k], out[k]), (at[k + 1], out[k + 1])
                for (one, far_one), (two, far_two) in ((low, high), (high, low)):
                    start = (a * far_one, b * far_one, one)
                    end = (c * far_two, d * far_two, two)
                    scene.bar(start, end, 0.062, IRON)


def _finial(scene: Scene, top: float) -> None:
    """The crown on top of a mast, cast like an open flower on a red ring."""
    ring = ((0.0, 0.21), (0.06, 0.33), (0.16, 0.33), (0.21, 0.16))
    cup = ((0.19, 0.14), (0.41, 0.18), (0.56, 0.41), (0.68, 0.41), (0.75, 0.16))
    petal = ((0.54, 0.06), (0.65, 0.18), (0.81, 0.20), (0.97, 0.15), (1.06, 0.0))
    heart = ((0.68, 0.14), (0.97, 0.21), (1.16, 0.18), (1.30, 0.0))
    turns = [math.radians(turn) for turn in range(0, 360, 60)]
    round_ = [(petal, (0.27 * math.cos(turn), 0.27 * math.sin(turn))) for turn in turns]
    middle = (0.0, 0.0)
    for profile, at in ((ring, middle), (cup, middle), *round_, (heart, middle)):
        paint = RED if profile is ring else CREAM
        scene.lathe([(top + z, out) for z, out in profile], paint, at=at, sides=10)


def _ladder(scene: Scene, z: tuple[float, float]) -> None:
    """A ladder up the back of a mast."""
    near, far, back = 0.29, 0.75, -0.16
    for at in (near, far):
        scene.rope((at, back, z[0]), (at, back, z[1]), 0.073, IRON)
    step = 0.60
    for k in range(int((z[1] - z[0]) / step)):
        high = z[0] + (k + 0.6) * step
        scene.rope((near, back, high), (far, back, high), 0.068, IRON)


def _wire(scene: Scene, top: float) -> None:
    """The wire that pulls the arms, down the front of a mast to a lever with its weight."""
    out, front, low = -0.43, 0.40, 1.45
    scene.rope((out, front, low), (out, front, top), 0.068, IRON)
    with scene.thin():
        scene.bar((0.0, front, low), (out - 0.56, front, low + 0.14), 0.135, IRON)
        weight = _round(out - 0.62, front + 0.08, low + 0.14, 0.26, 14)
        _plate(scene, weight, IRON, 0.19)


def arm(risen: float) -> Scene:
    """An arm risen from 0 at danger to 1 at clear, with its glasses and its lantern, u the way it
    reaches, v towards the viewer and its pivot over the middle of the mast at z = 0."""
    scene = Scene()
    scene.bounce = 0.22
    _lantern(scene)
    with scene.placed(v=BEFORE_MAST, lean=RISE * risen):
        _blade(scene)
        _glasses(scene)
    return scene


def arm_shadow(risen: float) -> Scene:
    """The same arm as high as it hangs on a mast of its own, for the shadow it casts."""
    scene = Scene()
    with scene.placed(v=BEFORE_MAST, z=TOP_ARM, lean=RISE * risen):
        _blade(scene)
    return scene


def _round(u: float, v: float, z: float, radius: float, sides: int = 20) -> list[Spot]:
    turns = [2 * math.pi * k / sides for k in range(sides)]
    return [(u + radius * math.cos(t), v, z + radius * math.sin(t)) for t in turns]


def _plate(scene: Scene, outline: Sequence[Spot], paint: Paint, thick: float) -> None:
    """A plate facing the viewer, as thick as told behind its face."""
    scene.face(outline, paint, (0, 1, 0), (1, 0, 0))
    scene.face([(u, v - thick, z) for u, v, z in outline], paint, (0, -1, 0), (1, 0, 0))
    for one, two in zip(outline, [*outline[1:], outline[0]], strict=True):
        behind = [(u, v - thick, z) for u, v, z in (two, one)]
        scene.face([one, two, *behind], paint, (two[2] - one[2], 0, one[0] - two[0]))


def _blade(scene: Scene) -> None:
    with scene.thin():
        board = [(-BEHIND, 0, -BLADE), (REACH, 0, -BLADE), (REACH, 0, BLADE), (-BEHIND, 0, BLADE)]
        _plate(scene, board, RED, 0.07)
        _plate(scene, _round(END, 0.0, 0.0, END_ROUND), RED, 0.07)
        front, edge = 0.017, 0.16
        low, high, far = -BLADE + edge, BLADE - edge, REACH - 0.08
        stripe = [(edge - BEHIND, front, low), (far, front, low), (far, front, high)]
        scene.face([*stripe, (edge - BEHIND, front, high)], WHITE, (0, 1, 0))
        scene.face(_round(END, front, 0.0, END_ROUND - 0.21), WHITE, (0, 1, 0), (1, 0, 0))
        scene.face(_round(0.0, 0.04, 0.0, 0.125), IRON, (0, 1, 0), (1, 0, 0))


def _glasses(scene: Scene) -> None:
    with scene.thin():
        for at, glass in ((GREEN_AT, GREEN_GLASS), (RED_AT, RED_GLASS)):
            turn = math.radians(at)
            u, z = GLASSES * math.cos(turn), GLASSES * math.sin(turn)
            scene.bar((0.0, -0.03, 0.0), (u * 0.75, -0.03, z * 0.75), 0.145, IRON)
            _plate(scene, _round(u, 0.02, z, GLASS + RIM + BACKING), IRON, 0.07)
            scene.face(_round(u, 0.03, z, GLASS + RIM), CHROME, (0, 1, 0), (1, 0, 0))
            scene.face(_round(u, 0.04, z, GLASS), glass, (0, 1, 0), (1, 0, 0))


def _lantern(scene: Scene) -> None:
    turn = math.radians(RED_AT)
    u, z = GLASSES * math.cos(turn), GLASSES * math.sin(turn)
    scene.bar((0.0, 0.0, z - 0.41), (u, 0.0, z - 0.41), 0.095, IRON)
    scene.box((u - 0.32, u + 0.32), (-0.29, BEFORE_MAST - 0.08), (z - 0.43, z + 0.41), IRON)
    scene.box((u - 0.14, u + 0.14), (-0.14, 0.14), (z + 0.41, z + 0.56), IRON)


def post(boards: int) -> Scene:
    """The post beside a maglev guideway that so many boards of lamps hang on, from its foot on
    its bracket up, with a box of switches at its foot."""
    scene = Scene()
    scene.bounce = 0.10
    scene.post(0.0, 0.0, (0.0, 0.16), 0.27, STEEL, sides=12)
    scene.post(0.0, 0.0, (0.16, board_height(boards, 0) + 0.95), 0.13, STEEL, sides=12)
    scene.box((0.21, 0.68), (-0.19, 0.19), (0.47, 1.40), STEEL)
    return scene


def board() -> Scene:
    """A black board edged white with a red lamp over a green one, each under a hood, facing the
    viewer, its middle at z = 0."""
    scene = Scene()
    scene.bounce = 0.16
    with scene.placed(v=BEFORE_POST), scene.thin():
        _plate(scene, _rounded_board(0.0, 0.095), WHITE, 0.135)
        scene.face(_rounded_board(0.017, 0.0), BOARD, (0, 1, 0), (1, 0, 0))
        for z, glass in ((LAMPS, RED_GLASS), (-LAMPS, GREEN_GLASS)):
            scene.face(_round(0.0, 0.03, z, LAMP + 0.095), IRON, (0, 1, 0), (1, 0, 0))
            scene.face(_round(0.0, 0.04, z, LAMP), glass, (0, 1, 0), (1, 0, 0))
            _hood(scene, z)
    return scene


def _hood(scene: Scene, z: float) -> None:
    """The hood over a lamp of a board, its middle at the height z."""
    out, deep = LAMP + 0.11, 0.46
    turns = [math.radians(turn) for turn in range(20, 161, 20)]
    ring = [(out * math.cos(turn), z + out * math.sin(turn)) for turn in turns]
    for k, ((a, b), (c, d)) in enumerate(itertools.pairwise(ring)):
        middle = (turns[k] + turns[k + 1]) / 2
        hood = [(a, 0.03, b), (c, 0.03, d), (c, deep, d), (a, deep, b)]
        scene.face(hood, IRON, (math.cos(middle), 0, math.sin(middle)))


def _rounded_board(front: float, more: float) -> list[Spot]:
    """The outline of a board of lamps with its corners cut round, `more` metres further out."""
    cut = 0.35
    wide, high = BOARD_WIDE - cut, BOARD_HIGH - cut
    corners = []
    for across, up, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for turn in (start, start + 30, start + 60, start + 90):
            t = math.radians(turn)
            out = cut + more
            corners.append(
                (across * wide + out * math.cos(t), front, up * high + out * math.sin(t))
            )
    return corners


def bracket() -> Scene:
    """The steel bracket a signal stands on off the side of a bridge or a guideway, which lies
    BRACKET metres along u: a small platform on two struts."""
    scene = Scene()
    scene.bounce = 0.10
    scene.box((-0.70, BRACKET), (-0.70, 0.70), (-0.16, 0.0), STEEL.toned(0.82))
    for side in (-0.54, 0.54):
        scene.bar((-0.54, side, -0.16), (BRACKET, side, -1.28), 0.145, STEEL.toned(0.66))
    return scene


# Their pictures.


def mast_name(arms: int, left: bool) -> str:
    """The picture of a mast with so many arms, the highest reaching to the left or the right, its
    ladder on the other side."""
    return f"mast-{arms}-{'left' if left else 'right'}"


def arm_name(way: int, step: int) -> str:
    return f"arm-{way}-{step}"


def shadow_name(name: str) -> str:
    """The picture of the shadow of what another shows, from the same point of the ground."""
    return f"{name}-shadow"


def pictures() -> Iterator[tuple[str, Sprite]]:
    """Every picture of the signals, by name."""
    with drawn_at(FINENESS):
        for arms in range(1, MOST_ARMS + 1):
            for left in (True, False):
                name = mast_name(arms, left)
                lighting = lit(mast(arms), 0.0 if left else 180.0, not left)
                yield name, drawn(lighting, Part.SHORT)
                yield shadow_name(name), drawn(lighting, Part.GROUND)
            yield f"post-{arms}", drawn(lit(post(arms), 0.0), Part.SHORT)
        for way in WAYS:
            left = faces_left(way)
            yield f"board-{way}", drawn(lit(board(), way, left), Part.SHORT)
            for step in range(STEPS):
                name, risen = arm_name(way, step), step / (STEPS - 1)
                yield name, drawn(lit(arm(risen), way, left), Part.SHORT)
                yield shadow_name(name), drawn(lit(arm_shadow(risen), way, left), Part.GROUND)
        for way in BRACKETS:
            yield f"bracket-{way}", drawn(lit(bracket(), way), Part.SHORT)


# How wide the sheet of them all is and how far apart they lie on it, in pixels.
SHEET_WIDE, GAP = 1024, 1


def drawn_sheet() -> tuple[Image.Image, dict[str, list[int]]]:
    """All the pictures on one sheet, and where each lies on it: its left and top edge, its size
    and how far right and down of its corner the point it is drawn from lies, in it or not."""
    cut = {name: _cut(sprite) for name, sprite in pictures()}
    places: dict[str, list[int]] = {}
    x = y = row = 0
    for name in sorted(cut, key=lambda name: (-cut[name].image.height, name)):
        width, height = cut[name].image.size
        if x + width > SHEET_WIDE:
            x, y, row = 0, y + row + GAP, 0
        places[name] = [x, y, width, height, *cut[name].anchor]
        x, row = x + width + GAP, max(row, height)
    sheet = Image.new("RGBA", (SHEET_WIDE, y + row), (0, 0, 0, 0))
    for name, (left, top, *_) in places.items():
        sheet.paste(cut[name].image, (left, top))
    return sheet, {name: places[name] for name in cut}


def _cut(sprite: Sprite) -> Sprite:
    """A picture cut to what it shows."""
    shown = np.asarray(sprite.image)[..., 3] > 0
    rows, cols = np.flatnonzero(shown.any(axis=1)), np.flatnonzero(shown.any(axis=0))
    left, top = int(cols[0]), int(rows[0])
    image = sprite.image.crop((left, top, int(cols[-1]) + 1, int(rows[-1]) + 1))
    return Sprite(image, (sprite.anchor[0] - left, sprite.anchor[1] - top))

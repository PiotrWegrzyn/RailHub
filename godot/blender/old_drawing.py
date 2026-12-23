"""The old game's drawing of an engine as solid parts, to stand a first model of it on.

`record_old.py` draws the engine once more the old game's way and writes down what each helper of that drawing was asked
for: a round turned on a lathe, a box, a bent pipe, a row of rivets, words. Here they become the kit's own shapes, round
where they are round, in the kit's finishes. What was laid face by face by hand comes over as those faces. Parts are told
by the names of the old class's methods, so a script leaves out what it draws better itself.
"""

import json
import math
import subprocess
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

from mathutils import Vector
from train_kit import Paint, Train
from train_parts import heads

HERE = Path(__file__).resolve().parent
KEPT = HERE / "old"
THIN = 0.068
"""What is narrower than this is no wider than a pixel from afar, and is drawn only up close."""


def _parts(name: str) -> list[dict]:
    spot = KEPT / f"{name}.json"
    if not spot.exists():
        root, key = HERE.parents[1], name.split("_", 1)[1]
        subprocess.run(
            ["uv", "run", "python", HERE / "record_old.py", KEPT, key], cwd=root, check=True
        )
    return json.loads(spot.read_text())


def finish_of(rgb: tuple[int, int, int], shine: float) -> str:
    """How a colour of the old drawing looks: bright steel and brass as metal, dark iron dull, paint as it shone there."""
    r, g, b = rgb
    spread = max(rgb) - min(rgb)
    if spread < 36 and b >= r and 95 < g < 235 and max(rgb) - g < 26:
        return "metal"
    if r > 150 and 60 < r - b and 0.5 < g / r < 0.86 and r - g > 20 and g > b:
        return "metal"
    if shine < -0.2:
        return "matte"
    if spread < 22 and max(rgb) < 78:
        return "iron"
    return "gloss" if shine > 0.55 else "paint"


class Old:
    """One vehicle of the old game, part by part."""

    def __init__(self, name: str) -> None:
        self.parts = _parts(name)

    def names(self) -> list[str]:
        return sorted({p["at"].split("/")[-1] for p in self.parts})

    def draw(
        self,
        t: Train,
        skip: Iterable[str] = (),
        only: Iterable[str] = (),
        kinds: Iterable[str] = (),
        paint: Callable[[tuple[int, int, int], Paint], Paint] | None = None,
        where: Callable[[Vector, Vector], bool] | None = None,
    ) -> None:
        """Lays the parts down but those of the methods to `skip`, or `only` some; `kinds` leaves out kinds of parts, such as
        text. `paint` may change a colour, and `where` says of a part's lowest and highest corner whether it is wanted."""
        skip, only, kinds = set(skip), set(only), set(kinds)
        for p in self.parts:
            path = p["at"].split("/")
            if (only and not only & set(path)) or skip & set(path) or p["k"] in kinds:
                continue
            start = len(t.faces)
            self._lay(t, p, paint)
            if where and len(t.faces) > start:
                points = [q for f in t.faces[start:] for q in f[0]]
                low = Vector([min(q[i] for q in points) for i in range(3)])
                high = Vector([max(q[i] for q in points) for i in range(3)])
                if not where(low, high):
                    del t.faces[start:]

    def _lay(self, t: Train, p: dict, change: Callable | None) -> None:
        def paint(rgb: list[int]) -> Paint:
            look = Paint(tuple(rgb), finish_of(tuple(rgb), p.get("s", 0.0)))
            return change(tuple(rgb), look) if change else look

        kind = p["k"]
        lay = getattr(self, f"_{kind}", None)
        if lay is None:
            return
        if "turn" in p or "off" in p:
            off = p.get("off", [0.0, 0.0])
            with t.moved(off[0], off[1], 0.0, 180.0 * p.get("turn", 0)):
                lay(t, p, paint)
        else:
            lay(t, p, paint)

    def _box(self, t: Train, p: dict, paint: Callable) -> None:
        x, y, z = p["x"], p["y"], p["z"]
        size = sorted((x[1] - x[0], y[1] - y[0], z[1] - z[0]))
        if size[0] < 1e-5:
            return
        look = paint(p["c"])
        edge = min(0.012, size[0] * 0.18) if size[1] > 0.05 else 0.0
        if p.get("r"):
            edge = min(p["r"] / 2, size[0] * 0.3)
        with _seen(t, size[1] if size[0] < THIN else size[0]):
            t.box(x, y, z, look, edge)
            if p.get("top"):
                t.face(
                    [
                        (a, b, z[1] + 0.001)
                        for a, b in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))
                    ],
                    paint(p["top"]),
                    (0, 0, 1),
                )

    def _lathe(self, t: Train, p: dict, paint: Callable) -> None:
        a, line = Vector(p["a"]), [tuple(q) for q in p["l"]]
        r = max(q[1] for q in line)
        long = max(q[0] for q in line) - min(q[0] for q in line)
        sides = 64 if r > 0.6 else 48 if r > 0.35 else 32 if r > 0.14 else 20 if r > 0.05 else 12
        with _seen(t, min(2 * r, long) if long > 0.02 else 2 * r):
            t.turned(a, a + Vector(p["d"]), line, paint(p["c"]), sides, caps=False)

    def _pipe(self, t: Train, p: dict, paint: Callable) -> None:
        points = [q for i, q in enumerate(p["p"]) if i == 0 or math.dist(q, p["p"][i - 1]) > 1e-4]
        if len(points) < 2:
            return
        closed = len(points) > 3 and math.dist(points[0], points[-1]) < 1e-3
        with _seen(t, 2 * p["r"]):
            t.pipe(
                points[:-1] if closed else points,
                p["r"],
                paint(p["c"]),
                8 if p["r"] < 0.02 else 12,
                closed=closed,
            )

    def _bar(self, t: Train, p: dict, paint: Callable) -> None:
        a, b = p["p"]
        way = Vector(b) - Vector(a)
        up = (0, 0, 1) if abs(way.x) >= abs(way.z) else (1, 0, 0)
        with _seen(t, p["h"]):
            t.bar(p["p"], p["w"], p["h"], paint(p["c"]), up)

    def _beam(self, t: Train, p: dict, paint: Callable) -> None:
        way = (Vector(p["p"][1]) - Vector(p["p"][0])).normalized()
        up = (0, 0, 1) if abs(way.z) < 0.9 else (1, 0, 0)
        with _seen(t, min(p["w"], p["h"])):
            t.bar(p["p"], p["w"], p["h"], paint(p["c"]), up)

    def _heads(self, t: Train, p: dict, paint: Callable) -> None:
        look = paint(p["c"])
        for at, way in zip(p["p"], p["n"], strict=True):
            heads(t, [at], way, look, 0.014)

    def _text(self, t: Train, p: dict, paint: Callable) -> None:
        with t.fine():
            t.lettering(p["t"], p["w"], p["on"], p["m"], p["h"], paint(p["c"]), "gill")

    def _flat(self, t: Train, p: dict, paint: Callable) -> None:
        points = [Vector(q) for q in p["p"]]
        spans = sorted(max(q[i] for q in points) - min(q[i] for q in points) for i in range(3))
        with _seen(t, spans[1]):
            t.face(points, paint(p["c"]), p["n"])

    def _faces(self, t: Train, p: dict, paint: Callable) -> None:
        for corners, rgb, way in zip(p["g"], p["cs"], p["ns"], strict=True):
            points = []
            for q in corners:
                if not points or math.dist(q, points[-1]) > 1e-4:
                    points.append(Vector(q))
            if len(points) > 2 and math.dist(points[0], points[-1]) < 1e-4:
                points.pop()
            if len(points) > 2:
                t.face(points, paint(rgb), way if any(way) else None)


def _seen(t: Train, narrow: float) -> AbstractContextManager[None]:
    """Whether a part this narrow is drawn from afar too."""
    return t.fine() if narrow < THIN else nullcontext()

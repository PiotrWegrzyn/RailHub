"""The goods wagons taken apart for the game: the bodies that many goods share, and what each good has of its own, the letters
and the picture on its sides and what lies on it. A whole model of every good and age would take half a gigabyte; the
game puts a wagon together out of these and paints it (`godot/wagons.gd`).

Goods of one kind and generation have the same faces but for what tells the good. So all of them are built here, faces found
in every one are the body, and the colours those have in each are its paints: a face of the body only keeps which paint it
wears and how light, worn and dusty it is at its corners.

The coaches are here too, each a kind of its own: nothing is shared but by the full and the empty one.

Run with a folder and kinds after it: `-- OUT open_5 wooden_3`, or nothing for all. `godot/blender/pack_wagons.gd` makes the
game's files of what this writes: for every kind `KIND.json` and `KIND.bin`.
"""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import bpy
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import carriages_2
import coaches
import dining_2
import wagons
import wagons_2
from mathutils.bvhtree import BVHTree
from train_kit import DUST, OUT, PICTURE, REST, SEE_THROUGH, Paint, Train, _in_sight, _lookouts
from wagon_kit import deepen, flatten

type Face = tuple[list, Paint, bool]

OWN = {
    "matte": 255,
    "paint": 254,
    "iron": 253,
    "metal": 252,
    "gloss": 251,
    "polish": 250,
    "glass": 249,
    "window": 249,
    "picture": 248,
}
"""What stands in place of a paint's number for a face with a colour of its own, by its finish."""
FROM = (20.0, 15.0)
"""From how many degrees over the ground up a wagon and a coach are seen."""
NEAR = 1.6
"""How far off, of 255, a paint may be from a lighter or darker one it is told as a shade of."""


class Body(Train):
    """A body's faces, the paint of each told by its number and its shade: (shade, number, 0)."""

    def _told(self, corners: list, paint: Paint) -> list[float]:
        shade, number, _ = paint.rgb
        out = []
        for k, p in enumerate(corners):
            tint = paint.tints[k] if paint.tints else 1.0
            bare = paint.bare[k] if paint.under and paint.bare else 0.0
            out += [min(1.0, tint * shade / 2), bare, 2 * dust(self, p), number / 255]
        return out


class Own(Train):
    """What a wagon has of its own, in its own colours."""

    def _told(self, corners: list, paint: Paint) -> list[float]:
        finish = OWN[finish_of(paint)] / 255
        return [
            c
            for rgb in self.shown(corners, paint)
            for c in (*(min(255.0, c) / 255 for c in rgb), finish)
        ]


def finish_of(paint: Paint) -> str:
    return "picture" if paint.finish.startswith(PICTURE) else paint.finish


def dust(t: Train, p: object) -> float:
    return t._grime(p, None, (0.0, 0.0, 0.0))[0] / DUST[0]


class Made(NamedTuple):
    """A vehicle's faces: those it has full and empty, those of its load, and those that show only when it is empty."""

    t: Train
    body: list[Face]
    load: list[Face]
    bare: list[Face]


COACHES = ("passengers", "mail", "dining")


def groups() -> dict[str, list[str]]:
    """The goods of each kind of wagon, by the kind's name and generation."""
    found: dict[str, list[str]] = {}
    for told in wagons.every():
        good, _, n = told.rpartition("_")
        found.setdefault(f"{wagons.kind_of(good, int(n))}_{n}", []).append(good)
    for good in sorted(wagons.SIGHT):
        found[f"first_{good}_2"] = [good]
    for n in range(1, 8):
        found |= {f"{good}_{n}": [good] for good in COACHES if n > 1 or good != "dining"}
    return found


def coach(good: str, n: int, full: bool) -> Train:
    if n == 2:
        if good == "passengers":
            return carriages_2.coach(full)
        return carriages_2.van() if good == "mail" else dining_2.dining_car()
    t = coaches.passengers(n, full) if good == "passengers" else coaches.MAKERS[good](n)
    deepen(t, 1.2, 0.95)
    t.grime(0.26, 1.0)
    return t


def built(good: str, kind: str, n: int) -> Made:
    if good in COACHES:
        full = coach(good, n, True)
        return (
            apart(coach(good, n, False), full)
            if good == "passengers"
            else Made(full, full.faces, [], [])
        )
    if kind.startswith("first_"):
        return apart(wagons_2.wagon(good, False), wagons_2.wagon(good, True))
    whole, load = wagons.parts(good, n)
    body = whole if load == len(whole.faces) else wagons.parts(good, n, False)[0]
    return Made(body, body.faces, whole.faces[load:], [])


def apart(empty: Train, full: Train) -> Made:
    """A vehicle told apart by what it has empty and full."""
    left = Counter(shape(face) for face in full.faces)
    body, bare = [], []
    for face in empty.faces:
        key = shape(face)
        (body if left[key] else bare).append(face)
        left[key] -= left[key] > 0
    load = []
    for face in reversed(full.faces):
        key = shape(face)
        if left[key]:
            left[key] -= 1
            load.append(face)
    return Made(empty, body, load[::-1], bare)


def shape(face: Face) -> tuple:
    """What a face is but for its colour."""
    corners, paint, fine = face
    marks = [round(c * 5000) for p in corners for c in p]
    marks += [round(c * 1000) for spot in paint.spots for c in spot]
    return (
        finish_of(paint),
        fine,
        paint.soft,
        *marks,
        *(round(c * 200) for c in (*paint.tints, *paint.bare)),
    )


def shared(all_of: list[list[Face]]) -> list[list[int]]:
    """Which faces every one of some wagons has: for each of them where it is found in each."""
    where = []
    for faces in all_of:
        by: dict[tuple, list[int]] = {}
        for i, face in enumerate(faces):
            by.setdefault(shape(face), []).append(i)
        where.append(by)
    out = []
    for key, spots in where[0].items():
        many = min(len(by.get(key, ())) for by in where)
        out += [[by[key][k] for by in where] for k in range(min(many, len(spots)))]
    return sorted(out)


def paints_of(
    colours: np.ndarray, kinds: list[tuple]
) -> tuple[list[tuple[int, float]], list[tuple[np.ndarray, tuple]]]:
    """The fewest paints for faces of some colours, one row a face and in it one colour for each wagon: the paint and the
    shade of each face, and the paints. Faces of one finish whose colours are lighter or darker by as much in every wagon
    share a paint."""
    found: list[tuple[np.ndarray, tuple]] = []
    known: dict[tuple, tuple[int, float]] = {}
    told: list[tuple[int, float]] = [(0, 1.0)] * len(kinds)
    for i in sorted(range(len(kinds)), key=lambda i: -colours[i].sum()):
        key = (kinds[i], colours[i].round(1).tobytes())
        if key not in known:
            for k, (paint, kind) in enumerate(found):
                if kind != kinds[i]:
                    continue
                shade = float((colours[i] * paint).sum() / max(1.0, (paint * paint).sum()))
                if abs(colours[i] - shade * paint).max() < NEAR:
                    known[key] = (k, shade)
                    break
            else:
                known[key] = (len(found), 1.0)
                found.append((colours[i], kinds[i]))
        told[i] = known[key]
    return told, found


def in_view(faces: list[Face], among: list[Face], low: float) -> list[Face]:
    """Those of some faces that can be seen of a wagon, as `Train.drop_hidden` finds them."""
    lookouts = _lookouts(low)
    trees = {}
    for fine in (False, True):
        points, polys = [], []
        for corners, paint, is_fine in among:
            if paint.finish not in SEE_THROUGH and (fine or not is_fine):
                polys.append(range(len(points), len(points) + len(corners)))
                points += corners
        trees[fine] = BVHTree.FromPolygons(points, polys)
    return [f for f in faces if _in_sight(f[0], trees[f[2]], lookouts)]


def flat(faces: list[Face]) -> list[Face]:
    t = Train()
    t.faces = faces
    flatten(t)
    return t.faces


class Box:
    """Arrays one after another in one file, each told by where it begins and how much of it there is."""

    def __init__(self) -> None:
        self.bytes = bytearray()

    def put(self, t: Train, faces: list[Face]) -> dict[str, dict]:
        """The meshes of some faces, `body` and `fine`, as the game's arrays, and those of their windows by themselves."""
        out = {}
        for part, fine, clear in (
            ("body", False, False),
            ("fine", True, False),
            ("body_window", False, True),
            ("fine_window", True, True),
        ):
            some = [f for f in faces if f[2] is fine and (f[1].finish in SEE_THROUGH) is clear]
            if some:
                t._mesh(part, some)
                out[part] = self._arrays(bpy.context.collection.objects[-1].data)
                for thing in list(bpy.data.objects):
                    bpy.data.objects.remove(thing, do_unlink=True)
        return out

    def _arrays(self, mesh: bpy.types.Mesh) -> dict:
        mesh.calc_loop_triangles()
        loops = np.empty(3 * len(mesh.loop_triangles), np.int32)
        mesh.loop_triangles.foreach_get("loops", loops)
        points, normals = (
            np.empty(3 * len(mesh.vertices), np.float32),
            np.empty(3 * len(mesh.loops), np.float32),
        )
        mesh.vertices.foreach_get("co", points)
        mesh.corner_normals.foreach_get("vector", normals)
        of, colours = np.empty(len(mesh.loops), np.int32), np.empty(4 * len(mesh.loops), np.float32)
        mesh.loops.foreach_get("vertex_index", of)
        mesh.color_attributes["Color"].data.foreach_get("color", colours)
        spots = np.zeros(2 * len(mesh.loops), np.float32)
        if mesh.uv_layers:
            mesh.uv_layers[0].data.foreach_get("uv", spots)
        rows = np.hstack([
            (points.reshape(-1, 3)[of] * 5000).round(),
            (normals.reshape(-1, 3) * 127).round(),
            (colours.reshape(-1, 4) * 255).round().clip(0, 255),
            (spots.reshape(-1, 2) * 2000).round(),
        ]).astype(np.int32)[loops]  # fmt: skip
        kept, triangles = np.unique(rows, axis=0, return_inverse=True)
        triangles = triangles.reshape(-1, 3)
        whole = (
            (triangles[:, 0] != triangles[:, 1])
            & (triangles[:, 1] != triangles[:, 2])
            & (triangles[:, 0] != triangles[:, 2])
        )
        x, y, z = kept[:, 0] / 5000, kept[:, 1] / 5000, kept[:, 2] / 5000
        u, v, w = kept[:, 3], kept[:, 4], kept[:, 5]
        long = np.maximum(1.0, np.sqrt(u * u + v * v + w * w))
        return {
            "corners": len(kept),
            "at": self._keep(np.stack([x, z, -y], 1).astype("<f4")),
            "normal": self._keep((np.stack([u, w, -v], 1) / long[:, None]).astype("<f4")),
            "colour": self._keep(kept[:, 6:10].astype(np.uint8)),
            "spot": self._keep(
                np.stack([kept[:, 10] / 2000, 1 - kept[:, 11] / 2000], 1).astype("<f4")
            ),
            "triangles": self._keep(triangles[whole][:, [0, 2, 1]].astype("<i4")),
        }

    def _keep(self, array: np.ndarray) -> list[int]:
        start = len(self.bytes)
        self.bytes += array.tobytes()
        return [start, len(self.bytes) - start]


def split(name: str, goods: list[str]) -> None:
    """Writes one kind of wagon: its body, its paints for each good and what each good has of its own."""
    kind, _, n = name.rpartition("_")
    low = FROM[goods[0] in COACHES]
    made = [built(good, kind, int(n)) for good in goods]
    each = [one.body for one in made]
    common = [at for at in shared(each) if each[0][at[0]][1].finish not in SEE_THROUGH]
    colours = np.array([[each[g][i][1].rgb for g, i in enumerate(at)] for at in common], np.float64)
    first = [each[0][at[0]] for at in common]
    told, found = paints_of(colours, [(finish_of(p), p.under) for _, p, _ in first])
    assert len(found) < min(OWN.values()), f"{name} has {len(found)} paints"
    body = Body()
    body._grime = made[0].t._grime
    body.faces = flat([
        (corners, paint._replace(rgb=(shade, float(number), 0.0)), fine)
        for (corners, paint, fine), (number, shade) in zip(first, told, strict=True)
    ])  # fmt: skip
    body.faces = in_view(body.faces, body.faces, low)
    box, out = Box(), {"kind": name, "goods": {}}
    out["body"] = box.put(body, body.faces)
    for g, good in enumerate(goods):
        taken = {at[g] for at in common}
        own = Own()
        own._grime = made[g].t._grime
        marks = flat([face for i, face in enumerate(each[g]) if i not in taken])
        load, bare = flat(made[g].load), flat(made[g].bare)
        always = body.faces + marks
        out["goods"][good] = {
            "paints": [[[round(c, 1) for c in paint[g]], OWN[finish], under and [round(c, 1) for c in under]] for paint, (finish, under) in found],
            "marks": box.put(own, in_view(marks, always, low)),
            "load": box.put(own, in_view(load, always + load, low)),
            "bare": box.put(own, in_view(bare, always + bare, low)),
        }  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(out, separators=(",", ":")))
    (OUT / f"{name}.bin").write_bytes(box.bytes)
    own_of = lambda what: [
        sum(p["triangles"][1] for p in out["goods"][good][what].values()) // 12 for good in goods
    ]
    print(
        f"LIGHT {name}: {len(goods)} goods, body {sum(p['triangles'][1] for p in out['body'].values()) // 12:,} triangles,"
        f" {len(found)} paints, marks up to {max(own_of('marks')):,}, load up to {max(own_of('load')):,}"
    )


if __name__ == "__main__":
    kinds = groups()
    for told in REST[1:] or kinds:
        split(told, kinds[told])

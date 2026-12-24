"""Small things of the cement works, tool works, factories and the logging camp that their old drawings painted in a way no model
takes: heaps lying before a roof, a cart's ruts, the gloom of a gateway, fires in forges, boards of cups, a badge and the trees
of the woods."""

import numpy as np
import old_art as o
from old import crafts_kit
from old import works_kit as kit

from railroads.ui.pixel.art import cement, factories, half_works, mines, porcelain, toolmaking
from railroads.ui.pixel.art.painter import shade

M = kit.M


@o.catches(cement._cement_heap)
def _heap(p, f, centre, radius, high, colours, rng, lump=0.16, density=3.0) -> None:
    at, base = kit.spot(*f.at(*centre, 0.0)), colours[0][0]
    finish = "coal" if max(base) < 90 else "gravel"
    other = colours[1][0] if len(colours) > 1 else base
    seed = round(centre[0] * 7 + centre[1])
    kit.made(
        kit.heap(at, radius[0], high, base, finish, seed, 14, other, deep=radius[1]), still=True
    )


@o.catches(factories._ruts)
def _ruts(p, f, u, v0, v1) -> None:
    """Two worn strips on the ground."""
    for side in (-0.75, 0.75):
        spots = [
            (u + side - 0.16, v0),
            (u + side + 0.16, v0),
            (u + side + 0.16, v1),
            (u + side - 0.16, v1),
        ]
        at = [kit.spot(*f.at(*q, 0.0)) + kit.Z * 0.065 for q in spots]
        kit.made([o.Part(at, factories.FACTORY_RUT, "earth", out=kit.Z)], still=True)


@o.catches(half_works.pyramid)
def _pyramid(p, f, block, z, rise, slate, edge) -> None:
    u0, u1, v0, v1 = block
    apex = kit.spot(*f.at((u0 + u1) / 2, (v0 + v1) / 2, z + rise))
    corners = [kit.spot(*f.at(u, v, z)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    middle = sum(corners) / 4
    found = [
        o.Part([a, b, apex], slate, "slates", out=(a + b) / 2 - middle)
        for a, b in zip(corners, [*corners[1:], corners[0]], strict=True)
    ]
    for a in corners[:3]:
        found += kit.rod(a, apex, 0.07, edge, sides=4)
    kit.made(found)


@o.catches(toolmaking._tool_tunnel)
def _tunnel(p, face, s0, s1, deep) -> None:
    """The gloom of the gateway, which stands before the wall behind the bay that comes forward."""
    at = [
        kit.spot(*face.at(s, z, -0.45))
        for s, z in ((s0 - 1, 0), (s1 + 1, 0), (s1 + 1, 6), (s0 - 1, 6))
    ]
    kit.made([o.Part(at, toolmaking.TOOL_GLOOM, "boards", out=o.TOWARDS)], still=True)


@o.catches(mines._camp_tree)
def _tree(p, f, u, v, look, trunk=None) -> None:
    kind, radius, _, seed = look
    at = kit.spot(*f.at(u, v))
    if kind == "pine":
        kit.made(kit.fir(at, 7.2 * radius), still=True)
    elif trunk == 0.0:
        kit.made(kit.leafy(at, 3.0 * radius, 0.0, seed), still=True)
    else:
        kit.made(kit.leafy(at, 4.6 * radius, 1.6, seed), still=True)


ROLLING = ("_fire_brick_wagon", "_tub", "_wagon", "_chem_wagon", "_works_wagon", "_glassm_wagon")
"""The drawings of wagons whose wheels are plain round blots, two and two."""
IN_ORDER = o.in_order


def _on_wheels(ops: list[dict], *more: object) -> tuple:
    """Wheels for the blots under a wagon, which would else be balls: discs standing on the rails, square to the line they
    stand in. The wheels over a blast furnace's skip hoist get spokes."""
    rows: dict[tuple, list[dict]] = {}
    for op in ops:
        plain = op["op"] == "ball" and op["rise"] > 0.15 and max(op["rgb"]) < 60
        if plain and o.KEPT[op["calls"][-1]].f_code.co_name in ROLLING:
            rows.setdefault((op["calls"], round(op["r"], 2)), []).append(op)
    for wheels in rows.values():
        if len(wheels) < 2:
            continue
        along = np.array(wheels[1]["at"]) - np.array(wheels[0]["at"])
        out = np.array([0.0, -1.0, 0.0] if abs(along[0]) > abs(along[1]) else [1.0, 0.0, 0.0])
        for op in wheels:
            at, r, iron = np.array(op["at"], dtype=float), op["rise"], op["rgb"]
            at += o.TOWARDS * max(0.0, r - at[2]) / o.TOWARDS[2]
            tread = [c * 1.5 for c in iron]
            found = o.round_body([(at - out * 0.1, r), (at + out * 0.06, r)], out, tread, tread, 14)
            found += o.round_body([(at, r * 0.8), (at + out * 0.08, r * 0.78)], out, iron, iron, 14)
            found += o.round_body(
                [(at, r * 0.26), (at + out * 0.16, r * 0.2)], out, tread, tread, 8
            )
            op |= {"op": "made", "parts": [q for q in found if q.n @ o.TOWARDS > -0.05]}
    kept = []
    for op in ops:
        drawn_by = o.KEPT[op["calls"][-1]].f_code.co_name if op["calls"] else ""
        if op["op"] == "ball" and drawn_by == "_steel_furnace" and op["at"][2] > 15:
            if op["rise"] < 0.9:
                continue
            frame = op["rgb"]
            wheel = crafts_kit.wheel(
                op["at"], 1.05, frame, shade(frame, 1.5), 8, (1.0, 0.0, 0.0), 0.12
            )
            op = op | {"op": "made", "parts": wheel}
        kept.append(op)
    return IN_ORDER(kept, *more)


o.in_order = _on_wheels


@o.catches(mines._patches)
def _patches(p, f, spots, colour, alpha) -> None:
    """The floor of the clearing where it is trodden: rounds of thin earth, and one strip along a path."""
    at = [kit.spot(*f.at(u, v)) for u, v, *_ in spots]
    if len(spots) < 9:
        turns = np.linspace(0, 2 * np.pi, 15)[:-1]
        for (_, _, ru, rv), middle in zip(spots, at, strict=True):
            rim = [tuple(middle + (ru * np.cos(t), rv * np.sin(t), 0)) for t in turns]
            o.note("ground", at=rim, surface="earth", rgb=o.rgb(colour), bare=0.8 * alpha)
        return
    left, right = [], []
    for k, middle in enumerate(at):
        way = at[min(k + 1, len(at) - 1)] - at[max(k - 1, 0)]
        side = np.array([-way[1], way[0], 0.0]) / (np.linalg.norm(way) or 1.0) * spots[k][2]
        left.append(tuple(middle + side))
        right.append(tuple(middle - side))
    o.note("ground", at=[*left, *right[::-1]], surface="earth", rgb=o.rgb(colour), bare=0.6 * alpha)


FORGE = (
    (210, 107, 33),
    (255, 218, 130),
    (252, 146, 54),
    (255, 224, 144),
    (248, 146, 52),
    (255, 222, 140),
)


@o.mends(
    "tool_works", "big_tool_works", "mega_tool_works", "silver_mine",
    "cement_works", "big_cement_works", "mega_cement_works",
)  # fmt: skip
def _lit(name: str, parts: list) -> list:
    kit.glow(parts, *FORGE)
    return kit.slim(parts) if name in ("mega_cement_works", "mega_tool_works") else parts


@o.mends("logging_camp")
def _camp(name: str, parts: list) -> list:
    return kit.slim(parts, 0.003)


@o.catches(porcelain._porcelain_board)
def _board(p, f, a, long, along, colour, rng) -> None:
    """A board of cups, every other one blue, or all of cream clay not fired yet."""
    u, v, z = a
    way = np.array([along[0], along[1], 0.0])
    foot = kit.spot(*f.at(u, v, z))
    side = np.cross(kit.Z, way) * 0.1
    plank = np.array([foot - side, foot + way * long - side, foot + way * long + side, foot + side])
    found = o.hexahedron(plank - kit.Z * 0.05, plank, porcelain.PORCELAIN_PLANK, None)
    count = max(2, round(long / 0.27))
    china = colour == porcelain.PORCELAIN_CHINA
    for k in range(count):
        at = foot + way * long * (k + 0.5) / count
        paint = porcelain.PORCELAIN_COBALT if china and k % 2 else colour
        found += kit.lathe(at, [(0.0, 0.07), (0.2, 0.11)], paint, sides=6, cap=shade(paint, 0.8))
    kit.made(part for part in found if part.n @ o.TOWARDS > -0.05)


@o.mends("car_dealer")
def _dealer(name: str, parts: list) -> list:
    """What he sells in letters along the front, and the badge on his pylon flat rather than a ball."""
    white = (250, 248, 244)

    def told(part) -> bool:
        low, high = part.at[:, 2].min(), part.at[:, 2].max()
        return kit.near(part.rgb, white) and (
            5.3 < low and high < 5.8 or part.at[:, 0].max() < -10.5
        )

    parts = kit.without(parts, told)
    parts += crafts_kit.word(
        (-7.6, -3.25, 5.12), (7.4, -3.25, 5.12), kit.Z * 0.95, "AUTO SALON", white
    )
    middle, along = np.array([-11.5, -9.6, 8.5]), np.array([1.0, 1.0, 0.0]) / np.sqrt(2)
    out = np.array([1.0, -1.0, 0.0]) / np.sqrt(2)
    for r, off, paint in ((1.1, 0.04, white), (0.72, 0.06, (204, 40, 46)), (0.3, 0.08, white)):
        ring = [
            middle + out * off + (along * np.cos(t) + kit.Z * np.sin(t)) * r
            for t in np.linspace(0, 2 * np.pi, 25)[:-1]
        ]
        parts.append(o.Part(ring, paint, out=out))
    return parts

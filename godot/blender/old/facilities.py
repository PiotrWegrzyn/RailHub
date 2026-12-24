"""Engine sheds, `engine_shed_1` to `_3` and each with a sand drying house as `engine_shed_1_sanded`: solids all round, their lead
track running out along x, so that the map can turn them to any track."""

import old_art as o

from railroads.ui.pixel.art import built, facilities
from railroads.ui.pixel.art.lit_scene import CELL_METRES

BRICKS = 9.0
"""From how many square metres on a brick-coloured wall shows its courses."""


def _faces(level: int, sanded: bool) -> list[o.Part]:
    model = built.stretched(facilities.roundhouse(level, sanded), facilities.ROUNDHOUSE_SIZE, 1.0)
    found = []
    for face in model.faces:
        if not face.drawn(True):
            continue
        at = [tuple(c * CELL_METRES for c in q) for q in face.corners]
        for part in o.in_pieces(
            o.Part(at, list(face.color), "matte", fine=face.fine, out=face.normal)
        ):
            if abs(part.n[2]) < 0.1 and o._area(part.at) > BRICKS and o.bricky(part.rgb):
                part.finish = "brick"
            elif 0.2 < part.n[2] < 0.97 and o._area(part.at) > BRICKS:
                part.finish = "slates"
            found.append(part)
    return found


def _drawn(level: int, sanded: bool) -> object:
    o.note("made", parts=_faces(level, sanded), rgb=[0, 0, 0])
    return o._not_painted(None, None)


for level in facilities.BUILT:
    for sanded in (False, True):
        name = f"engine_shed_{level}" + "_sanded" * sanded
        o.registry.SPRITES[name] = lambda level=level, sanded=sanded: _drawn(level, sanded)
        o.TURNS_ON_MAP.add(name)

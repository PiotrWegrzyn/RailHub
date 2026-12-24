"""Writes the buffer stops of the Python game (railroads.ui.pixel.track_ends), models in metres, for the
map of the Godot game: the triangles of each kind with their colours, x along the track and out of its end,
y up and z across it.

    uv run python tools/godot/stops.py godot/game/map/stops.json"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from railroads.ui.pixel.track_ends import STOPS, _model  # noqa: E402


def triangles(kind: str) -> dict[str, list[float]]:
    model = _model(kind)
    spots, ways, paints = [], [], []
    for face, way, paint in zip(model.faces, model.ways, model.paints, strict=True):
        corners = [model.corners[at] for at in face]
        for second, third in zip(corners[1:-1], corners[2:], strict=True):
            for u, v, up in (corners[0], second, third):
                spots += [round(float(u), 3), round(float(up), 3), round(float(v), 3)]
                ways += [round(float(way[0]), 3), round(float(way[2]), 3), round(float(way[1]), 3)]
                paints += [int(channel) for channel in paint]
    return {"spots": spots, "ways": ways, "paints": paints}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps({kind: triangles(kind) for kind in STOPS}, separators=(",", ":")))

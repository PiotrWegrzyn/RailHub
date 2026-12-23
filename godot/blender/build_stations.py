"""Builds the five stations of the trial in true metres: station_l1.glb to station_l5.glb, each in a module of its own.

Run: blender -b --factory-startup --python godot/blender/build_stations.py -- OUT_DIR [NAME ...] [--quick]

x runs along the track, -y towards the viewer, z up. The served track's centre line is y = -7.6, the platform edge y = -6.0. A
second track lies at y = -12.6, at levels 3 to 5 with an island platform behind it from y = -14.2 to -17.3. Platforms are 0.9 m
high. The track itself is not modelled.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from long_station import long_station
from skirted_station import skirted_station
from spire_station import spire_station
from timber_depot import timber_depot
from train_kit import OUT
from twin_towered_station import twin_towered_station

BUILDS = {
    "station_l1": timber_depot,
    "station_l2": skirted_station,
    "station_l3": spire_station,
    "station_l4": long_station,
    "station_l5": twin_towered_station,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = [name for name in sys.argv[sys.argv.index("--") + 2 :] if not name.startswith("--")]
    for name in names or BUILDS:
        BUILDS[name]("--quick" in sys.argv)


if __name__ == "__main__":
    main()

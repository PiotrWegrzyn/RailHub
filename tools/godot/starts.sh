#!/bin/bash
# Writes the starts kept in git again, after a change to tables.py or to parts/: the new game of 1850,
# those of June 1868 and May 1968 from the folder with early.save and late.save, and the tutorial's.
#   tools/godot/starts.sh FOLDER
set -e
cd "$(dirname "$0")/../.."
python="uv run --project /Users/peter/PycharmProjects/Railroads --no-sync python"
$python tools/godot/start.py --new poland --year 1850 --seed 7 godot/data/starts/poland-1850.json
$python tools/godot/start.py "$1/early.save" godot/data/starts/poland-1868.json
$python tools/godot/start.py "$1/late.save" godot/data/starts/poland-1968.json
$python tools/godot/window_tutorial.py

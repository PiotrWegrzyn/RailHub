#!/bin/bash
# Writes the starts kept in git again, after a change to tables.py or to parts/: the games of June 1868 and May 1968
# saved in play, from the folder with early.save and late.save, and the tutorial's. New games the core begins itself.
#   tools/godot/starts.sh FOLDER
set -e
cd "$(dirname "$0")/../.."
python="uv run --project /Users/peter/PycharmProjects/Railroads --no-sync python"
$python tools/godot/start.py "$1/early.save" godot/data/starts/poland-1868.json
$python tools/godot/start.py "$1/late.save" godot/data/starts/poland-1968.json
$python tools/godot/window_tutorial.py

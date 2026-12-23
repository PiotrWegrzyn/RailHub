#!/bin/bash
# Writes the starts kept in git again, after a change to tables.py or to parts/: a new game for each year the main
# menu offers, the games of June 1868 and May 1968 saved in play, from the folder with early.save and late.save, and
# the tutorial's. The land round them that the player can buy changes only with how the world grows and takes from half
# a minute to two a place, so it is written again only with --places.
#   tools/godot/starts.sh FOLDER [--places]
set -e
cd "$(dirname "$0")/../.."
python="uv run --project /Users/peter/PycharmProjects/Railroads --no-sync python"
tools="start"
if [ "$2" = "--places" ]; then tools="places start"; fi
for tool in $tools; do
    for year in 1850 1875 1900 1925 1950 1975 2000; do
        $python tools/godot/$tool.py --new poland --year $year --seed 7 godot/data/${tool%s}s/new-poland-$year.json
    done
    $python tools/godot/$tool.py "$1/early.save" godot/data/${tool%s}s/poland-1868.json
    $python tools/godot/$tool.py "$1/late.save" godot/data/${tool%s}s/poland-1968.json
done
$python tools/godot/window_tutorial.py

#!/bin/bash
# warm_imports.sh [FROM]: takes Godot's import cache and the *.import files from another worktree
# (the shared godot-game one by default) as copies that share its room on the disk, so that nothing
# is imported again.
set -e
here="$(cd "$(dirname "$0")/../.." && pwd)/godot"
from="${1:-/Users/peter/PycharmProjects/Railroads/.claude/worktrees/godot-game}/godot"
[ "$here" = "$from" ] && { echo "already the source"; exit 1; }
rm -rf "$here/.godot"
cp -cR "$from/.godot" "$here/.godot"
rsync -a --ignore-existing --exclude .godot --include '*/' --include '*.import' --exclude '*' "$from/" "$here/"
echo "imports taken from $from"

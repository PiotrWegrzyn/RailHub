# The rules of the game in C++

The rules of RailHub without a picture: Godot draws the world and the windows and asks this library.
C++20 and nothing else: no packages, no build system but `make`, and Godot's own C header
(`godot/gdextension_interface.h`, written out by Godot 4.8 itself).

## Building

```
make -C godot/core -j8
```

makes `godot/bin/librailcore.dylib` for Godot and `godot/bin/railcore`, which runs the rules on their own.
Neither is in git: build once in every worktree and after every merge. After the first build, and after
adding a `class_name` or a new asset, let Godot look at the project once:

```
tools/godot/warm_imports.sh                            # once, in a new worktree
godot --headless --path godot --import                 # a few seconds
```

## Running

```
godot --path godot res://game/game.tscn -- --start=poland-1968 --speed=3
godot/bin/railcore godot/data/starts/poland-1868.json --months 12 --time --ask game
```

`game/game.gd` lists the flags for pictures off screen. `railcore` with no arguments prints its own help.

## What is where

| | |
|---|---|
| `src/value.*` | a value as JSON has it, which windows and rules hand each other |
| `src/names.*` | goods, needs, kinds of building… by name; `names.gen.hpp` is written by `tools/godot/tables.py` |
| `src/tables.*` | the numbers of the rules: `table("finance", "TRACK_PRICE").real()` |
| `src/grid.*` | hexagons or squares; the only file that knows how many sides a cell has |
| `src/land.*`, `src/constructions.*`, `src/track_rules.*` | the land, everything built on it and the rules for building |
| `src/uplands.*` | how high the ground of hills and mountains stands, where rock and snow show and how each land runs softly into the next, for the map to draw; any thread may ask it |
| `src/words.*` | amounts as the player reads them: `dollars(1500)`, `share_of(0.5)` |
| `src/clock.*`, `src/game.*` | time, and the parts of the rules a game is made of (`Module`) |
| `src/regrid.*` | a whole game moved onto a bigger map, when the player buys land |
| `src/api.*` | questions and actions by name |
| `src/binding.cpp`, `src/main.cpp` | the way in from Godot and from the command line |
| `src/money/boards.*`, `src/money/goods.*` | what goods are worth, eras and what is open; `src/money/by.hpp` has an array by good, need or kind |
| `src/places/`, `src/newgame.*` | the land of any place of the world, and a new game on it |
| `src/growth/` | how the world grows: `odds.*` is how likely what comes up where, and nothing else knows it; `growth.*`, `putting.cpp`, `orders.cpp` and the rest are what is done with that; all draws come from one `Luck`, the same as numpy's |
| `src/streets/` | the streets of towns and what stands and goes along them, for the map to draw; it follows from what is built |
| `src/money/`, `src/trade/`, `src/building/`, `src/trains/` | the parts, each with an owner (the shared plan); `money/money.*` with `tools/godot/parts/money.py` is an example of one that is whole |

## Putting a rule behind a name

In the part's `enter`:

```cpp
api.question("station", [this](const Args& args) -> Value {
    const Cell cell = args.cell("cell");
    return Dict{{"cell", cell}, {"level", level(cell)}};
});
api.action("raise_station", [this](const Args& args) -> Value {
    if (const auto why = why_not_raise(args.cell("cell"))) return refused(*why);
    ...
    return done("Raised to level 3");
});
```

A question changes nothing and is cheap enough to ask every frame, or says in `API.md` that it isn't. An
action answers `ok` and, where it was refused, why in words for the player: the words of the Python game. In
Godot it is `Core.ask("station", {"cell": cell})` and `Core.act("raise_station", {"cell": cell})`. Write
every name in `API.md`.

A cell is `Vector2i(col, row)` in Godot and `[row, col]` in JSON; the core turns one into the other. A plain
list of numbers can be handed over packed: return `Ints` or `Floats`.

What a part keeps of a game it reads from the start in `load` and writes back in `save`, under keys of its
own; `tools/godot/parts/<key>.py` writes the same key from a Python game. A start and a save are one format.
When the player buys land, the game goes on from its own save with every cell in it moved; a part that keeps
points or numbers of cells moves those in `moved`.

A new game is made by `newgame.*`: `src/places/` makes the land of its place from the files the Python game has
(`world/` and `src/railroads/maps/` in the repository, read as they are), and `growth/before_play.*` grows it from
the start of history to the year play begins. Land bought comes the same way. `railcore --new` begins one:

```
godot/bin/railcore --new '{"map":"poland","seed":7,"start_year":1850}' --months 12 --ask game
```

## Squares

A new game with `"grid":"square"` is played on squares: `railcore --new '{"map":"poland","seed":7,"start_year":1850,"grid":"square"}'`,
and so is every new game begun in Godot, from the menu or by `-- --new=poland`, unless hexagons are picked there
(Cells: Hexagons, `--grid=hex`); the core itself still makes hexagons where no grid is named, as the checks against the
Python game do. `grid.*` says what differs: a square has nine
places for buildings, three rows of three (`places`, `runs_of`, `place_points`), the cells around it are the eight by its sides and
corners (`around`), and steps are counted by the distance between cells' middles, rounded (`within`, `steps_between`). Lots are
squares (`places/lot_plan.*`), and the land of a start map is made anew from the world's files, as none is baked on squares.
`streets/squares.*` fills the nine places of a town's cell by the rules of hexagons, and the same question `streets`
tells of its roads, grounds, plots and traffic, a number for each of a cell's four sides where a hexagon has six.

The railway of a map of squares lies on small squares of its own, seven to a cell's side (`Grid::finer`), while everything the rules
count, growth, reach, trade and towns, goes on counting cells:

- `Land::rails()` is the same land seen on that finer grid, and `Constructions::rails()` what is built on it: track, and the small
  square trains stop in at each station. On hexagons both are the land and the buildings themselves, so code of the railway is
  written once: the planner, the lines for drawing, the network, the blocks and the signals take those two.
- A station is kept twice: on the railway as its stop, and among the buildings as the station of the cell that small square is part
  of (`Station::stop`), which is what trade, schedules and the windows know it by. `stop_of`, `station_over` and the network's
  `stop`, `middle` and `known_as` go from one to the other; a cell has one station at most. Its platform is the stop and three small
  squares of straight track on each side (`platform_squares`), which track joins only at the ends.
- The railway takes room among the buildings by the places its small squares are part of (`footing`, `under_rails`): a square on a
  street takes none.
- The first small square of every cell lies across its western and northern edge, under the street there, and the six after it
  across its block, two to a place (`home`, `place_of`). Positions on the finer grid are in cells of the map, so lengths, speeds and
  ranges need no factor; prices by the cell are divided among its seven squares (`track_price`, `track_upkeep`).
- In the API the cells of `lay_track`, `track_quote`, `way_found`, `track_lines`, `rails_since` and the `cell` of `build_station`,
  `station_quote` and `move_station` are small squares there, and `bulldoze` takes `small`, the one pointed at, beside its `cell`.

What was chosen, and what is not done, is in the shared notes: `squares-game/open-points.md`.

## Checking against the Python game

```
uv run --project /Users/peter/PycharmProjects/Railroads --no-sync python tools/godot/play.py SAVE 12 out.jsonl
```

plays a Python save month by month, its world growing (or not, with `--no-growth`), the trains in 300 steps a month, and writes what
`tools/godot/notes/*.py` note of it. `railcore START --months 1 --ask … --months 1 …` plays the same start
the same way. `tools/godot/compare.py SAVE 12 --only tiles` plays both and says where they part: the core
answers `note_tiles` with what `tools/godot/notes/tiles.py` writes. Growth draws the same lots in both, so every
building has to come up in the same cell. `odds_apart.py` compares its chances cell by cell, `new_apart.py` new games
on any map, `lots_apart.py` land bought, `land_apart.py` the land itself and `luck_apart.py` the draws. Sums are not merged by the compiler (`-ffp-contract=off`), so equal rules give equal numbers.

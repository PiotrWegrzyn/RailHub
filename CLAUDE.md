# RailHub

A hex railroad tycoon in Python 3.14 (uv, imgui-bundle) that looks like a moving model railway,
not pixel art. Every change follows the guiding principles below; read them before starting work.

@docs/principles.md

## Working on the code

- Many sessions share this checkout: work in a worktree, commit only the files you changed, one
  short sentence per commit and no trailer.
- Bugs found and not fixed at once go to the shared list at
  `/Users/peter/PycharmProjects/Railroads/BUGS.md` (outside git, same path from a worktree). Write
  your session id under an entry before working on it; ask the session named there before taking
  over one already taken.
- Finished work goes into the local `staging` branch of the main checkout
  (`/Users/peter/PycharmProjects/Railroads`), not to GitHub: commit on your worktree branch, bring
  it up to date with local `staging` (`git merge staging` in the worktree), bump the patch version
  in `pyproject.toml` (then `uv lock`) and commit it as "Version X.Y.Z.", then merge it there
  (`git -C /Users/peter/PycharmProjects/Railroads merge <your branch>`). The `staging` skill does
  these steps. Don't push and don't wait for CI after each change: staging goes to GitHub only when
  the user asks for a push.
- While working, run only the tests your change touches, plus ruff:
  `uv run pytest --testmon` (add `-n auto` when it picks many) and
  `uv run ruff check && uv run ruff format --check`. The first `--testmon` run in a checkout runs
  everything and records which tests run which lines in `.testmondata` (gitignored, one per
  checkout, safe for several sessions at once); later runs pick only the tests whose code changed,
  in a shared checkout others' uncommitted changes too.
- testmon sees only Python run inside a test. Run these by name after changing them:
  the art in `src/railroads/ui/pixel/art/` (the sheet is drawn once per run, in other processes:
  `tests/test_pixel_world.py tests/test_close_scenery.py tests/test_mountain_track.py
  tests/test_stand_shader.py`), the map data in `world/`, the sprite sheets in
  `src/railroads/ui/pixel/*.png` and the tables in `README.md` (`tests/test_readme_tables.py`).
- Before merging a broad change into staging (shared simulation code, many files, a rename), run
  the full suite in parallel: `uv run pytest -n auto`, about a minute.
- The full suite and ruff run on GitHub on every push to staging and master
  (`.github/workflows/tests.yml`), about 8 minutes. After a push the user asked for, check it:
  `gh run list --workflow tests.yml --commit $(git rev-parse HEAD)` and
  `gh run watch <id> --exit-status`; fix a red run right away. Master is promoted only on green.

## Drawing

Before drawing, load the skill: `draw-building` for buildings, track, ground and props, `draw-train`
for engines, tenders, cars, units and railcars, in the game or in the Godot trial. They hold the
user's own words, the steps, the tools and the checks. In short, what got the user's yes at the
first showing follows. Notes and tools are in the shared notes folder
`~/Library/Application Support/Claude/side-session-notes/local_e49ea589-68b1-491a-bd9d-0b79fac488fe/`.
Every engine drawn so far is in `engines-round-2.md` there, and the track in `tory-6/README.md`.

Anything: buildings, track, ground, props.
- Find what the user said about the thing before (old sessions' transcripts, the shared notes, their
  photos) and work from that.
- Measure in metres against what stands beside it before drawing. Everything has one scale: a cell
  is 73 metres (`lit_scene.CELL_METRES`), so a metre is 0.0137 cells, for buildings, people, trains
  and track alike. Write a thing's true size into its own numbers, never a factor on top. When the
  user says the perspective or the detail is off, look first at proportions (too fat, too coarse),
  then at the light: `lit_scene.SUN`, whose shadows fall right and a little up. The projection is
  right.
- Build the pattern first as a lit model in metres (`art/lit_scene.py`), with a train or a house
  beside it, then make the game's drawing match it.
- It is a filmed model layout: matte and weathered, set into the ground with no halo, textures at
  their true size, one model at every zoom, drawn once at the finest and shrunk.
- Detail from afar: at 4 to 6 pixels an art pixel it still reads, and nothing shimmers when the map
  moves. Soften edges by how much of a pixel they cover, put straight edges on whole pixels, and
  merge small repeated details far out.
- Iterate off screen in seconds with the game's own shaders (`buffer-stops/tools/cases.py`). Use the
  web build in headless Chrome only for final shots and timings. In the browser, laying out polygons
  in Python is dear and drawing a chunk on the graphics card cheap: prefer a few strips and let the
  shader draw the detail. Measure before and after.
- Show the same places before and after, from afar and close, in the game with trains and stations
  on real grass. Look at every picture at full size first and say what is still weak. Ask one neutral
  question, never "Looks good". Tests, commit and merge come only after the user's yes.
- Other sessions often touch the same files: tell them what you change, keep their hooks, merge
  staging often, and leave notes and tools in the shared folder.

Trains: engines, tenders, cars, units, railcars (the details are in `draw-train`).
- A real machine in its real era, after several photos, the user's own first. One or two engines a
  round, each a class built of its own parts. None may look like another engine of the roster.
- Shape and length first, then livery and lettering, then details. One scale, the houses' metre:
  a model cell is 14.4 metres (`train_scale.MODEL_METRES`), so a metre is 0.0694 of it up, across
  and along. Engines, units and railcars are at their true length; only coaches, and the longest
  engines a little, are shortened along. Wheels and gear are never wider than the body. Solve the
  photo's camera from parts of known size (`ahead-engines/tools/like_photo.py`) and show the model
  beside it.
- Before showing, run `painter_check.py`, `far_same.py`, `defined_twice.py` and `ingame.py` from
  `ahead-engines/tools/`. `ENGINE_LENGTHS` in `sim/trains.py` = (2 x half + 0.04 + 2 x tender half)
  x `train_scale.SCALE`; a new engine goes into `ENGINES` and `sim/trains.py` in one change and into
  `engines-round-2.md`.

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
- Every push to staging bumps the patch version in `pyproject.toml` (then `uv lock`).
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
- Before pushing a broad change to staging (shared simulation code, many files, a rename), run
  the full suite in parallel: `uv run pytest -n auto`, about a minute.
- The full suite and ruff run on GitHub on every push to staging and master
  (`.github/workflows/tests.yml`). After pushing, check it:
  `gh run list --workflow tests.yml --commit $(git rev-parse HEAD)` and
  `gh run watch <id> --exit-status`; fix a red run right away. Master is promoted only on green.

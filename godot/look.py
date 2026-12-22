"""Builds a train and shoots it in the trial's scene beside the old game's drawing of it, from every side.

Run from the repository's root: uv run python godot/look.py coppernob
    [--show eng_coppernob,tnd_coppernob,car_coal_2] [--size 12,60] [--turns 15,105,195,285] [--new] [--out DIR]

`coppernob` is a script in `godot/blender/trains/`, which saves its models. `--show` says which to stand on the
line, front first: the engine and its tender if left out. The new ones stand on the left of the sheet and the old
game's, `game_eng_coppernob` and so on, on the right, from the same camera, the picture `--size` metres tall. Every
shot is saved by itself too. `--new` leaves the old ones out.
"""

import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
WAIT = 170


def blender(script: Path, *rest: object) -> None:
    """Runs a script in Blender and passes on what it says of itself."""
    command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", script]
    done = subprocess.run(
        [*map(str, command), "--", *map(str, rest)],
        capture_output=True,
        text=True,
        timeout=WAIT,
        check=False,
    )
    print("\n".join(line for line in done.stdout.splitlines() if line.startswith("KIT")))
    if done.returncode:
        sys.exit(done.stderr or done.stdout)


def old_models(names: list[str]) -> None:
    """The old game's drawings of some models, made once for each checkout."""
    missing = [name for name in names if not (MODELS / f"game_{name}.glb").exists()]
    if not missing:
        return
    asked = set()
    for name in missing:
        kind, rest = name.split("_", 1)
        if kind == "car":
            good, generation = rest.removesuffix("_empty").rsplit("_", 1)
            asked.add(f"{good}/{generation}" + ("/empty" if rest.endswith("_empty") else ""))
        else:
            asked.add(rest)
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, HERE / "blender" / "game_faces.py", folder, *sorted(asked)]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, timeout=WAIT)
        blender(HERE / "blender" / "from_game.py", folder, MODELS)


def godot(*rest: str) -> None:
    done = subprocess.run(
        ["godot", "--path", str(HERE), *rest],
        capture_output=True,
        text=True,
        timeout=WAIT,
        check=False,
    )
    wrong = [line for line in (done.stdout + done.stderr).splitlines() if "SCRIPT ERROR" in line]
    if wrong:
        sys.exit("\n".join(wrong))


def shoot(names: list[str], size: str, turn: str, out: Path) -> Path:
    godot(
        *("--resolution", "1920x1080", "--position", "4000,4000", "--"),
        *("--squares", "--iso", "--layout=layout_1850.json", "--shot=train", "--off=window,tilt"),
        *(f"--train={','.join(names)}", f"--size={size}", f"--yaw={turn}", f"--out={out}"),
    )
    return out


def main() -> None:
    asked = argparse.ArgumentParser(description=__doc__)
    asked.add_argument("train")
    asked.add_argument("--show", default="")
    asked.add_argument("--size", default="12")
    asked.add_argument("--turns", default="15,105,195,285")
    asked.add_argument("--new", action="store_true")
    asked.add_argument("--out", default=str(HERE / "shots"))
    said = asked.parse_args()

    script = HERE / "blender" / "trains" / f"{said.train}.py"
    if script.exists():
        blender(script, MODELS)
    names = said.show.split(",") if said.show else [f"eng_{said.train}", f"tnd_{said.train}"]
    if not said.new:
        old_models(names)
    new = [name for name in names if (MODELS / f"{name}.glb").exists()]
    old = [f"game_{name}" for name in names if (MODELS / f"game_{name}.glb").exists()]
    godot("--headless", "--import")

    out = Path(said.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    trains = {"new": new} | ({} if said.new else {"old": old})
    views = [(size, turn) for size in said.size.split(",") for turn in said.turns.split(",")]
    with ThreadPoolExecutor(4) as pool:
        shots = {
            (kind, *view): pool.submit(
                shoot, names, *view, out / f"{said.train}-{kind}-{view[0]}m-{view[1]}.png"
            )
            for view in views
            for kind, names in trains.items()
        }
        pictures = {
            key: Image.open(shot.result()).resize((960, 540)) for key, shot in shots.items()
        }

    sheet = Image.new("RGB", (960 * len(trains), 540 * len(views)))
    pen = ImageDraw.Draw(sheet)
    for column, kind in enumerate(trains):
        for row, view in enumerate(views):
            sheet.paste(pictures[kind, *view], (960 * column, 540 * row))
            words = f"{kind}  {view[0]} m tall, turned {view[1]}"
            pen.text((960 * column + 14, 540 * row + 10), words, "white", font_size=22)
    sheet.save(out / f"{said.train}.png")
    print(out / f"{said.train}.png")


if __name__ == "__main__":
    main()

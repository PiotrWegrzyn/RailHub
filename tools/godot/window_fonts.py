"""Writes the letters of the Godot game, godot/game/windows/fonts/: the Python game's two cuts of Bitter, and behind
them the fonts imgui has for what Bitter lacks, DroidSans and the Font Awesome icons.

A size has to mean the same in both games. imgui counts it from the top of a font's tallest letters to the foot of its
lowest, Godot by the font's em, which in Bitter is a sixth less. So the em of each font written here is what imgui counts,
and the sizes the Python game writes at can be taken over as they are.

    uv run --with fonttools python tools/godot/window_fonts.py"""

from importlib.util import find_spec
from pathlib import Path
from shutil import copyfile

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
OURS = ROOT / "src" / "railroads" / "ui" / "fonts"
BEHIND = Path(find_spec("imgui_bundle").origin).parent / "assets" / "fonts"
OUT = ROOT / "godot" / "game" / "windows" / "fonts"
FONTS = (
    OURS / "Bitter-Regular.ttf",
    OURS / "Bitter-Bold.ttf",
    BEHIND / "DroidSans.ttf",
    BEHIND / "fontawesome-webfont.ttf",
)


def main() -> None:
    for path in FONTS:
        font = TTFont(path, recalcTimestamp=False)
        was, tall = font["head"].unitsPerEm, font["hhea"].ascent - font["hhea"].descent
        if was == tall:
            copyfile(path, OUT / path.name)
        else:
            font["head"].unitsPerEm = tall
            font.save(OUT / path.name)
        print(f"{path.name}: em {was} -> {tall}")


if __name__ == "__main__":
    main()

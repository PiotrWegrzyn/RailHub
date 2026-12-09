"""Build the game's letters (src/railroads/ui/fonts/Bitter-Regular.ttf and Bitter-Bold.ttf,
railroads.ui.theme) from Bitter's variable font, SIL Open Font License 1.1, as Google Fonts gives
it: https://github.com/google/fonts/raw/main/ofl/bitter/Bitter%5Bwght%5D.ttf

Each cut is the weight's instance (400 and 700) cut down to the scripts place names and the
game's own text use, and every digit points at its tabular form, as imgui applies no OpenType
features, so numbers in columns line up and a changing amount keeps its width.

Run with: uvx --from fonttools python tools/build_fonts.py "Bitter[wght].ttf"
"""

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTS_DIR = Path(__file__).resolve().parents[1] / "src" / "railroads" / "ui" / "fonts"
CUTS = {"Regular": 400, "Bold": 700}
# Latin with its extensions (Vietnamese among them), Greek, Cyrillic, punctuation, currency,
# letterlike symbols, number forms, arrows, maths and geometric shapes: those the font has.
RANGES = (
    (0x20, 0x7E),
    (0xA0, 0x52F),
    (0x1E00, 0x1EFF),
    (0x2000, 0x22FF),
    (0x25A0, 0x25FF),
)
DIGITS = range(0x30, 0x3A)


def tabular_digits(font: TTFont) -> None:
    """Points the digits at the glyphs the font's tnum feature puts in their place."""
    table = font["GSUB"].table
    forms: dict[str, str] = {}
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag != "tnum":
            continue
        for index in record.Feature.LookupListIndex:
            lookup = table.LookupList.Lookup[index]
            for sub in lookup.SubTable:
                single = sub.ExtSubTable if lookup.LookupType == 7 else sub
                forms.update(getattr(single, "mapping", {}))
    for cmap in font["cmap"].tables:
        for code in DIGITS:
            if cmap.cmap.get(code) in forms:
                cmap.cmap[code] = forms[cmap.cmap[code]]


def build(source: Path) -> None:
    unicodes = [code for low, high in RANGES for code in range(low, high + 1)]
    for cut, weight in CUTS.items():
        font = TTFont(source)
        instancer.instantiateVariableFont(font, {"wght": weight}, inplace=True)
        tabular_digits(font)
        options = subset.Options()
        options.layout_features = ["kern"]
        options.name_IDs = ["*"]
        options.hinting = True
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=unicodes)
        subsetter.subset(font)
        target = FONTS_DIR / f"Bitter-{cut}.ttf"
        font.save(target)
        print(f"{target.name}: {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    build(Path(sys.argv[1]))

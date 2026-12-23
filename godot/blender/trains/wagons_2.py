"""The goods wagons of the 1850s, one for each good, loaded or empty.

Each is painted in its good's colour, faded by soot and dust, and numbered as in the old game (`wagon_paint.py`), on the
frame and the body that `wagon_kit` builds, and carries what `wagon_loads` puts on it.

Run with names after the folder to build only those: `-- OUT coal wheat/empty`.
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loads_cloth import CLOTH
from loads_food import FOOD
from loads_land import LAND
from loads_live import LIVE
from loads_made import MADE
from train_kit import REST, Paint, Train
from wagon_kit import (
    CHALK,
    FLOOR,
    TAR,
    Fence,
    cage,
    chassis,
    deepen,
    flat_deck,
    flatten,
    number,
    open_body,
    pen,
    stakes,
)
from wagon_loads import LOADS as WORKS

LOADS = {**WORKS, **LAND, **FOOD, **CLOTH, **MADE}

WAGONS: dict[str, tuple[tuple[int, int, int], int]] = {
    "wheat": ((172, 137, 80), 337),
    "apples": ((153, 81, 67), 530),
    "bananas": ((170, 152, 80), 129),
    "dates": ((128, 97, 71), 971),
    "oranges": ((179, 119, 67), 206),
    "sugar": ((123, 132, 88), 340),
    "honey": ((182, 140, 71), 862),
    "fish": ((100, 120, 135), 541),
    "cans": ((172, 112, 71), 932),
    "bread": ((164, 123, 83), 611),
    "logs": ((118, 96, 74), 778),
    "planks": ((129, 105, 80), 951),
    "wood_chips": ((144, 119, 86), 503),
    "coal": ((100, 96, 95), 337),
    "gold": ((83, 79, 80), 194),
    "diamonds": ((90, 94, 108), 701),
    "silver": ((96, 96, 100), 294),
    "salt": ((150, 154, 159), 302),
    "wool": ((169, 158, 135), 788),
    "cotton": ((172, 166, 152), 406),
    "grapes": ((112, 84, 114), 170),
    "coffee": ((115, 87, 67), 844),
    "wax": ((176, 161, 114), 146),
    "incense": ((135, 108, 140), 688),
    "furs": ((123, 97, 76), 989),
    "silk": ((178, 163, 135), 606),
    "cocoa": ((135, 93, 67), 654),
    "furniture": ((141, 103, 71), 463),
    "clothes": ((164, 109, 129), 851),
    "barrels": ((149, 114, 79), 129),
    "wine": ((124, 67, 76), 823),
    "goods": ((83, 100, 138), 325),
    "clay": ((153, 105, 79), 807),
    "limestone": ((158, 152, 136), 993),
    "sand": ((170, 154, 111), 472),
    "potatoes": ((144, 120, 86), 770),
    "rice": ((170, 157, 124), 294),
    "soybeans": ((150, 144, 97), 934),
    "maize": ((182, 149, 73), 962),
    "soy_sauce": ((108, 78, 64), 260),
    "tofu": ((169, 170, 164), 811),
    "miso": ((152, 119, 83), 812),
    "tea": ((105, 123, 85), 922),
    "dried_fish": ((150, 131, 98), 823),
    "cattle": ((138, 106, 79), 844),
    "pigs": ((134, 102, 88), 716),
    "chickens": ((169, 147, 109), 400),
    "eggs": ((173, 155, 121), 709),
    "sheep": ((109, 131, 124), 382),
    "flax": ((115, 120, 147), 477),
    "hops": ((120, 135, 85), 724),
    "bricks": ((149, 88, 71), 441),
    "glass": ((115, 144, 152), 325),
    "beer": ((179, 129, 67), 550),
    "vodka": ((149, 163, 173), 799),
    "sake": ((172, 155, 127), 900),
    "leather": ((134, 97, 70), 821),
    "shoes": ((115, 85, 67), 935),
    "paper": ((172, 163, 140), 595),
    "newspapers": ((135, 132, 124), 658),
    "refined_sugar": ((134, 143, 168), 569),
    "porcelain": ((115, 132, 168), 821),
    "meat": ((161, 88, 77), 633),
    "milk": ((173, 178, 178), 895),
    "dairy": ((188, 163, 98), 430),
    "pots": ((156, 105, 80), 716),
    "stove_tiles": ((100, 123, 144), 983),
    "castings": ((96, 94, 95), 400),
    "sausages": ((147, 85, 70), 934),
    "luxuries": ((115, 78, 118), 430),
    "juice": ((187, 128, 68), 162),
    "cola": ((158, 62, 60), 237),
    "iron": ((144, 91, 73), 371),
    "oil": ((88, 84, 88), 567),
    "steel": ((115, 122, 132), 299),
    "fuel": ((172, 147, 71), 727),
    "gas": ((105, 134, 161), 361),
    "guns": ((111, 114, 79), 331),
}
"""The paint of each good's wagon, after years on the line, and its number."""

MINERALS = {"coal", "iron", "limestone", "clay", "sand", "wood_chips"}
STAKED = {"logs": 2.05, "planks": 1.72, "steel": 1.72, "sugar": 2.05}
"""What travels on a deck between stakes, and how high those reach."""
CAGED = {
    "gold": (Paint((206, 144, 36), "gloss"), "BULLION"),
    "silver": (Paint((180, 188, 200), "metal"), "BULLION"),
    "diamonds": (Paint((136, 186, 214), "metal"), "JEWELS"),
}
"""What travels behind bars, the metal of their posts and rails, and what is written over the gate."""
PENS = {
    "cattle": Fence(1.0, (0.1, 0.47, 0.86)),
    "pigs": Fence(0.72, (0.05, 0.3, 0.58)),
    "sheep": Fence(1.42, (0.02, 0.62, 1.29), 0.72),
    "chickens": Fence(1.3, (0.02, 0.53, 1.17), 0.62),
}


def wagon(good: str, full: bool) -> Train:
    """A good's wagon."""
    t = Train()
    rgb, told = WAGONS[good]
    paint = Paint(rgb)
    ink = CHALK if sum(rgb) < 430 else TAR
    seed = list(WAGONS).index(good) + 1.0
    rng = random.Random(good)
    chassis(t, paint, seed, good not in STAKED | CAGED | PENS)
    if good in STAKED:
        bed = flat_deck(t, paint, full, seed)
        stakes(t, STAKED[good], paint, seed)
        bed = bed.up(DECK_ON_BOLSTERS - bed.z)
        number(t, str(told), -1.72, 1.159, 0.13, ink)
    elif good in CAGED:
        bed = cage(t, paint, *CAGED[good], full, seed)
        number(t, str(told), -1.72, 1.159, 0.13, ink)
    elif good in PENS:
        bed = pen(t, paint, PENS[good], full, seed)
        number(t, str(told), -1.16, 1.159, 0.13, ink)
    else:
        mineral = good in MINERALS
        bed = open_body(t, paint, mineral, full, seed)
        tall = 0.26 if mineral else 0.225
        number(t, str(told), -2.235, FLOOR + 0.088 + tall / 2, tall, ink, 0.56)
    faces = deepen(t, 1.35, 0.88)
    if full and good in PENS:
        above = PENS[good].above
        LIVE[good](t, bed, rng, *([above] if above else []))
    elif full:
        LOADS[good](t, bed, rng)
    deepen(t, since=faces)
    t.grime(0.3, 1.0)
    return t


DECK_ON_BOLSTERS = 1.29
"""How high the bolsters across a deck hold what lies on them."""

if __name__ == "__main__":
    for name in REST[1:] or [*WAGONS]:
        good, _, how = name.partition("/")
        t = wagon(good, how != "empty")
        if how != "quick":
            flatten(t)
            t.drop_hidden(20.0)
        t.save(f"car_{good}_2" + ("_empty" if how == "empty" else ""))

"""The goods wagons from the first railways to today, one for each good and generation: `car_<good>_1` of 1804 to `car_<good>_7` of
our days, with `_empty` where a load shows.

Each is a real kind of wagon of its years. Ore, timber, cattle, casks and cars ride in sight, as they do on a real line; all
else goes behind doors or under lids, and the wagon tells it by its colour, a name painted on its side and a picture.

Of the first ones only those that hide their load are here: what rode in sight then (`SIGHT`) is in `wagons_2.py`.

Run with names after the folder: `-- OUT coal_4 clothes_7 logs_5/empty`; `coal_4/quick` leaves the hidden faces in.
"""

import random
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import car_bodies as body
import car_decks as decks
from car_bodies import Look
from car_loads import LOADS, cars_on, heap, herd, tank
from car_parts import ERAS, Era, frame
from train_kit import REST, Paint, Train
from wagon_kit import deepen, flatten

CREAM, WHITE, BLACK = (238, 226, 196), (240, 240, 234), (40, 38, 40)

GOODS: dict[str, tuple[str, tuple[int, int, int], tuple[int, int, int], tuple[int, int, int] | None]] = {
    "wheat": ("WHEAT", (186, 144, 74), (78, 48, 22), None),
    "apples": ("APPLES", (150, 52, 44), CREAM, None),
    "bananas": ("BANANAS", (204, 170, 62), (52, 74, 34), None),
    "dates": ("DATES", (112, 72, 46), (236, 206, 140), None),
    "oranges": ("ORANGES", (206, 110, 40), CREAM, None),
    "honey": ("HONEY", (206, 146, 52), (84, 50, 24), None),
    "fish": ("FISH", (80, 116, 146), (40, 86, 130), WHITE),
    "cans": ("CANS", (178, 98, 52), (152, 58, 34), (218, 222, 222)),
    "bread": ("BREAD", (170, 112, 62), (124, 68, 34), CREAM),
    "wood_chips": ("CHIPS", (140, 106, 68), (62, 42, 24), None),
    "coal": ("COAL", (70, 68, 72), WHITE, None),
    "iron": ("IRON", (142, 70, 52), WHITE, None),
    "copper": ("COPPER", (166, 96, 62), CREAM, None),
    "gold": ("GOLD", (62, 60, 66), (226, 176, 72), None),
    "diamonds": ("GEMS", (62, 74, 98), (176, 214, 234), None),
    "silver": ("SILVER", (72, 76, 86), (212, 216, 224), None),
    "oil": ("OIL", (62, 60, 66), WHITE, (176, 48, 40)),
    "salt": ("SALT", (128, 142, 160), WHITE, None),
    "wool": ("WOOL", (176, 164, 134), (72, 54, 36), None),
    "cotton": ("COTTON", (150, 158, 160), WHITE, (62, 82, 104)),
    "grapes": ("GRAPES", (92, 58, 106), (226, 200, 230), None),
    "coffee": ("COFFEE", (100, 64, 44), (92, 56, 34), CREAM),
    "rubber": ("RUBBER", (76, 74, 72), (226, 196, 120), None),
    "wax": ("WAX", (190, 168, 98), (246, 232, 180), (120, 88, 38)),
    "fertiliser": ("GUANO", (150, 146, 96), (250, 240, 196), None),
    "incense": ("INCENSE", (124, 90, 142), (86, 48, 106), (226, 190, 112)),
    "furs": ("FURS", (112, 80, 56), (232, 208, 172), (70, 46, 34)),
    "silk": ("SILK", (196, 176, 138), (250, 238, 214), (150, 46, 60)),
    "cocoa": ("COCOA", (128, 74, 44), (252, 236, 208), (198, 98, 36)),
    "tools": ("TOOLS", (86, 102, 128), (236, 190, 84), None),
    "fuel": ("FUEL", (196, 164, 58), (124, 28, 26), None),
    "gas": ("GAS", (88, 132, 176), WHITE, None),
    "chemicals": ("ACID", (106, 138, 78), (40, 38, 36), (232, 200, 64)),
    "furniture": ("REMOVALS", (132, 84, 46), (244, 206, 120), None),
    "clothes": ("CLOTHES", (172, 92, 126), (134, 48, 92), (246, 228, 226)),
    "wine": ("WINE", (112, 36, 54), (250, 226, 170), None),
    "electronics": ("RADIO", (52, 78, 104), (130, 220, 236), None),
    "goods": ("GOODS", (54, 82, 142), WHITE, (36, 54, 102)),
    "clay": ("CLAY", (154, 90, 58), CREAM, None),
    "limestone": ("LIME", (160, 156, 138), (62, 60, 56), None),
    "sand": ("SAND", (180, 158, 100), (98, 74, 34), None),
    "potatoes": ("SPUDS", (146, 112, 68), CREAM, None),
    "rice": ("RICE", (186, 170, 126), (140, 44, 34), None),
    "soybeans": ("SOYA", (150, 146, 82), (62, 74, 30), None),
    "maize": ("MAIZE", (210, 164, 52), (92, 66, 20), None),
    "soy_sauce": ("SOY", (92, 56, 42), (240, 206, 130), None),
    "tofu": ("TOFU", (168, 178, 176), (54, 88, 122), WHITE),
    "miso": ("MISO", (156, 110, 64), (250, 232, 190), None),
    "tea": ("TEA", (82, 116, 64), (242, 204, 112), (38, 70, 40)),
    "dried_fish": ("DRY FISH", (150, 124, 82), (70, 44, 22), None),
    "eggs": ("EGGS", (180, 154, 108), (92, 60, 28), None),
    "flax": ("FLAX", (94, 108, 158), WHITE, None),
    "hops": ("HOPS", (100, 130, 60), (246, 240, 190), None),
    "cement": ("CEMENT", (138, 138, 134), WHITE, None),
    "glass": ("GLASS", (96, 144, 162), WHITE, None),
    "beer": ("BEER", (196, 128, 44), (96, 44, 22), None),
    "vodka": ("VODKA", (140, 168, 192), (190, 40, 44), WHITE),
    "sake": ("SAKE", (188, 164, 124), (148, 26, 30), None),
    "leather": ("HIDES", (130, 80, 46), CREAM, None),
    "shoes": ("SHOES", (102, 64, 44), (88, 52, 34), (226, 186, 132)),
    "plastics": ("PLASTIC", (192, 78, 90), WHITE, None),
    "appliances": ("HOME", (178, 186, 194), (60, 90, 140), None),
    "paper": ("PAPER", (182, 172, 142), WHITE, (62, 72, 90)),
    "newspapers": ("NEWS", (130, 130, 124), BLACK, WHITE),
    "refined_sugar": ("SUGAR", (118, 138, 188), (46, 74, 150), WHITE),
    "porcelain": ("CHINA", (94, 124, 186), (40, 72, 160), WHITE),
    "meat": ("MEAT", (166, 62, 54), (170, 40, 36), WHITE),
    "milk": ("MILK", (182, 196, 202), (44, 86, 150), WHITE),
    "dairy": ("CHEESE", (206, 168, 78), (170, 106, 24), CREAM),
    "pots": ("POTS", (160, 88, 58), CREAM, None),
    "stove_tiles": ("TILES", (76, 114, 152), WHITE, None),
    "sausages": ("SALAMI", (148, 60, 46), (146, 56, 40), CREAM),
    "juice": ("JUICE", (212, 124, 42), (255, 244, 214), None),
    "cola": ("COLA", (166, 32, 36), WHITE, None),
    "luxuries": ("LUXURY", (98, 50, 112), (246, 206, 110), (52, 32, 64)),
    "sugar": ("CANE", (104, 122, 62), CREAM, None),
    "logs": ("LOGS", (104, 76, 52), CREAM, None),
    "planks": ("PLANKS", (122, 90, 60), CREAM, None),
    "steel": ("STEEL", (84, 98, 118), WHITE, None),
    "barrels": ("BARRELS", (142, 100, 58), CREAM, None),
    "guns": ("GUNS", (90, 98, 60), (240, 226, 180), None),
    "machinery": ("MACHINES", (70, 94, 84), CREAM, None),
    "bricks": ("BRICKS", (142, 66, 48), CREAM, None),
    "castings": ("CASTINGS", (70, 72, 78), (222, 222, 226), None),
    "cattle": ("CATTLE", (128, 88, 56), CREAM, None),
    "pigs": ("PIGS", (122, 80, 66), CREAM, None),
    "chickens": ("POULTRY", (172, 144, 94), (92, 62, 30), None),
    "sheep": ("SHEEP", (84, 116, 112), CREAM, None),
    "cars": ("MOTOR CARS", (134, 52, 40), WHITE, None),
    "tanks": ("ARMOUR", (84, 90, 66), CREAM, None),
    "planes": ("AIRCRAFT", (74, 90, 112), WHITE, None),
}  # fmt: skip
"""Each good's name as it is painted, the colour of its wagons, that of the letters and that of the board they stand on, if any."""
NUMBERS = {name: 100 + (k * 379 + 211) % 890 for k, name in enumerate(GOODS)}

MINERALS = {"coal", "iron", "copper", "limestone", "clay", "sand", "wood_chips"}
COLD = {"meat", "sausages", "dairy", "tofu", "fish"}
FRUIT = {"apples", "oranges", "dates", "grapes", "bananas", "eggs", "potatoes"}
LIDDED = {"salt", "cement", "fertiliser"}
GRAIN = {"wheat", "rice", "soybeans", "maize"}
STRONG = {"gold", "silver", "diamonds"}
TANKS: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "oil": ((52, 50, 54), (176, 48, 40), WHITE),
    "fuel": ((196, 194, 186), (214, 164, 36), (70, 44, 24)),
    "gas": ((218, 222, 224), (44, 98, 166), WHITE),
    "chemicals": ((116, 140, 76), (232, 200, 64), (40, 38, 36)),
    "milk": ((226, 230, 230), (48, 100, 172), WHITE),
    "juice": ((226, 150, 60), (212, 84, 28), WHITE),
    "beer": ((206, 142, 58), (120, 52, 26), (255, 226, 160)),
    "wine": ((130, 44, 60), (78, 20, 36), (244, 214, 160)),
    "soy_sauce": ((116, 70, 50), (176, 44, 38), (250, 226, 170)),
}  # fmt: skip
"""The shells of tanks, the band round their middle and the letters on it."""
FIRST_TANK = {"milk": 4, "juice": 5, "beer": 5, "wine": 6, "soy_sauce": 6, "chemicals": 5, "gas": 5}
"""The first generation that carries a liquid in a tank, for those that went in casks, vats, jars or churns before."""
SLIDING = {"paper", "newspapers", "refined_sugar", "cans", "glass"}
TRAILERS = {"bread", "cola"}
SHEETED = {"wool", "cotton", "hops", "flax", "leather", "rubber"}
STAKED = {"logs": 2.75, "planks": 2.3, "steel": 2.2, "sugar": 2.7}
"""What lies on a flat between stakes, and how high those stand on the first of them; `HIGHER` adds to it later on."""
HIGHER = {1: -0.4, 2: -0.1, 3: 0.0, 4: 0.1, 5: 0.25, 6: 0.45, 7: 0.55}
LOW = {"bricks", "castings", "barrels", "machinery"}
STOCK = {"cattle": 1, "pigs": 2, "sheep": 2, "chickens": 2}
"""Animals, and on how many decks they travel."""
SIGHT = {
    "coal", "iron", "limestone", "clay", "sand", "wood_chips", "logs", "planks", "steel", "sugar", "bricks", "barrels", "castings", "guns",
    "beer", "wine", "oil", "milk", "cattle", "pigs", "sheep", "chickens",
}  # fmt: skip
"""What rode in sight in the 1850s, and has its wagons in `wagons_2.py`."""
LATER = {"copper": 4, "rubber": 4, "cars": 4, "electronics": 5, "plastics": 5, "appliances": 5, "tanks": 5, "planes": 5, "tools": 3, "fertiliser": 3, "cement": 3, "chemicals": 3, "machinery": 3}  # fmt: skip
"""Goods nobody made at first, and the generation of wagons they come with."""
CABS = {"wheat", "coffee", "goods", "paper", "beer", "cocoa", "vodka", "tools"}
"""Goods whose vans of the 1900s have a brakeman's cab."""


def every() -> list[str]:
    """The wagons there are to draw."""
    return [
        f"{good}_{n}"
        for n in range(1, 8)
        for good in GOODS
        if n >= LATER.get(good, 1) and (n != 2 or good not in SIGHT)
    ]


def look_of(good: str, grain: str = "") -> Look:
    name, paint, ink, board = GOODS[good]
    stood_on = Paint(board) if board else None
    return Look(good, name, Paint(paint), Paint(ink), stood_on, NUMBERS[good], grain)


def kind_of(good: str, n: int) -> str:
    """The kind of wagon a good rides in. Those of one kind and generation differ only in their paint, their letters, their
    picture and their load."""
    if good in MINERALS:
        return "open" if n > 1 else "chaldron"
    if n == 1 and good in SHEETED | GRAIN:
        return "sheeted"
    if n == 1 and good == "oil":
        return "low_casks"
    if good in STAKED:
        return "coils" if good == "steel" and n > 5 else f"stakes_{good}"
    if good in LOW:
        return "low_casks" if good == "barrels" else "low"
    if good in STOCK:
        return f"stock_{STOCK[good]}"
    if good == "cars":
        return "car_decks"
    if good in ("tanks", "planes", "guns"):
        return "heavy"
    if good in TANKS and n >= FIRST_TANK.get(good, 3):
        return "tank"
    if good in STRONG:
        return "strong"
    if good == "beer" and n == 4:
        return "cold_cab"
    if good in ("beer", "wine"):
        return "casks"
    if good in ("soy_sauce", "miso") and n < 6:
        return "vats"
    if good == "chemicals":
        return "jars"
    if good == "gas":
        return "cylinders"
    if good == "furniture" and n < 5:
        return "removals"
    if good in COLD or n >= 5 and good in FRUIT:
        return "cold"
    if good in FRUIT or good == "milk":
        return "airy"
    if good in GRAIN | LIDDED and n >= 5:
        return "hopper"
    if good in LIDDED:
        return "lidded"
    if good in SHEETED and n < 5:
        return "sheeted"
    if good in TRAILERS and n > 5:
        return "trailers"
    if n == 7 and good in SLIDING:
        return "sliding"
    if n == 7 or n == 6 and good not in SLIDING:
        return "containers"
    if n >= 5:
        return "steel"
    return "wooden_cab" if n == 4 and good in CABS else "wooden"


def wagon(good: str, n: int, full: bool = True) -> Train:
    return parts(good, n, full)[0]


def parts(good: str, n: int, full: bool = True) -> tuple[Train, int]:
    """A good's wagon, and which of its faces is the first of what lies on it."""
    kind = kind_of(good, n)
    t, e, look = Train(), ERAS[n], look_of(good, f"{kind}{n}")
    rng = random.Random(f"{good}{n}")
    rng.random()
    load: Callable[[], None] | None = None
    under = look.paint
    if kind == "tank" and n == 3:
        under = Paint((112, 78, 56))
    decked = good in {*STAKED, *LOW, *STOCK} or kind in ("car_decks", "heavy")
    belly = 0.0 if not e.bogies or kind in ("open", "tank") else 0.14 if decked else 0.16
    age = max(n, 3)
    frame(t, e, under, look.dice().random() * 9, belly=belly)
    if kind == "open":
        high = {2: 1.95, 3: 2.12, 4: 2.3, 5: 2.62, 6: 3.0, 7: 3.12}[n]
        if n < 5:
            bed = body.open_wagon(t, e, look, high, full)
        else:
            bed = body.steel_open(t, e, look, high, full, {5: 0.0, 6: 0.95, 7: 1.25}[n])
        load = lambda: heap(t, good, bed, n, rng)
    elif kind == "chaldron":
        bed = body.chaldron(t, e, look)
        load = lambda: heap(t, good, bed, age, rng)
    elif good in STAKED:
        if kind == "coils":
            bed = decks.coil_flat(t, e, look)
        else:
            bed = decks.staked_flat(t, e, look, STAKED[good] + HIGHER[n], True, n > 5 and good in ("logs", "planks"))  # fmt: skip
        load = lambda: LOADS[good](t, bed, age, rng)
    elif kind in ("low", "low_casks"):
        bed = decks.low_sided(t, e, look, full, 0.62 if kind == "low_casks" else 0.42)
        if good == "bricks" and n > 4:
            bed = decks.Bed(bed.half, bed.wide, bed.floor, bed.floor)
        load = lambda: LOADS["barrels" if kind == "low_casks" else good](t, bed, age, rng)
    elif good in STOCK:
        bed, above = decks.stock_van(t, e, look, STOCK[good])
        load = lambda: herd(t, good, bed, above, rng)
    elif kind == "car_decks":
        bed, levels = decks.car_flat(t, e, look)
        load = lambda: cars_on(t, bed, n, levels)
    elif kind == "heavy":
        bed = decks.tank_flat(t, e, look)
        if good == "tanks":
            load = lambda: tank(t, 0.2, bed.z + 0.01, 1944 if n == 5 else 1965)
        else:
            load = lambda: LOADS[good](t, bed, age, rng)
    else:
        closed(t, good, n, look, kind)
    body_ends = deepen(t, 1.3, 0.92)
    if load and full:
        load()
        deepen(t, 1.35, since=body_ends)
    t.grime(0.3, 1.1)
    return t, body_ends


def closed(t: Train, good: str, n: int, look: Look, kind: str) -> None:
    """The body of a good that rides out of sight."""
    e = ERAS[n]
    if kind == "tank":
        shell, band, ink = (Paint(c) for c in TANKS[good])
        body.tank(t, e, look, shell, band, ink)
    elif kind == "cold_cab":
        body.cold_van(t, e, look)
        body.brake_cab(t, e, look, Paint((206, 206, 200), "matte"))
    elif kind == "cold":
        body.cold_van(t, e, look, good in FRUIT)
    elif kind == "lidded":
        body.lidded(t, e, look, {1: 1.7, 2: 1.84, 3: 2.0, 4: 2.2}[n])
    elif kind == "sheeted":
        decks.sheeted(t, e, look, {1: 1.6, 2: 1.76, 3: 1.9, 4: 2.05}[n])
    elif kind == "containers":
        body.container_flat(t, e, look, n == 6)
    elif kind in ("wooden", "wooden_cab"):
        body.wooden_van(t, e, look, kind == "wooden_cab")
    else:
        BODIES[kind](t, e, look)


BODIES: dict[str, Callable[[Train, Era, Look], None]] = {
    "strong": body.strong_van,
    "casks": decks.great_casks,
    "vats": decks.vats,
    "jars": decks.jars,
    "cylinders": decks.cylinders,
    "removals": decks.removal_van,
    "airy": body.airy_van,
    "hopper": body.covered_hopper,
    "trailers": decks.trailers,
    "sliding": body.sliding_van,
    "steel": body.steel_van,
}


if __name__ == "__main__":
    for told in REST[1:] or every():
        name, _, how = told.partition("/")
        good, _, n = name.rpartition("_")
        t = wagon(good, int(n), how != "empty")
        if how != "quick":
            flatten(t)
            t.drop_hidden(20.0)
        t.save(f"car_{good}_{n}" + ("_empty" if how == "empty" else ""))

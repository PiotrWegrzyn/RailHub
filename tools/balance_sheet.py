"""Writes every number growth and the supply and demand boards run on into a spreadsheet,
docs/balance.xlsx, read straight from the game's rules, to look over and to try numbers in:

- Buildings: every ladder, from its base chance and land weights to its needs, caps, merges and
  the year it opens, with what draws and keeps it away, the points it gives and what one makes
  and wants a month;
- Economy: every kind of building's rarity and its weight in the balance against its rarity's
  target (docs/principles.md), what it makes and must have and the bonus goods it takes a month,
  its recipe, and what all of that is worth;
- Goods: every good's price, freight, tile, the needs it meets, its car and stage in the chain;
- Growth rules: the numbers every ladder shares, what draws each kind of points, and forests;
- Draws: every ladder against what around it draws it (above nothing) or keeps it away (below);
- Tiles: every tile's goods, base levels and steps;
- Supply, Demand and Prices: every tile's level and factor year by year, as the world grows by
  itself (the lowest tiles go up each year), and what a unit of its goods earns.

The game does not read the spreadsheet back: a number changed there is changed in the game by
changing it in the code it names.

    uv run --with openpyxl python tools/balance_sheet.py
"""

from collections.abc import Iterable, Mapping
from dataclasses import fields
from enum import Enum
from functools import cache
from itertools import pairwise
from math import isclose, log2
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from railroads.sim import breeding, forests, growth, ladders, tiles
from railroads.sim.breeding import breeding_of
from railroads.sim.clock import END_YEAR
from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import (
    FITS,
    MAKES,
    NEEDS,
    RECIPES,
    WIRED,
    WORK_MADE,
    Good,
    Need,
    Recipe,
    freight_of,
    price_of,
)
from railroads.sim.growth_odds import merged_into
from railroads.sim.ladder_types import Ladder
from railroads.sim.rarity import RARITY, WEIGHT_TARGETS
from railroads.sim.surroundings import Land
from railroads.sim.trains import BASE_GENERATION, GOOD_KG, car_size
from railroads.sim.yearly import bonus_of, boosts_of, needs_of

OUT = Path(__file__).resolve().parents[1] / "docs" / "balance.xlsx"
HEADER = PatternFill("solid", fgColor="3B2F22")
HEADER_FONT = Font(bold=True, color="F0E0C0")
LAND_RULES = [rule.name for rule in fields(Land)]


def name(value: object) -> str:
    if isinstance(value, Enum):
        return str(value.value) if isinstance(value.value, str) else value.name.lower()
    return str(value)


def mapping(values: Mapping[object, object] | None) -> str:
    """A mapping as "key: value; key: value", empty for none."""
    if not values:
        return ""
    return "; ".join(f"{name(key)}: {name(value)}" for key, value in values.items())


def land_cell(land: Land, rule: str) -> object:
    value = getattr(land, rule)
    if isinstance(value, Mapping):
        return mapping(value)
    if isinstance(value, Enum):
        return name(value)
    if isinstance(value, tuple):
        return ", ".join(f"{part:g}" for part in value)
    return value


def ladder_row(ladder: Ladder) -> list[object]:
    first = ladder.kinds[0]
    points, value = ladder_points(first)
    bred = breeding_of(ladder, ladders.POINTS)
    pull = ladder.own_pull
    merges = "; ".join(
        f"{merge.needed} {small.value} -> {merged_into(ladder, small).value}"
        f" (pulls down {merge.pulled_down})"
        for small, merge in ladder.merges.items()
    )
    rises = "; ".join(
        f"{small.value} -> {big.value} at {rise.people} people"
        + (" (first only)" if rise.only_one else "")
        for small, big in pairwise(ladder.kinds)
        if (rise := ladder.rises.get(small)) is not None
    )
    return [
        first.value,
        name(RARITY.get(first, "")),
        ", ".join(kind.value for kind in ladder.kinds[1:]),
        name(points),
        value,
        ladder.base,
        pull if pull is not None else breeding.BREEDING_TIMES * ladder.base,
        mapping(bred.drawn_by),
        mapping(bred.shunned_by),
        ladder.draws_from,
        mapping(ladder.needs),
        ladder.crowded_at,
        ladder.most_per_cell,
        ladder.most_nearby,
        ladder.apart,
        ladder.land_cells_each,
        merges,
        rises,
        ladder.from_year or "",
        tiles.kind_era(first),
        ladder.starving_years,
        mapping(MAKES.get(first)),
        mapping(NEEDS.get(first)),
        *(land_cell(ladder.land, rule) for rule in LAND_RULES),
    ]


def ladder_points(kind: object) -> tuple[object, int]:
    return ladders.POINTS[kind]  # type: ignore[index]


BUILDING_COLUMNS = [
    ("kind", "The ladder's first kind: what a turn puts up."),
    ("rarity", "How many of it stand on a typical map (railroads.sim.rarity)."),
    ("higher kinds", "What it climbs to by merging or rising."),
    ("points", "The kind of points its buildings give."),
    ("points each", "How many of them one gives."),
    ("base", "Chance a month in a cell before anything around, in CHANCE_UNITs (7.5e-8)."),
    ("own pull", "What a served point, by its satisfaction squared, adds (homes per doubling)."),
    ("drawn by", "Points around that draw it, each times its weight (breeding.DRAWN_BY)."),
    ("shunned by", "Points around its chance of coming up is divided by, one plus each."),
    ("draws from", "Points of a kind draw more only from this many."),
    ("needs", "Points the neighbourhood must hold before it has any chance."),
    ("crowded at", "Grows only where fewer population points are around."),
    ("most per cell", "The most of its first kind in one cell."),
    ("most nearby", "The most of its first kind in one neighbourhood."),
    ("apart", "New ones keep this many cells from any on the ladder."),
    ("land cells each", "At most one on the map for this many land cells."),
    ("merges", "How many in a neighbourhood merge into the next kind."),
    ("rises", "People around that turn one into the next kind."),
    ("from year", "The first year it grows."),
    ("era", "The era it comes with."),
    ("starving years", "Years it lasts starving, if not the usual."),
    ("makes a month", "What one makes a month."),
    ("wants a month", "What one wants a month."),
    *((f"land: {rule}", "Land weight (railroads.sim.surroundings.Land).") for rule in LAND_RULES),
]


# The year the Economy sheet lists needs in, when nearly every good is open, and the year the
# weighing counts them in, as docs/principles.md does.
NEEDS_YEAR = 2000
WEIGHED_IN = 1850
# How much work a month adds a quarter of a doubling to a building's weight.
WORK_STEP = 5
# The goods a unit of which meets a need of people on its own: food, drink, heating, common goods,
# faith and entertainment.
NEEDED = {
    *(
        good
        for need in (Need.FOOD, Need.ALCOHOL, Need.HOT_DRINKS, Need.HEATING, Need.COMMON)
        for good in FITS[need]
    ),
    Good.FAITH,
    Good.ENTERTAINMENT,
}
RAW = {good for kind, goods in MAKES.items() if kind not in RECIPES for good in goods}


def cheapest(need: Need) -> Good | None:
    """The cheapest good that meets a need: what its worth is counted at."""
    return min(FITS[need], key=price_of) if FITS.get(need) else None


def worth(amounts: Mapping[Need, float]) -> float:
    return sum(
        amount * price_of(good) for need, amount in amounts.items() if (good := cheapest(need))
    )


@cache
def stage(good: Good, depth: int = 0) -> int:
    """How many works stand between the land and a good, by its shortest chain."""
    makers = [r for r in RECIPES.values() if good == r.makes or good in r.also]
    if good in RAW or depth > 8 or not makers:
        return 0
    return min(
        1
        + max(
            (min(stage(g, depth + 1) for g in FITS[n]) for n in r.per_unit if FITS.get(n)),
            default=0,
        )
        for r in makers
    )


def kinds_penalty(kinds: int) -> float:
    return -0.5 * log2(kinds) if kinds > 1 else 0.0


def work_weight(kind: BuildingKind) -> float:
    """What the work a building makes adds to its weight: a quarter of a doubling for every
    WORK_STEP a month."""
    return WORK_MADE.get(kind, 0.0) / WORK_STEP * 0.25


def weight(kind: BuildingKind) -> float | None:
    """A building's weight in doublings, by the rules of docs/principles.md, with what the work
    it makes adds (work_weight)."""
    weighed = trade_weight(kind)
    return None if weighed is None else weighed + work_weight(kind)


def trade_weight(kind: BuildingKind) -> float | None:
    """A building's weight in doublings by what it trades."""
    recipe = RECIPES.get(kind)
    if recipe is not None:
        return works_weight(recipe)
    made = MAKES.get(kind, {})
    taken = [(good, a) for n, a in needs_of(kind, WEIGHED_IN).items() if (good := cheapest(n))]
    given = sum(a * price_of(g) for g, a in made.items())
    took = sum(a * price_of(g) for g, a in taken)
    carried = {g: a for g, a in made.items() if g not in WIRED}
    if made and not carried:
        car = 4000.0
    elif made:
        car = sum(a * price_of(g) for g, a in carried.items()) / sum(
            a / car_size(g) for g, a in carried.items()
        )
    elif taken:
        car = took / sum(a / max(car_size(g), 1) for g, a in taken)
    else:
        return None
    if given + took <= 0:
        return None
    return 1 + 0.5 * log2((given + took) / 530) + 0.5 * log2(car / 4000) + kinds_penalty(len(taken))


def works_weight(recipe: Recipe) -> float:
    inputs = [(q, good) for n, q in recipe.per_unit.items() if (good := cheapest(n))]
    unit_in = sum(q * price_of(g) for q, g in inputs)
    for_people = sum(q for q, g in inputs if g in NEEDED)
    dearer = price_of(recipe.makes) / unit_in
    wired = recipe.makes in WIRED
    trade = recipe.most * (unit_in + price_of(recipe.makes))
    top = max((min(stage(g) for g in FITS[n]) for n in recipe.per_unit if FITS.get(n)), default=0)
    kinds = len(inputs) + len([n for n in recipe.boosts if cheapest(n)])
    more = 0.75 * log2(1 / for_people) if recipe.makes in NEEDED and for_people else 0
    fewer_cars = (
        0
        if wired
        else 0.5
        * log2(sum(q / max(car_size(g, 7), 1) for q, g in inputs) * car_size(recipe.makes, 7))
    )
    return (
        more
        + log2(dearer)
        + fewer_cars
        + 0.25 * log2(trade / 1330)
        + kinds_penalty(kinds)
        - 0.5 * top
    )


def amounts(values: Mapping[object, float]) -> str:
    return "; ".join(f"{name(key)}: {value:.3g}" for key, value in values.items())


def recipe_text(recipe: Recipe) -> str:
    text = f"{recipe.most:.3g} {recipe.makes.value} from " + amounts(recipe.per_unit) + " each"
    if recipe.boosts:
        text += f"; up to {recipe.boost_most:.0%} more with " + amounts(recipe.boosts)
    if recipe.also:
        text += "; leaves " + amounts(recipe.also)
    return text


def economy_row(kind: BuildingKind) -> list[object]:
    rarity = RARITY.get(kind)
    target = WEIGHT_TARGETS.get(rarity) if rarity is not None else None
    weighed = weight(kind)
    recipe = RECIPES.get(kind)
    other = {} if recipe is None or recipe.other is None else recipe.other.per_unit
    bonus = {**bonus_of(kind, NEEDS_YEAR), **boosts_of(kind, NEEDS_YEAR)}
    needs = needs_of(kind, NEEDS_YEAR)
    must = {n: a for n, a in needs.items() if n not in bonus and n not in other}
    made = dict(MAKES.get(kind, {}))
    if recipe is not None and recipe.other is not None:
        made.pop(recipe.other.makes, None)
    given = sum(amount * price_of(good) for good, amount in made.items())
    took = worth({n: a for n, a in needs_of(kind, WEIGHED_IN).items() if n not in other})
    return [
        kind.value,
        name(rarity) if rarity is not None else "",
        target,
        None if weighed is None else round(weighed, 2),
        None if weighed is None or target is None else round(weighed - target, 2),
        amounts(made),
        round(given),
        amounts(must),
        amounts({need: amount for need, amount in needs.items() if need in bonus}),
        round(worth(must)),
        round(worth(bonus)),
        round(given + took),
        "" if recipe is None else recipe_text(recipe),
        "" if recipe is None or recipe.other is None else recipe_text(recipe.other),
    ]


ECONOMY_COLUMNS = [
    ("kind", ""),
    ("rarity", "How many of it stand on a typical map (railroads.sim.rarity)."),
    ("target", "The weight its rarity aims at, in doublings: common 1 to legendary 4."),
    ("weight", "Its weight in doublings by docs/principles.md, its needs counted in 1850."),
    ("off target", "Weight less target: more than 0.75 either way is put right."),
    ("makes a month", "What one makes a month at full output."),
    ("made $ a month", "What that is worth at market prices (5x PRICES)."),
    ("must have a month", f"What one must be brought a month, in {NEEDS_YEAR}."),
    ("bonus a month", f"What it takes only as a bonus or a boost a month, in {NEEDS_YEAR}."),
    ("must have $", "Worth of what it must have, each need at its cheapest good."),
    ("bonus $", "Worth of its bonus goods, each need at its cheapest good."),
    (
        "trade $ a month",
        "All it takes (needs of 1850) and gives a month: what the railway earns on.",
    ),
    ("recipe", "A works' recipe: the most it makes, from what each unit takes, and its boosts."),
    ("other recipe", "A second recipe sharing the works' month, made first."),
]


def goods_row(good: Good) -> list[object]:
    tile = next((t.value for t, goods in tiles.TILE_GOODS.items() if good in goods), "")
    car = car_size(good, BASE_GENERATION)
    return [
        good.value,
        round(price_of(good), 2),
        round(freight_of(good), 2),
        tile,
        ", ".join(
            need.value for need, fits in FITS.items() if good in fits and need.value != good.value
        ),
        "yes" if good in NEEDED else "",
        stage(good),
        car,
        GOOD_KG.get(good, ""),
        round(car * price_of(good)),
        ", ".join(kind.value for kind, made in MAKES.items() if good in made),
    ]


GOODS_COLUMNS = [
    ("good", ""),
    ("price $", "Market price: MARKET_TIMES (5) x PRICES."),
    ("freight $", "What carrying a unit earns before scarcity: a fifth of its price."),
    ("tile", "The supply and demand tile it belongs to."),
    ("meets", "The categories of need it meets besides its own."),
    ("needed by people", "Meets on its own a need of homes, venues or buildings people use."),
    ("stage", "Works between the land and it by its shortest chain."),
    ("car holds", f"Units in a car of generation {BASE_GENERATION}."),
    ("kg a unit", ""),
    ("full car $", "What a full car of it is worth."),
    ("made by", ""),
]


def write_table(
    sheet: object, columns: list[tuple[str, str]], rows: Iterable[list[object]]
) -> None:
    """A table with a header row, its notes as the headers' comments, frozen and filtered."""
    from openpyxl.comments import Comment

    for col, (title, note) in enumerate(columns, start=1):
        cell = sheet.cell(row=1, column=col, value=title)  # type: ignore[attr-defined]
        cell.fill, cell.font = HEADER, HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if note:
            cell.comment = Comment(note, "RailHub")
    for row, values in enumerate(rows, start=2):
        for col, value in enumerate(values, start=1):
            sheet.cell(row=row, column=col, value=value)  # type: ignore[attr-defined]
    for col, (title, _) in enumerate(columns, start=1):
        width = max(12, min(40, len(title) + 4))
        sheet.column_dimensions[get_column_letter(col)].width = width  # type: ignore[attr-defined]
    sheet.freeze_panes = "B2"  # type: ignore[attr-defined]
    sheet.auto_filter.ref = sheet.dimensions  # type: ignore[attr-defined]


def rules_rows() -> list[list[object]]:
    rows: list[list[object]] = [
        ["CHANCE_UNIT", ladders.CHANCE_UNIT, "ladders.py", "What a base of 1 is, a month."],
        ["BREEDING_TIMES", breeding.BREEDING_TIMES, "breeding.py", "Per doubling, x base."],
        ["SERVED_OWN_TIMES", breeding.SERVED_OWN_TIMES, "breeding.py", "Works breed by own kind."],
        [
            "SERVED_CATEGORY_SHARE",
            breeding.SERVED_CATEGORY_SHARE,
            "breeding.py",
            "Rest of industry.",
        ],
        ["FAR_SHARE", breeding.FAR_SHARE, "breeding.py", "Ring two cells away, x near."],
        ["NEIGHBOURHOOD_STEPS", growth.NEIGHBOURHOOD_STEPS, "growth.py", "Cells counted around."],
        ["ANIMALS_DRAW", breeding.ANIMALS_DRAW, "breeding.py", "Animal farms draw butchers."],
        ["OPEN_FIELD", ladders.OPEN_FIELD, "ladders.py", "Fields on open flat grass."],
        ["FARMS_CROWDED_OUT", ladders.FARMS_CROWDED_OUT, "ladders.py", "Fields go here."],
        ["KEY_LEAST", growth.KEY_LEAST, "growth.py", "Oil wells, refineries kept."],
        ["CLEARING_PER_POINT", forests.CLEARING_PER_POINT, "forests.py", "A month a cell."],
        ["CLEARING_PER_MILL", forests.CLEARING_PER_MILL, "forests.py", "A month a cell."],
        [
            "POPULATION_PER_CLEARING_POINT",
            forests.POPULATION_PER_CLEARING_POINT,
            "forests.py",
            "People a clearing point.",
        ],
        ["SPREAD_PER_FOREST", forests.SPREAD_PER_FOREST, "forests.py", "A month a cell."],
        ["MILLS_CLOSE_BELOW", forests.MILLS_CLOSE_BELOW, "forests.py", "Forest cells around."],
        ["PRICE_POWER", tiles.PRICE_POWER, "tiles.py", "(demand / supply) ** this."],
        ["MOST_APART", tiles.MOST_APART, "tiles.py", "Levels above the lowest."],
        ["SUPPLY_PICKS", tiles.SUPPLY_PICKS, "tiles.py", "A year."],
        ["DEMAND_PICKS", tiles.DEMAND_PICKS, "tiles.py", "A year."],
    ]
    rows.append([])
    rows.append(["DRAWN_BY (points of a ladder -> what draws it)", "", "breeding.py", ""])
    rows += [[name(points), mapping(drawn), "", ""] for points, drawn in breeding.DRAWN_BY.items()]
    rows.append([])
    rows.append(
        ["FAR (points of a ladder -> its own weights two cells away)", "", "breeding.py", ""]
    )
    rows += [[name(points), mapping(far), "", ""] for points, far in breeding.FAR.items()]
    rows.append([])
    rows.append(["ALSO_DRAWN_BY (kind -> what else draws it)", "", "breeding.py", ""])
    rows += [[kind.value, mapping(drawn), "", ""] for kind, drawn in breeding.ALSO_DRAWN_BY.items()]
    return rows


DRAWS_FILL = PatternFill("solid", fgColor="CFE3C0")
SHUNS_FILL = PatternFill("solid", fgColor="F0C4BC")
BOTH_FILL = PatternFill("solid", fgColor="F3DFA2")


def draws_table() -> tuple[list[tuple[str, str]], list[list[object]]]:
    """Every ladder against everything around that draws it or keeps it away, as in a
    White-Engelen land-use model: a weight above nothing draws it (breeding_of's drawn_by), below
    nothing keeps it away (its shunned_by, which its chance of coming up is divided by), near and, where
    it is not FAR_SHARE as much, two cells away (drawn_far, shunned_far)."""
    bred = [(ladder, breeding_of(ladder, ladders.POINTS)) for ladder in ladders.LADDERS]
    seen = {
        channel: None
        for _, each in bred
        for channel in (*each.drawn_by, *each.shunned_by, *each.drawn_far, *each.shunned_far)
    }
    channels = sorted(seen, key=lambda c: (isinstance(c, BuildingKind), name(c)))
    columns = [("comes up", "The first kind of each ladder.")] + [
        (
            name(channel),
            "Its buildings around."
            if isinstance(channel, BuildingKind)
            else f"The {name(channel)} points around.",
        )
        for channel in channels
    ]
    rows = [
        [
            ladder.kinds[0].value,
            *(
                draw_cell(
                    each.drawn_by.get(channel, 0.0) - each.shunned_by.get(channel, 0.0),
                    each.drawn_far.get(channel, 0.0) - each.shunned_far.get(channel, 0.0),
                )
                for channel in channels
            ),
        ]
        for ladder, each in bred
    ]
    return columns, rows


def draw_cell(near: float, far: float) -> object:
    """A weight that draws, or below nothing one that keeps away, or both rings written out where
    the ring two cells away is not FAR_SHARE as much, as heavy industry for homes."""
    if isclose(far, breeding.FAR_SHARE * near):
        return near or None
    return f"{near:+g} near, {far:+g} far"


def colour_draws(sheet: object) -> None:
    for row in sheet.iter_rows(min_row=2, min_col=2):  # type: ignore[attr-defined]
        for cell in row:
            if isinstance(cell.value, str):
                cell.fill = BOTH_FILL
            elif isinstance(cell.value, (int, float)):
                cell.fill = DRAWS_FILL if cell.value > 0 else SHUNS_FILL


def tile_rows() -> list[list[object]]:
    return [
        [
            tile.value,
            ", ".join(good.value for good in tiles.TILE_GOODS.get(tile, ())),
            next((era.level for era in tiles.ERAS if tile in era.tiles), ""),
            *tiles.BASE_LEVELS.get(tile, ("", "")),
            ", ".join(f"{step:g}" for step in tiles.SUPPLY_STEPS.get(tile, ())),
            tiles.DEMAND_STEPS.get(tile, ""),
        ]
        for tile in tiles.Tile
    ]


def by_year(board: str) -> tuple[list[tuple[str, str]], list[list[object]]]:
    """Every tile's level and factor (or its price) each year, the world growing by itself."""
    grown = tiles.Tiles.until(END_YEAR)
    every = list(tiles.Tile)
    if board == "price":
        columns = [("year", ""), ("era", "")] + [(tile.value, "") for tile in every]
    else:
        columns = [("year", ""), ("era", "")] + [
            column
            for tile in every
            for column in ((f"{tile.value} level", ""), (f"{tile.value} x", ""))
        ]
    rows = []
    for year in sorted(grown.years):
        boards = grown.of_year(year)
        row: list[object] = [year, boards.era]
        for tile in every:
            if board == "price":
                made, wanted = boards.made.get(tile), boards.wanted.get(tile)
                row.append(None if made is None else round(tiles.price(made, wanted or 1.0), 3))
                continue
            levels = boards.supply if board == "supply" else boards.demand
            factors = boards.made if board == "supply" else boards.wanted
            level = levels.get(tile)
            factor = factors.get(tile)
            row += [level, None if factor is None else round(factor, 3)]
        rows.append(row)
    return columns, rows


def main() -> None:
    book = Workbook()
    sheet = book.active
    sheet.title = "Buildings"
    write_table(sheet, BUILDING_COLUMNS, (ladder_row(ladder) for ladder in ladders.LADDERS))
    write_table(
        book.create_sheet("Economy"),
        ECONOMY_COLUMNS,
        (economy_row(kind) for kind in BuildingKind if kind in MAKES or kind in NEEDS),
    )
    write_table(book.create_sheet("Goods"), GOODS_COLUMNS, (goods_row(good) for good in Good))
    write_table(
        book.create_sheet("Growth rules"),
        [("name", ""), ("value", ""), ("file", "Under src/railroads/sim."), ("what", "")],
        rules_rows(),
    )
    draws = book.create_sheet("Draws")
    write_table(draws, *draws_table())
    colour_draws(draws)
    write_table(
        book.create_sheet("Tiles"),
        [
            ("tile", ""),
            ("goods", ""),
            ("era level", "The level every open supply tile must reach for its era."),
            ("base supply level", "Its level in the benchmark year, BENCHMARK_YEAR."),
            ("base demand level", ""),
            ("supply steps", "The share of base each level adds, by period (PERIODS)."),
            ("demand step", "The share of base each demand level adds."),
        ],
        tile_rows(),
    )
    for board, title in (("supply", "Supply"), ("demand", "Demand"), ("price", "Prices")):
        columns, rows = by_year(board)
        write_table(book.create_sheet(title), columns, rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    book.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()

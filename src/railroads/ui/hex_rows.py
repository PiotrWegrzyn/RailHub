"""What the details of a hex show, worked out without drawing: its buildings, what each makes,
gets and stocks, and the player's shares in them."""

import math
import time
import weakref
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace

import numpy as np
import numpy.typing as npt

from railroads.sim import tiles
from railroads.sim.amounts import EPSILON
from railroads.sim.clock import MONTHS_PER_YEAR
from railroads.sim.constructions import (
    PORT_KINDS,
    Annex,
    Building,
    BuildingKind,
    Construction,
    Station,
    Track,
)
from railroads.sim.economy import wants_of
from railroads.sim.events import rise_of
from railroads.sim.goods import HOME_MUSTS, MAKES, MIRACLES, RECIPES, WORK_MADE, Good, Need, Recipe
from railroads.sim.grids import Cell, FloatArray
from railroads.sim.growth import Growth
from railroads.sim.ladders import gives
from railroads.sim.ledger import Takings
from railroads.sim.ownership import CONTROL, HOLD_MONTHS, LOT, LOTS, SHARES
from railroads.sim.points import Points
from railroads.sim.station_trade import MEETS
from railroads.sim.track_rules import bed_name
from railroads.sim.trade import Satisfaction, Trade
from railroads.sim.yearly import (
    bonus_of,
    bonus_part,
    boosts_of,
    demands_of,
    makes_of,
    swaps_of,
    weights_of,
)
from railroads.ui.biomes import biome_of
from railroads.words import dollars, many


@dataclass(frozen=True)
class Flow:
    """How much of a good buildings got or gave out of what they wanted to; for goods made, also
    the most they could make with all their inputs, where that is more."""

    good: Good | Need
    done: float
    wanted: float
    up_to: float | None = None

    @property
    def text(self) -> str:
        line = f"{self.done:.1f} of {self.wanted:.1f}"
        return line if self.up_to is None else f"{line} (up to {self.up_to:g})"


@dataclass(frozen=True)
class HexDetails:
    # The land's kind, and what it is like.
    title: str
    land: str
    satisfaction: str
    # Each kind of points: in the cell and in its neighbourhood.
    points: list[tuple[str, int, int]]
    buildings: list[BuildingRow]
    others: list[str]
    # Where what the buildings here made went last month: each good, to whom and how much, the
    # most first.
    handed: list[tuple[Good | Need, str, float]] = field(default_factory=list)
    cell: Cell = (0, 0)


def details_title(details: HexDetails) -> str:
    """The details window's title: the kinds of building in the cell, two at the most, or the
    land's kind with none built."""
    names = [row.name for row in details.buildings]
    if not names:
        return details.title
    shown = " and ".join(names[:2])
    return shown if len(names) <= 2 else f"{shown} +{len(names) - 2}"


# How long the player must hold shares before they may sell them.
HELD = f"Shares bought can be sold {HOLD_MONTHS // MONTHS_PER_YEAR} years later"


# How long a cell's description is shown again before it is worked out anew, and how many cells'
# descriptions are kept: the hovered cell's and the open details' at least. Working one out takes
# a millisecond or so, too much for every frame the mouse rests on a cell.
FRESH_S = 0.25


KEPT = 4


_last: list[tuple[weakref.ref[Growth], Cell, float, HexDetails]] = []


def recently_described(
    growth: Growth, cell: Cell, satisfaction: npt.NDArray[np.int8] | None = None
) -> HexDetails:
    """The cell's description, worked out again only if none of the last few is of this cell
    or it is older than FRESH_S; `satisfaction` as for describe."""
    now = time.monotonic()
    for owner, last_cell, at, details in _last:
        if owner() is growth and last_cell == cell and now - at < FRESH_S:
            return details
    details = describe(growth, cell, satisfaction)
    others = [kept for kept in _last if kept[1] != cell]
    _last[:] = [(weakref.ref(growth), cell, now, details), *others[: KEPT - 1]]
    return details


def describe(
    growth: Growth, cell: Cell, satisfaction: npt.NDArray[np.int8] | None = None
) -> HexDetails:
    """Everything the panel shows about one cell. `satisfaction`, every cell's as
    Growth.satisfaction has it now, saves working it out for the whole map again."""
    constructions = growth.constructions
    tile_map = constructions.tile_map
    tile = tile_map.tile(cell)
    flat = int(np.ravel_multi_index(cell, tile_map.grid.shape))
    moods = growth.satisfaction() if satisfaction is None else satisfaction
    level = int(moods[cell])
    here = points_here(growth, cell)
    points = [
        (kind.value, here[kind], int(growth.nearby(kind)[cell]))
        for kind in Points
        if growth.nearby(kind)[cell]
    ]
    built = constructions.at(cell)
    kinds = Counter(b.kind for b in built if isinstance(b, Building))
    trade = growth.last_trade
    position = None
    if trade is not None:
        found = int(np.searchsorted(trade.cells, flat))
        if found < trade.cells.size and trade.cells[found] == flat:
            position = found
    rows = []
    for kind, count in kinds.items():
        makes: Mapping[Good, float] = makes_of(kind, growth.year)
        demands: Mapping[Need, float] = demands_of(kind, growth.year, growth.economy.east)
        if kind in PORT_KINDS:
            makes = growth.ports.gives_at(cell)
            demands = {**demands, **growth.ports.takes_at(cell)}
        got: list[Flow] = []
        bonus_got: list[Flow] = []
        gave: list[Flow] = []
        stock: list[tuple[Need, float]] = []
        unsold: dict[Good, float] = {}
        mood = "-"
        percent = None
        explained = ""
        year, east = growth.year, growth.economy.east
        weights = weights_of(kind, year, east)
        if trade is not None and position is not None and traded_there(trade, position, kind):
            unsold = {
                good: float(left[position])
                for (of, good), left in trade.goods_left.items()
                if of == kind
            }
            extra = {**bonus_of(kind, growth.year), **boosts_of(kind, growth.year)}
            flows = _per_good(trade.goods_got, kind, position)
            got = [flow for flow in flows if flow.good not in extra]
            bonus_got = [flow for flow in flows if flow.good in extra]
            got, bonus_got = _split_bonus_part(kind, demands, year, east, got, bonus_got)
            got.sort(key=lambda flow: -weights.get(flow.good, 0.0))  # type: ignore[call-overload]
            if kind in RECIPES:
                stock = _stock(growth, kind, flat)
            gave = _per_good(trade.goods_gave, kind, position, makes, count)
            alone = one_cell(trade, position, kind)
            mood = Satisfaction(int(alone.levels((kind,))[0])).name.lower()
            percent = float(alone.share((kind,))[0])
            boosts = set(boosts_of(kind, year))
            bonus_flows = [flow for flow in bonus_got if flow.good not in boosts]
            sold = Sold(
                *(
                    float(each[kind][0])
                    for each in (alone.got, alone.needed, alone.gave, alone.could_make)
                )
            )
            explained = explain(
                kind, got, bonus_flows, sold, weights, percent, trade.bonus_per_good
            )
        rows.append(
            BuildingRow(
                kind.value,
                count,
                [(good, amount * count) for good, amount in makes.items()],
                [
                    (need, (amount - (bonus_part(kind, need, year, east) or 0.0)) * count)
                    for need, amount in demands.items()
                ],
                [
                    *(
                        (need, (bonus_part(kind, need, year, east) or 0.0) * count)
                        for need in demands_of(kind, year, east)
                        if bonus_part(kind, need, year, east)
                    ),
                    *(
                        (need, amount * count)
                        for need, amount in bonus_of(kind, growth.year, growth.economy.east).items()
                    ),
                ],
                got,
                gave,
                stock,
                mood,
                kind,
                int(growth.owners.shares(kind)[cell]),
                growth.owners.lot_price(cell, kind),
                percent,
                bonus_got,
                growth.owners.sellable(cell, kind),
                growth.owners.sellable_from(cell, kind),
                growth.owners.total(cell, kind),
                growth.ledger.last_year(kind, flat),
                growth.ledger.forecast(kind, flat),
                recipe_rows(kind, growth.year, count, got, gave, bonus_got, unsold, dict(stock)),
                recipe_formulas(kind, growth.year),
                growth.owners.reserves(cell, kind),
                _shares_of(weights),
                explained,
                work_of(kind, count, percent),
            )
        )
    return HexDetails(
        title=biome_of(tile).name.replace("_", " ").capitalize(),
        land="  ·  ".join(
            (
                tile.relief.name.lower(),
                tile.vegetation.name.lower(),
                f"{tile.temperature.name.lower()} climate",
                f"{tile.height_m} m",
            )
        ),
        cell=cell,
        satisfaction=Satisfaction(level).name.lower() if level >= 0 else "nothing trades here",
        points=points,
        buildings=rows,
        others=[_other(c, growth) for c in built if not isinstance(c, Building)]
        + _flag_note(growth, rows),
        handed=handed_to(growth, flat),
    )


def points_here(growth: Growth, cell: Cell) -> Counter[Points]:
    """Every kind of points one cell's buildings give, summed as Growth.points sums them for
    every cell, without going over the whole map."""
    here: Counter[Points] = Counter()
    for kind in growth.rule.points:
        count = int(growth.count(kind)[cell])
        if count:
            for given, value in gives(kind, growth.rule.points):
                here[given] += value * count
    return here


def traded_there(trade: Trade, position: int, kind: BuildingKind) -> bool:
    """Whether buildings of a kind stood in the cell at `position` among the traded cells as the
    month was traded, wanting or making something there: not those moved in since."""
    return kind in trade.got and any(
        wanted[position] > EPSILON
        for goods in (trade.goods_got, trade.goods_gave)
        for (of, _), (_, wanted) in goods.items()
        if of == kind
    )


def one_cell(trade: Trade, position: int, kind: BuildingKind) -> Trade:
    """The month's trade of one kind of building in the cell at `position` among the traded
    cells, alone: what Trade.share and Trade.levels work out for it there, without going over
    every cell."""
    at = slice(position, position + 1)
    return replace(
        trade,
        cells=trade.cells[at],
        got={kind: trade.got[kind][at]},
        needed={kind: trade.needed[kind][at]},
        gave={kind: trade.gave[kind][at]},
        could_make={kind: trade.could_make[kind][at]},
        bonus={kind: trade.bonus[kind][at]} if kind in trade.bonus else {},
    )


def sell_lots(sellable: int) -> list[int]:
    """How many shares each Sell button sells: each of LOTS the player may sell now, or just
    what they may if that is fewer than the smallest; 0 for a button that can't sell yet."""
    return [lot for lot in LOTS if lot <= sellable] or [min(LOT, sellable)]


def share_lines(row: BuildingRow) -> list[tuple[str, str, str]]:
    """The shares window's lines: what each is, its value and what it means."""
    part = row.owned / row.total if row.total else 0.0
    lines = [
        (
            f"In all ({row.count} x {SHARES:,})",
            f"{row.total:,}",
            f"Every building is {SHARES:,} shares, bought and sold {LOT}, 200 or 600 at a time",
        ),
        (
            "Yours",
            f"{row.owned:,} ({part:.0%} of what they make)",
            "Your part of what they make goes into your stations around them first",
        ),
        control_line(row),
        ("Can sell now", f"{row.sellable:,}", HELD),
    ]
    if row.held_back:
        lines.append((f"Sellable from {row.sell_from}", f"{row.held_back:,}", ""))
    if row.price is not None:
        lines.append(
            (
                f"Price of {LOT}",
                dollars(row.price),
                "Higher the more satisfied they were over the last quarter",
            )
        )
    return lines


def control_line(row: BuildingRow) -> tuple[str, str, str]:
    """Whether the player controls the buildings, or how many more shares would give control."""
    needed = math.ceil(CONTROL * row.total)
    meaning = (
        f"With {CONTROL:.0%} of the shares a gold dollar hangs over them, stations serve all of them "
        "first and you can keep their goods for your trains; more shares only raise your part"
    )
    if row.total and row.owned >= needed:
        return ("Control", "yours", meaning)
    return ("Control", f"from {needed:,} shares", meaning)


def result_lines(row: BuildingRow) -> list[tuple[str, str, str, str]]:
    """The financial results, a line at a time: what it is, last year's money and the forecast
    for the next, and what it means."""

    def money(takings: Takings | None, pick: Callable[[Takings], float]) -> str:
        return "-" if takings is None else dollars(pick(takings))

    def line(label: str, pick: Callable[[Takings], float], tip: str) -> tuple[str, str, str, str]:
        return label, money(row.last_year, pick), money(row.forecast, pick), tip

    plural = f"The {row.name}" if row.count == 1 else f"All {row.count} {many(row.name)}"
    return [
        line(
            f"{plural}: sold",
            lambda t: t.output,
            "What they sold of what they made, at its market price; next year at the pace of "
            "the last quarter",
        ),
        line(
            "Yours: sold to stations",
            lambda t: t.sold,
            "Your part of what they made that went into your stations, paid at its market price",
        ),
        line(
            "Yours: freight, about",
            lambda t: t.freight,
            "About what carrying your part on earns: its freight before what your stations' "
            "facilities add",
        ),
        line("Yours in all", lambda t: t.yours, ""),
    ]


def _flag_note(growth: Growth, rows: list[BuildingRow]) -> list[str]:
    owned = [
        f"{row.owned} shares of the {many(row.name)}"
        + (", which you control" if row.owned >= CONTROL * row.total else "")
        for row in rows
        if row.owned
    ]
    if not owned:
        return []
    marked = any(row.owned >= CONTROL * row.total for row in rows if row.owned)
    return [
        f"{growth.owners.company} owns here: {', '.join(owned)}."
        + (" A gold dollar hangs over what it controls." if marked else "")
    ]


# What a miracle (MIRACLES) says of its satisfaction instead of a level.
MIRACLE_MOOD = "MIRACLE: always 100%!"


def mood_text(row: BuildingRow) -> str:
    """How satisfied a building is, as a percentage where it trades."""
    if row.kind in MIRACLES:
        return MIRACLE_MOOD
    if row.percent is None:
        return row.satisfaction
    return f"{row.percent:.0%}"


def satisfied_text(row: BuildingRow) -> str:
    """How satisfied a building is, in words where no bar beside it says what the share is of."""
    text = mood_text(row)
    return f"{text} satisfied" if text.endswith("%") else text


def _shares_of(weights: Mapping[Need, float]) -> dict[Need, float]:
    """The share of its satisfaction each need a building must have weighs."""
    total = sum(weights.values())
    return {need: weight / total for need, weight in weights.items()} if total else {}


@dataclass(frozen=True)
class Sold:
    """What satisfies buildings making goods, as the month's trade counts it (Trade.share): how
    much of what they must have they got, how much of their goods went, what another recipe made
    counted as so much of the first's month, and the most of each."""

    got: float
    needed: float
    gave: float
    could_make: float


def explain(
    kind: BuildingKind,
    got: list[Flow],
    bonus: list[Flow],
    sold: Sold,
    weights: Mapping[Need, float],
    percent: float,
    per_good: float,
) -> str:
    """How a building's satisfaction last month was worked out, in words: what it must have,
    each weighed by how much it matters (weights_of), or for one that makes goods the share of
    all it could make that went, times its bonus goods."""
    if kind in MIRACLES:
        return f"{MIRACLE_MOOD} Whatever it gets, it works its miracles and is satisfied."
    parts = [(flow.good, flow.done / flow.wanted) for flow in bonus if flow.wanted > EPSILON]
    times = 1.0 + per_good * sum(part for _, part in parts)
    lifted = ", ".join(f"{good.value} +{per_good * part:.0%}" for good, part in parts if part > 0)
    bonuses = f" Times {times:.2f} for its bonus goods ({lifted})." if lifted else ""
    if kind in RECIPES or kind in MAKES or kind in PORT_KINDS:
        went = sold.gave / sold.could_make if sold.could_make > EPSILON else 0.0
        made = f"Of all it could make, {went:.0%} went to buyers"
        if sold.needed > EPSILON:
            came = sold.got / sold.needed
            both = (sold.got + sold.gave) / (sold.needed + sold.could_make)
            made += f", and of what it must have it got {came:.0%}: together {both:.0%}"
        return f"{made}.{bonuses} Satisfied {percent:.0%}."
    met = {flow.good: min(flow.done / flow.wanted, 1.0) for flow in got if flow.wanted > EPSILON}
    shares = _shares_of({need: weights[need] for need in weights if need in met})
    if kind in HOME_MUSTS and met.get(Need.FOOD, 1.0) <= 0:
        return "It got no food at all, so it is unsatisfied whatever else it got."
    if not shares:
        return f"It must have nothing.{bonuses} Satisfied {percent:.0%}."
    base = sum(met[need] * share for need, share in shares.items())
    terms = " + ".join(
        f"{need.value} {met[need]:.0%} \u00d7 {share:.0%}" for need, share in shares.items()
    )
    return (
        f"Of what it must have, weighed by how much each matters, it got {base:.0%}: {terms}."
        f"{bonuses} Satisfied {percent:.0%}."
    )


def _stock(growth: Growth, kind: BuildingKind, flat: int) -> list[tuple[Need, float]]:
    """What a kind of processor holds of each input, waiting to be used, and of what can stand in
    for one and of its bonus goods where it holds any."""
    stockpiles = growth.economy.stock
    recipe = RECIPES[kind]
    inputs = {**recipe.per_unit, **({} if recipe.other is None else recipe.other.per_unit)}
    held = {
        need: float(stockpiles[(kind, need)][flat]) if (kind, need) in stockpiles else 0.0
        for need in [*inputs, *sorted(recipe.every_need - set(inputs), key=lambda n: n.value)]
    }
    return [(need, amount) for need, amount in held.items() if need in inputs or amount > EPSILON]


def _split_bonus_part(
    kind: BuildingKind,
    demands: Mapping[Need, float],
    year: int,
    east: bool,
    got: list[Flow],
    bonus_got: list[Flow],
) -> tuple[list[Flow], list[Flow]]:
    """Moves the part of a need a kind takes only as a bonus (BONUS_PART), such as a home's second
    half of its food, out of what it must get and into its bonus goods: the same part of what they
    wanted last month as of what one of them wants (`demands`), however many stood there then."""
    must, extras = [], []
    for flow in got:
        part = bonus_part(kind, flow.good, year, east) if isinstance(flow.good, Need) else None
        whole = demands.get(flow.good, 0.0) if isinstance(flow.good, Need) else 0.0
        spare = flow.wanted * (part or 0.0) / whole if whole > EPSILON else 0.0
        if not spare:
            must.append(flow)
            continue
        wanted = max(flow.wanted - spare, 0.0)
        must.append(Flow(flow.good, min(flow.done, wanted), wanted))
        extras.append(Flow(flow.good, min(max(flow.done - wanted, 0.0), spare), spare))
    return must, extras + bonus_got


def _per_good(
    goods: Mapping[tuple[BuildingKind, Good], tuple[FloatArray, FloatArray]]
    | Mapping[tuple[BuildingKind, Need], tuple[FloatArray, FloatArray]],
    kind: BuildingKind,
    position: int,
    most: Mapping[Good, float] | None = None,
    count: int = 1,
) -> list[Flow]:
    """How much of each good the buildings got or gave, out of what they needed or made; for
    goods made, also the most they could make with all their inputs. A good the buildings make
    shows even when none of it went, but only theirs: a port's goods are its own (`most`), not
    every port's."""
    flows = []
    for (of, good), (done, wanted) in goods.items():
        if of != kind:
            continue
        if wanted[position] <= EPSILON and (most is None or good not in most):
            continue
        limit = most.get(good, 0) * count if most else 0
        flows.append(
            Flow(
                good,
                float(done[position]),
                float(wanted[position]),
                limit if limit > wanted[position] + EPSILON else None,
            )
        )
    return flows


def handed_to(growth: Growth, flat: int) -> list[tuple[Good | Need, str, float]]:
    """Where what the buildings in a flat cell made went in the last month's trade: each good,
    to the buildings that took it in each cell or into which station, and how much, the most
    first; nothing before a month's trade."""
    trade = growth.last_trade
    if trade is None or trade.hand_outs is None:
        return []
    rows = []
    for good, to, station, amount in trade.hand_outs.from_cell(flat):
        cell = divmod(to, growth.grid.cols)
        if station:
            name = growth.railway.name_of(cell) if growth.railway is not None else "a station"
            rows.append((good, f"station {name}", amount))
        else:
            rows.append((good, _takers(growth, cell, good), amount))
    return rows


def needs_met_by(good: Good | Need) -> tuple[Need, ...]:
    """The needs what went from a building to another may meet: a good's, or work's own."""
    return (good,) if isinstance(good, Need) else MEETS[good]


def work_of(kind: BuildingKind, count: int, percent: float | None) -> Flow | None:
    """The work so many buildings of a kind made last month, this satisfied, of all they can make
    (WORK_MADE); None for a kind that makes none."""
    most = WORK_MADE.get(kind, 0.0) * count
    return Flow(Need.WORK, min(percent or 0.0, 1.0) * most, most) if most else None


def _takers(growth: Growth, cell: Cell, good: Good | Need) -> str:
    """The buildings in a cell taking a good, and where they stand."""
    year = growth.year
    needs = needs_met_by(good)
    kinds = Counter(
        building.kind
        for building in growth.constructions.buildings_at(cell)
        if needs_taken(growth, cell, building.kind, needs, year)
    )
    names = ", ".join(
        f"{kind.value} x{count}" if count > 1 else kind.value for kind, count in kinds.items()
    )
    return f"{names or 'buildings'} at {cell[0]}, {cell[1]}"


def needs_taken(
    growth: Growth, cell: Cell, kind: BuildingKind, needs: tuple[Need, ...], year: int
) -> bool:
    """Whether buildings of a kind in a cell take any of these needs: a port by the goods it
    takes (railroads.sim.ports), the rest by what their kind wants."""
    if kind in PORT_KINDS:
        taken = set(growth.ports.takes_at(cell)) | growth.ports.ship_needs_at(cell)
        return not taken.isdisjoint(needs)
    wanted = wants_of(kind, year)
    return any(need in wanted for need in needs)


def _other(construction: Construction, growth: Growth) -> str:
    match construction:
        case Station():
            if growth.railway is None:
                return "station"
            return f"station: {growth.railway.name_of(construction.cell)}"
        case Annex():
            if growth.railway is None:
                return construction.facility.value
            name = growth.railway.name_of(construction.station)
            return f"{construction.facility.value} of {name}"
        case Track():
            kind = (
                ", maglev" if construction.maglev else ", electric" if construction.electric else ""
            )
            bed = bed_name(
                construction.bed,
                construction.bridge,
                growth.constructions.is_flyover(construction),
            )
            return f"track ({construction.width.name.lower()}, {bed}{kind})"
    return str(construction)


@dataclass(frozen=True)
class Part:
    """A good going into a recipe or coming out of it, on a building's card: how much of it a
    month at full output, and how it went last month, None before any trade."""

    good: Good | Need
    amount: float
    flow: Flow | None = None
    # Whether it can stand in for the input before it, as plastic for glass.
    instead: bool = False
    # Of a good made, how much of what it made last month nobody took; of an input, how much of
    # it the works hold, waiting to be used.
    unsold: float = 0.0
    held: float = 0.0

    @property
    def made(self) -> float:
        """How much of a good made it made last month: what was taken and what nobody took."""
        return (0.0 if self.flow is None else self.flow.done) + self.unsold


@dataclass(frozen=True)
class RecipeRow:
    """One way a works makes something: what goes in, what comes out, and the inputs it can do
    without that make it make more."""

    inputs: list[Part]
    outputs: list[Part]
    boosts: list[Part] = field(default_factory=list)


def recipe_chain(recipe: Recipe | None) -> list[Recipe]:
    """A works' recipes in the order it makes by them: another recipe it has (Recipe.other)
    before its own, as it makes by that first and by its own in the time left."""
    chain: list[Recipe] = []
    while recipe is not None:
        chain.insert(0, recipe)
        recipe = recipe.other
    return chain


def recipe_rows(
    kind: BuildingKind,
    year: int,
    count: int,
    got: list[Flow],
    gave: list[Flow],
    bonus_got: list[Flow] | None = None,
    unsold: Mapping[Good, float] | None = None,
    stock: Mapping[Need, float] | None = None,
) -> list[RecipeRow]:
    """Each recipe of `count` works of a kind, what goes in and comes out of it with how it went
    last month (`got`, `gave` and `bonus_got`, as the card has them), what of each good made
    nobody took (`unsold`) and what they hold of each input (`stock`)."""
    came = {flow.good: flow for flow in [*got, *(bonus_got or [])]}
    went = {flow.good: flow for flow in gave}
    left = unsold or {}
    held = stock or {}

    def taken(need: Need, amount: float, instead: bool = False) -> Part:
        return Part(need, amount, came.get(need), instead, held=held.get(need, 0.0))

    def given(good: Good, amount: float) -> Part:
        return Part(good, amount, went.get(good), unsold=left.get(good, 0.0))

    rows = []
    for recipe in recipe_chain(RECIPES.get(kind)):
        most = recipe.most * count
        swaps = swaps_of(kind, recipe, year)
        inputs = []
        for need, per_unit in recipe.inputs(year).items():
            full = most * per_unit * rise_of(kind, need, year)
            inputs.append(taken(need, full))
            for swap, (replaced, times) in swaps.items():
                if replaced == need:
                    inputs.append(taken(swap, full / times, instead=True))
        made = most * tiles.of_year(year).make_factor(recipe.makes)
        outputs = [given(recipe.makes, made)]
        outputs += [given(good, made * share) for good, share in recipe.also.items()]
        open_now = boosts_of(kind, year)
        boosts = [
            taken(need, most * per_unit * rise_of(kind, need, year))
            for need, per_unit in recipe.boosts.items()
            if need in open_now
        ]
        rows.append(RecipeRow(inputs, outputs, boosts))
    return rows


@dataclass(frozen=True)
class Formula:
    """One way a works can make its goods, as amounts: so much of each input in, so much of each
    good out, and what it says beside it, such as how much more a bonus good makes."""

    inputs: list[tuple[float, Need]]
    outputs: list[tuple[float, Good]]
    note: str = ""
    # Whether it opens only later, shown greyed with what opens it.
    coming: bool = False


# The most units of a good a formula counts looking for whole amounts of every input, and how
# many it counts where no number that small gives them.
MOST_BATCH = 20
ROUND_BATCH = 10


def batch_of(amounts: list[float]) -> int:
    """How many units of a good to write a recipe for: the fewest, up to MOST_BATCH, for which
    every input it takes is a whole number, else ROUND_BATCH."""
    for units in range(1, MOST_BATCH + 1):
        if all(
            round(units * amount) >= 1 and abs(units * amount - round(units * amount)) < 1e-3
            for amount in amounts
        ):
            return units
    return ROUND_BATCH


def percent(share: float) -> str:
    """A share as a signed percentage, to a tenth where it is not whole."""
    value = share * 100
    return f"{value:+.0f}%" if abs(value - round(value)) < 0.05 else f"{value:+.1f}%"


def recipe_formulas(kind: BuildingKind, year: int) -> list[list[Formula]]:
    """Every recipe of a kind of works, in the order it makes by them, written out as formulas:
    what it takes for some whole number of units of its good; that with each bonus good it can
    do without, which makes it make more from as much, or take in more a month; with all of
    them; and with an input standing in for another (goods.Recipe), those that open only later
    too, with what opens them."""
    open_now = boosts_of(kind, year)
    recipes = []
    for recipe in recipe_chain(RECIPES.get(kind)):
        made = tiles.of_year(year).make_factor(recipe.makes)
        per_unit = {
            need: amount * rise_of(kind, need, year) / made
            for need, amount in recipe.inputs(year).items()
        }
        per_bonus = {
            need: amount * rise_of(kind, need, year) / made
            for need, amount in recipe.boosts.items()
            if need in open_now
        }
        if not per_unit:
            continue
        units = batch_of([*per_unit.values(), *recipe.also.values()])
        taken = [(units * amount, need) for need, amount in per_unit.items()]

        def making(
            times: float, recipe: Recipe = recipe, units: int = units
        ) -> list[tuple[float, Good]]:
            return [(units * times, recipe.makes)] + [
                (units * times * share, good) for good, share in recipe.also.items()
            ]

        formulas = [Formula(taken, making(1.0))]
        open_swaps = swaps_of(kind, recipe, year)
        for swap, (swapped, times) in recipe.swaps.items():
            if swapped not in per_unit:
                continue
            instead = [(amount, swap if need == swapped else need) for amount, need in taken]
            note = f"{swap.value} instead of {swapped.value}"
            if swap in open_swaps:
                formulas.append(Formula(instead, making(times), note))
            else:
                note += f", from {tiles.opened_from(kind, swap)}"
                formulas.append(Formula(instead, making(times), note, coming=True))
        more = [need for need in per_bonus if need not in recipe.takes_more]
        for need, amount in per_bonus.items():
            bonus = [*taken, (units * amount, need)]
            if need in recipe.takes_more:
                room = 1 + recipe.takes_more[need]
                note = f"bonus: takes in up to {room:g} times as much a month"
                formulas.append(Formula(bonus, making(1.0), note))
            else:
                share = recipe.boost_most / len(more)
                formulas.append(Formula(bonus, making(1.0 + share), f"bonus: {percent(share)}"))
        if len(more) > 1:
            every = [*taken, *((units * per_bonus[need], need) for need in more)]
            note = f"bonus: {percent(recipe.boost_most)}"
            formulas.append(Formula(every, making(1.0 + recipe.boost_most), note))
        recipes.append(formulas)
    return recipes


@dataclass(frozen=True)
class BuildingRow:
    name: str
    count: int
    makes: list[tuple[Good, float]]
    # What it must get to be satisfied, and the bonus goods that raise it above that.
    needs: list[tuple[Need, float]]
    bonus: list[tuple[Need, float]]
    got: list[Flow]
    gave: list[Flow]
    # What processors hold of each input, waiting to be used.
    stock: list[tuple[Need, float]]
    satisfaction: str
    kind: BuildingKind | None = None
    # How many shares of them the player owns, and what LOT shares cost or fetch now; None for
    # what cannot be bought.
    owned: int = 0
    price: float | None = None
    # Its satisfaction last month, past 1 with bonus goods; None where it does not trade.
    percent: float | None = None
    # How the bonus goods and boosts it can do without went; `got` holds what it must get.
    bonus_got: list[Flow] = field(default_factory=list)
    # How many of the player's shares may be sold now, and the year the next held back may be.
    sellable: int = 0
    sell_from: int | None = None
    # How many shares they are in all, SHARES each; what they took in money last year (None
    # before a whole year of trade) and what they would at the pace of the last quarter.
    total: int = 0
    last_year: Takings | None = None
    forecast: Takings | None = None
    # A works' recipes, in the order it makes by them, and each written out as formulas; none
    # for a building that makes nothing from what it takes.
    recipes: list[RecipeRow] = field(default_factory=list)
    formulas: list[list[Formula]] = field(default_factory=list)
    # Whether the player keeps their part of what they make for their trains.
    reserved: bool = False
    # The share of its satisfaction each need it must have weighs, and how its satisfaction last
    # month was worked out, in words.
    weights: dict[Need, float] = field(default_factory=dict)
    explained: str = ""
    # The work they made last month of all they can; None where they make none.
    work: Flow | None = None

    @property
    def held_back(self) -> int:
        """How many of the player's shares may not be sold yet."""
        return self.owned - self.sellable

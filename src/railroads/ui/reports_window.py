"""The reports window: the company's worth each month against its target (railroads.sim.company),
the cars delivered each year, stacked by what they carried, the stations
the player had each year and the population of the whole map (railroads.sim.stats), each fuel's
price (railroads.sim.fuel_market) and what a unit of every tile's goods earns (railroads.sim.tiles).

The year under way shows as it stands so far, with today's stations and population.
"""

import bisect
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui, implot

from railroads.sim import clock
from railroads.sim.anger import Anger, cooled, cooling_year
from railroads.sim.clock import END_YEAR, MONTHS_PER_YEAR, QUARTER
from railroads.sim.company import Goal
from railroads.sim.finance import Finances
from railroads.sim.fuel_market import Fuel, FuelMarket, FuelMonth, electrified
from railroads.sim.goods import Good
from railroads.sim.stats import History
from railroads.sim.tiles import TILE_GOODS, Tile, Tiles
from railroads.ui import kit
from railroads.ui.ornate import begin_ornate, end_ornate
from railroads.ui.palette import INK
from railroads.ui.theme import (
    BRASS,
    DOT,
    GONE,
    GOOD_COLORS,
    GROWN,
    TEXT,
    TEXT_DIM,
    Rgba,
    colored,
    colour_key,
    rgba_u32,
    tip,
    window_top,
)
from railroads.words import dollars, plural

WINDOW_SIZE = (720.0, 640.0)
PLOT_HEIGHT = 180.0
BAR_WIDTH = 0.8
GOODS_COLORMAP = "Goods"
GOODS = list(Good)
MILLION = 1_000_000.0
# How far amounts right-aligned in a table stand from their cell's right edge.
CELL_MARGIN = 6.0
# The most years a plot names along its axis.
MOST_YEAR_TICKS = 10


@dataclass(frozen=True)
class Report:
    # The years with deliveries, from the first to this one, and the cars of each good in each
    # (goods by years), for the goods ever delivered.
    delivery_years: list[int]
    goods: list[Good]
    cars: np.ndarray
    # The years the population is known for, ending with this one, and the stations owned in
    # those of them since play began.
    years: list[int]
    stations: list[int]
    population: list[int]
    station_years: list[int]


def report(
    history: History, year: int, stations: int, population: int, begun: int | None = None
) -> Report:
    """What the reports show in `year`, with the stations and population standing now; the
    stations only from `begun`, the year play began, as there were none before."""
    delivered = {y: cars for y, cars in history.delivered.items() if y <= year}
    first = min(delivered, default=year)
    delivery_years = list(range(first, year + 1))
    goods = [g for g in GOODS if any(cars[g] for cars in delivered.values())]
    cars = np.array(
        [[delivered.get(y, {}).get(good, 0) for y in delivery_years] for good in goods],
        dtype=np.float64,
    ).reshape(len(goods), len(delivery_years))
    known = {y: (history.stations[y], history.population[y]) for y in history.stations if y < year}
    known[year] = (stations, population)
    years = sorted(known)
    return Report(
        delivery_years,
        goods,
        cars,
        years,
        [known[y][0] for y in years if begun is None or y >= begun],
        [known[y][1] for y in years],
        [y for y in years if begun is None or y >= begun],
    )


def by_total(shown: Report) -> list[tuple[Good, float]]:
    """The goods delivered and their cars over all the years shown, the most first."""
    totals = shown.cars.sum(axis=1).tolist()
    return sorted(zip(shown.goods, totals, strict=True), key=lambda pair: -pair[1])


def bar_part_at(shown: Report, x: float, y: float) -> tuple[int, Good | None] | None:
    """The year whose bar a point on the deliveries chart stands on, and the good whose part of
    it, stacked from the bottom in the order of Good, the point is in; no good above the bar,
    and nothing beside the bars."""
    index = round(x) - shown.delivery_years[0]
    if not 0 <= index < len(shown.delivery_years) or abs(x - round(x)) > BAR_WIDTH / 2:
        return None
    bottom = 0.0
    for good, row in zip(shown.goods, shown.cars, strict=True):
        top = bottom + row[index]
        if bottom <= y < top:
            return shown.delivery_years[index], good
        bottom = top
    return shown.delivery_years[index], None


def cars_text(cars: float) -> str:
    return f"{cars:,.0f} {plural('car', round(cars))}"


def _goods_colormap() -> implot.Colormap:
    """A colormap with every good's colour, in the order of Good, added once per plot context."""
    found = implot.get_colormap_index(GOODS_COLORMAP)
    if found != -1:
        return found
    colors = np.array([GOOD_COLORS[good] for good in GOODS], dtype=np.float32)
    return implot.add_colormap(GOODS_COLORMAP, colors, qual=True)


# The lengths the books can be shown over, in months, and what each is called.
PERIODS = {1: "Monthly", QUARTER: "Quarterly", MONTHS_PER_YEAR: "Yearly"}
# How many periods the table of money in and out shows, the one under way last.
BOOKS_SHOWN = 5
MONTH_NAMES = tuple(name[:3] for name in clock.MONTH_NAMES)
PROFIT = (0.86, 0.66, 0.32, 1.0)
LOSS = (0.92, 0.46, 0.36, 1.0)


def period_name(year: int, index: int, length: int) -> str:
    """What a period of `length` months is called: Mar 1851, Q1 1851 or 1851."""
    if length == 1:
        return f"{MONTH_NAMES[index]} {year}"
    if length == 3:
        return f"Q{index + 1} {year}"
    return str(year)


def books_rows(books: Sequence[dict[str, float]]) -> list[tuple[str, list[float]]]:
    """What money went in and out on, in each period shown, oldest first: costs first, the
    dearest over those periods at the top, then income, the biggest first."""
    rows = [(what, [period.get(what, 0.0) for period in books]) for what in set().union(*books)]
    return sorted(rows, key=lambda row: (sum(row[1]) >= 0, -abs(sum(row[1]))))


def profits(
    periods: list[tuple[int, int, dict[str, float]]], length: int
) -> tuple[list[float], list[float]]:
    """Each period's profit, placed at its start as years with months as twelfths of them."""
    starts = [year + index * length / MONTHS_PER_YEAR for year, index, _ in periods]
    return starts, [sum(books.values()) for _, _, books in periods]


def price_line(months: list[FuelMonth]) -> tuple[list[float], list[float]]:
    """A fuel's price month by month, as years with the months as twelfths of them, and prices."""
    xs, seen = [], {}
    for month in months:
        xs.append(month.year + seen.get(month.year, 0) / MONTHS_PER_YEAR)
        seen[month.year] = seen.get(month.year, 0) + 1
    return xs, [month.price for month in months]


def fuel_breakdown(fuel: Fuel, month: FuelMonth) -> list[tuple[str, str]]:
    """What moved a fuel's price in a month, as labels and values."""
    rows = [
        (
            "Price",
            f"{dollars(month.price)} a unit"
            if month.price >= 1
            else f"{dollars(month.price, cents=True)} a unit",
        ),
    ]
    if fuel == Fuel.ELECTRICITY:
        demand, supply = month.buildings + month.trains, month.network + month.natural
        rows += [
            ("Homes and factories electrified", f"{electrified(month.year):.0%}"),
            ("Wanted by them", f"{month.buildings:,.0f}"),
            ("Used by your trains", f"{month.trains:,.0f}"),
            ("Made by the map's power plants", f"{month.network:,.0f}"),
            ("Fuel those plants got", f"{month.plants_fed:.0%}"),
            ("Of it by your own plants", f"{month.own_power:,.0f}"),
            ("From the world around", f"{month.natural:,.0f}"),
            ("Demand against supply", f"{demand:,.0f} / {supply:,.0f}"),
        ]
        return rows
    demand, supply = month.buildings + month.trains, month.network + month.natural
    rows += [
        ("Wanted by buildings", f"{month.buildings:,.0f}"),
        ("Bought by your trains", f"{month.trains:,.0f}"),
        ("Handed out by your stations", f"{month.network:,.0f}"),
        ("From the world around", f"{month.natural:,.0f}"),
        ("Demand against supply", f"{demand:,.0f} / {supply:,.0f}"),
        (
            "Against the first month",
            f"x{month.pull / month.first_pull:.2f}" if month.first_pull else "-",
        ),
    ]
    return rows


def year_ticks(years: Sequence[float]) -> list[float]:
    """Where a plot over these years marks its axis: on whole years only, so no year is named
    twice, every year or every few so that no more than MOST_YEAR_TICKS are named."""
    if not years:
        return []
    first, last = math.floor(min(years)), math.ceil(max(years))
    step = (last - first) // MOST_YEAR_TICKS + 1
    return [float(year) for year in range(first, last + 1, step)]


def _begin_year_plot(
    plot_id: str,
    height: float,
    unit: str,
    years: Sequence[float],
    values: Sequence[float] | None = None,
    whole: bool = False,
) -> bool:
    """Starts a plot the window's width over the `years` it shows, fitted to them and marked by
    year_ticks; with `values` its height runs from nothing (or the lowest value below it) to a
    little over the highest, so a small change looks small, marked only at whole numbers if they
    are counts (`whole`). Whether it is drawn (then end it with implot.end_plot)."""
    if not implot.begin_plot(plot_id, (-1.0, height), implot.Flags_.no_mouse_text.value):
        return False
    flags = implot.AxisFlags_.auto_fit.value
    implot.setup_axes("", unit, flags, 0 if values is not None else flags)
    if values is not None:
        low, high = from_nothing(values)
        implot.setup_axis_limits(implot.ImAxis_.y1.value, low, high, implot.Cond_.always.value)
        if whole:
            steps = whole_ticks(high)
            implot.setup_axis_ticks(
                implot.ImAxis_.y1.value, steps, [f"{step:,.0f}" for step in steps]
            )
    ticks = year_ticks(years)
    if ticks:
        labels = [f"{tick:.0f}" for tick in ticks]
        implot.setup_axis_ticks(implot.ImAxis_.x1.value, ticks, labels)
    return True


# How far above its highest value a plot reaching up from nothing goes.
HEADROOM = 1.1


def from_nothing(values: Sequence[float]) -> tuple[float, float]:
    """The height a plot of these values spans: from nothing, or the lowest below it, to a tenth
    over the highest; one unit if they are all nothing."""
    low = min(0.0, min(values, default=0.0))
    high = max(0.0, max(values, default=0.0)) * HEADROOM
    return low, high if high > low else low + 1.0


# The most marks a plot of counts makes up its side.
MOST_COUNT_TICKS = 6


def whole_ticks(high: float) -> list[float]:
    """Where a plot of counts reaching `high` marks its side: from nothing at round steps of 1,
    2 or 5 times a power of ten, the smallest leaving no more than MOST_COUNT_TICKS marks."""
    top = math.floor(high)
    wanted = max(1.0, top / (MOST_COUNT_TICKS - 1))
    power = 10 ** math.floor(math.log10(wanted))
    step = next(m * power for m in (1, 2, 5, 10) if m * power >= wanted)
    return [float(tick) for tick in range(0, top + 1, int(step))]


def when_of(x: float, monthly: bool) -> str:
    """The month, or the year, a point along a plot's year axis stands for."""
    year = math.floor(x + 1e-6)
    if not monthly:
        return str(year)
    month = min(MONTHS_PER_YEAR - 1, round((x - year) * MONTHS_PER_YEAR))
    return f"{clock.MONTH_NAMES[month]} {year}"


def _hover_values(
    lines: Sequence[tuple[str, Sequence[float], Sequence[float]]],
    shown: Callable[[float], str],
    monthly: bool,
) -> None:
    """While the mouse is over the plot begun last, a tooltip with when it points at and each
    line's value then: the last point at or before it."""
    if not implot.is_plot_hovered():
        return
    x = implot.get_plot_mouse_pos().x
    found = []
    when = None
    for name, xs, ys in lines:
        at = bisect.bisect_right(list(xs), x + 1e-6) - 1
        if at < 0:
            continue
        when = when or when_of(xs[at], monthly)
        found.append(f"{name}: {shown(ys[at])}" if name else shown(ys[at]))
    if when is None:
        return
    imgui.begin_tooltip()
    imgui.text(when)
    for line in found:
        imgui.text_disabled(line)
    imgui.end_tooltip()


def _hover_deliveries(shown: Report) -> None:
    """While the mouse is over a bar of the deliveries chart, its year, the cars of the good it
    points at, edged on the bar, and the year's cars in all."""
    if not implot.is_plot_hovered():
        return
    mouse = implot.get_plot_mouse_pos()
    found = bar_part_at(shown, mouse.x, mouse.y)
    if found is None:
        return
    year, good = found
    index = shown.delivery_years.index(year)
    if good is not None:
        row = shown.goods.index(good)
        cars = shown.cars[row, index]
        bottom = shown.cars[:row, index].sum()
        implot.push_plot_clip_rect()
        implot.get_plot_draw_list().add_rect(
            implot.plot_to_pixels(year - BAR_WIDTH / 2, bottom + cars),
            implot.plot_to_pixels(year + BAR_WIDTH / 2, bottom),
            rgba_u32(INK),
            thickness=2.0,
        )
        implot.pop_plot_clip_rect()
    imgui.begin_tooltip()
    imgui.text(str(year))
    if good is not None:
        imgui.text(f"{good.value.capitalize()}: {cars_text(cars)}")
    imgui.text_disabled(f"{cars_text(shown.cars[:, index].sum())} in all")
    imgui.end_tooltip()


def _draw_fuel(market: FuelMarket) -> None:
    """Each fuel's price over the years, what moved it last month, and what the trains bought of
    it this month."""
    opened = [fuel for fuel in Fuel if market.history[fuel]]
    if not opened:
        imgui.text_disabled("Fuel prices start after the first month")
        return
    imgui.text("Fuel prices, a unit")
    lines = {fuel: price_line(market.history[fuel]) for fuel in opened}
    years = [x for xs, _ in lines.values() for x in xs]
    prices = [y for _, ys in lines.values() for y in ys]
    if _begin_year_plot("##fuel prices", PLOT_HEIGHT * 1.4, "$", years, prices):
        for fuel, (xs, ys) in lines.items():
            implot.plot_line(
                fuel.value.capitalize(),
                np.array(xs, dtype=np.float64),
                np.array(ys, dtype=np.float64),
            )
        named = [(fuel.value, xs, ys) for fuel, (xs, ys) in lines.items()]
        _hover_values(named, dollars_and_cents, monthly=True)
        implot.end_plot()
    for fuel in opened:
        imgui.separator_text(fuel.value.capitalize())
        last = market.history[fuel][-1]
        bought = [
            (
                "Your trains this month",
                f"{market.bought(fuel):,.0f} for {dollars(market.spent[fuel])}",
            ),
            (
                "Of it at the market price"
                if fuel == Fuel.ELECTRICITY
                else "Of it from your stations",
                f"{market.from_stations[fuel]:,.0f}",
            ),
            ("Your trains last month", f"{market.last_bought[fuel]:,.0f}"),
        ]
        if imgui.begin_table(f"fuel {fuel.name}", 2):
            for label, value in [*fuel_breakdown(fuel, last), *bought]:
                imgui.table_next_row()
                imgui.table_next_column()
                imgui.text_disabled(label)
                imgui.table_next_column()
                imgui.text(value)
            imgui.end_table()


def tile_price_line(tiles: Tiles, tile: Tile) -> tuple[list[float], list[float]]:
    """What a unit of a tile's goods earned each year it was on the boards, as a share of its
    base price."""
    xs, ys = [], []
    for year, boards in sorted(tiles.years.items()):
        if tile in boards.made:
            xs.append(float(year))
            ys.append(100.0 * boards.price(TILE_GOODS[tile][0]))
    return xs, ys


def price_rows(tiles: Tiles, year: int) -> list[tuple[str, str, str, str]]:
    """Every tile on the boards in a year, the cheapest first: its name, what a unit of its goods
    earns as a share of its base price, and its supply and demand levels."""
    boards = tiles.of_year(year)
    rows = sorted(boards.supply, key=lambda tile: boards.price(TILE_GOODS[tile][0]))
    return [
        (
            tile.value.capitalize(),
            f"{boards.price(TILE_GOODS[tile][0]):.0%}",
            str(boards.supply[tile]),
            str(boards.demand[tile]),
        )
        for tile in rows
    ]


def _draw_prices(tiles: Tiles, year: int) -> None:
    """What every tile's goods earned over the years against their base prices, and the boards
    now."""
    imgui.text_wrapped(
        "What a unit of every tile's goods earns against its base price: less the higher its "
        "supply, more the higher its demand. Prices change only as tiles go up, on 1 January."
    )
    lines = {tile: tile_price_line(tiles, tile) for tile in tiles.of_year(year).supply}
    years = [x for xs, _ in lines.values() for x in xs]
    prices = [y for _, ys in lines.values() for y in ys]
    if _begin_year_plot("##prices", PLOT_HEIGHT * 1.6, "%", years, prices):
        implot.setup_legend(implot.Location_.east.value, implot.LegendFlags_.outside.value)
        for tile, (xs, ys) in lines.items():
            implot.plot_line(
                tile.value.capitalize(),
                np.array(xs, dtype=np.float64),
                np.array(ys, dtype=np.float64),
            )
        named = [(tile.value, xs, ys) for tile, (xs, ys) in lines.items()]
        _hover_values(named, lambda value: f"{value:.0f}%", monthly=False)
        implot.end_plot()
    flags = imgui.TableFlags_.row_bg.value
    if imgui.begin_table("prices", 4, flags):
        for heading in ("Tile", "Price", "Supply", "Demand"):
            imgui.table_setup_column(heading)
        imgui.table_headers_row()
        for row in price_rows(tiles, year):
            imgui.table_next_row()
            for value in row:
                imgui.table_next_column()
                imgui.text(value)
        imgui.end_table()


def worth_line(goal: Goal) -> tuple[list[float], list[float]]:
    """The company's worth at the start of each month, by the year and the part of it gone."""
    return [year + month / MONTHS_PER_YEAR for year, month, _ in goal.values], [
        v for _, _, v in goal.values
    ]


def _draw_worth(goal: Goal) -> None:
    """The company's worth each month against its target, in millions, or in thousands while it
    is worth less than a million; the chart fits the worth, the target showing once it is
    near."""
    imgui.text("Company worth")
    imgui.same_line()
    imgui.text_disabled(f"target {dollars(goal.target)} on 1 January {END_YEAR}")
    tip(f"The {goal.difficulty.value.lower()} target: the green line")
    if not goal.values:
        imgui.text_disabled("Shown from the start of the next month")
        return
    xs, ys = worth_line(goal)
    scale, unit = worth_unit(ys)
    if not _begin_year_plot("##worth", PLOT_HEIGHT, unit, xs, [y / scale for y in ys]):
        return
    implot.setup_axis_format(implot.ImAxis_.y1.value, "%g")
    spec = implot.Spec(flags=implot.ItemFlags_.no_legend.value)
    worth = np.array(ys, dtype=np.float64) / scale
    implot.plot_line("Worth", np.array(xs, dtype=np.float64), worth, spec)
    implot.plot_line(
        "Target",
        np.array([xs[0], max(xs[-1], END_YEAR)], dtype=np.float64),
        np.array([goal.target, goal.target], dtype=np.float64) / scale,
        implot.Spec(
            line_color=imgui.ImVec4(*GROWN),
            flags=implot.ItemFlags_.no_legend.value | implot.ItemFlags_.no_fit.value,
        ),
    )
    _hover_values([("", xs, ys)], dollars, monthly=True)
    implot.end_plot()


def _right_aligned(text: str, colour: Rgba) -> None:
    """Text in a colour against the right edge of its table cell, so amounts line up, clear of
    the table's edge by CELL_MARGIN."""
    room = imgui.get_content_region_avail().x - CELL_MARGIN
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + room - imgui.calc_text_size(text).x)
    colored(colour, text)


def dollars_and_cents(amount: float) -> str:
    return f"${amount:,.2f}"


def worth_unit(values: list[float]) -> tuple[float, str]:
    """What the worth chart divides its values by, and its axis label: millions, or thousands
    while every value is under a million."""
    if max((abs(value) for value in values), default=0.0) < MILLION:
        return 1000.0, "$ thousand"
    return MILLION, "$ million"


def anger_lines(anger: Anger, year: int) -> list[str]:
    """What the reports say about people's anger with the company (railroads.sim.anger)."""
    if not anger.value:
        return ["Anger 0", "moving a building aside costs its plain price"]
    later = cooling_year(year + 1)
    text = (
        f"moving a building aside costs {anger.surcharge:g} times its price{DOT}falls to "
        f"{cooled(anger.value)} on 1 January {later}"
    )
    return [f"Anger {anger.value}", text]


def _draw_anger(anger: Anger, year: int) -> None:
    title, text = anger_lines(anger, year)
    imgui.text(f"{fa.ICON_FA_FROWN}  {title}")
    tip("People's anger with your company, raised by every building of theirs it moves aside")
    imgui.same_line()
    imgui.push_text_wrap_pos(0.0)
    imgui.text_disabled(text)
    imgui.pop_text_wrap_pos()
    imgui.spacing()


class ReportsWindow:
    def __init__(self) -> None:
        self.open = False
        # How many months the books are shown over: 1, 3 or 12.
        self.period = MONTHS_PER_YEAR

    def _draw_books(self, finances: Finances, year: int) -> None:
        """Buttons to show the books by month, quarter or year; a table of what money went in
        and out on, in the last BOOKS_SHOWN periods up to this one so far; and each period's
        profit."""
        for length, name in PERIODS.items():
            if length != 1:
                imgui.same_line()
            if imgui.radio_button(name, self.period == length):
                self.period = length
        periods = finances.periods(self.period, year)
        shown = periods[-BOOKS_SHOWN:]
        imgui.text("Money in and out")
        rows = books_rows([books for _, _, books in shown])
        if rows and imgui.begin_table("books", len(shown) + 1, imgui.TableFlags_.row_bg.value):
            imgui.table_setup_column("")
            for _ in shown:
                imgui.table_setup_column("")
            imgui.table_next_row(imgui.TableRowFlags_.headers.value)
            imgui.table_next_column()
            for index, (start, part, _) in enumerate(shown):
                name = period_name(start, part, self.period)
                imgui.table_next_column()
                _right_aligned(f"{name} so far" if index == len(shown) - 1 else name, TEXT_DIM)
            for what, amounts in rows:
                imgui.table_next_row()
                imgui.table_next_column()
                imgui.text(what.capitalize())
                for amount in amounts:
                    imgui.table_next_column()
                    if amount:
                        _right_aligned(dollars(amount), GROWN if amount > 0 else TEXT)
            imgui.table_next_row()
            imgui.table_next_column()
            colored(BRASS, "Profit")
            for _, _, books in shown:
                imgui.table_next_column()
                profit = sum(books.values())
                _right_aligned(dollars(profit), BRASS if profit >= 0 else GONE)
            imgui.end_table()
        else:
            imgui.text_disabled("Nothing yet")
        imgui.spacing()
        self._draw_profits(periods)

    def _draw_profits(self, periods: list[tuple[int, int, dict[str, float]]]) -> None:
        """Each period's profit as a bar, brass above nothing and red below."""
        imgui.text(f"Profit, {PERIODS[self.period].lower()}")
        starts, amounts = profits(periods, self.period)
        if not _begin_year_plot("##profit", PLOT_HEIGHT, "$", starts):
            return
        xs = np.array(starts, dtype=np.float64) + self.period / 24
        ys = np.array(amounts, dtype=np.float64)
        width = self.period / MONTHS_PER_YEAR * BAR_WIDTH
        for name, colour, shown in (
            ("Profit", PROFIT, np.where(ys >= 0, ys, 0.0)),
            ("Loss", LOSS, np.where(ys < 0, ys, 0.0)),
        ):
            implot.plot_bars(
                name,
                xs,
                shown,
                width,
                implot.Spec(
                    fill_color=imgui.ImVec4(*colour), flags=implot.ItemFlags_.no_legend.value
                ),
            )
        implot.end_plot()

    def draw(
        self,
        history: History,
        year: int,
        stations: int,
        population: int,
        begun: int | None = None,
        finances: Finances | None = None,
        fuel: FuelMarket | None = None,
        goal: Goal | None = None,
        tiles: Tiles | None = None,
        anger: Anger | None = None,
    ) -> None:
        if not self.open:
            return
        imgui.set_next_window_pos((60.0, window_top()), imgui.Cond_.first_use_ever.value)
        imgui.set_next_window_size(WINDOW_SIZE, imgui.Cond_.first_use_ever.value)
        expanded, self.open = begin_ornate(f"{fa.ICON_FA_CHART_BAR}  Reports###Reports")
        if expanded and imgui.begin_tab_bar("reports"):
            if imgui.begin_tab_item("Overview")[0]:
                shown = report(history, year, stations, population, begun)
                if goal is not None:
                    _draw_worth(goal)
                if anger is not None:
                    _draw_anger(anger, year)
                if finances is not None:
                    self._draw_books(finances, year)
                self._draw_deliveries(shown)
                self._draw_line(
                    "Stations owned", "stations", shown.station_years, shown.stations, "stations"
                )
                self._draw_line("Population", "population", shown.years, shown.population, "people")
                imgui.end_tab_item()
            if fuel is not None and imgui.begin_tab_item("Fuel")[0]:
                _draw_fuel(fuel)
                imgui.end_tab_item()
            if tiles is not None and imgui.begin_tab_item("Prices")[0]:
                _draw_prices(tiles, year)
                imgui.end_tab_item()
            imgui.end_tab_bar()
        end_ornate()

    def _draw_deliveries(self, shown: Report) -> None:
        imgui.text("Cars delivered, by what they carried")
        imgui.same_line()
        kit.help_mark(
            "Every good trains delivered, the most cars in all first. Point at a bar to see "
            "the good and its cars that year."
        )
        if not shown.goods:
            imgui.text_disabled("No car has delivered anything yet.")
            imgui.spacing()
            return
        if _begin_year_plot("##deliveries", PLOT_HEIGHT * 1.4, "cars", shown.delivery_years):
            implot.push_colormap(_goods_colormap())
            # Each good keeps its own colour by drawing every good, those never delivered
            # nothing; the key below names them.
            rows = {good: row for good, row in zip(shown.goods, shown.cars, strict=True)}
            empty = np.zeros(len(shown.delivery_years))
            implot.plot_bar_groups(
                [f"##{good.name}" for good in GOODS],
                np.concatenate([rows.get(good, empty) for good in GOODS]),
                group_size=BAR_WIDTH,
                shift=shown.delivery_years[0],
                spec=implot.Spec(flags=implot.BarGroupsFlags_.stacked.value),
            )
            implot.pop_colormap()
            _hover_deliveries(shown)
            implot.end_plot()
        colour_key(
            [
                (GOOD_COLORS[good], good.value.capitalize(), f"{cars:,.0f}")
                for good, cars in by_total(shown)
            ],
            imgui.get_content_region_avail().x,
        )
        imgui.spacing()

    def _draw_line(
        self, title: str, key: str, years: list[int], values: list[int], unit: str
    ) -> None:
        imgui.text(title)
        if not _begin_year_plot(f"##{key}", PLOT_HEIGHT, "", years, values, whole=True):
            return
        xs = np.array(years, dtype=np.float64)
        ys = np.array(values, dtype=np.float64)
        implot.plot_stairs(title, xs, ys, implot.Spec(flags=implot.ItemFlags_.no_legend.value))
        _hover_values([("", years, values)], lambda value: f"{value:,.0f} {unit}", monthly=False)
        implot.end_plot()

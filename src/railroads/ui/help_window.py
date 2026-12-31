"""The help window: every building with what it makes and wants in a month and how rare it is,
every good with what it earns, who makes and wants it and what a car of it holds and is worth,
every engine with what it can do, when and with which supply level it is sold, the real engine it is
drawn after and its story, what each kind of engine and each fuel is for, how towns work, the target
set for the company and going bankrupt, and why a game starts on a small part of its place."""

from dataclasses import dataclass

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.catalogue import (
    BuildingHelp,
    EngineHelp,
    building_help,
    engine_figures,
    engine_help,
    good_help,
    running_cost,
)
from railroads.land import NOVELTY_SHARE, TOP_UP_SHARE
from railroads.sim.clock import END_YEAR, HISTORY_START
from railroads.sim.company import (
    BANKRUPT_MONTHS,
    BOOK_SHARE,
    PRICE_FACTORS,
    TARGETS,
    Difficulty,
)
from railroads.sim.constructions import PORT_KINDS, BuildingKind
from railroads.sim.finance import CAR_GENERATION_STEPS, CAR_PLACE_PRICE, CAR_PLACES, CAR_TRIP_PRICE
from railroads.sim.goods import (
    FREIGHT_SHARE,
    MERGED_MAKES,
    MIX_MOST,
    RANK_WEIGHT_REST,
    RANK_WEIGHTS,
    Good,
    Need,
    merged_works,
)
from railroads.sim.lots import AROUND, FIRST_FOR_SALE, START_CELLS, START_LOTS, land_price
from railroads.sim.ports import (
    DRAW_RADIUS,
    SHIP_WAGONS,
    SHIPS,
    TIER_GOODS,
    TIER_VALUES,
    Tier,
    monthly,
)
from railroads.sim.railway import MIXED_CARS_ERA, TRANSIT_PAY, Railway
from railroads.sim.rarity import WEIGHT_TARGETS
from railroads.sim.tilemap import START_SHARE
from railroads.sim.trains import GENERATIONS
from railroads.ui import kit
from railroads.ui.demand_view import freight_now, pay_text
from railroads.ui.engine_guide import ENGINES_HELP, FUELS_HELP, KINDS_HELP
from railroads.ui.loading_guide import LOADING_GUIDE, MIXED_LIMITS
from railroads.ui.ornate import begin_ornate, end_ornate, section
from railroads.ui.port_window import tier_dot
from railroads.ui.search import goods_of
from railroads.ui.theme import (
    BRASS,
    LIST_TABLE_FLAGS,
    TEXT,
    building_name,
    color_u32,
    colored,
    good_amount,
    good_icon,
    rarity_rgba,
    tip,
    window_size,
    window_top,
)
from railroads.words import counted, dollars, share_of, times, tonnes_text

WINDOW_SIZE = (860.0, 600.0)


TOWNS_HELP = (
    (
        "Homes, shops, works, churches and the like make towns, each shown in its own colour on the"
        " Towns lens above the minimap. When one goes up, it and every one next to it take the"
        " colour sending the most passengers among them; one with no coloured neighbour starts a"
        " new town. Any other town with a building there joins that colour whole, so towns that"
        " grow into each other merge."
    ),
    (
        "Fields, orchards, herds, woods, mines, wells and fisheries never join two towns. Right"
        " beside a town they belong to it, further off to none, and a station among them alone has"
        " no town: its passengers and mail travel to any other station."
    ),
    (
        "A station takes the colour of the town around it when it is built and again every year;"
        " its window shows the colour and any other station of yours in that town."
    ),
    (
        "Passengers and mail only board for a stop in another town, so two stations in one town"
        " earn nothing carrying them to each other. A train waiting for a full load doesn't wait for"
        " them either."
    ),
)
GOAL_HELP = (
    (
        "Your company is worth its cash, less any debt, plus the shares you own at what they"
        f" would fetch today, plus {BOOK_SHARE:.0%} of what your stations, with their levels,"
        " and storage, your track and your trains would cost today. The top bar shows it against"
        " your target, with what it is made of on hover, and the Reports window charts it every"
        " month."
    ),
    (
        f"The new game page sets the target for 1 January {END_YEAR}: Easy"
        f" {dollars(TARGETS[Difficulty.EASY])}, Normal {dollars(TARGETS[Difficulty.NORMAL])} or"
        f" Hard {dollars(TARGETS[Difficulty.HARD])}. The game tells you when your company is"
        f" first worth that much, and on 1 January {END_YEAR} whether it still is. Play goes on"
        " after that. The difficulty also sets what goods pay all game: Normal the prices on the"
        f" boards, Easy {PRICE_FACTORS[Difficulty.EASY]:g} times them and Hard"
        f" {PRICE_FACTORS[Difficulty.HARD]:g} times."
    ),
    (
        "Upkeep is charged whatever the cash, so it can go below nothing. The moment it does, the"
        " game warns you, and the top bar counts down the months left. If"
        f" {BANKRUPT_MONTHS} months in a row begin with the cash below nothing, the company goes"
        " bankrupt and the game ends; a month begun above nothing starts the count again."
    ),
)
MAP_HELP = (
    (
        f"A game starts on a honeycomb of {counted(len(START_LOTS))} big hexagons, or lots,"
        f" {START_CELLS:,} hexes about 200 km across on every map: one lot in the middle and"
        f" {counted(len(AROUND))} around it, each about 80 km across. Each map starts where its"
        " place is most worth playing, such as round Kraków on Poland, from the uplands to the"
        " Tatras. A random place in the world starts on"
        f" {share_of(START_SHARE)} of its land, in its middle."
    ),
    (
        "The new game page sorts the maps by how hard they are to build on, Balanced, Hard and"
        " Extreme."
    ),
    (
        f"Every hex of the map grows every month, from the year {HISTORY_START} before play and"
        " all through it, so the time to set up a new game and to run each month grows with the"
        " map: twice the land takes about twice as long. That is why a game starts on a small"
        " part of its place: Poland's towns grow to 1850 in about 3.5 seconds on a fast computer,"
        " and a month takes about 27 ms. In the browser both take about twice as long."
    ),
    (
        "The land around it can be bought a lot at a time, each"
        f" {share_of(1 / len(START_LOTS))} of the land a game starts on. Any lot sharing a side"
        f" with yours is for sale, {counted(FIRST_FOR_SALE)} at the start: past the"
        " map's edge it shows its rivers, forests and mountains, without the buildings, behind a"
        f" chain and a padlock with its price. The first costs {dollars(land_price(0))} and each"
        f" after it the next Fibonacci number of thousands: {dollars(land_price(1))},"
        f" {dollars(land_price(2))} and so on."
    ),
    (
        f"Click a lot and confirm to buy it. It then grows on its own from {HISTORY_START} to this"
        " year, as the rest of the map did, while the waiting screen shows, and the view opens on it. It"
        f" gets only {share_of(TOP_UP_SHARE)} of the buildings every map is sure to have, picked at"
        " random, and each one-off building the game hasn't got yet comes up there at"
        f" {share_of(NOVELTY_SHARE)} of the"
        " chance it had over the years played, at most. Each lot bought makes a month a few"
        " milliseconds longer."
    ),
)
PORTS_HELP = (
    (
        "A port gives and takes goods of its own, drawn when it goes up. Every good it can draw"
        " has a tier, shown by the colour of its dot, and every tier a worth a month: a port gives"
        " or takes as many units of a good a month as its tier's worth buys at the good's price,"
        " more as the good's supply grows."
    ),
    (
        "An ordinary port draws a common or rare good it gives, one made within"
        f" {DRAW_RADIUS} cells of it only a little or not at all, and one it takes that is made"
        " there. Two ports in a neighbourhood merge into a big port with all their goods and one"
        " more epic or legendary good it gives; two big ports into a mega port, with one more,"
        " whose owner may pick a good of any tier for it to give as well."
    ),
    (
        "A port you control ships goods to another port you control, any good of any tier:"
        f" a port {SHIPS[BuildingKind.PORT]}, a big port {SHIPS[BuildingKind.BIG_PORT]}, a mega"
        f" port {SHIPS[BuildingKind.MEGA_PORT]}. It buys the good from trains into its store, and"
        f" every month a ship carries {SHIP_WAGONS} wagons of it to the other port, free, which"
        " gives it to trains. Ports that merge keep what they ship and hold, and your biggest"
        " stake in any of them. Right click a port to see its goods, pick and ship."
    ),
)
PORT_GOOD_WIDTH = 110.0
CARS_NOTE = (
    "How many units of a good one car holds, generation by generation of wagons, and what it is"
    " worth full at today's market price. A new era of the supply and demand boards brings the"
    " next generation, and an engine pulls cars up to the generation its row on the Engines tab"
    " gives. Compare goods by what a car of them is worth, not only by the price of a unit."
    f" Every car costs {dollars(CAR_TRIP_PRICE)} each time its train leaves a stop, loaded or"
    f" not, but not a stop only for fuel, times {', '.join(f'{step:g}' for step in CAR_GENERATION_STEPS)} for generations 1"
    f" to {len(CAR_GENERATION_STEPS)}, and {dollars(CAR_PLACE_PRICE)} more for every"
    f" {CAR_PLACES} units it holds. From era {MIXED_CARS_ERA} a car can take whichever of up to"
    f" {MIX_MOST} goods of any kinds pays best. {MIXED_LIMITS}"
)
RARITY_HELP = (
    (
        "Every kind of building has a rarity, the colour its name is written in: green common,"
        " blue rare, purple epic and gold legendary, the colours of rarity everywhere in the game."
        " It says how many of the kind stand on a typical map: commons by the hundred, legendary"
        " ones a handful, and one-off buildings once at most."
    ),
    (
        "A building is weighed by what it gives against what it takes, in doublings: how many"
        " more units a works makes, how much more they are worth, how few cars they fill, how"
        " big its trade is and how many kinds of goods it must be brought. The rarer it is, the"
        " more doublings it aims at: "
        + ", ".join(f"{tier.value} {target:g}" for tier, target in WEIGHT_TARGETS.items())
        + ". So a multiplier such as a bakery earns a little more than it takes, and a"
        " concentrator such as a distillery about three times as much."
    ),
    (
        "Each supply level puts up buildings on the map, drawn by the odds its card shows on its"
        " (?). What can't come up on this map leaves its odds to the rest, and what has newly"
        " opened comes up for sure. Big and mega works are as rare as the works they grew from."
    ),
)
BUILDINGS_NOTE = (
    "What a building must get counts towards its satisfaction by how much it matters to it:"
    " its needs in order weigh "
    + ", ".join(f"{weight:g}" for weight in RANK_WEIGHTS)
    + f" and each one after them {RANK_WEIGHT_REST:g}; bonus goods can lift it above 100%."
    " Homes want twice what they must have, the second half a bonus. Works merge as they"
    f" gather: {merged_works(1)} works of a kind become a big one, making"
    f" {MERGED_MAKES[0]:g} times as much as one, and"
    f" {merged_works(2) // merged_works(1)} big ones a mega one, making"
    f" {MERGED_MAKES[1]:g} times as much."
    " Right click a building on the map to see what it traded last month: red lines come from"
    " every place that brought it something, or whose goods a works still had in stock, green ones"
    " go to every place that took what it made."
)


def _engine_lines() -> str:
    """Which supply tile opens which lines of engines, from the engines themselves."""
    lines: dict[str, list[str]] = {}
    for row in engine_help():
        tile = row.opened_by.split(" supply level")[0]
        line = f"{row.engine.kind.value} {row.engine.power.value}"
        if line not in lines.setdefault(tile, []):
            lines[tile].append(line)
    return "; ".join(f"{tile}: {', '.join(kinds)}" for tile, kinds in lines.items())


ENGINES_NOTE = (
    "An engine is sold once its supply tile reaches its level on the supply and demand boards (Y),"
    f" and stays for sale. {_engine_lines().capitalize()}. Engines are real ones, linked to their"
    " Wikipedia pages."
)
GOODS_NOTE = (
    f"A good's freight is what carrying a unit of it earns: {FREIGHT_SHARE:.0%} of its market"
    " price, paid for everything your stations hand out, what trains brought and what they"
    " gathered; buildings take only what they are short of. Passengers and mail pay their freight"
    " up to as many as the buildings around a stop want: what they send a month and what was"
    " left of that over the two months before. Cattle pay"
    f" {times(TRANSIT_PAY[Good.CATTLE])} the usual freight, as the table counts, for live animals"
    " are hard to haul. Prices are today's and change as the supply and demand boards do. What your own buildings put into your stations is"
    " sold to them at the market price, and goes first to a train of yours waiting there to load"
    " it. A building you control can reserve its goods for your trains in its Shares drawer."
)


@dataclass
class HelpWindow:
    open: bool = False
    query: str = ""

    def draw(self, railway: Railway) -> None:
        """Draws the window, the goods at the prices of `railway`'s day."""
        if not self.open:
            return
        display = imgui.get_io().display_size
        imgui.set_next_window_pos(
            (display.x / 2, window_top()), imgui.Cond_.first_use_ever.value, (0.5, 0.0)
        )
        imgui.set_next_window_size(window_size(WINDOW_SIZE), imgui.Cond_.first_use_ever.value)
        title = f"{fa.ICON_FA_QUESTION_CIRCLE}  Buildings, goods and engines###help"
        expanded, self.open = begin_ornate(title)
        if expanded:
            imgui.set_next_item_width(-1)
            hint = f"{fa.ICON_FA_SEARCH}  Filter by building, good or engine"
            _, self.query = imgui.input_text_with_hint("##help filter", hint, self.query)
            if imgui.begin_tab_bar("help tabs"):
                if imgui.begin_tab_item("Buildings")[0]:
                    self._draw_buildings()
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Rarity")[0]:
                    self._draw_rarity()
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Goods")[0]:
                    self._draw_goods(railway)
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Cars")[0]:
                    self._draw_cars(railway)
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Loading cars")[0]:
                    _draw_guide(LOADING_GUIDE)
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Engines")[0]:
                    self._draw_engines()
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Kinds of trains")[0]:
                    self._draw_kinds()
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Ports")[0]:
                    self._draw_ports()
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Towns")[0]:
                    _draw_paragraphs(TOWNS_HELP)
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Goal")[0]:
                    _draw_paragraphs(GOAL_HELP)
                    imgui.end_tab_item()
                if imgui.begin_tab_item("Map")[0]:
                    _draw_paragraphs(MAP_HELP)
                    imgui.end_tab_item()
                imgui.end_tab_bar()
        end_ornate()

    def _shown(self, *names: str) -> bool:
        words = self.query.lower().split()
        return all(any(word in name.lower() for name in names) for word in words)

    def _draw_buildings(self) -> None:
        imgui.text_wrapped(BUILDINGS_NOTE)
        if not imgui.begin_table("all buildings", 6, LIST_TABLE_FLAGS):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        imgui.table_setup_column("Building")
        imgui.table_setup_column("Makes a month", imgui.TableColumnFlags_.width_stretch.value, 1.0)
        imgui.table_setup_column("Wants a month", imgui.TableColumnFlags_.width_stretch.value, 1.6)
        imgui.table_setup_column("Travellers")
        imgui.table_setup_column("Space")
        imgui.table_setup_column("Opens")
        imgui.table_headers_row()
        group = None
        for row in building_help():
            if not self._shown(row.kind.value, *goods_of(row.kind)):
                continue
            if row.group != group:
                group = row.group
                imgui.table_next_row()
                imgui.table_next_column()
                colored(BRASS, group.value.capitalize())
            imgui.table_next_row()
            imgui.table_next_column()
            building_name(row.kind)
            imgui.table_next_column()
            _draw_makes(row)
            imgui.table_next_column()
            _draw_wants(row)
            imgui.table_next_column()
            imgui.text(f"{row.travellers:,g}" if row.travellers else "-")
            imgui.table_next_column()
            imgui.text(f"{row.space}/6")
            imgui.table_next_column()
            imgui.text(row.since or "always")
        imgui.end_table()

    def _draw_goods(self, railway: Railway) -> None:
        imgui.text_wrapped(GOODS_NOTE)
        if not imgui.begin_table("all goods", 6, LIST_TABLE_FLAGS):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        imgui.table_setup_column("Good")
        imgui.table_setup_column("Market price")
        imgui.table_setup_column("Freight")
        imgui.table_setup_column("Appears")
        imgui.table_setup_column("Made by", imgui.TableColumnFlags_.width_stretch.value, 1.0)
        imgui.table_setup_column("Wanted by", imgui.TableColumnFlags_.width_stretch.value, 1.4)
        imgui.table_headers_row()
        for row in good_help():
            if not self._shown(row.good.value, *row.made_by, *row.wanted_by):
                continue
            imgui.table_next_row()
            imgui.table_next_column()
            good_icon(row.good, column=True)
            imgui.same_line(0, 6)
            imgui.text(row.good.value)
            imgui.table_next_column()
            imgui.text(pay_text(railway.market_price(row.good)))
            imgui.table_next_column()
            imgui.text(pay_text(freight_now(railway, row.good)))
            imgui.table_next_column()
            imgui.text(row.since or "always")
            imgui.table_next_column()
            imgui.text_wrapped(", ".join(row.made_by) or _NO_MAKER.get(row.good, "-"))
            imgui.table_next_column()
            imgui.text_wrapped(", ".join(row.wanted_by) or _NO_BUYER.get(row.good, "-"))
        imgui.end_table()

    def _draw_rarity(self) -> None:
        _draw_paragraphs(RARITY_HELP)
        if not imgui.begin_table("building rarity", 4, LIST_TABLE_FLAGS):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        imgui.table_setup_column("Building", imgui.TableColumnFlags_.width_stretch.value, 1.0)
        imgui.table_setup_column("Rarity")
        imgui.table_setup_column("Aims at")
        imgui.table_setup_column(
            "Draws and keeps away as", imgui.TableColumnFlags_.width_stretch.value, 0.6
        )
        imgui.table_headers_row()
        order = list(Tier)
        rows = sorted(building_help(), key=lambda row: (order.index(row.rarity), row.kind.value))
        for row in rows:
            if not self._shown(row.kind.value, row.rarity.value, *goods_of(row.kind)):
                continue
            imgui.table_next_row()
            imgui.table_next_column()
            building_name(row.kind)
            imgui.table_next_column()
            colored(rarity_rgba(row.rarity), row.rarity.value.capitalize())
            imgui.table_next_column()
            target = WEIGHT_TARGETS[row.rarity]
            imgui.text(f"{target:g} doubling{'' if target == 1 else 's'}")
            imgui.table_next_column()
            imgui.text(row.group.value)
        imgui.end_table()

    def _draw_cars(self, railway: Railway) -> None:
        imgui.text_wrapped(CARS_NOTE)
        if not imgui.begin_table("goods by car", 2 + GENERATIONS, LIST_TABLE_FLAGS):
            return
        imgui.table_setup_scroll_freeze(1, 1)
        imgui.table_setup_column("Good")
        imgui.table_setup_column("A unit")
        for generation in range(1, GENERATIONS + 1):
            imgui.table_setup_column(f"Gen {generation}")
        imgui.table_headers_row()
        for row in good_help():
            if not self._shown(row.good.value):
                continue
            imgui.table_next_row()
            imgui.table_next_column()
            good_icon(row.good, column=True)
            imgui.same_line(0, 6)
            imgui.text(row.good.value)
            imgui.table_next_column()
            price = railway.market_price(row.good)
            imgui.text(pay_text(price))
            imgui.text_disabled(f"{pay_text(freight_now(railway, row.good))} freight")
            for size in row.car_sizes:
                imgui.table_next_column()
                if not size:
                    imgui.text_disabled("-")
                    continue
                imgui.text(f"{size:,g} units")
                imgui.text_disabled(dollars(price * size))
        imgui.end_table()

    def _draw_ports(self) -> None:
        _draw_paragraphs(PORTS_HELP)
        if not imgui.begin_table("port tiers", 3, LIST_TABLE_FLAGS):
            return
        imgui.table_setup_column("Tier")
        imgui.table_setup_column("Worth a month")
        imgui.table_setup_column(
            "Goods, units a month", imgui.TableColumnFlags_.width_stretch.value
        )
        imgui.table_headers_row()
        for tier, goods in TIER_GOODS.items():
            shown = [good for good in goods if self._shown(good.value, tier.value)]
            if not shown:
                continue
            imgui.table_next_row()
            imgui.table_next_column()
            tier_dot(tier)
            imgui.same_line()
            imgui.text(tier.value.title())
            imgui.table_next_column()
            imgui.text(dollars(TIER_VALUES[tier]))
            imgui.table_next_column()
            for index, good in enumerate(shown):
                if index and imgui.get_content_region_avail().x > PORT_GOOD_WIDTH:
                    imgui.same_line(0, 10)
                good_amount(good, f"{monthly(good, tier):,.4g}")
        imgui.end_table()

    def _draw_engines(self) -> None:
        imgui.text_wrapped(ENGINES_NOTE)
        if not imgui.begin_table("all engines", len(ENGINE_CELLS), LIST_TABLE_FLAGS):
            return
        imgui.table_setup_scroll_freeze(0, 1)
        imgui.table_setup_column("Engine")
        imgui.table_setup_column("Built")
        imgui.table_setup_column("Speed")
        imgui.table_setup_column("Cars")
        imgui.table_setup_column("Pulls at most")
        imgui.table_setup_column("Price")
        imgui.table_setup_column("Fuel and range")
        imgui.table_setup_column("Read more")
        imgui.table_headers_row()
        for row in engine_help():
            names = (row.engine.title, row.engine.kind.value, row.engine.power.value)
            if not self._shown(*names, *(name for name, _ in row.origins)):
                continue
            imgui.table_next_row()
            left = foot = 0.0
            for draw in ENGINE_CELLS:
                imgui.table_next_column()
                if not foot:
                    left = imgui.get_cursor_screen_pos().x
                draw(row)
                foot = max(foot, imgui.get_cursor_screen_pos().y)
            right = imgui.get_cursor_screen_pos().x + imgui.get_content_region_avail().x
            imgui.table_set_column_index(0)
            story = f"For sale from {row.opened_by}. {row.story}"
            _draw_across(story, (left, foot), right - left)
        imgui.end_table()

    def _draw_kinds(self) -> None:
        for title, parts in (
            ("What each kind is for", KINDS_HELP),
            ("What it runs on", FUELS_HELP),
            ("Every engine", ENGINES_HELP),
        ):
            shown = [part for part in parts if self._shown(*part)]
            if not shown:
                continue
            kit.section(title)
            for name, text in shown:
                colored(BRASS, name)
                imgui.text_wrapped(text)
                imgui.spacing()


def _draw_guide(guide: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]) -> None:
    """A guide across the window: under each head, the names on the left and what to know of each
    on the right."""
    names = max(imgui.calc_text_size(name).x for _, rows in guide for name, _ in rows)
    for head, rows in guide:
        section(head)
        if not imgui.begin_table(head, 2):
            continue
        imgui.table_setup_column("name", imgui.TableColumnFlags_.width_fixed.value, names + 12)
        imgui.table_setup_column("text", imgui.TableColumnFlags_.width_stretch.value)
        for name, text in rows:
            imgui.table_next_row()
            imgui.table_next_column()
            colored(BRASS, name)
            imgui.table_next_column()
            imgui.text_wrapped(text)
        imgui.end_table()


def _draw_paragraphs(paragraphs: tuple[str, ...]) -> None:
    for paragraph in paragraphs:
        imgui.text_wrapped(paragraph)
        imgui.spacing()


def _draw_across(text: str, at: tuple[float, float], width: float) -> None:
    """A text across all the columns of a table's row, under what stands in them."""
    tall = imgui.calc_text_size(text, wrap_width=width).y
    imgui.set_cursor_screen_pos(at)
    imgui.internal.table_push_background_channel()
    imgui.get_window_draw_list().add_text(
        imgui.get_font(), imgui.get_font_size(), at, color_u32(TEXT), text, wrap_width=width
    )
    imgui.internal.table_pop_background_channel()
    imgui.dummy((1, tall + 4))


def _draw_engine(row: EngineHelp) -> None:
    engine = row.engine
    colored(BRASS, engine.title)
    figures = [("Price", dollars(engine.price)), *engine_figures(engine)]
    tip("\n".join(f"{label}: {value}" for label, value in figures))
    imgui.text_disabled(f"{engine.kind.value}, {engine.power.value}")


def _draw_built(row: EngineHelp) -> None:
    imgui.text(str(row.engine.year))


def _draw_origins(row: EngineHelp) -> None:
    for name, url in row.origins:
        imgui.text_link_open_url(f"Wikipedia##{row.name} {name}", url)
        tip(f"{name}\n{url}")


def _draw_speed(row: EngineHelp) -> None:
    imgui.text(f"{row.engine.kmh:.0f} km/h")
    imgui.text_disabled(f"full in {row.engine.pickup:g} s")


def _draw_pulls(row: EngineHelp) -> None:
    engine = row.engine
    imgui.text(f"{engine.cars} + dining" if engine.express else str(engine.cars))
    imgui.text_disabled(f"up to gen {engine.top_generation}")
    if engine.travellers_only:
        tip(f"Passengers pay {engine.fare:g} times the fare")


def _draw_tonnes(row: EngineHelp) -> None:
    imgui.text(f"{tonnes_text(row.engine.tonnes)} t")
    imgui.text_disabled(f"{row.engine.slowdown:.0%} slower full")


def _draw_price(row: EngineHelp) -> None:
    imgui.text(dollars(row.engine.price))


def _draw_fuel(row: EngineHelp) -> None:
    engine = row.engine
    imgui.text(running_cost(engine))
    tip(f"Runs on {engine.fuel.value}")
    imgui.text_disabled(f"{engine.tank:.0f} cells range" if engine.tank else "no limit")


# What stands in each column of the engines' table, in their order.
ENGINE_CELLS = (
    _draw_engine,
    _draw_built,
    _draw_speed,
    _draw_pulls,
    _draw_tonnes,
    _draw_price,
    _draw_fuel,
    _draw_origins,
)


_NO_MAKER = {Good.PASSENGERS: "every building", Good.MAIL: "every building"}
_NO_BUYER = {Good.PASSENGERS: "every building", Good.MAIL: "every building"}


def amount_text(amount: float) -> str:
    """An amount a month as the tables show it: whole from ten up, else to two figures."""
    return f"{amount:,.0f}" if amount >= 10 else f"{amount:.2g}"


def _draw_makes(row: BuildingHelp) -> None:
    if _out_of_sight():
        return
    if row.kind in PORT_KINDS:
        imgui.text_disabled("goods drawn by tier, see Ports")
        if row.work:
            imgui.same_line(0, 10)
            good_amount(Need.WORK, amount_text(row.work))
        return
    made = [*row.makes, *([(Need.WORK, row.work)] if row.work else [])]
    if not made:
        imgui.text_disabled("-")
    for index, (good, amount) in enumerate(made):
        if index:
            imgui.same_line(0, 10)
        good_amount(good, amount_text(amount))


def _out_of_sight() -> bool:
    """Whether the line about to be drawn lies above or below what its table shows; it is then
    left as tall an empty line, as hundreds of amounts out of sight would slow the window."""
    size = (1.0, imgui.get_text_line_height())
    if imgui.is_rect_visible(size):
        return False
    imgui.dummy(size)
    return True


def _draw_wants(row: BuildingHelp) -> None:
    if _out_of_sight():
        return
    if not row.wants:
        imgui.text_disabled("-")
    for index, (need, amount, since) in enumerate(row.wants):
        if index:
            imgui.same_line(0, 10)
        good_amount(need, amount_text(amount))
        if since:
            imgui.same_line(0, 2)
            imgui.text_disabled(f"({since})")
            tip(f"Wanted from {since}")

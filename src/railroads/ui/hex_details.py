"""The panel that opens when a cell is clicked: its land, its points, and every building on it with
what it makes, demands and takes as bonus goods, and how last month's trade went for it, what it
must get apart from the bonus goods and boosts it can do without."""

from collections.abc import Callable, Iterable, Mapping

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import Good, Need
from railroads.sim.ownership import CONTROL, LOT, LOTS
from railroads.sim.reach import WIRED_REACH
from railroads.sim.trade import Satisfaction
from railroads.ui import kit
from railroads.ui.hex_rows import (
    HELD,
    BuildingRow,
    Flow,
    Formula,
    HexDetails,
    Part,
    mood_text,
    result_lines,
    sell_lots,
    share_lines,
)
from railroads.ui.ornate import badge, bar, card, section
from railroads.ui.palette import BONUS_FILL, MADE_FILL, MET_FILL, TRACK
from railroads.ui.spotlight import spot, unlocked
from railroads.ui.theme import (
    BRASS,
    GONE,
    GROWN,
    ICON_SIZE,
    MOODS,
    TEXT_DIM,
    Rgba,
    badges_of,
    building_name,
    color_u32,
    colored,
    draw_badged_icon,
    good_amount,
    good_icon,
    icon_name,
    tip,
    with_badges,
)
from railroads.words import dollars


def draw_hex_details(details: HexDetails) -> BuildingKind | None:
    """Draws the details on the current window's page, under its title and land: the points
    here and in the neighbourhood as chips, and a card for each kind of building with its
    satisfaction, what it made and got and the player's shares of it; returns the kind whose
    Shares button was pressed, if any."""
    shares: BuildingKind | None = None
    if details.points:
        for number, (name, here, nearby) in enumerate(details.points):
            if number:
                imgui.same_line(0, 6)
            kit.chip(f"{name.capitalize()} {here}/{nearby}", f"{name} points: here / nearby")
        kit.help_mark(POINTS_HELP)
    else:
        imgui.text_disabled("No points nearby")
    imgui.spacing()
    if not details.buildings and not details.others:
        imgui.text_disabled("Nothing built here")
        return None
    for row in details.buildings:
        if _draw_card(row):
            shares = row.kind
    for other in details.others:
        kit.bullet(other)
    _draw_handed(details)
    return shares


POINTS_HELP = (
    "Points here, of those in the neighbourhood: buildings draw more of their kind to come up "
    "where the points they want stand"
)
# How many of the places a cell's goods went to its details list, the most first.
HANDED_SHOWN = 8


def _draw_handed(details: HexDetails) -> None:
    """Where what the buildings here made went last month: each good, how much and to whom."""
    if not details.handed:
        return
    section("Handed out to")
    for good, to, amount in details.handed[:HANDED_SHOWN]:
        good_amount(good, f"{amount:,.1f}" if amount < 10 else f"{amount:,.0f}")
        imgui.same_line(0, 8)
        imgui.text_disabled(to)
    hidden = len(details.handed) - HANDED_SHOWN
    if hidden > 0:
        imgui.text_disabled(f"and {hidden} more")


def _draw_card(row: BuildingRow) -> bool:
    """One kind of building as a card: its name and count, its satisfaction, what it made and
    gave away, what it got, and the player's shares with a button opening their window; returns
    whether that was pressed."""
    pressed = False
    with card(f"card{row.name}"):
        pressed = _draw_card_inside(row)
    imgui.spacing()
    return pressed


def _draw_card_inside(row: BuildingRow) -> bool:
    pressed = False
    right = imgui.get_window_width() - imgui.get_style().window_padding.x
    shown = row.makes[0][0] if row.makes else row.needs[0][0] if row.needs else None
    badge(shown)
    imgui.same_line(0, 10)
    imgui.begin_group()
    building_name(BuildingKind(row.name), row.name.capitalize())
    imgui.same_line(0, 6)
    imgui.text_disabled(f"\u00d7 {row.count}")
    mood = mood_text(row)
    imgui.same_line()
    imgui.set_cursor_pos_x(
        imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - imgui.calc_text_size(mood).x
    )
    colored(mood_colour(row), mood)
    if row.percent is not None:
        width = right - imgui.get_cursor_pos_x() - (HELP_ROOM if row.explained else 0.0)
        fill = GONE if row.satisfaction == Satisfaction.UNSATISFIED.name.lower() else MADE_FILL
        kit.meter(row.percent, fill, f"{row.percent:.0%} satisfied", width, past=BONUS_FILL)
        tip(
            f"Satisfied {row.percent:.0%} last month: 100% with all it must have, more "
            "with bonus goods. Buildings breed by the square of it: half satisfied a quarter "
            "as fast, at 150% more than twice as fast"
        )
        if row.explained:
            kit.help_mark(row.explained)
    imgui.end_group()
    imgui.spacing()
    if row.recipes:
        _draw_recipes(row)
        _draw_recipe_book(row)
    else:
        made = [*row.gave, *([row.work] if row.work is not None else [])]
        if made:
            _draw_goods("Makes", "taken", MADE_TIP, made)
        if row.needs or row.got:
            _draw_goods("Needs", "got", GOT_TIP, row.got, row.weights)
    boosting = {part.good for recipe in row.recipes for part in recipe.boosts}
    extras = [flow for flow in row.bonus_got if flow.good not in boosting]
    if extras:
        _draw_bonus_strip(extras)
    held = [(need, amount) for need, amount in row.stock if amount >= NONE]
    if held:
        imgui.text_disabled("Held")
        tip("What it holds, waiting to be used")
        for need, amount in held:
            imgui.same_line(0, 8)
            good_icon(need)
            imgui.same_line(0, 3)
            imgui.text(f"{need.value} {amount:,.0f}")
    if row.price is not None:
        imgui.align_text_to_frame_padding()
        if row.owned:
            imgui.text(f"Yours: {row.owned:,} of {row.total:,} shares")
        else:
            imgui.text_disabled(f"{row.total:,} shares, none yours")
        label = "Shares"
        imgui.same_line(right - imgui.calc_text_size(label).x - 2 * kit.BUTTON_PADDING[0] - 4)
        with unlocked("shares"):
            pressed = kit.button(f"{label}##shares{row.name}")
        spot("shares")
    return pressed


# The room a (?) after a card's satisfaction meter takes.
HELP_ROOM = 24.0
MADE_TIP = "how much of each good it makes buildings and stations took, of the most it can make"
GOT_TIP = "how much it got of each good it must have, of what it needs"
BONUS_TIP = "how much it got of each good it can do without, of what it wants"
# The widths of a card's tables: the column numbering a works' recipes, an amount, and the arrow
# from what goes into a recipe to what comes out.
ORDER_WIDTH = 14.0
AMOUNT_WIDTH = 120.0
ARROW_WIDTH = 30.0
# Every second recipe of a works is shaded, so its rows read as one.
RECIPE_SHADE = (1.0, 0.92, 0.75, 0.04)
# Less than this of a good counts as none.
NONE = 0.5


def amount_text(done: float, wanted: float) -> str:
    """How much of something there was out of how much: to a tenth below ten, whole above, a
    whole number with no tenths."""

    def shown(value: float) -> str:
        text = f"{value:,.1f}" if value < 10 else f"{value:,.0f}"
        return text.removesuffix(".0")

    return f"{shown(done)}/{shown(wanted)}"


def _draw_recipes(row: BuildingRow) -> None:
    """Each recipe of a works in rows of its own, in the order it makes by them: what goes in on
    the left, joined by an arrow to what comes out on the right, every amount in a column of its
    own; the inputs it can do without under them, and why it made or sold nothing if so."""
    several = len(row.recipes) > 1
    flags = imgui.TableFlags_.sizing_stretch_prop.value | imgui.TableFlags_.pad_outer_x.value
    if not imgui.begin_table(f"recipes{row.name}", 6, flags):
        return
    fixed = imgui.TableColumnFlags_.width_fixed.value
    stretch = imgui.TableColumnFlags_.width_stretch.value
    imgui.table_setup_column("order", fixed, ORDER_WIDTH if several else 1.0)
    imgui.table_setup_column("takes", stretch, 1.0)
    imgui.table_setup_column("got", fixed, AMOUNT_WIDTH)
    imgui.table_setup_column("arrow", fixed, ARROW_WIDTH)
    imgui.table_setup_column("makes", stretch, 1.0)
    imgui.table_setup_column("taken", fixed, AMOUNT_WIDTH)
    imgui.table_next_row()
    for column, title, hint in (
        (1, "Takes", ""),
        (2, "got", GOT_TIP),
        (4, "Makes", ""),
        (5, "taken", MADE_TIP),
    ):
        imgui.table_set_column_index(column)
        if hint:
            _right_aligned(title, TEXT_DIM)
            tip(f"Last month: {hint}")
        else:
            imgui.align_text_to_frame_padding()
            imgui.text_disabled(title)
    notes = []
    for number, recipe in enumerate(row.recipes):
        shade = number % 2 == 1
        lines = max(len(recipe.inputs), len(recipe.outputs))
        centres = []
        arrow_x = 0.0
        for line in range(lines):
            imgui.table_next_row()
            if shade:
                imgui.table_set_bg_color(
                    imgui.TableBgTarget_.row_bg0.value, color_u32(RECIPE_SHADE)
                )
            if several and line == 0:
                imgui.table_set_column_index(0)
                imgui.align_text_to_frame_padding()
                imgui.text_disabled(f"{number + 1}")
                tip(
                    "It makes by this first, as far as its inputs allow"
                    if number == 0
                    else "It makes by this in the time the ones above leave"
                )
            if line < len(recipe.inputs):
                part = recipe.inputs[line]
                imgui.table_set_column_index(1)
                _draw_name(
                    part, "or " if part.instead else "", _badged((*recipe.inputs, *recipe.boosts))
                )
                imgui.table_set_column_index(2)
                _draw_amount(part, starved(part))
            imgui.table_set_column_index(3)
            low = imgui.get_cursor_screen_pos()
            arrow_x = low.x
            imgui.dummy((ARROW_WIDTH, imgui.get_frame_height()))
            if line < len(recipe.inputs):
                centres.append(low.y + imgui.get_frame_height() / 2)
            if line < len(recipe.outputs):
                part = recipe.outputs[line]
                imgui.table_set_column_index(4)
                _draw_name(part, column=_badged(recipe.outputs))
                imgui.table_set_column_index(5)
                _draw_amount(part, unsold(part))
        _draw_joint(arrow_x, centres)
        work = row.work if number == len(row.recipes) - 1 else None
        if recipe.boosts or work is not None:
            imgui.table_next_row()
            if shade:
                imgui.table_set_bg_color(
                    imgui.TableBgTarget_.row_bg0.value, color_u32(RECIPE_SHADE)
                )
            for column, shown, hint in (
                (1, bool(recipe.boosts), "it can do without them, and with them it makes more"),
                (4, work is not None, "it makes them besides its goods"),
            ):
                if shown:
                    imgui.table_set_column_index(column)
                    imgui.align_text_to_frame_padding()
                    imgui.text_disabled("bonus:")
                    tip(f"Bonus goods: {hint}")
        for line in range(max(len(recipe.boosts), work is not None)):
            imgui.table_next_row()
            if shade:
                imgui.table_set_bg_color(
                    imgui.TableBgTarget_.row_bg0.value, color_u32(RECIPE_SHADE)
                )
            if line < len(recipe.boosts):
                part = recipe.boosts[line]
                imgui.table_set_column_index(1)
                _draw_name(part, column=_badged((*recipe.inputs, *recipe.boosts)))
                tip("It can do without this; with it, it makes more")
                imgui.table_set_column_index(2)
                _draw_amount(part, False)
            if line == 0 and work is not None:
                part = Part(work.good, work.wanted, work)
                imgui.table_set_column_index(4)
                _draw_name(part, column=_badged(recipe.outputs))
                kit.help_mark(WORK_HELP)
                imgui.table_set_column_index(5)
                _draw_amount(part, False)
        notes += recipe_notes(recipe.inputs, recipe.outputs)
    imgui.end_table()
    imgui.push_text_wrap_pos(0.0)
    for note in notes:
        colored(GONE, f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  {note}")
    imgui.pop_text_wrap_pos()


# The kinds of works whose recipes their cards show written out, by name.
_books_open: set[str] = set()
# The room between the goods of a formula, and the length of its arrow.
FORMULA_GAP = 6.0
FORMULA_ARROW = 22.0
# How faint a recipe that opens only later is drawn.
COMING_ALPHA = 0.45
# How far a written out recipe too long for one line goes on indented on the next, and the room
# its columns keep over what their goods measure.
FORMULA_INDENT = 24.0
FORMULA_SLACK = 8.0


def _draw_recipe_book(row: BuildingRow) -> None:
    """A button showing or hiding a works' recipes written out in amounts: each recipe on lines of
    its own, what it takes for so many units of its good and what that makes, and the same with
    each bonus good, all of them and any input that can stand in for another."""
    shown = row.name in _books_open
    label = "Hide recipes" if shown else "Show recipes"
    if imgui.button(f"{label}##book{row.name}"):
        if shown:
            _books_open.discard(row.name)
        else:
            _books_open.add(row.name)
        shown = not shown
    tip("Each recipe written out: how much of each good goes in and how much comes out")
    if not shown:
        return
    section("Recipes")
    several = len(row.formulas) > 1
    every = [formula for formulas in row.formulas for formula in formulas]
    widths = _book_widths(every, imgui.get_content_region_avail().x)
    for number, formulas in enumerate(row.formulas):
        if several:
            imgui.align_text_to_frame_padding()
            colored(BRASS, f"Recipe {number + 1}")
            imgui.same_line()
            imgui.text_disabled(
                "made first, as far as its inputs allow" if number == 0 else "in the time left"
            )
        flags = imgui.TableFlags_.sizing_fixed_fit.value | imgui.TableFlags_.row_bg.value
        if not imgui.begin_table(f"book{row.name}{number}", 4, flags):
            continue
        for title, width in zip(("in", "arrow", "out", "note"), widths, strict=True):
            imgui.table_setup_column(title, imgui.TableColumnFlags_.width_fixed.value, width)
        for formula in formulas:
            if formula.coming:
                imgui.push_style_var(imgui.StyleVar_.alpha.value, COMING_ALPHA)
            imgui.table_next_row()
            imgui.table_set_column_index(0)
            _draw_terms(formula.inputs)
            imgui.table_set_column_index(1)
            _small_arrow()
            imgui.table_set_column_index(2)
            _draw_terms(formula.outputs)
            if formula.note:
                imgui.table_set_column_index(3)
                imgui.align_text_to_frame_padding()
                colored(BRASS, formula.note)
            if formula.coming:
                imgui.pop_style_var()
        imgui.end_table()
    imgui.spacing()


def _terms_width(terms: list[tuple[float, Good]] | list[tuple[float, Need]]) -> float:
    """How wide goods with their amounts joined by pluses are on one line."""
    width = 0.0
    for index, (amount, good) in enumerate(terms):
        if index:
            width += 2 * FORMULA_GAP + imgui.calc_text_size("+").x
        text = imgui.calc_text_size(formula_amount(amount)).x
        width += text + 4 + ICON_SIZE + 3 + imgui.calc_text_size(good.value).x
    return width


def _book_widths(formulas: list[Formula], room: float) -> tuple[float, float, float, float]:
    """The widths of the columns of the written out recipes: as wide as their widest goods going
    in, the arrow, the widest coming out and the widest note, the goods going in narrowed to fit
    `room`, going on onto more lines where they must."""
    padding = 2 * imgui.get_style().cell_padding.x
    taken = max(_terms_width(formula.inputs) for formula in formulas) + FORMULA_SLACK
    made = max(_terms_width(formula.outputs) for formula in formulas) + FORMULA_SLACK
    noted = max((imgui.calc_text_size(formula.note).x for formula in formulas), default=0.0)
    arrow = FORMULA_ARROW + 2
    spare = room - 4 * padding - arrow - made - noted
    return max(spare * 0.5, min(taken, spare)), arrow, made, max(noted, 1.0)


def formula_amount(amount: float) -> str:
    """An amount in a written out recipe: whole where it is, else to a tenth from ten up and to a
    hundredth below."""
    if abs(amount - round(amount)) < 0.005:
        return f"{round(amount):,}"
    if amount >= 10:
        return f"{amount:,.1f}"
    return f"{amount:.2f}".rstrip("0").rstrip(".")


def _draw_terms(terms: list[tuple[float, Good]] | list[tuple[float, Need]]) -> None:
    """Goods with their amounts in a cell of a written out recipe, joined by pluses, going on on
    the next line, indented, where the cell is too narrow."""
    right = imgui.get_cursor_screen_pos().x + imgui.get_content_region_avail().x
    for index, (amount, good) in enumerate(terms):
        text = formula_amount(amount)
        width = imgui.calc_text_size(text).x + ICON_SIZE + imgui.calc_text_size(good.value).x + 10
        if index:
            imgui.same_line(0, FORMULA_GAP)
            imgui.text_disabled("+")
            imgui.same_line(0, FORMULA_GAP)
            if imgui.get_cursor_screen_pos().x + width > right:
                imgui.new_line()
                imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + FORMULA_INDENT)
        imgui.align_text_to_frame_padding()
        imgui.text(text)
        imgui.same_line(0, 4)
        good_icon(good)
        imgui.same_line(0, 3)
        imgui.text(good.value)


def _small_arrow() -> None:
    """A short brass arrow on the line of a written out recipe."""
    height = imgui.get_frame_height()
    imgui.dummy((FORMULA_ARROW, height))
    low = imgui.get_item_rect_min()
    y = low.y + height / 2
    tip_x = low.x + FORMULA_ARROW
    draw_list = imgui.get_window_draw_list()
    colour = color_u32(BRASS)
    draw_list.add_line((low.x + 2, y), (tip_x - 5, y), colour, 2.0)
    draw_list.add_triangle_filled((tip_x - 7, y - 4), (tip_x, y), (tip_x - 7, y + 4), colour)


def starved(part: Part) -> bool:
    """Whether an input came in none last month and the works hold none of it either."""
    return part.flow is not None and part.flow.done < NONE and part.held < NONE


def unsold(part: Part) -> bool:
    """Whether a good made was made last month but nobody took any of it."""
    return part.flow is not None and part.made >= NONE and part.flow.done < NONE


def recipe_notes(inputs: list[Part], outputs: list[Part]) -> list[str]:
    """Why a recipe made or handed out nothing last month: nobody near took what it made, or an
    input it can't do without came in none."""
    notes = [
        f"Nobody near took its {part.good.value} last month: it made {part.made:,.0f}, "
        "none was taken."
        for part in outputs
        if unsold(part)
    ]
    if notes or not outputs or outputs[0].made >= NONE:
        return notes
    missing = [
        part
        for part in inputs
        if starved(part) and not any(other.instead and not starved(other) for other in inputs)
    ]
    if missing:
        names = " or ".join(part.good.value for part in missing)
        notes.append(f"No {names} came last month, so it made no {outputs[0].good.value}.")
    return notes


def _draw_joint(x: float, centres: list[float]) -> None:
    """The arrow from the inputs of a recipe to what it makes: a brass bar joining the lines of
    its inputs, from whose top line an arrow points right."""
    if not centres:
        return
    draw_list = imgui.get_window_draw_list()
    colour = color_u32(BRASS)
    bar_x = x + 6
    top, bottom = centres[0], centres[-1]
    for y in centres:
        draw_list.add_line((x, y), (bar_x, y), colour, 2.0)
    if bottom > top:
        draw_list.add_line((bar_x, top - 1), (bar_x, bottom + 1), colour, 2.0)
    tip_x = x + ARROW_WIDTH - 4
    draw_list.add_line((bar_x, top), (tip_x - 5, top), colour, 2.0)
    draw_list.add_triangle_filled((tip_x - 8, top - 5), (tip_x, top), (tip_x - 8, top + 5), colour)


def _badged(parts: Iterable[Part]) -> bool:
    """Whether a category stands beside the icon of any of these goods (badges_of)."""
    return any(badges_of(part.good) for part in parts)


def _draw_name(part: Part, before: str = "", column: bool = False) -> None:
    """A good's icon and name in a table cell, after `before`; in a `column` with goods of
    categories every name leaves room for theirs."""
    imgui.align_text_to_frame_padding()
    if before:
        imgui.text_disabled(before)
        imgui.same_line(0, 2)
    good_icon(part.good, column=column)
    imgui.same_line(0, 4)
    imgui.text(part.good.value)


def _draw_amount(part: Part, short: bool) -> None:
    """How much of a good came or was taken last month of how much, right in its cell, red if
    `short`; before any trade, how much it takes or makes a month at full output."""
    if part.flow is None:
        _right_aligned(f"{part.amount:,.1f} a month", TEXT_DIM)
        return
    _right_aligned(amount_text(part.flow.done, part.flow.wanted), GONE if short else TEXT_DIM)
    if part.held >= NONE:
        tip(f"{part.held:,.0f} held, waiting to be used")
    elif part.unsold >= NONE:
        tip(f"Made {part.made:,.0f}; {part.unsold:,.0f} of it nobody took")


def _right_aligned(text: str, colour: Rgba) -> None:
    imgui.align_text_to_frame_padding()
    room = imgui.get_content_region_avail().x
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + max(0.0, room - imgui.calc_text_size(text).x))
    colored(colour, text)


def _draw_goods(
    title: str,
    measure: str,
    meaning: str,
    flows: list[Flow],
    weights: Mapping[Need, float] | None = None,
) -> None:
    """A part of a card listing goods two to a row, each with its icon and name, the share of the
    building's satisfaction it weighs where it has one, and right after them a bar of how it went
    last month, under a title saying what they are."""
    imgui.text_disabled(title)
    tip(f"Last month: {meaning}")
    flags = imgui.TableFlags_.sizing_stretch_prop.value
    if not imgui.begin_table(f"goods{title}", 4, flags):
        return
    fixed = imgui.TableColumnFlags_.width_fixed.value
    stretch = imgui.TableColumnFlags_.width_stretch.value
    for _ in range(2):
        imgui.table_setup_column("name", fixed, 0.0)
        imgui.table_setup_column(measure, stretch, 1.0)
    fill = MADE_FILL if measure == "taken" else MET_FILL
    badged = any(badges_of(flow.good) for flow in flows)
    for flow in flows:
        imgui.table_next_column()
        _draw_name(Part(flow.good, flow.wanted, flow), column=badged)
        weight = None if weights is None else weights.get(flow.good)  # type: ignore[call-overload]
        if weight is not None:
            imgui.same_line(0, 4)
            imgui.text_disabled(f"{weight:.0%}")
            tip(f"Weighs {weight:.0%} of its satisfaction")
        if measure == "taken" and flow.good == Need.WORK:
            kit.help_mark(WORK_HELP)
        imgui.table_next_column()
        kit.bar(flow.done, flow.wanted, fill)
        tip(f"{amount_text(flow.done, flow.wanted)} a month")
    imgui.end_table()


WORK_HELP = (
    "Buildings make work when they are satisfied: all of it at 100%. "
    f"It goes to the homes up to {WIRED_REACH} cells around."
)


# How big a bonus good's icon is in a card's strip of them, the gap between two, and how tall
# the bar under each filled by how much of the good came.
BONUS_ICON = 24.0
BONUS_GAP = 8.0
BONUS_BAR = 3.0
BAR_TRACK = TRACK


def _draw_bonus_strip(flows: list[Flow]) -> None:
    """The bonus goods a building can do without, as a strip of icons, each over a bar filled by
    how much of what it wanted of the good came last month, the amounts on hover: a home's long
    list of comforts read at a glance."""
    imgui.text_disabled("Bonus")
    tip(f"Last month: {BONUS_TIP}")
    room = imgui.get_content_region_avail().x
    per_row = max(1, int((room + BONUS_GAP) // (with_badges(BONUS_ICON) + BONUS_GAP)))
    draw_list = imgui.get_window_draw_list()
    for index, flow in enumerate(flows):
        if index % per_row:
            imgui.same_line(0, BONUS_GAP)
        imgui.dummy((with_badges(BONUS_ICON), BONUS_ICON + BONUS_BAR + 2))
        low = imgui.get_item_rect_min()
        draw_badged_icon(draw_list, flow.good, (low.x, low.y), BONUS_ICON)
        top = low.y + BONUS_ICON + 2
        share = min(1.0, flow.done / flow.wanted) if flow.wanted else 0.0
        draw_list.add_rect_filled(
            (low.x, top), (low.x + BONUS_ICON, top + BONUS_BAR), color_u32(BAR_TRACK)
        )
        if share > 0:
            draw_list.add_rect_filled(
                (low.x, top), (low.x + BONUS_ICON * share, top + BONUS_BAR), color_u32(GROWN)
            )
        tip(f"{icon_name(flow.good)}\n{amount_text(flow.done, flow.wanted)} a month")


def mood_colour(row: BuildingRow) -> tuple[float, float, float, float]:
    """From red for a building that got nothing over orange and yellow to green for one that got
    all it wants, dim where it does not trade."""
    return TEXT_DIM if row.percent is None else MOODS.get(row.satisfaction, GROWN)


RESERVED_TIP = (
    "Reserved goods: your part of what it makes goes into the stations around and waits there "
    "for your trains; the stations never hand it out to the buildings around. Only with control "
    "of the buildings. Without it, your goods still go first to a train of yours waiting there "
    "to load them."
)


def draw_reserved(row: BuildingRow) -> bool | None:
    """A switch keeping the player's part of what the buildings make for their trains, where
    they control them; returns its new state once it was clicked, None otherwise."""
    if row.price is None or not row.total or row.owned < CONTROL * row.total or not row.makes:
        return None
    clicked, on = imgui.checkbox("Reserved goods", row.reserved)
    kit.help_mark(RESERVED_TIP)
    return on if clicked else None


def _beside_if_room(label: str, right: float) -> None:
    """Puts the next button beside the last one if it fits before `right`, else on a new line."""
    style = imgui.get_style()
    width = imgui.calc_text_size(label).x + 2 * style.frame_padding.x
    if imgui.get_item_rect_max().x + style.item_spacing.x + width <= right:
        imgui.same_line()


def draw_shares(
    row: BuildingRow, where: str, reserve: Callable[[bool], None] | None = None
) -> tuple[bool, int] | None:
    """The shares window's contents for one kind of building in a cell: how many shares there
    are, the player's, how many they may sell now, the switch reserving their goods, passed to
    `reserve` when clicked, the price of LOT and the buttons to buy and sell LOTS of them, and
    the buildings' money last year and forecast for the next; returns whether a Buy or a Sell
    button was pressed and for how many shares, None if none was."""
    pressed: tuple[bool, int] | None = None
    badge(row.makes[0][0] if row.makes else None)
    imgui.same_line(0, 10)
    imgui.begin_group()
    building_name(BuildingKind(row.name), f"{row.name.capitalize()} x {row.count}")
    imgui.text_disabled(f"at {where}")
    imgui.end_group()
    section("Shares")
    if row.total:
        bar(row.owned / row.total, BRASS, imgui.get_content_region_avail().x, 6.0)
        tip(f"Yours: {row.owned:,} of {row.total:,}")
    table = imgui.TableFlags_.sizing_fixed_fit.value
    if imgui.begin_table("shares", 2, table):
        for label, value, hint in share_lines(row):
            imgui.table_next_row()
            imgui.table_next_column()
            imgui.text_disabled(label)
            if hint:
                tip(hint)
            imgui.table_next_column()
            imgui.text(value)
        imgui.end_table()
    reserved = draw_reserved(row)
    if reserved is not None and reserve is not None:
        reserve(reserved)
    if row.price is not None:
        right = imgui.get_cursor_screen_pos().x + imgui.get_content_region_avail().x
        for index, lot in enumerate(LOTS):
            label = f"Buy {lot} for {dollars(row.price * lot / LOT)}"
            if index:
                _beside_if_room(label, right)
            imgui.begin_disabled(row.owned + lot > row.total)
            if imgui.button(label):
                pressed = (True, lot)
            imgui.end_disabled()
            spot(f"buy_shares:{lot}")
        for index, lot in enumerate(sell_lots(row.sellable)):
            label = f"Sell {lot or LOT} for {dollars(row.price * (lot or LOT) / LOT)}"
            if index:
                _beside_if_room(label, right)
            imgui.begin_disabled(not lot)
            if imgui.button(label):
                pressed = (False, lot)
            imgui.end_disabled()
            if not lot and row.sell_from is not None:
                tip(f"{HELD}: from {row.sell_from}", disabled=True)
    section("Financial results")
    if imgui.begin_table("results", 3, table | imgui.TableFlags_.borders_inner_h.value):
        imgui.table_setup_column("")
        imgui.table_setup_column("Last year")
        imgui.table_setup_column("Next year")
        imgui.table_next_row()
        for heading in ("", "Last year", "Next year"):
            imgui.table_next_column()
            imgui.text_disabled(heading)
        for label, last, forecast, hint in result_lines(row):
            imgui.table_next_row()
            imgui.table_next_column()
            colour = TEXT_DIM if hint else BRASS
            colored(colour, label)
            if hint:
                tip(hint)
            for value in (last, forecast):
                imgui.table_next_column()
                if hint:
                    imgui.text(value)
                else:
                    colored(BRASS, value)
        imgui.end_table()
    return pressed

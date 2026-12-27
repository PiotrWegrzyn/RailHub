"""The screen a train is bought on, built from the style kit (railroads.ui.kit): the engines in a
list in two tabs, those on sale and every engine of the game, each with a small picture and its price,
the one picked shown big as the map draws it in a display case with its name and price over what
it can do on cards, and at the foot where it comes from and the Buy button. A train is always
bought for the schedule open (railroads.sim.schedules), with a warning when that engine can't run
it; it sets off at once and the screen closes."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa

from railroads.catalogue import FIGURE_TIPS, ORIGIN_FIGURES, cars_pulled, engine_figures
from railroads.sim.railway import Railway
from railroads.sim.schedules import Schedule
from railroads.sim.trains import (
    ENGINES,
    OPENED_BY,
    Engine,
    Kind,
)
from railroads.ui import kit, palette
from railroads.ui.engine_guide import GUIDE, story
from railroads.ui.iso_camera import Vec2
from railroads.ui.ornate import begin_ornate, end_ornate, spaced, spaced_text
from railroads.ui.pixel.trains import liveries_of
from railroads.ui.spotlight import spot
from railroads.ui.theme import (
    BRASS,
    DOT,
    GONE,
    PAGE_COLOURS,
    TEXT,
    TEXT_DIM,
    color_u32,
    colored,
    tip,
)
from railroads.words import dollars

SCREEN_SIZE = (1010.0, 680.0)
ENGINES_WIDTH = 348.0
# How tall the engine's picture may be drawn, and how many times its art pixels it is blown up
# at the most.
PICTURE_HEIGHT = 150.0
MOST_BLOW_UP = 18
# How many cards of an engine's figures stand side by side, the gap between two, how big an
# engine's picture is in the list, how many times its art pixels it is drawn for that, about as
# big as most show, and the room between the list's rows.
FIGURE_COLUMNS = 3
FIGURE_GAP = 8.0
THUMB = (56.0, 30.0)
THUMB_BLOW_UP = 4
ROW_GAP = 4.0
# How long a frame may spend drawing engines' small pictures not drawn before, in seconds: a
# long list's would otherwise all be drawn in its first frame, which takes seconds in the
# browser. The rest come in the frames after.
THUMB_SECONDS = 0.03
# Each figure's icon on its card.
FIGURE_ICONS = {
    "On sale from": chr(0xF09C),
    "First built": chr(0xF073),
    "Power": chr(0xF0E7),
    "Top speed": chr(0xF0E4),
    "Pulls up to": chr(0xF238),
    "Pulls at most": chr(0xF24E),
    "Up to speed in": chr(0xF017),
    "Costs to run": chr(0xF06D),
    "Range": chr(0xF018),
    "Takes on fuel in": chr(0xF043),
    "Cars": chr(0xF1B3),
    "Fares": chr(0xF145),
    "Runs on": chr(0xF018),
}
PICTURE_BACK = (0.08, 0.07, 0.06, 1.0)
PAGE_COLOURS[PICTURE_BACK] = palette.from_hex("#DDD0BC")


class EnginePicture(Protocol):
    """An engine's picture (railroads.ui.pixel.train_layer.engine_picture) as a texture drawn
    so many times as fine each way, in its own look or one of its other liveries, and its size
    in the sprite sheet's pixels."""

    def __call__(
        self, name: str, times: int, livery: str | None = None
    ) -> tuple[imgui.ImTextureRef, Vec2]: ...


# The engines on sale grouped by what they are for, and an engine's tooltip.
type EngineGroups = list[tuple[Kind, list[str]]]
type Summary = Callable[[Engine, float], str]
# The tabs of the list of engines: those on sale and every engine of the game.
NEWEST, ALL = "Newest", "All"


@dataclass
class BuyScreen:
    open: bool = False
    # The engine shown big, and the tab of the list it is in.
    engine: str | None = None
    tab: str = NEWEST
    # The schedule a train bought here runs: the one open when the screen was.
    schedule: str | None = None
    # Whether the screen was just opened and has yet to show an engine that can run the schedule.
    _opening: bool = False
    # Why an engine can't run a schedule, by schedule, its version, what its refuelling was
    # planned for and engine, so it is worked out once rather than every frame.
    _cannot: dict[tuple, str] = field(default_factory=dict)
    # The small pictures drawn already, by engine and density, until when this frame may draw
    # new ones and how many it has: always at least one.
    _thumbs: set[tuple[str, int]] = field(default_factory=set)
    _thumbs_until: float = 0.0
    _thumbs_now: int = 0

    def open_for(self, schedule: Schedule) -> None:
        """Opens the screen to pick an engine for a train running `schedule`."""
        self.open = self._opening = True
        self.schedule = schedule.name

    def draw(
        self,
        railway: Railway,
        groups: EngineGroups,
        every: EngineGroups,
        summary: Summary,
        picture: EnginePicture,
    ) -> str | None:
        """Draws the screen, the newest engines on sale in `groups` and every engine in `every`;
        returns the name of a train bought on it this frame."""
        if not self.open:
            return None
        schedule = None if self.schedule is None else railway.schedules.named(self.schedule)
        if schedule is None:
            self.open = False
            return None
        display = imgui.get_io().display_size
        imgui.set_next_window_pos(
            (display.x / 2, display.y / 2), imgui.Cond_.appearing.value, (0.5, 0.5)
        )
        size = min(SCREEN_SIZE[0], display.x), min(SCREEN_SIZE[1], display.y)
        imgui.set_next_window_size(size, imgui.Cond_.first_use_ever.value)
        title = f"{fa.ICON_FA_PLUS}  Buy a train###buying a train"
        imgui.set_next_window_bg_alpha(1.0)
        expanded, self.open = begin_ornate(title, imgui.WindowFlags_.no_collapse.value)
        bought = None
        if expanded:
            bought = self._draw_engines(railway, schedule, groups, every, summary, picture)
        end_ornate()
        if bought is not None:
            self.open = False
        return bought

    def _draw_engines(
        self,
        railway: Railway,
        schedule: Schedule,
        groups: EngineGroups,
        every: EngineGroups,
        summary: Summary,
        picture: EnginePicture,
    ) -> str | None:
        on_sale = set(railway.engines())
        self._thumbs_until = time.perf_counter() + THUMB_SECONDS
        self._thumbs_now = 0
        imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(*palette.FACE))
        imgui.begin_child("engines", (ENGINES_WIDTH, 0), imgui.ChildFlags_.borders.value)
        shown = groups
        head = imgui.get_cursor_pos()
        mark = head.x + imgui.get_content_region_avail().x - imgui.get_font_size()
        if imgui.begin_tab_bar("engine tabs"):
            for tab, tab_groups in ((NEWEST, groups), (ALL, every)):
                count = sum(len(group) for _, group in tab_groups)
                if imgui.begin_tab_item(f"{tab} ({count})###{tab}")[0]:
                    self.tab, shown = tab, tab_groups
                    imgui.end_tab_item()
                tip(
                    "The two newest engines on sale of each line, on plain track and on wires"
                    if tab == NEWEST
                    else "Every engine of the game: older ones stay on sale, and those not on\n"
                    "sale yet say the supply tile level that opens them"
                )
            imgui.end_tab_bar()
        under = imgui.get_cursor_pos()
        kit.guide_mark(GUIDE, (mark, head.y + imgui.get_style().frame_padding.y))
        imgui.set_cursor_pos(under)
        names = [name for _, group in shown for name in group]
        if self.engine not in names:
            self.engine = names[0] if names else None
        if self._opening:
            self._opening = False
            self._show_one_that_runs(railway, schedule, [name for name in names if name in on_sale])
        if not names:
            imgui.text_disabled("No engine is on sale yet.")
        for kind, group in shown:
            kit.section(kind.value)
            for name in group:
                self._engine_row(railway, name, name in on_sale, summary, picture)
            imgui.spacing()
        imgui.end_child()
        imgui.pop_style_color()
        if self.engine is None:
            return None
        imgui.same_line()
        imgui.begin_child("engine", (0, 0))
        bought = self._draw_engine(railway, schedule, self.engine, self.engine in on_sale, picture)
        imgui.end_child()
        return bought

    def _show_one_that_runs(self, railway: Railway, schedule: Schedule, names: list[str]) -> None:
        """Shows the first of these engines that could run the schedule, unless the one shown
        before could or none can."""
        order = [self.engine, *names] if self.engine in names else names
        runs = (name for name in order if not self.cannot_run(railway, schedule, name))
        self.engine = next(runs, self.engine)

    def _engine_row(
        self,
        railway: Railway,
        name: str,
        on_sale: bool,
        summary: Summary,
        picture: EnginePicture,
    ) -> None:
        """An engine in the list: its small picture, its name and price over its speed, the cars
        it pulls and how far it runs, so engines compare without picking each; one not on sale
        says instead what puts it on sale."""
        engine = ENGINES[name]
        line = imgui.get_text_line_height()
        height = max(THUMB[1], 2 * line) + 10
        if imgui.selectable(f"##{name}", self.engine == name, 0, (0, height))[0]:
            self.engine = name
        spot(f"engine:{name}")
        tip(summary(engine))
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        draw_list = imgui.get_window_draw_list()
        self._thumb(draw_list, name, picture, (low.x + 4, low.y + (height - THUMB[1]) / 2))
        left = low.x + THUMB[0] + 12
        top = low.y + (height - 2 * line) / 2
        price = dollars(engine.price)
        affordable = on_sale and railway.finances.can_afford(engine.price)
        width = imgui.calc_text_size(price).x + 14
        chip_low = (high.x - width - 4, top)
        chip_high = (high.x - 4, top + line + 2)
        draw_list.add_rect_filled(chip_low, chip_high, color_u32(palette.BEIGE), (line + 2) / 2)
        draw_list.add_text(
            (chip_low[0] + 7, top + 1), color_u32(BRASS if affordable else TEXT_DIM), price
        )
        draw_list.push_clip_rect((left, low.y), (chip_low[0] - 4, high.y), True)
        draw_list.add_text((left, top), color_u32(TEXT if on_sale else TEXT_DIM), engine.title)
        draw_list.pop_clip_rect()
        if on_sale:
            range_text = f"{engine.tank:.0f} cells" if engine.tank else "no fuel stops"
            cars = cars_pulled(engine, dining=False)
            stats = DOT.join((f"{engine.kmh:.0f} km/h", cars, range_text))
        else:
            stats = off_sale(name, short=True)
        draw_list.push_clip_rect((left, low.y), (high.x - 4, high.y), True)
        draw_list.add_text((left, top + line + 2), color_u32(TEXT_DIM), stats)
        draw_list.pop_clip_rect()
        imgui.dummy((0, ROW_GAP))

    def _thumb(
        self,
        draw_list: imgui.ImDrawList,
        name: str,
        picture: EnginePicture,
        low: tuple[float, float],
    ) -> None:
        """An engine's small picture, only once its row is in sight and, if it was never drawn,
        only while this frame has time for it; otherwise its empty ground, and another frame."""
        high = (low[0] + THUMB[0], low[1] + THUMB[1])
        if not imgui.is_rect_visible(low, high):
            return
        key = (name, max(1, round(imgui.get_io().display_framebuffer_scale.x)))
        new = key not in self._thumbs
        if new and self._thumbs_now and time.perf_counter() > self._thumbs_until:
            draw_list.add_rect_filled(low, high, color_u32(palette.BEIGE), 5.0)
            hello_imgui.request_refresh()
            return
        _draw_thumb(draw_list, name, picture, low)
        self._thumbs.add(key)
        self._thumbs_now += new

    def _draw_engine(
        self,
        railway: Railway,
        schedule: Schedule,
        name: str,
        on_sale: bool,
        picture: EnginePicture,
    ) -> str | None:
        """The engine picked: its picture and figures, which scroll on their own, over the Buy
        button, which stays at the bottom in sight, with a warning over it if the engine
        couldn't run the schedule open."""
        engine = ENGINES[name]
        cannot = self.cannot_run(railway, schedule, name) if on_sale else ""
        warning = f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  Would stand: {cannot}"
        style = imgui.get_style()
        footer = kit.button_height() + 3 * style.item_spacing.y
        if cannot:
            room = imgui.get_content_region_avail().x
            footer += imgui.calc_text_size(warning, wrap_width=room).y + style.item_spacing.y
        imgui.begin_child("figures", (0, -footer))
        self._draw_figures(railway, name, picture)
        imgui.end_child()
        imgui.separator()
        if cannot:
            imgui.push_text_wrap_pos(0.0)
            colored(GONE, warning)
            imgui.pop_text_wrap_pos()
        affordable = railway.finances.can_afford(engine.price)
        imgui.begin_disabled(not on_sale or not affordable)
        label = (
            f"{fa.ICON_FA_SHOPPING_CART}  Buy for {dollars(engine.price)}"
            if on_sale
            else off_sale(name)
        )
        clicked = kit.button(label, (-1, 0), main=True)
        spot("buy_engine")
        imgui.end_disabled()
        tip(
            "Not on sale: this engine is only here to compare"
            if not on_sale
            else "Not enough money"
            if not affordable
            else f"It runs {railway.schedules.title(schedule)}",
            disabled=True,
        )
        if not clicked or not on_sale:
            return None
        train = railway.buy(name, schedule=schedule)
        return None if train is None else train.name

    def cannot_run(self, railway: Railway, schedule: Schedule, engine: str) -> str:
        """Why a train behind this engine would stand rather than run the schedule; "" if it
        would run."""
        key = (schedule.name, schedule.version, schedule.planned_for, schedule.manual, engine)
        if key not in self._cannot:
            if len(self._cannot) > 64:
                self._cannot.clear()
            self._cannot[key] = railway.schedules.cannot_run(schedule, engine)
        return self._cannot[key]

    @staticmethod
    def _draw_figures(railway: Railway, name: str, picture: EnginePicture) -> None:
        """The engine in its display case, its name in spaced capitals with its price and its
        line, what it can do on cards with icons, FIGURE_COLUMNS side by side, and under them
        its story and where it comes from."""
        engine = ENGINES[name]
        BuyScreen._draw_picture(name, picture)
        BuyScreen._draw_looks(name, picture)
        imgui.spacing()
        draw_list = imgui.get_window_draw_list()
        at = imgui.get_cursor_screen_pos()
        title = engine.title.upper()
        spaced_text(draw_list, (at.x, at.y), title, palette.INK, 1.2)
        height = imgui.get_font_size() * 1.2 + 4
        imgui.dummy((spaced(title, 1.2), height))
        imgui.same_line(0, 14)
        price = dollars(engine.price)
        affordable = railway.finances.can_afford(engine.price)
        at = imgui.get_cursor_screen_pos()
        colour = palette.BRONZE_DARK if affordable else palette.CHERRY
        spaced_text(draw_list, (at.x, at.y), price, colour, 1.2)
        imgui.dummy((spaced(price, 1.2), height))
        tip("Its price" if affordable else "Its price: more than the cash you have")
        imgui.same_line(0, 12)
        kit.chip(engine.kind.value.capitalize(), "The line it belongs to")
        imgui.spacing()
        figures = engine_figures(engine, OPENED_BY.get(name))
        able = [figure for figure in figures if figure[0] not in ORIGIN_FIGURES]
        origin = [figure for figure in figures if figure[0] in ORIGIN_FIGURES]
        room = imgui.get_content_region_avail().x
        width = (room - (FIGURE_COLUMNS - 1) * FIGURE_GAP) / FIGURE_COLUMNS
        _draw_tiles(able, width)
        imgui.spacing()
        kit.section("Where it comes from")
        imgui.text_wrapped(story(name))
        imgui.spacing()
        _draw_tiles(origin, width)

    @staticmethod
    def _draw_looks(name: str, picture: EnginePicture) -> None:
        """Under the picture of an engine that comes in more than one look, each look small over
        the share of its trains that wear it."""
        looks = liveries_of(name)
        if len(looks) < 2:
            return
        draw_list = imgui.get_window_draw_list()
        line = imgui.get_text_line_height()
        for k, (livery, share) in enumerate(looks):
            if k:
                imgui.same_line(0, FIGURE_GAP)
            low = imgui.get_cursor_screen_pos()
            _draw_thumb(draw_list, name, picture, (low.x, low.y), livery)
            label = f"{share:.0%}"
            left = low.x + (THUMB[0] - imgui.calc_text_size(label).x) / 2
            draw_list.add_text((left, low.y + THUMB[1] + 2), color_u32(TEXT_DIM), label)
            imgui.dummy((THUMB[0], THUMB[1] + line + 4))
            tip("Each train comes in one of these looks, picked by its name, and keeps it")

    @staticmethod
    def _draw_picture(name: str, picture: EnginePicture) -> None:
        """The engine big, as many whole times as fit, drawn fine in a display case."""
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        _, (width, height) = picture(name, THUMB_BLOW_UP * density)
        room = imgui.get_content_region_avail().x
        times = max(1, min(MOST_BLOW_UP, int(room // width), int(PICTURE_HEIGHT // height)))
        texture, (width, height) = picture(name, times * density)
        low = imgui.get_cursor_screen_pos()
        band = PICTURE_HEIGHT + 16
        kit.showcase((low.x, low.y), (low.x + room, low.y + band))
        draw_list = imgui.get_window_draw_list()
        left = low.x + (room - width * times) / 2
        top = low.y + (band - height * times) / 2
        draw_list.add_image(texture, (left, top), (left + width * times, top + height * times))
        imgui.dummy((room, band))


def _draw_tiles(figures: list[tuple[str, str]], width: float) -> None:
    """Figures on cards `width` wide, FIGURE_COLUMNS to a row."""
    for number, (label, value) in enumerate(figures):
        if number % FIGURE_COLUMNS:
            imgui.same_line(0, FIGURE_GAP)
        icon = FIGURE_ICONS.get(label, chr(0xF05A))
        kit.stat_tile(icon, label, value, width, FIGURE_TIPS.get(label, ""))
        if number % FIGURE_COLUMNS == FIGURE_COLUMNS - 1:
            imgui.dummy((0, FIGURE_GAP - imgui.get_style().item_spacing.y))


def opened_by(name: str) -> str:
    """The supply tile level that puts an engine on sale."""
    tile, level = OPENED_BY[name]
    return f"{tile.value.capitalize()} supply {level}"


def off_sale(name: str, short: bool = False) -> str:
    """The supply tile level that opens an engine not on sale yet; `short` leaves out the words
    "On sale from", for the narrow list."""
    return f"{fa.ICON_FA_LOCK}  {'' if short else 'On sale from '}{opened_by(name)}"


def _draw_thumb(
    draw_list: imgui.ImDrawList,
    name: str,
    picture: EnginePicture,
    low: tuple[float, float],
    livery: str | None = None,
) -> None:
    """An engine's picture, in its own look or another `livery`, shrunk to fit THUMB at a place
    on the screen, on a beige ground."""
    draw_list.add_rect_filled(
        low, (low[0] + THUMB[0], low[1] + THUMB[1]), color_u32(palette.BEIGE), 5.0
    )
    times = THUMB_BLOW_UP * max(1, round(imgui.get_io().display_framebuffer_scale.x))
    texture, (width, height) = (
        picture(name, times) if livery is None else picture(name, times, livery)
    )
    scale = min((THUMB[0] - 6) / width, (THUMB[1] - 4) / height)
    left = low[0] + (THUMB[0] - width * scale) / 2
    top = low[1] + (THUMB[1] - height * scale) / 2
    draw_list.add_image(texture, (left, top), (left + width * scale, top + height * scale))

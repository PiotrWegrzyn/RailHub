"""The screen a train is bought on, built from the style kit (railroads.ui.kit): the engines on
sale in a list, each with a small picture and its price, the one picked shown big as the map draws
it in a display case with what it can do on cards, and at the foot the schedule it is to run, a
new one of its own or one other trains run (railroads.sim.schedules), with a warning when that
engine can't run it, and the Buy button. A train bought here sets off at once and the screen
closes."""

from collections.abc import Callable
from dataclasses import dataclass, field

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.catalogue import FIGURE_TIPS, cars_pulled, engine_figures
from railroads.sim.railway import Railway
from railroads.sim.schedules import Schedule
from railroads.sim.trains import (
    ENGINES,
    OPENED_BY,
    Engine,
    Kind,
)
from railroads.ui import kit, palette
from railroads.ui.iso_camera import Vec2
from railroads.ui.ornate import begin_ornate, end_ornate, spaced, spaced_text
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

SCREEN_SIZE = (940.0, 620.0)
ENGINES_WIDTH = 300.0
# How tall the engine's picture may be drawn, and how many times its art pixels it is blown up
# at the most.
PICTURE_HEIGHT = 180.0
MOST_BLOW_UP = 12
# How many cards of an engine's figures stand side by side, the gap between two, how big an
# engine's picture is in the list and the room between the list's rows.
FIGURE_COLUMNS = 3
FIGURE_GAP = 8.0
THUMB = (56.0, 30.0)
ROW_GAP = 4.0
# Each figure's icon on its card.
FIGURE_ICONS = {
    "On sale from": chr(0xF09C),
    "First built": chr(0xF073),
    "Power": chr(0xF0E7),
    "Top speed": chr(0xF0E4),
    "Pulls up to": chr(0xF238),
    "Pulls at most": chr(0xF24E),
    "Up to speed in": chr(0xF017),
    "Price": chr(0xF155),
    "Burns": chr(0xF06D),
    "Fuel costs": chr(0xF155),
    "Range": chr(0xF018),
    "Cars": chr(0xF1B3),
    "Fares": chr(0xF145),
    "Runs on": chr(0xF018),
}
PICTURE_BACK = (0.08, 0.07, 0.06, 1.0)
PAGE_COLOURS[PICTURE_BACK] = palette.from_hex("#DDD0BC")

# An engine's picture (railroads.ui.pixel.train_layer.engine_picture) as a texture drawn so many
# times as fine each way, and its size in the sprite sheet's pixels.
type EnginePicture = Callable[[str, int], tuple[imgui.ImTextureRef, Vec2]]
# The engines on sale grouped by what they are for, and an engine's tooltip.
type EngineGroups = list[tuple[Kind, list[str]]]
type Summary = Callable[[Engine, float], str]


@dataclass
class BuyScreen:
    open: bool = False
    # The engine shown big.
    engine: str | None = None
    # The schedule a train bought here runs; None for a new one of its own.
    schedule: str | None = None
    # Why an engine can't run a schedule, by schedule, its version, what its refuelling was
    # planned for and engine, so it is worked out once rather than every frame.
    _cannot: dict[tuple, str] = field(default_factory=dict)

    def open_for(self, schedule: Schedule | None) -> None:
        """Opens the screen to pick an engine, for a train running `schedule` if it has stops."""
        self.open = True
        self.schedule = schedule.name if schedule is not None and schedule.stops else None

    def draw(
        self,
        railway: Railway,
        groups: EngineGroups,
        summary: Summary,
        picture: EnginePicture,
    ) -> str | None:
        """Draws the screen; returns the name of a train bought on it this frame."""
        if not self.open:
            return None
        display = imgui.get_io().display_size
        imgui.set_next_window_pos(
            (display.x / 2, display.y / 2), imgui.Cond_.appearing.value, (0.5, 0.5)
        )
        imgui.set_next_window_size(SCREEN_SIZE, imgui.Cond_.first_use_ever.value)
        title = f"{fa.ICON_FA_PLUS}  Buy a train###buy train"
        imgui.set_next_window_bg_alpha(1.0)
        expanded, self.open = begin_ornate(title, imgui.WindowFlags_.no_collapse.value)
        bought = None
        if expanded:
            bought = self._draw_engines(railway, groups, summary, picture)
        end_ornate()
        if bought is not None:
            self.open = False
        return bought

    def _draw_engines(
        self, railway: Railway, groups: EngineGroups, summary: Summary, picture: EnginePicture
    ) -> str | None:
        names = [name for _, group in groups for name in group]
        if not names:
            imgui.text_disabled("No engine is on sale yet.")
            return None
        if self.engine not in names:
            self.engine = names[0]
        imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(*palette.FACE))
        imgui.begin_child("engines", (ENGINES_WIDTH, 0), imgui.ChildFlags_.borders.value)
        for kind, group in groups:
            kit.section(kind.value)
            for name in group:
                self._engine_row(railway, name, summary, picture)
            imgui.spacing()
        imgui.end_child()
        imgui.pop_style_color()
        imgui.same_line()
        imgui.begin_child("engine", (0, 0))
        bought = self._draw_engine(railway, self.engine, picture)
        imgui.end_child()
        return bought

    def _engine_row(
        self, railway: Railway, name: str, summary: Summary, picture: EnginePicture
    ) -> None:
        """An engine in the list: its small picture, its name and price over its speed, the cars
        it pulls and how far it runs, so engines compare without picking each."""
        engine = ENGINES[name]
        line = imgui.get_text_line_height()
        height = max(THUMB[1], 2 * line) + 10
        if imgui.selectable(f"##{name}", self.engine == name, 0, (0, height))[0]:
            self.engine = name
        spot(f"engine:{name}")
        tip(summary(engine, railway.fuel_cost(name)))
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        draw_list = imgui.get_window_draw_list()
        _draw_thumb(draw_list, name, picture, (low.x + 4, low.y + (height - THUMB[1]) / 2))
        left = low.x + THUMB[0] + 12
        top = low.y + (height - 2 * line) / 2
        price = dollars(engine.price)
        affordable = railway.finances.can_afford(engine.price)
        width = imgui.calc_text_size(price).x + 14
        chip_low = (high.x - width - 4, top)
        chip_high = (high.x - 4, top + line + 2)
        draw_list.add_rect_filled(chip_low, chip_high, color_u32(palette.BEIGE), (line + 2) / 2)
        draw_list.add_text(
            (chip_low[0] + 7, top + 1), color_u32(BRASS if affordable else TEXT_DIM), price
        )
        draw_list.push_clip_rect((left, low.y), (chip_low[0] - 4, high.y), True)
        draw_list.add_text((left, top), color_u32(TEXT), engine.title)
        draw_list.pop_clip_rect()
        range_text = f"{engine.tank:.0f} cells" if engine.tank else "no fuel stops"
        stats = DOT.join((f"{engine.kmh:.0f} km/h", cars_pulled(engine), range_text))
        draw_list.push_clip_rect((left, low.y), (high.x - 4, high.y), True)
        draw_list.add_text((left, top + line + 2), color_u32(TEXT_DIM), stats)
        draw_list.pop_clip_rect()
        imgui.dummy((0, ROW_GAP))

    def _draw_engine(self, railway: Railway, name: str, picture: EnginePicture) -> str | None:
        """The engine picked: its picture and figures, which scroll on their own, over the
        schedule it is to run and the Buy button, which stay at the bottom in sight."""
        engine = ENGINES[name]
        schedules = railway.schedules
        schedule = None if self.schedule is None else schedules.named(self.schedule)
        cannot = "" if schedule is None else self.cannot_run(railway, schedule, name)
        warning = f"{fa.ICON_FA_EXCLAMATION_TRIANGLE}  Would stand: {cannot}"
        style = imgui.get_style()
        footer = (
            imgui.get_frame_height_with_spacing() + kit.button_height() + 3 * style.item_spacing.y
        )
        if cannot:
            room = imgui.get_content_region_avail().x
            footer += imgui.calc_text_size(warning, wrap_width=room).y + style.item_spacing.y
        imgui.begin_child("figures", (0, -footer))
        self._draw_figures(railway, name, picture)
        imgui.end_child()
        imgui.separator()
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Runs")
        imgui.same_line()
        imgui.set_next_item_width(320)
        new = "A new schedule of its own"
        if imgui.begin_combo("##runs", new if schedule is None else schedules.title(schedule)):
            if imgui.selectable(new, schedule is None)[0]:
                self.schedule = None
            for other in schedules.all:
                if (
                    other.stops
                    and imgui.selectable(
                        f"{schedules.title(other)}##{other.name}", other is schedule
                    )[0]
                ):
                    self.schedule = other.name
            imgui.end_combo()
        tip("The schedule it runs: its stops and the cars taken on at each, shared by its trains")
        if cannot:
            imgui.push_text_wrap_pos(0.0)
            colored(GONE, warning)
            imgui.pop_text_wrap_pos()
        affordable = railway.finances.can_afford(engine.price)
        imgui.begin_disabled(not affordable)
        label = f"{fa.ICON_FA_SHOPPING_CART}  Buy for {dollars(engine.price)}"
        clicked = kit.button(label, (-1, 0), main=True)
        spot("buy_engine")
        imgui.end_disabled()
        if not affordable:
            tip("Not enough money", disabled=True)
        if not clicked:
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
        """The engine in its display case, its name in spaced capitals with its line, and what
        it can do on cards with icons, FIGURE_COLUMNS side by side."""
        engine = ENGINES[name]
        BuyScreen._draw_picture(name, picture)
        imgui.spacing()
        draw_list = imgui.get_window_draw_list()
        at = imgui.get_cursor_screen_pos()
        title = engine.title.upper()
        spaced_text(draw_list, (at.x, at.y), title, palette.INK, 1.2)
        imgui.dummy((spaced(title, 1.2), imgui.get_font_size() * 1.2 + 4))
        imgui.same_line(0, 12)
        kit.chip(engine.kind.value.capitalize(), "The line it belongs to")
        imgui.spacing()
        figures = engine_figures(engine, railway.fuel_cost(name), OPENED_BY.get(name))
        room = imgui.get_content_region_avail().x
        width = (room - (FIGURE_COLUMNS - 1) * FIGURE_GAP) / FIGURE_COLUMNS
        for number, (label, value) in enumerate(figures):
            if number % FIGURE_COLUMNS:
                imgui.same_line(0, FIGURE_GAP)
            icon = FIGURE_ICONS.get(label, chr(0xF05A))
            kit.stat_tile(icon, label, value, width, FIGURE_TIPS.get(label, ""))
            if number % FIGURE_COLUMNS == FIGURE_COLUMNS - 1:
                imgui.dummy((0, FIGURE_GAP - imgui.get_style().item_spacing.y))

    @staticmethod
    def _draw_picture(name: str, picture: EnginePicture) -> None:
        """The engine big, as many whole times as fit, drawn fine in a display case."""
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        _, (width, height) = picture(name, density)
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


def _draw_thumb(
    draw_list: imgui.ImDrawList, name: str, picture: EnginePicture, low: tuple[float, float]
) -> None:
    """An engine's picture shrunk to fit THUMB at a place on the screen, on a beige ground."""
    draw_list.add_rect_filled(
        low, (low[0] + THUMB[0], low[1] + THUMB[1]), color_u32(palette.BEIGE), 5.0
    )
    density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
    texture, (width, height) = picture(name, density)
    scale = min((THUMB[0] - 6) / width, (THUMB[1] - 4) / height)
    left = low[0] + (THUMB[0] - width * scale) / 2
    top = low[1] + (THUMB[1] - height * scale) / 2
    draw_list.add_image(texture, (left, top), (left + width * scale, top + height * scale))

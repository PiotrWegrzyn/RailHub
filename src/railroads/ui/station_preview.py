"""What a station reaches (railroads.sim.station_trade.StationPreview): its supply, what it gathers
each month from what the buildings around had left over; its demand, what the buildings it hands
out to are still short of; and the points of each kind of building it hands goods out to. A card
in the map's top left below the status strip shows them for the first month of a station being
placed, and the station window shows the buildings for a station built."""

from imgui_bundle import imgui

from railroads.sim.station_trade import StationPreview
from railroads.ui.iso_camera import Vec2
from railroads.ui.ornate import hover_card
from railroads.ui.palette import DEMAND_MARK, SUPPLY_MARK, Rgba
from railroads.ui.theme import BRASS, colored, draw_swatch, goods_inline
from railroads.words import plural, times_over

PREVIEW_WIDTH = 390.0
# How faint amounts are that its first month may still change.
UNCOUNTED = 0.45


def preview_lines(preview: StationPreview) -> list[str]:
    """A line for each kind of building the station would hand goods out to: how many there
    are and the points they give together."""
    lines = []
    for kind, many, points, value in preview.reached:
        total = many * value
        named = times_over(kind.value, many)
        lines.append(f"{named}: {total} {points.value} {plural('point', total)}")
    return lines


def draw_station_preview(preview: StationPreview, top_left: Vec2, counted: bool = True) -> None:
    """The card of a station being placed, its amounts faint until its first month is `counted`."""
    with hover_card("##station preview", top_left, PREVIEW_WIDTH) as shown:
        if shown:
            draw_preview_body(preview, counted)


def draw_preview_body(preview: StationPreview, counted: bool = True) -> None:
    """What a station about to be built would have in its first month, in the words of a standing
    one's window: its supply and its demand, each with the colour the map shows its cells in, and
    the buildings it hands goods out to."""
    imgui.text_disabled("Its first month, joined to another station")
    imgui.spacing()
    faded = imgui.get_style().alpha * (1.0 if counted else UNCOUNTED)
    for mark, name, goods, none in (
        (SUPPLY_MARK, "Supply", preview.gathers, "nothing left over around"),
        (DEMAND_MARK, "Demand", preview.short, "nothing wanted"),
    ):
        _heading(mark, name)
        imgui.push_style_var(imgui.StyleVar_.alpha.value, faded)
        goods_inline(goods, none)
        if mark == SUPPLY_MARK and preview.later:
            imgui.text_disabled("Later, once the works have used up their stocks")
            goods_inline(preview.later, least=0.0)
        imgui.pop_style_var()
        imgui.spacing()
    colored(BRASS, "Hands goods out to")
    lines = preview_lines(preview)
    if not lines:
        imgui.text_disabled("no buildings")
    for line in lines:
        imgui.text(line)


def _heading(mark: Rgba, name: str) -> None:
    """A heading after a hexagon in the colour the map marks it in."""
    size = imgui.get_text_line_height()
    imgui.dummy((size, size))
    low = imgui.get_item_rect_min()
    centre = (low.x + size / 2, low.y + size / 2)
    draw_swatch(imgui.get_window_draw_list(), centre, size * 0.45, mark, False)
    imgui.same_line(0, 6)
    colored(BRASS, name)

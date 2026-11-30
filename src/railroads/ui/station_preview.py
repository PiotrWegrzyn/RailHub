"""What a station reaches (railroads.sim.station_trade.StationPreview): what it gathers each month
from what the buildings around had left over, what the buildings it hands out to are still short
of, and the points of each kind of building it hands goods out to. A card
in the map's top left below the status strip shows it while a station is being placed, and the
station window shows it for a station built."""

from imgui_bundle import imgui

from railroads.sim.station_trade import StationPreview
from railroads.ui.iso_camera import Vec2
from railroads.ui.ornate import hover_card
from railroads.ui.theme import BRASS, colored, goods_inline
from railroads.words import plural, times_over

PREVIEW_WIDTH = 390.0


def preview_lines(preview: StationPreview) -> list[str]:
    """A line for each kind of building the station would hand goods out to: how many there
    are and the points they give together."""
    lines = []
    for kind, many, points, value in preview.reached:
        total = many * value
        named = times_over(kind.value, many)
        lines.append(f"{named}: {total} {points.value} {plural('point', total)}")
    return lines


def draw_station_preview(preview: StationPreview, top_left: Vec2) -> None:
    with hover_card("##station preview", top_left, PREVIEW_WIDTH) as shown:
        if shown:
            draw_preview_body(preview)


def draw_preview_body(preview: StationPreview, built: bool = False) -> None:
    """What a station reaches, worded for one about to be built or, if `built`, one standing:
    first what it gathers and what the buildings around are short of, so the player sees what
    of it the station hands out on the spot and what is left for trains to bring or take."""
    colored(BRASS, "It gathers each month" if built else "A station here would gather each month")
    goods_inline(preview.gathers, "nothing left over around")
    imgui.spacing()
    colored(BRASS, "Short around it each month")
    goods_inline(preview.short, "nothing")
    imgui.spacing()
    colored(BRASS, "It hands goods out to" if built else "A station here hands goods out to")
    lines = preview_lines(preview)
    if not lines:
        imgui.text_disabled("no buildings")
    for line in lines:
        imgui.text(line)

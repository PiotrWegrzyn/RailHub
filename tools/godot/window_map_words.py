"""The words of what stands over the map: the build bar's hints and tips, the lenses and what their
colours mean."""

from railroads.sim.demolition import BulldozeFilter
from railroads.sim.track_rules import Bridge
from railroads.ui import build_menu, map_overlays, wires_lens
from railroads.ui.build_menu import Tool
from railroads.ui.map_view import LENSES
from railroads.ui.palette import Rgba

# The tools' names as the windows and the building tools say them (godot/game/windows/stage.gd).
TOOLS = {
    Tool.STATION: "station",
    Tool.TRACK: "track",
    Tool.BULLDOZE: "bulldoze",
    Tool.MOVE_STATION: "move_station",
    Tool.ADD_PLATFORM: "platform",
    Tool.ADD_FACILITY: "facility",
}


def hexed(colour: Rgba) -> str:
    return "".join(f"{round(max(0.0, min(1.0, part)) * 255):02x}" for part in colour)


def legend(entries: tuple[tuple[Rgba, str, bool], ...]) -> list[dict[str, object]]:
    return [{"colour": hexed(colour), "name": name, "edge": edge} for colour, name, edge in entries]


def build() -> dict[str, object]:
    return {
        "hints": {TOOLS[tool]: hint for tool, hint in build_menu.HINTS.items()}
        | {"tracks_only": build_menu.TRACKS_ONLY_HINT},
        "details": {TOOLS[tool]: told for tool, told in build_menu.DETAILS.items()},
        "reach": legend(build_menu.REACH_LEGEND),
        "tools": [
            {"tool": TOOLS[tool], "label": label, "tip": tip}
            for tool, label, tip in build_menu.TOOL_BUTTONS
        ],
        "clear": [
            {"only": only.value, "tip": tip}
            for only, tip in build_menu.FILTER_BUTTONS
            if only in BulldozeFilter
        ],
        "widths": [
            {"width": label.lower(), "label": label, "tip": tip}
            for _, label, tip in build_menu.WIDTH_BUTTONS
        ],
        "electric": build_menu.ELECTRIC_TIP,
        "maglev": build_menu.MAGLEV_TIP,
        "auto_bridge": build_menu.AUTO_BRIDGE_TIP,
        "bridges": {bridge.name.lower(): build_menu.bridge_tip(bridge) for bridge in Bridge},
    }


def lenses() -> dict[str, object]:
    return {
        "lenses": [
            {"lens": lens.value, "icon": icon, "name": name, "what": what}
            for lens, icon, name, what in LENSES
        ],
        "satisfaction": {
            "title": map_overlays.MOODS_TITLE,
            "legend": legend(map_overlays.MOODS_LEGEND),
        },
        "towns": {"title": map_overlays.TOWNS_TITLE, "note": map_overlays.TOWNS_NOTE},
        "wires": {
            "title": wires_lens.WIRES_TITLE,
            "help": wires_lens.WIRES_HELP,
            "legend": legend(wires_lens.WIRES_LEGEND),
        },
    }

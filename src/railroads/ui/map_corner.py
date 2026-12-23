"""The buttons over the bottom right corner of the map, above the minimap (railroads.ui.map_view):
rows of as many each on one piece of wood, with their names where there is room for them."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from imgui_bundle import imgui

from railroads.ui import kit
from railroads.ui.palette import WALNUT
from railroads.ui.spotlight import spot, unlocked
from railroads.ui.theme import OVERLAY_FLAGS, toggle_button

type Vec2 = tuple[float, float]

# How wide a button showing its icon alone is, and how far from the build bar they all keep.
ICON_WIDTH = 36.0
GAP = 8.0


@dataclass(frozen=True)
class CornerButton:
    """A button of the corner: its icon and name, what it says on hover and does when pressed,
    whether what it turns on is on, and the tutorial's name for it (railroads.ui.spotlight) if a
    step may lock it."""

    icon: str
    name: str
    what: str
    press: Callable[[], None]
    on: bool = False
    lock: str = ""

    @property
    def label(self) -> str:
        return f"{self.icon}  {self.name}"

    def draw(self, width: float, named: bool) -> None:
        label = self.label if named else f"{self.icon}##{self.name}"
        if not self.lock:
            pressed = toggle_button(label, self.on, self.what, (width, 0))
        else:
            with unlocked(self.lock, self.on):
                pressed = toggle_button(label, self.on, self.what, (width, 0))
            spot(self.lock)
        if pressed:
            self.press()


def draw_corner(
    rows: Sequence[Sequence[CornerButton]],
    foot: Vec2,
    width: float | None,
    bar: tuple[Vec2, Vec2],
) -> Vec2:
    """Draws the buttons with the bottom right corner of their wood at `foot`: `width` wide, as the
    minimap under them is, or, with None there, as wide as the build `bar`, whose corners are given,
    leaves room for, and over the bar where it leaves none. Returns their top left corner."""
    style = imgui.get_style()
    gap, padding = style.item_spacing, style.window_padding
    count = len(rows[0])
    around = 2 * padding.x + (count - 1) * gap.x
    words = 2 * style.frame_padding.x
    names = [
        max(imgui.calc_text_size(button.label).x for button in column) + words
        for column in zip(*rows, strict=True)
    ]
    if width is not None:
        widths = [(width - around) / count] * count
        named = max(names) <= widths[0]
    else:
        room = foot[0] - bar[1][0] - GAP
        named = sum(names) + around <= room or count * ICON_WIDTH + around > room
        widths = names if named else [ICON_WIDTH] * count
        width = sum(widths) + around
        if width > room:
            foot = (foot[0], min(foot[1], bar[0][1] - GAP))
    height = len(rows) * (imgui.get_frame_height() + gap.y) - gap.y + 2 * padding.y
    top = foot[1] - height
    left = foot[0] - width
    imgui.set_next_window_pos((left, top))
    imgui.set_next_window_size((width, height))
    imgui.push_style_color(imgui.Col_.window_bg, imgui.ImVec4(*WALNUT))
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(0, 0, 0, 0))
    flags = OVERLAY_FLAGS & ~imgui.WindowFlags_.always_auto_resize.value
    imgui.begin("##map corner", None, flags | imgui.WindowFlags_.no_move.value)
    imgui.pop_style_color(2)
    kit.draw_wood()
    with kit.wood_buttons():
        for row in rows:
            for number, (button, wide) in enumerate(zip(row, widths, strict=True)):
                if number:
                    imgui.same_line()
                button.draw(wide, named)
    imgui.end()
    return left, top

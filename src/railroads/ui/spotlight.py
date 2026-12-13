"""Pulsing brass frames round what the tutorial wants clicked (railroads.tutorial.steps): the
windows call spot() with a name after each button the tutorial may point at, and the ones it
wants this frame (want) are framed, with an arrow between them where one is to be dragged onto the
other."""

import math
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from imgui_bundle import hello_imgui, imgui

from railroads.ui.theme import BRASS, rgba_u32, tip

# How fast the frames pulse, in beats a second, and how far they reach past what they frame.
PULSE_HZ = 1.5
REACH = 3.0

# How thick the arrow from a good to the car to drop it on is, and how big its head.
ARROW_WIDTH = 4.0
ARROW_HEAD = 13.0

_wanted: list[str] = []
# Those of them scrolled into sight already, once each, and where each was drawn last.
_shown: set[str] = set()
_places: dict[str, tuple[imgui.ImVec2, imgui.ImVec2]] = {}
_drag: list[bool] = [False]
# The buttons that work while a step of the tutorial locks the rest; None while nothing is locked.
_working: list[frozenset[str] | None] = [None]
# What a locked button says on hover.
LOCKED = "Locked: this step of the tutorial doesn't need it"


def want(names: Iterable[str], drag: bool = False) -> None:
    """The names to frame from now on; with `drag` an arrow leads from the first to the second."""
    names = list(names)
    if names != _wanted:
        _wanted[:] = names
        _shown.clear()
    _drag[0] = drag and len(names) == 2
    _places.clear()


def wanted() -> frozenset[str]:
    return frozenset(_wanted)


def lock_but(names: Iterable[str] | None) -> None:
    """Locks every button that has a lock (unlocked) but the ones of these names, with their keys;
    None locks none."""
    _working[0] = None if names is None else frozenset(names)


def locked(name: str) -> bool:
    return _working[0] is not None and name not in _working[0]


@contextmanager
def unlocked(name: str, on: bool = False) -> Iterator[None]:
    """Draws a button greyed out while it is locked, unless it is `on`, so that what is open can
    always be closed with it."""
    shut = locked(name) and not on
    imgui.begin_disabled(shut)
    yield
    imgui.end_disabled()
    if shut:
        tip(LOCKED, disabled=True)


def wants_any(*starts: str) -> bool:
    """Whether a name wanted begins with one of these and has yet to be scrolled into sight."""
    return any(name.startswith(starts) and name not in _shown for name in _wanted)


def pulse() -> float:
    """Where the pulse is, from 0 to 1."""
    return 0.5 + 0.5 * math.sin(time.monotonic() * PULSE_HZ * 2 * math.pi)


def pulsing_brass() -> tuple[float, float, float, float]:
    return (*BRASS[:3], 0.45 + 0.55 * pulse())


def spot(name: str) -> None:
    """Frames the item just drawn if the tutorial wants it, scrolling it into sight once."""
    if name not in _wanted:
        return
    if name not in _shown:
        _shown.add(name)
        # What is dragged lies just under what it is dropped on, so that one in the middle of its
        # window leaves both in sight.
        if not _drag[0]:
            imgui.internal.scroll_to_item(imgui.internal.ScrollFlags_.keep_visible_center_y.value)
        elif name == _wanted[1]:
            imgui.internal.scroll_to_item(imgui.internal.ScrollFlags_.always_center_y.value)
        hello_imgui.request_refresh()
    if not imgui.is_item_visible():
        return
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    frame(low, high)
    _places[name] = low, high
    if _drag[0] and len(_places) == 2:
        _arrow(_places[_wanted[0]], _places[_wanted[1]])


def _arrow(
    start: tuple[imgui.ImVec2, imgui.ImVec2], end: tuple[imgui.ImVec2, imgui.ImVec2]
) -> None:
    """An arrow from the top of one framed item to the bottom of the other, above it, a dot
    running along it the way to drag."""
    x0, y0 = (start[0].x + start[1].x) / 2, start[0].y + 6.0
    x1, y1 = (end[0].x + end[1].x) / 2, end[1].y + 4.0
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    along, up = (x1 - x0) / length, (y1 - y0) / length
    neck = (x1 - along * ARROW_HEAD, y1 - up * ARROW_HEAD)
    side = ARROW_HEAD * 0.6
    colour = rgba_u32((*BRASS[:3], 0.95))
    draw_list = imgui.get_foreground_draw_list()
    draw_list.add_line((x0, y0), neck, colour, ARROW_WIDTH)
    draw_list.add_triangle_filled(
        (x1, y1),
        (neck[0] - up * side, neck[1] + along * side),
        (neck[0] + up * side, neck[1] - along * side),
        colour,
    )
    gone = time.monotonic() % 1.0
    draw_list.add_circle_filled(
        (x0 + (neck[0] - x0) * gone, y0 + (neck[1] - y0) * gone), ARROW_WIDTH * 1.6, colour
    )


def frame(low: imgui.ImVec2, high: imgui.ImVec2) -> None:
    """A pulsing frame round a rectangle on the screen, kept moving. It is drawn with the current
    window, so windows in front of it hide it as they hide what it frames, but past its edges."""
    reach = REACH + 2.0 * pulse()
    draw_list = imgui.get_window_draw_list()
    draw_list.push_clip_rect_full_screen()
    draw_list.add_rect(
        (low.x - reach, low.y - reach),
        (high.x + reach, high.y + reach),
        rgba_u32(pulsing_brass()),
        6.0,
        3.0,
    )
    draw_list.pop_clip_rect()
    hello_imgui.request_refresh()

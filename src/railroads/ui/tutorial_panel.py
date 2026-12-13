"""The tutorial's window (railroads.tutorial.steps): the step shown, what it explains and what to
do. A step done goes on by itself, a bar on Next running out until then, and the arrow beside it
goes back. What to click is framed on the screen and marked on the map
(railroads.ui.spotlight). Its cross folds it away to a small plate, which opens it again."""

from collections.abc import Iterator
from contextlib import contextmanager
from enum import Enum

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.tutorial.steps import STEPS, Step, Tutorial, chapter_of
from railroads.ui import kit, spotlight
from railroads.ui.ornate import keep_in_front
from railroads.ui.palette import BRONZE, WALNUT
from railroads.ui.theme import (
    BRASS,
    CARDS_WIDTH,
    GROWN,
    OVERLAY_FLAGS,
    SIDE_WINDOW_TOP,
    colored,
    rgba_u32,
    tip,
)

WIDTH = CARDS_WIDTH
MARGIN = 16.0
# How much of the screen's width the strip along the bottom leaves free at either end, for the
# buttons of the supply and demand boards, and how far up it stands.
STRIP_ENDS = 210.0
STRIP_UP = 12.0
NEXT = f"Next  {fa.ICON_FA_ARROW_RIGHT}"
BACK = f"{fa.ICON_FA_ARROW_LEFT}##back"
NEXT_WIDTH = 110.0
# The mouse anywhere on the window, on a button of it too.
HOVERED = (
    imgui.HoveredFlags_.root_and_child_windows.value
    | imgui.HoveredFlags_.allow_when_blocked_by_active_item.value
)


class Place(Enum):
    """Where the tutorial stands, the window's place and its corner there."""

    # In the column along the right edge, under the compass.
    RIGHT = "right"
    # Along the left edge, clear of the lenses over the minimap and what they say.
    LEFT = "left"
    # Over the foot of the list on the left of the trains window, clear of the stops and the map.
    BOTTOM_LEFT = "bottom left"
    # One line along the bottom, between the buttons of the supply and demand boards.
    STRIP = "strip"


def draw_tutorial(tutorial: Tutorial, place: Place = Place.RIGHT, in_front: bool = True) -> None:
    """Draws the step shown, if the tutorial is open, in front of the other windows if
    `in_front`. The mouse on it, or folding it away, keeps a step done from going on by itself."""
    step = tutorial.current
    if step is None:
        return
    if tutorial.folded:
        _draw_plate(tutorial, place, in_front)
    elif place == Place.STRIP:
        _draw_strip(tutorial, step, in_front)
    else:
        _draw_window(tutorial, step, place, in_front)


def _stand(place: Place, fixed: bool = False) -> None:
    """Puts the next window in its place: for good if it is `fixed` or over another window, and
    otherwise until the player drags it."""
    display = imgui.get_io().display_size
    always = imgui.Cond_.always.value
    once = always if fixed else imgui.Cond_.appearing.value
    if place == Place.BOTTOM_LEFT:
        imgui.set_next_window_pos((MARGIN + 4, display.y - MARGIN - 4), always, (0.0, 1.0))
    elif place == Place.STRIP:
        imgui.set_next_window_pos((display.x / 2, display.y - STRIP_UP), always, (0.5, 1.0))
    elif place == Place.LEFT:
        imgui.set_next_window_pos((MARGIN, SIDE_WINDOW_TOP), once)
    else:
        imgui.set_next_window_pos((display.x - MARGIN, SIDE_WINDOW_TOP), once, (1.0, 0.0))


def _draw_window(tutorial: Tutorial, step: Step, place: Place, in_front: bool) -> None:
    display = imgui.get_io().display_size
    _stand(place)
    imgui.set_next_window_size_constraints((WIDTH, 0), (WIDTH, 1e6))
    flags = (
        imgui.WindowFlags_.no_collapse.value
        | imgui.WindowFlags_.no_saved_settings.value
        | imgui.WindowFlags_.always_auto_resize.value
    )
    expanded, still_open = kit.begin_window(
        f"Tutorial###tutorial {place.value}",
        fa.ICON_FA_GRADUATION_CAP,
        flags,
        subtitle=_count(tutorial),
    )
    if in_front:
        keep_in_front()
    keep_on_screen(display)
    if expanded:
        imgui.push_text_wrap_pos(0.0)
        kit.section(step.title)
        for paragraph in step.text:
            imgui.text(paragraph)
            imgui.spacing()
        _draw_task(tutorial, step)
        if told := tutorial.told.get(tutorial.step):
            imgui.spacing()
            imgui.text(told)
        imgui.pop_text_wrap_pos()
        imgui.spacing()
        _draw_buttons(tutorial, step)
    tutorial.held = imgui.is_window_hovered(HOVERED)
    kit.end_window()
    if not still_open:
        tutorial.folded = True


def _look(step: Step) -> str:
    """What a step that had something opened says while the player looks at it."""
    return f"Have a good look. The tutorial goes on when you {step.looks}."


def _draw_task(tutorial: Tutorial, step: Step) -> None:
    if not step.task:
        return
    if tutorial.done:
        colored(GROWN, f"{fa.ICON_FA_CHECK}  {step.task}")
        if tutorial.looking and tutorial.left is not None:
            imgui.text_disabled(_look(step))
    else:
        colored(BRASS, f"{fa.ICON_FA_HAND_POINT_RIGHT}  {step.task}")


def _draw_buttons(tutorial: Tutorial, step: Step) -> None:
    """Back, and Next once the step is done, or Finish on the last one; at the end of a chapter
    before the last both, the next chapter and leaving off there."""
    if tutorial.can_go_back:
        if kit.button(BACK):
            tutorial.back()
            return
        tip("Back to the step before")
        imgui.same_line()
    if not tutorial.done:
        if kit.button("Skip this step"):
            tutorial.skip()
        return
    last = tutorial.step == len(STEPS) - 1
    label = "Finish" if last else "Next chapter" if tutorial.ends_chapter else NEXT
    pressed = kit.button(label, (NEXT_WIDTH, 0), True)
    _mark_next(tutorial, step)
    if pressed:
        if last:
            tutorial.closed = True
        else:
            tutorial.next()
        return
    if tutorial.ends_chapter and not last and kit.button("Stop here"):
        tutorial.closed = True


def _mark_next(tutorial: Tutorial, step: Step) -> None:
    """Marks the Next just drawn: a bar along its foot running out until the step goes on by
    itself, or a frame if it waits for the click."""
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    if tutorial.left is None:
        if step.task:
            spotlight.frame(low, high)
    elif not tutorial.looking:
        left, right = low.x + 8, high.x - 8
        reach = left + (right - left) * max(tutorial.left, 0.0) / tutorial.wait
        imgui.get_window_draw_list().add_rect_filled(
            (left, high.y - 6), (reach, high.y - 3), rgba_u32(BRONZE), 1.5
        )


def _draw_strip(tutorial: Tutorial, step: Step, in_front: bool) -> None:
    """The step's task on one line, with Back, and Next once it is done."""
    room = imgui.get_io().display_size.x - 2 * STRIP_ENDS
    _stand(Place.STRIP)
    with _plate(in_front):
        if tutorial.can_go_back:
            back = imgui.button(BACK)
            tip("Back to the step before")
            imgui.same_line(0, 12)
            if back:
                tutorial.back()
        imgui.align_text_to_frame_padding()
        icon = fa.ICON_FA_CHECK if tutorial.done else fa.ICON_FA_HAND_POINT_RIGHT
        looking = tutorial.looking and tutorial.left is not None
        text = _look(step) if looking else step.task or step.title
        imgui.text(kit.shortened(f"{icon}  {text}", room - 170))
        if tutorial.done:
            imgui.same_line(0, 12)
            pressed = imgui.button(NEXT)
            _mark_next(tutorial, step)
            if pressed:
                tutorial.next()
        tutorial.held = imgui.is_window_hovered(HOVERED)


def _draw_plate(tutorial: Tutorial, place: Place, in_front: bool) -> None:
    """The tutorial folded away: a small plate that opens it again."""
    _stand(place, fixed=True)
    with _plate(in_front):
        if imgui.button(f"{fa.ICON_FA_GRADUATION_CAP}  {_count(tutorial)}"):
            tutorial.folded = False
    tutorial.held = True


@contextmanager
def _plate(in_front: bool) -> Iterator[None]:
    """A small plate of walnut over everything, as wide as what it holds."""
    imgui.push_style_var(imgui.StyleVar_.window_rounding.value, 10.0)
    imgui.push_style_var(imgui.StyleVar_.window_padding.value, imgui.ImVec2(10, 6))
    imgui.push_style_color(imgui.Col_.window_bg, imgui.ImVec4(*WALNUT))
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(0, 0, 0, 0))
    imgui.begin("##tutorial plate", None, flags=OVERLAY_FLAGS)
    imgui.pop_style_color(2)
    kit.draw_wood()
    if in_front:
        keep_in_front()
    with kit.wood_buttons():
        yield
    imgui.end()
    imgui.pop_style_var(2)


def _count(tutorial: Tutorial) -> str:
    """The chapter and how far through it the player is."""
    chapter = chapter_of(tutorial.step)
    return f"{chapter.title}, {tutorial.step - chapter.first + 1} of {len(chapter.steps)}"


def keep_on_screen(display: imgui.ImVec2) -> None:
    """Moves the window begun last back onto the screen if any of it lies past an edge, as it
    does once the screen shrinks after it was placed."""
    window = imgui.internal.get_current_window().root_window
    pos, size = window.pos, window.size
    x = min(max(pos.x, 0.0), max(display.x - size.x, 0.0))
    y = min(max(pos.y, 0.0), max(display.y - size.y, 0.0))
    if (x, y) != (pos.x, pos.y):
        imgui.internal.set_window_pos(window, imgui.ImVec2(x, y))

"""The tutorial's window (railroads.tutorial.steps): the step shown, what it explains and what to
do. A step done goes on by itself, a bar on Next running out until then, and the arrow beside it
goes back. What to click is framed on the screen and marked on the map
(railroads.ui.spotlight). It has no cross: it stays until the tutorial is over."""

from enum import Enum

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.tutorial.steps import STEPS, Step, Tutorial, chapter_of
from railroads.ui import kit, spotlight
from railroads.ui.ornate import keep_in_front
from railroads.ui.palette import BRONZE
from railroads.ui.theme import (
    BRASS,
    CARDS_WIDTH,
    GROWN,
    SIDE_WINDOW_TOP,
    colored,
    rgba_u32,
    tip,
)

WIDTH = CARDS_WIDTH
MARGIN = 16.0
# How far it keeps from the buttons over the minimap where it stands beside them, and how much
# of the column over them has to be free for it to stand there while a station is to be built.
GAP = 8.0
STATION_HEIGHT = 390.0
# How wide the column along the right edge is that it stands in.
COLUMN = WIDTH + 2 * MARGIN
NEXT = f"Next  {fa.ICON_FA_ARROW_RIGHT}"
BACK = f"{fa.ICON_FA_ARROW_LEFT}##back"
NEXT_WIDTH = 110.0
# What it says when the work of a step before is gone, over what that step asked for.
STANDING = (
    "Trains wait at their stops while you set up their schedule. Press Done or close the window."
)
GONE = "Something this step needs is gone. Put it back first:"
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
    # Beside the buttons over the minimap, clear of those zooming the map: with a station in hand
    # the wheel turns it, and a low screen has no room for both in one column.
    BESIDE = "beside"
    # Over the foot of the list on the left of the trains window, clear of the stops and the map.
    BOTTOM_LEFT = "bottom left"


def draw_tutorial(
    tutorial: Tutorial, place: Place = Place.RIGHT, in_front: bool = True, beside: float = 0.0
) -> None:
    """Draws the step shown, if the tutorial is open, in front of the other windows if
    `in_front`; `beside` is where the buttons over the minimap begin. The mouse on it keeps a
    step done from going on by itself."""
    step = tutorial.current
    if step is not None:
        _draw_window(tutorial, step, place, in_front, beside)


def _stand(place: Place, beside: float) -> None:
    """Puts the next window in its place: for good if it is over another window, and otherwise
    until the player drags it."""
    display = imgui.get_io().display_size
    always = imgui.Cond_.always.value
    once = imgui.Cond_.appearing.value
    if place == Place.BOTTOM_LEFT:
        imgui.set_next_window_pos((MARGIN + 4, display.y - MARGIN - 4), always, (0.0, 1.0))
    elif place == Place.LEFT:
        imgui.set_next_window_pos((MARGIN, SIDE_WINDOW_TOP), once)
    elif place == Place.BESIDE:
        imgui.set_next_window_pos((beside - GAP, SIDE_WINDOW_TOP), once, (1.0, 0.0))
    else:
        imgui.set_next_window_pos((display.x - MARGIN, SIDE_WINDOW_TOP), once, (1.0, 0.0))


def _draw_window(
    tutorial: Tutorial, step: Step, place: Place, in_front: bool, beside: float
) -> None:
    display = imgui.get_io().display_size
    _stand(place, beside)
    imgui.set_next_window_size_constraints((WIDTH, 0), (WIDTH, 1e6))
    flags = (
        imgui.WindowFlags_.no_collapse.value
        | imgui.WindowFlags_.no_saved_settings.value
        | imgui.WindowFlags_.always_auto_resize.value
    )
    expanded, _ = kit.begin_window(
        f"Tutorial###tutorial {place.value}",
        fa.ICON_FA_GRADUATION_CAP,
        flags,
        subtitle=_count(tutorial),
        closes=False,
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


def _look(step: Step) -> str:
    """What a step that had something opened says while the player looks at it."""
    return f"Have a good look. The tutorial goes on when you {step.looks}."


def _draw_task(tutorial: Tutorial, step: Step) -> None:
    if tutorial.asked is not None and tutorial.asked is not step:
        imgui.text(GONE)
        colored(BRASS, f"{fa.ICON_FA_HAND_POINT_RIGHT}  {tutorial.asked.task}")
        return
    if not step.task:
        return
    if tutorial.standing and not tutorial.done:
        colored(BRASS, f"{fa.ICON_FA_HAND_POINT_RIGHT}  {STANDING}")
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

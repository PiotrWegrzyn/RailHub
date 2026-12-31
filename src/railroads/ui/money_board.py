"""The board with the company's money, hanging from the middle of the top bar: on a cream page in a
walnut frame the cash, large, over what last month brought in, or on cherry over the months left
while it is below nothing, and beside it the company's worth over its goal
(railroads.sim.company). Both tell on hover what they are made of."""

from dataclasses import dataclass

from imgui_bundle import imgui

from railroads.sim.clock import END_YEAR
from railroads.sim.company import Goal
from railroads.sim.finance import Finances
from railroads.sim.game import Game
from railroads.ui import kit
from railroads.ui.goal_view import WORTH, worth_tip
from railroads.ui.palette import BONE, BRONZE, CHERRY, CREAM, HAIRLINE, INK, MUTED, OLIVE
from railroads.ui.spotlight import spot
from railroads.ui.theme import GONE, GROWN, OVERLAY_FLAGS, TIP_WIDTH, colored, rgba_u32
from railroads.words import dollars, plural, short_dollars

# How tall the board hangs, how far down it and in from its sides its page lies and how tall that
# is, and how round the corners of the wood and the page are.
HEIGHT = 68.0
PAGE_TOP = 5.5
PAGE_SIDE = 8.0
PAGE_HEIGHT = 54.0
WOOD_ROUNDING = 12.0
PAGE_ROUNDING = 9.0
# How big the cash, the worth, the word before it and the lines under both are written, how far
# down the page the middles of the cash and of those lines lie, and the room beside each half.
CASH_SIZE = 25.0
WORTH_SIZE = 17.0
WORD_SIZE = 13.5
LINE_SIZE = 12.5
CASH_AT = 19.5
LINE_AT = 42.5
ROOM = 15.0
WORD = "Worth"
WORD_GAP = 7.0
# How far under the board what it says on hover opens, so that it hides nothing of the board.
TIP_GAP = 4.0
# The board leaves room for figures as wide as these and for the longest countdown, so it stays as
# it is while they change.
ROOMY_CASH = "$888,888"
ROOMY_WORTH = "$88.8M"
ROOMY_COUNTDOWN = "Bankrupt in 8 months"
FLAGS = (
    (OVERLAY_FLAGS & ~imgui.WindowFlags_.always_auto_resize.value)
    | imgui.WindowFlags_.no_background.value
    | imgui.WindowFlags_.no_move.value
)


@dataclass(frozen=True)
class Board:
    """What the board says and how wide its two halves are. `under` stands under the cash, None
    before any month has closed; `enough` is whether the worth reaches the goal."""

    cash: str
    under: str | None
    under_colour: tuple[float, float, float, float]
    debt: bool
    worth: str
    enough: bool
    goal: str
    halves: tuple[float, float]

    @classmethod
    def of(cls, game: Game, year: bool = True) -> Board:
        """The board of a game, its goal with the year it is set for if `year`."""
        finances, goal = game.finances, game.goal
        debt = finances.cash < 0
        came = sum(finances.last_month.values())
        under = _countdown(goal) if debt else _last_month(finances)
        value = WORTH.of(game).total
        enough = value >= goal.target
        cash, worth, aim = dollars(finances.cash), short_dollars(value), _goal(goal, enough, year)
        lines = [ROOMY_COUNTDOWN] if under is None else [ROOMY_COUNTDOWN, under]
        word = kit.sized(WORD, WORD_SIZE) + WORD_GAP
        halves = (
            max(
                *(kit.sized(text, CASH_SIZE, True) for text in (cash, ROOMY_CASH)),
                *(kit.sized(text, LINE_SIZE, True) for text in lines),
            ),
            max(
                *(word + kit.sized(text, WORTH_SIZE, True) for text in (worth, ROOMY_WORTH)),
                kit.sized(aim, LINE_SIZE),
            ),
        )
        return cls(
            cash,
            under,
            BONE if debt else OLIVE if came >= 0 else CHERRY,
            debt,
            worth,
            enough,
            aim,
            (halves[0] + 2 * ROOM, halves[1] + 2 * ROOM),
        )

    @property
    def width(self) -> float:
        """How wide the board is, its frame and all."""
        return sum(self.halves) + 2 * PAGE_SIDE


def _last_month(finances: Finances) -> str | None:
    """What the last month to close left, None before one has."""
    if not finances.last_month:
        return None
    came = sum(finances.last_month.values())
    return f"{'+' if came >= 0 else '-'}{dollars(abs(came))} last month"


def _countdown(goal: Goal) -> str:
    if goal.bankrupt is not None:
        return "Bankrupt"
    return f"Bankrupt in {goal.months_left} {plural('month', goal.months_left)}"


def _goal(goal: Goal, enough: bool, year: bool) -> str:
    """The goal and how it stands: met or missed once its day has passed, and before then reached
    while the worth is `enough` for it, or else by when it is set for if `year`."""
    target = f"goal {short_dollars(goal.target)}"
    if goal.met is not None:
        return f"{target} {'met' if goal.met else 'missed'}"
    if enough:
        return f"{target} reached"
    return f"{target} by {END_YEAR}" if year else target


def draw_money_board(game: Game, board: Board, left: float, top: float) -> None:
    """Hangs the board with its top left corner here, in a window of its own, so it lies over the
    map and keeps the mouse from it."""
    imgui.set_next_window_pos((left, top))
    imgui.set_next_window_size((board.width, HEIGHT))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    imgui.begin("##money board", None, FLAGS)
    imgui.pop_style_var(2)
    draw = imgui.get_window_draw_list()
    bottom = imgui.ImDrawFlags_.round_bottom.value
    # The rim along the top is left out of sight, so the board runs on out of the bar.
    foot = (left + board.width, top + HEIGHT)
    kit.wood_rect(draw, (left, top - 4), foot, WOOD_ROUNDING, bottom, fill=True)
    low = (left + PAGE_SIDE, top + PAGE_TOP)
    middle = low[0] + board.halves[0]
    high = (middle + board.halves[1], low[1] + PAGE_HEIGHT)
    draw.add_rect_filled(low, high, rgba_u32(CREAM), PAGE_ROUNDING)
    if board.debt:
        corners = imgui.ImDrawFlags_.round_left.value
        draw.add_rect_filled(low, (middle, high[1]), rgba_u32(CHERRY), PAGE_ROUNDING, corners)
    else:
        rule = (middle, low[1] + 9), (middle, high[1] - 9)
        draw.add_line(*rule, rgba_u32(HAIRLINE), 1.5)
    draw.add_rect(low, high, rgba_u32(BRONZE), PAGE_ROUNDING, 2.0)
    _write_cash(draw, board, low)
    _write_worth(draw, board, (middle, low[1]))
    imgui.set_cursor_screen_pos(low)
    imgui.dummy((board.halves[0], PAGE_HEIGHT))
    under = foot[1] + TIP_GAP
    if imgui.is_item_hovered():
        imgui.set_next_window_pos((low[0], under))
        _cash_tip(game)
    imgui.set_cursor_screen_pos((middle, low[1]))
    imgui.dummy((board.halves[1], PAGE_HEIGHT))
    WORTH.hovered = imgui.is_item_hovered()
    if WORTH.hovered:
        imgui.set_next_window_pos((middle, under))
        worth_tip(game.goal, WORTH.of(game))
    spot("worth")
    imgui.end()


def _write_cash(draw: imgui.ImDrawList, board: Board, low: tuple[float, float]) -> None:
    middle = low[0] + board.halves[0] / 2
    at = PAGE_HEIGHT / 2 if board.under is None else CASH_AT
    ink = BONE if board.debt else INK
    left = middle - kit.sized(board.cash, CASH_SIZE, True) / 2
    kit.sized_text(draw, (left, low[1] + at), board.cash, ink, CASH_SIZE, True)
    if board.under is not None:
        left = middle - kit.sized(board.under, LINE_SIZE, board.debt) / 2
        line = (left, low[1] + LINE_AT)
        kit.sized_text(draw, line, board.under, board.under_colour, LINE_SIZE, board.debt)


def _write_worth(draw: imgui.ImDrawList, board: Board, low: tuple[float, float]) -> None:
    middle = low[0] + board.halves[1] / 2
    word = kit.sized(WORD, WORD_SIZE) + WORD_GAP
    left = middle - (word + kit.sized(board.worth, WORTH_SIZE, True)) / 2
    # Both stand on the line the larger cash does.
    kit.sized_text(draw, (left, low[1] + CASH_AT + 3), WORD, MUTED, WORD_SIZE)
    ink = OLIVE if board.enough else INK
    at = (left + word, low[1] + CASH_AT + 1.5)
    kit.sized_text(draw, at, board.worth, ink, WORTH_SIZE, True)
    left = middle - kit.sized(board.goal, LINE_SIZE) / 2
    kit.sized_text(draw, (left, low[1] + LINE_AT), board.goal, MUTED, LINE_SIZE)


def _cash_tip(game: Game) -> None:
    """This month's and last month's books and, in debt, what comes of it."""
    finances, goal = game.finances, game.goal
    imgui.begin_tooltip()
    if finances.cash < 0 and goal.bankrupt is None:
        months = goal.months_left
        imgui.push_text_wrap_pos(imgui.get_font_size() * TIP_WIDTH)
        imgui.text(
            f"If {months} more {plural('month', months)} begin with your cash below nothing, the "
            "company goes bankrupt and the game ends."
        )
        imgui.pop_text_wrap_pos()
        imgui.separator()
    for title, books in (("This month", finances.so_far()), ("Last month", finances.last_month)):
        imgui.text(f"{title}: {dollars(sum(books.values()))}")
        for what, amount in sorted(books.items(), key=lambda item: -item[1]):
            colored(GROWN if amount >= 0 else GONE, f"   {dollars(amount)}")
            imgui.same_line()
            imgui.text_disabled(what)
    imgui.end_tooltip()

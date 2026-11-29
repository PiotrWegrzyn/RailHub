import numpy as np
import pytest

from railroads.sim.goods import FREIGHT_SHARE
from railroads.sim.ownership import LOT, SHARES
from railroads.sim.trade import SCARCE_WORTH
from railroads.ui.waiting_screen import (
    HEX_RADIUS,
    JOKE_SECONDS,
    TIP_SECONDS,
    TIPS,
    WORK,
    WORK_SECONDS,
    Pieces,
    tip_shown,
    tips_for,
    waiting_line,
)


@pytest.mark.parametrize(
    ("seconds", "line"),
    [
        (0.0, "Random bullshit coming!"),
        (JOKE_SECONDS + 0.1, WORK[0]),
        (JOKE_SECONDS + WORK_SECONDS + 0.1, WORK[1]),
    ],
)
def test_a_random_place_opens_with_the_joke_then_the_work(seconds: float, line: str) -> None:
    shown = waiting_line(seconds, random_place=True)

    assert shown == line


def test_a_ready_made_map_cycles_through_the_work_from_the_start() -> None:
    lines = [waiting_line(n * WORK_SECONDS + 0.1, random_place=False) for n in range(len(WORK) + 1)]

    assert lines == [*WORK, WORK[0]]


def test_no_line_calls_for_leeroy() -> None:
    lines = [waiting_line(n * 0.5, random_place=True) for n in range(200)]

    called = any("lero" in line.lower() or "jenkins" in line.lower() for line in lines)

    assert not called


def test_the_hexes_cover_the_whole_screen() -> None:
    pieces = Pieces.covering(800, 600, np.random.default_rng(1))
    x, y = (grid.ravel() for grid in np.meshgrid(np.linspace(0, 800, 81), np.linspace(0, 600, 61)))

    nearest = np.hypot(x[:, None] - pieces.x[None, :], y[:, None] - pieces.y[None, :]).min(axis=1)

    assert nearest.max() <= HEX_RADIUS


def test_the_hexes_hold_still_at_first_and_all_fall_out_of_sight() -> None:
    pieces = Pieces.covering(800, 600, np.random.default_rng(1))

    x, y, turn = pieces.at(0.0)

    assert np.array_equal(x, pieces.x) and np.array_equal(y, pieces.y)
    assert not turn.any()
    assert not pieces.gone(0.5, 600)
    assert pieces.gone(3.0, 600)


def test_every_tip_shows_once_in_a_wait_before_any_shows_again() -> None:
    tips = tips_for(np.random.default_rng(1))

    shown = [tip_shown(tips, n * TIP_SECONDS + 0.1) for n in range(len(TIPS) + 1)]

    assert sorted(shown[:-1]) == sorted(TIPS)
    assert shown[-1] == shown[0]
    assert "Hexagons are bestagons!" in TIPS


def test_each_wait_shows_the_tips_in_its_own_order() -> None:
    orders = {tuple(tips_for(np.random.default_rng(seed))) for seed in range(5)}

    shuffled = len(orders)

    assert shuffled > 1


def test_the_tips_give_the_freight_and_share_figures_the_game_uses() -> None:
    freight = f"Freight earns {FREIGHT_SHARE:.0%} of a good's market price, up to {SCARCE_WORTH:g}"
    shares = f"Every {LOT} shares put {LOT / SHARES:.0%} of a building's output into your stations"

    text = " ".join(TIPS)

    assert freight in text
    assert shares in text

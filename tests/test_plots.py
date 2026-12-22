import math

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.constructions import CELL_SPACE
from railroads.sim.grids import Cell
from railroads.ui.iso_camera import LOOKS
from railroads.ui.pixel.art.plot_things import PLOT_THINGS, thing_name
from railroads.ui.pixel.plot_layouts import FENCE_OUT, FENCES, LAYOUTS, PARTINGS, Put
from railroads.ui.pixel.plots import (
    BANKS,
    EVERY_LAYOUT,
    MIDDLE_REACH,
    PLOTS,
    Laid,
    PlotLooks,
    laid,
    things_in,
)
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.sheet import SpriteSheet

AGES = range(7)
NAMES = (*LAYOUTS, *FENCES, *PARTINGS)
FIRST_PARTING = len(LAYOUTS) + len(FENCES)
CELLS = tuple((row, col) for row in range(4, 16, 2) for col in range(4, 16, 2))
# Which of the plots' own things a sprite shows, and the way it is turned.
OF_SPRITE = {
    thing_name(name, look, way): (name, way)
    for name, thing in PLOT_THINGS.items()
    for look in range(thing.looks)
    for way in range(thing.ways)
}


@pytest.fixture(scope="module")
def sheet() -> SpriteSheet:
    return SpriteSheet.load()


@pytest.fixture(scope="module")
def looks(sheet: SpriteSheet) -> PlotLooks:
    return PlotLooks(sheet)


def plots_of(sixths: dict[Cell, list[str | None]], age: int = 0) -> Laid:
    grid, look = flat_map().grid, LOOKS["hex"]
    projection = PixelProjection.of(grid, look.angle_deg, look.cell_units)
    return laid(grid, projection, sixths, {}, age)


def around_a_house(kind: str) -> list[str | None]:
    return [kind] * (CELL_SPACE - 1) + [None]


def shown_in(kind: str, age: int, sheet: SpriteSheet, looks: PlotLooks) -> list[tuple[str, int]]:
    """What of PLOT_THINGS stands on the plots of a kind, with the way it is turned."""
    plots = plots_of({cell: around_a_house(kind) for cell in CELLS}, age)
    drawn = [
        sheet.names[sprite]
        for things, _ in things_in(plots, looks, 0, 0, 2000, 2000)
        for sprite in np.unique(things.sprite).tolist()
    ]
    return [OF_SPRITE[name] for name in drawn if name in OF_SPRITE]


def layouts_in(plots: Laid) -> dict[int, list[str]]:
    found: dict[int, list[str]] = {}
    for cell, layout in zip(plots.cell.tolist(), plots.layout.tolist(), strict=True):
        found.setdefault(cell, []).append(NAMES[layout])
    return found


def reach(put: Put, sixths: int) -> float:
    """How far inside the sides of its layout's sixths a spot lies, in metres, below nought outside."""
    best = -math.inf
    for n in range(sixths):
        a = math.radians(60 * n)
        out = put.out * math.cos(a) + put.across * math.sin(a)
        aside = put.across * math.cos(a) - put.out * math.sin(a)
        best = max(best, min(FENCE_OUT - out, out * math.tan(math.pi / 6) - abs(aside)))
    return best


@pytest.mark.parametrize("name", LAYOUTS)
def test_every_layout_has_something_to_show_in_every_age_it_belongs_to(
    looks: PlotLooks, name: str
) -> None:
    number, (first, last) = NAMES.index(name), LAYOUTS[name].ages

    shown = [looks.table(age).many[number] for age in range(first, last + 1)]

    assert min(shown) > 0


@pytest.mark.parametrize("number", range(len(LAYOUTS), len(NAMES)))
def test_a_fence_has_no_gaps_in_any_age_it_belongs_to(looks: PlotLooks, number: int) -> None:
    fence = EVERY_LAYOUT[number]

    lengths = {looks.table(age).many[number] for age in range(fence.ages[0], fence.ages[1] + 1)}

    assert lengths == {len(fence.puts)}


def test_everything_drawn_for_the_plots_stands_in_some_layout() -> None:
    used = {name for layout in EVERY_LAYOUT for put in layout.puts for name in put.what}

    assert used >= PLOT_THINGS.keys()


@pytest.mark.parametrize("age", AGES)
@pytest.mark.parametrize("kind", sorted(PLOTS))
def test_nothing_stands_on_a_plot_before_its_time_or_after_it(
    sheet: SpriteSheet, looks: PlotLooks, kind: str, age: int
) -> None:
    shown = {name for name, _ in shown_in(kind, age, sheet, looks)}

    strangers = {
        name for name in shown if not PLOT_THINGS[name].ages[0] <= age <= PLOT_THINGS[name].ages[1]
    }

    assert shown
    assert not strangers


@pytest.mark.parametrize("name", LAYOUTS)
def test_everything_in_a_layout_stands_on_its_own_sixths(name: str) -> None:
    layout = LAYOUTS[name]

    if layout.middle:
        outside = [put for put in layout.puts if math.hypot(put.out, put.across) > MIDDLE_REACH + 1]
    else:
        outside = [put for put in layout.puts if reach(put, layout.sixths) < -0.1]

    assert not outside


@pytest.mark.parametrize("age", AGES)
@pytest.mark.parametrize("kind", sorted(PLOTS - {BANKS}))
def test_a_cell_takes_no_layout_twice_while_it_has_others_and_one_grand_one_at_most(
    kind: str, age: int
) -> None:
    others = {
        name
        for name, one in LAYOUTS.items()
        if kind in one.often and one.ages[0] <= age <= one.ages[1] and one.sixths == 1
    }

    cells = layouts_in(plots_of({cell: around_a_house(kind) for cell in CELLS}, age))

    for names in cells.values():
        plots = [name for name in names if name in LAYOUTS]
        assert sum(LAYOUTS[name].star for name in plots) <= 1
        if len({name for name in others if not LAYOUTS[name].middle}) >= CELL_SPACE - 1:
            assert len(set(plots)) == len(plots)


def test_cells_of_a_village_are_laid_out_differently() -> None:
    cells = layouts_in(plots_of({cell: around_a_house("garden") for cell in CELLS}))

    assert len({tuple(names) for names in cells.values()}) == len(CELLS)


def test_a_river_through_a_garden_is_crossed_by_no_fence_and_has_nothing_in_its_middle() -> None:
    sixths = {cell: ["garden", BANKS, "garden", BANKS, "garden", None] for cell in CELLS}

    plots = plots_of(sixths)

    for number, side in zip(plots.layout.tolist(), plots.side.tolist(), strict=True):
        name = NAMES[number]
        assert not EVERY_LAYOUT[number].middle
        if name in FENCES:
            assert name.endswith("_banks") == (side in (1, 3))


def test_gardens_are_parted_from_each_other_alone_and_by_the_fence_along_their_road() -> None:
    kinds = ["garden", "vegetables", None, "garden", "park", None]

    plots = plots_of({(row, col): list(kinds) for row in range(2, 40) for col in range(2, 40)})

    rows = list(zip(plots.cell.tolist(), plots.side.tolist(), plots.layout.tolist(), strict=True))
    parted = {cell: NAMES[layout] for cell, _, layout in rows if layout >= FIRST_PARTING}
    along = {
        cell: NAMES[layout].removesuffix("_gate")
        for cell, side, layout in rows
        if side == 0 and len(LAYOUTS) <= layout < FIRST_PARTING
    }
    assert {side for _, side, layout in rows if layout >= FIRST_PARTING} == {0}
    assert parted == {cell: along[cell] for cell in parted}


@pytest.mark.parametrize("age", AGES)
@pytest.mark.parametrize("kind", sorted(PLOTS))
def test_what_has_a_front_never_turns_its_back_to_the_viewer(
    sheet: SpriteSheet, looks: PlotLooks, kind: str, age: int
) -> None:
    shown = shown_in(kind, age, sheet, looks)

    backs = [
        (name, way) for name, way in shown if PLOT_THINGS[name].front and way > CELL_SPACE // 2
    ]

    assert not backs


def test_the_plots_of_a_cell_stay_as_they_are_whatever_is_built_elsewhere(
    looks: PlotLooks,
) -> None:
    here = (8, 8)
    alone = plots_of({here: around_a_house("garden")})
    among = plots_of({cell: around_a_house("garden") for cell in CELLS})
    left, top = int(alone.x[0]), int(alone.y[0])

    one = things_in(alone, looks, left, top, 1, 1)[0][0]
    all_of_them = things_in(among, looks, left, top, 1, 1)[0][0]

    mine = all_of_them.level_y == one.level_y[0]
    mine &= all_of_them.level_x == one.level_x[0]
    np.testing.assert_array_equal(np.sort(all_of_them.sprite[mine]), np.sort(one.sprite))


def test_no_tree_of_a_plot_hides_the_building_behind_it(looks: PlotLooks) -> None:
    table = looks.table(0)
    tall = {
        sprite
        for first, many in zip(
            table.look[table.tall].tolist(), table.looks[table.tall].tolist(), strict=True
        )
        for sprite in table.sprites[first : first + many].ravel().tolist()
    }
    house = 4
    sixths: dict[Cell, list[str | None]] = {
        cell: ["garden" if side != house else None for side in range(CELL_SPACE)] for cell in CELLS
    }
    plots = plots_of(sixths)

    things = things_in(plots, looks, 0, 0, 2000, 2000)[0][0]

    high = np.isin(things.sprite, list(tall))
    across = things.x[high] - np.rint(things.level_x[high])
    down = things.y[high] - np.rint(things.level_y[high])
    a = math.radians(60 * house)
    foot = 8 * math.cos(a), 4 * math.sin(a)
    assert not ((np.abs(across - foot[0]) < 3) & (down > foot[1]) & (down < foot[1] + 2.5)).any()

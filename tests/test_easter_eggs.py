import numpy as np
import pytest
from screens import PLAIN_LOOKS, DrawnSheets, make_tile_map

from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.grids import Cell, HexGrid
from railroads.ui import building_spots
from railroads.ui.building_spots import EASTER_EGG_ODDS, easter_egg
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.world import PixelWorld

FARMLAND = [(row, col) for row in range(9, 16) for col in range(1, 12)]


@pytest.fixture(scope="module")
def sheet(drawn_sheets: DrawnSheets) -> SpriteSheet:
    return SpriteSheet.from_image(*drawn_sheets[1])


@pytest.fixture
def common_eggs(monkeypatch: pytest.MonkeyPatch) -> tuple[Cell, Cell]:
    """Easter eggs in one field of four, so a small map holds some, with a cell of farmland that
    holds one and a cell well away from it that doesn't."""
    monkeypatch.setattr(building_spots, "EASTER_EGG_ODDS", 4)
    holding = next(cell for cell in FARMLAND if easter_egg(*cell))
    plain = next(
        cell
        for cell in FARMLAND
        if not easter_egg(*cell) and max(abs(cell[0] - holding[0]), abs(cell[1] - holding[1])) > 2
    )
    return holding, plain


def world_of(sheet: SpriteSheet, kind: BuildingKind, cells: list[Cell]) -> PixelWorld:
    tile_map = make_tile_map()
    constructions = Constructions(tile_map)
    for cell in cells:
        constructions.build(Building(cell, kind))
    return PixelWorld(tile_map, constructions, sheet, *PLAIN_LOOKS[HexGrid])


def sown(world: PixelWorld, cell: Cell) -> np.ndarray:
    """The fields painted over a chunk's width of art pixels round a cell, cut to the cell."""
    px, py = world.projection.to_pixels(*world.tile_map.grid.center(*cell))
    canvas = np.zeros((48, CHUNK, 4))
    shown = np.ones(canvas.shape[:2], dtype=bool)
    world.ground.fields(canvas, int(px) - CHUNK // 2, int(py) - 24, 1, shown=shown)
    return canvas[:, CHUNK // 2 - 32 : CHUNK // 2 + 32]


def flattened(canvas: np.ndarray) -> int:
    """How many pixels of a painted wheat field show pale flattened wheat rather than standing
    ears, which are far yellower."""
    _, g, b, a = np.moveaxis(canvas, -1, 0)
    return int(((a > 0.99) & (b > 0.68 * g)).sum())


def test_about_one_field_in_easter_egg_odds_holds_an_easter_egg() -> None:
    rows, cols = np.mgrid[:300, :300]

    found = sum(easter_egg(r, c) for r, c in zip(rows.ravel(), cols.ravel(), strict=True))

    assert 0.5 < found / rows.size * EASTER_EGG_ODDS < 2


def test_a_field_holds_its_easter_egg_or_not_each_time_its_cell_is_asked() -> None:
    cells = [(row, col) for row in range(200) for col in range(200)]

    first = [easter_egg(*cell) for cell in cells]
    again = [easter_egg(*cell) for cell in reversed(cells)][::-1]

    assert first == again
    assert any(first)
    assert not all(first)


def test_crop_circles_flatten_the_wheat_of_a_farm_holding_an_easter_egg_and_no_other(
    sheet: SpriteSheet, common_eggs: tuple[Cell, Cell]
) -> None:
    holding, plain = common_eggs
    world = world_of(sheet, BuildingKind.FARM, [holding, plain])

    circled, standing = sown(world, holding), sown(world, plain)

    assert flattened(circled) > 20
    assert flattened(standing) == 0


def test_a_farm_has_the_same_crop_circles_every_time_its_world_is_drawn(
    sheet: SpriteSheet, common_eggs: tuple[Cell, Cell]
) -> None:
    holding, _ = common_eggs

    first = sown(world_of(sheet, BuildingKind.FARM, [holding]), holding)
    again = sown(world_of(sheet, BuildingKind.FARM, [holding]), holding)

    assert flattened(first) > 20
    assert np.array_equal(first, again)


def test_a_flying_saucer_hovers_over_a_maize_field_holding_an_easter_egg_and_no_other(
    sheet: SpriteSheet, common_eggs: tuple[Cell, Cell]
) -> None:
    holding, plain = common_eggs
    world = world_of(sheet, BuildingKind.MAIZE_FIELD, [holding, plain])
    saucer = sheet.index("flying_saucer")

    scenery = Scenery.of(world.tile_map, world.constructions, world.projection, sheet)

    hovering = scenery.sprite == saucer
    x, y = world.projection.to_plane(scenery.x[hovering], scenery.y[hovering])
    rows, cols = world.tile_map.grid.cell_at(x, y)
    assert list(zip(rows.tolist(), cols.tolist(), strict=True)) == [holding]


def test_a_wheat_farm_holding_an_easter_egg_has_no_flying_saucer(
    sheet: SpriteSheet, common_eggs: tuple[Cell, Cell]
) -> None:
    holding, _ = common_eggs
    world = world_of(sheet, BuildingKind.FARM, [holding])

    scenery = Scenery.of(world.tile_map, world.constructions, world.projection, sheet)

    assert not (scenery.sprite == sheet.index("flying_saucer")).any()

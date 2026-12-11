import math

import numpy as np
import pytest
from PIL import Image
from screens import PLAIN_LOOKS

from builders import flat_map, layer
from railroads.sim.constructions import (
    Building,
    BuildingKind,
    Constructions,
    Track,
    TrackWidth,
)
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.tilemap import Terrain
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.ui.pixel.art import ports
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    LYING,
    Lighting,
    Paint,
    Part,
    Scene,
    drawn,
    lit,
)
from railroads.ui.pixel.art.painter import Sprite, drawn_at
from railroads.ui.pixel.art.ports import (
    port_quayside,
    port_sprite,
    port_yard,
    quay_corner,
    quay_end,
    quay_sprite,
)
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import Scenery, lies_flat
from railroads.ui.pixel.sheet import SpriteSheet

PORT_CELL = (5, 5)


def beside(heading: int) -> Cell:
    """The cell beside the port's that its edge facing `heading` degrees is shared with."""
    grid = HexGrid(rows=11, cols=11, km_per_cell=2.0)
    x, y = grid.center(*PORT_CELL)
    turn = math.radians(heading)
    row, col = grid.cell_at(x + math.cos(turn), y + math.sin(turn))
    return int(row), int(col)


def shore(*water: int, terrain: Terrain = Terrain.SEA) -> Constructions:
    """A big port with water, of this `terrain`, beyond the edges of its cell facing `water`
    degrees, and land all round otherwise."""
    ground = layer(11, 11, Terrain.LAND)
    for heading in water:
        ground[beside(heading)] = terrain
    constructions = Constructions(flat_map(11, 11, terrain=ground))
    constructions.build(Building(PORT_CELL, BuildingKind.BIG_PORT))
    return constructions


def scenery_of(constructions: Constructions) -> tuple[Scenery, SpriteSheet, list[str]]:
    """The scenery of the map, the sheet it is drawn from and the port's sprites in it."""
    sheet = SpriteSheet.load()
    projection = PixelProjection.of(constructions.tile_map.grid, *PLAIN_LOOKS[HexGrid])
    scenery = Scenery.of(constructions.tile_map, constructions, projection, sheet)
    names = [sheet.names[i] for i in scenery.sprite.tolist()]
    return scenery, sheet, [name for name in names if name.startswith("big_port")]


def test_a_port_lays_a_quay_along_every_edge_water_lies_beyond_and_paves_where_they_meet() -> None:
    constructions = shore(0, 60)

    _, _, names = scenery_of(constructions)

    assert sorted(names) == sorted(
        [
            quay_sprite("big_port", 0),
            quay_sprite("big_port", 60),
            quay_corner("big_port", 0),
            quay_end("big_port", 0, -1),
            quay_end("big_port", 60, 1),
            port_yard("big_port", 60),
            port_sprite("big_port", 60),
            port_quayside("big_port", 60),
        ]
    )


@pytest.mark.parametrize(
    ("water", "faced"),
    [((240,), 240), ((240, 300, 0), 300), ((0, 60), 60), ((0, 300), 0), ((120, 180), 120)],
)
def test_a_port_faces_the_water_with_most_room_and_of_that_the_nearest_the_viewer(
    water: tuple[int, ...], faced: int
) -> None:
    constructions = shore(*water)

    _, _, names = scenery_of(constructions)

    assert port_sprite("big_port", faced) in names


def test_a_port_turns_away_from_water_a_bridge_crosses() -> None:
    constructions = shore(0, 60, terrain=Terrain.RIVER)
    constructions.build(
        Track(beside(60), (0, 6), TrackWidth.SINGLE, TrackBed.BRIDGE, bridge=Bridge.STONE)
    )

    _, _, names = scenery_of(constructions)

    assert port_sprite("big_port", 0) in names


@pytest.mark.parametrize(("water", "hidden"), [(60, True), (240, False)])
def test_a_bridge_passes_before_the_quayside_of_a_port_alone_and_only_where_it_is_nearer(
    water: int, hidden: bool
) -> None:
    constructions = shore(water, terrain=Terrain.RIVER)
    constructions.build(
        Track(beside(water), (0, 6), TrackWidth.SINGLE, TrackBed.BRIDGE, bridge=Bridge.STONE)
    )

    scenery, sheet, _ = scenery_of(constructions)

    yard, quayside = (
        scenery.under_track[scenery.sprite == sheet.index(name("big_port", water))].tolist()
        for name in (port_sprite, port_quayside)
    )
    assert yard == [False]
    assert quayside == [hidden]


def test_a_port_stands_on_its_yard_whatever_track_runs_beside_it() -> None:
    constructions = shore(60)
    for heading in (180, 240):
        constructions.build(Track(beside(heading), (0, 6)))

    scenery, sheet, _ = scenery_of(constructions)

    standing, quayside, yard = (
        int(np.flatnonzero(scenery.sprite == sheet.index(name("big_port", 60)))[0])
        for name in (port_sprite, port_quayside, port_yard)
    )
    assert scenery.x[standing] == scenery.x[quayside] == scenery.x[yard]
    assert scenery.y[standing] == scenery.y[quayside] == scenery.y[yard]
    assert not scenery.under_track[standing]


def test_the_yard_and_quays_of_a_port_lie_flat_under_its_fences_and_what_stands_in_it() -> None:
    constructions = shore(0, 60)

    scenery, sheet, _ = scenery_of(constructions)

    flat = {sheet.names[i] for i in scenery.sprite[lies_flat(sheet)[scenery.sprite]].tolist()}
    assert port_yard("big_port", 60) in flat
    assert {quay_sprite("big_port", way) for way in (0, 60)} <= flat
    assert port_sprite("big_port", 60) not in flat


def reaches(u: float, v: float, middle: float = 0.0, skipped: int = 0) -> float:
    """How far a point lies from the middle of a hexagon `middle` out along u, towards whichever
    of its edges it lies nearest but the one `skipped` sixths round from u."""
    return max(
        (u - middle) * math.cos(math.radians(60 * k)) + v * math.sin(math.radians(60 * k))
        for k in range(6)
        if k != skipped
    )


@pytest.mark.parametrize("kind", ports.KINDS)
@pytest.mark.parametrize("seen", [ports.SIDE, ports.FRONT, ports.BACK])
def test_what_stands_in_a_port_keeps_within_its_railing_and_its_ships_on_the_water_before_it(
    kind: str, seen: str
) -> None:
    scene = Scene()
    railing = CELL_METRES * (0.5 - FENCE_INSET)

    ports._BUILT[kind](scene, seen)

    standing = np.repeat((np.array(scene.flags) & LYING) == 0, scene.counts)
    low = [p for p, stands in zip(scene.corners, standing, strict=True) if stands and p[2] < 5]
    ashore = [reaches(u, v) for u, v, _ in low if u <= railing]
    afloat = [reaches(u, v, CELL_METRES, 3) for u, v, _ in low if u > ports.EDGE + 0.1]
    assert max(ashore) < railing
    assert max(afloat) < ports.EDGE


def post(scene: Scene) -> None:
    scene.box((-0.5, 0.5), (-0.5, 0.5), (0.0, 10.0), Paint((200, 60, 50)))


def test_a_shadow_falls_on_the_map_away_from_the_sun_on_the_left() -> None:
    scene = Scene()
    post(scene)

    with drawn_at(8):
        sprite = drawn(lit(scene, 0), Part.GROUND)

    ax, _ = sprite.anchor
    shaded = np.flatnonzero(np.asarray(sprite.image)[..., 3].any(axis=0)) - ax
    metre = 8 * 32 / CELL_METRES
    assert shaded.max() > 5 * metre
    assert shaded.min() > -metre


def test_the_edge_of_the_land_hides_the_foot_of_what_floats_lower_behind_it() -> None:
    def floating(land: bool) -> int:
        scene = Scene()
        with scene.placed(0.0, 0.0, -2.0):
            scene.box((-4.0, 4.0), (-1.0, 0.0), (0.0, 4.0), Paint((60, 70, 120)))
        if land:
            with scene.unseen():
                scene.face(
                    [(-9.0, 0.1, 0.0), (9.0, 0.1, 0.0), (9.0, 9.0, 0.0), (-9.0, 9.0, 0.0)],
                    Paint((0, 0, 0)),
                    (0, 0, 1),
                )
        with drawn_at(8):
            sprite = drawn(lit(scene, 0), Part.SHORT)
        return int((np.asarray(sprite.image)[..., 3] > 128).sum())

    alone, behind = floating(False), floating(True)

    assert 0 < behind < alone


def solid(*sprites: Sprite) -> np.ndarray:
    """Which pixels sprites laid over one another hide what is behind them in."""
    together = Image.new("RGBA", (400, 300))
    for sprite in sprites:
        ax, ay = sprite.anchor
        together.alpha_composite(sprite.image, (200 - ax, 150 - ay))
    return np.asarray(together)[..., 3] > 250


def test_a_scene_is_drawn_in_two_parts_with_nothing_showing_between_them() -> None:
    def blocks(parted: float | None) -> Lighting:
        scene = Scene()
        scene.parted = parted
        scene.box((-4.0, 5.0), (-2.0, 2.0), (0.0, 4.0), Paint((200, 60, 50)))
        scene.box((5.0, 14.0), (-2.0, 2.0), (0.0, 4.0), Paint((60, 70, 120)))
        return lit(scene, 60)

    with drawn_at(8):
        short, past = (drawn(blocks(5.0), part) for part in (Part.SHORT, Part.PAST))
        whole = drawn(blocks(None), Part.SHORT)

    assert 0 < solid(short).sum() < solid(whole).sum()
    assert 0 < solid(past).sum() < solid(whole).sum()
    assert np.array_equal(solid(short, past), solid(whole))

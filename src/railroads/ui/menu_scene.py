"""What runs behind the main menu: a layout of its own filling the screen, drawn by the map's own
layers, so its ground, buildings, track, signals and trains look as they do in play. A city stands
round its station, with an engine shed beside it, on a double-track main line, which crosses a
river on a stone bridge and meets a branch to the wooded hills in a triangle of junctions. Mega
works stand by the river and mines in the hills. A single-track goods line crosses a stream on a
wooden bridge to a village among the farms in front, and a maglev guideway comes down out of the
hills, flies over both lines and crosses the stream on a concrete bridge. Trains of every era run
on every line, between stations out of sight past the edges of the screen."""

import random
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.sim import routes
from railroads.sim.clock import SECONDS_PER_MONTH
from railroads.sim.constructions import (
    Building,
    BuildingKind,
    Constructions,
    Facility,
    Track,
    TrackWidth,
)
from railroads.sim.facilities import SHED_LEVELS
from railroads.sim.game import Game
from railroads.sim.geo import Bounds
from railroads.sim.goods import Good
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.railway import Railway
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Relief, Temperature, Terrain, TileMap, Vegetation
from railroads.sim.track_rules import Bridge, TrackBed, carries
from railroads.sim.trains import ENGINES, Engine, Kind, Power, Stop
from railroads.ui.iso_camera import LOOKS, PIXEL_CELL_WIDTH, ZOOM_CELL_WIDTHS, IsoCamera
from railroads.ui.ornate import DEEP
from railroads.ui.pixel.layer import PixelLayer
from railroads.ui.pixel.shaded_ground import ShadedGround
from railroads.ui.pixel.sheet import map_sheets
from railroads.ui.pixel.signal_layer import SignalLayer
from railroads.ui.pixel.train_layer import TrainLayer
from railroads.ui.pixel.world import PixelWorld
from railroads.ui.theme import color_u32

ROWS, COLS = 44, 48
# The ways track leaves a cell, by the track point it goes through (Grid.track_points): the
# middle of one of the six edges, or the top or bottom corner.
E, SE, S, SW, W, NW, N, NE = 0, 2, 3, 4, 6, 8, 9, 10
# The row the main line runs along, and its stations: the city's, and one past each end of it.
LINE = 24
WEST, CITY, EAST = (LINE, 6), (LINE, 19), (LINE, 37)
# Where the branch to the hills leaves the main line, its station past them, and where the
# triangle's third side leaves the main line to meet it.
BRANCH, NORTH, TRIANGLE = (LINE, 27), (6, 36), (LINE, 29)
# Where the goods line to the farms leaves the main line, and the station it runs to.
FARM_JUNCTION, FARMS = (LINE, 31), (32, 27)
# The maglev's stations, past the hills and past the farms.
MAGLEV_NORTH, MAGLEV_SOUTH = (6, 34), (40, 33)
# Every station and the way its track runs through it.
STATIONS: dict[Cell, tuple[int, int]] = {
    WEST: (E, W),
    CITY: (E, W),
    EAST: (E, W),
    NORTH: (SW, NE),
    FARMS: (SW, NE),
    MAGLEV_NORTH: (SW, NE),
    MAGLEV_SOUTH: (SE, NW),
}
# The lines, laid a piece of track to a cell: the first cell, the point track comes into it by,
# the point it leaves each cell by in turn, how many tracks wide it is and whether it is maglev
# guideway. The main line, from the west end to the city and on over the river to the east end,
# and the spur off it into the city's engine shed; the branch, leaving it at one corner of the
# triangle and going on into the hills, and the triangle's third side, meeting the branch at the
# triangle's tip; the goods line to the farms, over the stream; and the maglev, coming down out of
# the hills beside the branch, turning to fly straight over the main line and turning again to
# cross the stream and fly over the goods line.
LINES: tuple[tuple[Cell, int, tuple[int, ...], TrackWidth, bool], ...] = (
    ((LINE, 7), W, (E,) * 12, TrackWidth.DOUBLE, False),
    ((LINE, 20), W, (E,) * 17, TrackWidth.DOUBLE, False),
    ((LINE, 20), W, (SE,), TrackWidth.SINGLE, False),
    (BRANCH, W, (NE,) * 18, TrackWidth.DOUBLE, False),
    (TRIANGLE, E, (NW, NW, NE), TrackWidth.DOUBLE, False),
    (FARM_JUNCTION, E, (SW,) * 8, TrackWidth.SINGLE, False),
    ((7, 33), NE, (SW,) * 15 + (S, S, SE) + (SE,) * 13, TrackWidth.SINGLE, True),
)
CITY_LEVEL = 4
FARMS_LEVEL = 2
# The city station's engine shed, in the cell the spur off the main line runs into, and the way
# its own track runs through it.
SHED, SHED_WAY = (25, 20), (SE, NW)
# The first row of the wooded hills along the back, and the first row of the plain in front of
# them in each column, which comes further forward on the right.
HILLS_FROM = 8
FOOT = (18,) * 10 + (19,) * 6 + (18,) + (17,) * 8 + (18, 20) + (21,) * 7 + (20, 19) + (18,) * 12
# How high the land stands, in metres: the plain, and the hills rising CLIMB more for every row
# further back.
PLAIN, HILLS, CLIMB = 200, 300, 30
# The river's cells in each row, from where it comes out of the hills to the front edge.
RIVER: dict[int, tuple[int, ...]] = {
    17: (24,),
    18: (24,),
    19: (23,),
    20: (24,),
    21: (23,),
    22: (24,),
    23: (23,),
    24: (23,),
    25: (23,),
    26: (23,),
    27: (22,),
    28: (23,),
    29: (23,),
    30: (24,),
    31: (24,),
    32: (24, 25),
    33: (24,),
    34: (24,),
    35: (23,),
    36: (23,),
    37: (22,),
    38: (23,),
    39: (23,),
    40: (24,),
    41: (24,),
    42: (24,),
    43: (24,),
}
# The stream joining the river from the east, from where it flows in up to where it comes out of
# the hills.
STREAM: tuple[Cell, ...] = (
    (28, 24),
    (28, 25),
    (28, 26),
    (28, 27),
    (28, 28),
    (28, 29),
    (28, 30),
    (27, 30),
    (27, 31),
    (27, 32),
    (26, 33),
    (26, 34),
    (26, 35),
    (26, 36),
    (26, 37),
    (26, 38),
    (25, 38),
    (24, 39),
    (23, 39),
    (22, 40),
    (21, 40),
    (20, 41),
    (19, 41),
    (18, 42),
)
# Woods in front, as (first row, last row, first column, last column).
WOODS = ((35, 43, 0, 17), (34, 43, 32, 47), (27, 29, 39, 47))
# The city round its station, by how many steps away from it each cell is: tall blocks in the
# middle, tenements round them and houses at the edge, and the buildings standing out in it.
CITY_STEPS = 5
CITY_RINGS: tuple[tuple[BuildingKind, ...], ...] = (
    (BuildingKind.SKYSCRAPER, BuildingKind.FLATS, BuildingKind.FLATS, BuildingKind.FLATS),
    (BuildingKind.FLATS, BuildingKind.FLATS, BuildingKind.TENEMENT, BuildingKind.TENEMENT),
    (BuildingKind.TENEMENT,) * 4 + (BuildingKind.HOUSE,) * 2,
    (BuildingKind.TENEMENT,) + (BuildingKind.HOUSE,) * 4,
    (BuildingKind.HOUSE,) * 3,
)
LANDMARKS: dict[Cell, tuple[BuildingKind, ...]] = {
    (21, 19): (BuildingKind.CATHEDRAL,),
    (21, 17): (BuildingKind.BASILICA,),
    (22, 17): (BuildingKind.THEATRE,),
    (26, 18): (BuildingKind.HOSPITAL,),
    (20, 21): (BuildingKind.BREWERY, BuildingKind.BAKERY),
    (27, 20): (BuildingKind.TEXTILE_MILL,),
    (30, 19): (BuildingKind.MANOR,),
}
# The mega works on both banks of the river by the main line.
WORKS: dict[Cell, tuple[BuildingKind, ...]] = {
    (26, 22): (BuildingKind.MEGA_BREWERY,),
    (26, 24): (BuildingKind.MEGA_STEEL_MILL,),
    (27, 24): (BuildingKind.MEGA_CAR_FACTORY,),
    (26, 25): (BuildingKind.MEGA_DAIRY,),
    (27, 25): (BuildingKind.MEGA_GLASSWORKS,),
}
# The village round the farms' station, the mining village by the triangle, a street on the
# river's far bank, and the mines and the logging camp in the hills.
VILLAGE: dict[Cell, tuple[BuildingKind, ...]] = {
    (21, 29): (BuildingKind.TENEMENT, BuildingKind.TENEMENT, BuildingKind.HOUSE),
    (22, 29): (BuildingKind.CHURCH, BuildingKind.HOUSE, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (22, 30): (BuildingKind.TENEMENT, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (23, 29): (BuildingKind.HOUSE, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (23, 30): (BuildingKind.BREWERY, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (23, 24): (BuildingKind.TENEMENT, BuildingKind.HOUSE, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (25, 24): (BuildingKind.BAKERY, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (31, 26): (BuildingKind.CHURCH, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (32, 26): (BuildingKind.DAIRY, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (33, 27): (BuildingKind.BAKERY, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (32, 28): (BuildingKind.MEAT_FACTORY, BuildingKind.HOUSE),
    (31, 27): (BuildingKind.HOUSE, BuildingKind.HOUSE),
    (16, 19): (BuildingKind.GOLD_MINE,),
    (18, 26): (BuildingKind.MINE,),
    (18, 13): (BuildingKind.LOGGING_CAMP,),
}
# The first row of farms west and east of the river.
FARMS_WEST, FARMS_EAST = 30, 26
FARM_KINDS = (
    BuildingKind.FARM,
    BuildingKind.POTATO_FARM,
    BuildingKind.MAIZE_FIELD,
    BuildingKind.ORCHARD,
    BuildingKind.CATTLE_RANCH,
    BuildingKind.FARM,
    BuildingKind.SHEEP_FARM,
    BuildingKind.HOP_GARDEN,
    BuildingKind.PIG_FARM,
    BuildingKind.FLAX_FIELD,
)
# The share of the cells in front left as meadow between the farms.
MEADOWS = 0.25
# The view: as close as the map's zoom levels go while showing SHOWN_COLS cells across, with the
# middle of the layout, FOCUS, FOCUS_HEIGHT of the way down the screen.
SHOWN_COLS = 14
# The furthest out of the map's zoom levels the pixel art is drawn at, which the view never goes
# past, however narrow the screen.
PIXEL_ZOOM = ZOOM_CELL_WIDTHS.index(PIXEL_CELL_WIDTH)
FOCUS = (LINE, 23)
FOCUS_HEIGHT = 0.55
# The trains start standing at their first stops, out of sight, so before the layout first
# shows it runs ahead in steps of WARM_STEP seconds of play until a train's front is in the
# middle of the view, IN_VIEW of its width, for at most WARM_UP seconds.
WARM_UP = 60.0
WARM_STEP = 0.25
IN_VIEW = 0.6
HILL_GOODS = (Good.COAL, Good.GOLD, Good.LOGS, Good.LIMESTONE)
FARM_GOODS = (Good.WHEAT, Good.CATTLE, Good.POTATOES, Good.MILK, Good.WOOL, Good.APPLES)
# How long each frame spends putting the layout together before it first shows, and how long it
# takes to come out of the dark once its ground and buildings are all drawn, so nothing on it is
# seen being drawn; each train comes into sight once its pictures are ready
# (railroads.ui.pixel.train_layer.TRAIN_FADE).
BUILD_SECONDS = 0.012
FADE_IN = 0.6
# How long the layout waits for all of that at most before it comes out of the dark anyway.
READY_AT_LATEST = 4.0
# How far the screen's edges fade into the dark, as a share of its width and height, and how
# dark they get.
VIGNETTE = 0.18
VIGNETTE_DARK = 0.55


def layout_map() -> TileMap:
    """The layout's land: wooded hills along the back, a river coming out of them and running
    to the front with a stream joining it, and fields and woods on the plain."""
    grid = HexGrid(rows=ROWS, cols=COLS, km_per_cell=2.0)
    shape = grid.shape
    rows, cols = np.indices(shape)
    foot = np.array(FOOT)[cols]
    hills = (rows >= HILLS_FROM) & (rows < foot)
    relief = np.full(shape, Relief.FLAT, dtype=np.uint8)
    relief[hills] = Relief.HILLS
    noise = np.random.default_rng(5).integers(0, 60, shape)
    height = np.where(rows < foot, HILLS + CLIMB * (foot - rows), PLAIN)
    vegetation = np.full(shape, Vegetation.GRASS, dtype=np.uint8)
    vegetation[hills] = Vegetation.FOREST
    for first, last, west, east in WOODS:
        vegetation[first : last + 1, west : east + 1] = Vegetation.FOREST
    terrain = np.full(shape, Terrain.LAND, dtype=np.uint8)
    for row, river in RIVER.items():
        for col in river:
            terrain[row, col] = Terrain.RIVER
    for cell in STREAM:
        terrain[cell] = Terrain.RIVER
    return TileMap(
        name="Layout",
        grid=grid,
        bounds=Bounds(west=14.0, east=15.0, south=50.0, north=51.0),
        terrain=terrain,
        vegetation=vegetation,
        temperature=np.full(shape, Temperature.NORMAL, dtype=np.uint8),
        height_m=(height + noise).astype(np.int16),
        relief=relief,
    )


def layout_game(rng: random.Random) -> Game:
    """The layout as a game of its own: its stations, its lines with their junctions, bridges
    and flyovers, the city's engine shed raised as high as it goes, the city, the villages, the
    works and the farms, and trains of engines picked at random running on every line."""
    game = Game(Constructions(layout_map()))
    game.finances.cash = 1e12
    for station, ends in STATIONS.items():
        game.build_station(station, ends)
    for cell, entry, exits, width, maglev in LINES:
        _lay(game.constructions, cell, entry, exits, width, maglev)
    railway = game.railway
    for station, level in ((CITY, CITY_LEVEL), (FARMS, FARMS_LEVEL)):
        while railway.level(station) < level and railway.upgrade(station):
            pass
    routes.add_facility(game.growth, CITY, Facility.ENGINE_SHED, SHED, SHED_WAY)
    while railway.shed_level(SHED) < SHED_LEVELS and railway.upgrade_shed(SHED):
        pass
    _build_city(game.constructions)
    _sow_farms(game.constructions, random.Random(3))
    for stops, test, goods in (
        ((WEST, CITY, EAST, CITY), _stopping, (Good.PASSENGERS,)),
        ((EAST, CITY, WEST, CITY), _stopping, (Good.PASSENGERS,)),
        ((CITY, NORTH), _stopping, (Good.PASSENGERS,)),
        ((WEST, EAST), _express, (Good.PASSENGERS,)),
        ((NORTH, EAST), _goods, HILL_GOODS),
        ((FARMS, EAST), _goods, FARM_GOODS),
        ((MAGLEV_NORTH, MAGLEV_SOUTH), _maglev, (Good.PASSENGERS,)),
        ((MAGLEV_SOUTH, MAGLEV_NORTH), _maglev, (Good.PASSENGERS,)),
    ):
        _run_train(railway, rng, stops, test, rng.choice(goods))
    return game


def _lay(
    constructions: Constructions,
    cell: Cell,
    entry: int,
    exits: Iterable[int],
    width: TrackWidth,
    maglev: bool,
) -> None:
    """Lays a line a piece to a cell from the point it comes into the first by, leaving each
    by the next of `exits`: over water on the oldest kind of bridge that carries it, wood for one
    track, stone for two and concrete for maglev guideway, which crosses track on a flyover."""
    grid = constructions.tile_map.grid
    bridge = next(kind for kind in Bridge if carries(kind, int(width), maglev=maglev))
    for exit in exits:
        tile = constructions.tile_map.tile(cell)
        if tile.terrain != Terrain.LAND or maglev and constructions.track_at(cell):
            piece = Track(cell, (entry, exit), width, TrackBed.BRIDGE, maglev=maglev, bridge=bridge)
        else:
            piece = Track(cell, (entry, exit), width, maglev=maglev)
        problem = constructions.why_not(piece)
        assert problem is None, (piece, problem)
        constructions.build(piece)
        cell, entry = grid.track_exit(cell, exit)


def _build(constructions: Constructions, cell: Cell, kinds: Iterable[BuildingKind]) -> None:
    """Puts up each of the buildings in the cell that has room for it there."""
    for kind in kinds:
        building = Building(cell, kind)
        if constructions.why_not(building) is None:
            constructions.build(building)


def _build_city(constructions: Constructions) -> None:
    """The buildings standing out in the city, the works, the villages and what stands in the
    hills, then the rest of the city west of the river round its station, its skyscrapers never
    in front of the main line, where they would hide it."""
    grid = constructions.tile_map.grid
    for cell, kinds in (LANDMARKS | WORKS | VILLAGE).items():
        _build(constructions, cell, kinds)
    near = grid.within(CITY, CITY_STEPS)
    for cell, steps in sorted(near.items(), key=lambda item: item[1]):
        if steps and grid.center(*cell)[0] < min(RIVER[cell[0]]):
            kinds = CITY_RINGS[steps - 1]
            if cell[0] > LINE:
                kinds = tuple(kind for kind in kinds if kind != BuildingKind.SKYSCRAPER)
            _build(constructions, cell, kinds)


def _sow_farms(constructions: Constructions, rng: random.Random) -> None:
    """Farms of every kind over the plain in front, west and east of the river, with meadows
    left between them."""
    grid = constructions.tile_map.grid
    vegetation = constructions.tile_map.vegetation
    for row in range(min(FARMS_WEST, FARMS_EAST), ROWS):
        for col in range(COLS):
            east = grid.center(row, col)[0] > max(RIVER[row]) + 1
            if row < (FARMS_EAST if east else FARMS_WEST):
                continue
            if vegetation[row, col] != Vegetation.GRASS or rng.random() < MEADOWS:
                continue
            _build(constructions, (row, col), (rng.choice(FARM_KINDS),))


def _stopping(engine: Engine) -> bool:
    return engine.power in (Power.STEAM, Power.DIESEL) and engine.kind != Kind.HEAVY


def _express(engine: Engine) -> bool:
    return engine.power in (Power.STEAM, Power.DIESEL) and engine.kind == Kind.EXPRESS


def _goods(engine: Engine) -> bool:
    return (
        engine.power in (Power.STEAM, Power.DIESEL)
        and engine.kind in (Kind.GENERAL, Kind.HEAVY)
        and not engine.railcar
    )


def _maglev(engine: Engine) -> bool:
    return engine.power == Power.MAGLEV


def _run_train(
    railway: Railway,
    rng: random.Random,
    stops: tuple[Cell, ...],
    test: Callable[[Engine], bool],
    good: Good,
) -> None:
    """A train of an engine picked at random of those passing `test` with fuel for every leg,
    pulling as many cars of the good as it takes round the stops, standing at the first."""
    train = railway.buy(railway.engines()[0])
    assert train is not None
    train.stops = [Stop(cell) for cell in stops]
    engines = [
        name
        for name, engine in ENGINES.items()
        if test(engine) and not railway.long_legs(train, name)
    ]
    train.engine = rng.choice(engines)
    cars = [good] * ENGINES[train.engine].cars
    train.stops = [Stop(cell, cars=list(cars)) for cell in stops]
    train.heading = 1


def layout_camera() -> IsoCamera:
    """The view of the layout, as the map in play looks at it, on its middle."""
    look = LOOKS["hex"]
    x, y = HexGrid(rows=ROWS, cols=COLS, km_per_cell=2.0).center(*FOCUS)
    return IsoCamera(float(x), float(y), angle_deg=look.angle_deg, cell_units=look.cell_units)


def zoom_for(width: float) -> int:
    """The closest of the map's zoom levels that shows SHOWN_COLS cells across this width, but
    never further out than PIXEL_ZOOM."""
    fits = [level for level, cell in enumerate(ZOOM_CELL_WIDTHS) if width / cell >= SHOWN_COLS]
    return max([PIXEL_ZOOM, *fits])


@dataclass
class _Layout:
    """The layout's game and the map's layers drawing it."""

    game: Game
    pixels: PixelLayer
    ground: ShadedGround
    trains: TrainLayer
    signals: SignalLayer

    @classmethod
    def made(cls, rng: random.Random) -> _Layout:
        return finish(cls.made_steps(rng))

    @classmethod
    def made_steps(cls, rng: random.Random) -> Steps[_Layout]:
        """made a part at a time, so the menu keeps drawing frames while it is put together."""
        game = layout_game(rng)
        yield
        look = LOOKS["hex"]
        sheet, fine, finest = map_sheets()
        yield
        world = yield from PixelWorld.built(
            game.tile_map,
            game.constructions,
            sheet,
            look.angle_deg,
            look.cell_units,
            fine=fine,
            station_levels=game.railway.levels,
            finest=finest,
        )
        yield
        trains = TrainLayer(world, game.railway.trains)
        return cls(game, PixelLayer(world), ShadedGround(world), trains, SignalLayer(world))


@dataclass
class MenuScene:
    rng: random.Random = field(default_factory=random.Random)
    camera: IsoCamera = field(default_factory=layout_camera)
    _layout: _Layout | None = None
    _last: float | None = None
    # The layout being put together a part at a time, and how far it has come out of the dark.
    _building: Steps[_Layout] | None = None
    _shown: float = 0.0
    _waited: float = 0.0
    _pictured: bool = False

    def draw(self, low: imgui.ImVec2, high: imgui.ImVec2) -> None:
        """Draws the layout filling the rectangle, its trains moved on by the time since the
        last frame, fading into the dark at the edges. It is put together BUILD_SECONDS a
        frame, the dark showing meanwhile, and comes out of the dark over FADE_IN once its
        ground and its buildings are drawn."""
        now = time.monotonic()
        seconds = 0.0 if self._last is None else min(now - self._last, 0.1)
        self._last = now
        width, height = high.x - low.x, high.y - low.y
        center = (low.x + width / 2, low.y + height * FOCUS_HEIGHT)
        camera = self.camera
        camera.zoom_level = zoom_for(width)
        draw_list = imgui.get_window_draw_list()
        draw_list.add_rect_filled(low, high, color_u32(DEEP))
        hello_imgui.request_refresh()
        if self._layout is None:
            if self._building is None:
                self._building = _Layout.made_steps(self.rng)
            began = time.perf_counter()
            try:
                while time.perf_counter() - began < BUILD_SECONDS:
                    next(self._building)
            except StopIteration as done:
                self._layout, self._building = done.value, None
                margin = width * (1 - IN_VIEW) / 2
                seen = (
                    camera.to_plane(low.x + margin, center[1], center)[0],
                    camera.to_plane(high.x - margin, center[1], center)[0],
                )
                _run_until_seen(self._layout.game.railway, seen)
            _vignette(draw_list, low, high)
            return
        layout = self._layout
        railway = layout.game.railway
        railway.run(seconds / SECONDS_PER_MONTH)
        # Every train's pictures are asked for before the chunks, so they are drawn first and
        # ready before the trains come into sight.
        if not self._pictured:
            self._pictured = layout.trains.pages_ready(railway.trains, camera)
        board = ((low.x, low.y), (high.x, high.y))
        shaded = layout.ground.draw(draw_list, camera, center, *board, 0)
        stand = layout.ground.stand
        layout.pixels.over_ground = shaded
        layout.pixels.stand = stand.stand if shaded and stand is not None else None
        complete = layout.pixels.draw(draw_list, camera, center, board, ground_below=shaded)
        self._waited += seconds
        if complete or self._waited > READY_AT_LATEST:
            self._shown = min(1.0, self._shown + seconds / FADE_IN)
        layout.signals.draw(draw_list, railway, camera, center, near=False)
        layout.trains.draw(draw_list, railway, camera, center)
        layout.signals.draw(draw_list, railway, camera, center, near=True)
        if self._shown < 1.0:
            draw_list.add_rect_filled(low, high, color_u32((*DEEP[:3], 1.0 - self._shown)))
        _vignette(draw_list, low, high)


def _run_until_seen(railway: Railway, seen: tuple[float, float]) -> None:
    """Runs the trains on until the front of one is between the map's x `seen`, for at most
    WARM_UP seconds of play."""
    for _ in range(round(WARM_UP / WARM_STEP)):
        for train in railway.trains:
            placed = railway.position(train) if train.path else None
            if placed is not None and seen[0] < placed[0][0] < seen[1]:
                return
        railway.run(WARM_STEP / SECONDS_PER_MONTH)


def _vignette(draw_list: imgui.ImDrawList, low: imgui.ImVec2, high: imgui.ImVec2) -> None:
    """The screen's edges fading softly into the dark."""
    dark = DEEP[:3]
    edge, clear = color_u32((*dark, VIGNETTE_DARK)), color_u32((*dark, 0.0))
    across = (high.x - low.x) * VIGNETTE
    down = (high.y - low.y) * VIGNETTE
    draw_list.add_rect_filled_multi_color(low, (low.x + across, high.y), edge, clear, clear, edge)
    draw_list.add_rect_filled_multi_color((high.x - across, low.y), high, clear, edge, edge, clear)
    draw_list.add_rect_filled_multi_color(low, (high.x, low.y + down), edge, edge, clear, clear)
    draw_list.add_rect_filled_multi_color((low.x, high.y - down), high, clear, clear, edge, edge)

"""What runs behind the main menu: a layout of its own in YEAR filling the screen, drawn by the
map's own layers, so its ground, buildings, track, signals and trains look as they do in play. A
town on the sea stands round its big station, reached by four tracks, two skyscrapers among its
blocks of flats, with a platform of the station and its engine shed turned to face the view, two
mega works and a few small ones by the line, an airport, and a mega port and a refinery on the
shore. A straight double-track line runs from the station past them to another among the farms
and on out of sight, and a double-track line with the maglev's guideway on pillars over it sweeps
along the wooded hills under the mountains, past a logging camp and a sawmill, across the main
line and over a river on a concrete bridge. Trains run on the rails and maglevs on the guideway
over them, to and from stations out of sight past the edges of the screen.

In the browser the page shows a picture of the layout while the game loads (web/menu.webp, taken
with web/index.html's &backdrop), and once the layout is drawn that picture fades into it."""

import random
import sys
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
from railroads.ui.pixel.gl_util import begin_programs
from railroads.ui.pixel.ground_shader import GroundShader
from railroads.ui.pixel.layer import PixelLayer
from railroads.ui.pixel.road_surfaces import Streets
from railroads.ui.pixel.shaded_ground import ShadedGround
from railroads.ui.pixel.sheet import map_sheets
from railroads.ui.pixel.signal_layer import SignalLayer
from railroads.ui.pixel.stand_shader import StandShader
from railroads.ui.pixel.train_layer import TrainLayer
from railroads.ui.pixel.world import PixelWorld
from railroads.ui.theme import color_u32

ROWS, COLS = 44, 48
# The ways track leaves a cell, by the track point it goes through (Grid.track_points): the
# middle of one of the six edges, or the top or bottom corner.
E, SE, S, SW, W, NW, N, NE = 0, 2, 3, 4, 6, 8, 9, 10
# The row the main line runs along, and its stations, the map growing newer from west to east:
# one out of sight past the west end, the old town's and the farms', and the city's below the
# line, the line turning down to it, with its platform on a spur off its far end, turned along
# the spur.
LINE = 24
WEST, OLD_TOWN, FARMS, CITY = (LINE, 2), (LINE, 15), (LINE, 20), (26, 25)
PLATFORM, PLATFORM_WAY = (27, 26), (NW, SE)
CITY_LEVEL = 5
FARMS_LEVEL = 3
# The airport's station behind the city, and the station out of sight down the coast at the
# other end of the line under the maglev's guideway.
AIRPORT, COAST_END = (22, 30), (41, 17)
AIRPORT_LEVEL = 2
# Every station and the way its track runs through it.
STATIONS: dict[Cell, tuple[int, int]] = {
    WEST: (E, W),
    OLD_TOWN: (E, W),
    FARMS: (E, W),
    CITY: (E, W),
    AIRPORT: (E, W),
    COAST_END: (N, S),
}
# The lines, laid a piece of track to a cell: the first cell, the point track comes into it by,
# the point it leaves each cell by in turn, how many tracks wide it is and whether a maglev
# guideway stands on pillars over its rails. The main line, two tracks from the west end through
# the old town and the farms and down towards the city, four from the engine shed on; the spurs
# into the engine shed and round from the city's station to its platform; and the line under the
# guideway, from the airport across behind the city, turning down across the main line and over
# the river, and on down the coast.
LINES: tuple[tuple[Cell, int, tuple[int, ...], TrackWidth, bool], ...] = (
    ((LINE, 3), W, (E,) * 12, TrackWidth.DOUBLE, False),
    ((LINE, 16), W, (E,) * 4, TrackWidth.DOUBLE, False),
    ((LINE, 21), W, (E, E, SE), TrackWidth.DOUBLE, False),
    ((25, 23), NW, (SE, E), TrackWidth.QUADRUPLE, False),
    ((25, 23), NE, (SE,), TrackWidth.SINGLE, False),
    ((26, 26), W, (SE,), TrackWidth.SINGLE, False),
    ((22, 29), E, (W,) * 6 + (SW,) * 11 + (S,) * 4, TrackWidth.DOUBLE, True),
)
# The city's engine shed, in the cell the spur off the main line runs into, and the way its own
# track runs through it: its lead runs out towards the line, so its stalls face the view.
SHED, SHED_WAY = (24, 24), (SW, NE)
# The first row of the foothills under the mountains in each column, coming further down at
# the sides, where the menu's panel does not hide them; how many rows of foothills there are
# before the plain; how many rows of meadow lie under them before the woods, as trees on and
# just under the slopes would be drawn stretched up them; and the first row of the plain clear
# of woods in each column.
FOOT = (
    (15,) * 10
    + (16, 16, 15, 15, 16, 16, 15, 15, 16, 16, 15)
    + (14,) * 5
    + (15, 16, 17, 17, 16, 15, 16, 17, 17, 16, 15, 15)
    + (16, 16, 15, 15, 16, 16, 15, 15, 16, 16)
)
HILL_ROWS = 1
MEADOW_ROWS = 2
WOODS_FOOT = (22,) * 21 + (23,) * 3 + (22,) * 3 + (21,) * 21
# How high the land stands, in metres: the plain by the sea, and the hills rising CLIMB more for
# every row further back; the mountains rise on their own ridges (railroads.ui.pixel.relief).
PLAIN, HILLS, CLIMB, MOUNTAINS = 40, 120, 40, 300
# The sea, by the first column of sea in each row from where the coast comes into view.
COAST: dict[int, int] = {
    row: col
    for row, col in zip(
        range(20, ROWS),
        (34, 33, 34, 32, 33, 31, 31, 29, 29, 28, 28) + (27, 28) * 6 + (27,),
        strict=True,
    )
}
# The river, from its mouth on the sea to where it comes in from the west.
RIVER: tuple[Cell, ...] = (
    (31, 26),
    (31, 25),
    (31, 24),
    (32, 24),
    (32, 23),
    (32, 22),
    (33, 20),
    (33, 19),
    (33, 18),
    (32, 18),
    (32, 17),
    (32, 16),
    (33, 14),
    (33, 13),
    (33, 12),
    (32, 12),
    (32, 11),
    (32, 10),
    (33, 8),
    (33, 7),
    (33, 6),
    (32, 6),
    (32, 5),
    (32, 4),
    (33, 2),
    (33, 1),
    (33, 0),
)
# The city round its station, by how many steps away from it each cell is: blocks of flats in
# the middle, tenements round them and houses at the edge, with no more than tenements in front
# of the line, where they would hide it; and the buildings standing out in it.
CITY_STEPS = 3
CITY_RINGS: tuple[tuple[BuildingKind, ...], ...] = (
    (BuildingKind.FLATS,) * 3,
    (BuildingKind.FLATS, BuildingKind.TENEMENT, BuildingKind.TENEMENT, BuildingKind.TENEMENT),
    (BuildingKind.TENEMENT, BuildingKind.HOUSE, BuildingKind.HOUSE, BuildingKind.HOUSE),
)
LANDMARKS: dict[Cell, tuple[BuildingKind, ...]] = {
    (25, 26): (BuildingKind.SKYSCRAPER, BuildingKind.FLATS),
    (24, 26): (BuildingKind.SKYSCRAPER, BuildingKind.FLATS),
    (25, 27): (BuildingKind.CATHEDRAL,),
    (27, 23): (BuildingKind.THEATRE,),
}
# The mega works at the back of the city, not right behind its station, where a works filling its
# cell would look as if it stood on the station's roofs, the airport under its own station past the
# city with the newest works round it, the mega port and the refinery on the shore, and the
# sawmill and the logging camp in the woods behind the farms.
WORKS: dict[Cell, tuple[BuildingKind, ...]] = {
    (23, 24): (BuildingKind.MEGA_FACTORY,),
    (23, 25): (BuildingKind.MEGA_STEEL_MILL,),
    (24, 30): (BuildingKind.AIRPORT,),
    (23, 30): (BuildingKind.BIG_PLANE_FACTORY,),
    (23, 31): (BuildingKind.ELECTRONICS_PLANT,),
    (24, 31): (BuildingKind.CAR_FACTORY,),
    (25, 29): (BuildingKind.APPLIANCE_FACTORY,),
    (24, 29): (BuildingKind.PLASTICS_WORKS,),
    (23, 29): (BuildingKind.GAS_POWER_PLANT,),
    (28, 28): (BuildingKind.MEGA_PORT,),
    (29, 27): (BuildingKind.REFINERY,),
    (22, 20): (BuildingKind.SAWMILL, BuildingKind.HOUSE),
    (20, 20): (BuildingKind.LOGGING_CAMP,),
}
# The old town round its station: houses round a church, with its tavern, bakery, dairy and
# brewery.
OLD_TOWN_BUILDINGS: dict[Cell, tuple[BuildingKind, ...]] = {
    (23, 15): (BuildingKind.CHURCH, BuildingKind.HOUSE),
    (23, 14): (BuildingKind.HOUSE,) * 3,
    (25, 14): (BuildingKind.TAVERN, BuildingKind.HOUSE, BuildingKind.HOUSE),
    (25, 15): (BuildingKind.BAKERY, BuildingKind.HOUSE),
    (22, 15): (BuildingKind.DAIRY, BuildingKind.HOUSE),
    (25, 16): (BuildingKind.BREWERY, BuildingKind.HOUSE),
    (23, 16): (BuildingKind.HOUSE,) * 2,
    (22, 14): (BuildingKind.HOUSE,) * 2,
    (26, 14): (BuildingKind.HOUSE,) * 2,
    (26, 15): (BuildingKind.HOUSE,),
    (23, 13): (BuildingKind.HOUSE,),
}
# Where the farms are: round the farms' station, as far as FARM_REACH cells, between the old
# town and the city, by the columns they take in front of the line and behind it below the woods.
FARM_REACH = 5
FARMS_IN_FRONT = (17, 21)
FARMS_BEHIND = (17, 21)
# Woods on the plain in front, past the farms, as (first row, last row, first column, last
# column).
FRONT_WOODS = ((34, 43, 0, 25), (32, 43, 0, 13))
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
# The share of the cells left as meadow between the farms.
MEADOWS = 0.25
# The trains, the newer the further east they run, each setting out in sight: the Prussian T 3 of
# 1882 between the old town and the farms, a Ty2 bringing goods from the old town to the city, a
# post-war diesel bringing the farms' goods to the city, a modern diesel between the farms and the
# city and another on the line under the guideway, and maglevs over it. Each runs an engine picked
# at random among those of its power and kind that came out in its years.
TANK = (1882, 1882)
TY2 = (1942, 1942)
DIESEL = (1945, 1975)
MODERN = (1985, 2010)
# The view: as close as the map's zoom levels go while showing SHOWN_COLS cells across, with the
# middle of the layout, FOCUS, FOCUS_HEIGHT of the way down the screen.
SHOWN_COLS = 18
# The furthest out of the map's zoom levels the pixel art is drawn at, which the view never goes
# past, however narrow the screen.
PIXEL_ZOOM = ZOOM_CELL_WIDTHS.index(PIXEL_CELL_WIDTH)
FOCUS = (25, 22)
FOCUS_HEIGHT = 0.55
# The trains start standing at their first stops, out of sight, so before the layout first
# shows it runs ahead in steps of WARM_STEP seconds of play until a train's front is in the
# middle of the view, IN_VIEW of its width, for at most WARM_UP seconds.
WARM_UP = 60.0
WARM_STEP = 0.25
IN_VIEW = 0.6
# The year the layout stands in: late enough for its towns' streets to be asphalt with cars
# parked along them.
YEAR = 2000
PEOPLE = (Good.PASSENGERS,)
PASSENGER_KINDS = (Kind.PIONEER, Kind.LIGHT, Kind.REGIONAL, Kind.GENERAL, Kind.EXPRESS)
GOODS_KINDS = (Kind.GENERAL, Kind.HEAVY)
FARM_GOODS = (Good.WHEAT, Good.CATTLE, Good.POTATOES, Good.MILK, Good.WOOL, Good.APPLES)
# How long each frame spends putting the layout together before it first shows, and how long it
# takes to come out of the dark once its ground and buildings are all drawn, so nothing on it is
# seen being drawn; each train comes into sight once its pictures are ready
# (railroads.ui.pixel.train_layer.TRAIN_FADE).
BUILD_SECONDS = 0.012
# How many of the map's shader programs a frame putting the layout together begins compiling.
PROGRAMS_A_FRAME = 2
FADE_IN = 0.6
# About how many steps putting the layout together takes (_Layout.made_steps), and the share of
# the menu's loading they make, the rest being the chunks in view painted: what the web page's
# progress shows while the menu gets ready (_tell_page).
BUILD_STEPS = 19
BUILD_SHARE = 0.6
# How long the layout waits for all of that at most before it comes out of the dark anyway: only
# for when something went wrong, as it would be seen being painted.
READY_AT_LATEST = 20.0
# How far the screen's edges fade into the dark, as a share of its width and height, and how
# dark they get.
VIGNETTE = 0.18
VIGNETTE_DARK = 0.55


def layout_map() -> TileMap:
    """The layout's land: mountains along the back, wooded hills under them, and a plain running
    down to the sea in the east, with a river coming across it from the west into the sea."""
    grid = HexGrid(rows=ROWS, cols=COLS, km_per_cell=2.0)
    shape = grid.shape
    rows, cols = np.indices(shape)
    foot = np.array(FOOT)[cols]
    mountains = rows < foot
    hills = ~mountains & (rows < foot + HILL_ROWS)
    relief = np.full(shape, Relief.FLAT, dtype=np.uint8)
    relief[mountains] = Relief.MOUNTAINS
    relief[hills] = Relief.HILLS
    noise = np.random.default_rng(5).integers(0, 30, shape)
    height = np.where(hills, HILLS + CLIMB * (foot + HILL_ROWS - rows), PLAIN)
    height = np.where(mountains, MOUNTAINS, height)
    vegetation = np.full(shape, Vegetation.GRASS, dtype=np.uint8)
    woods = (rows >= foot + HILL_ROWS + MEADOW_ROWS) & (rows < np.array(WOODS_FOOT)[cols])
    vegetation[woods] = Vegetation.FOREST
    for first, last, west, east in FRONT_WOODS:
        vegetation[first : last + 1, west : east + 1] = Vegetation.FOREST
    terrain = np.full(shape, Terrain.LAND, dtype=np.uint8)
    for row, coast in COAST.items():
        terrain[row, coast:] = Terrain.SEA
    for cell in RIVER:
        terrain[cell] = Terrain.RIVER
    water = terrain != Terrain.LAND
    height = np.where(water, 0, height)
    return TileMap(
        name="Layout",
        grid=grid,
        bounds=Bounds(west=14.0, east=15.0, south=50.0, north=51.0),
        terrain=terrain,
        vegetation=vegetation,
        temperature=np.full(shape, Temperature.NORMAL, dtype=np.uint8),
        height_m=(height + noise * ~water).astype(np.int16),
        relief=relief,
    )


def layout_game(rng: random.Random) -> Game:
    """The layout as a game of its own in YEAR: its stations, the city's raised to its level with
    its platform and its engine shed, its lines, the old town, the city, the works and the farms,
    and the trains, the newer the further east they run, on the rails and maglevs on the
    guideway."""
    game = Game(Constructions(layout_map()), start_year=YEAR)
    game.finances.cash = 1e12
    for station, ends in STATIONS.items():
        game.build_station(station, ends)
    railway = game.railway
    for station, level in ((CITY, CITY_LEVEL), (FARMS, FARMS_LEVEL), (AIRPORT, AIRPORT_LEVEL)):
        while railway.level(station) < level and railway.upgrade(station):
            pass
    routes.add_platform(game.growth, CITY, PLATFORM, PLATFORM_WAY)
    for cell, entry, exits, width, maglev in LINES:
        _lay(game.constructions, cell, entry, exits, width, maglev)
    routes.add_facility(game.growth, CITY, Facility.ENGINE_SHED, SHED, SHED_WAY)
    while railway.shed_level(SHED) < SHED_LEVELS and railway.upgrade_shed(SHED):
        pass
    _build_towns(game.constructions)
    _sow_farms(game.constructions, random.Random(3))
    for stops, power, kinds, years, goods in (
        ((OLD_TOWN, FARMS), Power.STEAM, (Kind.LIGHT,), TANK, PEOPLE),
        ((OLD_TOWN, CITY, OLD_TOWN, WEST), Power.STEAM, GOODS_KINDS, TY2, FARM_GOODS),
        ((FARMS, CITY), Power.DIESEL, GOODS_KINDS, DIESEL, FARM_GOODS),
        ((FARMS, CITY), Power.DIESEL, PASSENGER_KINDS, MODERN, PEOPLE),
        ((COAST_END, AIRPORT), Power.DIESEL, PASSENGER_KINDS, MODERN, PEOPLE),
        ((AIRPORT, COAST_END), Power.MAGLEV, (Kind.EXPRESS,), MODERN, PEOPLE),
        ((COAST_END, AIRPORT), Power.MAGLEV, (Kind.EXPRESS,), MODERN, PEOPLE),
    ):
        _run_train(railway, rng, stops, _engines(power, kinds, years), rng.choice(goods))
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
    by the next of `exits`, over water on the oldest kind of bridge that carries it: a maglev
    guideway on pillars over its rails on a concrete one."""
    grid = constructions.tile_map.grid
    bridge = next(kind for kind in Bridge if carries(kind, int(width), maglev=maglev))
    for exit in exits:
        bed = TrackBed.GROUND
        if constructions.tile_map.tile(cell).terrain != Terrain.LAND:
            bed = TrackBed.BRIDGE
        piece = Track(cell, (entry, exit), width, bed, maglev=maglev, bridge=bridge)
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


def _build_towns(constructions: Constructions) -> None:
    """The buildings standing out in the city, the works and the old town, then the rest of the
    city round its station, nothing taller than tenements in front of the line."""
    grid = constructions.tile_map.grid
    for cell, kinds in (LANDMARKS | WORKS | OLD_TOWN_BUILDINGS).items():
        _build(constructions, cell, kinds)
    near = grid.within(CITY, CITY_STEPS)
    for cell, steps in sorted(near.items(), key=lambda item: item[1]):
        if steps:
            kinds = CITY_RINGS[steps - 1]
            if cell[0] > LINE:
                kinds = tuple(
                    BuildingKind.TENEMENT if k == BuildingKind.FLATS else k for k in kinds
                )
            _build(constructions, cell, kinds)


def _sow_farms(constructions: Constructions, rng: random.Random) -> None:
    """Farms of every kind round the farms' station, between the old town and the city in front
    of the line and behind it below the woods, with meadows left between them."""
    vegetation = constructions.tile_map.vegetation
    for row, col in sorted(constructions.tile_map.grid.within(FARMS, FARM_REACH)):
        west, east = FARMS_IN_FRONT if row > LINE else FARMS_BEHIND
        if not west <= col <= east or (row < LINE and row < WOODS_FOOT[col]):
            continue
        if vegetation[row, col] != Vegetation.GRASS or rng.random() < MEADOWS:
            continue
        _build(constructions, (row, col), (rng.choice(FARM_KINDS),))


def _engines(
    power: Power, kinds: tuple[Kind, ...], years: tuple[int, int]
) -> Callable[[Engine], bool]:
    """Whether an engine is of the power and one of the kinds, out in the years."""

    def fits(engine: Engine) -> bool:
        return (
            engine.power == power and engine.kind in kinds and years[0] <= engine.year <= years[1]
        )

    return fits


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
            streets=Streets.of(game.growth.year),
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
    # Whether the whole map in view is painted, and whether every train has its pictures.
    _laid: bool = False
    _pictured: bool = False
    _steps: int = 0
    _most_waiting: int = 0
    _programs: list[tuple[str, str]] = field(default_factory=list)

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
                if hello_imgui.is_using_hello_imgui():
                    self._programs = [
                        *GroundShader.program_sources(),
                        *StandShader.program_sources(),
                    ]
            # The graphics card compiles the map's shaders while the layout is put together, a
            # few begun each frame, rather than all on the frame it is first drawn.
            begin_programs(self._programs[:PROGRAMS_A_FRAME])
            del self._programs[:PROGRAMS_A_FRAME]
            began = time.perf_counter()
            try:
                while time.perf_counter() - began < BUILD_SECONDS:
                    next(self._building)
                    self._steps += 1
            except StopIteration as done:
                self._layout, self._building = done.value, None
                margin = width * (1 - IN_VIEW) / 2
                seen = (
                    camera.to_plane(low.x + margin, center[1], center)[0],
                    camera.to_plane(high.x - margin, center[1], center)[0],
                )
                _run_until_seen(self._layout.game.railway, seen)
            _tell_page(BUILD_SHARE * min(1.0, self._steps / BUILD_STEPS))
            _vignette(draw_list, low, high)
            return
        layout = self._layout
        railway = layout.game.railway
        railway.run(seconds / SECONDS_PER_MONTH)
        board = ((low.x, low.y), (high.x, high.y))
        shaded = layout.ground.draw(draw_list, camera, center, *board, 0)
        stand = layout.ground.stand
        layout.pixels.over_ground = shaded
        layout.pixels.stand = stand.stand if shaded and stand is not None else None
        layout.pixels.unpack = None if stand is None else stand.unpack
        layout.pixels.unseen = not self._laid
        complete = layout.pixels.draw(draw_list, camera, center, board, ground_below=shaded)
        self._waited += seconds
        if self._shown == 0.0:
            waiting = layout.pixels.waiting()
            self._most_waiting = max(self._most_waiting, waiting, 1)
            _tell_page(BUILD_SHARE + (1 - BUILD_SHARE) * (1 - waiting / self._most_waiting))
        self._laid = self._laid or complete or self._waited > READY_AT_LATEST
        if self._shown < 1.0 and self._laid:
            self._shown = 1.0 if _page_fades() else min(1.0, self._shown + seconds / FADE_IN)
        layout.signals.draw(draw_list, railway, camera, center, near=False)
        # The trains' pictures, which take seconds each, are asked for only once the whole map is
        # painted: the same workers paint both, and the map would wait for them.
        if self._laid:
            if not self._pictured:
                self._pictured = layout.trains.pages_ready(railway.trains, camera)
            pixels, ground = layout.pixels, layout.ground
            over = pixels.draw_near_sides, pixels.draw_again, ground.draw_again
            layout.trains.draw(draw_list, railway, camera, center, *over)
        layout.signals.draw(draw_list, railway, camera, center, near=True)
        if self._shown < 1.0:
            draw_list.add_rect_filled(low, high, color_u32((*DEEP[:3], 1.0 - self._shown)))
        _vignette(draw_list, low, high)


def _tell_page(share: float) -> None:
    """Tells the web page how far the layout has got, from 0 to 1, for the progress it shows
    while the game loads (web/index.html)."""
    if sys.platform != "emscripten":
        return
    import js

    building = getattr(js, "railroadsMenuBuilding", None)
    if building is not None:
        building(share)


def _page_fades() -> bool:
    """Tells the web page the layout is drawn, so the picture of it the page shows while the game
    loads fades into it (web/index.html); False where there is no such picture."""
    if sys.platform != "emscripten":
        return False
    import js

    drawn = getattr(js, "railroadsMenuDrawn", None)
    return drawn is not None and bool(drawn())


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

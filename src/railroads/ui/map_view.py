"""Draws one TileMap. Zoomed out, the ground is one smooth texture with the cell grid and
buildings as dots on top; close up, it is pixel art (see railroads.ui.pixel). The hovered cell, a
compass and the minimap go over both."""

import math
import time
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import Enum
from functools import partial

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa

from railroads import maps
from railroads.kept import Kept, KeptFor
from railroads.mapgen.world import WorldLand
from railroads.sim.constructions import (
    BuildingKind,
    Constructions,
    Station,
)
from railroads.sim.game import Game
from railroads.sim.geo import Coord
from railroads.sim.goods import Good
from railroads.sim.grids import Cell
from railroads.sim.growth import Growth
from railroads.sim.ladder_types import Ladder
from railroads.sim.lots import Lots
from railroads.sim.railway import Railway
from railroads.sim.station_trade import StationPreview
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import TileMap
from railroads.sim.year_caches import boards_changed
from railroads.ui import kit
from railroads.ui.build_menu import (
    STATION_EDGE,
    BuildMenu,
    Tool,
    draw_station_reach,
    draw_track,
    station_reach_fills,
)
from railroads.ui.building_spots import BuildingSpots, cell_spots
from railroads.ui.buildings import draw_building_dots
from railroads.ui.goods_search import draw_cell_good, draw_goods_legend
from railroads.ui.ground_picture import GroundLayout, GroundPictures, Pixels, cell_colors
from railroads.ui.growth_window import GrowthWindow, draw_cell_odds, draw_legend
from railroads.ui.hex_details import draw_hex_details, draw_shares
from railroads.ui.hex_rows import HexDetails, details_title, recently_described
from railroads.ui.iso_camera import LOOKS, PIXEL_CELL_WIDTH, ZOOM_CELL_WIDTHS, IsoCamera, Vec2
from railroads.ui.land_offers import Board, Box, LandOffers, PlacePicture
from railroads.ui.map_corner import CornerButton, draw_corner
from railroads.ui.map_input import MapInput
from railroads.ui.map_overlays import (
    CONSUMER_WASH,
    MOODS_LEGEND,
    MOODS_TITLE,
    SELECTED_COLOR,
    TOWNS_NOTE,
    TOWNS_TITLE,
    cell_moods,
    consumers_in_reach,
    draw_compass,
    draw_found,
    draw_found_on_overview,
    draw_glints,
    draw_grid_lines,
    draw_hand_out,
    draw_hovered_buildings,
    draw_moods,
    draw_outline,
    draw_owned_markers,
    draw_pointed_at,
    draw_starving,
    draw_station_names,
    draw_status,
    draw_supply_goods,
    draw_supply_lines,
    hand_out_reach,
    mood_tint,
    station_named_at,
    status_text,
    tint_colours,
    town_cells,
    visible_area,
)
from railroads.ui.map_tools import MapTools
from railroads.ui.minimap import (
    FRAME_PAD,
    Minimap,
    MinimapLayout,
    Network,
    Panel,
    view_corners,
)
from railroads.ui.ornate import keep_in_front
from railroads.ui.palette import WALNUT
from railroads.ui.paper_land import PaperLand, track_pieces
from railroads.ui.pixel.dots_shader import DotShader, dot_vertices, icon_looks
from railroads.ui.pixel.engine_pictures import EnginePictures
from railroads.ui.pixel.far_relief import FarRelief, far_relief
from railroads.ui.pixel.far_shader import FarShader, cell_kinds
from railroads.ui.pixel.ground_shader import GroundShader, TintLayer
from railroads.ui.pixel.layer import PixelLayer
from railroads.ui.pixel.new_marks import BoardMarks, Marked, NewMarks
from railroads.ui.pixel.paper_shader import PLAIN, Way
from railroads.ui.pixel.relief import Elevation
from railroads.ui.pixel.road_surfaces import Streets
from railroads.ui.pixel.scenery import buildings_drawn, owned_tops
from railroads.ui.pixel.shaded_ground import ShadedGround
from railroads.ui.pixel.sheet import map_sheets
from railroads.ui.pixel.signal_layer import SignalLayer
from railroads.ui.pixel.supply_line_shader import SupplyLineShader
from railroads.ui.pixel.track_ends import RISE
from railroads.ui.pixel.track_preview import TrackPreview
from railroads.ui.pixel.train_layer import TrainLayer
from railroads.ui.pixel.world import PixelWorld
from railroads.ui.port_window import PortWindow
from railroads.ui.search import BuildingSearch
from railroads.ui.sound import SOUND, heard_on_screen, play
from railroads.ui.spotlight import pulsing_brass
from railroads.ui.station_preview import draw_station_preview
from railroads.ui.station_window import (
    CARD_WIDTH,
    StationWindow,
    draw_station_card,
    draw_station_summary,
)
from railroads.ui.summaries_panel import SummariesPanel
from railroads.ui.supply_lines import End, Runs, SupplyLine, line_width, supply_lines
from railroads.ui.theme import (
    BRASS,
    DOT,
    OVERLAY_FLAGS,
    SIDE_WINDOW_POS,
    legend,
    rgba_u32,
    tip,
    window_top,
)
from railroads.ui.wires_lens import WIRES_HELP, WIRES_LEGEND, WIRES_TITLE, draw_wires, wires_of
from railroads.words import many

# How many frames pass between asking for the pictures of engines to be drawn ahead.
PICTURES_EVERY = 10
BACKGROUND_COLOR = (0.08, 0.09, 0.11, 1.0)
# How long the mouse rests on a station, in seconds, before its card shows.
STATION_CARD_DELAY = 1.0
DETAILS_SIZE = (660.0, 420.0)
# The windows and drawers opening where the hovered cell's card goes.
SIDE_WINDOWS = ("details", "shares", "glance", "station", "port")
SHARES_SIZE = (400.0, 400.0)
# Stepping to a building found zooms in at least this far, so it can be seen.
VISIT_ZOOM = ZOOM_CELL_WIDTHS.index(2 * PIXEL_CELL_WIDTH)
# How much of the map's width cells shown together (show) may take, the rest left to windows,
# and the furthest out it zooms for them, where lots and towns can still be told apart.
SHOWN_SHARE = 0.5
SHOWN_ZOOM_MOST = ZOOM_CELL_WIDTHS.index(PIXEL_CELL_WIDTH // 2)
# How long the view flies to a place, in seconds: at the least, more for each cell it is away, and
# at the most.
FLIGHT_SECONDS = 0.6
FLIGHT_A_CELL = 0.06
FLIGHT_MOST = 1.8
# Slopes are lit from the top-left of the screen.
LIGHT_ON_SCREEN = (-1.0, -1.0)
# How far above the minimap, or from the map's corner without one, the buttons over it sit, and how
# far above them what a lens's colours mean.
CORNER_GAP = 8.0
# How far from the board with the company's money the strip telling what is under the mouse ends,
# and how little room beside the board sends it down under it.
STRIP_GAP = 8.0
LEAST_STRIP = 200.0
# How thick the outline is round a cell the tutorial wants clicked.
SPOT_WIDTH = 4.0
# How much of what lies under them the lines to the places a building trades with hide, and how high
# they end on a building, as a share of how high it rises over the spot it stands on.
LINES_OPACITY = 0.7
LINES_END = 0.7


# How loud sounds on the map are with it zoomed all the way out, against all the way in.
QUIETEST_ZOOMED_OUT = 0.25


@dataclass(frozen=True)
class TrainHeard:
    """What a train was doing as the map last listened: whether it was on its way, how many
    stops it had reached and what its cars held."""

    moving: bool
    arrivals: int
    load: float


class Lens(Enum):
    """What the map can be tinted by: how satisfied buildings are, which town they are in, or
    the chance of a kind of building coming up (railroads.ui.growth_window), where a good is made
    and wanted (railroads.ui.goods_search), or where track has overhead wires
    (railroads.ui.wires_lens)."""

    SATISFACTION = "satisfaction"
    TOWNS = "towns"
    GROWTH = "growth"
    GOODS = "goods"
    WIRES = "wires"


# The lenses' buttons: their icons and names, and what they do.
LENSES = (
    (
        Lens.SATISFACTION,
        fa.ICON_FA_SMILE,
        "Satisfaction",
        "tint the land by how satisfied its buildings are (or hold Shift)",
    ),
    (
        Lens.TOWNS,
        fa.ICON_FA_USERS,
        "Towns",
        "tint the land by town; passengers and mail only travel between towns",
    ),
    (
        Lens.GOODS,
        fa.ICON_FA_CUBES,
        "Goods",
        "tint the land by where a good is made and wanted; pick it in the search window",
    ),
    (
        Lens.GROWTH,
        fa.ICON_FA_LEAF,
        "Growth",
        "what may come up; pick a kind of building to tint the land by its chance in a year",
    ),
    (
        Lens.WIRES,
        fa.ICON_FA_BOLT,
        "Wires",
        "show track with overhead wires in yellow and, in red, where the wires stop",
    ),
)


def _whole_pixels(top_left: Vec2, bottom_right: Vec2) -> Box:
    """The box of the screen between these corners, in points, grown to whole device pixels."""
    density = imgui.get_io().display_framebuffer_scale.x
    return (
        math.floor(top_left[0] * density) / density,
        math.floor(top_left[1] * density) / density,
        math.ceil(bottom_right[0] * density) / density,
        math.ceil(bottom_right[1] * density) / density,
    )


# Up to how many points at once have their lifts remembered, rather than worked out every time.
FEW_MARKS = 256


@dataclass
class Flight:
    """The view on its way from one place to another: it moves at the further out of the two
    zooms, slowly at either end, and zooms in once there."""

    start: IsoCamera
    end: IsoCamera
    # For how long it has flown, in seconds, and where it left the view last.
    flown: float = 0.0
    left: tuple[float, float, int] | None = None

    @property
    def seconds(self) -> float:
        cells = math.hypot(
            self.end.center_x - self.start.center_x, self.end.center_y - self.start.center_y
        )
        return min(FLIGHT_SECONDS + FLIGHT_A_CELL * cells, FLIGHT_MOST)

    def steer(self, camera: IsoCamera, passed: float) -> bool:
        """Moves the camera on by so many seconds; False once it is there, or if something else
        has moved it since."""
        if self.left not in (None, (camera.center_x, camera.center_y, camera.zoom_level)):
            return False
        self.flown += passed
        share = min(self.flown / self.seconds, 1.0)
        eased = share * share * (3 - 2 * share)
        start, end = self.start, self.end
        camera.center_x = start.center_x + (end.center_x - start.center_x) * eased
        camera.center_y = start.center_y + (end.center_y - start.center_y) * eased
        there = share >= 1.0
        camera.zoom_level = end.zoom_level if there else min(start.zoom_level, end.zoom_level)
        self.left = camera.center_x, camera.center_y, camera.zoom_level
        return not there


class OnGround:
    """A camera that puts map points on the raised ground of the pixel map: like the camera it
    stands for, but each point lifted by the ground under it (railroads.ui.pixel.relief)."""

    def __init__(self, camera: IsoCamera, elevation: Elevation) -> None:
        self._camera = camera
        self._elevation = elevation

    def __getattr__(self, name: str) -> object:
        return getattr(self._camera, name)

    def to_screen(self, x: Coord, y: Coord, screen_center: Vec2) -> tuple[Coord, Coord]:
        sx, sy = self._camera.to_screen(x, y, screen_center)
        if np.ndim(x) == 0 and np.ndim(y) == 0:
            lift = self._elevation.lift_at(float(x), float(y)) * self._camera.pixel_scale
            return float(sx), float(sy - lift)
        if np.size(x) <= FEW_MARKS:
            # Where marks stand, such as the dollars over the player's buildings, frame after frame.
            xs, ys = np.broadcast_arrays(x, y)
            return sx, sy - self._elevation.lifts_at(xs, ys) * self._camera.pixel_scale
        return sx, sy - self._elevation.lift(x, y) * self._camera.pixel_scale


# How long the mouse must rest in a cell, in seconds, before a station's first month there is
# worked out, and how long that may take of each frame.
FIRST_MONTH_REST_S = 0.12
FIRST_MONTH_STEP_S = 0.006


@dataclass
class _FirstMonth:
    """A station's first month in a cell, worked out a little a frame (MapView._station_preview)."""

    steps: Steps[StationPreview]
    since: float
    preview: StationPreview | None = None

    def work_on(self, seconds: float) -> None:
        until = time.perf_counter() + seconds
        while self.preview is None:
            try:
                next(self.steps)
            except StopIteration as done:
                self.preview = done.value
            if time.perf_counter() >= until:
                return


class MapView:
    def __init__(self, game: Game, world: WorldLand | None = None) -> None:
        self.game = game
        tile_map = game.tile_map
        self._satisfaction = self.growth.satisfaction()
        self.minimap = Minimap(tile_map, maps.world_land() if world is None else world)
        self._spots_kept: BuildingSpots | None = None
        # What is left of showing what the last month changed (show_month).
        self._showing: Steps[None] | None = None
        self._tops_kept: tuple[tuple[int, int], list[tuple[float, float, float]]] | None = None
        self._look = LOOKS[tile_map.grid.kind]
        width, height = tile_map.grid.size()
        self.camera = IsoCamera(
            center_x=width / 2,
            center_y=height / 2,
            angle_deg=self._look.angle_deg,
            cell_units=self._look.cell_units,
        )
        self._layout: GroundLayout | None = None
        self._pictures: GroundPictures | None = None
        self._pixels: PixelLayer | None = None
        self._trains: TrainLayer | None = None
        self._signals: SignalLayer | None = None
        # The engines' pictures for the trains window and the buy screen.
        self._engine_pictures = EnginePictures(self._train_layer)
        self._preview: TrackPreview | None = None
        self._textures: dict[bool, hello_imgui.TextureGpu] = {}
        # Which of those the frame drawn last showed, the ones a month paints again in its colours.
        self._textures_shown: set[bool] = set()
        # How many times the cells' colours on the ground pictures have changed.
        self._ground_version = 0
        # The land under the trains window's map.
        self._paper = PaperLand(self.growth, lambda: self._ground_version)
        # The same land under the minimap, and the railway on it, found again as track changes.
        self._small_paper = self._paper.another()
        self._network: Kept[Network] = Kept()
        # The pixel map's ground as the graphics card draws it (railroads.ui.pixel.shaded_ground),
        # and how many times the cells' colours have changed, so it takes them up again.
        self._shaded: ShadedGround | None = None
        self._colors_version = 0
        # The shader drawing the building dots zoomed out, once tried.
        self._dots: DotShader | None = None
        # The glow round new buildings close up, once any are, and on the board.
        self._new_marks: NewMarks | None = None
        self._board_marks = BoardMarks()
        self._dots_tried = False
        # The shader drawing the zoomed-out ground as a board of cells, once tried, and the hills
        # and mountains standing on it.
        self._far: FarShader | None = None
        self._far_tried = False
        self._far_relief: list[FarRelief] | None = None
        # The board of the land for sale round the map, with the picture of that land it shows.
        self._land_board: tuple[PlacePicture, FarShader] | None = None
        self.hovered: Cell | None = None
        # The art pixel last looked up under the mouse and the ground point showing there, as the
        # mouse often rests while frames go on.
        self._under: tuple[tuple[float, float], tuple[float, float]] | None = None
        # The cell whose details are open, picked by clicking without dragging.
        self.selected: Cell | None = None
        # The buildings that take what the selected cell makes.
        self._consumers: Kept[tuple[Cell, ...]] = Kept()
        # The lines to the places the building looked at trades with, the shader drawing them, once
        # tried, and for how many seconds their glints have run, as they do while time passes.
        self._supply_lines: Kept[list[SupplyLine]] = Kept()
        self._line_runs: Kept[Runs] = Kept()
        self._lines: SupplyLineShader | None = None
        self._lines_tried = False
        self._glinted = 0.0
        self._time_passes = False
        # The cells Shift tints by how satisfied their buildings are, their packed colours, and
        # those where a kind of building gets nothing.
        self._moods: Kept[tuple[npt.NDArray[np.intp], list[int], npt.NDArray[np.intp]]] = Kept()
        # The lens turned on over the map's corner, if any, and the town tints.
        self.lens: Lens | None = None
        self._towns: Kept[tuple[npt.NDArray[np.intp], list[int]]] = Kept()
        # The small map in the corner on screen, which the buttons over the corner sit above, if
        # one is shown.
        self._corner_map: Panel | None = None
        self.build = BuildMenu()
        # What came of the last Buy or Sell pressed in the shares window, and the kind of building
        # in the selected cell whose shares it shows, if open.
        self._bought = ""
        self.shares_of: tuple[Cell, BuildingKind] | None = None
        # The station levels the map shows, to redraw stations raised since.
        self._shown_levels: dict[Cell, int] = dict(self.railway.levels)
        # What the build tools do with clicks, and the mouse and keys (railroads.ui.map_tools,
        # railroads.ui.map_input).
        self.tools = MapTools(self)
        self.input = MapInput(self)
        self._map_rect: tuple[Vec2, Vec2] = ((0.0, 0.0), (0.0, 0.0))
        # What a station built in the cell under the mouse would reach, and what each station
        # standing reaches.
        self._station_previewed: Kept[StationPreview] = Kept()
        # The first month of a station built there, being worked out since when, or worked out.
        self._first_month: Kept[_FirstMonth] = Kept()
        self._built_previewed: KeptFor[Cell, StationPreview] = KeptFor()
        # The station the mouse rests on, and since when, in imgui's seconds.
        self._resting: tuple[Cell, float] | None = None
        self.summaries = SummariesPanel()
        self.station_window = StationWindow()
        # The station whose summary a left click opened (_draw_glance).
        self.glanced: Cell | None = None
        self.port_window = PortWindow()
        self.search = BuildingSearch()
        # The growth window and the kind the growth lens shows (railroads.ui.growth_window).
        self.growth_window = GrowthWindow()
        # The top left corner on screen of the buttons over the map's corner, which the lenses'
        # legends sit above.
        self.corner: Vec2 = (0.0, 0.0)
        # Where on the screen the monthly summaries' cards end: over those buttons, or over a
        # lens's legend where one was last drawn.
        self._cards_foot = math.inf
        # The land around the map the player can buy (railroads.ui.land_offers).
        self.land = LandOffers()
        # The cells the tutorial wants clicked, marked on the map (railroads.ui.spotlight), each
        # with what it is called, if it has a name.
        self.spotlit: dict[Cell, str] = {}
        # The only cells a click opens while a step of the tutorial locks the rest, None for all.
        self.opens_only: frozenset[Cell] | None = None
        # The view on its way to another place, if it flies there.
        self._flight: Flight | None = None
        # How much of the map's right side the tutorial's window covers.
        self.covered_right = 0.0
        # Whether a window as big as the screen, such as the supply and demand boards, covers
        # the map, which then shows no status strip in the gap above it.
        self.covered = False
        # Where on the screen the board with the company's money, hanging over the map from the
        # top bar, begins; the status strip ends before it.
        self.board_left = math.inf
        # What each train was doing when the map last listened to it (_hear_trains).
        self._heard_trains: dict[str, TrainHeard] = {}

    @property
    def tile_map(self) -> TileMap:
        return self.game.tile_map

    @property
    def constructions(self) -> Constructions:
        return self.game.constructions

    @property
    def growth(self) -> Growth:
        return self.game.growth

    @property
    def railway(self) -> Railway:
        return self.game.railway

    def gui(self) -> None:
        self._textures_shown.clear()
        if self.railway.levels != self._shown_levels:
            raised = {
                cell
                for cell, level in self.railway.levels.items()
                if self._shown_levels.get(cell) != level
            }
            self._shown_levels = dict(self.railway.levels)
            self.buildings_changed(raised)
        self.input.handle_keys()
        self._fly()
        self._draw_map()
        self._draw_details()
        self._draw_glance()
        self.build.maglev_open = self.railway.maglev_open
        self.build.electric_open = self.railway.electric_open
        self.build.quadruple_open = self.railway.quadruple_open
        self.build.bridges_open = self.railway.bridges_open
        self.build.draw(*self._map_rect)
        self._draw_corner()
        self.build.trains.draw(
            self.railway,
            self.growth.station_trade.supplies,
            self._paper,
            self._engine_pictures.get,
        )
        self.build.stations.draw(self.railway, self.visit, self.open_station)
        if self.station_window_shown:
            self.station_window.draw(
                self.railway,
                self.visit,
                self.growth.station_trade.measure_demand,
                self.tools.start_moving,
                self._built_station_preview,
                self.tools.start_adding_platform,
                self.tools.start_adding_facility,
                self.buildings_changed,
                self.show_trains_at,
            )
        self.port_window.draw(self.growth, self.visit, self.open_shares)
        foot, self._cards_foot = self._cards_foot, self.corner[1]
        self.summaries.draw(*self._map_rect, self.look_at, self.railway.name_of, foot)
        self.search.draw(self.growth, self.visit, self._view_center, self._good_picked)
        self.growth_window.draw(self.growth, self.visit, self._growth_picked)
        self._draw_growth_legend()
        self._draw_goods_legend()
        self._draw_moods_legend()
        self._draw_towns_legend()
        self._draw_wires_legend()
        self.land.confirm(self.game.lots, self.game.finances)
        self.tools.draw_asking()

    def _owned_tops(self) -> list[tuple[float, float, float]]:
        """Where the gold dollar hangs over each building the player controls
        (scenery.owned_tops), worked out again only once the shares or the buildings change."""
        owners = self.growth.owners
        key = (owners.version, self.constructions.version)
        if self._tops_kept is None or self._tops_kept[0] != key:
            self._tops_kept = (key, owned_tops(self.constructions, owners, map_sheets()[0]))
        return self._tops_kept[1]

    @property
    def _spots(self) -> BuildingSpots:
        """Where every building stands (BuildingSpots), worked out the first time it is wanted,
        which a game loading does on a step of its own (prepare_steps)."""
        if self._spots_kept is None:
            self._spots_kept = BuildingSpots.of(self.constructions)
        return self._spots_kept

    def _view_center(self) -> Vec2:
        return self.camera.center_x, self.camera.center_y

    def visit(self, cell: Cell) -> None:
        """Takes the view to a cell, close enough to see what stands there."""
        self.camera.zoom_level = max(self.camera.zoom_level, VISIT_ZOOM)
        self.look_at(cell)

    def opens(self, cell: Cell) -> bool:
        """Whether a click on a cell opens what stands there."""
        return self.opens_only is None or cell in self.opens_only

    def show(self, cells: Sequence[Cell], aside: float = 0.0, fly: bool = False) -> None:
        """Takes the view to the middle of some cells, so many pixels left of the middle of the
        screen, at once or flying there if `fly`: as close as VISIT_ZOOM while they all fit in
        SHOWN_SHARE of the map's width, which windows on the right leave free, and never further
        out than SHOWN_ZOOM_MOST."""
        start = replace(self.camera)
        self._flight = None
        self._frame_cells(cells)
        self.camera.pan(aside, 0.0)
        if fly:
            self._flight = Flight(start, replace(self.camera))
            self._flight.steer(self.camera, 0.0)

    def _fly(self) -> None:
        """Moves the view on along its flight, which ends as soon as the player moves it."""
        if self._flight is None:
            return
        if self._flight.steer(self.camera, imgui.get_io().delta_time):
            hello_imgui.request_refresh()
        else:
            self._flight = None

    def _frame_cells(self, cells: Sequence[Cell]) -> None:
        points = [self.tile_map.grid.center(*cell) for cell in cells]
        xs, ys = [float(x) for x, _ in points], [float(y) for _, y in points]
        self.camera.center_x, self.camera.center_y = (
            (min(xs) + max(xs)) / 2,
            (min(ys) + max(ys)) / 2,
        )
        units = max(max(xs) - min(xs), max(ys) - min(ys), 1.0) / self.camera.cell_units
        (left, _), (right, _) = self._map_rect
        room = (right - left) * SHOWN_SHARE or float(ZOOM_CELL_WIDTHS[VISIT_ZOOM])
        fitting = [
            level
            for level in range(SHOWN_ZOOM_MOST, VISIT_ZOOM + 1)
            if units * ZOOM_CELL_WIDTHS[level] <= room
        ]
        self.camera.zoom_level = fitting[-1] if fitting else SHOWN_ZOOM_MOST

    def _clear_rect(self) -> tuple[Vec2, Vec2]:
        """The part of the map the tutorial's window leaves free."""
        top_left, (right, bottom) = self._map_rect
        return top_left, (right - self.covered_right, bottom)

    def in_sight(self, cell: Cell) -> bool:
        """Whether a cell's middle shows on the part of the map the tutorial's window leaves
        free."""
        (left, top), (right, bottom) = self._map_rect
        center = (left + right) / 2, (top + bottom) / 2
        x, y = self._marks_camera().to_screen(*self.tile_map.grid.center(*cell), center)
        (left, top), (right, bottom) = self._clear_rect()
        return bool(left <= x <= right and top <= y <= bottom)

    def visit_biggest_town(self) -> None:
        """Takes the view to the cell with the most people around it, and of those to the one with
        the most people on it."""
        near = self.growth.nearby()
        on = np.where(near == near.max(), self.growth.points(), -1)
        row, col = np.unravel_index(int(np.argmax(on)), on.shape)
        self.visit((int(row), int(col)))

    def toggle_search(self) -> None:
        if self.search.open:
            self.search.close()
        else:
            self.search.open = True
            self.search.refresh(self.growth)

    def toggle_minimap(self) -> None:
        self.minimap.shown = not self.minimap.shown

    def toggle_world(self) -> None:
        self.minimap.world_shown = not self.minimap.world_shown

    def _growth_picked(self) -> None:
        """Turns the growth lens on for the kind just picked in the growth window."""
        self.lens = Lens.GROWTH

    def shows_growth(self) -> bool:
        """Whether the growth or the goods lens is on, which right-clicks pick cells for."""
        return self.lens in (Lens.GROWTH, Lens.GOODS)

    def _good_picked(self) -> None:
        """Turns the goods lens on for the good just picked in the search window."""
        self.lens = Lens.GOODS

    def _goods_lens(self) -> Good | None:
        """The good the goods lens shows, if it is on with one picked."""
        return self.search.goods.good if self.lens == Lens.GOODS else None

    def _draw_goods_legend(self) -> None:
        """The goods lens's scales over the map, above the corner's buttons."""
        good = self._goods_lens()
        tints = self.search.goods.tints(self.growth)
        if good is None or tints is None:
            return
        self._begin_legend()
        draw_goods_legend(good, tints, self.search.goods.gaps)
        imgui.end()

    def _begin_legend(self) -> None:
        """Begins a lens's legend window over the map, above the corner's buttons."""
        _, (right, _) = self._map_rect
        imgui.set_next_window_pos(
            (right - CORNER_GAP, self.corner[1] - CORNER_GAP),
            imgui.Cond_.always.value,
            (1.0, 1.0),
        )
        imgui.push_style_color(imgui.Col_.window_bg, imgui.ImVec4(*WALNUT))
        imgui.begin("##lenslegend", flags=OVERLAY_FLAGS | imgui.WindowFlags_.no_move.value)
        imgui.pop_style_color()
        kit.draw_wood()
        self._cards_foot = imgui.get_window_pos().y

    def _draw_moods_legend(self) -> None:
        """What the satisfaction lens's colours mean, over the map above the corner's buttons."""
        if not self._showing_moods() or self.covered:
            return
        self._begin_legend()
        imgui.text(MOODS_TITLE)
        legend(MOODS_LEGEND[:-1])
        legend(MOODS_LEGEND[-1:])
        imgui.end()

    def _draw_towns_legend(self) -> None:
        """What the towns lens's colours mean, over the map above the corner's buttons."""
        if self.lens != Lens.TOWNS or self.covered:
            return
        self._begin_legend()
        imgui.text(TOWNS_TITLE)
        imgui.text_disabled(TOWNS_NOTE)
        imgui.end()

    def _draw_wires_legend(self) -> None:
        """What the wires lens's colours mean, over the map above the corner's buttons."""
        if self.lens != Lens.WIRES or self.covered:
            return
        self._begin_legend()
        imgui.text(WIRES_TITLE)
        kit.help_mark(WIRES_HELP)
        legend(WIRES_LEGEND)
        gaps = len(wires_of(self.constructions).gaps)
        if gaps:
            imgui.text_disabled(f"Wires stop in {gaps:,} place{'s' if gaps > 1 else ''}")
        imgui.end()

    def _growth_lens(self) -> Ladder | None:
        """The kind of building the growth lens shows, if it is on with one picked."""
        return self.growth_window.ladder if self.lens == Lens.GROWTH else None

    def _draw_growth_legend(self) -> None:
        """The growth lens's scale over the map, above the corner's buttons."""
        ladder = self._growth_lens()
        if ladder is None:
            return
        self._begin_legend()
        draw_legend(ladder, self.growth_window.odds.tints(self.growth, ladder))
        imgui.end()

    @property
    def window_open(self) -> bool:
        """Whether any of the windows close_windows closes is open."""
        windows = self.growth_window, self.build.trains, self.build.stations, self.search
        return (
            any(window.open for window in windows)
            or self.side_window_open()
            or self.summaries.open is not None
        )

    def close_windows(self) -> None:
        """Closes the windows over the map: trains, stations, a station's, a cell's details and
        its shares, a month's summary, the search and the growth window."""
        self.growth_window.open = False
        self.build.trains.open = self.build.trains.buy.open = False
        self.build.stations.open = False
        self.station_window.station = None
        self.glanced = None
        self.port_window.cell = None
        self.selected = None
        self.shares_of = None
        self._bought = ""
        self.summaries.open = None
        if self.search.open:
            self.search.close()

    def show_trains_at(self, station: Cell) -> None:
        """Opens the trains window on the list of the trains calling at a station, putting the
        tool away as opening it does, and closes the station window standing in front of it."""
        if not self.build.trains.open:
            self.build.toggle_trains()
        self.build.trains.show_calling_at(station)
        self.station_window.station = None

    @property
    def station_window_shown(self) -> bool:
        """Whether a station's window covers the map: not while the player picks on the map where
        the station, or what is added to it, goes, after which it is back, done or given up."""
        return self.station_window.station is not None and self.build.moving is None

    def station_of(self, cell: Cell) -> Cell | None:
        """The station a click on a cell means: the one standing there, or the one whose platform
        or facility does."""
        station = self.constructions.main_station(cell)
        annex = self.constructions.annex_at(cell)
        return annex.station if station is None and annex is not None else station

    def open_station(self, station: Cell) -> None:
        """Opens a station's details in place of any cell's."""
        self.station_window.station = station
        self.selected = self.glanced = None

    def glance_at(self, station: Cell) -> None:
        """Opens a station's summary in place of any other window beside the map, or closes it
        where it is open already."""
        self.glanced = None if self.glanced == station else station
        self.station_window.station = self.port_window.cell = self.selected = None

    def open_cell(self, cell: Cell) -> None:
        """Opens what a left click on a cell with no station shows: a port's window, or the
        cell's details."""
        if self.growth.ports.kind_at(cell) is not None and not self.shows_growth():
            self.port_window.cell = cell
            self.selected = None
        else:
            self.selected = cell
            self.port_window.cell = None
        self.station_window.station = self.glanced = None

    def open_shares(self, cell: Cell, kind: BuildingKind) -> None:
        """Opens a cell's details with the shares window of a kind of building there."""
        self.selected = cell
        self.shares_of = (cell, kind)
        self._bought = ""

    def look_at(self, cell: Cell) -> None:
        """Centres the view on a cell."""
        x, y = self.tile_map.grid.center(*cell)
        self.camera.center_x, self.camera.center_y = float(x), float(y)

    @property
    def map_rect(self) -> tuple[Vec2, Vec2]:
        """The map's top left and bottom right corners on the screen, as last drawn."""
        return self._map_rect

    def time_passed(self, months: float) -> None:
        """Moves the trains on by this much of a month."""
        self._time_passes = months > 0
        self.summaries.time_passed(months)
        self.game.time_passed(months)

    def trains_roll(self, months: float) -> None:
        """Moves the trains under way on while a month goes on (Game.trains_roll)."""
        self._time_passes = months > 0
        self.summaries.time_passed(months)
        self.game.trains_roll(months)

    def _draw_details(self) -> None:
        if self.selected is None:
            return
        imgui.set_next_window_pos(SIDE_WINDOW_POS, imgui.Cond_.first_use_ever.value)
        imgui.set_next_window_size_constraints((DETAILS_SIZE[0], 0), (DETAILS_SIZE[0], 1e6))
        cell = self.selected
        details = recently_described(self.growth, cell, self._satisfaction)
        flags = imgui.WindowFlags_.always_auto_resize.value
        expanded, still_open = kit.begin_window(
            f"{details_title(details)}###details",
            fa.ICON_FA_MAP_MARKER,
            flags,
            subtitle=f"{details.title}{DOT}{details.land}",
            buttons=[(fa.ICON_FA_CROSSHAIRS, "Look at it on the map", lambda: self.visit(cell))],
            foot=self.build.bar[0][1] or math.inf,
        )
        keep_in_front()
        if expanded:
            pressed = draw_hex_details(details)
            if pressed is not None:
                self.shares_of = (cell, pressed)
                self._bought = ""
            if (good := self._goods_lens()) is not None:
                draw_cell_good(self.growth, good, cell)
            draw_cell_odds(self.growth, self.growth_window.odds, cell, self._growth_lens())
        beside = kit.window_rect()
        kit.end_window()
        if not still_open:
            self.selected = None
            self.shares_of = None
            self._bought = ""
            return
        if expanded:
            self._draw_shares(details, beside)

    def _draw_glance(self) -> None:
        """The summary of the station left clicked, the same as its card shows once the mouse
        rests on it (draw_station_card), in a window of its own with a button opening all of
        the station; gone with the station."""
        station = self.glanced
        if station is None or self.covered or self.build.trains.open or self.build.stations.open:
            return
        if self.constructions.main_station(station) != station:
            self.glanced = None
            return
        imgui.set_next_window_pos(SIDE_WINDOW_POS, imgui.Cond_.first_use_ever.value)
        imgui.set_next_window_size_constraints((CARD_WIDTH, 0), (CARD_WIDTH, 1e6))
        expanded, still_open = kit.begin_window(
            f"{self.railway.name_of(station)}###glance",
            fa.ICON_FA_BUILDING,
            imgui.WindowFlags_.always_auto_resize.value,
            buttons=[(fa.ICON_FA_CROSSHAIRS, "Look at it on the map", lambda: self.visit(station))],
        )
        keep_in_front()
        opened = False
        if expanded:
            draw_station_summary(self.railway, station)
            imgui.spacing()
            opened = kit.button("Open the station", (-1, 0), main=True)
            tip("Its level, storage, facilities and trains; a right click on it opens this too")
        kit.end_window()
        if opened:
            self.open_station(station)
        elif not still_open:
            self.glanced = None

    def _draw_shares(self, details: HexDetails, beside: tuple[imgui.ImVec2, imgui.ImVec2]) -> None:
        """The shares of the kind of building in the selected cell whose Shares button was
        pressed, in a drawer sliding out of the details' side."""
        cell = self.selected
        if self.shares_of is None or self.shares_of[0] != cell:
            self.shares_of = None
            return
        row = next((r for r in details.buildings if r.kind == self.shares_of[1]), None)
        if cell is None or row is None or row.kind is None:
            self.shares_of = None
            return
        count = f"{row.owned:,} of {row.total:,}"
        shown, still_open = kit.begin_drawer("Shares", "shares", count, beside, SHARES_SIZE[0])
        keep_in_front()
        try:
            if shown:
                kind = row.kind

                def reserve(on: bool) -> None:
                    self._bought = self.growth.owners.reserve(cell, kind, on) or ""

                pressed = draw_shares(row, f"{cell[0]}, {cell[1]}", reserve)
                if pressed is not None:
                    owners = self.growth.owners
                    kind = row.kind
                    buying, lot = pressed
                    trade = owners.buy if buying else owners.sell
                    said = trade(cell, kind, lot)
                    held = int(owners.shares(kind)[cell])
                    self._bought = said or f"You own {held:,} shares of the {many(kind.value)} here"
                if self._bought:
                    imgui.text_disabled(self._bought)
        finally:
            kit.end_drawer()
        if not still_open:
            self.shares_of = None
            self._bought = ""

    def month_passed(self, rng: np.random.Generator, date: str = "") -> None:
        """Lets a month of the game pass and shows what changed."""
        finish(self.month_steps(rng, date))
        self.show_month()

    def month_steps(self, rng: np.random.Generator, date: str = "") -> Steps[None]:
        """Lets a month of the game pass in a few steps, which the app spreads over frames so no
        frame stalls on the whole month; nothing may change the game between them. What it
        changed is left for show_month, which the trains needn't wait for."""
        if self._showing is not None:
            yield from self._showing
            self._shown()
        month = yield from self.game.month_steps(rng, date)
        if month.summary is not None:
            self.summaries.add(month.summary, month.built)
        for headline in month.headlines:
            self.summaries.add(headline)
        self._satisfaction = self.growth.satisfaction()
        self._showing = self._month_shown(month.changed)
        self.constructions.before_change = self.show_month

    @property
    def showing_month(self) -> bool:
        """Whether some of what the last month changed is still to be shown."""
        return self._showing is not None

    def show_month(self, seconds: float = math.inf) -> None:
        """Shows more of what the last month changed, for about this long. Trains may run and
        time pass before it is all shown; anything built or pulled down has it all shown first."""
        until = time.perf_counter() + seconds
        while self._showing is not None:
            try:
                next(self._showing)
            except StopIteration:
                self._shown()
            if time.perf_counter() >= until:
                return

    def _shown(self) -> None:
        self._showing = None
        self.constructions.before_change = None

    def _month_shown(self, changed: set[Cell]) -> Steps[None]:
        """Shows what a month changed, in steps."""
        if self.growth.forests_changed:
            self._ground_version += 1
            self._colors_version += 1
            # The ground pictures the last frame showed are painted again in the new colours in
            # steps of their own, the old ones showing until then, rather than all on one frame.
            # The others are dropped, to be painted when they next show.
            for with_lines in set(self._textures) - self._textures_shown:
                del self._textures[with_lines]
            for with_lines in list(self._textures):
                yield
                self._textures.pop(with_lines, None)
                self._ground_texture(with_lines)
        streets = Streets.of(self.growth.year)
        resurfaced = self._pixels is not None and self._pixels.world.ground.streets != streets
        if self._pixels is not None:
            self._pixels.world.ground.streets = streets
        self._hear_growth(changed)
        if not changed and not resurfaced:
            return
        yield
        self._spots_kept = BuildingSpots.of(self.constructions)
        yield
        if self.search.open:
            self.search.refresh(self.growth)
        if self._pixels is not None:
            yield
            chunks = yield from self._pixels.world.buildings_changed_steps(changed)
            # Copies of the world painting elsewhere hear of the change on a frame of its own;
            # asking for the changed chunks on this one would add that to it.
            yield
            self._pixels.catch_up()
            self._pixels.refresh(chunks)
            self._colors_version += 1

    def _hear_growth(self, changed: set[Cell]) -> None:
        """A soft tock for a building that came up or merged on screen this month."""
        if not SOUND.on:
            return
        grid, constructions = self.tile_map.grid, self.constructions
        for cell in changed:
            at = grid.center(*cell)
            if constructions.buildings_at(cell) and SOUND.heard_at((float(at[0]), float(at[1]))):
                play("grow", at=(float(at[0]), float(at[1])))
                return

    def _railway_small(self) -> Network:
        """The railway as the minimap shows it."""
        constructions = self.constructions

        def network() -> Network:
            pieces, _ = track_pieces(constructions)
            centres = (constructions.tile_map.grid.center(*c) for c in constructions.stations())
            return Network([Way(pieces, PLAIN)], [(float(x), float(y)) for x, y in centres])

        return self._network.get((constructions, constructions.railway_version), network)

    def _ground_layout(self) -> GroundLayout:
        if self._layout is None:
            self._layout = GroundLayout.of(self.tile_map.grid)
        return self._layout

    def _ground_pictures(self) -> GroundPictures:
        if self._pictures is None:
            self._pictures = GroundPictures(
                self._ground_layout(), self.tile_map.relief, self.tile_map.grid
            )
        return self._pictures

    def _ground_texture(self, with_lines: bool) -> hello_imgui.TextureGpu:
        """The smooth ground picture used when zoomed out, with or without grid lines."""
        if with_lines not in self._textures:
            light = self.camera.map_direction(*LIGHT_ON_SCREEN)
            rgba = self._ground_pictures().picture(self._ground_colors(), light, with_lines)
            self._textures[with_lines] = hello_imgui.create_texture_gpu_from_rgba_data(rgba)
        self._textures_shown.add(with_lines)
        return self._textures[with_lines]

    def _ground_colors(self) -> Pixels:
        """Every cell's colour on the ground picture."""
        return cell_colors(self.tile_map)

    def _draw_map(self) -> None:
        origin = imgui.get_cursor_screen_pos()
        size = imgui.get_content_region_avail()
        if size.x <= 0 or size.y <= 0:
            return
        imgui.invisible_button("map", size)
        center = (origin.x + size.x / 2, origin.y + size.y / 2)
        top_left = (origin.x, origin.y)
        bottom_right = (origin.x + size.x, origin.y + size.y)
        self._map_rect = (top_left, bottom_right)
        map_size = self.tile_map.grid.size()
        shown, world_shown = self.minimap.shown, self.minimap.world_shown
        minimap = (
            MinimapLayout.of(
                map_size,
                bottom_right,
                shown,
                world_shown,
                self.minimap.zoom,
                self.minimap.focus,
                self.build.bar,
            )
            if shown or world_shown
            else None
        )
        self._corner_map = None if minimap is None else minimap.overview or minimap.world
        self.input.handle_mouse(center, minimap)
        self._listen(center, top_left, bottom_right)

        draw_list = imgui.get_window_draw_list()
        draw_list.push_clip_rect(top_left, bottom_right, True)
        draw_list.add_rect_filled(top_left, bottom_right, rgba_u32(BACKGROUND_COLOR))
        if self.camera.pixel_scale:
            ground = self._shaded_ground()
            shaded = ground.draw(
                draw_list, self.camera, center, top_left, bottom_right, self._colors_version
            )
            if not shaded:
                self._draw_ground(draw_list, center, self._ground_texture(False))
            layer = self.pixel_layer()
            layer.over_ground = shaded
            layer.stand = ground.stand.stand if shaded and ground.stand is not None else None
            layer.unpack = None if ground.stand is None else ground.stand.unpack
            ready = layer.draw(
                draw_list, self.camera, center, (top_left, bottom_right), ground_below=shaded
            )
            if not ready:
                # Keeps frames coming while chunks are drawn, so they show without input.
                hello_imgui.request_refresh()
            elif imgui.get_frame_count() % PICTURES_EVERY == 0:
                self._picture_engines()
        else:
            self._draw_smooth_map(draw_list, center, top_left, bottom_right)
        if marked := self.summaries.glowing():
            self._draw_new(draw_list, center, (top_left, bottom_right), marked)
        lots = self.game.lots
        if lots is not None:
            world = self.minimap.world_texture()
            cash = self.game.finances.cash
            board = self._board_for_sale(center, top_left, bottom_right, lots)
            self.land.draw(draw_list, self.camera, center, self.tile_map, lots, world, cash, board)
        if self.camera.pixel_scale:
            signals = self._signal_layer()
            signals.draw(draw_list, self.railway, self.camera, center, near=False)
            pixels = self.pixel_layer()
            if self.railway.trains:
                ground = self._shaded_ground()
                over = pixels.draw_near_sides, pixels.draw_again, ground.draw_again
                self._train_layer().draw(draw_list, self.railway, self.camera, center, *over)
            else:
                pixels.draw_near_sides(draw_list)
            signals.draw(draw_list, self.railway, self.camera, center, near=True)
        else:
            draw_track(draw_list, self.constructions, self.camera, center)
            if self.railway.trains:
                self._train_layer().draw(draw_list, self.railway, self.camera, center)
        marks = self._marks_camera()
        tints = (
            self._mood_tints()
            if self._showing_moods()
            else self._town_tints()
            if self.lens == Lens.TOWNS
            else self._goods_tints()
            if self.lens == Lens.GOODS
            else self._growth_tints()
        )
        starving = self._starving_cells() if self._showing_moods() else None
        shaded = tints is not None and self._draw_shaded_tints(
            draw_list, center, top_left, bottom_right, *tints, starving
        )
        if tints is not None and not shaded:
            draw_moods(
                draw_list, marks, self.tile_map.grid, center, (top_left, bottom_right), *tints
            )
        if self.lens == Lens.WIRES and not self._showing_moods():
            art = self.pixel_layer().world.track if self.camera.pixel_scale else None
            draw_wires(
                draw_list,
                self.constructions,
                self.camera,
                art,
                center,
                (top_left, bottom_right),
            )
        if starving is not None and not shaded:
            draw_starving(
                draw_list, marks, self.tile_map.grid, center, (top_left, bottom_right), starving
            )
        if self.build.track_from is not None:
            draw_outline(
                draw_list,
                marks,
                self.tile_map.grid,
                center,
                self.build.track_from,
                SELECTED_COLOR,
            )
        if self.hovered is not None:
            draw_outline(draw_list, marks, self.tile_map.grid, center, self.hovered)
            hovered_station = self.constructions.main_station(self.hovered)
            if self.build.tool == Tool.STATION or hovered_station is not None:
                stations = self.railway.stations() if self.build.tool == Tool.STATION else []
                station = self.hovered if hovered_station is None else hovered_station
                self._draw_reach(
                    draw_list, marks, center, top_left, bottom_right, station, stations
                )
        opened = self.station_window.station or self.glanced
        if (
            opened is not None
            and (
                self.hovered is None
                or self.hovered == opened
                or not any(
                    isinstance(built, Station) for built in self.constructions.at(self.hovered)
                )
            )
            and self.build.tool != Tool.STATION
        ):
            self._draw_reach(draw_list, marks, center, top_left, bottom_right, opened, [])
        if self.build.preview is not None:
            if self.camera.pixel_scale:
                self._track_preview().draw(draw_list, self.build.preview, self.camera, center)
            else:
                draw_track(
                    draw_list, self.constructions, self.camera, center, self.build.preview.pieces
                )
            if self.hovered is not None and self.build.placing_track:
                draw_outline(draw_list, marks, self.tile_map.grid, center, self.hovered)
        if self.selected is not None:
            consumers = self._consumers_of(self.selected)
            if consumers:
                reach = hand_out_reach(self.constructions, self.selected, self.growth.year)
                washed = self._wash_consumers(draw_list, center, top_left, bottom_right, consumers)
                filled = () if washed else consumers
                draw_hand_out(
                    draw_list, marks, self.tile_map.grid, center, self.selected, filled, reach
                )
            draw_outline(
                draw_list, marks, self.tile_map.grid, center, self.selected, SELECTED_COLOR
            )
        self._draw_supply_lines(draw_list, center, top_left, bottom_right)
        for cell in self.summaries.outlined():
            draw_outline(draw_list, marks, self.tile_map.grid, center, cell, BRASS)
        for cell in self.spotlit:
            draw_outline(
                draw_list, marks, self.tile_map.grid, center, cell, pulsing_brass(), SPOT_WIDTH
            )
        if self.spotlit:
            hello_imgui.request_refresh()
        draw_found(
            draw_list, marks, self.tile_map.grid, self.search, center, top_left, bottom_right
        )
        draw_owned_markers(draw_list, marks, self._owned_tops(), center, (top_left, bottom_right))
        draw_station_names(draw_list, marks, self.tile_map.grid, self.railway, center)
        draw_pointed_at(
            draw_list, marks, self.tile_map.grid, center, self.spotlit, self._clear_rect()
        )
        draw_compass(draw_list, self.camera, (bottom_right[0] - 36, top_left[1] + 36))
        self._draw_status(draw_list, top_left, bottom_right)
        if minimap is not None:
            corners = view_corners(self.camera, center, top_left, bottom_right)
            network = self._railway_small()
            self.minimap.draw(draw_list, minimap, self._small_paper, network, corners)
            draw_found_on_overview(draw_list, self.tile_map.grid, self.search, minimap)
        draw_list.pop_clip_rect()

    def _listen(self, center: Vec2, top_left: Vec2, bottom_right: Vec2) -> None:
        """Has sounds with a place heard from the part of the map on screen, quieter the further
        out it is zoomed, and the trains heard setting off and paid."""
        if not SOUND.on:
            return
        camera = self._marks_camera()
        zoom = self.camera.zoom_level
        loudness = max(QUIETEST_ZOOMED_OUT, (zoom + 1) / len(ZOOM_CELL_WIDTHS))

        def to_screen(x: float, y: float) -> tuple[float, float]:
            sx, sy = camera.to_screen(x, y, center)
            return float(sx), float(sy)

        SOUND.hear_from(heard_on_screen(to_screen, top_left, bottom_right, loudness))
        self._hear_trains()

    def _hear_trains(self) -> None:
        """A whistle for a train setting off, and coins for one paid where it stopped."""
        heard: dict[str, TrainHeard] = {}
        for train in self.railway.trains:
            now = TrainHeard(bool(train.path), train.arrivals, sum(c.load for c in train.cars))
            before = self._heard_trains.get(train.name)
            heard[train.name] = now
            if before is None:
                continue
            arrived = now.arrivals != before.arrivals
            if arrived and now.load < before.load and train.came_by[0]:
                play("clink", at=train.came_by[0][-1])
            if now.moving and (arrived or not before.moving) and not train.shed:
                play("whistle", at=train.path[0])
        self._heard_trains = heard

    def _draw_smooth_map(
        self, draw_list: imgui.ImDrawList, center: Vec2, top_left: Vec2, bottom_right: Vec2
    ) -> None:
        cell_width = self.camera.cell_width
        drawn_lines = cell_width >= self._look.drawn_lines_from
        baked_from = self._look.baked_lines_from
        baked_lines = not drawn_lines and baked_from is not None and cell_width >= baked_from
        if not self._draw_board(draw_list, center, top_left, bottom_right):
            self._draw_ground(draw_list, center, self._ground_texture(baked_lines))
        if drawn_lines:
            visible = visible_area(self.camera, center, top_left, bottom_right)
            draw_grid_lines(draw_list, self.camera, self.tile_map.grid, center, visible)
        if not self._draw_shaded_dots(draw_list, center, top_left, bottom_right):
            clip = (top_left, bottom_right)
            draw_building_dots(draw_list, self.camera, center, clip, self._spots)

    def _draw_new(
        self,
        draw_list: imgui.ImDrawList,
        center: Vec2,
        clip: tuple[Vec2, Vec2],
        marked: Marked,
    ) -> None:
        """Lights up the buildings the year behind put up near the stations."""
        if not self.camera.pixel_scale:
            self._board_marks.draw(draw_list, self.constructions, self.camera, marked, center, clip)
            return
        layer = self.pixel_layer()
        if self._new_marks is None:
            self._new_marks = NewMarks(layer.world)
        origin, scale, density = layer.drawn_from(self.camera, center, clip)
        if not self._new_marks.draw(draw_list, marked, origin, scale, density, clip):
            hello_imgui.request_refresh()

    def _draw_board(
        self, draw_list: imgui.ImDrawList, center: Vec2, top_left: Vec2, bottom_right: Vec2
    ) -> bool:
        """Draws the ground as a board of cells with the graphics card, if it can here, into a
        texture laid on whole device pixels; returns whether it did."""
        shader = self._far_shader()
        if shader is None:
            return False
        if shader.cells_version != self._ground_version:
            kinds = cell_kinds(self.tile_map)
            shader.set_cells(self._ground_colors(), kinds, self._ground_version)
        box = _whole_pixels(top_left, bottom_right)
        draw_list.add_image(self._board_texture(shader, center, box), box[:2], box[2:])
        return True

    def _board_texture(
        self, shader: FarShader, center: Vec2, box: Box, origin: Vec2 = (0.0, 0.0)
    ) -> imgui.ImTextureRef:
        """The picture of a board of cells over a box of the screen, the corner of the board's
        plane lying at `origin` on the map."""
        size, density, to_screen = self._laid_over(box, center, origin)
        light = self.camera.map_direction(*LIGHT_ON_SCREEN)
        return imgui.ImTextureRef(shader.draw(size, to_screen, density, light))

    def _laid_over(
        self, box: Box, center: Vec2, origin: Vec2 = (0.0, 0.0)
    ) -> tuple[tuple[int, int], float, tuple[float, float, float, float, float, float]]:
        """How a texture over a box of the screen shows the map: its size in device pixels, how
        many of them there are to a point, and where a point as far from `origin` on the map lies
        in the box, as the shaders take it (FarShader.draw)."""
        density = imgui.get_io().display_framebuffer_scale.x
        size = round((box[2] - box[0]) * density), round((box[3] - box[1]) * density)
        x, y = origin
        e, f = self.camera.to_screen(x, y, center)
        a, c = self.camera.to_screen(x + 1.0, y, center)
        b, d = self.camera.to_screen(x, y + 1.0, center)
        return size, density, (a - e, b - e, c - f, d - f, e - box[0], f - box[1])

    def _board_for_sale(
        self, center: Vec2, top_left: Vec2, bottom_right: Vec2, lots: Lots
    ) -> Board | None:
        """The land for sale as a board of cells like the zoomed-out map's own, where the place
        it lies on is known and the graphics card can draw it."""
        place, shader = self.land.place, self._far_shader()
        if place is None or shader is None:
            return None
        box = _whole_pixels(top_left, bottom_right)

        def drawn() -> imgui.ImTextureRef:
            if self._land_board is None or self._land_board[0] is not place:
                board = shader.another(place.relief)
                board.set_cells(place.pixels, place.kinds, 0)
                self._land_board = place, board
            return self._board_texture(self._land_board[1], center, box, place.origin(lots))

        return Board(box, drawn)

    def _draw_shaded_dots(
        self, draw_list: imgui.ImDrawList, center: Vec2, top_left: Vec2, bottom_right: Vec2
    ) -> bool:
        """Draws the building dots with the graphics card, if it can here, into a texture laid
        on whole device pixels; returns whether it did."""
        shader = self._dot_shader()
        if shader is None:
            return False
        spots = self._spots
        if shader.dots_version is not spots:
            radii, colours = icon_looks(list(spots.kinds))
            shader.set_dots(dot_vertices(spots.x, spots.y, radii, colours), spots)
        box = _whole_pixels(top_left, bottom_right)
        size, density, to_screen = self._laid_over(box, center)
        unit = self.camera.cell_width / self.camera.cell_units
        texture = shader.draw(size, density, to_screen, unit)
        draw_list.add_image(imgui.ImTextureRef(texture), box[:2], box[2:])
        return True

    def _consumers_of(self, cell: Cell) -> tuple[Cell, ...]:
        """consumers_in_reach of the cell, found again only once its buildings, the year or the
        boards changed: the hex details are drawn every frame."""
        key = (cell, self.constructions.version, self.growth.year, boards_changed())
        return self._consumers.get(
            key, lambda: consumers_in_reach(self.constructions, cell, self.growth.year)
        )

    def _draw_supply_lines(
        self, draw_list: imgui.ImDrawList, center: Vec2, top_left: Vec2, bottom_right: Vec2
    ) -> None:
        """Draws the lines between the building whose window is open and the places it traded with
        last month (supply_lines), with the graphics card if it can here, and what went along
        each."""
        cell = self.port_window.cell if self.selected is None else self.selected
        if cell is None:
            return
        camera = self.camera
        close = camera.pixel_scale > 0
        key = (cell, close, self.growth.last_trade, self.constructions.version)
        lines = self._supply_lines.get(
            key, lambda: supply_lines(self.growth, cell, self._line_ends)
        )
        if not lines:
            return
        unit = camera.cell_width / camera.cell_units
        shader = self._line_shader()
        if shader is None:
            draw_supply_lines(draw_list, camera, center, lines, LINES_OPACITY)
        else:
            if shader.version is not lines:
                shader.set_lines(lines, lines)
            if self._time_passes:
                self._time_passes = False
                self._glinted += imgui.get_io().delta_time
                hello_imgui.request_refresh()
            box = _whole_pixels(top_left, bottom_right)
            size, density, to_screen = self._laid_over(box, center)
            wide = line_width(camera.cell_width)
            texture = shader.draw(size, density, to_screen, unit, wide)
            tint = rgba_u32((1.0, 1.0, 1.0, LINES_OPACITY))
            draw_list.add_image(
                imgui.ImTextureRef(texture), box[:2], box[2:], (0.0, 0.0), (1.0, 1.0), tint
            )
            runs = self._line_runs.get(key, lambda: Runs.of(lines))
            clip = (top_left, bottom_right)
            draw_glints(draw_list, camera, center, clip, runs, self._glinted)
        draw_supply_goods(draw_list, camera, center, (top_left, bottom_right), lines)

    def _line_ends(self, cell: Cell) -> list[tuple[BuildingKind | None, End]]:
        """Where a supply line may end in a cell (railroads.ui.supply_lines.Ends): close up on the
        buildings' roofs, and on the zoomed-out board where their badges lie."""
        x, y = (float(at) for at in self.tile_map.grid.center(*cell))
        if not self.camera.pixel_scale:
            spots = zip(*cell_spots(self.constructions, cell)[:3], strict=True)
            return [(kind, (bx, by, 0.0)) for bx, by, kind in spots] or [(None, (x, y, 0.0))]
        pixels = PIXEL_CELL_WIDTH / self.camera.cell_units * RISE
        ground = self.pixel_layer().world.elevation.lift_at(x, y)
        sheet = map_sheets()[0]
        return [
            (kind, (bx, by, (ground + LINES_END * sheet.over_anchor(picture)) / pixels))
            for kind, bx, by, picture in buildings_drawn(self.constructions, cell, sheet)
        ] or [(None, (x, y, ground / pixels))]

    def _draw_corner(self) -> None:
        """The buttons over the bottom right corner of the map, above the small map there: over
        those of the lenses, one of which at most is on, those working the map itself."""
        minimap = self.minimap
        working = (
            CornerButton(
                fa.ICON_FA_SEARCH,
                "Find",
                "Find buildings (F)",
                self.toggle_search,
                self.search.open,
                "search",
            ),
            CornerButton(
                fa.ICON_FA_MINUS,
                "Zoom out",
                "Zoom out, or turn the wheel over the map",
                partial(self.camera.zoom, -1, (0.0, 0.0), (0.0, 0.0)),
            ),
            CornerButton(
                fa.ICON_FA_PLUS,
                "Zoom in",
                "Zoom in, or turn the wheel over the map",
                partial(self.camera.zoom, 1, (0.0, 0.0), (0.0, 0.0)),
            ),
            CornerButton(
                fa.ICON_FA_MAP, "Map", "Map overview (M)", self.toggle_minimap, minimap.shown
            ),
            CornerButton(
                fa.ICON_FA_GLOBE, "World", "World map (W)", self.toggle_world, minimap.world_shown
            ),
        )
        lenses = tuple(
            CornerButton(
                icon,
                name,
                f"{name}: {what}",
                partial(self._pick_lens, lens),
                self.lens == lens,
                f"lens:{lens.value}",
            )
            for lens, icon, name, what in LENSES
        )
        _, (right, bottom) = self._map_rect
        foot, width = (right - CORNER_GAP, bottom - CORNER_GAP), None
        if (under := self._corner_map) is not None:
            foot = (under.right + FRAME_PAD, under.top - FRAME_PAD - CORNER_GAP)
            width = under.width + 2 * FRAME_PAD
        self.corner = draw_corner((working, lenses), foot, width, self.build.bar)

    def _pick_lens(self, lens: Lens) -> None:
        """Turns a lens on, or off if it is on, with the window it takes its choice from: the
        growth lens's opens and closes with it."""
        self.lens = None if self.lens == lens else lens
        if lens == Lens.GROWTH:
            self.growth_window.open = self.lens == Lens.GROWTH
        if self.lens == Lens.GOODS and self.search.goods.good is None:
            if not self.search.open:
                self.toggle_search()
            self.search.goods_to_front = True

    def _showing_moods(self) -> bool:
        """Whether the satisfaction lens is on, or Shift is held for it, not while typing."""
        io = imgui.get_io()
        return self.lens == Lens.SATISFACTION or (io.key_shift and not io.want_text_input)

    def _goods_tints(self) -> tuple[npt.NDArray[np.intp], list[int]] | None:
        """The goods lens's cells and tints, if it is on with a good picked."""
        if self._goods_lens() is None:
            return None
        tints = self.search.goods.tints(self.growth)
        return None if tints is None else (tints.cells, tints.colors)

    def _growth_tints(self) -> tuple[npt.NDArray[np.intp], list[int]] | None:
        """The growth lens's cells and tints, if it is on with a kind picked."""
        ladder = self._growth_lens()
        if ladder is None:
            return None
        tints = self.growth_window.odds.tints(self.growth, ladder)
        return tints.cells, tints.colors

    def _town_tints(self) -> tuple[npt.NDArray[np.intp], list[int]]:
        """town_cells, worked out again only once the buildings changed."""
        return self._towns.get(self.constructions.version, lambda: town_cells(self.growth.towns))

    def _mood_tints(self) -> tuple[npt.NDArray[np.intp], list[int]]:
        """cell_moods's cells and their tints, worked out again only once the month's trade
        or the buildings changed."""
        return self._cell_moods()[:2]

    def _starving_cells(self) -> npt.NDArray[np.intp]:
        """The cells cell_moods finds a kind of building getting nothing in."""
        return self._cell_moods()[2]

    def _cell_moods(self) -> tuple[npt.NDArray[np.intp], list[int], npt.NDArray[np.intp]]:
        def moods() -> tuple[npt.NDArray[np.intp], list[int], npt.NDArray[np.intp]]:
            cells, shares, starving = cell_moods(self.growth.last_trade, self.growth.assumed_shares)
            return cells, [rgba_u32(mood_tint(share)) for share in shares.tolist()], cells[starving]

        return self._moods.get((self.growth.last_trade, self.constructions.version), moods)

    def _marks_camera(self) -> IsoCamera | OnGround:
        """The camera marks on the map are drawn with: lifted onto raised ground in pixel art."""
        if not self.camera.pixel_scale:
            return self.camera
        return OnGround(self.camera, self.pixel_layer().world.elevation)

    def ground_under(self, screen_x: float, screen_y: float, center: Vec2) -> tuple[float, float]:
        """The map point showing at a spot on screen, on raised ground where it rises, or under
        the foot of what shows there through the mist of a mountain in front of it."""
        x, y = self.camera.to_plane(screen_x, screen_y, center)
        if not self.camera.pixel_scale:
            return x, y
        world = self.pixel_layer().world
        px, py = world.projection.to_pixels(x, y)
        pixel = (float(px), float(py))
        if self._under is None or self._under[0] != pixel:
            self._under = (pixel, world.through_mist(*pixel) or world.elevation.ground_at(*pixel))
        return self._under[1]

    def station_shown_at(self, screen_x: float, screen_y: float, center: Vec2) -> Cell | None:
        """The cell of the station whose name tag or picture shows at a spot on screen, though its
        roof and its tag hang over the cells behind it."""
        marks = self._marks_camera()
        spot = screen_x, screen_y
        named = station_named_at(marks, self.tile_map.grid, self.railway, center, spot)
        if named is not None or not self.camera.pixel_scale:
            return named
        world = self.pixel_layer().world
        px, py = world.projection.to_pixels(*self.camera.to_plane(screen_x, screen_y, center))
        return world.station_at(float(px), float(py))

    def _draw_status(self, draw_list: imgui.ImDrawList, top_left: Vec2, bottom_right: Vec2) -> None:
        """What is under the mouse, in a strip along the top of the map as far as the board
        hanging over it, or under the board where there is too little room beside it, and the
        card of the hovered cell's buildings below it; nothing while a window covers the map."""
        if self.covered or self.build.trains.open:
            return
        over_minimap = self.input.over_minimap
        text = status_text(
            self.camera,
            self.tile_map,
            self.constructions,
            self._satisfaction,
            self.hovered,
            over_minimap,
        )
        end = self.board_left - STRIP_GAP
        if end - top_left[0] < LEAST_STRIP:
            top_left, end = (top_left[0], window_top()), math.inf
        below = draw_status(draw_list, top_left, bottom_right, text, end)
        if self.hovered is None or over_minimap:
            return
        placing = self.build.tool in (Tool.STATION, Tool.MOVE_STATION)
        if placing and self.constructions.main_station(self.hovered) is None:
            preview, counted = self._station_preview(self.hovered)
            if open_to := kit.windows_right(*SIDE_WINDOWS):
                below = open_to + CORNER_GAP, SIDE_WINDOW_POS[1]
            draw_station_preview(preview, below, counted)
            return
        if self.side_window_open():
            return
        station = self.rested_station(imgui.get_time())
        if station is not None:
            draw_station_card(self.railway, station, below)
        else:
            draw_hovered_buildings(self.growth, self.hovered, below, self._satisfaction)

    def side_window_open(self) -> bool:
        """Whether a window stands where the hovered cell's card would go: a station's or its
        summary, a port's or a cell's details."""
        return (
            self.station_window.station is not None
            or self.glanced is not None
            or self.port_window.cell is not None
            or self.selected is not None
        )

    def rested_station(self, now: float) -> Cell | None:
        """The station under the mouse once it has rested there STATION_CARD_DELAY seconds."""
        station = None if self.hovered is None else self.constructions.main_station(self.hovered)
        if station is None:
            self._resting = None
            return None
        if self._resting is None or self._resting[0] != station:
            self._resting = (station, now)
        return station if now - self._resting[1] >= STATION_CARD_DELAY else None

    def _built_station_preview(self, station: Cell) -> StationPreview:
        """What a station standing reaches, with its own reach and platforms, worked out again
        once the buildings, its reach or its platforms change or a month on."""
        delivery, collection = self.railway.reach(station)
        platforms = tuple(self.constructions.platforms(station))
        key = (self.constructions.version, delivery, collection, platforms, self.growth.last_trade)
        return self._built_previewed.get(
            station,
            key,
            lambda: self.growth.station_trade.preview(station, delivery, collection, platforms),
        )

    def _station_preview(self, cell: Cell) -> tuple[StationPreview, bool]:
        """What a station built in a cell would have in its first month, and whether that is
        counted yet: worked out a little a frame once the mouse has rested there for FIRST_MONTH_REST_S,
        what last month left over round it standing in until then. Again only for another cell,
        once the buildings change or a month on."""
        key = (cell, self.constructions.version, self.growth.last_trade)
        trade = self.growth.station_trade
        month = self._first_month.get(
            key, lambda: _FirstMonth(trade.preview_steps(cell), time.perf_counter())
        )
        if month.preview is None:
            hello_imgui.request_refresh()
            if time.perf_counter() - month.since >= FIRST_MONTH_REST_S:
                month.work_on(FIRST_MONTH_STEP_S)
        if month.preview is not None:
            return month.preview, True
        rough = self._station_previewed.get(key, lambda: trade.preview(cell, rough=True))
        return rough, False

    def _signal_layer(self) -> SignalLayer:
        if self._signals is None:
            self._signals = SignalLayer(self.pixel_layer().world)
        return self._signals

    def _train_layer(self) -> TrainLayer:
        if self._trains is None:
            self._trains = TrainLayer(self.pixel_layer().world, self.railway.trains)
        return self._trains

    def _picture_engines(self) -> None:
        """Has the engines the player runs or is shown first pictured before a window shows them."""
        railway = self.railway
        engines = dict.fromkeys(
            [train.engine for train in railway.trains] + railway.newest_engines()
        )
        self._engine_pictures.draw_ahead(engines)

    def _track_preview(self) -> TrackPreview:
        if self._preview is None:
            self._preview = TrackPreview(self.pixel_layer().world)
        return self._preview

    def prepare(self, size: Vec2, density: int, chunks: bool = True) -> None:
        """Builds what the map needs before its first frame, in a window of `size` screen pixels
        with `density` device pixels to each, so that work can run while a game loads: the hills
        and mountains of the zoomed-out board, the pixel world, the trains' sprites and, with
        `chunks`, the chunks the first frame shows. Nothing here touches the graphics card."""
        finish(self.prepare_steps(size, density, chunks))

    def prepare_steps(self, size: Vec2, density: int, chunks: bool = True) -> Steps[None]:
        """prepare a part at a time, for a page to go on drawing frames between them."""
        if self._spots_kept is None:
            self._spots_kept = BuildingSpots.of(self.constructions)
        yield
        self._far_relief = far_relief(self.tile_map)
        yield
        if self._pixels is None:
            yield from self._pixel_layer_steps()
        layer = self.pixel_layer()
        if self.railway.trains:
            yield
            self._train_layer()
        if chunks and self.camera.pixel_scale:
            yield
            center = (size[0] / 2, size[1] / 2)
            standing = hello_imgui.is_using_hello_imgui()
            layer.prepare(self.camera, center, ((0.0, 0.0), size), density, standing)

    def pixel_layer(self) -> PixelLayer:
        if self._pixels is None:
            finish(self._pixel_layer_steps())
        assert self._pixels is not None
        return self._pixels

    def _pixel_layer_steps(self) -> Steps[None]:
        sheet, fine, finest = map_sheets()
        world = yield from PixelWorld.built(
            self.tile_map,
            self.constructions,
            sheet,
            self._look.angle_deg,
            self._look.cell_units,
            fine=fine,
            station_levels=self.railway.levels,
            finest=finest,
            streets=Streets.of(self.growth.year),
        )
        self._pixels = PixelLayer(world)

    def simulate(self, years: int, rng: np.random.Generator) -> None:
        """Lets a stand-in player build stations and serve the towns for `years`, printing the
        map every ten years, and goes on playing for the player from there."""
        self.game.simulate(years, rng)
        self._satisfaction = self.growth.satisfaction()
        self.buildings_changed(set())

    def buildings_changed(self, changed: set[Cell]) -> None:
        """Shows buildings, track and stations that changed outside the monthly growth."""
        self.show_month()
        self._spots_kept = BuildingSpots.of(self.constructions)
        if self.search.open:
            self.search.refresh(self.growth)
        if self._pixels is not None:
            self._pixels.world.ground.streets = Streets.of(self.growth.year)
            self._pixels.refresh(self._pixels.world.buildings_changed(changed))
            self._colors_version += 1

    def _shaded_ground(self) -> ShadedGround:
        if self._shaded is None:
            self._shaded = ShadedGround(self.pixel_layer().world)
        return self._shaded

    def _draw_shaded_tints(
        self,
        draw_list: imgui.ImDrawList,
        center: Vec2,
        top_left: Vec2,
        bottom_right: Vec2,
        cells: npt.NDArray[np.intp],
        colors: list[int],
        edged: npt.NDArray[np.intp] | None = None,
    ) -> bool:
        """Tints the cells in their packed colours with the shader, each pixel by the cell it
        shows, and edges the `edged` ones, if it runs here and the cells are hexagons; returns
        whether it did."""
        shader = self._tint_shader()
        if shader is None:
            return False
        if shader.lens.version is not colors:
            shape = self.tile_map.grid.shape
            shader.set_tints(shader.lens, tint_colours(shape, cells, colors, edged), colors)
        self._draw_tints(draw_list, shader, shader.lens, center, top_left, bottom_right)
        return True

    def _draw_reach(
        self,
        draw_list: imgui.ImDrawList,
        marks: IsoCamera | OnGround,
        center: Vec2,
        top_left: Vec2,
        bottom_right: Vec2,
        focus: Cell,
        stations: list[Cell],
    ) -> None:
        """Shades the cells the focused station and the others reach with the shader if it runs
        here, and draws the rest of draw_station_reach."""
        grid, railway = self.tile_map.grid, self.railway
        platforms = self.constructions.platforms
        shader = self._tint_shader()
        if shader is not None:
            reaches = tuple(
                (station, railway.reach(station), tuple(platforms(station)))
                for station in (focus, *stations)
            )
            if shader.reach.version != reaches:
                fills, standing = station_reach_fills(
                    grid, focus, stations, railway.reach, platforms
                )
                cells = np.array([row * grid.cols + col for row, col in fills], dtype=np.intp)
                colors = [rgba_u32(fill) for fill in fills.values()]
                own = np.array([row * grid.cols + col for row, col in standing], dtype=np.intp)
                tints = tint_colours(grid.shape, cells, colors, own, STATION_EDGE)
                shader.set_tints(shader.reach, tints, reaches)
            self._draw_tints(draw_list, shader, shader.reach, center, top_left, bottom_right)
        draw_station_reach(
            draw_list,
            grid,
            focus,
            stations,
            marks,
            center,
            railway.reach,
            platforms,
            shaded=shader is not None,
        )

    def _wash_consumers(
        self,
        draw_list: imgui.ImDrawList,
        center: Vec2,
        top_left: Vec2,
        bottom_right: Vec2,
        consumers: tuple[Cell, ...],
    ) -> bool:
        """Washes the cells whose buildings take what the selected one makes with the shader, if it
        runs here; returns whether it did."""
        shader = self._tint_shader()
        if shader is None:
            return False
        if shader.consumers.version is not consumers:
            rows, cols = self.tile_map.grid.shape
            cells = np.array([row * cols + col for row, col in consumers], dtype=np.intp)
            colours = [rgba_u32(CONSUMER_WASH)] * len(consumers)
            tints = tint_colours((rows, cols), cells, colours)
            shader.set_tints(shader.consumers, tints, consumers)
        self._draw_tints(draw_list, shader, shader.consumers, center, top_left, bottom_right)
        return True

    def _tint_shader(self) -> GroundShader | None:
        """The shader tinting cells, if it runs here and the cells are hexagons."""
        return self._shaded_ground().made() if self.tile_map.grid.kind == "hex" else None

    def _draw_tints(
        self,
        draw_list: imgui.ImDrawList,
        shader: GroundShader,
        layer: TintLayer,
        center: Vec2,
        top_left: Vec2,
        bottom_right: Vec2,
    ) -> None:
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        size = (bottom_right[0] - top_left[0], bottom_right[1] - top_left[1])
        pixels = (round(size[0] * density), round(size[1] * density))
        e, f = self.camera.to_plane(top_left[0], top_left[1], center)
        a, c = self.camera.to_plane(top_left[0] + 1 / density, top_left[1], center)
        b, d = self.camera.to_plane(top_left[0], top_left[1] + 1 / density, center)
        flat = (a - e, b - e, c - f, d - f, e, f)
        raised = None
        if self.camera.pixel_scale:
            raised = self._shaded_ground().view(self.camera, center, top_left, bottom_right)
        texture = shader.tinted(layer, pixels, flat, raised)
        draw_list.add_image(imgui.ImTextureRef(texture), top_left, bottom_right)

    def _far_shader(self) -> FarShader | None:
        """The board's shader, made the first time the map shows zoomed out in a real window."""
        if not self._far_tried:
            self._far_tried = True
            if hello_imgui.is_using_hello_imgui():
                if self._far_relief is None:
                    self._far_relief = far_relief(self.tile_map)
                self._far = FarShader.make(self._far_relief)
        return self._far

    def _dot_shader(self) -> DotShader | None:
        """The building dots' shader, made the first time the map shows zoomed out in a real
        window."""
        if not self._dots_tried:
            self._dots_tried = True
            if hello_imgui.is_using_hello_imgui():
                self._dots = DotShader.make()
        return self._dots

    def _line_shader(self) -> SupplyLineShader | None:
        """The supply lines' shader, made the first time it is wanted in a real window."""
        if not self._lines_tried:
            self._lines_tried = True
            if hello_imgui.is_using_hello_imgui():
                self._lines = SupplyLineShader.make()
        return self._lines

    def ready_shaders(self) -> None:
        """Makes the shaders and the world's texture the first frame would, where the game is
        loaded on the frames of a real window: compiling them takes a frame of its own."""
        if hello_imgui.is_using_hello_imgui():
            self._shaded_ground().made()
            self._far_shader()
            self._dot_shader()
            self._line_shader()
            self._paper.ready()
            self.minimap.world_texture()

    def _draw_ground(
        self, draw_list: imgui.ImDrawList, center: Vec2, texture: hello_imgui.TextureGpu
    ) -> None:
        width, height = self._ground_layout().size
        to_screen = self.camera.to_screen
        draw_list.add_image_quad(
            imgui.ImTextureRef(texture.texture_id()),
            to_screen(0, 0, center),
            to_screen(width, 0, center),
            to_screen(width, height, center),
            to_screen(0, height, center),
            (0, 0),
            (1, 0),
            (1, 1),
            (0, 1),
        )

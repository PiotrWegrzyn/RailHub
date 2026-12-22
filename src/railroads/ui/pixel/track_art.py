"""Track drawn into the pixel map as a model at the trains' scale
(railroads.ui.pixel.track_ribbons): dark timber sleepers on grey-brown ballast, on a low bank that
runs out into the ground, and thin rails, laid out as a few long strips for each track, out of
which the graphics card works every sleeper, rail, shadow and stone
(railroads.ui.pixel.track_glsl), so it lies in the same perspective and light as the buildings
whichever way it runs. Over water it runs on a timber deck with railings, and over electric
track masts hold wires. A tunnel is out of sight but for a stone portal where it comes out of the
mountains facing the viewer. Through a station it runs straight between the station's two ends,
quadruple track round two island platforms; the station's own platform is drawn with the station
(railroads.ui.pixel.art.stations). Where nothing joins it, it ends inside its cell, clear of any
street along the cell's edge, at a buffer stop (railroads.ui.pixel.track_ends).

Each layer is drawn several times finer than it is shown and averaged down, so its edges and
rails come out smooth instead of stepped. Where hills and mountains rise, track is laid out flat
and then lifted with the ground point by point, on the bed graded for it (Elevation.grade), so it
climbs smoothly and keeps its tracks apart however steep the climb, and the lift of every pixel
it covers is kept, so the map can hide it behind raised ground in front of it
(railroads.ui.pixel.world)."""

import bisect
import copy
import itertools
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum, auto
from functools import lru_cache
from typing import NamedTuple, Protocol, Self

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw

from railroads.sim.constructions import Constructions, Station, Track, TrackWidth, guideway_of
from railroads.sim.grids import Cell, FloatArray, Grid
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Relief, TileMap
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel import track_ends, track_ribbons, tunnel_portals
from railroads.ui.pixel.ground_palette import ASPHALT_HALF, PAVEMENT
from railroads.ui.pixel.projection import RGB, Path, PixelProjection, Point
from railroads.ui.pixel.relief import MOST_LIFT, Elevation

# Track is a model in metres (railroads.ui.pixel.track_ribbons.SHAPE), a metre track_ribbons.METRE
# cells long, measured in cells across the ground it lies on (_offset): how wide its bank of ballast
# is at its foot and at its flat top, and how far apart its rails lie. A bridge deck's and a tunnel
# portal's width, and how far beyond the bank the ground is strewn and trodden, are measured so too.
# The two tracks of double track lie DOUBLE_SPACING apart, and every piece turns in one curve from
# BEND before the middle of its cell to BEND after it: from edge to edge of the cell, so curves run on
# smoothly from cell to cell.
BANK = 2 * track_ribbons.SHAPE.bank_foot * track_ribbons.METRE
TRACK_BED = 2 * track_ribbons.SHAPE.bank_top * track_ribbons.METRE
GAUGE = track_ribbons.SHAPE.gauge * track_ribbons.METRE
BRIDGE_WIDTH = 0.0729
# How much higher than a portal stands, in art pixels, the ground before it must rise to hide it: one
# facing the viewer, one seen from behind, over the rock that rises from it, and the hood over the
# mouth of a guideway seen from there, which reaches out of that.
PORTAL_SHOWS, BEHIND_SHOWS, HOOD_SHOWS = 1.0, -1.4, 0.0
SHADOW_REACH = (track_ribbons.SHAPE.apron - track_ribbons.SHAPE.bank_foot) * track_ribbons.METRE
DOUBLE_SPACING = 0.0684
# How far the outer tracks of quadruple track lie from its middle, in cells: as far from the inner
# tracks as these lie from each other, close enough that two lines of it in cells beside each
# other keep apart.
QUADRUPLE_OUTER = 1.5 * DOUBLE_SPACING
# How much further apart the tracks lie in the middle of a 60 degree bend, as a share of how far
# apart they lie on the straight: there a long engine swings out over both sides of its track, and
# on real railways too the tracks lie further apart round bends.
BEND_WIDENING = 0.25
BEND = 0.5
# How dark the shadow round the track is, from 0 to 1.
SHADOW = 0.18
# How far apart track is followed over the ground to lift it, in cells.
STEP = 1 / 12
# How many times finer than shown, each way, track is drawn before it is averaged down, by the
# resolution it is shown at: enough to smooth it, without drawing a huge picture up close.
SMOOTHING = {1: 4, 2: 2}
# How many pixels shown a track's bank takes across at the least: far out, where the track at its
# true size would show as a hairline, it is drawn wider, as a map draws a railway wider than it is.
LEAST_BANK = 6.4
# How high the ballast stands over the ground, in art pixels, and the tops of the rails on it,
# which trains run on: the picture shows the slope of its side facing the viewer, the far one
# hidden behind it.
BED_HEIGHT = (
    track_ribbons.SHAPE.bank_high * track_ribbons.METRE * PIXEL_CELL_WIDTH * track_ends.RISE
)
RAIL_TOP = (
    (track_ribbons.SHAPE.sleeper_high + track_ribbons.SHAPE.rail_high)
    * track_ribbons.METRE
    * PIXEL_CELL_WIDTH
    * track_ends.RISE
)
# How far over the top of its beam a maglev rides, in art pixels.
MAGLEV_RIDE = 0.291
# How many pieces of track are kept laid out, with where they land in the picture and how far
# they are lifted, before all are forgotten and laid out again as they are drawn: more than the
# chunks round a view of a busy railway draw, and few enough that a big railway's pieces do not
# fill memory.
PIECES_KEPT = 1 << 11
# The strips a piece of track is drawn in (_Ribbons), in the order they are laid: its ballast, then
# what lies on it; and how little its points' lifts may differ, in art pixels, for it to lie level.
BALLAST_LAYERS = ("banks", "rounded_sides", "fills", "beds", "rounded_tops")
RAIL_LAYERS = ("sleepers", "shades", "roadways", "paved", "rails")
LIFTED_ALIKE = 1e-6
# How far out from the bank of its track a station's platform and house reach, in cells of the
# picture's width, for what stands near it to keep clear of.
PLATFORM_WIDTH = 0.074
# How far apart the two tracks either side of an island platform lie in a station on quadruple
# track, in cells, and how far into the station's cell from each end they have opened out to that.
ISLAND_TRACKS = 0.083
ISLAND_FROM = 0.22
# How gently a track branching off other track turns out of it: round a circle of this radius,
# in cells, or as wide as there is room for; and how many cells along that track another track of
# it crosses over to the track that turns out for each cell it crosses, as a crossover does.
TURNOUT_RADIUS = 0.6
CROSSOVER_SLOPE = 4.0

# Track nothing joins ends inside its cell, the ground strewn beside its ballast, STREWN cells out
# from its middle, ROAD_CLEAR cells in from every edge of it, which is clear of a street along the
# edge and its kerb: its rails, with a stop across their end (railroads.ui.pixel.track_ends),
# PAST_RAILS short of that, as far as the ballast and the ground strewn past it are rounded off
# past the rails (track_ribbons.ROUNDED_PAST) and the deck of a bridge runs on. STOP_ROOM is how
# much of the track a stop takes, with a little before it, in cells, and STOP_GAUGE the gauge of
# real track, in metres, which stops are measured by. At a station raised to RAIL_STOPS_FROM the
# stops are of bent rails, elsewhere of old sleepers.
ROAD_CLEAR = ASPHALT_HALF + PAVEMENT + 0.012
STREWN = track_ribbons.SHAPE.apron * track_ribbons.METRE
PAST_RAILS = track_ribbons.ROUNDED_PAST * track_ribbons.METRE
STOP_ROOM = 0.0765
STOP_GAUGE = 1.435
RAIL_STOPS_FROM = 3

# Overhead wires on electric track: how far beside the track their masts stand and how far
# apart, in cells, and how tall the masts are and how high the wires hang, in art pixels; and how
# thick the wires, the masts and the arms holding the wires over the track are, in cells, though
# never thinner than a pixel of the screen.
MAST_SIDE = 0.0328
MAST_GAP = 1.0
MAST_HEIGHT = 3
WIRE_HEIGHT = 2
WIRE_WIDTH = 0.00218
MAST_WIDTH = 0.0102
ARM_WIDTH = 0.00437
# Where the wires stop, they are pulled down onto an anchor mast standing this far in from the
# end of the track, in cells, ANCHOR_RISE art pixels taller than the others and ANCHOR_WIDTH thick,
# held up by a stay running down to the ground STAY_REACH cells further out.
ANCHOR_IN = 0.146
ANCHOR_RISE = 1
ANCHOR_WIDTH = 0.0146
STAY_REACH = 0.0874
# Where the track ends, the mast stands beside its buffer stop, this far in from the end of the
# rails, in cells, with no room for a stay.
END_MAST = 0.0146
# Maglev track's concrete beam: how wide it is and how wide its darker edges, in cells; how high
# over the ground its top runs and how deep it is, in art pixels, over the wires of electric track;
# how far apart its pillars stand, in cells, and how wide each is, in cells.
GUIDEWAY_WIDTH = 0.04
GUIDEWAY_RIM = 0.00583
GUIDEWAY_LIFT = 5.1
GUIDEWAY_DEPTH = 0.874
PILLAR_GAP = 0.248
PILLAR_WIDTH = 0.0228
# How far in from its end the last pier of a guideway that ends stands, in cells.
END_PIER = 0.0255
# How far clear of the bed of the rails under a guideway the legs of its piers stand, in cells.
PIER_CLEARANCE = 0.0273


@dataclass(frozen=True)
class TrackLook:
    """The colour of ballast the graphics card does not draw as track itself, as on the island
    platforms of stations, and how much darker it is between the sleepers; how wide a rail of a
    maglev guideway is, as a share of GAUGE. The track itself is a model in metres
    (railroads.ui.pixel.track_ribbons)."""

    ballast: RGB
    rail: float
    crib: float


LOOK = TrackLook(ballast=(110, 101, 86), rail=0.13, crib=0.16)


@dataclass(frozen=True)
class BridgeLook:
    """How a kind of bridge is built: the colours of its deck, its sides, its piers and its
    railings or parapets, as lit from the front; how far its sides reach down under the top of
    its deck, in art pixels; and how far apart its piers stand and how thick each is along the
    track, in cells."""

    deck: RGB
    side: RGB
    pier: RGB
    railing: RGB
    depth: float
    span: float
    pier_along: float


# Each kind of bridge as it was built in its time: a timber trestle of close-set bents braced
# across and along, a stone viaduct of round arches under a parapet, a grey steel through truss
# spanning a whole cell from one stone pier to the next, and a pale concrete deck on posts
# standing on slender arched ribs.
BRIDGE_LOOKS: dict[Bridge, BridgeLook] = {
    Bridge.WOOD: BridgeLook(
        (124, 96, 68), (102, 76, 52), (112, 84, 58), (92, 70, 48), 0.583, 0.0728, 0
    ),
    Bridge.STONE: BridgeLook(
        (150, 140, 124), (166, 154, 134), (158, 146, 128), (180, 170, 152), 0.728, 0.175, 0.0364
    ),
    Bridge.STEEL: BridgeLook(
        (78, 80, 82), (116, 124, 132), (150, 140, 124), (94, 100, 108), 0.583, 1.46, 0.0291
    ),
    Bridge.CONCRETE: BridgeLook(
        (168, 164, 156), (176, 172, 164), (186, 182, 174), (198, 194, 186), 0.583, 0.35, 0.0218
    ),
}
# How high a bridge's deck stands over the water under it, in art pixels, 10 metres, and a flyover's
# over the track under it, 15: over overhead wires, and over a maglev's guideway. Track on the ground beside a bridge climbs to it
# across its cell on a deck of its own from where it runs RAMP_FROM over the ground: on supports
# RAMP_SPANS cells apart, and where they would stand lower than RAMP_WALLS between low walls.
BRIDGE_RISE = 3.8
FLYOVER_RISE = 5.83
RAMP_FROM = 0.218
RAMP_SPANS = {Bridge.WOOD: 0.0728, Bridge.STONE: 0.146, Bridge.STEEL: 0.146, Bridge.CONCRETE: 0.146}
RAMP_WALLS = {Bridge.WOOD: 1.17, Bridge.STONE: 2.33, Bridge.STEEL: 1.46, Bridge.CONCRETE: 1.46}
# How much of the track beside a flyover its deck runs on over at its full height before that
# climbs down, as a share of the piece: the picture looks down on the deck from above it, so a
# deck ending close to the track it crosses would seem to stand on that track.
FLYOVER_HOLD = 0.45
# How tall a parapet or railing stands over a deck, a trestle's bents lean out at their feet as a
# share of their width at the top, how far apart a railing's posts stand, in cells, and how wide
# a trestle's timbers and a girder's bars are, in art pixels.
PARAPET = 0.655
BATTER = 0.3
RAILING_POSTS = 0.0364
HANDRAIL = 0.102
HANDRAIL_POSTS = 0.0728
BEAM = 0.291
BAR = 0.255
# How dark the inside of a bridge's far side is, seen through what is open in front of it; how
# wide a parapet's wall and a truss's chords are and how high a stone arch's ring of voussoirs
# is, in art pixels.
INSIDE = 0.55
PARAPET_WIDTH = 0.328
VOUSSOIRS = 0.583
CHORD = BAR
# How much lighter a parapet's coping is than its wall, and where a flyover's piers stand
# between its ends, as shares of its length: either side of the track it crosses, which runs
# through the middle of its cell, and clear of it.
COPING = 1.06
FLYOVER_PIERS = (0.3, 0.7)
# A concrete arch bridge: how deep its deck slab's cornice is, how thick its arched ribs are and
# how tall its parapet stands, in art pixels; how far up from the ground to the deck its ribs
# spring, how far in from the deck's edge they stand, as a share of half its width, and how far
# apart the posts on them stand, in cells.
CORNICE = 0.328
RIB = 0.364
LOW_PARAPET = 0.4
SPRING = 0.25
RIB_IN = 0.9
POST_GAP = 0.0255
# A steel truss: how wide its bars are, how tall it stands over the deck at its ends and over
# the middle and how tall its piers' cap stones are, in art pixels; how long its panels are
# against its height in the middle; and how far out from the deck's middle its trusses stand, as a
# share of half its width.
LATTICE = 0.16
TRUSS_END = 2.4
TRUSS_MIDDLE = 3.6
CAP = 0.328
TRUSS_PANEL = 0.85
TRUSS_IN = 0.95
# How far down and right of a bridge its shadow falls on the ground under it, for each pixel it
# stands high, and how dark a flyover's shadow on the track under it is, from 0 to 255.
CAST = (0.7, 0.35)
FLYOVER_SHADE = 60
MAST: RGB = (184, 198, 210)
MAST_SHADE: RGB = (96, 110, 124)
GUIDEWAY: RGB = (196, 194, 188)
GUIDEWAY_EDGE: RGB = (112, 110, 108)
GUIDEWAY_GROOVE: RGB = (70, 72, 80)
GUIDEWAY_SIDE: RGB = (150, 148, 142)
PILLAR: RGB = (176, 174, 168)
PILLAR_SHADED: RGB = (128, 126, 120)
GUIDEWAY_SHADE = 70
# A guideway's beams in metres, as they run into the mouth of a tunnel.
UP_METRE = track_ribbons.METRE * PIXEL_CELL_WIDTH * track_ends.RISE
GUIDEWAY_AT_MOUTHS = tunnel_portals.Guided(
    lanes=(),
    top=GUIDEWAY_LIFT / UP_METRE,
    depth=GUIDEWAY_DEPTH / UP_METRE,
    half=GUIDEWAY_WIDTH / 2 / track_ribbons.METRE,
    rim=GUIDEWAY_RIM / track_ribbons.METRE,
    groove=LOOK.rail * GAUGE / track_ribbons.METRE,
    paints=(GUIDEWAY, GUIDEWAY_EDGE, GUIDEWAY_GROOVE, GUIDEWAY_SIDE),
)
WIRE: RGB = (40, 40, 46)


def widened(pixels: float) -> float:
    """How many times as wide as it is track is drawn `pixels` shown to an art pixel: once,
    and more far out, so its bank takes LEAST_BANK pixels at the least."""
    return max(1.0, LEAST_BANK / (BANK * PIXEL_CELL_WIDTH * pixels))


class Paving(Protocol):
    """What lies between the rails where a road crosses track
    (railroads.ui.pixel.crossings.Paving)."""

    @property
    def made(self) -> int: ...

    @property
    def back(self) -> tuple[float, float]: ...


class _Beams(NamedTuple):
    """A guideway on the picture as far as it runs: the line down its middle, each of its beams,
    how far each of their points is lifted with the ground, whether it ends at each end of that
    line and whether with a stop, and how far either side of the line its piers straddle the
    rails under it."""

    line: Path
    lanes: list[Path]
    lifts: list[float]
    ends: tuple[bool, bool]
    stops: tuple[bool, bool]
    straddle: float

    def piers(self, cell: float, held: bool) -> list[float]:
        """Where along the line its piers stand, as shares of it: about PILLAR_GAP cells apart,
        none through a station (`held`), and right under the end of it (END_PIER) where it
        ends."""
        length, gap = _lengths(self.line)[-1], PILLAR_GAP * cell
        count = max(1, round(length / gap))
        near = END_PIER * cell / length
        first = near if self.ends[0] else 0.5 / count
        last = 1.0 - (near if self.ends[1] else 0.5 / count)
        if held:
            return [share for share, end in zip((first, last), self.ends, strict=True) if end]
        spans = max(1, round((last - first) * length / gap)) if any(self.ends) else count - 1
        return [first + (last - first) * k / max(1, spans) for k in range(spans + 1)]


def _lay_piers(paint: Paint, beams: _Beams, held: bool, cell: float, s: float) -> None:
    """The piers of a guideway (_pier_shapes)."""
    for shape, colour, _ in _pier_shapes(beams, held, cell, s):
        paint.polygon(shape, fill=(*colour, 255))


def _pier_shapes(
    beams: _Beams, held: bool, cell: float, s: float
) -> list[tuple[Path, RGB, float | None]]:
    """The piers of a guideway along its line (_Beams.piers): a single pillar on the line, or
    where it straddles rails a leg either side of them joined by a crosshead under the beam. Each
    shape with its colour and, for a leg, how far down the picture its foot stands on the
    ground, for trains on the rails between to be drawn behind the near one; None for a
    crosshead, which hangs under the beam."""
    line, straddle, lifts = beams.line, beams.straddle, beams.lifts
    up = GUIDEWAY_LIFT * s
    width = max(1.0, PILLAR_WIDTH * cell)
    legs = [line] if not straddle else [_offset(line, straddle), _offset(line, -straddle)]
    lengths = [_lengths(leg) for leg in legs]
    middle = _lengths(line)
    shapes: list[tuple[Path, RGB, float | None]] = []
    for share in beams.piers(cell, held):
        lift = float(np.interp(share * middle[-1], middle, lifts))
        tops = []
        for leg, leg_lengths in zip(legs, lengths, strict=True):
            (x, y), _ = _point_at(leg, leg_lengths, share * leg_lengths[-1])
            foot, head = y - lift, y - lift - up + GUIDEWAY_DEPTH * s
            lit = [(x - width, head), (x, head), (x, foot), (x - width, foot)]
            shaded = [(x, head), (x + width, head), (x + width, foot), (x, foot)]
            shapes += [(lit, PILLAR, foot), (shaded, PILLAR_SHADED, foot)]
            tops.append((x, head))
        if len(tops) == 2:
            (ax, ay), (bx, by) = sorted(tops)
            head = [
                (ax - width, ay),
                (bx + width, by),
                (bx + width, by + width * 1.6),
                (ax - width, ay + width * 1.6),
            ]
            shapes.append((head, PILLAR_SHADED, None))
    return shapes


def _shade_guideway(paint: Paint, beams: _Beams, cell: float, s: int) -> None:
    """The shadow the beams of a maglev guideway (_lay_guideway) cast on the ground below."""
    up = GUIDEWAY_LIFT * s
    for lane in beams.lanes:
        cast = [(x + up * 0.6, y + up * 0.35) for x, y in lane]
        strip = _raised_strip(cast, beams.lifts, GUIDEWAY_WIDTH / 2 * cell)
        paint.polygon(strip, fill=(0, 0, 0, GUIDEWAY_SHADE))


def _lay_guideway(paint: Paint, beams: _Beams, cell: float, line: int, s: int) -> None:
    """The beams of a maglev guideway high over the ground and any rails under it: each of pale
    concrete with a darker side, darker edges and a groove down its middle."""
    up = GUIDEWAY_LIFT * s
    lanes = beams.lanes
    deck = [lift + up for lift in beams.lifts]
    under = [lift + up - GUIDEWAY_DEPTH * s for lift in beams.lifts]
    half = GUIDEWAY_WIDTH / 2 * cell
    for lane in lanes:
        side = _Strip(
            _raised(_offset(lane, -half), deck) + _raised(_offset(lane, -half), under)[::-1]
        )
        paint.polygon(side, fill=(*GUIDEWAY_SIDE, 255))
    for lane in lanes:
        edge = _raised_strip(lane, deck, half)
        paint.polygon(edge, fill=(*GUIDEWAY_EDGE, 255))
        inner = (GUIDEWAY_WIDTH / 2 - GUIDEWAY_RIM) * cell
        paint.polygon(_raised_strip(lane, deck, inner), fill=(*GUIDEWAY, 255))
        groove = _raised(lane, deck)
        paint.line(groove, fill=(*GUIDEWAY_GROOVE, 255), width=line, joint="curve")


def _end_guideway(paint: Paint, beams: _Beams, cell: float, s: int) -> None:
    """The ends of the beams of a maglev guideway that ends: the face of each where it is turned
    to the viewer, and the stop on top of it if it has one (track_ends), the furthest first."""
    up = GUIDEWAY_LIFT * s
    deck = [lift + up for lift in beams.lifts]
    metre = track_ribbons.METRE * cell
    ends = [
        (lane, deck, beams.stops[1]) if end else (lane[::-1], deck[::-1], beams.stops[0])
        for end in (0, 1)
        if beams.ends[end]
        for lane in beams.lanes
    ]
    for lane, tops, stopped in sorted(ends, key=lambda end: end[0][-1][1]):
        x, y = lane[-1]
        gx, gy = _way_out(lane, 0.0)
        half = GUIDEWAY_WIDTH / 2 * cell
        if gy > 1e-6:
            left, right = (
                (x - gy * side, y + gx * TILT * side - tops[-1]) for side in (half, -half)
            )
            foot = [(a, b + GUIDEWAY_DEPTH * s) for a, b in (right, left)]
            paint.polygon([left, right, *foot], fill=_lit(GUIDEWAY, (gx, gy)))
        if stopped:
            stop = track_ends.stood("guideway", gx, gy)
            _lay_stop(paint, stop, lane, tops, metre, shaded=False)


@dataclass(frozen=True)
class GuidewayCover:
    """A guideway as the map draws it (TrackArt.guideway_cover): strips of concrete high over
    the ground, its beams and the crossheads under them, each its points down one side and back
    up the other with its colour, the grooves down the beams and how wide they are, the line on
    the ground the beams stand over, the legs of its piers, each with its colour and how far
    down the picture its foot stands on the ground, and over all that what stands on the beams
    where they end, as more such strips."""

    strips: tuple[tuple[Path, RGB], ...]
    grooves: tuple[Path, ...]
    groove_width: float
    ground: Path
    legs: tuple[tuple[Path, RGB, float], ...] = ()
    ends: tuple[tuple[Path, RGB], ...] = ()


class _Cover:
    """Keeps what _lay_guideway and _end_guideway paint: strips, a shape with an odd number of
    corners taking its last twice to be one, and grooves."""

    def __init__(self) -> None:
        self.strips: list[tuple[Path, RGB]] = []
        self.grooves: list[Path] = []

    def polygon(self, xy: Sequence[Point], fill: tuple[int, ...], **_: object) -> None:
        corners = list(xy)
        corners += corners[-1:] * (len(corners) % 2)
        self.strips.append((corners, (fill[0], fill[1], fill[2])))

    def line(self, xy: Sequence[Point], **_: object) -> None:
        self.grooves.append(list(xy))


@dataclass(frozen=True)
class BridgeCover:
    """Where a flyover stands over the ground on the map (TrackArt.bridge_cover): the shapes it is
    drawn in, each as corners of four-sided ones, a row each, the line along the ground under its
    middle and how far out from that its deck reaches, for what the map shows there to be drawn
    again over trains passing under it."""

    shapes: FloatArray
    ground: Path
    half: float


class _Solid:
    """Keeps where bridge art paints solid over the ground, as corners of four-sided shapes, not
    the see-through shadows it casts nor what stands on the ground in the PIER layer
    (_Parts.draw), which a train passing beside it may stand in front of."""

    def __init__(self) -> None:
        self.shapes: list[tuple[Point, Point, Point, Point]] = []

    def polygon(
        self, xy: Sequence[Point], fill: float | tuple[int, ...] | None = None, **_: object
    ) -> None:
        if not isinstance(fill, tuple) or fill[3] < 255:
            return
        points = list(xy)
        if isinstance(xy, _Strip):
            half = len(points) // 2
            sides = zip(points[:half], points[half:][::-1], strict=True)
            self.shapes += [(a, c, d, b) for (a, b), (c, d) in itertools.pairwise(sides)]
            return
        for k in range(1, len(points) - 1, 2):
            one, two, three = points[0], points[k], points[k + 1]
            self.shapes.append((one, two, three, points[min(k + 2, len(points) - 1)]))

    def line(
        self, xy: Sequence[Point], fill: tuple[int, ...] | None = None, width: int = 0, **_: object
    ) -> None:
        if fill is None or fill[3] < 255:
            return
        corners = [(x, y) for x, y, _ in _wide_line(xy, width, False)]
        self.shapes += [
            (corners[k], corners[k + 1], corners[k + 2], corners[k + 5])
            for k in range(0, len(corners), 6)
        ]


class _Nothing:
    """A canvas that keeps nothing drawn on it."""

    def polygon(self, *_: object, **__: object) -> None:
        pass

    def line(self, *_: object, **__: object) -> None:
        pass


def _ground(path: Sequence[Point]) -> Path:
    """A path flat on the picture as it lies on the ground: the picture squashes the ground down
    the screen by TILT, so its points are moved back apart up and down by as much."""
    return [(x, y / TILT) for x, y in path]


def _pictured(path: Sequence[Point]) -> Path:
    """A path on the ground (_ground) as the picture shows it."""
    return [(x, y * TILT) for x, y in path]


def _across(ux: float, uy: float) -> Point:
    """How far the picture moves a point one pixel to the left across the ground of a line
    running the unit way (`ux`, `uy`) on the picture: a pixel across track running up and down
    the picture, TILT of one up it across track running across, as the picture squashes the
    ground."""
    gx, gy = ux, uy / TILT
    length = math.hypot(gx, gy) or 1.0
    return -gy / length, gx / length * TILT


def _offset(path: Path, side: float | list[float]) -> Path:
    """The path flat on the picture moved `side` to its left across the ground, by one amount or
    by one for each of its points, joined at each bend where the moved lines meet: `side` across
    track running up and down the picture, TILT of it across track running across, and between
    the two for track running at a slant, as the picture squashes the ground."""
    return _pictured(_moved(_ground(path), side))


def _moved(path: Path, side: float | list[float]) -> Path:
    """The path moved `side` to its left on its own plane, by one amount or by one for each of
    its points, joined at each bend where the moved lines meet."""
    sides = side if isinstance(side, list) else [side] * len(path)
    normals = []
    for (x0, y0), (x1, y1) in itertools.pairwise(path):
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        normals.append((-(y1 - y0) / length, (x1 - x0) / length))
    moved = []
    for index, ((x, y), amount) in enumerate(zip(path, sides, strict=True)):
        before = normals[max(0, index - 1)]
        after = normals[min(len(normals) - 1, index)]
        mx, my = before[0] + after[0], before[1] + after[1]
        # Where the line doubles back, the moved lines meet far off: they are kept at most
        # twice as far out as the line is moved.
        dot = mx * before[0] + my * before[1]
        dot = max(0.5, dot) if dot else 1.0
        moved.append((x + mx / dot * amount, y + my / dot * amount))
    return moved


def _raised(path: Path, lifts: list[float]) -> Path:
    """The path with each of its points lifted up the picture by its own lift."""
    return [(x, y - lift) for (x, y), lift in zip(path, lifts, strict=True)]


def _raised_strip(path: Path, lifts: list[float], left: float, right: float | None = None) -> Path:
    """`_strip` laid out flat along the path and then lifted point by point, so it keeps to the
    same side of the path however steeply the lifts carry it up or down the picture."""
    right = -left if right is None else right
    return _Strip(_raised(_offset(path, left), lifts) + _raised(_offset(path, right), lifts)[::-1])


def strip_along(line: Path, side: float, lifts: list[float] | None = None) -> Path:
    """The outline of the ground up to `side` pixels either side of a line lying flat on the
    picture, squashed as the picture squashes the ground (_offset), each point of the line lifted
    by its own lift if it has any: along the line's left edge and back along its right one."""
    return _raised_strip(line, lifts or [0.0] * len(line), side)


# How many cells from where track or stations change the look of a piece of track can change:
# a piece follows the track it branches off in its cell, which follows how wide the track it
# runs into is next door, which follows the station track beyond that.
CHANGE_REACH = 3


class _Strip(list[Point]):
    """The outline of a strip along a path: its points along one side, then back along the
    other, which the graphics card fills as the quads between the two sides."""


# How much of the way from the middle of a cell to its edge a curve reaches at the most: nearly
# all, stopping short of the edge so its ends don't fall on the points either side; and how many
# straight steps draw it, enough for it to look round up close.
CURVE_REACH = 0.98
ARC_STEPS = 16


def _bend(start: Point, middle: Point, end: Point, matrix: FloatArray, radius: float) -> Path:
    """The line from `start` through `middle` to `end`, rounded off round the middle instead of
    turning sharply there: on a circle in the picture, which `matrix` turns the map into, from
    BEND before the middle to BEND after it, or further out where the turn looks sharp in the
    picture, so the circle is at least `radius` art pixels round where it can be. Anything laid
    along the line no further than `radius` to its side then turns with it instead of folding
    over itself on the inside of the turn into spikes."""
    centre = np.array(middle)
    arms = [np.asarray(point) - centre for point in (start, end)]
    seen = [matrix @ arm for arm in arms]
    lengths = [float(np.hypot(*arm)) for arm in seen]
    ua, ub = (arm / length for arm, length in zip(seen, lengths, strict=True))
    cos = float(ua @ ub)
    if cos < -0.999:
        return [start, middle, end]
    half = math.acos(max(-1.0, min(1.0, cos))) / 2
    shortest = min(
        BEND * seen_length / float(np.hypot(*arm))
        for arm, seen_length in zip(arms, lengths, strict=True)
    )
    tangent = min(max(shortest, radius / math.tan(half)), CURVE_REACH * min(lengths))
    across = (ua + ub) / float(np.hypot(*(ua + ub)))
    hub = across * tangent / math.cos(half)
    p, q = ua * tangent - hub, ub * tangent - hub
    first = math.atan2(p[1], p[0])
    sweep = (math.atan2(q[1], q[0]) - first + math.pi) % (2 * math.pi) - math.pi
    round_by = tangent * math.tan(half)
    seen_curve = [
        hub + round_by * np.array([math.cos(angle), math.sin(angle)])
        for angle in (first + sweep * k / ARC_STEPS for k in range(ARC_STEPS + 1))
    ]
    back = np.linalg.inv(matrix)
    curve = [tuple(float(v) for v in centre + back @ point) for point in seen_curve]
    return [start, *curve, end]


def centre_line(
    grid: Grid, steps: FloatArray, matrix: FloatArray, piece: Track, radius: float
) -> Path:
    """The middle of a piece of track through its cell, in the plane: from one of its ends
    through the cell's centre to the other, rounded off round the centre (_bend), with points no
    more than STEP apart. `steps` are the grid's track_steps."""
    cx, cy = (float(v) for v in grid.center(*piece.cell))
    a, b = (steps[point] / 2 for point in piece.ends)
    ends = (cx + a[0], cy + a[1]), (cx + b[0], cy + b[1])
    return _dense(_bend(ends[0], (cx, cy), ends[1], matrix, radius), STEP)


def _dense(path: Path, step: float) -> Path:
    """The path with points put in along each stretch, no more than `step` apart."""
    dense = [path[0]]
    for (x0, y0), (x1, y1) in itertools.pairwise(path):
        count = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / step))
        dense += [
            (x0 + (x1 - x0) * t / count, y0 + (y1 - y0) * t / count) for t in range(1, count + 1)
        ]
    return dense


def _lengths(path: Path) -> list[float]:
    """How far along the path each of its points lies."""
    return [0.0, *itertools.accumulate(math.dist(a, b) for a, b in itertools.pairwise(path))]


def _point_at(path: Path, lengths: list[float], along: float) -> tuple[Point, Point]:
    """The point `along` the path and the way the path runs there, as a unit vector."""
    for (a, b), (start, stop) in zip(
        itertools.pairwise(path), itertools.pairwise(lengths), strict=True
    ):
        if along <= stop or b == path[-1]:
            span = (stop - start) or 1.0
            t = min(1.0, max(0.0, (along - start) / span))
            point = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            return point, ((b[0] - a[0]) / span, (b[1] - a[1]) / span)
    raise ValueError("A path needs two points")


def station_side(projection: PixelProjection, steps: FloatArray, run: tuple[int, int]) -> Point:
    """Which way, as a unit vector across the picture, a station's house stands from its main
    run of track: away from the viewer, or to the left of track running up and down."""
    (ax, ay), (bx, by) = (projection.matrix @ steps[point] for point in run)
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    if abs(ny) < 1e-6:
        return (-1.0, 0.0)
    return (nx, ny) if ny < 0 else (-nx, -ny)


def station_line(constructions: Constructions, projection: PixelProjection, cell: Cell) -> str:
    """Which way the track through a station runs over the ground as the screen shows it, as the
    station is drawn turned to it (railroads.ui.pixel.art.stations.TURNED_LINES): across, falling
    to the right, rising to the right or up and down."""
    steps = constructions.tile_map.grid.track_steps()
    a, b = constructions.station_ends(cell)
    dx, dy = projection.matrix @ (steps[b] - steps[a])
    angle = math.degrees(math.atan2(dy / TILT, dx)) % 180
    lines = {"across": 0.0, "falling": 60.0, "upright": 90.0, "rising": 120.0}
    return min(
        lines, key=lambda line: min(abs(angle - lines[line]), 180 - abs(angle - lines[line]))
    )


def station_back(constructions: Constructions, projection: PixelProjection, cell: Cell) -> Point:
    """Which way back from its track a station stands, as a unit vector on the map: square across
    the track on the side station_side gives."""
    steps = constructions.tile_map.grid.track_steps()
    run = constructions.station_ends(cell)
    dx, dy = steps[run[1]] - steps[run[0]]
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    side = station_side(projection, steps, run)
    px, py = projection.matrix @ (nx, ny)
    return (nx, ny) if px * side[0] + py * side[1] > 0 else (-nx, -ny)


def station_spot(constructions: Constructions, projection: PixelProjection, cell: Cell) -> Point:
    """How far from the middle of its cell a station is drawn from, in cells on the map: from the
    middle of the track nearest its platform (station_back); the middle of the cell on single
    track."""
    nx, ny = station_back(constructions, projection, cell)
    out = _spread(station_width(constructions, cell), station=True)
    return nx * out, ny * out


def track_across(tracks: int) -> float:
    """How far apart the middles of the outermost tracks through a station lie where there are
    this many, in cells."""
    return 2 * _spread(TrackWidth(tracks), station=True)


def station_width(constructions: Constructions, cell: Cell) -> TrackWidth:
    """How many tracks run through a station: as many as the widest track coming in."""
    return max(
        (
            piece.width
            for point in constructions.station_ends(cell)
            for piece in _joined(constructions, cell, point)
        ),
        default=TrackWidth.SINGLE,
    )


def _spread(width: TrackWidth, station: bool = False) -> float:
    """How far the middle of the outer tracks of track this wide lie from its middle, in cells:
    in a station on quadruple track, beyond its island platforms."""
    half = DOUBLE_SPACING / 2
    if width == TrackWidth.QUADRUPLE:
        return half + ISLAND_TRACKS if station else QUADRUPLE_OUTER
    return half if width == TrackWidth.DOUBLE else 0.0


def track_spread(piece: Track, station: bool = False) -> float:
    """How far the middle of a piece's outer tracks lie from its middle at its ends, in cells."""
    return _spread(piece.width, station)


def bend_spread(piece: Track, grid: Grid, station: bool = False) -> float:
    """How far the middle of a piece's outer tracks lie from its middle where they lie furthest,
    in the middle of its bend, in cells."""
    return _spread(piece.width, station) * _widened(piece, grid)


def _widened(piece: Track, grid: Grid) -> float:
    """How many times as far apart as on the straight a piece's tracks lie in the middle of it."""
    return 1 + BEND_WIDENING * grid.track_turn(*piece.ends) / 60


def _eased(share: float) -> float:
    """How far a track moving over from one place to another has got, `share` of the way along:
    setting out and arriving gently, so it runs over in a curve rather than a straight line."""
    share = min(1.0, max(0.0, share))
    return share * share * (3 - 2 * share)


def _plan_lengths(laid: _Laid) -> list[float]:
    """How far along a laid piece's centre line in the plane each of its points lies."""
    xs, ys = laid.line
    return _lengths(list(zip(xs.tolist(), ys.tolist(), strict=True)))


def _between[T: (float, Point)](
    lengths: list[float], start: float, stop: float, *series: list[T]
) -> list[list[T]]:
    """Each series of values at the points of a line `lengths` along it cut to the stretch from
    `start` to `stop` along it, its ends found between the points."""

    def at(values: list[T], along: float) -> T:
        k = min(len(lengths) - 1, max(1, bisect.bisect_left(lengths, along)))
        span = (lengths[k] - lengths[k - 1]) or 1.0
        t = min(1.0, max(0.0, (along - lengths[k - 1]) / span))
        a, b = values[k - 1], values[k]
        if isinstance(a, tuple) and isinstance(b, tuple):
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return a + (b - a) * t

    inside = [k for k, along in enumerate(lengths) if start < along < stop]
    return [
        [at(values, start), *(values[k] for k in inside), at(values, stop)] for values in series
    ]


class Rise(NamedTuple):
    """How many art pixels over the ground a piece's track runs at each of its ends (`first`,
    `second`), and how much of it from each end, as a share of its length, runs on at that end's
    height before it climbs or falls to the other's, which it does gently."""

    first: float
    second: float
    held: tuple[float, float] = (0.0, 0.0)

    def at(self, share: float) -> float:
        """How high the track runs `share` of the way along the piece from its first end."""
        start, stop = self.held[0], 1.0 - self.held[1]
        if share <= start:
            return self.first
        if share >= stop:
            return self.second
        return self.first + (self.second - self.first) * _eased((share - start) / (stop - start))

    @property
    def decked(self) -> tuple[float, float]:
        """How much of a piece climbing to a bridge, from each end as a share of its length, runs
        on a deck standing on supports rather than on the ground: as far as it runs RAMP_FROM
        over it, all of one between two bridges."""
        if self.first and self.second:
            return 1.0, 1.0
        over = [k / 64 for k in range(65) if self.at(k / 64) >= RAMP_FROM]
        if not over:
            return 0.0, 0.0
        return (over[-1], 0.0) if self.first else (0.0, 1.0 - over[0])


def _turnout(line: Path, start: float, end: float, radius: float) -> Path | None:
    """The way a track runs through a piece branching off other track, the piece's centre line
    lying along `line` in the picture from the end it branches off at: in along the line
    `start` to its left and out of it `end` to its left, running straight on from where it
    comes in and then round in one curve, round `radius` where there is room, onto the straight
    it goes out along. Its first point is where it comes in, its second where it starts to
    turn. None where it cannot turn that way, its way out lying back behind where it comes
    in. It is laid out on the ground (_ground), so it turns as the track does."""
    line = _ground(line)
    (ax, ay), (bx, by) = _moved(line[:2], start)[0], _moved(line[-2:], end)[-1]
    (x0, y0), (x1, y1) = line[0], line[1]
    (x2, y2), (x3, y3) = line[-2], line[-1]
    d0, d1 = (x1 - x0, y1 - y0), (x3 - x2, y3 - y2)
    t, u = _corner((ax, ay), d0, (bx, by), d1) or (0.0, 0.0)
    if t <= 0 or u <= 0:
        return None
    corner = (ax + t * d0[0], ay + t * d0[1])
    return _pictured(_bend((ax, ay), corner, (bx, by), np.eye(2), radius))


def _corner(a: Point, along: Point, b: Point, onward: Point) -> tuple[float, float] | None:
    """How far on from `a` along `along`, and back from `b` against `onward`, the lines through
    them meet, in lengths of those; None where they run side by side."""
    det = along[1] * onward[0] - along[0] * onward[1]
    if abs(det) < 1e-9:
        return None
    gap = (b[0] - a[0], b[1] - a[1])
    return (
        (gap[1] * onward[0] - gap[0] * onward[1]) / det,
        (along[1] * gap[0] - along[0] * gap[1]) / det,
    )


def _crossover(line: Path, main: float, turning: Path, slope: float) -> Path:
    """The way a track of the track a piece branches off runs over to the track `turning`
    turns out of (`_turnout`) and on along it, the piece's centre line lying along `line` in
    the picture from the end it branches off at and the track coming in `main` to its left:
    straight on, then over in an easy S just before `turning` starts to turn, `slope` along for
    each across where there is room, laid out on the ground (_ground)."""
    line, turning = _ground(line), _ground(turning)
    (x0, y0), (x1, y1) = line[0], line[1]
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    dx, dy = (x1 - x0) / length, (y1 - y0) / length
    nx, ny = -dy, dx
    ax, ay = x0 + nx * main, y0 + ny * main
    (rx, ry), (tx, ty) = turning[0], turning[1]
    turn = (tx - rx) * dx + (ty - ry) * dy
    across = (rx - ax) * nx + (ry - ay) * ny
    span = min(turn, abs(across) * slope)
    steps = 12
    over = [
        (
            ax + dx * (turn - span * (1 - k / steps)) + nx * across * _eased(k / steps),
            ay + dy * (turn - span * (1 - k / steps)) + ny * across * _eased(k / steps),
        )
        for k in range(steps + 1)
    ]
    return _pictured([(ax, ay), *over, *turning[2:]])


def _sides_along(line: Path, lane: Path) -> list[float]:
    """How far to the left of each point of `line` the lane lies, square to the line there, on
    the ground (_ground)."""
    line, lane = _ground(line), _ground(lane)
    starts = np.array(lane[:-1])
    runs = np.array(lane[1:]) - starts
    sides = []
    for index, (x, y) in enumerate(line):
        (px, py), (qx, qy) = line[max(0, index - 1)], line[min(len(line) - 1, index + 1)]
        length = math.hypot(qx - px, qy - py) or 1.0
        normal = np.array([-(qy - py) / length, (qx - px) / length])
        det = normal[0] * -runs[:, 1] + runs[:, 0] * normal[1]
        gap = starts - (x, y)
        with np.errstate(divide="ignore", invalid="ignore"):
            out = (gap[:, 0] * -runs[:, 1] + runs[:, 0] * gap[:, 1]) / det
            along = (normal[0] * gap[:, 1] - normal[1] * gap[:, 0]) / det
        hits = out[(np.abs(det) > 1e-12) & (along >= -1e-6) & (along <= 1 + 1e-6)]
        if hits.size:
            sides.append(float(hits[np.argmin(np.abs(hits))]))
        else:
            sides.append(sides[-1] if sides else 0.0)
    return sides


def _lane_sides(tracks: int, lanes: int | None = None) -> list[float]:
    """How far to the left of the centre line each of `lanes` tracks lies, in cells, where the
    track is `tracks` wide: lanes the narrower track has no room for run into its outer tracks."""
    lanes = tracks if lanes is None else lanes
    if lanes == 1:
        return [0.0]
    half = DOUBLE_SPACING / 2
    if lanes == 2:
        outer = QUADRUPLE_OUTER if tracks >= 4 else half if tracks == 2 else 0.0
        return [-outer, outer]
    if tracks >= 4:
        return [-QUADRUPLE_OUTER, -half, half, QUADRUPLE_OUTER]
    if tracks >= 2:
        return [-half, -half, half, half]
    return [0.0, 0.0, 0.0, 0.0]


def _joined(constructions: Constructions, cell: Cell, point: int) -> list[Track]:
    """The track that track leaving the cell by this point runs onto."""
    grid = constructions.tile_map.grid
    beyond, entry = grid.track_exit(cell, point)
    if not grid.contains(*beyond):
        return []
    return [piece for piece in constructions.track_at(beyond) if entry in piece.ends]


@dataclass(frozen=True, eq=False)
class _Laid:
    """A piece of track as it is drawn: the piece, its centre line through its cell in the
    plane as a row of x and a row of y, how far to its left each of its tracks lies at each
    point of that line, in cells, the side its station's platform is on if it runs through
    a station, whether it branches off other track at each of its ends, how far along that line
    from each end its track stops short of it, in cells, and whether as nothing joins it there,
    its bed rounded off and a stop across it."""

    piece: Track
    line: FloatArray
    sides: list[list[float]]
    platform: Point | None = None
    forks: tuple[bool, bool] = (False, False)
    short: tuple[float, float] = (0.0, 0.0)
    ended: tuple[bool, bool] = (False, False)


@dataclass(frozen=True, eq=False)
class _Ribbons:
    """A piece's track as the graphics card draws it (railroads.ui.pixel.track_ribbons), each part
    blocks of triangles in art pixels of the picture, in the order they are drawn: the sides of
    its ballast with the ground strewn at their foot, those of its rounded ends, the ballast
    filling the gaps between its tracks, the flat tops of its ballast and its rounded ends, its
    sleepers, the shadows of its rails, the roads crossing it and what lies between its rails
    there, and its rails."""

    banks: list[FloatArray]
    rounded_sides: list[FloatArray]
    fills: list[FloatArray]
    beds: list[FloatArray]
    rounded_tops: list[FloatArray]
    sleepers: list[FloatArray]
    shades: list[FloatArray]
    roadways: list[FloatArray]
    paved: list[FloatArray]
    rails: list[FloatArray]
    riding: list[track_ribbons.Lane]
    plans: list[track_ribbons.Sleepered]
    lying: list[track_ribbons.Lane]
    ends: tuple[bool, bool]


def is_guided(laid: _Laid) -> bool:
    """Whether a maglev guideway shows over a piece of track as it is drawn."""
    return laid.piece.maglev and laid.piece.bed != TrackBed.TUNNEL


class Layer(Enum):
    """What of the track is drawn: all of it; all but the maglev guideways, only their shadows on
    the ground; or the guideways alone, which run high over the ground and so are drawn over what
    stands behind them (Scenery.before_guideways)."""

    ALL = auto()
    GROUND = auto()
    GUIDEWAYS = auto()


# How many pieces of track TrackArt.beds_steps lays out in a step.
BEDS_STEP = 300


class TrackArt:
    """Draws the track of one map's constructions in the pixel map's projection."""

    def __init__(
        self,
        tile_map: TileMap,
        constructions: Constructions,
        projection: PixelProjection,
        elevation: Elevation | None = None,
        planned: tuple[Track, ...] = (),
        guided: bool = False,
        station_levels: Mapping[Cell, int] | None = None,
        turns: Mapping[Cell, tuple[int, int]] | None = None,
    ) -> None:
        self.tile_map = tile_map
        self.constructions = constructions
        self.projection = projection
        self.elevation = elevation
        # Each station's level (railroads.sim.railway), which picks what its island platforms
        # are built of (ISLAND_LOOKS).
        self.station_levels: Mapping[Cell, int] = {} if station_levels is None else station_levels
        # The stations that planned track turns, each with the ends it turns to (Route.turns).
        self._turns: Mapping[Cell, tuple[int, int]] = {} if turns is None else turns
        # Whether this art lays out the maglev guideways alone, each as track of its own
        # (guideway_of), with no rails under them: what maglevs ride on.
        self.guided = guided
        self._guideways: TrackArt | None = None
        # The art of the track as built, where this one lays out track planned among it.
        self._built: TrackArt | None = None
        # How each piece of track opens up or shifts at its ends (`_ends`), each piece as it is
        # drawn (`_laid`), and where the points of its line land in the picture and how far they
        # are lifted, kept until track or stations change, and the last three for no more than
        # PIECES_KEPT pieces.
        self._shapes: dict[Track, tuple[list[float], list[float]]] = {}
        self._turnout_lanes: dict[Track, tuple[FloatArray, list[FloatArray]]] = {}
        self._branches: dict[tuple[Track, int], list[list[float]] | None] = {}
        self._profiles: dict[
            Track, tuple[list[float], float, tuple[list[float], list[float]]] | None
        ] = {}
        self._rises: dict[Track, Rise] = {}
        self._laid_pieces: dict[tuple[Track, Point | None], tuple[int, _Laid]] = {}
        self._placed: dict[tuple[Track, Point | None], FloatArray] = {}
        # Where the sleepers of each piece lie, and each piece as the graphics card draws it.
        self._frames: dict[tuple[Track, Point | None], list] = {}
        self._plans: dict[tuple[Track, Point | None], list[track_ribbons.Sleepered]] = {}
        self._ribbons_kept: dict[tuple, tuple[int, _Ribbons]] = {}
        self._lifts: dict[tuple[Track, Point | None], FloatArray] = {}
        self._shapes_version = -1
        self._grades = -1
        # The middle of each cell in the picture, and the steps to the cells track leaves
        # each cell for, which never change.
        self._centres: dict[Cell, tuple[float, float]] = {}
        self._steps = tile_map.grid.track_steps()
        # What lies between the rails where a town's road crosses the track, by the cell and the
        # point the track leaves it by (railroads.ui.pixel.crossings.Crossings.paved).
        self.paved: Mapping[tuple[Cell, int], Paving] = {}
        self._planned: dict[Cell, list[Track]] = {}
        for piece in planned:
            self._planned.setdefault(piece.cell, []).append(piece)

    def _keep_current(self) -> None:
        """Forgets what was kept about pieces of track before track or stations last changed,
        and how far they lift before the ground was last graded for track."""
        now = self.constructions.railway_version
        if self._shapes_version != now:
            changed = self.constructions.railway_changed_since(self._shapes_version)
            if changed is None:
                self._shapes.clear()
                self._turnout_lanes.clear()
                self._branches.clear()
                self._profiles.clear()
                self._rises.clear()
                self._forget_laid()
            else:
                self._forget_round(changed, now)
            self._shapes_version = now
        grades = 0 if self.elevation is None else self.elevation.grades
        if grades != self._grades:
            self._lifts.clear()
            self._ribbons_kept.clear()
            self._grades = grades

    def _forget_round(self, changed: set[Cell], now: int) -> None:
        """Forgets what was kept about the pieces of track within CHANGE_REACH cells of the
        cells where track or stations changed, all a piece's look depends on, and keeps the
        rest for the railway as it is now: laying a few pieces leaves the thousands elsewhere
        as they were."""
        grid = self.tile_map.grid
        near = {cell for each in changed for cell in grid.within(each, CHANGE_REACH)}
        for kept in (self._shapes, self._turnout_lanes, self._profiles, self._rises):
            for piece in list(kept):
                if piece.cell in near:
                    kept.pop(piece, None)
        for piece, point in list(self._branches):
            if piece.cell in near:
                self._branches.pop((piece, point), None)
        for kept in (self._placed, self._lifts, self._frames, self._plans):
            for piece, platform in list(kept):
                if piece.cell in near:
                    kept.pop((piece, platform), None)
        for key in list(self._ribbons_kept):
            if key[0].cell in near:
                self._ribbons_kept.pop(key, None)
        for (piece, platform), (_, laid) in list(self._laid_pieces.items()):
            if piece.cell in near:
                self._laid_pieces.pop((piece, platform), None)
            else:
                self._laid_pieces[piece, platform] = (now, laid)

    def beds(self) -> list[FloatArray]:
        """The middle line through the plane of all track laid on the ground, through stations
        too, as a row of x and a row of y each, for the ground to be graded under
        (Elevation.grade)."""
        return finish(self.beds_steps())

    def beds_steps(self) -> Steps[list[FloatArray]]:
        """beds a part at a time: a step ends after each BEDS_STEP pieces, which takes long for
        a big railway laid out for the first time, as a game loads."""
        laid = []
        for index, piece in enumerate(self.constructions.track(), start=1):
            if piece.bed == TrackBed.GROUND:
                laid.append(self._laid(piece))
            if index % BEDS_STEP == 0:
                yield
        for cell in self.constructions.every_station_cell():
            piece = self.station_piece(cell)
            laid.append(self._laid(piece, station_side(self.projection, self._steps, piece.ends)))
        return [each.line for each in laid]

    def _forget_laid(self) -> None:
        """Forgets the pieces laid out, where they land in the picture and how far they lift."""
        self._laid_pieces.clear()
        self._placed.clear()
        self._frames.clear()
        self._plans.clear()
        self._ribbons_kept.clear()
        self._lifts.clear()

    def planning(
        self, pieces: list[Track], turns: Mapping[Cell, tuple[int, int]] | None = None
    ) -> TrackArt:
        """Track art that draws track as it will be once these pieces are laid, each in place
        of built track between the same two points of its cell, so planned double track widens
        and narrows by the planned track round it rather than by what is built there now, and
        runs on into the stations it turns, lying as they will (`turns`, Route.turns)."""
        art = TrackArt(
            self.tile_map,
            self.constructions,
            self.projection,
            self.elevation,
            tuple(pieces),
            station_levels=self.station_levels,
            turns=turns,
        )
        art._built = self
        return art

    def guideways(self) -> TrackArt:
        """Track art laying out the maglev guideways alone, each as track of its own with no
        rails under it, single or double however many tracks the rails have: their beams, and
        the maglevs riding them, keep to its tracks."""
        if self._guideways is None:
            self._guideways = TrackArt(
                self.tile_map,
                self.constructions,
                self.projection,
                self.elevation,
                tuple(piece for planned in self._planned.values() for piece in planned),
                guided=True,
                turns=self._turns,
            )
        self._guideways.elevation = self.elevation
        return self._guideways

    def track_at(self, cell: Cell) -> list[Track]:
        """The track in the cell as this art lays it out: as planned where it is, and of the
        guideways alone their guideways."""
        return self._track_at(cell)

    def _track_at(self, cell: Cell) -> list[Track]:
        pieces = list(self.constructions.track_at(cell))
        planned = self._planned.get(cell)
        if planned:
            ends = {piece.ends for piece in planned}
            pieces = [piece for piece in pieces if piece.ends not in ends] + planned
        if self.guided:
            return [guideway_of(piece) for piece in pieces if piece.maglev]
        return pieces

    def layer(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        resolution: int = 1,
        stations: bool = True,
        layer: Layer = Layer.ALL,
    ) -> FloatArray:
        """These pieces of track, and with `stations` the track through stations, as RGBA
        pixels from 0 to 1 over the art pixels from `left`, `top` across `width` by `height`,
        `resolution` pixels for each art pixel, lying flat on the picture of the ground. It is
        drawn layer by layer, banks, then beds, then sleepers, then rails, so the pieces meeting
        in a cell make one junction or crossing. Double track is two tracks side by side that
        close up where they run into single track."""
        return self._draw(pieces, left, top, width, height, resolution, stations, False, layer)[0]

    def lifted(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        resolution: int = 1,
        stations: bool = True,
        layer: Layer = Layer.ALL,
    ) -> tuple[FloatArray, FloatArray]:
        """The same track as `layer`, each point of it lifted with the ground there, and how
        many art pixels the track in each pixel is lifted."""
        return self._draw(pieces, left, top, width, height, resolution, stations, True, layer)

    def _draw(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        resolution: int,
        stations: bool,
        lifted: bool,
        layer: Layer,
    ) -> tuple[FloatArray, FloatArray]:
        k = resolution
        smoothing = SMOOTHING.get(k, 1)
        s = k * smoothing
        laid = self._laid_near(pieces, left, top, width, height, stations, lifted)
        if layer is Layer.GUIDEWAYS:
            laid = [each for each in laid if each.piece.maglev]
        if not laid:
            empty = np.zeros((height * k, width * k, 4), dtype=np.float32)
            return empty, np.zeros((height * k, width * k), dtype=np.float32)
        size = (width * s, height * s)
        picture = Image.new("RGBA", size, (0, 0, 0, 0))
        shadow = Image.new("L", size, 0)
        heights = Image.new("F", size, 0.0)
        paint, shade, measure = (
            _Picture(picture, left, top),
            ImageDraw.Draw(shadow),
            ImageDraw.Draw(heights),
        )
        self._lay_out(paint, shade, measure, laid, left, top, s, smoothing, lifted, layer)
        return _averaged(picture, shadow, smoothing), _highest(heights, smoothing)

    def shapes(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        scale: int,
        quality: int,
        lifted: bool,
        stations: bool = True,
        blown: bool = False,
    ) -> TrackShapes | None:
        """The same track as `layer`, or as `lifted` with `lifted`, as triangles for the graphics
        card to draw (TrackShapes), laid out `scale` pixels to an art pixel and `quality` times
        finer still, to be averaged down as the CPU averages its picture, and with `blown` to be
        blown up smoothly after; None if no track lies near."""
        laid = self._laid_near(pieces, left, top, width, height, stations, lifted)
        if not laid:
            return None
        s = scale * quality
        shapes = _Recorder(s, left, top)
        rest = (left, top, s, quality, lifted)
        self._lay_out(shapes, shapes.shadow, shapes.heights, laid, *rest, Layer.GROUND, True, blown)
        shapes.start_guideways()
        guided = [each for each in laid if each.piece.maglev]
        self._lay_out(
            shapes, shapes.shadow, _Nothing(), guided, *rest, Layer.GUIDEWAYS, True, blown
        )
        return shapes.shapes(scale, quality)

    def _laid_near(
        self,
        pieces: list[Track],
        left: int,
        top: int,
        width: int,
        height: int,
        stations: bool,
        lifted: bool,
    ) -> list[_Laid]:
        """The pieces, and with `stations` the track through stations, that can show over the
        art pixels from `left`, `top` across `width` by `height`."""
        reach = PIXEL_CELL_WIDTH * 2
        below = MOST_LIFT if lifted else 0
        near = (left - reach, top - reach, left + width + reach, top + height + reach + below)
        laid = [self._laid(piece) for piece in pieces if self._near(piece.cell, near)]
        if stations:
            laid += self._through_stations(near)
        if self._built is not None:
            laid += self._running_on(self._built, pieces)
        return laid

    def _running_on(self, built: TrackArt, pieces: list[Track]) -> list[_Laid]:
        """The stretches of track that ends now (`built`) but will run on once these planned
        pieces are laid: from before its stop up to where they join it."""
        grid, stations = self.tile_map.grid, self.constructions.station_at
        planned = {(piece.cell, piece.ends) for piece in pieces}
        joined = {grid.track_exit(piece.cell, point) for piece in pieces for point in piece.ends}
        found = []
        for cell, point in joined:
            if not grid.contains(*cell):
                continue
            if stations(cell) is not None:
                piece = built.station_piece(cell)
                side = station_side(self.projection, self._steps, piece.ends)
                there = [built._laid(piece, side)]
            else:
                kept = [each for each in built.track_at(cell) if (cell, each.ends) not in planned]
                there = [built._laid(each) for each in kept]
            for laid in there:
                for end, at in enumerate(laid.piece.ends):
                    if at != point or not laid.ended[end]:
                        continue
                    run = _plan_lengths(laid)[-1] - laid.short[end] - STOP_ROOM
                    short = (run, 0.0) if end else (0.0, run)
                    found.append(replace(laid, short=short, ended=(False, False)))
        return found

    def _lay_out(
        self,
        paint: Paint,
        shade: Canvas,
        measure: Canvas,
        laid: list[_Laid],
        left: int,
        top: int,
        s: int,
        smoothing: int,
        lifted: bool,
        layer: Layer,
        card: bool = False,
        blown: bool = False,
    ) -> None:
        """Draws the laid pieces `s` pixels to an art pixel from (`left`, `top`): the track with
        `paint`, its shadow with `shade` and, raised, how far each stretch is lifted with
        `measure`, or only the `layer` of it asked for; `smoothing` pixels make one shown. Rails
        are as wide as the look says, but
        never narrower than a pixel shown unless drawn for the graphics card (`card`), which
        leaves a rail narrower than a pixel far off to show only as faint as its share of the
        pixel, as everything else drawn finely and shrunk does, and lays the see-through
        shadows of rails and sleepers, which it blends; `blown` if the picture is blown up
        smoothly after."""
        cell = PIXEL_CELL_WIDTH * s
        wide = cell * widened(s / smoothing)
        raise_up = lifted and self.elevation is not None

        def screen(each: _Laid) -> tuple[Path, list[float]]:
            xs, ys = self._placed_line(each)
            lifts = self._lifted_line(each) if raise_up else [0.0] * len(xs)
            flat = [((x - left) * s, (y - top) * s) for x, y in zip(xs, ys, strict=True)]
            return flat, [lift * s for lift in lifts]

        # Everything is laid out flat on the picture and lifted only then, point by point, so
        # tracks keep their sides and widths on the steepest climbs. Bridges and the track
        # climbing to them are lifted further, over the ground under them, which is kept.
        drawn = []
        grounds: dict[int, list[float]] = {}
        for each in laid:
            line, lifts = screen(each)
            rises = self._rise_line(each)
            if rises is not None:
                grounds[id(each)] = lifts
                lifts = [lift + rise * s for lift, rise in zip(lifts, rises, strict=True)]
            lanes = [_offset(line, [side * cell for side in sides]) for sides in each.sides]
            drawn.append((each, line, lanes, lifts))
            if raise_up:
                ground = grounds.get(id(each))
                self._measure(measure, each, line, lanes, lifts, cell, s, ground)
        if layer is not Layer.GUIDEWAYS:
            self._lay_ground(
                *(paint, shade, drawn, grounds, screen),
                *(cell, wide, s, smoothing, card, blown),
            )
        rail = max(1 if card else smoothing, round(LOOK.rail * GAUGE * wide))
        guided = [
            (each.platform is not None, self._beams(each, line, lanes, lifts, cell, wide))
            for each, line, lanes, lifts in drawn
            if is_guided(each)
        ]
        guided.sort(key=lambda item: float(np.mean([y for _, y in item[1].line])))
        if layer is not Layer.GUIDEWAYS:
            for _, beams in guided:
                _shade_guideway(paint, beams, wide, s)
        if layer is Layer.GROUND:
            return
        mouths = [
            portal
            for each, line, lanes, lifts in drawn
            if each.piece.maglev and each.piece.bed == TrackBed.TUNNEL
            for portal in self._portals(each, line, lanes, lifts, cell)
        ]
        # Beams run in before the front of a hood and come out from behind one seen from behind.
        for portal in mouths:
            if not portal.from_behind:
                _lay_portal(paint, portal, portal.stood.hood)
        for held, beams in guided:
            _lay_piers(paint, beams, held, wide, s)
            _lay_guideway(paint, beams, wide, rail, s)
            _end_guideway(paint, beams, wide, s)
        for portal in mouths:
            if portal.from_behind:
                _lay_portal(paint, portal, portal.stood.hood)

    def _lay_ground(
        self,
        paint: Paint,
        shade: Canvas,
        drawn: list[tuple[_Laid, Path, list[Path], list[float]]],
        grounds: dict[int, list[float]],
        screen: Callable[[_Laid], tuple[Path, list[float]]],
        cell: float,
        wide: float,
        s: int,
        smoothing: int,
        card: bool,
        blown: bool,
    ) -> None:
        """Draws the track on the ground and on bridges of the pieces `drawn` (_lay_out), each
        with its line, lanes and lifts on the picture, `screen` putting any other piece there."""
        # Flyovers are drawn after the track they cross, with the track beside them their decks
        # run on over, each deck in one piece over it all.
        is_flyover = self.constructions.is_flyover

        def raised_over(piece: Track) -> bool:
            return is_flyover(piece) or any(self.rise_ends(piece).held)

        under = [item for item in drawn if not raised_over(item[0].piece)]
        over = [item for item in drawn if raised_over(item[0].piece)]
        decks = {
            id(each): self._flyover_deck(each, line, lifts, grounds[id(each)], screen, s)
            for each, line, _, lifts in over
            if is_flyover(each.piece) and id(each) in grounds
        }
        self._lay_level(paint, shade, under, grounds, {}, cell, wide, s, smoothing, card, blown)
        for each, _, lanes, _ in over:
            if id(each) in decks:
                middle, tops, unders = decks[id(each)]
                half = _lane_spread(lanes, cell) * cell + BRIDGE_WIDTH / 2 * wide
                cast = _cast([middle], tops, unders, half)
                paint.polygon(cast, fill=(0, 0, 0, FLYOVER_SHADE))
        self._lay_level(paint, shade, over, grounds, decks, cell, wide, s, smoothing, card, blown)

    def _lay_level(
        self,
        paint: Paint,
        shade: Canvas,
        drawn: list[tuple[_Laid, Path, list[Path], list[float]]],
        grounds: dict[int, list[float]],
        decks: dict[int, _Span],
        cell: float,
        wide: float,
        s: int,
        smoothing: int,
        card: bool,
        blown: bool,
    ) -> None:
        """Draws pieces laid out flat on the picture with how far each point is lifted: the
        shadows of bridges, bridges and the ramps up to them, banks, beds, sleepers, rails,
        the near railings of bridges, tunnel portals and wires. Track on the ground and its
        flyovers are each drawn so, the flyovers after, over the track they cross. `grounds`
        holds how far the ground under each bridge and ramp is lifted, and `decks` the
        decks of flyovers running on over the track beside them (`_flyover_deck`)."""
        ground = [item for item in drawn if item[0].piece.bed != TrackBed.TUNNEL]
        # Only a bridge stands clear of the ground to cast a shadow on it: track on the ground
        # lies on its ballast, which runs out into the grass.
        for each, _, lanes, lifts in ground:
            if each.piece.bed == TrackBed.BRIDGE and not self.constructions.is_flyover(each.piece):
                half = _lane_spread(lanes, cell) * cell + BRIDGE_WIDTH / 2 * wide
                over, low, *along = self._as_far(
                    each, lifts, grounds[id(each)], *lanes, past=PAST_RAILS
                )
                shade.polygon(_cast(along, over, low, half), fill=255)
            elif id(each) in grounds and each.piece.bed == TrackBed.GROUND:
                half = _lane_spread(lanes, cell) * cell + BRIDGE_WIDTH / 2 * wide
                for _, *along in self._ramps(each, lanes, lifts, grounds[id(each)]):
                    shade.polygon(_cast(*along, half), fill=255)
        # What of track on the ground lies on it, rather than on a flyover's deck running on
        # over it, which carries only its sleepers and rails.
        beds = {
            id(each): self._unheld(each, lanes, lifts, grounds.get(id(each), lifts))
            for each, _, lanes, lifts in ground
            if each.piece.bed == TrackBed.GROUND
        }
        parts = _Parts()
        for each, _, lanes, lifts in ground:
            under = grounds.get(id(each))
            if under is None:
                continue
            if each.piece.bed == TrackBed.BRIDGE:
                flyover = self.constructions.is_flyover(each.piece)
                span = decks.get(id(each))
                if span is None:
                    over, low, *along = self._as_far(each, lifts, under, *lanes, past=PAST_RAILS)
                    deck = _Deck(along, over, low, cell, wide, s)
                else:
                    middle, tops, unders = span
                    deck = _Deck(lanes, tops, unders, cell, wide, s, middle)
                _build_bridge(parts, deck, each.piece.bridge, flyover)
            else:
                railed = len(self._track_at(each.piece.cell)) == 1
                for bridge, *along in self._ramps(each, lanes, lifts, under):
                    _build_ramp(parts, _Deck(*along, cell, wide, s), bridge, railed)
        parts.draw(paint, FAR, TOP)
        if isinstance(paint, _Solid):
            for each, line, lanes, lifts in drawn:
                if each.piece.bed == TrackBed.TUNNEL:
                    for portal in self._portals(each, line, lanes, lifts, cell):
                        for shape in portal.hiding():
                            paint.polygon(shape, fill=(0, 0, 0, 255))
            self._wire(paint, self._railed(ground, beds, s), cell, wide, s, smoothing)
        elif isinstance(paint, _Recorder):
            self._lay_ribbons(paint, parts, drawn, ground, beds, cell, wide, s, smoothing)
        else:
            self._lay_flat(paint, parts, drawn, ground, beds, cell, wide, s, smoothing)

    def _lay_ribbons(
        self,
        paint: _Recorder,
        parts: _Parts,
        drawn: list[tuple[_Laid, Path, list[Path], list[float]]],
        ground: list[tuple[_Laid, Path, list[Path], list[float]]],
        beds: dict[int, tuple[list[Path], list[float], list[float]] | None],
        cell: float,
        wide: float,
        s: int,
        smoothing: int,
    ) -> None:
        """Draws the track on the ground and on bridges of the pieces `ground` as the graphics
        card does (railroads.ui.pixel.track_ribbons): the ballast of all of them, rounded off
        where their track ends, then the sleepers of all, the shadows of the rails and the
        rails, so the pieces meeting in a cell make one junction; then the buffer stops, tunnel
        portals and wires; and apart from it all the near sides of bridges (_Recorder.near)."""
        factor = wide / cell
        ribbons = [
            self._ribbons(each, id(each) in beds and beds[id(each)] is not None, factor)
            for each, *_ in ground
            if each.piece.rails
        ]
        origin = (paint.left, paint.top)
        for layer in BALLAST_LAYERS:
            paint.ribbons([block for each in ribbons for block in getattr(each, layer)], origin)
        for each, line, lanes, lifts in ground:
            if each.platform is not None and len(lanes) == 4:
                self._lay_islands(paint, each, line, self._bedded(each, lifts, s), cell, s)
        for layer in RAIL_LAYERS:
            paint.ribbons([block for each in ribbons for block in getattr(each, layer)], origin)
        railed = self._railed(ground, beds, s)
        self._stand_stops(paint, railed, wide)
        parts.draw(paint.near, FRONT, FRONT)
        for each, line, lanes, lifts in drawn:
            if each.piece.bed == TrackBed.TUNNEL:
                for portal in self._portals(each, line, lanes, lifts, cell):
                    _lay_portal(paint, portal, portal.stood.track)
        self._wire(paint, railed, cell, wide, s, smoothing)

    def _lay_flat(
        self,
        paint: Paint,
        parts: _Parts,
        drawn: list[tuple[_Laid, Path, list[Path], list[float]]],
        ground: list[tuple[_Laid, Path, list[Path], list[float]]],
        beds: dict[int, tuple[list[Path], list[float], list[float]] | None],
        cell: float,
        wide: float,
        s: int,
        smoothing: int,
    ) -> None:
        """Draws the same track as _lay_ribbons as flat shapes of its own colours, where no
        graphics card draws it: the ballast, then the sleepers and the rails of all the pieces,
        with what stands on and beside it after."""
        factor = wide / cell
        laid = [
            self._ribbons(each, id(each) in beds and beds[id(each)] is not None, factor)
            for each, *_ in ground
            if each.piece.rails
        ]
        left, top = (paint.left, paint.top) if isinstance(paint, _Picture) else (0, 0)

        def placed(points: FloatArray) -> Path:
            return [((x - left) * s, (y - top) * s) for x, y in points.tolist()]

        shape = track_ribbons.SHAPE
        dirt, side = track_ribbons.FLAT_DIRT, (*track_ribbons.FLAT_SIDE, 255)
        for each in laid:
            for lane in each.lying:
                for way in (-1.0, 1.0):
                    foot = track_ribbons.edge(lane, way * track_ribbons.FLAT_FOOT, lane.ground)
                    out = track_ribbons.edge(lane, way * shape.apron, lane.ground)
                    crest = track_ribbons.edge(lane, way * shape.bank_top, lane.raised)
                    paint.polygon(_Strip(placed(foot) + placed(out)[::-1]), fill=dirt)
                    paint.polygon(_Strip(placed(crest) + placed(foot)[::-1]), fill=side)
        for each in laid:
            for lane in each.lying:
                near = track_ribbons.edge(lane, shape.bank_top, lane.raised)
                far = track_ribbons.edge(lane, -shape.bank_top, lane.raised)
                paint.polygon(
                    _Strip(placed(near) + placed(far)[::-1]), fill=(*track_ribbons.FLAT_TOP, 255)
                )
            for one, other in itertools.pairwise(each.lying):
                near = track_ribbons.edge(one, shape.bank_top, one.raised)
                far = track_ribbons.edge(other, -shape.bank_top, other.raised)
                paint.polygon(
                    _Strip(placed(near) + placed(far)[::-1]), fill=(*track_ribbons.FLAT_TOP, 255)
                )
            for k, part in enumerate(each.rounded_sides):
                paint.polygon(
                    _Strip(placed(track_ribbons.outline(part))), fill=dirt if k % 2 else side
                )
            for part in each.rounded_tops:
                paint.polygon(
                    _Strip(placed(track_ribbons.outline(part))), fill=(*track_ribbons.FLAT_TOP, 255)
                )
        for each, line, lanes, lifts in ground:
            if each.platform is not None and len(lanes) == 4:
                self._lay_islands(paint, each, line, self._bedded(each, lifts, s), cell, s)
        for each in laid:
            for lane, plan in zip(each.riding, each.plans, strict=True):
                for rung in track_ribbons.rungs(lane, plan):
                    paint.polygon(placed(rung), fill=(*track_ribbons.FLAT_SLEEPER, 255))
        for each in laid:
            for road in each.roadways:
                if isinstance(paint, _Picture):
                    paint.bare(_Strip(placed(track_ribbons.outline(road))))
            for between in each.paved:
                made = track_ribbons.FLAT_PAVED[track_ribbons.made_of(between)]
                paint.polygon(_Strip(placed(track_ribbons.outline(between))), fill=(*made, 255))
        head = max(
            smoothing,
            round(shape.rail_head * track_ribbons.METRE * cell * factor),
        )
        foot = max(head + 1, round(shape.rail_foot * track_ribbons.METRE * cell * factor))
        for each in laid:
            for lane in each.riding:
                for rail in track_ribbons.rail_lines(lane):
                    paint.line(
                        placed(rail),
                        fill=(*track_ribbons.FLAT_RUST, 255),
                        width=foot,
                        joint="curve",
                    )
        for each in laid:
            for lane in each.riding:
                for rail in track_ribbons.rail_lines(lane):
                    paint.line(
                        placed(rail),
                        fill=(*track_ribbons.FLAT_SHINE, 255),
                        width=head,
                        joint="curve",
                    )
        railed = self._railed(ground, beds, s)
        self._stand_stops(paint, railed, wide)
        parts.draw(paint, FRONT, FRONT)
        for each, line, lanes, lifts in drawn:
            if each.piece.bed == TrackBed.TUNNEL:
                for portal in self._portals(each, line, lanes, lifts, cell):
                    _lay_portal(paint, portal, portal.stood.track)
        self._wire(paint, railed, cell, wide, s, smoothing)

    def _railed(
        self,
        ground: list[tuple[_Laid, Path, list[Path], list[float]]],
        beds: dict[int, tuple[list[Path], list[float], list[float]] | None],
        s: int,
    ) -> list[tuple[_Laid, Path, list[Path], list[float]]]:
        """The pieces with rails, each with its line, lanes and lifts as far as its rails run."""
        return [
            (each, run[0], run[2:], run[1])
            for each, line, lanes, lifts in ground
            if each.piece.rails
            for run in [
                self._as_far(
                    each,
                    line,
                    self._bedded(each, lifts, s) if id(each) in beds else lifts,
                    *lanes,
                )
            ]
        ]

    def _wire(
        self,
        paint: Paint,
        railed: list[tuple[_Laid, Path, list[Path], list[float]]],
        cell: float,
        wide: float,
        s: int,
        smoothing: int,
    ) -> None:
        for each, line, lanes, lifts in railed:
            if each.piece.electric:
                stops = self.wire_stops(each.piece)
                wires = (paint, line, lanes, lifts, (cell, wide), s, smoothing, stops)
                first, second = (self._at_mouth(each.piece, point) for point in each.piece.ends)
                rest = each.platform, self._stopped(each), (first, second)
                self._hang_wires(*wires, *rest)

    def _at_mouth(self, piece: Track, point: int) -> bool:
        """Whether a piece on the ground runs into a tunnel at this end."""
        beyond, entry = self.tile_map.grid.track_exit(piece.cell, point)
        return piece.bed != TrackBed.TUNNEL and any(
            other.bed == TrackBed.TUNNEL and entry in other.ends for other in self._track_at(beyond)
        )

    def _ribbons(self, laid: _Laid, bedded: bool, factor: float) -> _Ribbons:
        """A piece's track as the graphics card draws it, in art pixels of the picture, its
        metres `factor` times as long as track's own (widened), lifted with the ground if the
        art is: on a bed of ballast if `bedded`, its sleepers laid as _sleeper_plan says."""
        self._keep_current()
        paved = tuple(self.paved.get((laid.piece.cell, point)) for point in laid.piece.ends)
        key = (laid.piece, laid.platform, bedded, round(factor, 4), paved)
        kept = self._ribbons_kept.get(key)
        if kept is not None and kept[0] == self._shapes_version:
            return kept[1]
        xs, ys, lifts = self._raised_line(laid)
        line = list(zip(xs, ys, strict=True))
        cell = float(PIXEL_CELL_WIDTH)
        metre = track_ribbons.METRE * cell * factor
        lanes = [_offset(line, [side * cell for side in sides]) for sides in laid.sides]
        plans = self._sleeper_plan(laid)
        seeds = [_seed(*lane[0]) for lane in lanes]
        rails = self._bedded(laid, lifts, 1) if laid.piece.bed == TrackBed.GROUND else lifts
        series = [
            series
            for lane, plan in zip(lanes, plans, strict=True)
            for series in (lane, plan.along, plan.left, plan.right)
        ]
        raised, low, *cut = self._as_far(laid, rails, lifts, *series)
        riding, planned = [], []
        for k, seed in enumerate(seeds):
            lane, along, left, right = cut[4 * k : 4 * k + 4]
            plan = plans[k]
            riding.append(
                track_ribbons.lane(
                    np.array(lane), np.array(raised), np.array(low), metre, np.array(along), seed
                )
            )
            planned.append(
                track_ribbons.Sleepered(np.array(along), np.array(left), np.array(right), plan.kept)
            )
        lying: list[track_ribbons.Lane] = []
        ends = (False, False)
        if bedded:
            held = self.rise_ends(laid.piece).decked
            lengths = _plan_lengths(laid)
            start = max(held[0] * lengths[-1], laid.short[0])
            stop = lengths[-1] - max(held[1] * lengths[-1], laid.short[1])
            alongs = [plan.along.tolist() for plan in plans]
            low, *rest = _between(lengths, start, stop, lifts, *alongs, *lanes)
            top = [lift + BED_HEIGHT for lift in low]
            lying = [
                track_ribbons.lane(
                    np.array(lane), np.array(top), np.array(low), metre, np.array(along), seed
                )
                for lane, along, seed in zip(
                    rest[len(lanes) :], rest[: len(lanes)], seeds, strict=True
                )
            ]
            ends = (laid.ended[0] and not held[0], laid.ended[1] and not held[1])
        rounded = [
            part
            for each in lying
            for end, forward in zip(ends, (False, True), strict=True)
            if end
            for part in track_ribbons.rounded(each, forward)
        ]
        crossed = [
            track_ribbons.crossing(riding, planned, end == 1, one.back, one.made)
            for end, one in enumerate(paved)
            if one is not None
        ]
        made = _Ribbons(
            track_ribbons.banks(lying),
            [part for k, part in enumerate(rounded) if k % 3 < 2],
            [track_ribbons.between(a, b) for a, b in itertools.pairwise(lying)],
            track_ribbons.beds(lying),
            [part for k, part in enumerate(rounded) if k % 3 == 2],
            track_ribbons.sleepers(riding, planned),
            track_ribbons.rail_shades(riding),
            [part for roads, _ in crossed for part in roads],
            [part for _, between in crossed for part in between],
            track_ribbons.rails(riding),
            riding,
            planned,
            lying,
            ends,
        )
        # Whether the piece is lifted alike all along, which the shader needs to know of each vertex.
        flat = float(max(lifts) - min(lifts) < LIFTED_ALIKE)
        for layer in BALLAST_LAYERS + RAIL_LAYERS:
            for part in getattr(made, layer):
                part[:, 4] = flat
        if len(self._ribbons_kept) >= PIECES_KEPT:
            self._ribbons_kept.clear()
        self._ribbons_kept[key] = (self._shapes_version, made)
        return made

    def _sleeper_plan(self, laid: _Laid) -> list[track_ribbons.Sleepered]:
        """Where the sleepers under each track of a laid piece lie (track_ribbons.Sleepered):
        square to it, but where it turns out of other track at an end it shares with it, square
        to the way in, so its sleepers and the other's make one long timber under both; left out
        where it crosses the sleepers of track laid before it in its cell, and on a track crossing
        over to another of the piece, once it is on it."""
        self._keep_current()
        key = (laid.piece, laid.platform)
        kept = self._plans.get(key)
        if kept is not None:
            return kept
        frames = self._sleeper_frames(laid)
        before = []
        if laid.platform is None:
            mine = self._cell_order(laid.piece)
            before = [
                frame
                for other in self._track_at(laid.piece.cell)
                if self._cell_order(other) < mine and other.rails
                for frame in self._sleeper_frames(self._laid(other))
            ]
        width = int(laid.piece.width)
        plans = []
        for index, (ground, along, left, right, ways) in enumerate(frames):
            out = [
                stretch
                for other, _, _, _, other_ways in before
                for stretch in track_ribbons.crossed(ground, along, ways, other, other_ways)
            ]
            onto = [frame[0] for k, frame in enumerate(frames[:width]) if k != index]
            if any(laid.forks) and index >= width and onto:
                on = np.min([np.hypot(*(ground - other).T) for other in onto], axis=0) < 0.3
                if on.any():
                    if laid.forks[0]:
                        out.append((float(along[int(np.argmax(on))]), float(along[-1])))
                    else:
                        out.append((0.0, float(along[len(on) - 1 - int(np.argmax(on[::-1]))])))
            count = float(along[-1])
            plans.append(
                track_ribbons.Sleepered(along, left, right, track_ribbons.stretches(count, out))
            )
        self._plans[key] = plans
        return plans

    def _cell_order(self, piece: Track) -> tuple[float, int, tuple[int, int]]:
        """Which of the pieces in a cell is laid first, whose sleepers lie whole where others
        cross them: the straightest, the widest of those."""
        return self.tile_map.grid.track_turn(*piece.ends), -int(piece.width), piece.ends

    def _sleeper_frames(
        self, laid: _Laid
    ) -> list[tuple[FloatArray, FloatArray, FloatArray, FloatArray, FloatArray]]:
        """For each track of a laid piece: its middle on the ground in metres, how many sleepers
        along it each point lies and the left and the right end of the sleeper through it
        (track_ribbons.askew), and which way that sleeper lies."""
        key = (laid.piece, laid.platform)
        kept = self._frames.get(key)
        if kept is not None:
            return kept
        matrix = self.projection.matrix
        to_metres = 1 / (track_ribbons.METRE * PIXEL_CELL_WIDTH)
        line = (matrix @ laid.line).T * (1.0, 1 / TILT) * to_metres
        out = track_ribbons.mitres(line)
        piece = laid.piece
        shared = []
        if laid.platform is None:
            grid = self.tile_map.grid
            turn = grid.track_turn(*piece.ends)
            for end, point in enumerate(piece.ends):
                others = [
                    other
                    for other in self._track_at(piece.cell)
                    if other != piece and point in other.ends and other.rails
                ]
                if not others:
                    continue
                straightest = min(others, key=lambda other: grid.track_turn(*other.ends))
                least = grid.track_turn(*straightest.ends)
                if least > turn + 1e-6:
                    continue
                ground = (matrix @ self._laid(straightest).line).T * (1.0, 1 / TILT) * to_metres
                far = float(track_ribbons.lengths(ground)[-1])
                shared.append((end, far / track_ribbons.sleeper_count(far)))
        frames = []
        for sides in laid.sides:
            ground = line + out * (np.array(sides) / track_ribbons.METRE)[:, None]
            along, count = track_ribbons.laid_along(ground)
            left, right = track_ribbons.askew(ground, along, count, shared)
            ways = track_ribbons.rung_ways(ground, left, right, along)
            frames.append((ground, along, left, right, ways))
        self._frames[key] = frames
        return frames

    def _flyover_deck(
        self,
        laid: _Laid,
        line: Path,
        lifts: list[float],
        ground: list[float],
        screen: Callable[[_Laid], tuple[Path, list[float]]],
        s: int,
    ) -> _Span:
        """A flyover's deck on the picture, from its centre line, how far each point of it is
        lifted and the ground under it: running on at each end over the stretch of the track
        beside it it holds up (FLYOVER_HOLD), laid out with
        `screen` as the flyover was."""
        middle, tops, unders = (
            list(each) for each in self._as_far(laid, line, lifts, ground, past=PAST_RAILS)
        )
        grid = self.tile_map.grid
        for end, point in enumerate(laid.piece.ends):
            _, entry = grid.track_exit(laid.piece.cell, point)
            for other in self._joined_at(laid.piece, point):
                at = other.ends.index(entry)
                held = self.rise_ends(other).held[at]
                if other.bed == TrackBed.BRIDGE or not held:
                    continue
                beside = self._laid(other)
                flat, low = screen(beside)
                rises = self._rise_line(beside) or [0.0] * len(low)
                high = [lift + rise * s for lift, rise in zip(low, rises, strict=True)]
                lengths = _plan_lengths(beside)
                reach = held * lengths[-1]
                start, stop = (0.0, reach) if at == 0 else (lengths[-1] - reach, lengths[-1])
                path, up, down = _between(lengths, start, stop, flat, high, low)
                if at == 1:
                    path, up, down = path[::-1], up[::-1], down[::-1]
                if end == 0:
                    middle = path[:0:-1] + middle
                    tops, unders = up[:0:-1] + tops, down[:0:-1] + unders
                else:
                    middle, tops, unders = middle + path[1:], tops + up[1:], unders + down[1:]
                break
        return middle, tops, unders

    def _ramps(
        self, laid: _Laid, lanes: list[Path], lifts: list[float], ground: list[float]
    ) -> list[tuple[Bridge, list[Path], list[float], list[float]]]:
        """The stretches of a piece of track on the ground that climb to a bridge on a deck of
        their own (Rise.decked), past what a flyover's deck carries: the kind of the bridge, the
        lanes, how far each of their points is lifted and the ground under it, from the bridge
        down."""
        rise, total = self.rise_ends(laid.piece), _plan_lengths(laid)[-1]
        found = []
        for end, point in enumerate(laid.piece.ends):
            joined = self._joined_at(laid.piece, point)
            kinds = [each.bridge for each in joined if each.bed == TrackBed.BRIDGE]
            if not kinds or (end and rise.first):
                continue
            first, last = rise.held[end] * total, rise.decked[end] * total
            if rise.first and rise.second:
                last -= rise.held[1] * total
            if last <= first:
                continue
            start, stop = (total - last, total - first) if end else (first, last)
            series = _between(_plan_lengths(laid), start, stop, lifts, ground, *lanes)
            tops, unders, *along = [each[::-1] for each in series] if end else series
            found.append((kinds[0], along, tops, unders))
        return found

    def _unheld(
        self, laid: _Laid, lanes: list[Path], lifts: list[float], ground: list[float]
    ) -> tuple[list[Path], list[float], list[float]] | None:
        """The stretch of a piece of track on the ground no flyover's deck runs on over
        (FLYOVER_HOLD), as far as its track runs (_Laid.short): its lanes, how far each of their
        points is lifted and the ground under it; None where a deck runs on over all of it."""
        held = self.rise_ends(laid.piece).decked
        if not any(held) and not any(laid.short):
            return lanes, lifts, ground
        lengths = _plan_lengths(laid)
        start = max(held[0] * lengths[-1], laid.short[0])
        stop = lengths[-1] - max(held[1] * lengths[-1], laid.short[1])
        if stop <= start:
            return None
        cut = _between(lengths, start, stop, lifts, ground, *lanes)
        return cut[2:], cut[0], cut[1]

    @staticmethod
    def _as_far[T: (float, Point)](
        laid: _Laid, *series: list[T], past: float = 0.0
    ) -> list[list[T]]:
        """Each series of values at the points of a piece's line cut to as far as its track runs
        (_Laid.short), or `past` cells further."""
        if not any(laid.short):
            return list(series)
        lengths = _plan_lengths(laid)
        first, last = (max(0.0, short - past) if short else 0.0 for short in laid.short)
        return _between(lengths, first, lengths[-1] - last, *series)

    def _stand_stops(
        self,
        paint: Paint,
        railed: list[tuple[_Laid, Path, list[Path], list[float]]],
        wide: float,
    ) -> None:
        """The buffer stops across the rails where track ends, one on each of its tracks, back to
        front; where several pieces end at one point of their cell only on the widest, the
        straightest of those."""
        found: dict[tuple[Cell, int], tuple[tuple[int, float], list[tuple[Path, list[float]]]]] = {}
        for each, _, lanes, lifts in railed:
            piece = each.piece
            rank = -int(piece.width), self.tile_map.grid.track_turn(*piece.ends)
            stopped = self._stopped(each)
            for end, point in enumerate(piece.ends):
                key = piece.cell, point
                if stopped[end] and (key not in found or rank < found[key][0]):
                    own = lanes[: int(piece.width)]
                    found[key] = rank, _running_out(each, own, lifts, end)
        metre = GAUGE * wide / STOP_GAUGE
        stops = [
            (lane, lifts, self._stop_look(cell))
            for (cell, _), (_, ends) in found.items()
            for lane, lifts in ends
        ]
        for lane, lifts, look in sorted(stops, key=lambda stop: stop[0][-1][1]):
            stop = track_ends.stood(look, *_way_out(lane, track_ends.LONGEST * metre))
            _lay_stop(paint, stop, lane, lifts, metre)

    def _bedded(self, laid: _Laid, lifts: list[float], s: int) -> list[float]:
        """How far each point of a piece of track on the ground is lifted with BED_HEIGHT added
        where it lies on its bed, `s` pixels to an art pixel: not where a flyover's deck runs on
        over it (_unheld)."""
        held = self.rise_ends(laid.piece).decked
        lengths = _plan_lengths(laid)
        start, stop = held[0] * lengths[-1], (1.0 - held[1]) * lengths[-1]
        return [
            lift + (BED_HEIGHT * s if start <= along <= stop else 0.0)
            for lift, along in zip(lifts, lengths, strict=True)
        ]

    def bed_at(self, piece: Track, share: float) -> float:
        """How many art pixels over the ground, or over a bridge's deck, the tops of the rails
        stand `share` of the way along the piece from its first end, which trains run on:
        RAIL_TOP over the sleepers, and BED_HEIGHT more where they lie on a bed of ballast
        (_bedded)."""
        if piece.bed == TrackBed.TUNNEL:
            return 0.0
        if not piece.rails:
            return MAGLEV_RIDE if piece.bed == TrackBed.GROUND else 0.0
        if piece.bed != TrackBed.GROUND:
            return RAIL_TOP
        held = self.rise_ends(piece).decked
        return RAIL_TOP + (BED_HEIGHT if held[0] <= share <= 1.0 - held[1] else 0.0)

    def _measure(
        self,
        measure: Canvas,
        laid: _Laid,
        line: Path,
        lanes: list[Path],
        lifts: list[float],
        cell: float,
        s: int,
        ground: list[float] | None = None,
    ) -> None:
        """Marks how far each stretch of the piece is lifted, in art pixels, over every pixel it
        can cover, masts and wires too; of a tunnel only its portals; of a bridge or the
        ramp up to one, lifted over the `ground` under it, all it covers from the ground
        up, each pixel by how high it stands over the ground there."""
        if laid.piece.bed == TrackBed.TUNNEL:
            for portal in self._portals(laid, line, lanes, lifts, cell):
                _measure_portal(measure, portal, s)
            return
        widest = max(STREWN, max(BANK, BRIDGE_WIDTH) / 2)
        half = (widest + _lane_spread(lanes, cell) + SHADOW_REACH) * cell
        rises: tuple[float, ...] = (0, (MAST_HEIGHT + 1) * s) if laid.piece.electric else (0,)
        if laid.piece.maglev:
            rises = (*rises, GUIDEWAY_LIFT / 2 * s, GUIDEWAY_LIFT * s)
        if laid.piece.electric:
            half += MAST_SIDE * cell
        if any(laid.ended) or laid.piece.maglev:
            metre = GAUGE / STOP_GAUGE * cell
            tall = track_ends.TALLEST * track_ends.RISE * metre
            rises = (*rises, *(rise + tall for rise in rises))
        if ground is not None:
            half *= 1 + BATTER
            heights = range(-math.ceil(FLYOVER_RISE), 1)
            rises = tuple(sorted({*rises, *(height * s for height in heights)}))
        # Each stretch between two points of the line is marked on its own, with its own lift,
        # between the sides of the whole line moved out, so the stretches of a bend meet with no
        # gap between them through which raised ground could show over the track.
        left, right = _offset(line, half), _offset(line, -half)
        for rise in rises:
            if rise >= 0 or ground is None:
                tops, marked = [lift + rise for lift in lifts], lifts
            else:
                tops = [max(low, lift + rise) for low, lift in zip(ground, lifts, strict=True)]
                marked = tops
            near, far = _raised(left, tops), _raised(right, tops)
            for k in range(len(line) - 1):
                stretch = _Strip([near[k], near[k + 1], far[k + 1], far[k]])
                measure.polygon(stretch, fill=(marked[k] + marked[k + 1]) / 2 / s)

    def _near(self, cell: Cell, near: tuple[int, int, int, int]) -> bool:
        centre = self._centres.get(cell)
        if centre is None:
            px, py = self.projection.to_pixels(*self.tile_map.grid.center(*cell))
            centre = self._centres[cell] = (float(px), float(py))
        return near[0] < centre[0] < near[2] and near[1] < centre[1] < near[3]

    def _laid(self, piece: Track, platform: Point | None = None) -> _Laid:
        self._keep_current()
        # Each piece is kept with the railway it was laid out for, so one laid out while the
        # railway changed, as the painter's thread can, is laid out again.
        version = self._shapes_version
        kept = self._laid_pieces.get((piece, platform))
        if kept is not None and kept[0] == version:
            return kept[1]
        line = self._centre_line(piece)
        sides = self._sides(piece, line)
        forks = tuple(self._branch_lanes(piece, point) is not None for point in piece.ends)
        plane = np.array([[x for x, _ in line], [y for _, y in line]])
        short = tuple(
            self._short_by(piece, point, max(abs(side[at]) for side in sides))
            for at, point in zip((0, -1), piece.ends, strict=True)
        )
        laid = _Laid(
            *(piece, plane, sides, platform),
            (forks[0], forks[1]),
            (short[0], short[1]),
            (short[0] > 0, short[1] > 0),
        )
        if len(self._laid_pieces) >= PIECES_KEPT:
            self._forget_laid()
        self._laid_pieces[piece, platform] = (version, laid)
        return laid

    def ends_at(self, piece: Track, point: int) -> bool:
        """Whether the piece's track ends at its end `point`, nothing joining it there to run on:
        its rails no other rails and no station's or engine shed's track, or the guideway of a
        piece without rails no other guideway."""
        grid = self.tile_map.grid
        beyond, entry = grid.track_exit(piece.cell, point)
        if not grid.contains(*beyond):
            return True
        if self.constructions.is_stop(beyond):
            return entry not in self._station_ends(beyond)
        return not any(
            entry in other.ends and (other.rails if piece.rails else other.maglev)
            for other in self._track_at(beyond)
        )

    def _short_by(self, piece: Track, point: int, spread: float) -> float:
        """How far from its end `point` the piece's track stops, its outer tracks lying `spread`
        cells from its middle there: nowhere where other track joins it or in a tunnel, else as
        far as the ground strewn beside and past its ballast, rounded off, stays ROAD_CLEAR cells
        in from every edge of its cell, or up to the edge where trains cross over to the platform
        beyond it."""
        if piece.bed == TrackBed.TUNNEL or not self.ends_at(piece, point):
            return 0.0
        if self._crossed_to(piece.cell, point):
            return PAST_RAILS
        return self._out_of_road(point, spread + STREWN) + PAST_RAILS

    def _crossed_to(self, cell: Cell, point: int) -> bool:
        """Whether another platform of the station in a cell lies beside it where its track
        leaves it by `point`: trains cross over to it there (TrackNetwork), so no stop stands in
        their way."""
        main = self.constructions.main_station(cell)
        beyond, _ = self.tile_map.grid.track_exit(cell, point)
        return (
            main is not None
            and beyond in self.tile_map.grid.neighbours(*cell)
            and self.constructions.main_station(beyond) == main
        )

    def _stopped(self, laid: _Laid) -> tuple[bool, bool]:
        """Whether a stop stands at each end of a piece: where its track ends, but for where trains
        cross over to another platform."""
        piece = laid.piece
        first, second = (
            ended and not self._crossed_to(piece.cell, point)
            for ended, point in zip(laid.ended, piece.ends, strict=True)
        )
        return first, second

    def _stop_look(self, cell: Cell) -> str:
        """Which kind of buffer stop (track_ends.STOPS) stands where track ends in a cell: of bent
        rails at a station raised to RAIL_STOPS_FROM or a platform of one, else of old sleepers."""
        main = self.constructions.main_station(cell)
        high = main is not None and self.station_levels.get(main, 1) >= RAIL_STOPS_FROM
        return "rails" if high else "sleepers"

    def _out_of_road(self, point: int, half: float) -> float:
        """How far back from where track leaves its cell by `point` a strip along it `half` cells
        either side of its middle lies ROAD_CLEAR cells in from every edge of the cell."""
        step = self._steps[point] / 2
        long = float(np.hypot(*step))
        ux, uy = (step / long).tolist()
        reach = long
        for nx, ny in self.tile_map.grid.edge_normals().tolist():
            ahead = ux * nx + uy * ny
            if ahead > 1e-6:
                room = 0.5 - ROAD_CLEAR - half * abs(ux * ny - uy * nx)
                reach = min(reach, room / ahead)
        return long - reach

    def _placed_line(self, laid: _Laid) -> tuple[list[float], list[float]]:
        """Where the points of a piece's centre line land in the picture."""
        placed = self._placed.get((laid.piece, laid.platform))
        if placed is None:
            placed = np.stack(self.projection.to_pixels(*laid.line))
            self._placed[laid.piece, laid.platform] = placed
        xs, ys = placed.tolist()
        return xs, ys

    def _lifted_line(self, laid: _Laid) -> list[float]:
        """How many art pixels each point of a piece's centre line is lifted with the ground."""
        lifts = self._lifts.get((laid.piece, laid.platform))
        if lifts is None:
            assert self.elevation is not None
            lifts = self._lifts[laid.piece, laid.platform] = self.elevation.lift(*laid.line)
        return lifts.tolist()

    def _through_stations(self, near: tuple[int, int, int, int]) -> list[_Laid]:
        """The track through each station and added platform near the area, straight between its
        two ends: double where double track comes in, electric where electric track comes in at
        either end, with rails where track with rails comes in and a guideway over them where a
        guideway comes in."""
        laid = []
        for cell in self.constructions.every_station_cell():
            if not self._near(cell, near):
                continue
            piece = self.station_piece(cell)
            laid.append(self._laid(piece, station_side(self.projection, self._steps, piece.ends)))
        return laid

    def station_piece(self, cell: Cell) -> Track:
        """The track drawn through a station, straight between its two ends: double where
        double track comes in, electric where electric track comes in at either end, with rails
        where track with rails comes in and a guideway over them where a guideway comes in."""
        run = self._station_ends(cell)
        joined = [self._joined(cell, point) for point in run]
        electric = any(piece.electric for found in joined for piece in found)
        coming_in = [piece for found in joined for piece in found]
        maglev = any(piece.maglev for piece in coming_in)
        rails = not coming_in or any(piece.rails for piece in coming_in)
        width = max((piece.width for found in joined for piece in found), default=TrackWidth.SINGLE)
        return Track(cell, run, width, TrackBed.GROUND, electric and rails, maglev, rails=rails)

    def _station_ends(self, cell: Cell) -> tuple[int, int]:
        """The two track points the station or engine shed in the cell joins track by, once the
        track planned has turned it."""
        return self._turns.get(cell) or self.constructions.station_ends(cell)

    def _joined(self, cell: Cell, point: int) -> list[Track]:
        """The track that track leaving the cell by this point runs onto, as this art lays it
        out."""
        grid = self.tile_map.grid
        beyond, entry = grid.track_exit(cell, point)
        if not grid.contains(*beyond):
            return []
        return [piece for piece in self._track_at(beyond) if entry in piece.ends]

    def _beams(
        self,
        laid: _Laid,
        line: Path,
        rails: list[Path],
        lifts: list[float],
        cell: float,
        wide: float,
    ) -> _Beams:
        """A laid piece's guideway over its centre line `line`, its tracks `cell` apart, as far as
        it runs: the guideway's own tracks, single or double, laid out as track of their own
        (guideways), whatever the `rails` under them, which its piers straddle."""
        guideways = self.guideways()
        piece = laid.piece
        if laid.platform is not None:
            own = guideways._laid(guideways.station_piece(piece.cell), laid.platform)
        else:
            own = guideways._laid(guideway_of(piece))
        if any(laid.short) and not any(laid.ended):
            # Only a stretch of the piece is drawn (_running_on), of its guideway too.
            own = replace(own, short=laid.short, ended=laid.ended)
        lanes = [_offset(line, [side * cell for side in sides]) for sides in own.sides]
        straddle = 0.0
        if piece.rails:
            straddle = (_lane_spread(rails, cell) + TRACK_BED / 2 + PIER_CLEARANCE) * wide
        line, lifts, *lanes = self._as_far(own, line, lifts, *lanes)
        return _Beams(line, lanes, lifts, own.ended, self._stopped(own), straddle)

    def _raised_line(self, laid: _Laid) -> tuple[list[float], list[float], list[float]]:
        """Where the points of a piece's centre line land in the picture and how many art pixels
        each is lifted, with the ground and over it on a bridge."""
        xs, ys = self._placed_line(laid)
        lifts = self._lifted_line(laid) if self.elevation is not None else [0.0] * len(xs)
        rises = self._rise_line(laid)
        if rises is not None:
            lifts = [lift + rise for lift, rise in zip(lifts, rises, strict=True)]
        return xs, ys, lifts

    def guideway_lines(
        self, pieces: list[Track], left: int, top: int, width: int, height: int
    ) -> list[FloatArray]:
        """The line on the ground under each maglev guideway, of these pieces and through
        stations, that can show over the art pixels from `left`, `top` across `width` by
        `height`: a row of how far across the picture its points lie, one of how far down, and
        one of how many art pixels each is lifted."""
        near = self._laid_near(pieces, left, top, width, height, True, self.elevation is not None)
        return [np.array(self._raised_line(laid)) for laid in near if is_guided(laid)]

    def raised_boxes(
        self, bridges: list[Track], left: int, top: int, width: int, height: int
    ) -> FloatArray:
        """What these bridges and the track climbing to them hide of the art pixels from `left`,
        `top` across `width` by `height`, were the ground level: boxes round each short stretch
        of them, from the ground under its middle up to the top of its railings or truss, a row
        each of how far left, up, right and down it reaches."""
        reach = PIXEL_CELL_WIDTH * 2
        near = (left - reach, top - reach, left + width + reach, top + height + reach + MOST_LIFT)
        boxes = []
        for bridge in bridges:
            if not self._near(bridge.cell, near):
                continue
            climbing = [other for point in bridge.ends for other in self._joined_at(bridge, point)]
            for piece in (bridge, *climbing):
                laid = self._laid(piece)
                x, y = np.array(self._placed_line(laid))
                up = np.array(self._rise_line(laid) or [0.0])
                steel = piece.bed == TrackBed.BRIDGE and piece.bridge == Bridge.STEEL
                up = up + (TRUSS_MIDDLE if steel else PARAPET)
                half = BRIDGE_WIDTH / 2 + track_spread(piece)
                aside, back = half * PIXEL_CELL_WIDTH, half * PIXEL_CELL_WIDTH * TILT
                tops = y - up - back
                boxes.append(
                    np.stack(
                        [
                            np.minimum(x[:-1], x[1:]) - aside,
                            np.minimum(tops[:-1], tops[1:]),
                            np.maximum(x[:-1], x[1:]) + aside,
                            np.maximum(y[:-1], y[1:]),
                        ],
                        axis=-1,
                    )
                )
        return np.concatenate(boxes) if boxes else np.zeros((0, 4))

    def guideway_cover(self, piece: Track, s: float, density: float = 1.0) -> GuidewayCover:
        """A piece's maglev guideway as the map draws it, `s` points to an art pixel from the
        art origin, `density` screen pixels to a point: the beams, their grooves and the
        crossheads under them, the legs of its piers, and the line along the ground the beams
        stand over, without the shadows, for trains passing under it to be drawn under it and
        behind the legs standing in front of them (railroads.ui.pixel.train_layer)."""
        laid = self._laid(piece)
        xs, ys, lifts = self._raised_line(laid)
        line = [(x * s, y * s) for x, y in zip(xs, ys, strict=True)]
        lifts = [lift * s for lift in lifts]
        cell = PIXEL_CELL_WIDTH * s
        wide = cell * widened(s * density)
        rails = [_offset(line, [side * cell for side in sides]) for sides in laid.sides]
        beams = self._beams(laid, line, rails, lifts, cell, wide)
        groove = max(1.0 / density, LOOK.rail * GAUGE * wide)
        cover, ends = _Cover(), _Cover()
        _lay_guideway(cover, beams, wide, groove, s)  # type: ignore[arg-type]
        _end_guideway(ends, beams, wide, s)  # type: ignore[arg-type]
        ground = [(x, y - lift) for (x, y), lift in zip(beams.line, beams.lifts, strict=True)]
        piers = _pier_shapes(beams, False, wide, s)
        heads = [(shape, colour) for shape, colour, foot in piers if foot is None]
        legs = [(shape, colour, foot) for shape, colour, foot in piers if foot is not None]
        strips = (*heads, *cover.strips)
        grooves = tuple(cover.grooves)
        return GuidewayCover(strips, grooves, groove, ground, tuple(legs), tuple(ends.strips))

    def bridge_cover(self, piece: Track, s: float, density: float = 1.0) -> BridgeCover:
        """Where a flyover lies on the map, `s` points to an art pixel from the art origin,
        `density` screen pixels to a point: what of it stands high over the ground, its deck and
        what stands on it, without the piers standing on the ground and its shadow, and the line
        along the ground under it and the track running on from it, for trains passing under it
        to be drawn under it (railroads.ui.pixel.train_layer); or of a tunnel its portals seen from
        behind, for trains running into them."""
        laid = self._laid(piece)
        ground = []
        ramps = [other for point in piece.ends for other in self._joined_at(piece, point)]
        for each in (laid, *(self._laid(ramp) for ramp in ramps)):
            xs, ys = self._placed_line(each)
            lifts = self._lifted_line(each) if self.elevation is not None else [0.0] * len(xs)
            ground += [(x * s, (y - lift) * s) for x, y, lift in zip(xs, ys, lifts, strict=True)]
        solid = _Solid()
        nothing = _Nothing()
        self._lay_out(solid, nothing, nothing, [laid], 0, 0, s, 1 / density, True, Layer.GROUND)  # type: ignore[arg-type]
        half = BRIDGE_WIDTH / 2 * widened(s * density) + track_spread(piece)
        return BridgeCover(np.array(solid.shapes), ground, half * PIXEL_CELL_WIDTH * s)

    def rise_at(self, piece: Track, share: float) -> float:
        """How many art pixels over the ground a piece's track runs `share` of the way along it
        from its first end to its second: on a bridge at its deck's height, and climbing to it
        on the track beside it (`rise_ends`)."""
        return self.rise_ends(piece).at(share)

    def rise_at_edge(self, cell: Cell, at: Point) -> float:
        """How many art pixels over the ground track runs where it leaves a cell through the
        point `at` on its edge, in the plane."""
        cx, cy = (float(v) for v in self.tile_map.grid.center(*cell))
        for piece in self._track_at(cell):
            ends = self.rise_ends(piece)
            for point, rise in zip(piece.ends, (ends.first, ends.second), strict=True):
                step = self._steps[point] / 2
                if math.dist((cx + float(step[0]), cy + float(step[1])), at) < 1e-3:
                    return rise
        return 0.0

    def rise_ends(self, piece: Track) -> Rise:
        """How high a piece's track runs at each of its ends and between them: a bridge at its
        deck's height, BRIDGE_RISE or a flyover's FLYOVER_RISE, the higher where the two meet, but
        where it runs into a station or a tunnel, which it comes down to; track on the ground at
        the deck's height where it runs onto a bridge, so it climbs to it across its cell on a
        ramp, the deck of a flyover running on over FLYOVER_HOLD of it first; anything else on the
        ground. Kept until track or stations change."""
        self._keep_current()
        kept = self._rises.get(piece)
        if kept is None:
            kept = Rise(0.0, 0.0)
            if piece.bed != TrackBed.TUNNEL and self.constructions.station_at(piece.cell) is None:
                (first, held_first), (second, held_second) = (
                    self._rise_end(piece, point) for point in piece.ends
                )
                kept = Rise(first, second, (held_first, held_second))
            self._rises[piece] = kept
        return kept

    def _rise_end(self, piece: Track, point: int) -> tuple[float, float]:
        joined = self._joined_at(piece, point)
        flyover = any(self.constructions.is_flyover(other) for other in (piece, *joined))
        high = FLYOVER_RISE if flyover else BRIDGE_RISE
        if piece.bed != TrackBed.BRIDGE:
            bridged = any(other.bed == TrackBed.BRIDGE for other in joined)
            return (high if bridged else 0.0), (FLYOVER_HOLD if flyover else 0.0)
        if self.ends_at(piece, point):
            return high, 0.0
        up = bool(joined) and all(other.bed != TrackBed.TUNNEL for other in joined)
        return (high if up else 0.0), 0.0

    def _joined_at(self, piece: Track, point: int) -> list[Track]:
        """The track running on from a piece's end at `point` in the cell beyond, but for a
        station's."""
        grid = self.tile_map.grid
        beyond, entry = grid.track_exit(piece.cell, point)
        if not grid.contains(*beyond) or self.constructions.station_at(beyond) is not None:
            return []
        return [other for other in self._track_at(beyond) if entry in other.ends]

    def _rise_line(self, laid: _Laid) -> list[float] | None:
        """How many art pixels over the ground each point of a piece's centre line runs
        (`rise_at`); None for a piece on the ground all along, which no bridge is, even one lying
        level between the stations at both its ends."""
        rise = self.rise_ends(laid.piece)
        if not rise.first and not rise.second and laid.piece.bed != TrackBed.BRIDGE:
            return None
        lengths = _plan_lengths(laid)
        return [rise.at(along / (lengths[-1] or 1.0)) for along in lengths]

    def riding_track(self, piece: Track, forward: bool, lane: int = 0) -> int:
        """Which of the piece's tracks, in the order `_sides_at` lays them out, a train on it
        rides, going from its first end to its second if `forward`: on double track the one on
        its way's side of the centre line, so trains going opposite ways keep to different
        tracks; on quadruple track the inner one that side for `lane` 0, the fast track, and the
        outer one for lane 1, the slow track; on single track the only one."""
        if piece.width == TrackWidth.QUADRUPLE:
            return 2 + lane if forward else 1 - lane
        return 1 if piece.width == TrackWidth.DOUBLE and forward else 0

    def riding_side(self, piece: Track, share: float, forward: bool, lane: int = 0) -> float:
        """How far a train `share` of the way along the piece, from its first end to its
        second, rides to the left of the way it goes (as `_offset` moves a line), in cells: on
        the track riding_track gives, which where single track splits in two to run into both
        tracks of double track it branches off is the one it leaves from."""
        side = self._sides_at(piece, [share])[self.riding_track(piece, forward, lane)][0]
        return side if forward else -side

    def riding_choices(
        self, piece: Track, forward: bool, lane: int = 0
    ) -> tuple[int, list[tuple[int, float]]] | None:
        """Where a piece branches off straighter track in its cell, the end it branches off at
        and every track drawn on it that a train going its way could ride, by its place among
        those `ridden` gives, with how far to the left of the train's way it lies at that end:
        first the one riding_track gives and then those forking into that one from the other
        tracks it branches off. None for a piece that branches off none."""
        point = next((p for p in piece.ends if self._branch_lanes(piece, p) is not None), None)
        if point is None:
            return None
        branch = self._branch_lanes(piece, point)
        assert branch is not None
        mine = self.riding_track(piece, forward, lane)
        joins = list(range(len(branch))) + [k for k, mains in enumerate(branch) for _ in mains[1:]]
        end = 0.0 if point == piece.ends[0] else 1.0
        along, turnouts = self._turnouts(piece)
        sign = 1.0 if forward else -1.0
        choices = [
            (index, sign * float(np.interp(end, along, track)))
            for index, (track, k) in enumerate(zip(turnouts, joins, strict=True))
            if k == mine
        ]
        return point, choices

    def ridden(self, piece: Track, tracks: tuple[int, int]) -> FloatArray:
        """The line along one of the piece's tracks as it is drawn, by its place among those
        `_sides` lays out, from the piece's first end to its second: for each of its points the
        share of the way along the piece it lies at, where in the plane it is, x and y, and how
        many art pixels over the ground the track runs there (rise_at, bed_at), a row each.
        Given two different `tracks` it crosses over from the first at the piece's first end to
        the second at its second."""
        laid = self._laid(piece)
        line = list(zip(*laid.line.tolist(), strict=True))
        lengths = np.array(_lengths(line))
        shares = lengths / (lengths[-1] or 1.0)
        first, second = (np.array(laid.sides[track]) for track in tracks)
        sides = first + (second - first) * shares
        xs, ys = np.array(_moved(line, sides.tolist())).T if sides.any() else laid.line
        rises = [self.rise_at(piece, share) + self.bed_at(piece, share) for share in shares]
        return np.stack([shares, xs, ys, np.array(rises)])

    def _sides(self, piece: Track, line: Path) -> list[list[float]]:
        """How far to the left of the centre line each track of the piece lies at each of its
        points, in cells, with the tracks branching off other track forking into every track
        of it they join (`_sides_at`)."""
        lengths = _lengths(line)
        return self._sides_at(piece, [along / lengths[-1] for along in lengths], forks=True)

    def _sides_at(
        self, piece: Track, shares: list[float], forks: bool = False
    ) -> list[list[float]]:
        """How far to the left of the centre line each track of the piece lies at these shares
        of the way along it from its first end to its second, in cells. Double track has one
        track either side of its centre line, closing up to it at an end that runs into single
        track; quadruple track two either side, the inner pair DOUBLE_SPACING apart and the
        outer ones as far again beyond them, the outer ones closing up onto the inner where it
        runs into double track and all onto the centre line where it runs into single. Round a
        bend they draw further apart towards its middle (BEND_WIDENING). Where the
        piece branches off straighter track in its cell each of its tracks leaves from a track
        of that one going its way (`_branch_lanes`), and with `forks` from each of the others
        going its way too, crossing the tracks between, each turning out of it in one curve
        (`_turnouts`)."""
        profile = self._side_profile(piece)
        if profile is None:
            along, turnouts = self._turnouts(piece)
            kept = turnouts if forks else turnouts[: int(piece.width)]
            return [np.interp(shares, along, lane).tolist() for lane in kept]
        full, opening, (at_start, at_end) = profile
        lanes = []
        for index, middle in enumerate(full):
            sides = []
            for share in shares:
                if share < 0.5:
                    side = at_start[index] + (middle - at_start[index]) * _eased(opening * share)
                elif share > 0.5:
                    side = at_end[index] + (middle - at_end[index]) * _eased(opening * (1 - share))
                else:
                    side = middle
                sides.append(side)
            lanes.append(sides)
        return lanes

    def _side_profile(
        self, piece: Track
    ) -> tuple[list[float], float, tuple[list[float], list[float]]] | None:
        """What `_sides_at` lays a piece's tracks out from where it branches off none: where each
        lies in the middle of the cell, how quickly they open out to there, and where each lies
        at the piece's ends; None for a piece that branches off other track. Kept until track or
        stations change: trains are put on their track by it several times a frame."""
        self._keep_current()
        if piece in self._profiles:
            return self._profiles[piece]
        profile = None
        if not any(self._branch_lanes(piece, point) is not None for point in piece.ends):
            widened = _widened(piece, self.tile_map.grid)
            full = [side * widened for side in _lane_sides(int(piece.width))]
            opening = 2.0
            if piece.width == TrackWidth.QUADRUPLE and self.constructions.station_at(piece.cell):
                half = DOUBLE_SPACING / 2
                full = [-(half + ISLAND_TRACKS), -half, half, half + ISLAND_TRACKS]
                opening = 1 / ISLAND_FROM
            at_start, at_end = (
                full if self.ends_at(piece, point) else sides
                for point, sides in zip(piece.ends, self._ends(piece), strict=True)
            )
            profile = (full, opening, (at_start, at_end))
        self._profiles[piece] = profile
        return profile

    def _turnouts(self, piece: Track) -> tuple[FloatArray, list[FloatArray]]:
        """How far to the left of the centre line of a piece branching off other track each of
        its tracks lies, in cells, at the shares of the way along it in the first array: first
        its own tracks, each from the track it leaves from (`_branch_lanes`), then each other
        track of the track it branches off going that way, each running into the track of the
        piece it joins in one curve (`_turnout`)."""
        self._keep_current()
        found = self._turnout_lanes.get(piece)
        if found is not None:
            return found
        at_start, at_end = self._ends(piece)
        branch = self._branch_lanes(piece, piece.ends[0])
        # Laid out from the end it branches off at, where the left is the other side.
        way = 1.0 if branch is not None else -1.0
        if branch is None:
            branch = self._branch_lanes(piece, piece.ends[1])
            at_start, at_end = at_end, at_start
        assert branch is not None
        xs, ys = self.projection.matrix @ np.array(self._centre_line(piece)).T
        line = list(zip(xs.tolist(), ys.tolist(), strict=True))
        if way < 0:
            line.reverse()
        lengths = _lengths(line)
        along = [length / (lengths[-1] or 1.0) for length in lengths]
        cell = way * PIXEL_CELL_WIDTH
        radius = TURNOUT_RADIUS * PIXEL_CELL_WIDTH
        turning = [
            _turnout(line, start * cell, end * cell, radius)
            or _offset(line, [start * cell + (end - start) * cell * _eased(k) for k in along])
            for start, end in zip(at_start, at_end, strict=True)
        ]
        paths = turning + [
            _turnout(line, main * cell, at_end[k] * cell, radius)
            or _crossover(line, main * cell, turning[k], CROSSOVER_SLOPE)
            for k, joins in enumerate(branch)
            for main in joins[1:]
        ]
        if way < 0:
            line.reverse()
        lengths = _lengths(line)
        shares = np.array(lengths) / (lengths[-1] or 1.0)
        lanes = [np.array(_sides_along(line, _dense(path, STEP))) / abs(cell) for path in paths]
        found = self._turnout_lanes[piece] = (shares, lanes)
        return found

    def centre_of(self, piece: Track) -> Path:
        """The piece's centre line in the plane, as the track is drawn along it: from its first
        end through the middle of its cell to its second, in one curve."""
        xs, ys = self._laid(piece).line
        return list(zip(xs.tolist(), ys.tolist(), strict=True))

    def lifts_of(self, piece: Track) -> list[float]:
        """How many art pixels each point of the piece's centre line (centre_of) is drawn lifted:
        with the ground and by the bridge it runs on or climbs to."""
        laid = self._laid(piece)
        rise = self._rise_line(laid)
        ground = (
            self._lifted_line(laid) if self.elevation is not None else [0.0] * len(laid.line[0])
        )
        return ground if rise is None else [a + b for a, b in zip(ground, rise, strict=True)]

    def _centre_line(self, piece: Track) -> Path:
        """The piece's centre line in the plane, rounded off round the middle of its cell enough
        for the furthest of its tracks to turn round without folding over itself."""
        if any(self._branch_lanes(piece, point) is not None for point in piece.ends):
            reach = max(
                abs(side)
                for point in piece.ends
                for joins in (self._branch_lanes(piece, point) or [])
                for side in joins
            )
            reach = max(reach, *(abs(side) for end in self._ends(piece) for side in end))
        else:
            reach = max(
                abs(side) for lane in self._sides_at(piece, [0.0, 0.5, 1.0]) for side in lane
            )
        bed = BRIDGE_WIDTH if piece.bed == TrackBed.BRIDGE else BANK
        radius = (reach + bed / 2 + SHADOW_REACH) * PIXEL_CELL_WIDTH
        return centre_line(self.tile_map.grid, self._steps, self.projection.matrix, piece, radius)

    def _ends(self, piece: Track) -> tuple[list[float], list[float]]:
        """Where each track of the piece lies at each of its ends, in cells to the left of its
        centre line: where it branches off straighter track at least as wide in its cell, on
        that track's outer tracks on the side it turns to (`_branch_lanes`); elsewhere as wide
        as it is, or as the track it runs into there if that is narrower, its outer tracks
        closing onto the inner ones."""
        self._keep_current()
        shape = self._shapes.get(piece)
        if shape is None:
            lanes = int(piece.width)
            ends = []
            for point in piece.ends:
                branch = self._branch_lanes(piece, point)
                if branch is not None:
                    ends.append([joins[0] for joins in branch])
                elif lanes == 1:
                    ends.append([0.0])
                else:
                    ends.append(_lane_sides(min(lanes, self._width_beyond(piece, point)), lanes))
            shape = self._shapes[piece] = (ends[0], ends[1])
        return shape

    def _branch_lanes(self, piece: Track, point: int) -> list[list[float]] | None:
        """Where the piece's tracks leave from at this end where it branches off straighter
        track in its cell at least as wide: for each of its tracks, in order from its right to
        its left, the tracks of that one it joins, each in cells to the left of the piece's centre
        line, the one it leaves from first. Each joins every track there going its way: where
        the piece is as wide its own, so the whole line forks; double off quadruple the pair on
        its side; single all of them. It leaves from the one furthest to the side it turns to,
        the others crossing over to that one (`_turnouts`), so a train off it keeps clear of the
        rest. None where it branches off none. Kept until track or stations change: a train is
        put on its track by it several times a frame."""
        self._keep_current()
        key = (piece, point)
        if key in self._branches:
            return self._branches[key]
        found = self._branches[key] = self._branch_lanes_now(piece, point)
        return found

    def _branch_lanes_now(self, piece: Track, point: int) -> list[list[float]] | None:
        grid = self.tile_map.grid
        turn = grid.track_turn(*piece.ends)
        mains = [
            other
            for other in self._track_at(piece.cell)
            if other != piece
            and point in other.ends
            and other.width >= piece.width
            and grid.track_turn(*other.ends) < turn - 1e-6
        ]
        if not mains:
            return None
        main = min(mains, key=lambda other: grid.track_turn(*other.ends))
        # The tracks of both, to the left of the way from this end into the cell: the main
        # track's where they lie at this end, closed up where it runs into narrower track.
        from_here = 1.0 if point == main.ends[0] else -1.0
        at_end = self._ends(main)[0 if point == main.ends[0] else 1]
        tracks = sorted({round(from_here * lane, 9) for lane in at_end})
        own = _lane_sides(int(piece.width))
        matrix = self.projection.matrix
        on = matrix @ (self._steps[main.other_end(point)] / 2)
        off = matrix @ (self._steps[piece.other_end(point)] / 2)
        side = 1.0 if on[0] * off[1] - on[1] * off[0] > 0 else -1.0
        if len(own) == len(tracks):
            joins = [[lane] for lane in tracks]
        else:
            joins = [
                sorted(
                    [lane for lane in tracks if len(own) == 1 or lane * mine > 0] or tracks,
                    key=lambda lane: -lane * side,
                )
                for mine in own
            ]
        joins = [
            sorted(lanes, key=lambda lane: not self._turns_out(piece, point, main, lane, mine))
            for lanes, mine in zip(joins, own, strict=True)
        ]
        into_piece = 1.0 if point == piece.ends[0] else -1.0
        if into_piece < 0:
            joins.reverse()
        return [[into_piece * lane for lane in lanes] for lanes in joins]

    def _turns_out(self, piece: Track, point: int, main: Track, lane: float, mine: float) -> bool:
        """Whether a track of the piece can turn out of the track `lane` of `main` to the left of
        the way from this end into the cell in one curve, onto where it leaves the cell `mine`
        to the left of its way, as it is seen in the picture: where wide track lies across more
        of the cell than its far edge, its outer track on that side can turn out only by first
        swinging back."""
        grid = self.tile_map.grid
        centre = np.array(grid.center(*piece.cell), dtype=float)
        matrix = self.projection.matrix
        here = matrix @ (centre + self._steps[point] / 2)
        along = matrix @ (self._steps[main.other_end(point)] - self._steps[point]) / 2
        there = matrix @ (centre + self._steps[piece.other_end(point)] / 2)
        onward = matrix @ (self._steps[piece.other_end(point)] / 2)
        start = _offset([tuple(here), tuple(here + along)], lane * PIXEL_CELL_WIDTH)[0]
        end = _offset([tuple(there - onward), tuple(there)], mine * PIXEL_CELL_WIDTH)[-1]
        met = _corner(start, tuple(along), end, tuple(onward))
        return met is not None and met[0] > 0 and met[1] > 0

    def _width_beyond(self, piece: Track, point: int) -> int:
        """How many tracks wide the track leaving the piece by this point runs on: the widest
        track it joins there, or the track through the station it runs into; as wide as the
        piece where it runs nowhere."""
        grid = self.tile_map.grid
        beyond, entry = grid.track_exit(piece.cell, point)
        if not grid.contains(*beyond):
            return int(piece.width)
        if self.constructions.station_at(beyond) is not None:
            return int(self.station_piece(beyond).width)
        joined = [other for other in self._track_at(beyond) if entry in other.ends]
        if not joined:
            return int(piece.width)
        return max(int(other.width) for other in joined)

    def _island_look(self, cell: Cell) -> IslandLook:
        """What the island platforms of the station in a cell are built of, by the level of the
        station it belongs to: an added platform's are built as its station's."""
        main = self.constructions.main_station(cell) or cell
        level = self.station_levels.get(main, 1)
        return ISLAND_LOOKS[min(max(level, 1), len(ISLAND_LOOKS)) - 1]

    def _lay_islands(
        self, paint: Paint, laid: _Laid, line: Path, lifts: list[float], cell: float, s: int
    ) -> None:
        """The two island platforms of a station on quadruple track, along the middle of its
        cell where the tracks either side of them have opened out, short of any street along the
        cell's edges and of the stops where the track ends."""
        lengths = _plan_lengths(laid)
        centre = DOUBLE_SPACING / 2 + ISLAND_TRACKS / 2
        half = (ISLAND_TRACKS - TRACK_BED) / 2
        first, last = (
            max(
                ISLAND_FROM * lengths[-1],
                self._out_of_road(point, centre + half),
                short + STOP_ROOM if ended else 0.0,
            )
            for point, short, ended in zip(laid.piece.ends, laid.short, laid.ended, strict=True)
        )
        middle, raised = _between(lengths, first, lengths[-1] - last, line, lifts)
        look = self._island_look(laid.piece.cell)
        for sign in (-1.0, 1.0):
            near, far = (centre - half) * cell, (centre + half) * cell
            _lay_paving(paint, middle, raised, (sign * near, sign * far), (cell, s), look)

    def _portals(
        self, laid: _Laid, line: Path, lanes: list[Path], lifts: list[float], cell: float
    ) -> list[_Portal]:
        """The portals of a tunnel piece, at each end where it comes out of the mountains."""
        grid = self.tile_map.grid
        piece = laid.piece
        metre = track_ribbons.METRE * cell
        beams = self._beams(laid, line, lanes, lifts, cell, cell).lanes if piece.maglev else []
        portals = []
        for point, index in zip(piece.ends, (0, -1), strict=True):
            beyond, _ = grid.track_exit(piece.cell, point)
            if not grid.contains(*beyond) or self.tile_map.relief[beyond] == Relief.MOUNTAINS:
                continue
            gx, gy = _way_out(line[::-1] if index == 0 else line, 0.0)
            ex, ey = line[index]

            def aside(
                some: list[Path], at: int = index, way: Point = (gx, gy)
            ) -> tuple[float, ...]:
                """How many metres to the right of the middle these run in there."""
                x0, y0 = line[at]
                rights = (
                    ((x - x0) * way[1] - (y - y0) / TILT * way[0]) / metre
                    for x, y in (lane[at] for lane in some)
                )
                return tuple(sorted(round(v, 2) for v in rights))

            guided = GUIDEWAY_AT_MOUTHS._replace(lanes=aside(beams)) if beams else None
            rails = aside(lanes) if piece.rails else ()
            stood = tunnel_portals.stood(rails, -gx, -gy, guided)
            portals.append(_Portal((ex, ey - lifts[index]), metre, lifts[index], stood))
        return portals

    def wire_stops(self, piece: Track) -> tuple[bool, bool]:
        """Whether the wires over an electric piece stop at each of its ends, with no wired track
        going on from there, in its cell or the one it leads to: a station's track counted as it
        is drawn (station_piece)."""
        first, second = (not self._wired_on(piece, point) for point in piece.ends)
        return first, second

    def _wired_on(self, piece: Track, point: int) -> bool:
        if any(
            other.electric and other != piece and point in other.ends
            for other in self._track_at(piece.cell)
        ):
            return True
        grid = self.tile_map.grid
        beyond, entry = grid.track_exit(piece.cell, point)
        if not grid.contains(*beyond):
            return False
        if any(isinstance(built, Station) for built in self.constructions.at(beyond)):
            return self.station_piece(beyond).electric
        return any(other.electric for other in self._track_at(beyond) if entry in other.ends)

    def _hang_wires(
        self,
        paint: Paint,
        line: Path,
        lanes: list[Path],
        lifts: list[float],
        cells: tuple[float, float],
        s: int,
        smoothing: int,
        stops: tuple[bool, bool] = (False, False),
        platform: Point | None = None,
        at_stops: tuple[bool, bool] = (False, False),
        at_mouths: tuple[bool, bool] = (False, False),
    ) -> None:
        """A wire over each track, and masts at even steps along the piece on the far side of
        it from the viewer, each with an arm reaching over the track to hold the wires, or none
        through a station, its `platform` on the side given, where they run from the masts either
        side of it; at an end where the wires stop (`stops`), they are pulled down onto an anchor
        mast held by a stay, or where the track ends (`at_stops`) onto one beside its buffer
        stop, on the side away from a station's platform; and at the mouth of a tunnel (`at_mouths`)
        each runs up to the front of its portal.
        `cells` holds a cell's width on the picture and the width track's parts are measured
        by."""
        cell, wide = cells
        wire, mast, arm, anchor = (
            max(smoothing, round(width * wide))
            for width in (WIRE_WIDTH, MAST_WIDTH, ARM_WIDTH, ANCHOR_WIDTH)
        )
        lengths = _lengths(line)
        length = lengths[-1]
        on_ground = _lengths(_ground(line))
        by_stop = np.interp(
            [END_MAST * cell, on_ground[-1] - END_MAST * cell], on_ground, lengths
        ).tolist()
        inner = ANCHOR_IN * cell, length - ANCHOR_IN * cell
        start, stop = (
            beside if ends else short
            for beside, ends, short in zip(by_stop, at_stops, inner, strict=True)
        )
        start, stop = start if stops[0] else 0.0, stop if stops[1] else length
        count = max(1, round(length / (MAST_GAP * cell))) if platform is None else 0

        def standing(
            along: float, away: Point | None = None
        ) -> tuple[Point, Point, float, list[Point], Point]:
            """Where a mast stands `along` the piece, which way it runs there, how far it is
            lifted, where it crosses each lane, nearest the viewer first, and the far side, or the
            side `away` points to."""
            _, (ux, uy) = _point_at(line, lengths, along)
            lift = float(np.interp(along, lengths, lifts))
            left = _across(ux, uy)
            far = left if ux < 0 else (-left[0], -left[1])
            if away is not None and far[0] * away[0] + far[1] * away[1] < 0:
                far = (-far[0], -far[1])
            overs = []
            for lane in lanes:
                lane_lengths = _lengths(lane)
                over, _ = _point_at(lane, lane_lengths, along * lane_lengths[-1] / length)
                overs.append(over)
            overs.sort(key=lambda over: over[0] * far[0] + over[1] * far[1])
            back = overs[-1]
            foot = (back[0] + far[0] * MAST_SIDE * cell, back[1] + far[1] * MAST_SIDE * cell - lift)
            return foot, (ux, uy), lift, overs, far

        def stand(foot: Point, top: Point, width: int) -> None:
            """A mast, lit on its left and shaded on its right where it is wide enough to show."""
            lit = max(smoothing, round(width * 0.6))
            if width > lit:
                paint.line([foot, top], fill=(*MAST_SHADE, 255), width=width)
            by = (width - lit) / 2
            paint.line(
                [(foot[0] - by, foot[1]), (top[0] - by, top[1])], fill=(*MAST, 255), width=lit
            )

        for lane in lanes:
            scale = _lengths(lane)[-1] / length
            hung, raised = _part(lane, lifts, start * scale, stop * scale)
            for end, at_mouth in enumerate(at_mouths):
                if at_mouth:
                    hung, raised = _up_to_portal(hung, raised, line, end, cell, len(lanes))
            paint.line(
                [
                    (x, y - lift - WIRE_HEIGHT * s)
                    for (x, y), lift in zip(hung, raised, strict=True)
                ],
                fill=(*WIRE, 255),
                width=wire,
            )
        for k in range(count):
            foot, _, lift, overs, _ = standing((k + 0.5) * length / count)
            top = (foot[0], foot[1] - MAST_HEIGHT * s)
            near = overs[0]
            stand(foot, top, mast)
            paint.line(
                [top, (near[0], near[1] - lift - WIRE_HEIGHT * s)], fill=(*MAST, 255), width=arm
            )
        for end, (stopped, along) in enumerate(zip(stops, (start, stop), strict=True)):
            if not stopped:
                continue
            away = None
            if platform is not None and at_stops[end]:
                away = (-platform[0], -platform[1])
            foot, (ux, uy), lift, overs, _ = standing(along, away)
            top = (foot[0], foot[1] - (MAST_HEIGHT + ANCHOR_RISE) * s)
            if not at_stops[end]:
                out = STAY_REACH * cell * (1.0 if end else -1.0)
                ground = (foot[0] + out * ux, foot[1] + out * uy)
                paint.line([top, ground], fill=(*WIRE, 255), width=wire)
            for over in overs:
                paint.line(
                    [(over[0], over[1] - lift - WIRE_HEIGHT * s), top],
                    fill=(*WIRE, 255),
                    width=wire,
                )
            stand(foot, top, anchor)


def _up_to_portal(
    lane: Path, lifts: list[float], line: Path, end: int, cell: float, tracks: int
) -> tuple[Path, list[float]]:
    """The wire over a lane of a piece of so many `tracks` with the middle `line` running into a
    tunnel at this end, on the ground under it, and how far it is lifted, carried on or cut short to
    end where the portal hides it, which may stand askew to it."""
    if end == 0:
        out, raised = _up_to_portal(lane[::-1], lifts[::-1], line[::-1], 1, cell, tracks)
        return out[::-1], raised[::-1]
    metre = track_ribbons.METRE * cell
    (x, y), (ex, ey) = lane[-1], line[-1]
    gx, gy = _way_out(line, 0.0)
    aside = ((y - ey) / TILT * gx - (x - ex) * gy) / metre
    further = metre * tunnel_portals.shows_until(aside, WIRE_HEIGHT / UP_METRE, tracks, (gx, gy))
    if further > 0:
        return [*lane, (x + gx * further, y + gy * further * TILT)], [*lifts, lifts[-1]]
    ground = _lengths(_ground(lane))
    drawn = _lengths(lane)
    until = float(np.interp(ground[-1] + further, ground, drawn))
    return _part(lane, lifts, 0.0, until)


def _running_out(
    laid: _Laid, lanes: list[Path], lifts: list[float], end: int | None = None
) -> list[tuple[Path, list[float]]]:
    """These lanes of a piece and how far each of their points is lifted, turned to run towards
    each of its ends where its track ends, or only towards its `end`."""
    found = []
    for at in (0, 1) if end is None else (end,):
        if laid.ended[at]:
            for lane in lanes:
                found.append((lane, lifts) if at else (lane[::-1], lifts[::-1]))
    return found


def _way_out(lane: Path, back: float) -> Point:
    """The way a lane runs over the ground (_ground) as it comes to its end, as a unit vector: from
    the point `back` pixels before its end, or along its last stretch."""
    ground = _ground(lane)
    (x, y), (bx, by) = ground[-1], ground[-2]
    if back > 0:
        lengths = _lengths(ground)
        (bx, by), _ = _point_at(ground, lengths, max(0.0, lengths[-1] - back))
    length = math.hypot(x - bx, y - by) or 1.0
    return (x - bx) / length, (y - by) / length


def _lay_stop(
    paint: Paint,
    stop: track_ends.Stood,
    lane: Path,
    lifts: list[float],
    metre: float,
    shaded: bool = True,
) -> None:
    """A stop across the end of a lane, `metre` pixels to a metre, lifted with the track under it,
    and if `shaded` its shadow on the ground beside it."""
    lengths = _lengths(_ground(lane))
    (x, y), corners = lane[-1], stop.corners
    lifted = np.interp(lengths[-1] + corners[:, 2] * metre, lengths, lifts)
    at = np.stack([x + corners[:, 0] * metre, y + corners[:, 1] * metre - lifted], axis=-1)
    points = [(px, py) for px, py in at.tolist()]
    for strip in stop.shadow if shaded else ():
        paint.polygon([points[k] for k in strip], fill=(0, 0, 0, track_ends.SHADOW))
    for face, colour, stones in stop.faces:
        made = SHOULDER if stones else PLAIN
        paint.polygon([points[k] for k in face], fill=(*colour, 255), made=made)


@dataclass(frozen=True)
class _Portal:
    """A tunnel's portal as drawn: the middle of its foot in the picture, how many of the picture's
    pixels a metre of it takes, how far it is lifted with the track and how it looks from there
    (railroads.ui.pixel.tunnel_portals)."""

    foot: Point
    metre: float
    lift: float
    stood: tunnel_portals.Stood

    @property
    def from_behind(self) -> bool:
        return bool(self.stood.hiding)

    def placed(self, points: FloatArray) -> FloatArray:
        """Where points of it lie in the picture, a row each."""
        return points * self.metre + self.foot

    def hiding(self) -> list[Path]:
        """What of it stands before trains running into it."""
        return [[(x, y) for x, y in self.placed(np.array(s)).tolist()] for s in self.stood.hiding]


def _measure_portal(measure: Canvas, portal: _Portal, s: int) -> None:
    """Marks how far a portal is lifted over all it covers, each pixel as much more as it stands
    over the portal's foot, so ground nearer the viewer than that hides it and the rock it stands in
    does not."""
    x, y = portal.foot
    slope = portal.stood.slope
    for drawn, behind in ((portal.stood.track, BEHIND_SHOWS), (portal.stood.hood, HOOD_SHOWS)):
        if not drawn.shapes:
            continue
        shows = behind if portal.from_behind else PORTAL_SHOWS
        xs, ys = portal.placed(drawn.corners[:, :2]).T
        over = y + slope * (xs - x) - ys
        low, high = float(over.min()), float(over.max())
        bands = [(0.0, low, 0.0)]
        for k in range(math.ceil(high / s) + 1):
            bands.append((k * s, (k + 1) * s, max(0.0, k + shows)))
        (ax, ay), (bx, by) = (
            (px, y + slope * (px - x)) for px in (float(xs.min()), float(xs.max()))
        )
        for up, top, more in bands:
            band = [(ax, ay - up), (bx, by - up), (bx, by - top), (ax, ay - top)]
            measure.polygon(band, fill=portal.lift / s + more)


def _lay_portal(paint: Paint, portal: _Portal, drawn: tunnel_portals.Drawn) -> None:
    """Draws these shapes of a portal: of the mouth of its track or of the hood over its guideway."""
    if isinstance(paint, _Recorder):
        block = _portal_triangles(drawn).copy()
        block[:, :2] = portal.placed(block[:, :2])
        paint.lay(block)
        return
    points = [(x, y) for x, y in portal.placed(drawn.corners[:, :2]).tolist()]
    for shape in drawn.shapes:
        if shape.material is None and shape.colour[3] == 255:
            paint.polygon([points[k] for k in shape.places], fill=shape.colour)


@lru_cache(64)
def _portal_triangles(drawn: tunnel_portals.Drawn) -> FloatArray:
    """Shapes of a portal as triangles (TrackShapes), in metres, worked out once for every mouth
    that looks alike."""
    paint = _Painted(1 / (track_ribbons.METRE * PIXEL_CELL_WIDTH))
    blocks = []
    for shape in drawn.shapes:
        if shape.flat:
            continue
        corners = drawn.corners[shape.places.start : shape.places.stop]
        if shape.material is None:
            points = [(x, y) for x, y in corners[:, :2].tolist()]
            paint.polygon(points, fill=shape.colour, made=SHOULDER if shape.stones else PLAIN)
        else:
            blocks += [paint.taken(), track_ribbons.fan(corners, shape.material)]
    return np.concatenate([*blocks, paint.taken()])


# The layers bridges and the ramps up to them are drawn in, each back to front: their far
# sides, their piers, their near sides, their decks and far railings, and last, after the track
# on them, what stands before the trains crossing them (TrackShapes.near): their near railings,
# parapets and trusses and the bars bracing these over the track.
FAR, PIER, NEAR, TOP, FRONT = range(5)
# How many straight steps draw a stone viaduct's arch.
ARCH_STEPS = 10

type Fill = tuple[int, int, int, int]
type Shape = tuple[int, float, int, Sequence[Point], Fill, float, int | None]
# A row of an upright face along a deck: how far along it, and how far its top and its bottom
# are lifted.
type Row = tuple[float, float, float]
# A flyover's deck running on over the track beside it: its middle, how far each point of it is
# lifted and the ground under it.
type _Span = tuple[Path, list[float], list[float]]


class _Parts:
    """The shapes of bridges and ramps, each in its layer and as far down the picture as
    the ground under it lies, drawn layer by layer, back to front."""

    def __init__(self) -> None:
        self._shapes: list[Shape] = []

    def polygon(
        self,
        layer: int,
        depth: float,
        points: Sequence[Point],
        fill: Fill,
        made: int | None = None,
    ) -> None:
        self._shapes.append((layer, depth, len(self._shapes), points, fill, 0.0, made))

    def line(
        self,
        layer: int,
        depth: float,
        points: Sequence[Point],
        fill: Fill,
        width: float,
        made: int | None = None,
    ) -> None:
        self._shapes.append((layer, depth, len(self._shapes), points, fill, width, made))

    def draw(self, paint: Paint, first: int, last: int) -> None:
        """Draws the shapes of the layers from `first` to `last`, each made of what it says
        (MATERIALS) or else of what its colour says."""
        shapes = sorted(self._shapes, key=lambda shape: shape[:3])
        for layer, _, _, points, fill, width, made in shapes:
            if not first <= layer <= last or (layer == PIER and isinstance(paint, _Solid)):
                continue
            if width:
                width = max(1, round(width))
                paint.line(points, fill=fill, width=width, joint="curve", made=made)
            else:
                paint.polygon(points, fill=fill, made=made)


def _facing(line: Path, side: float) -> Point:
    """Which way a side `side` to the left of the line faces across the picture, on average,
    as a unit vector."""
    fx = fy = 0.0
    for (x0, y0), (x1, y1) in itertools.pairwise(line):
        fx -= y1 - y0
        fy += x1 - x0
    length = math.hypot(fx, fy) or 1.0
    sign = 1.0 if side > 0 else -1.0
    return sign * fx / length, sign * fy / length


def _lit(colour: RGB, facing: Point, shade: float = 1.0) -> Fill:
    """A colour on an upright face turned `facing` across the picture, as a unit vector, lit
    from the top left of the screen: brightest facing left, darkest facing right; times
    `shade`."""
    factor = (0.9 - 0.2 * facing[0] - 0.04 * facing[1]) * shade
    r, g, b = (min(255, max(0, round(c * factor))) for c in colour)
    return (r, g, b, 255)


def _plain(colour: RGB, shade: float = 1.0) -> Fill:
    r, g, b = (min(255, max(0, round(c * shade))) for c in colour)
    return (r, g, b, 255)


class _Deck:
    """A bridge laid out on the picture: the middle of its deck, the middle of its lanes or
    `middle`, how far its top is lifted and the ground under it at each point, how far its sides
    lie from its middle, `cell` pixels to a cell and `s` to an art pixel."""

    def __init__(
        self,
        lanes: list[Path],
        lifts: list[float],
        ground: list[float],
        cell: float,
        wide: float,
        s: int,
        middle: Path | None = None,
    ) -> None:
        if middle is None:
            middle = lanes[0] if len(lanes) == 1 else _middle(lanes)
        self.middle = middle
        self.lifts = lifts
        self.ground = ground
        self.half = _lane_spread(lanes, cell) * cell + BRIDGE_WIDTH / 2 * wide
        self.cell = cell
        self.s = s
        self.lengths = _lengths(self.middle)
        self.length = self.lengths[-1]
        self.depth = _depth(self.middle, ground)

    def place(self, along: float) -> tuple[Point, Point, float, float]:
        """The point `along` the deck's middle, how far the picture moves a point a pixel to its
        left across the ground there (_across), and how far the ground under it and the top of
        the deck are lifted there."""
        point, way = _point_at(self.middle, self.lengths, along)
        ground = float(np.interp(along, self.lengths, self.ground))
        top = float(np.interp(along, self.lengths, self.lifts))
        return point, _across(*way), ground, top

    def height(self, along: float) -> float:
        """How high the top of the deck stands over the ground `along` it, in art pixels."""
        _, _, ground, top = self.place(along)
        return (top - ground) / self.s

    def cut(self, start: float, stop: float) -> Self:
        """The stretch of the deck from `start` to `stop` along it."""
        part = copy.copy(self)
        part.lifts, part.ground = _between(self.lengths, start, stop, self.lifts, self.ground)
        [part.middle] = _between(self.lengths, start, stop, self.middle)
        part.lengths = _lengths(part.middle)
        part.length = part.lengths[-1]
        part.depth = _depth(part.middle, part.ground)
        return part

    def way(self, along: float) -> Point:
        """Which way the deck runs `along` it, as a unit vector across the picture."""
        return _point_at(self.middle, self.lengths, along)[1]

    def facing(self, side: float) -> Point:
        return _facing(self.middle, side)

    def piers(self, span: float, flyover: bool, arched: bool = False) -> list[float]:
        """How far along the deck its piers stand, `span` cells apart or as near as fits, at
        both ends too; a flyover's at its ends and FLYOVER_PIERS, either side of the track it
        crosses in the middle of its cell, or with `arched` only at its ends, its one arch
        spanning all of it."""
        if flyover and arched:
            return [0.0, self.length]
        if flyover:
            return [0.0, *(self.length * share for share in FLYOVER_PIERS), self.length]
        count = max(1, round(self.length / (span * self.cell)))
        return [self.length * k / count for k in range(count + 1)]

    def rows(self, top: float, bottom: float) -> list[Row]:
        """Rows all along the deck of a side from `top` art pixels over the top of the deck to
        `bottom` over it, each at least a little apart."""
        count = max(2, math.ceil(self.length / (STEP * self.cell)) + 1)
        rows = []
        for k in range(count):
            along = self.length * k / (count - 1)
            _, _, _, deck = self.place(along)
            rows.append((along, deck + top * self.s, deck + bottom * self.s))
        return rows

    def at(self, along: float, side: float, lift: float) -> Point:
        """The point on the picture `along` the deck, `side` to its left, lifted by `lift`."""
        (x, y), (nx, ny), _, _ = self.place(along)
        return x + nx * side, y + ny * side - lift

    def edge(self, side: float, height: float) -> Path:
        """A line all along the deck `side` to its left, `height` art pixels over its top."""
        return [self.at(along, side, top) for along, top, _ in self.rows(height, height)]

    def side(
        self,
        parts: _Parts,
        side: float,
        rows: list[Row],
        colour: RGB,
        made: int,
        layers: tuple[int, int] = (FAR, NEAR),
        shade: float = 1.0,
    ) -> None:
        """An upright face along the deck `side` to its left between the lifts in each row,
        made of `made`: in the first of the `layers`, darker, where it faces away from the
        viewer, which sees only its inside through what is open in front of it, else in the
        second, lit as it faces and times `shade`."""
        facing = self.facing(side)
        upper = [self.at(along, side, top) for along, top, _ in rows]
        lower = [self.at(along, side, bottom) for along, _, bottom in rows]
        face = _Strip(upper + lower[::-1])
        if facing[1] > 0:
            parts.polygon(layers[1], self.depth, face, _lit(colour, facing, shade), made)
        else:
            parts.polygon(layers[0], self.depth, face, _plain(colour, INSIDE), made)

    def top(self, parts: _Parts, colour: RGB, made: int, ballasted: bool) -> None:
        """The top of the deck, and with `ballasted` a bed of ballast laid on it inside its
        edges."""
        deck = _raised_strip(self.middle, self.lifts, self.half)
        parts.polygon(TOP, self.depth, deck, _plain(colour), made)
        if ballasted:
            bed = _raised_strip(self.middle, self.lifts, self.half - PARAPET_WIDTH * self.s)
            parts.polygon(TOP, self.depth, bed, _plain(LOOK.ballast))

    def parapet(self, parts: _Parts, colour: RGB, made: int, height: float) -> None:
        """A solid parapet `height` art pixels tall along each side of the deck, its coping
        catching the light: the far one drawn with the deck, the near one over the track."""
        for side in (-self.half, self.half):
            self.side(parts, side, self.rows(height, 0.0), colour, made, (TOP, FRONT))
            layer = FRONT if self.facing(side)[1] > 0 else TOP
            coping = self.edge(side, height)
            parts.line(layer, self.depth, coping, _plain(colour, COPING), BAR * self.s, made)

    def railing(self, parts: _Parts, colour: RGB, made: int, posts: float, bar: float) -> None:
        """A railing along each side of the deck, PARAPET tall: a rail on posts `posts` cells
        apart, both `bar` art pixels thick, the far one drawn with the deck, the near one over the track."""
        for side in (-self.half, self.half):
            facing = self.facing(side)
            layer = FRONT if facing[1] > 0 else TOP
            fill = (
                _lit(colour, facing)
                if facing[1] > 0
                else _plain(colour, INSIDE if made == TIMBER else 0.72)
            )
            parts.line(layer, self.depth, self.edge(side, PARAPET), fill, bar * self.s, made)
            count = max(1, round(self.length / (posts * self.cell)))
            for k in range(count + 1):
                along = self.length * k / count
                _, _, _, deck = self.place(along)
                post = [self.at(along, side, deck), self.at(along, side, deck + PARAPET * self.s)]
                parts.line(layer, self.depth, post, fill, bar * self.s, made)


def _depth(line: Path, ground: list[float]) -> float:
    """How far down the picture the ground under a line lies, on average."""
    return sum(y - lift for (_, y), lift in zip(line, ground, strict=True)) / len(ground)


def _box(
    parts: _Parts,
    deck: _Deck,
    along: float,
    size: tuple[float, float],
    lifts: tuple[float, float],
    colour: RGB,
    made: int,
    foot: tuple[float, float] = (1.0, 1.0),
    hidden: int = 0,
    capped: bool = False,
    shade: float = 1.0,
) -> None:
    """A block standing `along` the deck, `size` pixels either way along it and across it,
    from the lift of its foot to that of its head (`lifts`), its foot `foot` times as long and
    as wide: the faces of it turned towards the viewer, lit as they face and times `shade`,
    but the one at its end `hidden` along the deck (1 forwards, -1 backwards), which something
    else stands against, and with `capped` its head."""
    (x, y), (nx, ny), ground, _ = deck.place(along)
    ux, uy = deck.way(along)
    bottom, top = lifts
    half_along, half_across = size

    def corner(i: int, j: int, low: bool) -> Point:
        a, b = (half_along * foot[0], half_across * foot[1]) if low else size
        lift = bottom if low else top
        return x + ux * a * i + nx * b * j, y + uy * a * i + ny * b * j - lift

    ring = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    for (i0, j0), (i1, j1) in zip(ring, ring[1:] + ring[:1], strict=True):
        ox = (i0 + i1) / 2 * ux + (j0 + j1) / 2 * nx
        oy = (i0 + i1) / 2 * uy + (j0 + j1) / 2 * ny
        if oy <= 1e-6 or (hidden and i0 == i1 == hidden):
            continue
        length = math.hypot(ox, oy)
        face = [corner(i0, j0, True), corner(i1, j1, True), corner(i1, j1, False)]
        face.append(corner(i0, j0, False))
        fill = _lit(colour, (ox / length, oy / length), shade)
        parts.polygon(PIER, y - ground, face, fill, made)
    if capped:
        head = [corner(i, j, False) for i, j in ring]
        parts.polygon(PIER, y - ground, head, _plain(colour, 1.08 * shade), made)


def _build_bridge(parts: _Parts, deck: _Deck, bridge: Bridge, flyover: bool) -> None:
    """A bridge of its kind standing on piers over the ground or water under it, built in spans
    between the places for its piers, at its ends too; none stands where its deck comes down to
    the ground."""
    look = BRIDGE_LOOKS[bridge]
    piers = deck.piers(look.span, flyover, bridge in (Bridge.STEEL, Bridge.CONCRETE))
    standing = [along for along in piers if deck.height(along) > look.depth + CAP]
    {
        Bridge.WOOD: _trestle,
        Bridge.STONE: _viaduct,
        Bridge.STEEL: _through_truss,
        Bridge.CONCRETE: _concrete_arch,
    }[bridge](parts, deck, look, piers, standing)


def _build_ramp(parts: _Parts, deck: _Deck, bridge: Bridge, railed: bool) -> None:
    """The way down from a bridge to the ground on a deck as wide as the bridge's, standing on
    supports of the same kind: the bents of a trestle, the arches of a viaduct, masonry piers
    under steel girders or concrete ones under a concrete deck; and lower than RAMP_WALLS over
    the ground on low walls; with the bridge's railings if `railed`."""
    look = BRIDGE_LOOKS[bridge]
    low = [k / 64 for k in range(65) if deck.height(deck.length * k / 64) < RAMP_WALLS[bridge]]
    ends = low[0] if low else 1.0
    if ends > 0.1:
        high = deck.cut(0.0, deck.length * ends)
        piers = high.piers(RAMP_SPANS[bridge], False)
        build = {Bridge.WOOD: _trestle, Bridge.STONE: _viaduct}.get(bridge, _girders)
        build(parts, high, look, piers, piers[1:], railed)
    if ends < 1.0:
        _low_walls(parts, deck.cut(deck.length * ends, deck.length), bridge, railed)


def _low_walls(parts: _Parts, deck: _Deck, bridge: Bridge, railed: bool) -> None:
    """The foot of a ramp, too low for supports: a wall along each side from the ground up to its
    deck, of what the supports are made of."""
    look = BRIDGE_LOOKS[bridge]
    made = {Bridge.WOOD: TIMBER, Bridge.CONCRETE: PAINT}.get(bridge, MASONRY)
    rows = [(along, top, deck.place(along)[2]) for along, top, _ in deck.rows(0.0, 0.0)]
    for across in (-deck.half, deck.half):
        deck.side(parts, across, rows, look.side if bridge == Bridge.WOOD else look.pier, made)
    _dress(parts, deck, look, railed)


def _dress(parts: _Parts, deck: _Deck, look: BridgeLook, railed: bool) -> None:
    """The top of a bridge's deck, with its railings or parapets if `railed`."""
    bridge = next(kind for kind, each in BRIDGE_LOOKS.items() if each is look)
    made = {Bridge.WOOD: TIMBER, Bridge.STONE: MASONRY}.get(bridge, PAINT)
    walled = bridge in (Bridge.STONE, Bridge.CONCRETE)
    deck.top(parts, look.railing if walled else look.deck, made, walled)
    if not railed:
        return
    if walled:
        deck.parapet(parts, look.railing, made, PARAPET if made == MASONRY else LOW_PARAPET)
    elif made == TIMBER:
        deck.railing(parts, look.railing, made, RAILING_POSTS, BAR)
    else:
        deck.railing(parts, look.side, made, HANDRAIL_POSTS, HANDRAIL)


def _girders(
    parts: _Parts,
    deck: _Deck,
    look: BridgeLook,
    piers: list[float],
    standing: list[float],
    railed: bool = True,
) -> None:
    """A deck on girders along its sides resting on piers under cap stones, of masonry under steel
    girders and of concrete under concrete ones."""
    del piers
    s, half = deck.s, deck.half
    under = look.depth * s
    pier = look.pier_along * deck.cell / 2
    made = PAINT if look is BRIDGE_LOOKS[Bridge.CONCRETE] else MASONRY
    for along in standing:
        _, _, ground, top = deck.place(along)
        head = top - under
        shaft, cap = (pier * 0.8, half * 0.85), (pier, half)
        _box(parts, deck, along, shaft, (ground, head - CAP * s), look.pier, made, (1.15, 1.08))
        _box(parts, deck, along, cap, (head - CAP * s, head), look.pier, made, shade=1.1)
    for across in (-half, half):
        deck.side(parts, across, deck.rows(0.0, -look.depth), look.side, PAINT, shade=0.8)
    _dress(parts, deck, look, railed)


def _trestle(
    parts: _Parts,
    deck: _Deck,
    look: BridgeLook,
    piers: list[float],
    standing: list[float],
    railed: bool = True,
) -> None:
    """A timber trestle: bents of three posts leaning out at their feet and braced across, the
    bents braced to each other along each side, a stringer along each side of a plank deck and
    a railing of posts."""
    s, half = deck.s, deck.half
    under = look.depth * s

    def post(along: float, across: float, up: float) -> Point:
        """The point of a bent `up` of the way from its foot to its head, `across` of the way
        from its middle to its side on the left."""
        _, _, ground, top = deck.place(along)
        lift = ground + (top - under - ground) * up
        return deck.at(along, across * half * (1 + BATTER * (1 - up)), lift)

    near = 1.0 if deck.facing(1.0)[1] > 0 else -1.0
    for along in standing:
        (_, y), _, ground, _ = deck.place(along)
        depth = y - ground
        far_leg = [post(along, -near, 0.0), post(along, -near, 1.0)]
        parts.line(PIER, depth, far_leg, _plain(look.pier, INSIDE), BEAM * s, TIMBER)
        for up, down in ((-1.0, 1.0), (1.0, -1.0)):
            brace = [post(along, up, 1.0), post(along, down, 0.12)]
            parts.line(PIER, depth, brace, _plain(look.pier, 0.8), BAR * s, TIMBER)
        sill = [post(along, -1.0, 0.5), post(along, 1.0, 0.5)]
        parts.line(PIER, depth, sill, _plain(look.pier, 0.84), BAR * s, TIMBER)
        for across, shade in ((0.0, 0.88), (near, 1.0)):
            leg = [post(along, across, 0.0), post(along, across, 1.0)]
            parts.line(PIER, depth, leg, _plain(look.pier, shade), BEAM * s, TIMBER)
    for across in (-1.0, 1.0):
        facing = deck.facing(across)
        layer, fill = (
            (NEAR, _lit(look.pier, facing)) if facing[1] > 0 else (FAR, _plain(look.pier, INSIDE))
        )
        for k, (a, b) in enumerate(itertools.pairwise(piers)):
            ups = (0.12, 1.0) if k % 2 else (1.0, 0.12)
            brace = [post(a, across, ups[0]), post(b, across, ups[1])]
            parts.line(layer, deck.depth, brace, fill, BAR * s, TIMBER)
        girt = [post(along, across, 0.5) for along, _, _ in deck.rows(0.0, 0.0)]
        parts.line(layer, deck.depth, girt, fill, BAR * s, TIMBER)
        stringer = deck.rows(0.0, -look.depth)
        deck.side(parts, across * half, stringer, look.side, TIMBER)
    _dress(parts, deck, look, railed)


def _viaduct(
    parts: _Parts,
    deck: _Deck,
    look: BridgeLook,
    piers: list[float],
    standing: list[float],
    railed: bool = True,
) -> None:
    """A stone viaduct: walls along both sides from the ground to the deck, opened in a round
    arch between each two piers under a ring of voussoirs, and a parapet along the top of a
    ballasted deck."""
    s, half = deck.s, deck.half
    gap = deck.length / max(1, len(piers) - 1)
    pier = min(look.pier_along * deck.cell / 2, gap / 4)
    for along in standing:
        _, _, ground, top = deck.place(along)
        _box(parts, deck, along, (pier, half + 0.3 * s), (ground, top), look.pier, MASONRY)
    _, _, ground, top = deck.place(0.0)
    walls: list[Row] = [(0.0, top, ground)]
    rings: list[list[Row]] = []
    for a, b in itertools.pairwise(piers):
        start, stop = a + pier, b - pier
        _, _, ground, top = deck.place(start)
        walls.append((start, top, ground))
        ring = []
        for k in range(ARCH_STEPS + 1):
            along = start + (stop - start) * k / ARCH_STEPS
            _, _, ground, top = deck.place(along)
            spring, crown = 0.3 * (top - ground), top - ground - (look.depth + 0.6) * s
            x = 2 * k / ARCH_STEPS - 1
            arch = ground + spring + (crown - spring) * math.sqrt(max(0.0, 1 - x * x))
            walls.append((along, top, arch))
            ring.append((along, arch + VOUSSOIRS * s, arch))
        _, _, ground, top = deck.place(stop)
        walls.append((stop, top, ground))
        rings.append(ring)
    _, _, ground, top = deck.place(deck.length)
    walls.append((deck.length, top, ground))
    for across in (-half, half):
        deck.side(parts, across, walls, look.side, MASONRY)
        if deck.facing(across)[1] > 0:
            for ring in rings:
                deck.side(parts, across, ring, look.side, MASONRY, shade=0.82)
            course = deck.edge(across, -look.depth)
            parts.line(NEAR, deck.depth, course, _plain(look.side, 0.8), BAR * s, MASONRY)
    _dress(parts, deck, look, railed)


def _arched(
    deck: _Deck, piers: list[float], standing: list[float], under: float
) -> Callable[[float, float, float], tuple[float, float]]:
    """How the arches of a bridge whose deck's underside lies `under` pixels below its top run:
    for the span from `a` to `b`, where along the deck its arch lies `share` of the way across it
    and how far up it is lifted there, springing SPRING of the way up to the deck from the piers
    standing at the span's ends, its crown under the deck."""
    springs = {along: SPRING if along in standing else 0.0 for along in piers}

    def arched(a: float, b: float, share: float) -> tuple[float, float]:
        along = a + (b - a) * share
        _, _, ground, top = deck.place(along)
        rise = springs[a] + (springs[b] - springs[a]) * share
        spring = ground + rise * (top - under - ground)
        x = 2 * share - 1
        return along, spring + (top - under - spring) * (1 - x * x)

    return arched


def _through_truss(
    parts: _Parts, deck: _Deck, look: BridgeLook, piers: list[float], standing: list[float]
) -> None:
    """A steel through truss, the commonest railway bridge of its day: over each span a truss
    along each side of the deck, the train running between them, its top chord bowed higher over
    the middle than at the ends, inclined end posts, a post at each panel point and a diagonal in
    each panel falling towards the middle, the two trusses braced to each other across the top,
    all painted grey; over a shallow steel floor, on slender masonry piers each under a cap
    stone, or on the bank seats at its ends."""
    s, half = deck.s, deck.half
    under = look.depth * s
    pier = look.pier_along * deck.cell / 2
    for along in standing:
        _, _, ground, top = deck.place(along)
        lifts = (ground, top - under - CAP * s)
        _box(parts, deck, along, (pier, half * 1.05), lifts, look.pier, MASONRY, (1.15, 1.1))
        cap = (pier * 1.2, half * 1.12)
        lifts = (top - under - CAP * s, top - under)
        _box(parts, deck, along, cap, lifts, look.pier, MASONRY, capped=True, shade=1.1)
    for across in (-half, half):
        deck.side(parts, across, deck.rows(0.0, -look.depth), look.side, PAINT, shade=0.75)
    deck.top(parts, look.deck, PAINT, False)
    sides = (-half * TRUSS_IN, half * TRUSS_IN)
    tops: dict[float, list[Point]] = {}
    for a, b in itertools.pairwise(piers):
        count = max(4, 2 * round((b - a) / (2 * TRUSS_PANEL * TRUSS_MIDDLE * s)))
        nodes = []
        for k in range(count + 1):
            along = a + (b - a) * k / count
            _, _, _, top = deck.place(along)
            x = 2 * k / count - 1
            nodes.append(
                (along, top, top + (TRUSS_END + (TRUSS_MIDDLE - TRUSS_END) * (1 - x * x)) * s)
            )
        for across in sides:
            facing = deck.facing(across)
            near = facing[1] > -0.2
            layer = FRONT if near else TOP
            fill = _lit(look.side, facing) if near else _plain(look.side, 0.72)

            lows = [deck.at(along, across, top) for along, top, _ in nodes]
            highs = [deck.at(along, across, crown) for along, _, crown in nodes]
            chords = [lows, [lows[0], *highs[1:-1], lows[-1]]]
            for chord in chords:
                parts.line(layer, deck.depth, chord, fill, CHORD * s, PAINT)
            for k in range(1, count):
                parts.line(layer, deck.depth, [lows[k], highs[k]], fill, LATTICE * s, PAINT)
                toward = k + 1 if k < count / 2 else k - 1
                if k != count / 2:
                    diagonal = [highs[k], lows[toward]]
                    parts.line(layer, deck.depth, diagonal, fill, LATTICE * s, PAINT)
            tops[across] = highs[1:-1]
        for left, right in zip(tops[sides[0]], tops[sides[1]], strict=True):
            brace = [left, right]
            parts.line(FRONT, deck.depth, brace, _plain(look.side, 0.8), LATTICE * s, PAINT)


def _concrete_arch(
    parts: _Parts, deck: _Deck, look: BridgeLook, piers: list[float], standing: list[float]
) -> None:
    """A concrete arch bridge: a slim ballasted deck slab, its pale cornice casting a line of
    shade under it, carried on slender posts standing on a thin arched rib along each side over
    each span, the ribs springing low from the piers, or from the ground at its ends, with a low
    parapet."""
    s, half = deck.s, deck.half
    slab = look.depth * s
    pier = look.pier_along * deck.cell / 2
    arched = _arched(deck, piers, standing, slab)
    for along in standing:
        _, _, ground, top = deck.place(along)
        spring = ground + SPRING * (top - slab - ground)
        _box(parts, deck, along, (pier, half), (ground, spring), look.pier, PAINT, (1.2, 1.1))
    ribs: list[list[Row]] = []
    posts: list[tuple[float, float, float]] = []
    for a, b in itertools.pairwise(piers):
        rib = []
        for k in range(ARCH_STEPS + 1):
            along, lift = arched(a, b, k / ARCH_STEPS)
            rib.append((along, lift, lift - RIB * s))
        ribs.append(rib)
        count = max(2, round((b - a) / (POST_GAP * deck.cell)))
        for k in range(1, count):
            along, lift = arched(a, b, k / count)
            _, _, _, top = deck.place(along)
            posts.append((along, lift, top - slab))
    for across in (-half * RIB_IN, half * RIB_IN):
        facing = deck.facing(across)
        layer, fill = (
            (NEAR, _lit(look.pier, facing)) if facing[1] > 0 else (FAR, _plain(look.pier, INSIDE))
        )
        for along, low, high in posts:
            post = [deck.at(along, across, low), deck.at(along, across, high)]
            parts.line(layer, deck.depth, post, fill, BAR * s, PAINT)
        for along in standing:
            _, _, ground, top = deck.place(along)
            low = ground + SPRING * (top - slab - ground)
            post = [deck.at(along, across, low), deck.at(along, across, top - slab)]
            parts.line(layer, deck.depth, post, fill, CHORD * 1.6 * s, PAINT)
        for rib in ribs:
            deck.side(parts, across, rib, look.pier, PAINT)
    for across in (-half, half):
        shadow = deck.rows(-CORNICE, -look.depth)
        deck.side(parts, across * RIB_IN, shadow, look.side, PAINT, shade=0.6)
        deck.side(parts, across, deck.rows(0.0, -CORNICE), look.railing, PAINT, shade=1.05)
    _dress(parts, deck, look, True)


def _cast(lanes: list[Path], lifts: list[float], ground: list[float], half: float) -> Path:
    """The shadow a bridge `half` pixels either side of its middle casts on the ground under
    it, down and right of it the more the higher it stands (CAST)."""
    middle = lanes[0] if len(lanes) == 1 else _middle(lanes)
    cast = [
        (x + CAST[0] * (top - low), y + CAST[1] * (top - low))
        for (x, y), top, low in zip(middle, lifts, ground, strict=True)
    ]
    return _raised_strip(cast, ground, half)


def _lane_spread(lanes: list[Path], cell: float) -> float:
    """How far the outer tracks lie from the middle of the piece at their widest across the
    ground (_ground), in cells, `cell` being a cell's width on the picture."""
    if len(lanes) == 1:
        return 0.0
    outer = zip(_ground(lanes[0]), _ground(lanes[-1]), strict=True)
    return max(math.dist(a, b) for a, b in outer) / 2 / cell


def _middle(lanes: list[Path]) -> Path:
    return [
        ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(lanes[0], lanes[-1], strict=True)
    ]


def _highest(heights: Image.Image, smoothing: int) -> FloatArray:
    """The highest lift marked in each pixel once the fine picture is averaged down; nothing is
    marked outside the box round what was, which stays 0."""
    width, height = heights.size
    out = np.zeros((height // smoothing, width // smoothing), dtype=np.float32)
    box = heights.getbbox()
    if box is None:
        return out
    x0, y0, x1, y1 = _whole_pixels(box, smoothing)
    fine = np.asarray(heights.crop((x0, y0, x1, y1)), dtype=np.float32)
    h, w = fine.shape[0] // smoothing, fine.shape[1] // smoothing
    top, left = y0 // smoothing, x0 // smoothing
    out[top : top + h, left : left + w] = fine.reshape(h, smoothing, w, smoothing).max(axis=(1, 3))
    return out


def _whole_pixels(box: tuple[int, int, int, int], smoothing: int) -> tuple[int, int, int, int]:
    """A box of the fine picture grown to whole pixels of the picture averaged down."""
    x0, y0, x1, y1 = box
    return (
        x0 // smoothing * smoothing,
        y0 // smoothing * smoothing,
        -(-x1 // smoothing) * smoothing,
        -(-y1 // smoothing) * smoothing,
    )


def _averaged(picture: Image.Image, shadow: Image.Image, smoothing: int) -> FloatArray:
    """The fine picture with its shadow under it, averaged down `smoothing` times each way, as
    RGBA from 0 to 1.

    Each pixel sums the fine pixels behind it row by row, in the order numpy's mean over them
    adds them up, but with the channels laid one after another, so each addition runs along a
    whole row of pixels at once."""
    width, height = picture.size
    out = np.zeros((height // smoothing, width // smoothing, 4), dtype=np.float32)
    box = picture.getbbox()
    shadow_box = shadow.getbbox()
    if box is None and shadow_box is None:
        return out
    boxes = [b for b in (box, shadow_box) if b is not None]
    x0, y0, x1, y1 = _whole_pixels(
        (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        ),
        smoothing,
    )
    channels = np.asarray(picture.crop((x0, y0, x1, y1))).transpose(2, 0, 1)
    fine = channels.astype(np.float32)
    fine /= 255
    dark = np.asarray(shadow.crop((x0, y0, x1, y1)), dtype=np.float32) / 255 * SHADOW
    alpha = fine[3].copy()
    fine[:3] *= alpha
    np.maximum(alpha, dark, out=fine[3])
    h, w = fine.shape[1] // smoothing, fine.shape[2] // smoothing
    blocks = fine.reshape(4, h, smoothing, w, smoothing)
    coarse = blocks[:, :, 0, :, 0].copy()
    for down, across in itertools.product(range(smoothing), repeat=2):
        if down or across:
            coarse += blocks[:, :, down, :, across]
    coarse /= smoothing * smoothing
    coarse[:3] /= np.maximum(coarse[3], 1e-6)
    top, left = y0 // smoothing, x0 // smoothing
    out[top : top + h, left : left + w] = coarse.transpose(1, 2, 0)
    return out


class Canvas(Protocol):
    """What track art marks shadows and heights with: a picture's ImageDraw, or a _Recorder's
    marks."""

    def polygon(
        self,
        xy: Sequence[Point],
        fill: float | tuple[int, ...] | None = None,
        outline: tuple[int, ...] | None = None,
        width: int = 1,
    ) -> None: ...

    def line(
        self,
        xy: Sequence[Point],
        fill: tuple[int, ...] | None = None,
        width: int = 0,
        joint: str | None = None,
    ) -> None: ...


class Paint(Canvas, Protocol):
    """What track art paints with: a _Picture, or a _Recorder of triangles, which can be told
    what each shape is made of (MATERIALS) where its colour does not say."""

    def polygon(
        self,
        xy: Sequence[Point],
        fill: float | tuple[int, ...] | None = None,
        outline: tuple[int, ...] | None = None,
        width: int = 1,
        made: int | None = None,
    ) -> None: ...

    def line(
        self,
        xy: Sequence[Point],
        fill: tuple[int, ...] | None = None,
        width: int = 0,
        joint: str | None = None,
        made: int | None = None,
    ) -> None: ...


class _Picture:
    """A picture painted as the graphics card paints the track's triangles: opaque paint over
    what is there, see-through paint blended with it."""

    def __init__(self, picture: Image.Image, left: int = 0, top: int = 0) -> None:
        self._picture = picture
        self._draw = ImageDraw.Draw(picture)
        # The art pixel at its corner.
        self.left, self.top = left, top

    def polygon(
        self,
        xy: Sequence[Point],
        fill: float | tuple[int, ...] | None = None,
        outline: tuple[int, ...] | None = None,
        width: int = 1,
        made: int | None = None,
    ) -> None:
        if isinstance(fill, tuple) and len(fill) == 4 and fill[3] < 255:
            self._blend(fill, lambda draw: draw.polygon(xy, fill=fill[3]))
        else:
            self._draw.polygon(xy, fill=fill, outline=outline, width=width)

    def line(
        self,
        xy: Sequence[Point],
        fill: tuple[int, ...] | None = None,
        width: int = 0,
        joint: str | None = None,
        made: int | None = None,
    ) -> None:
        del made
        if fill is not None and len(fill) == 4 and fill[3] < 255:
            self._blend(fill, lambda draw: draw.line(xy, fill=fill[3], width=width, joint=joint))
        else:
            self._draw.line(xy, fill=fill, width=width, joint=joint)

    def bare(self, xy: Sequence[Point]) -> None:
        """Takes away what is painted there, so the ground under the picture shows."""
        self._draw.polygon(xy, fill=(0, 0, 0, 0))

    def _blend(self, fill: tuple[int, ...], shape: Callable[[ImageDraw.ImageDraw], None]) -> None:
        """Blends `fill` over the picture where `shape` draws, as see-through as its alpha."""
        mask = Image.new("L", self._picture.size, 0)
        shape(ImageDraw.Draw(mask))
        box = mask.getbbox()
        if box is None:
            return
        layer = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (*fill[:3], 0))
        layer.putalpha(mask.crop(box))
        self._picture.paste(Image.alpha_composite(self._picture.crop(box), layer), box[:2])


# How many floats each vertex of the track's triangles holds: where it lies, its colour, how far
# across the strip it belongs to it lies, from -1 at one side to 1 at the other (0 off a strip),
# a number from 0 to 1 the same for all of its shape, and what the shape is made of (MATERIALS).
TRIANGLE_FLOATS = 9
# What each colour track art paints is made of, which the graphics card gives its look: ballast,
# as on island platforms, its sloping shoulders, timber, rusty steel and bright steel; anything
# else is plain paint. Bridges and the ramps up to them are built of masonry, painted steel and
# concrete and timber. The track's own strips are made of track_ribbons.BED and what follows it.
PLAIN, BALLAST, SHOULDER, TIMBER, RUST, STEEL, MASONRY, PAINT = range(8)
MATERIALS: dict[tuple[int, ...], int] = {LOOK.ballast: BALLAST}


@dataclass(frozen=True)
class IslandLook:
    """What the island platforms of a station are built of: their top and what that is made of
    (MATERIALS), their edges by the track, how wide those are in art pixels and how long each of
    their pieces is in cells (0 for one piece all along)."""

    top: RGB
    top_made: int
    edge: RGB
    edge_made: int
    edge_width: float
    edge_piece: float


# The island platforms of a station at each level: gravel edged with timber planks, then stone
# flags with a coping, finer and paler the higher the level.
ISLAND_LOOKS = (
    IslandLook((190, 178, 150), BALLAST, (124, 92, 62), TIMBER, 0.4, 0.09),
    IslandLook((158, 152, 140), MASONRY, (194, 188, 174), MASONRY, 0.4, 0.0),
    IslandLook((162, 152, 132), MASONRY, (208, 198, 174), MASONRY, 0.45, 0.0),
    IslandLook((162, 156, 144), MASONRY, (210, 204, 188), MASONRY, 0.5, 0.0),
    IslandLook((184, 176, 160), MASONRY, (226, 220, 204), MASONRY, 0.5, 0.0),
)


def _pieces(line: Path, lifts: list[float], length: float) -> list[tuple[Path, list[float]]]:
    """The line cut into pieces about `length` long, each with the lifts of its points."""
    total = _lengths(line)[-1]
    count = max(1, round(total / length)) if length > 0 else 1
    if count == 1:
        return [(line, lifts)]
    return [_part(line, lifts, total * k / count, total * (k + 1) / count) for k in range(count)]


def _part(line: Path, lifts: list[float], start: float, stop: float) -> tuple[Path, list[float]]:
    """The line from `start` to `stop` along it, with the lift of each of its points."""
    lengths = _lengths(line)
    points: Path = []
    raised: list[float] = []
    for along in [start, *(a for a in lengths if start < a < stop), stop]:
        k = min(max(bisect.bisect_right(lengths, along) - 1, 0), len(line) - 2)
        span = (lengths[k + 1] - lengths[k]) or 1.0
        t = min(1.0, max(0.0, (along - lengths[k]) / span))
        (ax, ay), (bx, by) = line[k], line[k + 1]
        points.append((ax + (bx - ax) * t, ay + (by - ay) * t))
        raised.append(lifts[k] + (lifts[k + 1] - lifts[k]) * t)
    return points, raised


def _lay_paving(
    paint: Paint,
    line: Path,
    lifts: list[float],
    sides: tuple[float, float],
    cells: tuple[float, int],
    look: IslandLook,
) -> None:
    """An island platform's top lying on the ground from `sides[0]` to `sides[1]` left of the
    line, edged along both. `cells` is a cell's width in the picture's pixels and how many of
    them one pixel of the finest drawing takes."""
    near, far = sides
    cell, s = cells
    top = _raised_strip(line, lifts, near, far)
    paint.polygon(top, fill=(*look.top, 255), made=look.top_made)
    width = max(1, round(look.edge_width * s))
    sign = 1.0 if far > near else -1.0
    for edge in (near + sign * width / 2, far - sign * width / 2):
        for piece, raised in _pieces(line, lifts, look.edge_piece * cell):
            paint.line(
                _raised(_offset(piece, edge), raised),
                fill=(*look.edge, 255),
                width=width,
                made=look.edge_made,
            )


# How many floats each vertex of the triangles marking how far track is lifted holds: where it
# lies, then the lift.
LIFT_FLOATS = 3


@dataclass(frozen=True)
class TrackShapes:
    """Track as triangles for the graphics card (TrackArt.shapes), laid out `scale` pixels to an
    art pixel and `quality` times finer still from the corner of the chunk: its shadow and then
    the track itself, each vertex with its colour, from 0 to 1, in the order they are drawn, the
    maglev guideways last, from the vertex `guideways` on; triangles marking how far each
    stretch is lifted, in art pixels, over all it can cover; and more triangles like the track's
    for the near sides of its bridges and what braces them over the track (FRONT), which stand
    before the trains on them."""

    triangles: npt.NDArray[np.float32]
    lifts: npt.NDArray[np.float32]
    near: npt.NDArray[np.float32]
    scale: int
    quality: int
    guideways: int

    def packed(self) -> npt.NDArray[np.uint8]:
        """The shapes as bytes in the form of a chunk's pixels, rows of one pixel of four bytes,
        to go wherever drawn chunks go (railroads.ui.pixel.copies)."""
        parts = (self.triangles, self.lifts, self.near)
        counts = (*map(len, parts), self.scale, self.quality, self.guideways)
        head = np.array(counts, dtype=np.float32)
        floats = np.concatenate([head, *(part.ravel() for part in parts)])
        return floats.astype(np.float32).view(np.uint8).reshape(-1, 1, 4)

    @classmethod
    def unpacked(cls, packed: npt.NDArray[np.uint8]) -> Self:
        floats = np.ascontiguousarray(packed).reshape(-1).view(np.float32)
        triangles, lifts, near, scale, quality, guideways = (int(v) for v in floats[:6])
        sizes = (triangles, TRIANGLE_FLOATS), (lifts, LIFT_FLOATS), (near, TRIANGLE_FLOATS)
        ends = np.cumsum([count * each for count, each in sizes])
        parts = np.split(floats[6:], ends)[:3]
        return cls(
            *(part.reshape(-1, each) for part, (_, each) in zip(parts, sizes, strict=True)),
            scale,
            quality,
            guideways,
        )


def no_track() -> npt.NDArray[np.uint8]:
    """Shapes (TrackShapes.packed) of a chunk with no track."""
    empty = np.zeros((0, 1), dtype=np.float32)
    return TrackShapes(empty, empty, empty, 0, 0, 0).packed()


class _Painted:
    """A canvas recording what track art paints as triangles, each vertex as TrackShapes holds
    the track's."""

    def __init__(self, s: float) -> None:
        # How many of the picture's pixels make an art pixel, so each shape's number is the
        # same at every zoom.
        self._s = s
        self._painted: list[float] = []

    def polygon(
        self,
        xy: Sequence[Point],
        fill: float | tuple[int, ...] | None = None,
        outline: tuple[int, ...] | None = None,
        width: int = 1,
        made: int | None = None,
    ) -> None:
        if outline is not None:
            self._coloured(_sided_triangles(xy), outline, made)
            xy = _inset(xy, width)
        assert isinstance(fill, tuple)
        self._coloured(_sided_triangles(xy), fill, made)

    def line(
        self,
        xy: Sequence[Point],
        fill: tuple[int, ...] | None = None,
        width: int = 0,
        joint: str | None = None,
        made: int | None = None,
    ) -> None:
        assert fill is not None
        self._coloured(_wide_line(xy, width, joint == "curve"), fill, made)

    def _coloured(
        self, corners: list[tuple[float, float, float]], fill: tuple[int, ...], made: int | None
    ) -> None:
        if not corners:
            return
        r, g, b, a = (v / 255 for v in fill)
        material = float(MATERIALS.get(tuple(fill[:3]), PLAIN) if made is None else made)
        x0, y0, _ = corners[0]
        seed = _seed(x0 / self._s, y0 / self._s)
        for x, y, across in corners:
            self._painted.extend((x, y, r, g, b, a, across, seed, material))

    def taken(self) -> FloatArray:
        """The triangles painted since they were last taken."""
        triangles = np.array(self._painted, dtype=np.float64).reshape(-1, TRIANGLE_FLOATS)
        self._painted.clear()
        return triangles


class _Recorder(_Painted):
    """A canvas recording what track art draws as triangles (TrackShapes): its own drawing,
    `shadow`'s and `heights`', and that of the `near` sides of bridges."""

    def __init__(self, s: float, left: int = 0, top: int = 0) -> None:
        super().__init__(s)
        # The art pixel at its corner.
        self.left, self.top = left, top
        self._shadow: list[float] = []
        self._blocks: list[FloatArray] = []
        self._blocked = 0
        self._lifts: list[float] = []
        self._guideways = 0
        self.shadow = _Marks(self._shadow, None)
        self.heights = _Marks(self._lifts, 0.0)
        self.near = _Painted(s)

    def ribbons(self, strips: list[FloatArray], origin: tuple[int, int]) -> None:
        """Draws strips of the track's own (railroads.ui.pixel.track_ribbons), triangles in art
        pixels of the picture, from `origin` on."""
        if not strips:
            return
        block = np.concatenate(strips)
        block[:, 0] = (block[:, 0] - origin[0]) * self._s
        block[:, 1] = (block[:, 1] - origin[1]) * self._s
        self.lay(block)

    def lay(self, block: FloatArray) -> None:
        """Draws triangles that lie in the picture already."""
        self._flush()
        self._blocks.append(block)
        self._blocked += len(block)

    def _flush(self) -> None:
        block = self.taken()
        if len(block):
            self._blocks.append(block)
            self._blocked += len(block)

    def start_guideways(self) -> None:
        """Takes what is drawn from now on for the maglev guideways (TrackShapes)."""
        self._flush()
        self._guideways = self._blocked

    def shapes(self, scale: int, quality: int) -> TrackShapes:
        shadow = np.array(self._shadow, dtype=np.float32).reshape(-1, 2)
        dark = np.zeros((len(shadow), TRIANGLE_FLOATS - 2), dtype=np.float32)
        dark[:, 3] = SHADOW
        self._flush()
        blocks = [each.astype(np.float32) for each in self._blocks]
        triangles = np.concatenate([np.hstack([shadow, dark]), *blocks])
        lifts = np.array(self._lifts, dtype=np.float32).reshape(-1, LIFT_FLOATS)
        near = self.near.taken().astype(np.float32)
        return TrackShapes(triangles, lifts, near, scale, quality, len(shadow) + self._guideways)


class _Marks:
    """A canvas recording only where polygons lie, as triangles, each vertex with the polygon's
    fill when `valued` is not None."""

    def __init__(self, into: list[float], valued: float | None) -> None:
        self._into = into
        self._valued = valued

    def polygon(
        self,
        xy: Sequence[Point],
        fill: float | tuple[int, ...] | None = None,
        outline: tuple[int, ...] | None = None,
        width: int = 1,
    ) -> None:
        del outline, width
        for x, y in _triangles(xy):
            self._into += (x, y) if self._valued is None else (x, y, float(fill or 0.0))

    def line(
        self,
        xy: Sequence[Point],
        fill: tuple[int, ...] | None = None,
        width: int = 0,
        joint: str | None = None,
    ) -> None:
        raise NotImplementedError


def _seed(x: float, y: float) -> float:
    """A number from 0 to 1 for a shape whose first corner lies at (`x`, `y`) in art pixels,
    the same at every zoom."""
    key = (round(x * 8) * 73856093) ^ (round(y * 8) * 19349663)
    return (key & 0xFFFF) / 0xFFFF


def _sided_triangles(xy: Sequence[Point]) -> list[tuple[float, float, float]]:
    """The corners of triangles filling a polygon (_triangles), each with how far across its
    strip it lies: 1 on the strip's first side, -1 on its other, 0 off a strip."""
    corners = _triangles(xy)
    if not isinstance(xy, _Strip):
        return [(x, y, 0.0) for x, y in corners]
    sides = (1.0, 1.0, -1.0, 1.0, -1.0, -1.0)
    return [(x, y, sides[k % 6]) for k, (x, y) in enumerate(corners)]


def _triangles(xy: Sequence[Point]) -> list[Point]:
    """The corners of triangles filling a polygon: a strip (_Strip) as the quads between its two
    sides, any other polygon, which track art draws only convex, as a fan."""
    points = list(xy)
    triangles: list[Point] = []
    if isinstance(xy, _Strip):
        half = len(points) // 2
        side, other = points[:half], points[half:][::-1]
        for i in range(half - 1):
            a, b, c, d = side[i], side[i + 1], other[i + 1], other[i]
            triangles += (a, b, c, a, c, d)
        return triangles
    for i in range(1, len(points) - 1):
        triangles += (points[0], points[i], points[i + 1])
    return triangles


def _wide_line(xy: Sequence[Point], width: float, joined: bool) -> list[tuple[float, float, float]]:
    """The corners of triangles drawing a line `width` wide along the points, its stretches
    joined across the outside of each bend where `joined`, each with how far across the line it
    lies, from -1 to 1."""
    half = width / 2
    triangles: list[tuple[float, float, float]] = []
    normals: list[tuple[Point, Point] | None] = []
    for (x0, y0), (x1, y1) in itertools.pairwise(xy):
        length = math.hypot(x1 - x0, y1 - y0)
        if length == 0:
            continue
        nx, ny = -(y1 - y0) / length * half, (x1 - x0) / length * half
        a, b = (x0 + nx, y0 + ny, 1.0), (x1 + nx, y1 + ny, 1.0)
        c, d = (x1 - nx, y1 - ny, -1.0), (x0 - nx, y0 - ny, -1.0)
        triangles += (a, b, c, a, c, d)
        normals.append(((x1, y1), (nx, ny)))
    if joined:
        for before, after in itertools.pairwise(normals):
            assert before is not None and after is not None
            (x, y), (n0x, n0y) = before
            n1x, n1y = after[1]
            triangles += ((x, y, 0.0), (x + n0x, y + n0y, 1.0), (x + n1x, y + n1y, 1.0))
            triangles += ((x, y, 0.0), (x - n0x, y - n0y, -1.0), (x - n1x, y - n1y, -1.0))
    return triangles


def _inset(xy: Sequence[Point], by: float) -> list[Point]:
    """A convex polygon with each side moved `by` inwards."""
    points = list(xy)
    area = sum(
        x0 * y1 - x1 * y0
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1], strict=True)
    )
    closed = [points[-1], *points, points[0]]
    moved = _moved(closed, by if area > 0 else -by)
    return moved[1:-1]

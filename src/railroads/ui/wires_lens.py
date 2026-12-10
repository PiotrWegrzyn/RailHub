"""The wires lens: the map a little dimmed, a glowing yellow line along track with overhead wires,
a thin pale one along track without them, and a red sign wherever the wires stop while plain
track goes on, where an electric train cannot go further (railroads.sim.track_network)."""

import math
from dataclasses import dataclass

import numpy as np
from imgui_bundle import imgui

from railroads.kept import KeptFor
from railroads.sim.constructions import Constructions, Track
from railroads.sim.grids import Cell, FloatArray, Grid
from railroads.ui.iso_camera import LOOKS, PIXEL_CELL_WIDTH, TILT, IsoCamera, Vec2
from railroads.ui.palette import Rgba
from railroads.ui.pixel.track_art import TrackArt, centre_line
from railroads.ui.theme import rgba_u32

WIRED_COLOR: Rgba = (1.0, 0.8, 0.2, 1.0)
PLAIN_COLOR: Rgba = (0.72, 0.68, 0.61, 1.0)
GAP_COLOR: Rgba = (0.78, 0.17, 0.12, 1.0)
# The light along the middle of the wired line; the glow round it, laid in layers each as
# many times as wide as the line as GLOW says; and the wash dimming the map under the lens.
LIGHT_COLOR: Rgba = (1.0, 0.96, 0.78, 0.9)
GLOW_COLOR: Rgba = (1.0, 0.68, 0.12, 0.045)
GLOW = (7.5, 6.5, 5.6, 4.7, 3.9, 3.2, 2.5)
LINE_EDGE: Rgba = (0.3, 0.17, 0.03, 0.75)
DIM_COLOR: Rgba = (0.05, 0.06, 0.1, 0.36)
# The sign where the wires stop: its rim, and the shadow it casts.
SIGN_RIM: Rgba = (0.96, 0.92, 0.86, 1.0)
SIGN_SHADOW: Rgba = (0.0, 0.0, 0.0, 0.35)

# The most pieces one line runs along, so what lies off the screen is left out in parts, and the
# least a line turns, in radians, for a point of it to be kept.
CHAIN_PIECES = 16
LEAST_TURN = 0.01
# How far along plain track branching off wired track the sign stands.
BRANCH_SIGN = 0.95

WIRES_TITLE = "Overhead wires"
WIRES_LEGEND: tuple[tuple[Rgba, str, bool], ...] = (
    (WIRED_COLOR, "wired", False),
    (PLAIN_COLOR, "no wires", False),
    (GAP_COLOR, "wires stop", False),
)
WIRES_HELP = (
    "Electric engines run only under overhead wires, so an electric train goes only as far as\n"
    "the yellow track. A red sign shows where the wires stop while track without them goes on:\n"
    "an electric train cannot pass it. Lay electrified track over the pale stretch to close it.\n"
    "Stations let electric trains through whatever track joins them."
)


@dataclass(frozen=True)
class Line:
    """Pieces of track running on one into the next, each with whether the line runs from its
    first end to its second; whether they have wires; and whether the line comes to its end at
    its start and its stop, with no track like its own going on from there."""

    wired: bool
    pieces: list[tuple[Track, bool]]
    ends: tuple[bool, bool]


@dataclass(frozen=True, eq=False)
class Wires:
    """The track with rails, that through stations included, as lines, and where wires stop while
    plain track goes on: the plain piece and how far along it from its first end the sign
    stands."""

    lines: list[Line]
    gaps: list[tuple[Track, float]]


def wires_of(constructions: Constructions) -> Wires:
    """The wired and plain track and the gaps between them, kept until the railway changes."""
    return _WIRES.get(constructions, constructions.railway_version, lambda: _find(constructions))


_WIRES: KeptFor[Constructions, Wires] = KeptFor(weak=True)


def _find(constructions: Constructions) -> Wires:
    grid = constructions.tile_map.grid
    pieces = [piece for piece in constructions.track() if piece.rails]
    stations = {*constructions.every_station_cell(), *constructions.every_shed_cell()}

    def joined(cell: Cell, point: int) -> list[Track]:
        beyond, entry = grid.track_exit(cell, point)
        return [p for p in constructions.track_at(beyond) if p.rails and entry in p.ends]

    for cell in sorted(stations):
        ends = constructions.station_ends(cell)
        wired = any(p.electric for point in ends for p in joined(cell, point))
        pieces.append(Track(cell, ends, electric=wired))
    meeting: dict[tuple[Cell, int], list[Track]] = {}
    for piece in pieces:
        for point in piece.ends:
            meeting.setdefault(_edge(grid, piece.cell, point), []).append(piece)
    return Wires(_lines(grid, pieces, meeting), _gaps(grid, meeting))


def _gaps(grid: Grid, meeting: dict[tuple[Cell, int], list[Track]]) -> list[tuple[Track, float]]:
    """Where wires stop while plain track goes on: where they end altogether, right at that end;
    where the wired track runs on and plain track only branches off it, BRANCH_SIGN of the way
    along each branch, clear of the wired track, or half way if it branches off at both ends."""
    gaps: dict[Track, list[float]] = {}
    for edge, found in sorted(meeting.items()):
        wired = {piece.cell for piece in found if piece.electric}
        plain = [piece for piece in found if not piece.electric]
        if not wired or not plain:
            continue
        for piece in plain if len(wired) == 2 else plain[:1]:
            share = float(_edge(grid, piece.cell, piece.ends[0]) != edge)
            if len(wired) == 2:
                share = abs(share - BRANCH_SIGN)
            gaps.setdefault(piece, []).append(share)
    both = sorted((1 - BRANCH_SIGN, BRANCH_SIGN))
    return [
        (piece, share)
        for piece, shares in gaps.items()
        for share in ([0.5] if sorted(shares) == both else shares)
    ]


def _edge(grid: Grid, cell: Cell, point: int) -> tuple[Cell, int]:
    """One name for the point track leaves a cell by and the one it comes into the next by."""
    return min((cell, point), grid.track_exit(cell, point))


def _lines(
    grid: Grid, pieces: list[Track], meeting: dict[tuple[Cell, int], list[Track]]
) -> list[Line]:
    """The pieces joined into lines up to CHAIN_PIECES long, each running on into a piece with
    wires, or without, like its own in the cell beyond."""
    left = set(pieces)

    def run(piece: Track, point: int, most: int) -> list[tuple[Track, bool]]:
        found: list[tuple[Track, bool]] = []
        while len(found) < most:
            edge = _edge(grid, piece.cell, point)
            onto = next(
                (
                    other
                    for other in meeting[edge]
                    if other in left
                    and other.cell != piece.cell
                    and other.electric == piece.electric
                ),
                None,
            )
            if onto is None:
                break
            left.remove(onto)
            forward = _edge(grid, onto.cell, onto.ends[0]) == edge
            found.append((onto, forward))
            piece, point = onto, onto.ends[1 if forward else 0]
        return found

    def stops(piece: Track, point: int) -> bool:
        found = meeting[_edge(grid, piece.cell, point)]
        return sum(other.electric == piece.electric for other in found) == 1

    lines = []
    for piece in pieces:
        if piece not in left:
            continue
        left.remove(piece)
        after = run(piece, piece.ends[1], CHAIN_PIECES - 1)
        before = run(piece, piece.ends[0], CHAIN_PIECES - 1 - len(after))
        line = [(other, not forward) for other, forward in reversed(before)]
        line += [(piece, True), *after]
        (first, along), (last, onward) = line[0], line[-1]
        ends = stops(first, first.ends[0 if along else 1]), stops(last, last.ends[int(onward)])
        lines.append(Line(piece.electric, line, ends))
    return lines


@dataclass(frozen=True, eq=False)
class _Paths:
    """The lines as they are drawn, each with its points in the plane and how many art pixels
    each is lifted, and the gaps' points and lifts likewise."""

    lines: list[tuple[Line, FloatArray, FloatArray]]
    gaps: list[tuple[float, float, float]]


_PATHS: KeptFor[Wires, _Paths] = KeptFor(weak=True)


def _trace(constructions: Constructions, wires: Wires, art: TrackArt | None) -> _Paths:
    """The lines along the track as the track art draws it, or zoomed out too far for it (`art`
    None) along the same curves on flat ground."""
    grid = constructions.tile_map.grid
    steps = grid.track_steps()
    look = LOOKS[grid.kind]
    cos, sin = math.cos(math.radians(look.angle_deg)), math.sin(math.radians(look.angle_deg))
    matrix = np.array([[cos, -sin], [sin * TILT, cos * TILT]])

    def path(piece: Track) -> FloatArray:
        if art is None:
            line = centre_line(grid, steps, matrix, piece, 0.0)
            return np.array([(x, y, 0.0) for x, y in line])
        return np.column_stack([np.array(art.centre_of(piece)), art.lifts_of(piece)])

    lines = []
    for line in wires.lines:
        parts = [path(piece) if forward else path(piece)[::-1] for piece, forward in line.pieces]
        points = _turning(np.concatenate([parts[0], *(part[1:] for part in parts[1:])]))
        lines.append((line, points[:, :2], points[:, 2]))
    gaps = []
    for piece, share in wires.gaps:
        points = path(piece)
        steps_on = np.hypot(*np.diff(points[:, :2], axis=0).T)
        along = np.concatenate([[0.0], np.cumsum(steps_on)])
        x, y, lift = (float(np.interp(share * along[-1], along, axis)) for axis in points.T)
        gaps.append((x, y, lift))
    return _Paths(lines, gaps)


def _turning(points: FloatArray) -> FloatArray:
    """The ends of a line and the points it turns at, as it is drawn: those along a straight
    stretch are left out."""
    drawn = [(x * PIXEL_CELL_WIDTH, y * PIXEL_CELL_WIDTH * TILT - z) for x, y, z in points.tolist()]
    kept = [0]
    heading: float | None = None
    for k in range(1, len(drawn)):
        (x0, y0), (x1, y1) = drawn[k - 1], drawn[k]
        way = math.atan2(y1 - y0, x1 - x0)
        if heading is not None and abs(math.remainder(way - heading, math.tau)) > LEAST_TURN:
            kept.append(k - 1)
            heading = way
        heading = way if heading is None else heading
    return points[[*kept, len(drawn) - 1]]


def draw_wires(
    draw_list: imgui.ImDrawList,
    constructions: Constructions,
    camera: IsoCamera,
    art: TrackArt | None,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
) -> None:
    """The wires lens over the map: a light wash, the plain track's thin line, the wired track's
    glowing one and a sign where the wires stop. `art` is the track art the map is drawn with,
    None zoomed out too far for it."""
    (left, top), (right, bottom) = clip
    draw_list.add_rect_filled((left, top), (right, bottom), rgba_u32(DIM_COLOR))
    wires = wires_of(constructions)
    paths = _PATHS.get(
        wires, (art, art and art.elevation), lambda: _trace(constructions, wires, art)
    )
    scale = camera.pixel_scale
    width = max(2.0, 1.2 + camera.cell_width * 0.028)
    margin = camera.cell_width
    shown: dict[bool, list[tuple[list[imgui.ImVec2], tuple[bool, bool]]]] = {True: [], False: []}
    for line, plane, lifts in paths.lines:
        xs, ys = camera.to_screen(plane[:, 0], plane[:, 1], center)
        ys = ys - lifts * scale
        if xs.max() < left - margin or xs.min() > right + margin:
            continue
        if ys.max() < top - margin or ys.min() > bottom + margin:
            continue
        points = zip(xs.tolist(), ys.tolist(), strict=True)
        shown[line.wired].append(([imgui.ImVec2(x, y) for x, y in points], line.ends))
    layers = [(False, max(1.5, width * 0.6), PLAIN_COLOR)]
    layers += [(True, width * wider, GLOW_COLOR) for wider in GLOW]
    layers += [(True, width + 1.6, LINE_EDGE), (True, width, WIRED_COLOR)]
    if width >= 3:
        layers.append((True, width * 0.35, LIGHT_COLOR))
    for wired, thickness, colour in layers:
        shade = rgba_u32(colour)
        for points, ends in shown[wired]:
            draw_list.add_polyline(points, shade, thickness, 0)
            if wired and ends[0]:
                _round_off(draw_list, points[1], points[0], thickness / 2, shade)
            if wired and ends[1]:
                _round_off(draw_list, points[-2], points[-1], thickness / 2, shade)
    radius = min(15.0, max(5.5, 4.0 + camera.cell_width * 0.09))
    for x, y, lift in paths.gaps:
        sx, sy = camera.to_screen(x, y, center)
        sy -= lift * scale
        if left - radius <= sx <= right + radius and top - radius <= sy <= bottom + radius:
            _draw_sign(draw_list, sx, sy, radius)


def _round_off(
    draw_list: imgui.ImDrawList,
    before: imgui.ImVec2,
    end: imgui.ImVec2,
    radius: float,
    shade: int,
) -> None:
    """A half circle closing off the end of a line coming from `before`, its edges left sharp so
    no seam shows where it meets the line."""
    way = math.atan2(end.y - before.y, end.x - before.x)
    draw_list.push_draw_flag(imgui.ImDrawFlags_.aa_fill.value, False)
    draw_list.path_arc_to(end, radius, way - math.pi / 2, way + math.pi / 2, 16)
    draw_list.path_fill_convex(shade)
    draw_list.pop_draw_flag()


def _draw_sign(draw_list: imgui.ImDrawList, x: float, y: float, radius: float) -> None:
    """A round red enamel sign with a pale rim and a pale bar across it, no entry for electric
    trains."""
    draw_list.add_circle_filled((x, y + radius * 0.18), radius * 1.18, rgba_u32(SIGN_SHADOW), 32)
    draw_list.add_circle_filled((x, y), radius, rgba_u32(SIGN_RIM), 32)
    draw_list.add_circle_filled((x, y), radius * 0.84, rgba_u32(GAP_COLOR), 32)
    across, up = radius * 0.52, radius * 0.15
    draw_list.add_rect_filled(
        (x - across, y - up), (x + across, y + up), rgba_u32(SIGN_RIM), radius * 0.06
    )

"""Stations at each of their levels, drawn as lit models (railroads.ui.pixel.art.lit_scene) after
real ones, several looks to a level:

1. timber depots of country places (railroads.ui.pixel.art.timber_depots);
2. brick and stone depots of small towns (brick_depots);
3. stations of towns, each with a tower (tower_stations);
4. stations of cities (city_stations);
5. the great stations of their countries (grand_stations).

On the platform of every one stands its station master, in a top hat and facing the track.

A station is drawn turned along the track through it, for each way track runs on the screen
(TURNED_LINES), in pictures that lie over one another: its platform and the yard behind it, which
lie on the ground under the track; what stands on them; and what reaches over the track, such as
a footbridge, which trains pass under, for each width of track. All of them are drawn from the
middle of the track nearest the platform, so one picture of the first two fits any width of
track: wider track only moves them back (railroads.ui.pixel.track_art.station_spot).

Looks are built in metres with u along the track, v across it towards the viewer, the platform at
-v from the track along v = 0, and z up (railroads.ui.pixel.art.station_parts)."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache, partial

from railroads.ui.pixel.art.brick_depots import (
    footbridge,
    silver_roofed_station,
    skirted_station,
    spired_station,
)
from railroads.ui.pixel.art.city_stations import domed_station, long_station, tudor_station
from railroads.ui.pixel.art.grand_stations import crowned_tower_station, twin_towered_station
from railroads.ui.pixel.art.lit_scene import CELL_METRES, Lighting, Part, Scene, drawn, lit
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import EDGE_FROM_TRACK
from railroads.ui.pixel.art.timber_depots import freight_depot, long_depot, round_ended_depot
from railroads.ui.pixel.art.tower_stations import bell_tower_station, spire_station
from railroads.ui.pixel.track_art import track_across

# For each way track runs on the screen, which way along it u points, in degrees on the ground:
# chosen so a station stands behind track running across or slanting and to the left of track
# running up and down (railroads.ui.pixel.track_art.station_side).
TURNED_LINES = {"across": 0, "falling": 60, "rising": 300, "upright": 270}

# How much light the pale paving of a platform throws back up on what stands by it
# (railroads.ui.pixel.art.lit_scene.Scene.bounce).
BOUNCE = 0.10

# How far past the middle of the furthest track a footbridge comes down, in metres.
FAR_SIDE = 5.6


@dataclass(frozen=True)
class Look:
    """One way a station looks: its name, what builds it, which of its ends along u is its better
    one, 1 or -1, to turn to the viewer where one is, and what builds what of it reaches over the
    track down to a number of metres past the middle of the track nearest it, if anything does."""

    name: str
    build: Callable[[Scene], None]
    near: int = 1
    over: Callable[[Scene, float], None] | None = None


# The looks a station of each level may take.
LOOKS: tuple[tuple[Look, ...], ...] = (
    (
        Look("long_depot", long_depot, -1),
        Look("round_depot", round_ended_depot),
        Look("freight_depot", freight_depot),
    ),
    (
        Look("skirted", skirted_station),
        Look("silver_roofed", silver_roofed_station),
        Look("spired", spired_station, over=footbridge),
    ),
    (Look("spire", spire_station), Look("bell_tower", bell_tower_station)),
    (
        Look("long", long_station),
        Look("tudor", tudor_station),
        Look("domed", domed_station),
    ),
    (Look("twin_towered", twin_towered_station), Look("crowned_tower", crowned_tower_station)),
)


# How far the houses of each level's looks reach along their track, either way from their middle,
# and back from it, in metres. Nothing of the streets round a station stands there.
REACHES: tuple[tuple[float, float], ...] = (
    (20.0, 20.5),
    (21.0, 24.0),
    (25.0, 25.0),
    (30.0, 28.0),
    (30.0, 29.0),
)


def station_sprite(look: Look, line: str) -> str:
    """The sprite of what stands on a station's platform, its house first of all, on track running
    `line` on the screen."""
    return f"station_{look.name}_{line}"


def station_ground(look: Look, line: str) -> str:
    """The sprite of the platform and yard of such a station, lying under it."""
    return f"station_{look.name}_{line}_ground"


def station_over(look: Look, line: str, tracks: int) -> str:
    """The sprite of what of such a station reaches over as many `tracks` side by side."""
    return f"station_{look.name}_{line}_over_{tracks}"


def station_shade(look: Look, line: str, tracks: int) -> str:
    """The sprite of the shadow that casts on the track and the ground under it."""
    return f"station_{look.name}_{line}_shade_{tracks}"


def is_over(name: str) -> bool:
    """Whether a sprite among STATION_OVERS is of what reaches over the track, not its shadow."""
    return "_over_" in name


def _turn(look: Look, line: str) -> tuple[float, bool]:
    """How a look is turned for track running one way: its heading, and whether it is mirrored
    along the track so its better end is the one nearer the viewer."""
    heading = TURNED_LINES[line]
    mirrored = line in (("falling",) if look.near < 0 else ("rising", "upright"))
    return (heading + 180) % 360 if mirrored else heading, mirrored


@cache
def _lighting(look: Look, line: str) -> Lighting:
    """A station lit. Its shadows past the edge of its platform fall over the track and are drawn
    with what stands."""
    s = Scene()
    s.bounce = BOUNCE
    s.covered = (-EDGE_FROM_TRACK, 2 * CELL_METRES)
    look.build(s)
    return lit(s, *_turn(look, line))


def _drawn(look: Look, line: str, part: Part) -> Sprite:
    return drawn(_lighting(look, line), part)


def _over(look: Look, line: str, tracks: int, part: Part) -> Sprite:
    """What of a station reaches over the track, or its shadow on the ground alone."""
    assert look.over is not None
    s = Scene()
    s.bounce = BOUNCE
    look.over(s, track_across(tracks) * CELL_METRES + FAR_SIDE)
    return drawn(lit(s, *_turn(look, line)), part)


EVERY_LOOK = tuple(look for looks in LOOKS for look in looks)

# The platforms and yards of stations, lying flat on the ground under the track.
STATION_GROUNDS: dict[str, Callable[[], Sprite]] = {
    station_ground(look, line): partial(_drawn, look, line, Part.GROUND)
    for look in EVERY_LOOK
    for line in TURNED_LINES
}

# What of stations reaches over the track and what shadow it casts there, for each number of
# tracks side by side.
STATION_OVERS: dict[str, Callable[[], Sprite]] = {
    name(look, line, tracks): partial(_over, look, line, tracks, part)
    for look in EVERY_LOOK
    if look.over is not None
    for line in TURNED_LINES
    for tracks in (1, 2, 4)
    for name, part in ((station_over, Part.SHORT), (station_shade, Part.GROUND))
}

STATIONS: dict[str, Callable[[], Sprite]] = {
    **{
        station_sprite(look, line): partial(_drawn, look, line, Part.SHORT)
        for look in EVERY_LOOK
        for line in TURNED_LINES
    },
    **STATION_GROUNDS,
    **STATION_OVERS,
}

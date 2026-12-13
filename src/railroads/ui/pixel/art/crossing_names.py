"""The names of the sprites of what stands at level crossings
(railroads.ui.pixel.art.level_crossings), apart from what draws them, which the game never loads."""

# What the name of each of them begins with, and what closes a road on one side of its track.
CROSSING = "crossing_"
SIDE_LOOKS = ("gates", "booms", "halves", "cross")


def side_heading(way: int) -> float:
    """The way a road runs away from the track where it is seen `way`, one of six, in degrees from
    straight across the map towards straight down it."""
    return 30.0 + 60.0 * way


def side_name(look: str, way: int) -> str:
    """The sprite of what stands on one side of a crossing, its road running away from the track
    `way` (side_heading)."""
    return f"{CROSSING}{look}_{way % 6}"


def hut_name(look: str) -> str:
    return f"{CROSSING}hut_{look}"

"""What a ladder is: the kinds of building it raises one step at a time, where they grow, how
likely, and how they merge and rise (Ladder, Merge, Rise)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import IntEnum

from railroads.sim.constructions import BuildingKind
from railroads.sim.points import Points
from railroads.sim.surroundings import Land


class TownLevel(IntEnum):
    """How big a place is by the population points in its neighbourhood: every building that
    needs people around asks for one of these, and the church there rises with it: a parish
    church in a town, a basilica in a city, a cathedral in a big city and, in the first
    metropolis, St. Peter's Basilica."""

    VILLAGE = 2
    TOWN = 15
    CITY = 35
    BIG_CITY = 65
    METROPOLIS = 100

    @property
    def title(self) -> str:
        return self.name.lower().replace("_", " ")


def town_needed(points: Points, needed: int) -> str:
    """What a building needs of some points nearby, in words: a level of town for people."""
    if points == Points.POPULATION and needed in TownLevel:
        level = TownLevel(needed)
        return f"a {level.title} ({needed} population points nearby)"
    return f"{needed} {points.value} points nearby"


@dataclass(frozen=True, slots=True)
class Merge:
    """How many of a kind a neighbourhood needs before they merge into the next kind, and how
    many of them the merge pulls down; `into` names what they merge into where it stands on
    another ladder, as fisheries merge into a port."""

    needed: int
    pulled_down: int
    into: BuildingKind | None = None


@dataclass(frozen=True, slots=True)
class Rise:
    """The population a neighbourhood must hold for a building to become the next kind, and
    whether the map only ever gets one of that kind, for the first to get there."""

    people: int
    only_one: bool = False


@dataclass(frozen=True, slots=True)
class Ladder:
    """A line of buildings that grows: a turn puts up the first kind, and merges climb it."""

    kinds: tuple[BuildingKind, ...]
    land: Land
    # The chance a turn puts one up in a cell, before what is around it, in CHANCE_UNITs.
    base: float = 0.0
    # What each satisfied building of its first kind in a cell adds to the chance of another
    # there, in CHANCE_UNITs, by the square of its satisfaction; for homes what each served point of
    # population adds per doubling of what draws them. None only in games saved before every ladder
    # had its own.
    own_pull: float | None = None
    # Points the neighbourhood must hold before the ladder has any chance there.
    needs: Mapping[Points, int] = field(default_factory=dict)
    merges: Mapping[BuildingKind, Merge] = field(default_factory=dict)
    # The most of the first kind one cell, and one neighbourhood, may hold, beyond what fits.
    most_per_cell: int | None = None
    # Whether most_per_cell counts every kind on the ladder, and merges never put a second
    # building of it in a cell.
    one_per_cell: bool = False
    most_nearby: int | None = None
    skyscrapers: bool = False
    # The first year it grows, and if it is rare, one on the map for this many land cells at most.
    from_year: int = 0
    land_cells_each: int | None = None
    # New ones keep at least this many cells past any building on the ladder.
    apart: int | None = None
    # Kinds that climb the ladder by the people around them rather than by merging.
    rises: Mapping[BuildingKind, Rise] = field(default_factory=dict)
    # Grows only where the neighbourhood holds fewer population points than this.
    crowded_at: int | None = None
    # How many years its buildings last starving (railroads.sim.dying.dies_after), when not the
    # usual DIE_AFTER_MONTHS there.
    starving_years: int | None = None

    @property
    def name(self) -> str:
        return self.kinds[0].value

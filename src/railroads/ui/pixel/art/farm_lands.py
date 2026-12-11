"""The farms animals are kept on and the ground each stands on (railroads.ui.pixel.art.pastures):
the farm, its buildings, fences and animals, one sprite, and its ground another under it, which lies
in clumps where a minor river runs through the farm (railroads.ui.pixel.farm_lands)."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from railroads.sim.constructions import BuildingKind
from railroads.ui.pixel.art.groves import _metres
from railroads.ui.pixel.art.herds import (
    CATTLE_POND,
    cattle_ranch_laid_out,
    chicken_farm_laid_out,
    pig_farm_laid_out,
)
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.pastures import (
    CLUMPS,
    Pasture,
    Trodden,
    hen_yard,
    hillside,
    meadow,
    pig_ground,
)
from railroads.ui.pixel.art.sheep_farm import sheep_farm_laid_out


@dataclass(frozen=True)
class Land:
    """The ground of one kind of animal farm: what its sprites are named after, how its farm is laid
    out, drawing it and giving back the ground trodden on it, how the ground is dressed, a seed for
    what is left to chance, and where the farm's buildings stand, under which a minor river runs out
    of sight: rounds of it, each where its middle lies from the cell's and how far it reaches, in
    art pixels on the ground."""

    name: str
    laid_out: Callable[[], tuple[Sprite, list[Trodden]]]
    dressed: Callable[..., None]
    seed: int
    built: tuple[tuple[float, float, float], ...]
    pond: tuple[float, float, float, float] | None = None

    def farm(self) -> Sprite:
        """The farm without its ground."""
        return self.laid_out()[0]

    def whole(self) -> Sprite:
        """All its ground, round the middle of the cell."""

        def drawn() -> Sprite:
            field = Pasture(self.seed)
            trodden = self.laid_out()[1]
            if self.pond is None:
                self.dressed(field, trodden)
            else:
                self.dressed(field, trodden, self.pond)
            return field.picture()

        return _metres(drawn)

    def clump(self, index: int) -> Sprite:
        """A clump of its ground, round its own middle."""

        def drawn() -> Sprite:
            field = Pasture(self.seed * 10 + index, clump=True)
            self.dressed(field)
            return field.picture()

        return _metres(drawn)

    @property
    def clumps(self) -> str:
        """What its clumps are named, but for their number."""
        return f"{self.name}_clump"

    def sprites(self) -> dict[str, Callable[[], Sprite]]:
        """Every sprite of the ground, by name."""
        return {
            self.name: self.whole,
            **{f"{self.clumps}_{n}": partial(self.clump, n) for n in range(CLUMPS)},
        }


LANDS: dict[BuildingKind, Land] = {
    BuildingKind.CATTLE_RANCH: Land(
        "cattle_land",
        cattle_ranch_laid_out,
        meadow,
        61,
        ((-1.6, -11.0, 2.8), (2.2, -8.8, 2.8), (6.0, -6.6, 2.8), (9.8, -4.4, 2.8)),
        CATTLE_POND,
    ),
    BuildingKind.SHEEP_FARM: Land(
        "sheep_land",
        sheep_farm_laid_out,
        hillside,
        67,
        (
            (-2.6, -11.4, 2.6),
            (0.6, -9.6, 2.6),
            (3.8, -7.8, 2.6),
            (7.0, -6.0, 2.6),
            (9.4, -4.2, 2.4),
        ),
    ),
    BuildingKind.CHICKEN_FARM: Land(
        "chicken_land",
        chicken_farm_laid_out,
        hen_yard,
        65,
        ((-4.2, -5.4, 2.0), (-1.4, -3.8, 2.0), (1.4, -2.2, 2.0), (4.2, -0.6, 2.0), (7.6, 1.4, 2.2)),
    ),
    BuildingKind.PIG_FARM: Land(
        "pig_land",
        pig_farm_laid_out,
        pig_ground,
        63,
        (
            (-8.8, -5.0, 2.4),
            (-6.2, -6.6, 2.4),
            (-3.6, -8.2, 2.4),
            (-1.0, -9.8, 2.4),
            (1.4, -11.2, 2.2),
        ),
    ),
}
# Every sprite of their ground, by name.
LAND_SPRITES = {name: draw for land in LANDS.values() for name, draw in land.sprites().items()}

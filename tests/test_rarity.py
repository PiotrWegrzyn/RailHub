import pytest

from railroads.sim.constructions import BuildingKind
from railroads.sim.ports import Tier
from railroads.sim.rarity import RARITY, WEIGHT_TARGETS


def test_every_building_has_a_rarity() -> None:
    kinds = set(RARITY)

    assert kinds == set(BuildingKind)


@pytest.mark.parametrize(
    ("kind", "rarity"),
    [
        (BuildingKind.CHURCH, Tier.RARE),
        (BuildingKind.HOTEL, Tier.EPIC),
        (BuildingKind.COLA_BOTTLER, Tier.RARE),
    ],
)
def test_the_rarities_set_by_hand(kind: BuildingKind, rarity: Tier) -> None:
    assert RARITY[kind] == rarity


def test_a_big_works_is_a_rarity_rarer_than_the_works_it_grew_from() -> None:
    rarity = RARITY[BuildingKind.BIG_STEEL_MILL]

    assert rarity == Tier.RARE


def test_a_mega_works_is_two_rarities_rarer_than_the_works_it_grew_from() -> None:
    rarity = RARITY[BuildingKind.MEGA_STEEL_MILL]

    assert rarity == Tier.EPIC


def test_a_mega_works_is_at_most_legendary() -> None:
    rarity = RARITY[BuildingKind.MEGA_PLANE_FACTORY]

    assert rarity == Tier.LEGENDARY


def test_rarer_buildings_aim_at_more_doublings() -> None:
    targets = [WEIGHT_TARGETS[tier] for tier in Tier]

    assert targets == sorted(targets)

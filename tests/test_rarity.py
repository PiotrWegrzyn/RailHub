import pytest

from railroads.sim.constructions import GREW_FROM, ONE_OFFS, BuildingKind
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


def test_big_and_mega_works_are_as_rare_as_the_works_they_grew_from() -> None:
    pairs = GREW_FROM.items()

    assert all(RARITY[grown] == RARITY[kind] for grown, kind in pairs)


def test_one_off_buildings_are_legendary() -> None:
    rarities = {RARITY[kind] for kind in ONE_OFFS}

    assert rarities == {Tier.LEGENDARY}


def test_rarer_buildings_aim_at_more_doublings() -> None:
    targets = [WEIGHT_TARGETS[tier] for tier in Tier]

    assert targets == sorted(targets)

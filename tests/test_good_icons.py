import json

import numpy as np
import pytest
from PIL import Image

from railroads.sim.goods import Good, Need
from railroads.ui.pixel.good_icons import ICON_PIXELS, ICONS_INDEX, ICONS_PNG, STAND_INS
from railroads.ui.theme import GOOD_COLORS, badges_of, icon_name


@pytest.mark.parametrize("good", [*Good, *Need], ids=lambda good: good.value)
def test_every_good_and_need_has_a_picture_on_the_sheet(good: Good | Need) -> None:
    places = json.loads(ICONS_INDEX.read_text())
    with Image.open(ICONS_PNG) as sheet:
        rgba = np.asarray(sheet.convert("RGBA"))

    x, y = places[STAND_INS.get(good.value, good.value)]

    assert rgba[y : y + ICON_PIXELS, x : x + ICON_PIXELS, 3].any()


def test_no_two_icons_are_the_same_picture() -> None:
    places = json.loads(ICONS_INDEX.read_text())
    with Image.open(ICONS_PNG) as sheet:
        rgba = np.asarray(sheet.convert("RGBA"))

    drawn = [rgba[y : y + ICON_PIXELS, x : x + ICON_PIXELS].tobytes() for x, y in places.values()]

    assert len(set(drawn)) == len(drawn)


def test_hovering_a_category_names_the_goods_in_it() -> None:
    named = icon_name(Need.ALCOHOL), icon_name(Good.BEER)

    assert named == ("alcohol: beer, sake, vodka, wine", "beer: 1 barrel = 200 kg")


def test_no_two_goods_share_a_colour() -> None:
    colours = list(GOOD_COLORS.values())

    shared = len(colours) - len(set(colours))

    assert shared == 0


@pytest.mark.parametrize(
    ("good", "categories"),
    [
        (Good.BREAD, (Need.FOOD,)),
        (Good.APPLES, (Need.FOOD, Need.FRUIT)),
        (Good.COAL, (Need.HEATING, Need.BOILER_FUEL)),
        (Good.PLANKS, ()),
        (Good.LUXURIES, ()),
        (Need.FOOD, ()),
    ],
)
def test_a_goods_icon_shows_the_categories_it_belongs_to(
    good: Good | Need, categories: tuple[Need, ...]
) -> None:
    shown = badges_of(good)

    assert shown == categories

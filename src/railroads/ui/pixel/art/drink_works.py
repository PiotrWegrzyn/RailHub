"""The big winery, brewery, distillery, sake brewery and cooperage, each taking half its cell and
laid out in metres round its anchor so it can lie on either half or stand turned
(railroads.ui.pixel.art.half_works): a château among its vines, a honey-brick brewery under a
brew tower crowned with a mug of beer, a whitewashed distillery of pagoda kiln, still house and
bond, white kura of a sake brewery, and a cooperage of stave cribs and cask pyramids."""

from railroads.ui.pixel.art.grand_food import (
    BAMBOO,
    CEDAR,
    _drink_bales,
    _drink_boiler,
    _drink_bond,
    _drink_brewhouse,
    _drink_cellar,
    _drink_chateau,
    _drink_cooper_shed,
    _drink_drum,
    _drink_kiln,
    _drink_komodaru,
    _drink_kura,
    _drink_malt_barn,
    _drink_press_shed,
    _drink_round_tower,
    _drink_sake_shop,
    _drink_steam_shop,
    _drink_still_house,
    _drink_tower,
)
from railroads.ui.pixel.art.half_works import in_depth, lay_yard, site
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    BREW_BRICK,
    HOP,
    MALT_TILE,
    STILL_SLATE,
    WHISKY,
    _brew_dray,
    _brew_sign,
    _cask,
    _cask_hoops,
    _cask_rack,
    _cask_raised,
    _cask_stack,
    _cask_staves,
    _cask_straw,
    _cooper_shavings,
    _still_peat,
    _still_worm,
    _wine_cart,
    _wine_vines,
)
from railroads.ui.pixel.art.painter import WHITEWASH, Painter, Sprite
from railroads.ui.pixel.art.parts import METRE, _on_wall

M = METRE

type Outline = list[tuple[float, float]]


def _yards(p: Painter, f: Frame, outlines: list[Outline], surface: str, seed: int) -> None:
    """Lays `surface` over each of `outlines` (u, v)."""
    for k, outline in enumerate(outlines):
        lay_yard(p, f, outline, surface, seed + k)


def big_winery() -> Sprite:
    """A winery grown into a château: a two-storey house of cream stone under a hipped wine-red
    roof with dormers, its windows between wine-red shutters and its door up steps under a
    pediment with a gilt oculus, a round corner tower under a tall wine-red cone, an open press
    shed with a basket press and racked casks, a cellar vaulted into a grassy bank, grape carts
    and casks in the gravel court and a vineyard of rows beside it."""
    p, f = site(62, 24)
    _yards(p, f, [[(-11, -11), (19, -11), (19, 2), (-11, 2)]], "gravel", 21)

    def puddle() -> None:
        x, y = f.at(12.0, -6.5)
        p.blob(x - 1.4 * M, y - 0.5 * M, x + 1.4 * M, y + 0.7 * M, (126, 58, 74), 150)

    in_depth(
        [
            *(
                (-16.0, v, lambda v=v, k=k: _wine_vines(p, *f.at(-20.0 + 0.5 * (k % 2), v), 4))
                for k, v in enumerate((7.5, 5.0, 2.5, 0.0, -2.5, -5.0))
            ),
            (-1.0, 5.0, lambda: _drink_chateau(p, *f.at(-1.0, 5.0), 17, 9, 2, 6)),
            (8.0, -0.2, lambda: _drink_round_tower(p, *f.at(8.0, -0.2), 2.4, 12, 5.0)),
            (15.5, 6.0, lambda: _drink_press_shed(p, *f.at(15.5, 6.0), 8, 5.5)),
            (15.0, -3.5, lambda: _drink_cellar(p, *f.at(15.0, -3.5), 5.5, 5.5)),
            (-7.0, -2.5, lambda: _cask_rack(p, *f.at(-7.0, -2.5), 5, 2)),
            (1.0, -5.5, lambda: _wine_cart(p, *f.at(1.0, -5.5))),
            (7.0, -8.0, lambda: _wine_cart(p, *f.at(7.0, -8.0))),
            (12.0, -6.5, puddle),
        ]
    )
    return p.sprite()


def big_brewery() -> Sprite:
    """A brewery grown into a works of honey brick: a long brewhouse with four copper kettles
    gleaming through its tall arched windows and a vapour stack steaming on its ridge, a brew
    tower 20 m high crowned with a great mug of beer foaming over its rim, a square malt kiln
    under a white cowl, a hop-green sign by the door, two drays loaded with casks in the cobbled
    yard, and a cooperage yard with a cooper's shop, casks being raised and long stacks of oak
    casks."""
    p, f = site(62, 26)
    _yards(p, f, [[(-21, -12), (18, -12), (21, -2), (21, 12), (-21, 12)]], "setts", 23)

    def brewhouse() -> None:
        house = _drink_brewhouse(p, *f.at(-3.0, 5.5), 20, 9, 11, 4)
        _brew_sign(p, *_on_wall(house[0], house[1], 0.012, 2.4 * M))

    in_depth(
        [
            (
                -16.5,
                5.5,
                lambda: _drink_kiln(
                    p, *f.at(-16.5, 5.5), 6, 8, BREW_BRICK, MALT_TILE, HOP, pagoda=False
                ),
            ),
            (-3.0, 5.5, brewhouse),
            (16.0, 6.5, lambda: _drink_cooper_shed(p, *f.at(16.0, 6.5), 7, 5, 4.5)),
            (10.5, 5.0, lambda: _drink_tower(p, *f.at(10.5, 5.0), 6.0, 6.5, 20, 4.0)),
            (13.0, 0.5, lambda: _cask_staves(p, *f.at(13.0, 0.5), 8)),
            (13.0, 2.0, lambda: _cask_staves(p, *f.at(13.0, 2.0), 6)),
            (15.5, 1.5, lambda: _cask_raised(p, *f.at(15.5, 1.5))),
            (17.5, 0.2, lambda: _cask_raised(p, *f.at(17.5, 0.2))),
            (19.0, 2.4, lambda: _cask_raised(p, *f.at(19.0, 2.4), fire=True)),
            (10.0, -3.5, lambda: _cask_stack(p, *f.at(10.0, -3.5), (8, 7, 6))),
            (11.5, -6.8, lambda: _cask_stack(p, *f.at(11.5, -6.8), (7, 6))),
            (-12.0, -5.0, lambda: _brew_dray(p, *f.at(-12.0, -5.0))),
            (-2.0, -7.4, lambda: _brew_dray(p, *f.at(-2.0, -7.4))),
            (-15.0, -7.0, lambda: _cask(p, *f.at(-15.0, -7.0), "up")),
            (-14.0, -7.8, lambda: _cask(p, *f.at(-14.0, -7.8), "up")),
        ]
    )
    return p.sprite()


def big_distillery() -> Sprite:
    """A distillery grown into a works, whitewashed over tarred plinths under slate: a malt kiln
    crowned with a pagoda ventilator, a long malt barn with a black board lettered in gold, a
    still house with its amber doors open on three onion-shaped copper stills and worm tubs at
    its end, a low bonded warehouse with numbered black doors, a peat yard of neat stacks, and
    oak casks in long pyramids in the gravel yard."""
    p, f = site(62, 24)
    _yards(p, f, [[(-22, -11), (20, -11), (20, 1), (-22, 1)]], "gravel", 26)
    in_depth(
        [
            (
                -16.5,
                6.0,
                lambda: _drink_kiln(
                    p, *f.at(-16.5, 6.0), 5.5, 7, WHITEWASH, STILL_SLATE, WHISKY, pagoda=True
                ),
            ),
            (-4.5, 6.5, lambda: _drink_malt_barn(p, *f.at(-4.5, 6.5), 16, 6.5, 7)),
            (10.0, 5.5, lambda: _drink_still_house(p, *f.at(10.0, 5.5), 12, 7.5, 7.5, 3)),
            (17.0, 3.0, lambda: _still_worm(p, *f.at(17.0, 3.0))),
            (17.0, 7.0, lambda: _still_worm(p, *f.at(17.0, 7.0))),
            (-9.0, -4.5, lambda: _drink_bond(p, *f.at(-9.0, -4.5), 18, 6, 5.5, (1, 2))),
            (3.0, -6.5, lambda: _still_peat(p, *f.at(3.0, -6.5))),
            (6.4, -7.4, lambda: _still_peat(p, *f.at(6.4, -7.4))),
            (10.0, -2.5, lambda: _cask_stack(p, *f.at(10.0, -2.5), (6, 5, 4))),
            (13.0, -6.5, lambda: _cask_stack(p, *f.at(13.0, -6.5), (5, 4))),
            (17.0, -3.5, lambda: _cask(p, *f.at(17.0, -3.5), "up")),
            (17.8, -4.5, lambda: _cask(p, *f.at(17.8, -4.5), "up")),
            (5.5, -2.0, lambda: _cask(p, *f.at(5.5, -2.0), "up")),
        ]
    )
    return p.sprite()


def big_sake_brewery() -> Sprite:
    """A sake brewery grown into a works: two kura storehouses of white plaster over namako bases
    of grey tiles under heavy roofs of dark kawara, a shop of black charred timber with an
    indigo noren over its door and a green sugidama under its eaves, a stepped stack of red-
    labelled komodaru, rice bales piled by the kura door and two great cedar vats drying on their
    sides in the yard."""
    p, f = site(62, 24)
    _yards(p, f, [[(-22, -9), (21, -9), (21, 1.5), (-22, 1.5)]], "gravel", 42)
    in_depth(
        [
            (-3.0, 6.5, lambda: _drink_kura(p, *f.at(-3.0, 6.5), 18, 7, 7)),
            (14.0, 4.5, lambda: _drink_kura(p, *f.at(14.0, 4.5), 11, 6.5, 6.5, door=False)),
            (-9.5, 1.4, lambda: _drink_komodaru(p, *f.at(-9.5, 1.4), (6, 5))),
            (1.0, 1.4, lambda: _drink_bales(p, *f.at(1.0, 1.4), (5, 4, 3))),
            (-16.0, -0.6, lambda: _drink_sake_shop(p, *f.at(-16.0, -0.6), 8, 5, 1)),
            *(
                (
                    u,
                    -5.4,
                    lambda u=u: _drink_drum(
                        p, *f.at(u, -5.4), 2.2, 1.2, CEDAR, (0.7, -0.7), BAMBOO, True
                    ),
                )
                for u in (11.0, 15.0)
            ),
            (-6.0, -4.6, lambda: _cask_straw(p, *f.at(-6.0, -4.6))),
            (-5.1, -5.6, lambda: _cask_straw(p, *f.at(-5.1, -5.6))),
        ]
    )
    return p.sprite()


def big_barrel_maker() -> Sprite:
    """A cooperage grown into a works: a long weatherboarded oak cooper's shop under an iron-grey
    roof with its doors open on a cask inside and hoops leant against its wall, an iron-clad steam
    shop breathing steam with an upright boiler beside it, a stave yard of seasoning cribs, casks
    being raised and fired in the yard, and long pyramids of finished oak casks."""
    p, f = site(62, 24)
    _yards(
        p,
        f,
        [[(-22, -10), (21, -10), (21, 1.5), (-22, 1.5)], [(-21, 1), (-12, 1), (-12, 9), (-21, 9)]],
        "earth",
        40,
    )

    def shop() -> None:
        top = _drink_cooper_shed(p, *f.at(1.0, 5.0), 18, 8, 5)
        _cask_hoops(p, *_on_wall(top[0], top[1], 0.06, 5 * M), (0.5, 0.45, 0.42, 0.5, 0.45))

    shavings = ((-1, -1), (1.4, -2.6), (12, -4), (14.5, -6.4), (-4, -3.6), (5, -0.4))
    in_depth(
        [
            (0.0, -3.0, lambda: _cooper_shavings(p, [f.at(u, v) for u, v in shavings])),
            *(
                (
                    -19.5 + 1.7 * k,
                    6.6 - 2.0 * row,
                    lambda k=k, row=row: _cask_staves(
                        p, *f.at(-19.5 + 1.7 * k, 6.6 - 2.0 * row), 16 - 5 * ((k + row) % 2)
                    ),
                )
                for row in range(3)
                for k in range(4)
            ),
            (1.0, 5.0, shop),
            (15.0, 5.5, lambda: _drink_steam_shop(p, *f.at(15.0, 5.5), 7, 5.5)),
            (19.6, 2.0, lambda: _drink_boiler(p, *f.at(19.6, 2.0))),
            (9.6, -1.2, lambda: _cask_raised(p, *f.at(9.6, -1.2))),
            (11.6, -2.6, lambda: _cask_raised(p, *f.at(11.6, -2.6))),
            (15.0, -3.6, lambda: _cask_raised(p, *f.at(15.0, -3.6), fire=True)),
            (17.4, -5.6, lambda: _cask_raised(p, *f.at(17.4, -5.6), fire=True)),
            (-7.0, -1.8, lambda: _cask_stack(p, *f.at(-7.0, -1.8), (12, 11, 10))),
            (-5.5, -6.2, lambda: _cask_stack(p, *f.at(-5.5, -6.2), (10, 9))),
            (-14.0, -5.4, lambda: _cask(p, *f.at(-14.0, -5.4), "up")),
            (-13.2, -6.4, lambda: _cask(p, *f.at(-13.2, -6.4), "up")),
            (-14.8, -7.2, lambda: _cask(p, *f.at(-14.8, -7.2), "up")),
        ]
    )
    return p.sprite()

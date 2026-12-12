import math
from types import SimpleNamespace

import numpy as np
import pytest

from builders import flat_map
from railroads.sim.grids import HEX_ROW_STEP
from railroads.sim.lots import Lots
from railroads.ui.iso_camera import IsoCamera
from railroads.ui.land_offers import (
    LINK_RADII,
    LandOffers,
    PlacePicture,
    chain_links,
    lot_corners,
    lot_under,
    reaches_box,
    seen_part,
    shown_lots,
    world_uv,
)


def offering_lots() -> Lots:
    lots = Lots.around_middle(flat_map(80, 70))
    lots.offers = [(-2, 0), (2, 0)]
    return lots


def test_a_lot_is_a_hexagon_round_its_centre_on_the_map() -> None:
    lots = offering_lots()

    corners = lot_corners(lots, (0, 0))

    middle = (sum(x for x, _ in corners) / 6, sum(y for _, y in corners) / 6)
    assert len(corners) == 6
    assert all(math.dist(middle, corner) == pytest.approx(lots.radius) for corner in corners)


def test_a_point_past_the_left_of_the_map_lies_in_the_lot_there() -> None:
    lots = offering_lots()
    x, y = lots.map_point(lots.centre((-2, 0)))

    lot = lot_under(lots, x, y)

    assert x < 0
    assert lot == (-2, 0)


def test_lots_on_offer_and_those_in_the_maps_corners_are_shown() -> None:
    lots = offering_lots()

    shown = dict(shown_lots(lots))

    assert shown[(-2, 0)] is True
    assert shown[(2, 0)] is True
    assert any(not offered for offered in shown.values())
    assert not set(shown) & lots.owned


def test_the_world_map_is_read_where_the_map_lies_on_the_globe() -> None:
    tile_map = flat_map(8, 6)
    west, north = tile_map.bounds.west, tile_map.bounds.north

    u, v = world_uv(tile_map, (0.0, 0.0))

    assert u == pytest.approx((west + 180) / 360)
    assert v == pytest.approx((90 - north) / 180)


def test_a_click_on_a_lot_on_offer_asks_to_buy_it() -> None:
    lots = offering_lots()
    land = LandOffers()
    land.hover(lots, lots.map_point(lots.centre((-2, 0))))

    took = land.click(lots)

    assert took
    assert land.asked == (-2, 0)


def test_a_point_over_no_lot_shown_hovers_none() -> None:
    lots = offering_lots()
    land = LandOffers()

    land.hover(lots, lots.map_point(lots.centre((0, 0))))

    assert land.hovered is None
    assert not land.click(lots)


def test_a_lot_is_shown_with_the_ground_of_the_places_map_where_it_lies() -> None:
    place = flat_map(80, 70)
    lots = Lots.around_middle(place)

    picture = PlacePicture.of(place, lots)
    u, v = picture.uv(lots.centre((0, 0)))

    assert picture.top % 2 == 0
    assert u == pytest.approx((lots.middle[1] + 0.5 - picture.left) / picture.pixels.shape[1])
    assert v == pytest.approx((lots.middle[0] + 0.5 - picture.top) / picture.pixels.shape[0])


def test_the_board_leaves_out_the_players_land_but_no_cell_of_a_lot_shown() -> None:
    place = flat_map(80, 70)
    lots = Lots.around_middle(place)

    picture = PlacePicture.of(place, lots)

    left_out = picture.kinds[..., 3] > 0
    window = (picture.top, picture.left, *left_out.shape)
    shown = {lot for lot, _ in shown_lots(lots)}
    assert left_out[lots.in_lots(window, {(0, 0)})].all()
    assert not left_out[lots.in_lots(window, shown)].any()


def test_the_board_lies_where_its_land_does_beside_the_games_map() -> None:
    place = flat_map(80, 70)
    lots = Lots.around_middle(place)
    x, y = lots.centre((1, 0))

    picture = PlacePicture.of(place, lots)
    left, top = picture.origin(lots)

    on_board = (x - picture.left, y - picture.top * HEX_ROW_STEP)
    assert (left + on_board[0], top + on_board[1]) == pytest.approx(lots.map_point((x, y)))


def test_past_the_places_map_a_lot_shows_sea() -> None:
    place = flat_map(80, 70)
    lots = Lots.around_middle(place)

    picture = PlacePicture.of(place, lots)

    assert not np.array_equal(
        picture.pixels[0, 0], picture.pixels[-picture.top + 5, -picture.left + 10]
    )


def test_a_side_crossing_the_screen_is_seen_only_where_it_is_on_it() -> None:
    box = (0.0, 0.0, 100.0, 100.0)

    part = seen_part((-100.0, 50.0), (300.0, 50.0), box)

    assert part == pytest.approx((0.25, 0.5))


def test_a_side_off_the_screen_is_not_seen() -> None:
    box = (0.0, 0.0, 100.0, 100.0)

    part = seen_part((-50.0, 150.0), (200.0, 300.0), box)

    assert part is None


def test_a_side_on_the_screen_is_seen_whole() -> None:
    box = (0.0, 0.0, 100.0, 100.0)

    part = seen_part((10.0, 10.0), (90.0, 60.0), box)

    assert part == (0.0, 1.0)


def test_a_lot_far_off_the_screen_is_not_drawn() -> None:
    box = (0.0, 0.0, 100.0, 100.0)

    near = reaches_box([(400.0, 400.0), (500.0, 450.0), (450.0, 500.0)], box, 50.0)

    assert not near


def test_a_lot_just_off_the_screen_is_drawn_for_its_tag_to_show() -> None:
    box = (0.0, 0.0, 100.0, 100.0)

    near = reaches_box([(120.0, 40.0), (160.0, 60.0), (140.0, 80.0)], box, 50.0)

    assert near


class ScreenBox:
    def get_clip_rect_min(self) -> SimpleNamespace:
        return SimpleNamespace(x=0.0, y=0.0)

    def get_clip_rect_max(self) -> SimpleNamespace:
        return SimpleNamespace(x=1280.0, y=800.0)


def test_a_chain_has_links_along_each_side_every_other_one_edge_on() -> None:
    corners = [(0.0, 0.0), (88.0, 0.0), (88.0, 88.0), (0.0, 88.0)]

    links = chain_links(corners, (-50.0, -50.0, 200.0, 200.0))

    assert len(links) == 40
    assert (links[0][0].x, links[0][0].y) == pytest.approx((4.4, 0.0))
    assert [radius for _, radius, _ in links[:2]] == list(LINK_RADII)
    assert links[10][2] == pytest.approx(math.pi / 2)


def test_a_chain_has_only_the_links_on_the_screen() -> None:
    corners = [(0.0, 0.0), (88.0, 0.0), (88.0, 88.0), (0.0, 88.0)]

    links = chain_links(corners, (40.0, -5.0, 200.0, 5.0))

    assert sorted(round(at.x) for at, _, _ in links) == [48, 57, 66, 75, 84, 88]


def test_a_lot_shows_the_part_of_the_board_it_lies_over() -> None:
    tile_map = flat_map(80, 70)
    lots = Lots.around_middle(tile_map)
    camera = IsoCamera(40.0, 35.0, angle_deg=0.0, cell_units=1.0)
    box = (0.0, 0.0, 1280.0, 800.0)

    found = LandOffers()._drawn(
        camera, (640.0, 400.0), ScreenBox(), tile_map, lots, on_place=True, box=box
    )

    assert found
    for lot in found:
        assert lot.on_place
        for uv, point in zip(lot.uvs, lot.points, strict=True):
            assert (uv.x * 1280, uv.y * 800) == pytest.approx((point.x, point.y), abs=0.01)


def test_the_lots_in_sight_are_found_again_only_once_the_camera_moves() -> None:
    tile_map = flat_map(80, 70)
    lots = Lots.around_middle(tile_map)
    land = LandOffers()
    camera = IsoCamera(40.0, 35.0, angle_deg=0.0, cell_units=1.0)
    found = land._drawn(camera, (640.0, 400.0), ScreenBox(), tile_map, lots, False)
    still = land._drawn(camera, (640.0, 400.0), ScreenBox(), tile_map, lots, False)

    camera.pan(10.0, 0.0)
    moved = land._drawn(camera, (640.0, 400.0), ScreenBox(), tile_map, lots, False)

    assert still is found
    assert moved is not found
    assert moved[0].points[0].x == pytest.approx(found[0].points[0].x + 10.0, abs=1e-3)

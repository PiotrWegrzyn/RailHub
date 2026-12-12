import pytest

from railroads.ui.palette import BRONZE, CREAM, WALNUT, from_hex


def test_a_colour_is_read_from_its_hex_code() -> None:
    colour = from_hex("#FF8000")

    assert colour == pytest.approx((1.0, 128 / 255, 0.0, 1.0))


def test_the_palette_holds_the_colours_the_principles_name() -> None:
    named = {"#4E3324": WALNUT, "#A98057": BRONZE, "#EFE6DA": CREAM}

    assert all(colour == from_hex(code) for code, colour in named.items())

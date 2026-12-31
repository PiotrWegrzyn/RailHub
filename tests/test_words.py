import pytest

from railroads.words import counted, either, many, share_of, short_dollars, times


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("farm", "farms"),
        ("cattle ranch", "cattle ranches"),
        ("big bakery", "big bakeries"),
        ("block of flats", "blocks of flats"),
        ("mega gasworks", "mega gasworks"),
        ("highway", "highways"),
    ],
)
def test_names_of_many_buildings_read_as_english_does(name: str, text: str) -> None:
    named = many(name)

    assert named == text


@pytest.mark.parametrize(("n", "text"), [(7, "seven"), (12, "twelve"), (13, "13"), (1500, "1,500")])
def test_small_counts_are_words_and_big_ones_digits(n: int, text: str) -> None:
    written = counted(n)

    assert written == text


@pytest.mark.parametrize(
    ("share", "text"),
    [
        (0.5, "half"),
        (0.25, "a quarter"),
        (1 / 7, "a seventh"),
        (0.75, "three quarters"),
        (0.35, "35%"),
    ],
)
def test_simple_shares_are_words_and_the_rest_percentages(share: float, text: str) -> None:
    written = share_of(share)

    assert written == text


@pytest.mark.parametrize(
    ("factor", "text"), [(2.0, "twice"), (3, "three times"), (2.5, "2.5 times")]
)
def test_factors_read_as_times(factor: float, text: str) -> None:
    written = times(factor)

    assert written == text


@pytest.mark.parametrize(
    ("amount", "text"),
    [
        (9_999.0, "$9,999"),
        (165_000.0, "$165K"),
        (-12_400.0, "-$12.4K"),
        (999_600.0, "$1M"),
        (3_412_600.0, "$3.41M"),
        (100_000_000.0, "$100M"),
        (1_234_567_890.0, "$1.23B"),
    ],
)
def test_large_amounts_of_money_are_shortened_to_three_figures(amount: float, text: str) -> None:
    written = short_dollars(amount)

    assert written == text


def test_a_choice_joins_its_last_item_with_or() -> None:
    written = either(range(3, 6))

    assert written == "3, 4 or 5"

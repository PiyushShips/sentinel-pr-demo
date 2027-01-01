import pytest

from splitapp.errors import InvalidInputError
from splitapp.money import allocate, format_amount, parse_amount


@pytest.mark.parametrize(
    ("text", "paise"),
    [
        ("250", 25_000),
        ("₹1,250.50", 125_050),
        ("0.5", 50),
        ("0.05", 5),
        (" ₹ 99 ", 9_900),
        ("1,25,000", 12_500_000),
        ("1,250,000", 125_000_000),
        ("12,34,56,789", 12_345_678_900),
        ("999999999999.99", 99_999_999_999_999),
    ],
)
def test_parse_amount(text, paise):
    assert parse_amount(text) == paise


@pytest.mark.parametrize(
    "text",
    ["", "abc", "-5", "1.234", "1,2", "1,,000", ".", "5.", "1 000", "1,25,000,000", "1,250,00,000"],
)
def test_parse_amount_refuses(text):
    with pytest.raises(InvalidInputError):
        parse_amount(text)


@pytest.mark.parametrize("digits", [13, 5_000])
def test_parse_amount_refuses_huge_amounts(digits):
    with pytest.raises(InvalidInputError):
        parse_amount("9" * digits)


@pytest.mark.parametrize(
    ("paise", "text"),
    [
        (0, "₹0.00"),
        (5, "₹0.05"),
        (99_900, "₹999.00"),
        (100_000, "₹1,000.00"),
        (12_500_050, "₹1,25,000.50"),
        (1_234_567_800, "₹1,23,45,678.00"),
        (-125_050, "-₹1,250.50"),
    ],
)
def test_format_amount(paise, text):
    assert format_amount(paise) == text


@pytest.mark.parametrize("paise", [0, 1, 99, 100, 99_999, 100_000, 987_654_321])
def test_format_then_parse_gives_the_same_amount(paise):
    assert parse_amount(format_amount(paise)) == paise


def test_allocate_gives_left_over_paise_to_the_first_parts():
    assert allocate(10_000, [1, 1, 1]) == [3_334, 3_333, 3_333]


def test_allocate_gives_left_over_paise_to_the_largest_rounding_loss():
    assert allocate(100, [1, 5]) == [17, 83]
    assert allocate(10, [1, 2, 4]) == [1, 3, 6]


def test_allocate_never_loses_a_paisa():
    for total in range(200):
        for weights in ([1, 1, 1], [2, 1], [3, 5, 7, 11], [0, 1, 1]):
            assert sum(allocate(total, weights)) == total


@pytest.mark.parametrize(("total", "weights"), [(10, []), (10, [0, 0]), (10, [1, -1]), (-1, [1])])
def test_allocate_refuses(total, weights):
    with pytest.raises(InvalidInputError):
        allocate(total, weights)

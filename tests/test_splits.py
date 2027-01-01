import pytest

from splitapp.errors import InvalidInputError
from splitapp.splits import split_by_parts, split_by_percent, split_equally, split_exactly


def amounts(shares):
    return {share.member_id: share.amount for share in shares}


def test_split_equally():
    assert amounts(split_equally(300_000, ["a", "b", "c"])) == dict.fromkeys("abc", 100_000)


def test_split_equally_keeps_every_paisa():
    shares = amounts(split_equally(10_000, ["a", "b", "c"]))
    assert shares == {"a": 3_334, "b": 3_333, "c": 3_333}
    assert sum(shares.values()) == 10_000


def test_split_equally_keeps_members_when_the_amount_is_tiny():
    assert amounts(split_equally(2, ["a", "b", "c"])) == {"a": 1, "b": 1, "c": 0}


@pytest.mark.parametrize(("amount", "ids"), [(100, []), (100, ["a", "a"]), (0, ["a"]), (-1, ["a"])])
def test_split_equally_refuses(amount, ids):
    with pytest.raises(InvalidInputError):
        split_equally(amount, ids)


def test_split_by_parts():
    assert amounts(split_by_parts(900, {"a": 2, "b": 1})) == {"a": 600, "b": 300}


@pytest.mark.parametrize("parts", [{}, {"a": 0}, {"a": 2, "b": -1}])
def test_split_by_parts_refuses(parts):
    with pytest.raises(InvalidInputError):
        split_by_parts(900, parts)


def test_split_by_percent():
    assert amounts(split_by_percent(1_000, {"a": "62.5", "b": "37.5"})) == {"a": 625, "b": 375}


def test_split_by_percent_accepts_two_decimals():
    shares = amounts(split_by_percent(100, {"a": "33.33", "b": "33.33", "c": "33.34"}))
    assert sum(shares.values()) == 100


@pytest.mark.parametrize(
    "percents",
    [
        {},
        {"a": "50", "b": "49.99"},
        {"a": "33.333", "b": "66.667"},
        {"a": "150", "b": "-50"},
        {"a": "half", "b": "50"},
        {"a": "NaN", "b": "100"},
        {"a": "Infinity"},
        {"a": "1e999999"},
        {"a": "33.33" + "0" * 30 + "1", "b": "66.67"},
    ],
)
def test_split_by_percent_refuses(percents):
    with pytest.raises(InvalidInputError):
        split_by_percent(1_000, percents)


def test_split_exactly():
    assert amounts(split_exactly(500, {"a": 450, "b": 50})) == {"a": 450, "b": 50}


@pytest.mark.parametrize("given", [{}, {"a": 400, "b": 50}, {"a": 600, "b": -100}])
def test_split_exactly_refuses(given):
    with pytest.raises(InvalidInputError):
        split_exactly(500, given)

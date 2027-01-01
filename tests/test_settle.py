from datetime import date
from random import Random

import pytest

from splitapp.balances import is_settled, member_balance
from splitapp.errors import InvalidInputError, NotFoundError
from splitapp.expenses import add_expense, delete_expense
from splitapp.groups import create_group, remove_member
from splitapp.models import Share
from splitapp.settle import (
    Suggestion,
    change_payment,
    delete_payment,
    record_payment,
    suggest_payments,
)
from splitapp.splits import split_equally

DAY = date(2026, 1, 10)


def pay_all(group):
    for item in suggest_payments(group):
        record_payment(group, item.from_member, item.to_member, item.amount, DAY)


def test_suggestions(hotel_trip):
    assert suggest_payments(hotel_trip) == [
        Suggestion("m2", "m1", 100_000),
        Suggestion("m3", "m1", 100_000),
    ]


def test_largest_debt_goes_to_the_largest_credit(trip):
    add_expense(trip, "Gift", 100, "m1", DAY, [Share("m2", 30), Share("m3", 70)])
    assert suggest_payments(trip) == [Suggestion("m3", "m1", 70), Suggestion("m2", "m1", 30)]


def test_nothing_to_suggest(trip):
    assert suggest_payments(trip) == []


def test_suggested_payments_settle_any_group():
    random = Random(7)
    for size in range(2, 9):
        group = create_group("g1", "Trip", [f"Person {number}" for number in range(size)])
        ids = [member.id for member in group.members]
        for _ in range(12):
            amount = random.randint(1, 99_999)
            sharing = random.sample(ids, random.randint(1, size))
            add_expense(
                group, "Food", amount, random.choice(ids), DAY, split_equally(amount, sharing)
            )
        assert len(suggest_payments(group)) < size
        pay_all(group)
        assert is_settled(group)
        assert suggest_payments(group) == []


def test_a_member_who_left_can_still_settle(hotel_trip):
    pay_all(hotel_trip)
    remove_member(hotel_trip, "m2")
    delete_expense(hotel_trip, hotel_trip.expenses[0].id)
    assert member_balance(hotel_trip, "m2") == 100_000
    pay_all(hotel_trip)
    assert is_settled(hotel_trip)


def test_part_of_a_debt_can_be_paid(hotel_trip):
    payment = record_payment(hotel_trip, "m2", "m1", 40_000, DAY)
    assert hotel_trip.payments == [payment]
    assert member_balance(hotel_trip, "m2") == -60_000


@pytest.mark.parametrize(
    ("sender", "receiver", "amount"),
    [
        ("m2", "m1", 0),
        ("m2", "m1", -5),
        ("m2", "m1", 100_001),
        ("m2", "m3", 1),
        ("m1", "m2", 1),
        ("m2", "m2", 1),
    ],
)
def test_bad_payments_are_refused(hotel_trip, sender, receiver, amount):
    with pytest.raises(InvalidInputError):
        record_payment(hotel_trip, sender, receiver, amount, DAY)
    assert hotel_trip.payments == []


def test_payment_cannot_be_more_than_the_receiver_is_owed(trip):
    add_expense(trip, "Tea", 100, "m1", DAY, [Share("m3", 100)])
    add_expense(trip, "Cab", 50, "m2", DAY, [Share("m3", 50)])
    with pytest.raises(InvalidInputError):
        record_payment(trip, "m3", "m2", 51, DAY)


def test_unknown_member_cannot_pay(hotel_trip):
    with pytest.raises(NotFoundError):
        record_payment(hotel_trip, "m9", "m1", 1, DAY)


def test_change_payment(hotel_trip):
    payment = record_payment(hotel_trip, "m2", "m1", 40_000, DAY)
    changed = change_payment(hotel_trip, payment.id, 50_000)
    assert hotel_trip.payments == [changed]
    assert changed.id == payment.id
    assert member_balance(hotel_trip, "m2") == -50_000
    for amount in (0, 100_001):
        with pytest.raises(InvalidInputError):
            change_payment(hotel_trip, payment.id, amount)
    with pytest.raises(NotFoundError):
        change_payment(hotel_trip, "p9", 100)


def test_delete_payment(hotel_trip):
    payment = record_payment(hotel_trip, "m2", "m1", 100_000, DAY)
    assert delete_payment(hotel_trip, payment.id) == payment
    assert member_balance(hotel_trip, "m2") == -100_000
    with pytest.raises(NotFoundError):
        delete_payment(hotel_trip, payment.id)

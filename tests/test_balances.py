from datetime import date

import pytest

from splitapp.balances import is_settled, member_balance, net_balances, total_paid, total_share
from splitapp.errors import NotFoundError
from splitapp.expenses import add_expense
from splitapp.models import Payment
from splitapp.splits import split_by_parts, split_equally

DAY = date(2026, 1, 10)


def test_everyone_owes_the_person_who_paid(hotel_trip):
    assert net_balances(hotel_trip) == {"m1": 200_000, "m2": -100_000, "m3": -100_000}
    assert member_balance(hotel_trip, "m2") == -100_000


def test_payment_reduces_the_debt(hotel_trip):
    hotel_trip.payments.append(Payment("p1", "m2", "m1", 100_000, DAY))
    assert net_balances(hotel_trip) == {"m1": 100_000, "m2": 0, "m3": -100_000}
    assert not is_settled(hotel_trip)


def test_balances_add_up_to_zero(trip):
    add_expense(trip, "Dinner", 10_001, "m1", DAY)
    add_expense(trip, "Taxi", 777, "m2", DAY, split_equally(777, ["m1", "m3"]))
    add_expense(trip, "Rooms", 99_999, "m3", DAY, split_by_parts(99_999, {"m1": 2, "m2": 5}))
    trip.payments.append(Payment("p1", "m2", "m3", 1_234, DAY))
    assert sum(net_balances(trip).values()) == 0


def test_totals(hotel_trip):
    assert total_paid(hotel_trip, "m1") == 300_000
    assert total_paid(hotel_trip, "m2") == 0
    assert total_share(hotel_trip, "m2") == 100_000


def test_empty_group_is_settled(trip):
    assert is_settled(trip)


def test_unknown_member(trip):
    for function in (member_balance, total_paid, total_share):
        with pytest.raises(NotFoundError):
            function(trip, "m9")

from datetime import date

import pytest

from splitapp.errors import InvalidInputError, NotFoundError
from splitapp.expenses import (
    add_expense,
    change_amount,
    delete_expense,
    expenses_between,
    expenses_for,
    find_expense,
)
from splitapp.groups import remove_member
from splitapp.models import Share
from splitapp.splits import split_equally

DAY = date(2026, 1, 10)


def amounts(expense):
    return {share.member_id: share.amount for share in expense.shares}


def test_expense_is_shared_by_everyone_by_default(hotel_trip):
    expense = hotel_trip.expenses[0]
    assert amounts(expense) == {"m1": 100_000, "m2": 100_000, "m3": 100_000}
    assert expense.category == "stay"


def test_expense_can_be_shared_by_some_members(trip):
    taxi = add_expense(trip, "Taxi", 60_000, "m1", DAY, split_equally(60_000, ["m1", "m2"]))
    assert amounts(taxi) == {"m1": 30_000, "m2": 30_000}


def test_members_who_left_are_not_in_new_expenses(trip):
    remove_member(trip, "m3")
    assert amounts(add_expense(trip, "Lunch", 1_000, "m1", DAY)) == {"m1": 500, "m2": 500}
    with pytest.raises(InvalidInputError):
        add_expense(trip, "Tea", 100, "m3", DAY)
    with pytest.raises(InvalidInputError):
        add_expense(trip, "Tea", 100, "m1", DAY, [Share("m3", 100)])


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 0},
        {"description": " "},
        {"category": "rent"},
        {"shares": []},
        {"shares": [Share("m1", 99)]},
        {"shares": [Share("m1", 50), Share("m1", 50)]},
        {"shares": [Share("m1", 150), Share("m2", -50)]},
    ],
)
def test_bad_expenses_are_refused_and_not_saved(trip, changes):
    values = {"description": "Tea", "amount": 100, "paid_by": "m1", "spent_on": DAY} | changes
    with pytest.raises(InvalidInputError):
        add_expense(trip, **values)
    assert trip.expenses == []
    assert trip.next_number == 4


@pytest.mark.parametrize("changes", [{"paid_by": "m9"}, {"shares": [Share("m9", 100)]}])
def test_unknown_members_are_refused(trip, changes):
    values = {"description": "Tea", "amount": 100, "paid_by": "m1", "spent_on": DAY} | changes
    with pytest.raises(NotFoundError):
        add_expense(trip, **values)


def test_change_amount_keeps_the_same_members(trip):
    taxi = add_expense(trip, "Taxi", 2, "m1", DAY, split_equally(2, ["m1", "m2", "m3"]))
    changed = change_amount(trip, taxi.id, 30_000)
    assert amounts(changed) == {"m1": 10_000, "m2": 10_000, "m3": 10_000}
    assert trip.expenses == [changed]
    assert changed.id == taxi.id


def test_change_amount_refuses_shares_that_do_not_add_up(hotel_trip):
    before = hotel_trip.expenses[0]
    with pytest.raises(InvalidInputError):
        change_amount(hotel_trip, before.id, 200, [Share("m1", 100)])
    assert hotel_trip.expenses == [before]


def test_deleted_id_is_not_used_again(hotel_trip):
    deleted = delete_expense(hotel_trip, hotel_trip.expenses[0].id)
    assert hotel_trip.expenses == []
    assert add_expense(hotel_trip, "Tea", 300, "m1", DAY).id != deleted.id
    with pytest.raises(NotFoundError):
        find_expense(hotel_trip, deleted.id)


def test_expenses_between_includes_both_dates(trip):
    for day in (12, 10, 11, 13):
        add_expense(trip, f"Day {day}", 300, "m1", date(2026, 1, day))
    found = expenses_between(trip, date(2026, 1, 10), date(2026, 1, 12))
    assert [expense.description for expense in found] == ["Day 10", "Day 11", "Day 12"]
    with pytest.raises(InvalidInputError):
        expenses_between(trip, date(2026, 1, 12), date(2026, 1, 10))


def test_expenses_for_a_member(trip):
    add_expense(trip, "Gift", 100, "m1", DAY, [Share("m2", 100)])
    assert len(expenses_for(trip, "m1")) == 1
    assert len(expenses_for(trip, "m2")) == 1
    assert expenses_for(trip, "m3") == []

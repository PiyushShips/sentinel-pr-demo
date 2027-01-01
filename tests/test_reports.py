from datetime import date

from splitapp.expenses import add_expense, delete_expense
from splitapp.groups import create_group, remove_member
from splitapp.reports import (
    balance_report,
    category_totals,
    history_report,
    member_report,
    month_report,
    monthly_totals,
    settle_report,
    spending_report,
)
from splitapp.settle import record_payment


def add_more(group):
    add_expense(group, "Lunch", 90_000, "m2", date(2026, 2, 1), category="food")
    add_expense(group, "Dinner", 30_000, "m3", date(2025, 12, 31), category="food")


def test_totals(hotel_trip):
    add_more(hotel_trip)
    assert list(category_totals(hotel_trip.expenses).items()) == [
        ("stay", 300_000),
        ("food", 120_000),
    ]
    assert list(monthly_totals(hotel_trip.expenses).items()) == [
        ("2025-12", 30_000),
        ("2026-01", 300_000),
        ("2026-02", 90_000),
    ]


def test_balance_report(hotel_trip):
    record_payment(hotel_trip, "m2", "m1", 100_000, date(2026, 1, 12))
    assert balance_report(hotel_trip).splitlines() == [
        "Asha is owed ₹1,000.00",
        "Ravi is settled up",
        "Meera owes ₹1,000.00",
    ]
    remove_member(hotel_trip, "m2")
    assert "Ravi" not in balance_report(hotel_trip)
    delete_expense(hotel_trip, hotel_trip.expenses[0].id)
    assert "Ravi (left) is owed ₹1,000.00" in balance_report(hotel_trip)


def test_settle_report(hotel_trip):
    assert settle_report(hotel_trip).splitlines() == [
        "Ravi pays Asha ₹1,000.00",
        "Meera pays Asha ₹1,000.00",
    ]


def test_history_is_sorted_by_date(hotel_trip):
    record_payment(hotel_trip, "m2", "m1", 50_000, date(2026, 1, 12))
    add_expense(hotel_trip, "Snacks", 300, "m3", date(2026, 1, 9), category="food")
    assert history_report(hotel_trip).splitlines() == [
        "2026-01-09  e6  Snacks (food): Meera paid ₹3.00",
        "2026-01-10  e4  Hotel (stay): Asha paid ₹3,000.00",
        "2026-01-12  p5  Ravi paid Asha ₹500.00",
    ]


def test_spending_report(hotel_trip):
    add_more(hotel_trip)
    assert spending_report(hotel_trip, first=date(2026, 1, 10)).splitlines() == [
        "Total: ₹3,900.00",
        "",
        "By category:",
        "  stay: ₹3,000.00",
        "  food: ₹900.00",
        "",
        "By month:",
        "  2026-01: ₹3,000.00",
        "  2026-02: ₹900.00",
    ]


def test_month_report(hotel_trip):
    add_more(hotel_trip)
    assert month_report(hotel_trip, date(2025, 12, 5)).splitlines()[:2] == [
        "December 2025",
        "Total: ₹300.00",
    ]
    assert month_report(hotel_trip, date(2026, 3, 31)) == "March 2026\nNo expenses"


def test_member_report(hotel_trip):
    assert member_report(hotel_trip, "m1").splitlines() == [
        "Asha",
        "  Paid for expenses: ₹3,000.00",
        "  Own share: ₹1,000.00",
        "  Balance: ₹2,000.00",
    ]


def test_empty_reports(trip):
    assert settle_report(trip) == "Everyone is settled up"
    assert history_report(trip) == "Nothing recorded yet"
    assert spending_report(trip) == "No expenses"
    assert balance_report(create_group("g2", "Empty", [])) == "No members"

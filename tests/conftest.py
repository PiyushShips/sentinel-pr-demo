from datetime import date

import pytest

from splitapp.expenses import add_expense
from splitapp.groups import create_group


@pytest.fixture
def trip():
    """Asha (m1), Ravi (m2) and Meera (m3), with no expenses yet."""
    return create_group("g1", "Goa trip", ["Asha", "Ravi", "Meera"])


@pytest.fixture
def hotel_trip(trip):
    """The same group after Asha paid 3,000 rupees for the hotel."""
    add_expense(trip, "Hotel", 300_000, "m1", date(2026, 1, 10), category="stay")
    return trip

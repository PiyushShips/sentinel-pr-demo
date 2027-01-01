"""The data the app works with.

Every amount is a whole number of paise. One rupee is 100 paise.
"""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Member:
    """A person in a group.

    Members who leave stay in the list with ``active`` set to False, because
    old expenses still refer to them.
    """

    id: str
    name: str
    active: bool = True


@dataclass(frozen=True)
class Share:
    """The part of an expense that one member has to cover."""

    member_id: str
    amount: int


@dataclass(frozen=True)
class Expense:
    """Something one member paid for. The shares add up to ``amount``."""

    id: str
    description: str
    amount: int
    paid_by: str
    shares: tuple[Share, ...]
    spent_on: date
    category: str = "general"


@dataclass(frozen=True)
class Payment:
    """Money one member gave another to settle a debt."""

    id: str
    from_member: str
    to_member: str
    amount: int
    paid_on: date


@dataclass
class Group:
    """People who share expenses.

    ``next_number`` only goes up, so the ID of a deleted item is never reused.
    """

    id: str
    name: str
    members: list[Member] = field(default_factory=list)
    expenses: list[Expense] = field(default_factory=list)
    payments: list[Payment] = field(default_factory=list)
    next_number: int = 1

    def new_id(self, prefix: str) -> str:
        """Return an unused ID such as ``e4``."""
        number = self.next_number
        self.next_number += 1
        return f"{prefix}{number}"

    def active_members(self) -> list[Member]:
        """Return the members who haven't left, in the order they joined."""
        return [member for member in self.members if member.active]

"""Add, change, delete and look up expenses."""

from collections.abc import Iterable
from dataclasses import replace
from datetime import date

from splitapp.errors import InvalidInputError, NotFoundError
from splitapp.models import Expense, Group, Share
from splitapp.splits import split_equally
from splitapp.validation import (
    clean_category,
    clean_description,
    require_active,
    require_member,
    require_positive,
    require_unique,
)


def add_expense(
    group: Group,
    description: str,
    amount: int,
    paid_by: str,
    spent_on: date,
    shares: Iterable[Share] | None = None,
    category: str = "general",
) -> Expense:
    """Record an expense. Without ``shares``, all active members split it equally."""
    require_positive(amount)
    require_active(group, paid_by)
    if shares is None:
        shares = split_equally(amount, [member.id for member in group.active_members()])
    checked = _check_shares(group, amount, shares)
    for share in checked:
        require_active(group, share.member_id)
    expense = Expense(
        description=clean_description(description),
        amount=amount,
        paid_by=paid_by,
        shares=checked,
        spent_on=spent_on,
        category=clean_category(category),
        id=group.new_id("e"),
    )
    group.expenses.append(expense)
    return expense


def change_amount(
    group: Group, expense_id: str, amount: int, shares: Iterable[Share] | None = None
) -> Expense:
    """Correct the amount of an expense.

    Without ``shares``, the same members split the new amount equally, even if
    one of them has left since.
    """
    old = find_expense(group, expense_id)
    require_positive(amount)
    if shares is None:
        shares = split_equally(amount, [share.member_id for share in old.shares])
    new = replace(old, amount=amount, shares=_check_shares(group, amount, shares))
    group.expenses[group.expenses.index(old)] = new
    return new


def delete_expense(group: Group, expense_id: str) -> Expense:
    """Remove an expense and return it."""
    expense = find_expense(group, expense_id)
    group.expenses.remove(expense)
    return expense


def find_expense(group: Group, expense_id: str) -> Expense:
    """Return one expense by its ID."""
    for expense in group.expenses:
        if expense.id == expense_id:
            return expense
    raise NotFoundError(f"No expense {expense_id!r} in {group.name}")


def expenses_between(group: Group, first: date, last: date) -> list[Expense]:
    """Return expenses from ``first`` to ``last``, both included, oldest first."""
    if first > last:
        raise InvalidInputError("The first date must not be after the last date")
    found = [expense for expense in group.expenses if first <= expense.spent_on <= last]
    return sorted(found, key=lambda expense: expense.spent_on)


def expenses_for(group: Group, member_id: str) -> list[Expense]:
    """Return expenses that a member paid for or has a share in."""
    require_member(group, member_id)
    return [
        expense
        for expense in group.expenses
        if expense.paid_by == member_id
        or any(share.member_id == member_id for share in expense.shares)
    ]


def _check_shares(group: Group, amount: int, shares: Iterable[Share]) -> tuple[Share, ...]:
    checked = tuple(shares)
    for member_id in require_unique(share.member_id for share in checked):
        require_member(group, member_id)
    if any(share.amount < 0 for share in checked):
        raise InvalidInputError("A share can't be negative")
    if sum(share.amount for share in checked) != amount:
        raise InvalidInputError("The shares must add up to the full amount")
    return checked

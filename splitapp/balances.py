"""Work out who is owed money and who owes it.

A positive balance means the group owes the member. A negative balance means
the member owes the group. All balances in a group add up to zero.
"""

from splitapp.models import Group
from splitapp.validation import require_member


def net_balances(group: Group) -> dict[str, int]:
    """Return the balance of every member, including those who have left."""
    balances = {member.id: 0 for member in group.members}
    for expense in group.expenses:
        balances[expense.paid_by] += expense.amount
        for share in expense.shares:
            balances[share.member_id] -= share.amount
    for payment in group.payments:
        balances[payment.from_member] += payment.amount
        balances[payment.to_member] -= payment.amount
    return balances


def member_balance(group: Group, member_id: str) -> int:
    """Return the balance of one member."""
    require_member(group, member_id)
    return net_balances(group)[member_id]


def total_paid(group: Group, member_id: str) -> int:
    """Return what a member paid for expenses, without settling payments."""
    require_member(group, member_id)
    return sum(expense.amount for expense in group.expenses if expense.paid_by == member_id)


def total_share(group: Group, member_id: str) -> int:
    """Return a member's own share of all expenses."""
    require_member(group, member_id)
    return sum(
        share.amount
        for expense in group.expenses
        for share in expense.shares
        if share.member_id == member_id
    )


def is_settled(group: Group) -> bool:
    """Say whether nobody owes anything."""
    return all(balance == 0 for balance in net_balances(group).values())

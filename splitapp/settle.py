"""Suggest and record the payments that bring a group back to zero."""

from dataclasses import dataclass, replace
from datetime import date

from splitapp.balances import net_balances
from splitapp.errors import InvalidInputError, NotFoundError
from splitapp.models import Group, Payment
from splitapp.validation import require_member, require_positive


@dataclass(frozen=True)
class Suggestion:
    """A payment that would help to settle the group. Nothing is recorded yet."""

    from_member: str
    to_member: str
    amount: int


def suggest_payments(group: Group) -> list[Suggestion]:
    """Return payments that settle every balance.

    The largest debts are matched with the largest credits, which takes fewer
    payments than there are people with a balance. Members who have left are
    included, because a corrected expense can change what they owe.
    """
    balances = net_balances(group)
    debts = _largest_first({key: -value for key, value in balances.items() if value < 0})
    credits = _largest_first({key: value for key, value in balances.items() if value > 0})
    suggestions = []
    while debts and credits:
        debtor, owed = debts.pop(0)
        creditor, due = credits.pop(0)
        amount = min(owed, due)
        suggestions.append(Suggestion(debtor, creditor, amount))
        if owed > amount:
            debts.insert(0, (debtor, owed - amount))
        if due > amount:
            credits.insert(0, (creditor, due - amount))
    return suggestions


def record_payment(
    group: Group, from_member: str, to_member: str, amount: int, paid_on: date
) -> Payment:
    """Record money that one member gave another.

    It can't be more than the sender owes or the receiver is owed, so a payment
    never creates a new debt. Members who have left can still pay and be paid.
    """
    require_positive(amount)
    sender = require_member(group, from_member)
    receiver = require_member(group, to_member)
    balances = net_balances(group)
    if amount > -balances[from_member]:
        raise InvalidInputError(f"{sender.name} doesn't owe that much")
    if amount > balances[to_member]:
        raise InvalidInputError(f"{receiver.name} isn't owed that much")
    payment = Payment(
        id=group.new_id("p"),
        from_member=from_member,
        to_member=to_member,
        amount=amount,
        paid_on=paid_on,
    )
    group.payments.append(payment)
    return payment


def change_payment(group: Group, payment_id: str, amount: int) -> Payment:
    """Correct the amount of a payment, within the limits of a new one."""
    require_positive(amount)
    old = find_payment(group, payment_id)
    balances = net_balances(group)
    if amount > -balances[old.from_member]:
        raise InvalidInputError("The sender doesn't owe that much")
    if amount > balances[old.to_member]:
        raise InvalidInputError("The receiver isn't owed that much")
    new = replace(old, amount=amount)
    group.payments[group.payments.index(old)] = new
    return new


def delete_payment(group: Group, payment_id: str) -> Payment:
    """Remove a payment recorded by mistake and return it."""
    payment = find_payment(group, payment_id)
    group.payments.remove(payment)
    return payment


def find_payment(group: Group, payment_id: str) -> Payment:
    """Return one payment by its ID."""
    for payment in group.payments:
        if payment.id == payment_id:
            return payment
    raise NotFoundError(f"No payment {payment_id!r} in {group.name}")


def _largest_first(amounts: dict[str, int]) -> list[tuple[str, int]]:
    """Sort by amount. Members with equal amounts stay in the order they joined."""
    return sorted(amounts.items(), key=lambda item: -item[1])

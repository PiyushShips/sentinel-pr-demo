"""Turn the data of a group into totals and readable text."""

from calendar import monthrange
from collections.abc import Callable, Iterable
from datetime import date, timedelta

from splitapp.balances import net_balances, total_paid, total_share
from splitapp.expenses import expenses_between
from splitapp.models import Expense, Group
from splitapp.money import format_amount
from splitapp.settle import suggest_payments
from splitapp.validation import require_member


def category_totals(expenses: Iterable[Expense]) -> dict[str, int]:
    """Return the amount spent in each category, largest first."""
    totals = _totals(expenses, lambda expense: expense.category)
    return dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))


def monthly_totals(expenses: Iterable[Expense]) -> dict[str, int]:
    """Return the amount spent in each month, such as ``2026-01``, oldest first."""
    totals = _totals(expenses, lambda expense: expense.spent_on.isoformat()[:7])
    return dict(sorted(totals.items()))


def balance_report(group: Group) -> str:
    """Say what each member owes or is owed.

    Members who have left are shown only if they still have a balance.
    """
    balances = net_balances(group)
    lines = []
    for member in group.members:
        balance = balances[member.id]
        if not member.active and balance == 0:
            continue
        name = member.name if member.active else f"{member.name} (left)"
        if balance > 0:
            lines.append(f"{name} is owed {format_amount(balance)}")
        elif balance < 0:
            lines.append(f"{name} owes {format_amount(-balance)}")
        else:
            lines.append(f"{name} is settled up")
    return "\n".join(lines) or "No members"


def settle_report(group: Group) -> str:
    """List the payments that would settle the group."""
    lines = [
        f"{_name(group, item.from_member)} pays {_name(group, item.to_member)} "
        f"{format_amount(item.amount)}"
        for item in suggest_payments(group)
    ]
    return "\n".join(lines) or "Everyone is settled up"


def history_report(group: Group) -> str:
    """List every expense and payment, oldest first."""
    entries = [
        (
            expense.spent_on,
            f"{expense.id}  {expense.description} ({expense.category}): "
            f"{_name(group, expense.paid_by)} paid {format_amount(expense.amount)}",
        )
        for expense in group.expenses
    ]
    entries += [
        (
            payment.paid_on,
            f"{payment.id}  {_name(group, payment.from_member)} paid "
            f"{_name(group, payment.to_member)} {format_amount(payment.amount)}",
        )
        for payment in group.payments
    ]
    entries.sort(key=lambda entry: entry[0])
    return "\n".join(f"{day}  {text}" for day, text in entries) or "Nothing recorded yet"


def spending_report(group: Group, first: date = date.min, last: date = date.max) -> str:
    """Show spending between two dates, both included, by category and month."""
    expenses = expenses_between(group, first, last)
    if not expenses:
        return "No expenses"
    lines = [f"Total: {format_amount(sum(expense.amount for expense in expenses))}"]
    for title, totals in (
        ("By category", category_totals(expenses)),
        ("By month", monthly_totals(expenses)),
    ):
        lines += ["", f"{title}:"]
        lines += [f"  {label}: {format_amount(amount)}" for label, amount in totals.items()]
    return "\n".join(lines)


def member_report(group: Group, member_id: str) -> str:
    """Show what one member paid for, their own share and their balance."""
    member = require_member(group, member_id)
    balance = net_balances(group)[member_id]
    return "\n".join(
        [
            member.name,
            f"  Paid for expenses: {format_amount(total_paid(group, member_id))}",
            f"  Own share: {format_amount(total_share(group, member_id))}",
            f"  Balance: {format_amount(balance)}",
        ]
    )


def month_report(group: Group, month: date) -> str:
    """Show spending in the calendar month that contains ``month``."""
    start = month.replace(day=1)
    _, days = monthrange(start.year, start.month)
    next_month = start + timedelta(days=days - 1)
    title = start.strftime("%B %Y")
    return f"{title}\n{spending_report(group, start, next_month)}"


def _name(group: Group, member_id: str) -> str:
    return require_member(group, member_id).name


def _totals(expenses: Iterable[Expense], label: Callable[[Expense], str]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for expense in expenses:
        key = label(expense)
        totals[key] = totals.get(key, 0) + expense.amount
    return totals

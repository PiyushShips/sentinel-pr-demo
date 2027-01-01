"""Save groups in a JSON file and load them back."""

import json
import os
from datetime import date
from pathlib import Path
from typing import Any

from splitapp.errors import StorageError
from splitapp.models import Expense, Group, Member, Payment, Share

FORMAT_VERSION = 1


def load_groups(path: Path) -> list[Group]:
    """Read every group. A file that doesn't exist yet means no groups."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if _get(data, "version", int) != FORMAT_VERSION:
            raise ValueError("unknown version")
        return [_read_group(item) for item in _get(data, "groups", list)]
    except FileNotFoundError:
        return []
    except OSError as error:
        raise StorageError(f"Can't read {path}: {error.strerror}") from error
    except (KeyError, TypeError, ValueError) as error:
        raise StorageError(f"{path} is damaged or isn't a splitapp file") from error


def save_groups(path: Path, groups: list[Group]) -> None:
    """Write every group.

    The data goes to a temporary file first, so a failure halfway leaves the
    old file as it was.
    """
    data = {"version": FORMAT_VERSION, "groups": [_write_group(group) for group in groups]}
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    except OSError as error:
        raise StorageError(f"Can't write {path}: {error.strerror}") from error


def _write_group(group: Group) -> dict[str, Any]:
    return {
        "id": group.id,
        "name": group.name,
        "next_number": group.next_number,
        "members": [
            {"id": member.id, "name": member.name, "active": member.active}
            for member in group.members
        ],
        "expenses": [
            {
                "id": expense.id,
                "description": expense.description,
                "amount": expense.amount,
                "paid_by": expense.paid_by,
                "shares": [
                    {"member_id": share.member_id, "amount": share.amount}
                    for share in expense.shares
                ],
                "spent_on": expense.spent_on.isoformat(),
                "category": expense.category,
            }
            for expense in group.expenses
        ],
        "payments": [
            {
                "id": payment.id,
                "from_member": payment.from_member,
                "to_member": payment.to_member,
                "amount": payment.amount,
                "paid_on": payment.paid_on.isoformat(),
            }
            for payment in group.payments
        ],
    }


def _read_group(data: Any) -> Group:
    group = Group(
        id=_get(data, "id", str),
        name=_get(data, "name", str),
        members=[_read_member(item) for item in _get(data, "members", list)],
        expenses=[_read_expense(item) for item in _get(data, "expenses", list)],
        payments=[_read_payment(item) for item in _get(data, "payments", list)],
        next_number=_get(data, "next_number", int),
    )
    _check_references(group)
    return group


def _read_member(data: Any) -> Member:
    return Member(_get(data, "id", str), _get(data, "name", str), _get(data, "active", bool))


def _read_expense(data: Any) -> Expense:
    shares = tuple(
        Share(_get(item, "member_id", str), _get(item, "amount", int))
        for item in _get(data, "shares", list)
    )
    amount = _get(data, "amount", int)
    if sum(share.amount for share in shares) != amount:
        raise ValueError("shares don't add up")
    return Expense(
        id=_get(data, "id", str),
        description=_get(data, "description", str),
        amount=amount,
        paid_by=_get(data, "paid_by", str),
        shares=shares,
        spent_on=date.fromisoformat(_get(data, "spent_on", str)),
        category=_get(data, "category", str),
    )


def _read_payment(data: Any) -> Payment:
    return Payment(
        id=_get(data, "id", str),
        from_member=_get(data, "from_member", str),
        to_member=_get(data, "to_member", str),
        amount=_get(data, "amount", int),
        paid_on=date.fromisoformat(_get(data, "paid_on", str)),
    )


def _check_references(group: Group) -> None:
    """Refuse expenses and payments of people who aren't in the group."""
    used = {expense.paid_by for expense in group.expenses}
    used |= {share.member_id for expense in group.expenses for share in expense.shares}
    used |= {payment.from_member for payment in group.payments}
    used |= {payment.to_member for payment in group.payments}
    if not used <= {member.id for member in group.members}:
        raise ValueError("unknown member")


def _get(data: Any, key: str, kind: type) -> Any:
    """Return ``data[key]`` if it has exactly the expected type."""
    value = data[key]
    if type(value) is not kind:
        raise TypeError(f"{key} must be {kind.__name__}")
    return value

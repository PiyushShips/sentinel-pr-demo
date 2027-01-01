"""The command line: ``python -m splitapp.cli --help``."""

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

from splitapp.errors import DuplicateError, InvalidInputError, NotFoundError, SplitAppError
from splitapp.expenses import add_expense, change_amount, delete_expense
from splitapp.groups import add_member, create_group, find_by_name, find_group, remove_member
from splitapp.models import Group, Share
from splitapp.money import format_amount, parse_amount
from splitapp.reports import (
    balance_report,
    history_report,
    member_report,
    settle_report,
    spending_report,
)
from splitapp.settle import delete_payment, record_payment, settle_all
from splitapp.splits import split_by_parts, split_by_percent, split_equally, split_exactly
from splitapp.storage import load_groups, save_groups
from splitapp.validation import CATEGORIES, require_member

type Command = Callable[[list[Group], argparse.Namespace], str]


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command. Return 0 if it worked and 1 if it was refused."""
    args = _build_parser().parse_args(argv)
    try:
        groups = load_groups(args.file)
        message = args.run(groups, args)
        if args.changes_data:
            save_groups(args.file, groups)
    except SplitAppError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(message)
    return 0


def _new_group(groups: list[Group], args: argparse.Namespace) -> str:
    group = create_group(f"g{len(groups) + 1}", args.group, args.members)
    try:
        existing = find_group(groups, group.name)
    except NotFoundError:
        groups.append(group)
        return f"Created {group.name}"
    raise DuplicateError(f"There is already a group called {existing.name}")


def _join(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    return f"{add_member(group, args.member).name} is in {group.name}"


def _leave(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    member = find_by_name(group, args.member)
    remove_member(group, member.id)
    return f"{member.name} has left {group.name}"


def _spend(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    amount = parse_amount(args.amount)
    expense = add_expense(
        group,
        args.description,
        amount,
        find_by_name(group, args.paid_by).id,
        _parse_date(args.on),
        _read_split(group, amount, args),
        args.category,
    )
    return f"Added {expense.id}: {expense.description}, {format_amount(expense.amount)}"


def _correct(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    expense = change_amount(group, args.expense, parse_amount(args.amount))
    return f"{expense.id} is now {format_amount(expense.amount)}, split equally"


def _pay(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    sender = find_by_name(group, args.sender)
    receiver = find_by_name(group, args.receiver)
    amount = parse_amount(args.amount)
    payment = record_payment(group, sender.id, receiver.id, amount, _parse_date(args.on))
    return f"Added {payment.id}: {sender.name} paid {receiver.name} {format_amount(amount)}"


def _settle_all(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    lines = []
    for payment in settle_all(group, _parse_date(args.on)):
        sender = require_member(group, payment.from_member)
        receiver = require_member(group, payment.to_member)
        amount = format_amount(payment.amount)
        lines.append(f"Added {payment.id}: {sender.name} paid {receiver.name} {amount}")
    return "\n".join(lines) or "Everyone is settled up"


def _delete(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    if args.item.startswith("p"):
        return f"Deleted payment {delete_payment(group, args.item).id}"
    return f"Deleted expense {delete_expense(group, args.item).id}"


def _spending(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    first = _parse_date(args.first, date.min)
    last = _parse_date(args.last, date.max)
    return spending_report(group, first, last)


def _member(groups: list[Group], args: argparse.Namespace) -> str:
    group = find_group(groups, args.group)
    return member_report(group, find_by_name(group, args.member).id)


def _show(report: Callable[[Group], str]) -> Command:
    """Make a command that prints a report about one group."""
    return lambda groups, args: report(find_group(groups, args.group))


def _read_split(group: Group, amount: int, args: argparse.Namespace) -> Sequence[Share] | None:
    """Return the shares the user asked for, or None to share with everyone."""
    if args.among:
        return split_equally(amount, [find_by_name(group, name).id for name in args.among])
    if args.parts:
        parts = _read_pairs(group, args.parts)
        return split_by_parts(amount, {key: _parse_whole(text) for key, text in parts.items()})
    if args.percent:
        return split_by_percent(amount, _read_pairs(group, args.percent))
    if args.exact:
        exact = _read_pairs(group, args.exact)
        return split_exactly(amount, {key: parse_amount(text) for key, text in exact.items()})
    return None


def _read_pairs(group: Group, items: Sequence[str]) -> dict[str, str]:
    """Turn items such as ``Asha=2`` into values by member ID."""
    pairs: dict[str, str] = {}
    for item in items:
        name, separator, value = item.rpartition("=")
        if not separator:
            raise InvalidInputError(f"Write {item!r} as NAME=VALUE")
        member = find_by_name(group, name)
        if member.id in pairs:
            raise InvalidInputError(f"{member.name} is listed twice")
        pairs[member.id] = value
    return pairs


def _parse_whole(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise InvalidInputError(f"Not a whole number: {text!r}") from None


def _parse_date(text: str | None, default: date | None = None) -> date:
    """Read a date. Without text, use ``default``, or today if there is none."""
    if text is None:
        return default or date.today()
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise InvalidInputError(f"Write the date as YYYY-MM-DD, not {text!r}") from None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="splitapp", description="Share expenses in a group.")
    parser.add_argument("--file", type=Path, default=Path("splitapp.json"), help="the data file")
    commands = parser.add_subparsers(required=True, metavar="COMMAND")

    def command(name: str, text: str, run: Command, changes_data: bool) -> argparse.ArgumentParser:
        added = commands.add_parser(name, help=text, description=text)
        added.add_argument("group", help="name of the group")
        added.set_defaults(run=run, changes_data=changes_data)
        return added

    command("new", "Create a group", _new_group, True).add_argument("members", nargs="+")
    command("join", "Add a member", _join, True).add_argument("member")
    command("leave", "Remove a settled member", _leave, True).add_argument("member")

    spend = command("spend", "Add an expense", _spend, True)
    spend.add_argument("description")
    spend.add_argument("amount")
    spend.add_argument("paid_by")
    spend.add_argument("--on", metavar="DATE", help="YYYY-MM-DD, today if left out")
    spend.add_argument("--category", default="general", help=", ".join(CATEGORIES))
    split = spend.add_mutually_exclusive_group()
    split.add_argument("--among", action="append", metavar="NAME", help="repeat for each member")
    split.add_argument("--parts", action="append", metavar="NAME=N", help="such as Asha=2")
    split.add_argument("--percent", action="append", metavar="NAME=N", help="such as Asha=62.5")
    split.add_argument("--exact", action="append", metavar="NAME=N", help="such as Asha=450")

    correct = command("correct", "Change an amount and split it equally", _correct, True)
    correct.add_argument("expense", help="ID such as e4")
    correct.add_argument("amount")

    pay = command("pay", "Record a payment between members", _pay, True)
    pay.add_argument("sender")
    pay.add_argument("receiver")
    pay.add_argument("amount")
    pay.add_argument("--on", metavar="DATE", help="YYYY-MM-DD, today if left out")

    settle = command("settle-all", "Record all the suggested payments", _settle_all, True)
    settle.add_argument("--on", metavar="DATE", help="YYYY-MM-DD, today if left out")

    delete = command("delete", "Delete an expense or a payment", _delete, True)
    delete.add_argument("item", help="ID such as e4 or p5")

    command("balances", "Show who owes and who is owed", _show(balance_report), False)
    command("settle", "Suggest payments that settle the group", _show(settle_report), False)
    command("history", "List expenses and payments", _show(history_report), False)
    command("member", "Show the totals of one member", _member, False).add_argument("member")
    spending = command("spending", "Show spending by category and month", _spending, False)
    spending.add_argument("--from", dest="first", metavar="DATE", help="first date to include")
    spending.add_argument("--to", dest="last", metavar="DATE", help="last date to include")
    return parser


if __name__ == "__main__":
    sys.exit(main())

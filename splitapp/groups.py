"""Create groups and manage who is in them."""

from collections.abc import Iterable

from splitapp.balances import member_balance
from splitapp.errors import DuplicateError, InvalidInputError, NotFoundError, NotSettledError
from splitapp.models import Group, Member
from splitapp.validation import clean_name, require_active


def create_group(group_id: str, name: str, member_names: list[str]) -> Group:
    """Create a group with its first members."""
    group = Group(id=group_id, name=clean_name(name))
    for member_name in member_names:
        add_member(group, member_name)
    return group


def add_member(group: Group, name: str) -> Member:
    """Add a person. Someone who left before gets their old record back.

    Names are compared without upper and lower case, so ``asha`` and ``Asha``
    are the same person.
    """
    cleaned = clean_name(name)
    existing = _find(group, cleaned)
    if existing is not None:
        if existing.active:
            raise DuplicateError(f"{existing.name} is already in {group.name}")
        existing.active = True
        return existing
    member = Member(id=group.new_id("m"), name=cleaned)
    group.members.append(member)
    return member


def remove_member(group: Group, member_id: str) -> None:
    """Mark a member as having left. Their balance must be zero."""
    member = require_active(group, member_id)
    if member_balance(group, member_id) != 0:
        raise NotSettledError(f"{member.name} must settle up before leaving")
    member.active = False


def rename_member(group: Group, member_id: str, new_name: str) -> Member:
    """Change a member's name. It can't match another member's name."""
    member = require_active(group, member_id)
    cleaned = clean_name(new_name)
    existing = _find(group, cleaned)
    if existing is not None and existing.id != member_id:
        raise DuplicateError(f"The name {cleaned} is already used in {group.name}")
    member.name = cleaned
    return member


def find_by_name(group: Group, name: str) -> Member:
    """Return the member with this name, or the only one whose name starts with it."""
    wanted = clean_name(name).casefold()
    matches = []
    for member in group.active_members():
        known = member.name.casefold()
        if known == wanted:
            return member
        if known.startswith(wanted):
            matches.append(member)
    if not matches:
        raise NotFoundError(f"Nobody called {name!r} in {group.name}")
    if len(matches) > 1:
        names = ", ".join(member.name for member in matches)
        raise InvalidInputError(f"{name!r} could be any of: {names}")
    return matches[0]


def find_group(groups: Iterable[Group], name: str) -> Group:
    """Return the group with this name, without comparing upper and lower case."""
    wanted = clean_name(name).casefold()
    for group in groups:
        if group.name.casefold() == wanted:
            return group
    raise NotFoundError(f"No group called {name!r}")


def _find(group: Group, name: str) -> Member | None:
    wanted = name.casefold()
    return next((member for member in group.members if member.name.casefold() == wanted), None)

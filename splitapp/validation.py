"""Checks shared by the rest of the app."""

from collections.abc import Iterable

from splitapp.errors import InvalidInputError, NotFoundError
from splitapp.models import Group, Member

MAX_NAME_LENGTH = 40
MAX_DESCRIPTION_LENGTH = 100
CATEGORIES = ("general", "food", "travel", "stay", "fun", "bills")


def clean_text(value: str, label: str, max_length: int) -> str:
    """Return ``value`` with extra spaces removed, or refuse it."""
    cleaned = " ".join(value.split())
    if not cleaned:
        raise InvalidInputError(f"{label} can't be empty")
    if len(cleaned) > max_length:
        raise InvalidInputError(f"{label} can't be longer than {max_length} characters")
    return cleaned


def clean_name(value: str) -> str:
    """Check the name of a person or group."""
    return clean_text(value, "Name", MAX_NAME_LENGTH)


def clean_description(value: str) -> str:
    """Check the description of an expense."""
    return clean_text(value, "Description", MAX_DESCRIPTION_LENGTH)


def clean_category(value: str) -> str:
    """Return a known category in lower case."""
    category = value.strip().lower()
    if category not in CATEGORIES:
        raise InvalidInputError(f"Category must be one of: {', '.join(CATEGORIES)}")
    return category


def require_positive(amount: int) -> int:
    """Refuse an amount of zero or less."""
    if amount <= 0:
        raise InvalidInputError("The amount must be above zero")
    return amount


def require_member(group: Group, member_id: str) -> Member:
    """Return a member of the group, including one who has left."""
    for member in group.members:
        if member.id == member_id:
            return member
    raise NotFoundError(f"No member {member_id!r} in {group.name}")


def require_active(group: Group, member_id: str) -> Member:
    """Return a member who hasn't left the group."""
    member = require_member(group, member_id)
    if not member.active:
        raise InvalidInputError(f"{member.name} has left {group.name}")
    return member


def require_unique(member_ids: Iterable[str]) -> list[str]:
    """Return the IDs as a list, or refuse them if one is repeated."""
    ids = list(member_ids)
    if len(set(ids)) != len(ids):
        raise InvalidInputError("Each member can be listed only once")
    return ids

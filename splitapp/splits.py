"""Ways to divide an expense between members.

Every function returns one share per member, and the shares add up to exactly
the full amount. A share can be zero when the amount is too small to divide.
"""

import re
from collections.abc import Mapping, Sequence

from splitapp.errors import InvalidInputError
from splitapp.models import Share
from splitapp.money import allocate
from splitapp.validation import require_positive, require_unique

_PERCENT = re.compile(r"(\d{1,3})(?:\.(\d{1,2}))?", re.ASCII)


def split_equally(amount: int, member_ids: Sequence[str]) -> tuple[Share, ...]:
    """Divide evenly. Any paise left over go to the first members listed."""
    require_positive(amount)
    ids = require_unique(member_ids)
    if not ids:
        raise InvalidInputError("Choose at least one member")
    return _to_shares(ids, allocate(amount, [1] * len(ids)))


def split_by_parts(amount: int, parts: Mapping[str, int]) -> tuple[Share, ...]:
    """Divide by whole parts, such as 2 for a couple and 1 for a single person."""
    require_positive(amount)
    if not parts:
        raise InvalidInputError("Choose at least one member")
    return _to_shares(list(parts), allocate(amount, list(parts.values())))


def split_by_percent(amount: int, percents: Mapping[str, str]) -> tuple[Share, ...]:
    """Divide by percentages with up to two decimals. They must total 100."""
    require_positive(amount)
    weights = {member_id: _to_basis_points(text) for member_id, text in percents.items()}
    if sum(weights.values()) != 100 * 100:
        raise InvalidInputError("Percentages must add up to 100")
    return _to_shares(list(weights), allocate(amount, list(weights.values())))


def split_exactly(amount: int, amounts: Mapping[str, int]) -> tuple[Share, ...]:
    """Use the given amounts. They must add up to the full amount."""
    require_positive(amount)
    if any(value < 0 for value in amounts.values()):
        raise InvalidInputError("A share can't be negative")
    if sum(amounts.values()) != amount:
        raise InvalidInputError("The shares must add up to the full amount")
    return _to_shares(list(amounts), list(amounts.values()))


def _to_basis_points(text: str) -> int:
    """Turn a percentage such as ``33.33`` into hundredths of a percent."""
    match = _PERCENT.fullmatch(text.strip())
    if match is None:
        raise InvalidInputError(f"Not a valid percentage: {text!r}")
    return int(match.group(1)) * 100 + int((match.group(2) or "").ljust(2, "0"))


def _to_shares(member_ids: Sequence[str], amounts: Sequence[int]) -> tuple[Share, ...]:
    """Pair each member with an amount."""
    pairs = zip(member_ids, amounts, strict=True)
    return tuple(Share(member_id, amount) for member_id, amount in pairs)

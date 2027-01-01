"""Read, show and divide amounts of money, in whole paise."""

import re
from collections.abc import Sequence

from splitapp.errors import InvalidInputError

PAISE_PER_RUPEE = 100

MAX_RUPEE_DIGITS = 12

_PLAIN = r"\d+"
_INDIAN = r"\d{1,2}(?:,\d{2})*,\d{3}"
_INTERNATIONAL = r"\d{1,3}(?:,\d{3})+"
_AMOUNT = re.compile(rf"({_PLAIN}|{_INDIAN}|{_INTERNATIONAL})(?:\.(\d{{1,2}}))?", re.ASCII)


def parse_amount(text: str) -> int:
    """Turn text such as ``₹1,250.50`` into paise.

    Commas may follow the Indian or the international style. Negative amounts,
    more than two decimal places and more than 12 digits of rupees are refused.
    """
    cleaned = text.strip().removeprefix("₹").strip()
    match = _AMOUNT.fullmatch(cleaned)
    if match is None:
        raise InvalidInputError(f"Not a valid amount: {text!r}")
    digits = match.group(1).replace(",", "")
    if len(digits) > MAX_RUPEE_DIGITS:
        raise InvalidInputError("The amount is too large")
    rupees = int(digits)
    paise = int((match.group(2) or "").ljust(2, "0"))
    return rupees * PAISE_PER_RUPEE + paise


def format_amount(paise: int) -> str:
    """Show paise as rupees with Indian commas, such as ``₹1,25,000.50``."""
    sign = "-" if paise < 0 else ""
    rupees, rest = divmod(abs(paise), PAISE_PER_RUPEE)
    digits = str(rupees)
    head, tail = digits[:-3], digits[-3:]
    pairs = []
    while head:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return f"{sign}₹{','.join([*pairs, tail])}.{rest:02d}"


def allocate(total: int, weights: Sequence[int]) -> list[int]:
    """Divide ``total`` in proportion to ``weights`` without losing a paisa.

    Each part is rounded down first. The paise left over go one each to the
    parts that lost the most by rounding, and earlier parts win ties.
    """
    if total < 0:
        raise InvalidInputError("The total can't be negative")
    if any(weight < 0 for weight in weights):
        raise InvalidInputError("A weight can't be negative")
    weight_sum = sum(weights)
    if weight_sum == 0:
        raise InvalidInputError("At least one weight must be above zero")

    parts = [total * weight // weight_sum for weight in weights]
    lost = [total * weight % weight_sum for weight in weights]
    left_over = total - sum(parts)
    by_loss = sorted(range(len(parts)), key=lambda index: -lost[index])
    for index in by_loss[:left_over]:
        parts[index] += 1
    return parts

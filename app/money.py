"""Money helpers. Amounts are integer cents; no floats are used anywhere."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import NamedTuple


class Range(NamedTuple):
    """A low / likely / high amount in integer cents."""

    low: int
    likely: int
    high: int

    def plus(self, other: "Range") -> "Range":
        return Range(*(a + b for a, b in zip(self, other, strict=True)))


ZERO = Range(0, 0, 0)


def total(ranges) -> Range:
    result = ZERO
    for item in ranges:
        result = result.plus(item)
    return result


def round_half_up(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_cents(dollars: Decimal) -> int:
    return round_half_up(dollars * 100)


def allocate(amount: int, weights: Sequence[int | Decimal]) -> list[int]:
    """Split `amount` in proportion to `weights` using largest-remainder rounding.

    The parts always sum to `amount`. Ties go to the earlier position.
    """
    if amount < 0 or any(w < 0 for w in weights):
        raise ValueError("amount and weights must be non-negative")
    fractions = [Fraction(w) for w in weights]
    weight_sum = sum(fractions)
    if weight_sum == 0:
        if amount:
            raise ValueError("cannot allocate a non-zero amount over zero weights")
        return [0] * len(fractions)
    exact = [amount * w / weight_sum for w in fractions]
    parts = [e.numerator // e.denominator for e in exact]
    by_remainder = sorted(range(len(parts)), key=lambda i: (parts[i] - exact[i], i))
    for i in by_remainder[: amount - sum(parts)]:
        parts[i] += 1
    return parts

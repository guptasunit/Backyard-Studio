import pytest

from app.money import allocate


def test_largest_remainder_sums_exactly_and_breaks_ties_early():
    assert allocate(100, [1, 1, 1]) == [34, 33, 33]
    assert allocate(7, [5, 0, 5]) == [4, 0, 3]
    assert allocate(0, [0, 0]) == [0, 0]
    for amount in (1, 99, 100_001, 987_654_321):
        assert sum(allocate(amount, [3, 7, 11, 13])) == amount


def test_allocate_refuses_to_lose_money():
    with pytest.raises(ValueError):
        allocate(1, [0, 0])

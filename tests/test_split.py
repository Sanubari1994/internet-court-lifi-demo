"""Tests for the settlement split math (percent -> exact wei amounts).

Run: python tests/test_split.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "demo"))

from run_demo import split_amounts  # noqa: E402

TOTAL = 10_000_000_000_000_000  # 0.01 ETH in wei


def test_buyer_wins_full_refund():
    buyer, seller = split_amounts(TOTAL, 100)
    assert buyer == TOTAL
    assert seller == 0


def test_seller_wins_full_payout():
    buyer, seller = split_amounts(TOTAL, 0)
    assert buyer == 0
    assert seller == TOTAL


def test_split_is_proportional():
    buyer, seller = split_amounts(TOTAL, 30)
    assert buyer == 3_000_000_000_000_000
    assert seller == 7_000_000_000_000_000


def test_total_always_preserved():
    for pct in range(0, 101):
        buyer, seller = split_amounts(TOTAL, pct)
        assert buyer + seller == TOTAL, pct
        assert 0 <= buyer <= TOTAL
    # Odd totals must not lose wei to rounding either.
    for pct in range(0, 101):
        buyer, seller = split_amounts(999_999_999, pct)
        assert buyer + seller == 999_999_999, pct


if __name__ == "__main__":
    tests = [
        test_buyer_wins_full_refund,
        test_seller_wins_full_payout,
        test_split_is_proportional,
        test_total_always_preserved,
    ]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
    print(f"\n{len(tests)}/{len(tests)} tests passed")

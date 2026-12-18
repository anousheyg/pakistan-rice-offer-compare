"""Tests for rice_compare.compare.compare_offers.

compare_offers only combines the functions in calculator.py, so these tests check
the wiring with the Test 1 numbers (see tests/test_calculator.py for the hand
calculations of net and present value).

Hand calculation of the extra numbers, Test 1 (400 kg = 10 maund, 2% per month):
  Offer A: net 38,000   per kg 38,000 / 400 = 95       per maund 38,000 / 10 = 3,800
  Offer B: net 38,270   per kg 38,270 / 400 = 95.675   per maund 38,270 / 10 = 3,827
           PV 37,519.61 per kg 37,519.61 / 400 = 93.799  per maund 3,751.96
  A's PV is 38,000 and B's is 37,519.61, so A is better.
  Tie rule: "tie" when the two present values are within 1 PKR of each other.
  Break-even delay for B:  (30 / 0.02) * (38,270 / 38,000 - 1) = 1500 * 0.0071053
                           = 10.658 days
  Break-even waiting cost: 30 * (38,270 - 38,000) / (38,000 * 30 - 38,270 * 0)
                           = 8,100 / 1,140,000 = 0.0071053 -> 0.7105 %
"""

from dataclasses import FrozenInstanceError, replace

import pytest

from rice_compare.compare import Offer, compare_offers

SHARED = dict(
    quantity=10, quantity_unit="maund", maund_kg=40, waiting_cost_pct_per_month=2
)
OFFER_A = Offer(
    price=4000, price_unit="maund", deduction_pct=2,
    transport=1000, fees=200, delay_days=0,
)
OFFER_B = Offer(
    price=4100, price_unit="maund", deduction_pct=3,
    transport=1500, fees=0, delay_days=30,
)


def run(offer_a=OFFER_A, offer_b=OFFER_B, **shared_changes):
    return compare_offers(**{**SHARED, **shared_changes}, offer_a=offer_a, offer_b=offer_b)


def test_offer_a_figures():
    a = run()["a"]
    assert a["net"] == pytest.approx(38_000)
    assert a["per_kg"] == pytest.approx(95)
    assert a["per_maund"] == pytest.approx(3_800)
    assert a["present_value"] == pytest.approx(38_000)


def test_offer_b_figures():
    b = run()["b"]
    assert b["net"] == pytest.approx(38_270)
    assert b["per_kg"] == pytest.approx(95.675)
    assert b["per_maund"] == pytest.approx(3_827)
    assert b["present_value"] == pytest.approx(37_519.61, abs=0.005)


def test_per_kg_and_per_maund_are_of_the_net_not_the_present_value():
    # Both "per" figures describe the net. The present value has its own pair.
    b = run()["b"]
    assert b["pv_per_kg"] == pytest.approx(37_519.61 / 400, abs=0.0001)
    assert b["pv_per_maund"] == pytest.approx(3_751.96, abs=0.005)


def test_better_offer_is_a_in_test_1():
    assert run()["better"] == "A"


def test_better_offer_is_b_when_offers_are_swapped():
    assert run(offer_a=OFFER_B, offer_b=OFFER_A)["better"] == "B"


def test_better_offer_is_tie_for_identical_offers():
    assert run(offer_a=OFFER_A, offer_b=OFFER_A)["better"] == "tie"


def test_better_offer_uses_present_value_not_net():
    # B has the higher net (38,270 > 38,000) but A wins on present value.
    result = run()
    assert result["b"]["net"] > result["a"]["net"]
    assert result["better"] == "A"


def test_break_even_values_test_1():
    result = run()
    assert result["break_even_delay_days"] == pytest.approx(10.66, abs=0.005)
    assert result["break_even_waiting_cost_pct"] == pytest.approx(0.7105, abs=0.00005)


def test_break_even_delay_is_none_when_waiting_cost_is_zero():
    # Waiting is free, so no delay changes the result. Break-even cost still exists.
    result = run(waiting_cost_pct_per_month=0)
    assert result["break_even_delay_days"] is None
    assert result["break_even_waiting_cost_pct"] == pytest.approx(0.7105, abs=0.00005)


def test_break_even_waiting_cost_is_none_when_delays_are_equal_at_zero():
    # Both paid today: the higher net always wins, no waiting cost can flip it.
    offer_b_today = replace(OFFER_B, delay_days=0)
    result = run(offer_b=offer_b_today)
    assert result["break_even_waiting_cost_pct"] is None


def test_invalid_input_raises_value_error():
    bad_offer = replace(OFFER_A, price=-1)
    with pytest.raises(ValueError):
        run(offer_a=bad_offer)


# ---------------------------------------------------------------------------
# Tie rule: the winner is "tie" when the present values differ by 1 PKR or less.
# ---------------------------------------------------------------------------


def test_tie_when_present_values_differ_by_less_than_1_pkr():
    # Same as A, but 0.50 more in fees: net 37,999.50, PV differs by 0.50 -> tie.
    result = run(offer_a=OFFER_A, offer_b=replace(OFFER_A, fees=200.5))
    assert result["better"] == "tie"


def test_no_tie_when_present_values_differ_by_more_than_1_pkr():
    # 2 PKR more in fees: PV differs by 2 -> A is better.
    result = run(offer_a=OFFER_A, offer_b=replace(OFFER_A, fees=202))
    assert result["better"] == "A"


def test_same_deal_entered_per_kg_and_per_maund_is_a_tie():
    # 4,000 per maund at 40 kg per maund is exactly 100 per kg, so the two
    # offers are the same deal written in different units.
    per_maund_offer = Offer(
        price=4000, price_unit="maund", deduction_pct=2,
        transport=1000, fees=200, delay_days=0,
    )
    per_kg_offer = Offer(
        price=100, price_unit="kg", deduction_pct=2,
        transport=1000, fees=200, delay_days=0,
    )
    result = run(offer_a=per_maund_offer, offer_b=per_kg_offer)
    assert result["better"] == "tie"
    assert result["a"]["net"] == pytest.approx(result["b"]["net"])


# ---------------------------------------------------------------------------
# A delay on offer A: A paid at 10 days, B at 40 days, waiting cost 2% per month.
#
#   PV_A = 38,000 / (1 + 0.02 * 10 / 30) = 38,000 / 1.006667 = 37,748.34
#   PV_B = 38,270 / (1 + 0.02 * 40 / 30) = 38,270 / 1.026667 = 37,275.97
#   A is better.
#   Break-even delay for B: (30 / 0.02) * (38,270 / 37,748.34 - 1) = 20.73 days
#     (B must be paid within about 20.73 days to tie A, which is paid at day 10)
#   Break-even waiting cost: 30 * (38,270 - 38,000) / (38,000 * 40 - 38,270 * 10)
#     = 8,100 / 1,137,300 = 0.007122 -> 0.7122 %
# ---------------------------------------------------------------------------


def test_delay_on_offer_a():
    offer_a = replace(OFFER_A, delay_days=10)
    offer_b = replace(OFFER_B, delay_days=40)
    result = run(offer_a=offer_a, offer_b=offer_b)
    assert result["a"]["present_value"] == pytest.approx(37_748.34, abs=0.005)
    assert result["b"]["present_value"] == pytest.approx(37_275.97, abs=0.005)
    assert result["better"] == "A"
    assert result["break_even_delay_days"] == pytest.approx(20.73, abs=0.005)
    assert result["break_even_waiting_cost_pct"] == pytest.approx(0.7122, abs=0.00005)


def test_offer_is_frozen():
    with pytest.raises(FrozenInstanceError):
        OFFER_A.price = 1


# ---------------------------------------------------------------------------
# pv_difference: the gap between the two present values, in PKR, never negative.
# Test 1: 38,000 - 37,519.61 = 480.39 (A is ahead).
# ---------------------------------------------------------------------------


def test_pv_difference_test_1():
    assert run()["pv_difference"] == pytest.approx(480.39, abs=0.005)


def test_pv_difference_is_the_same_when_offers_are_swapped():
    # Absolute value: it says how big the gap is, not who is ahead ("better" does that).
    assert run(offer_a=OFFER_B, offer_b=OFFER_A)["pv_difference"] == pytest.approx(
        480.39, abs=0.005
    )


def test_pv_difference_is_zero_for_identical_offers():
    assert run(offer_a=OFFER_A, offer_b=OFFER_A)["pv_difference"] == 0

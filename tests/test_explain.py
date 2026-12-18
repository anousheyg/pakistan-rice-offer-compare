"""Tests for rice_compare.explain: the sentences the app shows.

Results come from compare_offers with the Test 1 numbers (see test_compare.py for
the hand calculations): PV gap 480.39, break-even delay 10.66 days, break-even
waiting cost 0.7105 %. Rounded for display: PKR 480, 10.7 days, 0.71 %.
"""

from dataclasses import replace

from rice_compare.compare import Offer, compare_offers
from rice_compare.explain import (
    break_even_delay_sentence,
    break_even_waiting_cost_sentence,
    verdict_sentence,
)

WAITING_COST = 2
OFFER_A = Offer(
    price=4000, price_unit="maund", deduction_pct=2,
    transport=1000, fees=200, delay_days=0,
)
OFFER_B = Offer(
    price=4100, price_unit="maund", deduction_pct=3,
    transport=1500, fees=0, delay_days=30,
)


def compare(offer_a=OFFER_A, offer_b=OFFER_B, waiting_cost=WAITING_COST):
    return compare_offers(
        quantity=10, quantity_unit="maund", maund_kg=40,
        waiting_cost_pct_per_month=waiting_cost,
        offer_a=offer_a, offer_b=offer_b,
    )


def delay_sentence(offer_a=OFFER_A, offer_b=OFFER_B, waiting_cost=WAITING_COST):
    return break_even_delay_sentence(
        compare(offer_a, offer_b, waiting_cost),
        offer_a=offer_a, offer_b=offer_b, waiting_cost_pct_per_month=waiting_cost,
    )


def cost_sentence(offer_a=OFFER_A, offer_b=OFFER_B, waiting_cost=WAITING_COST):
    return break_even_waiting_cost_sentence(
        compare(offer_a, offer_b, waiting_cost), waiting_cost_pct_per_month=waiting_cost,
    )


# --- verdict ---------------------------------------------------------------


def test_verdict_when_a_is_better():
    assert verdict_sentence(compare()) == (
        "Offer A is better: in today's money it is worth about PKR 480 more than Offer B."
    )


def test_verdict_when_b_is_better_swaps_the_names():
    assert verdict_sentence(compare(OFFER_B, OFFER_A)) == (
        "Offer B is better: in today's money it is worth about PKR 480 more than Offer A."
    )


def test_verdict_for_a_tie():
    result = compare(OFFER_A, OFFER_A)
    assert verdict_sentence(result) == (
        "The two offers are about equal: their present values are within PKR 1 "
        "of each other."
    )


# --- break-even delay ------------------------------------------------------


def test_delay_sentence_test_1():
    assert delay_sentence() == (
        "Offer B is worth exactly the same as Offer A if B is paid 10.7 days from now "
        "(you entered 30), with A paid in 0 days. "
        "If B pays sooner than that, B is better. If later, A is better."
    )


def test_delay_sentence_uses_the_actual_delay_of_offer_a():
    # A paid at 10 days, B at 40: break-even 20.73 days (see test_compare.py).
    sentence = delay_sentence(
        offer_a=replace(OFFER_A, delay_days=10), offer_b=replace(OFFER_B, delay_days=40)
    )
    assert sentence == (
        "Offer B is worth exactly the same as Offer A if B is paid 20.7 days from now "
        "(you entered 40), with A paid in 10 days. "
        "If B pays sooner than that, B is better. If later, A is better."
    )


def test_delay_none_when_waiting_cost_is_zero():
    assert delay_sentence(waiting_cost=0) == (
        "No break-even delay: you set the waiting cost to 0%, so a late payment costs "
        "you nothing and no delay can change which offer is better."
    )


def test_delay_none_when_an_offer_has_a_net_of_zero_or_less():
    # Fees of 40,000 on a 39,200 sale after deduction: net = 39,200 - 1,000 - 40,000.
    losing_a = replace(OFFER_A, fees=40_000)
    assert delay_sentence(offer_a=losing_a) == (
        "No break-even delay: at least one offer has a net amount of zero or less "
        "(its deductions and fees are as large as the sale), so there is no "
        "meaningful tie."
    )


def test_delay_none_when_b_is_worth_less_even_if_paid_today():
    # B net 3000 * 10 = 30,000 minus 3% and 1,500 is about 28,590, far below A's 38,000.
    cheap_b = replace(OFFER_B, price=3000)
    assert delay_sentence(offer_b=cheap_b) == (
        "No break-even delay: Offer B is worth less than Offer A even if B were paid "
        "today, so paying B sooner cannot make them equal."
    )


# --- break-even waiting cost -----------------------------------------------


def test_waiting_cost_sentence_test_1():
    assert cost_sentence() == (
        "The two offers are worth the same at a waiting cost of 0.71% per month "
        "(you entered 2%). Below that, the offer with the higher net amount is better. "
        "Above it, the offer that is paid sooner is better."
    )


def test_waiting_cost_sentence_when_nets_are_equal():
    # Same deal as A but paid 30 days later: equal nets, so r* is exactly 0.
    same_net_later = replace(OFFER_A, delay_days=30)
    assert cost_sentence(offer_b=same_net_later) == (
        "The two offers have the same net amount, so they are worth the same only if "
        "waiting costs nothing (0% per month). At any higher waiting cost, the offer "
        "that is paid sooner is better."
    )


def test_waiting_cost_none_when_an_offer_has_a_net_of_zero_or_less():
    losing_a = replace(OFFER_A, fees=40_000)
    assert cost_sentence(offer_a=losing_a) == (
        "No break-even waiting cost: at least one offer has a net amount of zero or "
        "less (its deductions and fees are as large as the sale), so there is no "
        "meaningful tie."
    )


def test_waiting_cost_none_when_one_offer_is_better_at_every_waiting_cost():
    # Both paid today: the higher net always wins.
    paid_today = replace(OFFER_B, delay_days=0)
    assert cost_sentence(offer_b=paid_today) == (
        "No break-even waiting cost: one offer is better at every waiting cost (for "
        "example, it pays more and is also paid sooner, or both are paid at the same "
        "time), or the two offers are the same."
    )

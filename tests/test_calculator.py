"""Tests for rice_compare.calculator.

Every expected number below was worked out by hand (see the comments), not copied
from the code's output.
"""

import math
import re

import pytest

from rice_compare.calculator import (
    break_even_delay_days,
    break_even_waiting_cost_pct,
    net_amount,
    per_kg,
    per_maund,
    present_value,
)

# ---------------------------------------------------------------------------
# Test 1: the two-offer example used throughout these tests
#
# Shared inputs: quantity 10 maund, maund size 40 kg (so 400 kg),
#                waiting cost 2% per month.
#
# Offer A: price 4000 per maund, moisture deduction 2%, transport 1000 (lot total),
#          flat fees 200 (lot total), payment delay 0 days.
# Offer B: price 4100 per maund, moisture deduction 3%, transport 1500 (lot total),
#          flat fees 0, payment delay 30 days.
#
# Assumption: the percentage deduction is a share of the gross amount.
# Transport and flat fees are lot totals, subtracted after the percentage deduction.
#
# Hand calculation, offer A:
#   gross      = 10 maund * 4000       = 40,000
#   deduction  = 2% of 40,000          =    800   -> 39,200
#   minus transport 1,000 and fees 200 -> 39,200 - 1,000 - 200 = 38,000
#
# Hand calculation, offer B:
#   gross      = 10 maund * 4100       = 41,000
#   deduction  = 3% of 41,000          =  1,230   -> 39,770
#   minus transport 1,500, fees 0      -> 39,770 - 1,500 = 38,270
# ---------------------------------------------------------------------------

MAUND_KG = 40


def test_net_amount_offer_a():
    net = net_amount(
        quantity=10, quantity_unit="maund",
        price=4000, price_unit="maund",
        deduction_pct=2, transport=1000, fees=200,
        maund_kg=MAUND_KG,
    )
    assert net == pytest.approx(38_000)


def test_net_amount_offer_b():
    net = net_amount(
        quantity=10, quantity_unit="maund",
        price=4100, price_unit="maund",
        deduction_pct=3, transport=1500, fees=0,
        maund_kg=MAUND_KG,
    )
    assert net == pytest.approx(38_270)


# ---------------------------------------------------------------------------
# Test 2: the simplest case, no deductions, fees or delay.
# 100 kg * 50 per kg = 5,000.
# ---------------------------------------------------------------------------


def test_net_amount_simple_kg_case():
    net = net_amount(
        quantity=100, quantity_unit="kg",
        price=50, price_unit="kg",
        deduction_pct=0, transport=0, fees=0,
        maund_kg=MAUND_KG,
    )
    assert net == pytest.approx(5_000)


# ---------------------------------------------------------------------------
# Call-style and unit checks
# ---------------------------------------------------------------------------


def test_net_amount_rejects_positional_arguments_after_quantity():
    # Only `quantity` may be positional. Passing the rest by position must fail,
    # so price, transport and fees can never be swapped by accident.
    with pytest.raises(TypeError):
        net_amount(100, "kg", 50, "kg", 0, 0, 0, 40)


def test_net_amount_rejects_unknown_unit():
    with pytest.raises(ValueError):
        net_amount(
            100, quantity_unit="maunds",  # typo: should be "maund"
            price=50, price_unit="kg",
            deduction_pct=0, transport=0, fees=0, maund_kg=MAUND_KG,
        )


# ---------------------------------------------------------------------------
# Step 2: present value (what a delayed payment is worth today)
#
# Formula: PV = net / (1 + r * t / 30)
#   r = waiting cost as a fraction per month (the caller passes a percentage,
#       the function divides by 100), t = delay in days.
# Assumption: simple (not compounding) waiting cost, and a month is 30 days.
#
# Hand calculation, Test 1 (waiting cost 2% per month, so r = 0.02):
#   Offer A: delay 0 days  -> 1 + 0.02 * 0 / 30  = 1     -> PV = 38,000 / 1    = 38,000
#   Offer B: delay 30 days -> 1 + 0.02 * 30 / 30 = 1.02  -> PV = 38,270 / 1.02
#            = 37,519.607...  which rounds to 37,519.61
# ---------------------------------------------------------------------------


def test_present_value_offer_a_no_delay():
    pv = present_value(38_000, delay_days=0, waiting_cost_pct_per_month=2)
    assert pv == pytest.approx(38_000)


def test_present_value_offer_b():
    pv = present_value(38_270, delay_days=30, waiting_cost_pct_per_month=2)
    assert pv == pytest.approx(37_519.61, abs=0.005)


def test_present_value_zero_waiting_cost_equals_net():
    # r = 0: waiting is free, so a late payment is worth its full amount.
    pv = present_value(38_270, delay_days=30, waiting_cost_pct_per_month=0)
    assert pv == pytest.approx(38_270)


def test_present_value_converts_percent_inside_the_function():
    # Hand calculation: 10,000 at 3% per month, 60 days.
    #   1 + 0.03 * 60 / 30 = 1.06  -> 10,000 / 1.06 = 9,433.962...
    # Passing 3 (percent) must give this; passing 0.03 would barely discount.
    pv = present_value(10_000, delay_days=60, waiting_cost_pct_per_month=3)
    assert pv == pytest.approx(9_433.96, abs=0.005)


# ---------------------------------------------------------------------------
# Step 3: per-kg and per-maund figures
#
# per_kg    = amount / quantity in kg
# per_maund = amount / quantity in maund  (= per_kg * maund_kg)
# The amount can be a net or a present value; the functions only divide.
#
# Hand calculation, Test 1 (maund size 40 kg, quantity 10 maund = 400 kg):
#   Offer A net 38,000: per kg = 38,000 / 400 = 95       per maund = 38,000 / 10 = 3,800
#   Offer B net 38,270: per kg = 38,270 / 400 = 95.675   per maund = 38,270 / 10 = 3,827
# ---------------------------------------------------------------------------


def test_per_kg_and_per_maund_offer_a():
    kwargs = dict(quantity=10, quantity_unit="maund", maund_kg=MAUND_KG)
    assert per_kg(38_000, **kwargs) == pytest.approx(95)
    assert per_maund(38_000, **kwargs) == pytest.approx(3_800)


def test_per_kg_and_per_maund_offer_b():
    kwargs = dict(quantity=10, quantity_unit="maund", maund_kg=MAUND_KG)
    assert per_kg(38_270, **kwargs) == pytest.approx(95.675)
    assert per_maund(38_270, **kwargs) == pytest.approx(3_827)


def test_per_kg_and_per_maund_with_quantity_entered_in_kg():
    # Same lot as offer A, but the quantity is typed as 400 kg: same answers.
    kwargs = dict(quantity=400, quantity_unit="kg", maund_kg=MAUND_KG)
    assert per_kg(38_000, **kwargs) == pytest.approx(95)
    assert per_maund(38_000, **kwargs) == pytest.approx(3_800)


# ---------------------------------------------------------------------------
# Maund-size test: the same lot with a 40 kg maund vs a 37.3242 kg maund.
#
# Lot: 400 kg at 100 per kg, no deductions, fees or transport -> net 40,000.
#   The net does not depend on maund size, because the price is per kg.
#   per kg is 100 either way.
#   per maund = 100 * maund size:
#       40 kg maund      -> 4,000
#       37.3242 kg maund -> 100 * 37.3242 = 3,732.42
#
# The reverse lot: 10 maund at 4,000 per maund -> net 40,000 either way,
#   but 10 maund weighs 400 kg (maund = 40) or 373.242 kg (maund = 37.3242):
#       per kg at 40      -> 40,000 / 400     = 100
#       per kg at 37.3242 -> 40,000 / 373.242 = 4,000 / 37.3242 (about 107.17)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("maund_kg, expected_per_maund", [(40, 4_000), (37.3242, 3_732.42)])
def test_per_maund_depends_on_maund_size(maund_kg, expected_per_maund):
    net = net_amount(
        quantity=400, quantity_unit="kg",
        price=100, price_unit="kg",
        deduction_pct=0, transport=0, fees=0, maund_kg=maund_kg,
    )
    assert net == pytest.approx(40_000)  # per-kg price: maund size is irrelevant
    kwargs = dict(quantity=400, quantity_unit="kg", maund_kg=maund_kg)
    assert per_kg(net, **kwargs) == pytest.approx(100)
    assert per_maund(net, **kwargs) == pytest.approx(expected_per_maund)


@pytest.mark.parametrize("maund_kg, expected_per_kg", [(40, 100), (37.3242, 4_000 / 37.3242)])
def test_per_kg_depends_on_maund_size_when_quantity_is_in_maund(maund_kg, expected_per_kg):
    net = net_amount(
        quantity=10, quantity_unit="maund",
        price=4000, price_unit="maund",
        deduction_pct=0, transport=0, fees=0, maund_kg=maund_kg,
    )
    assert net == pytest.approx(40_000)  # per-maund price: maund size cancels out
    kwargs = dict(quantity=10, quantity_unit="maund", maund_kg=maund_kg)
    assert per_kg(net, **kwargs) == pytest.approx(expected_per_kg)
    assert per_maund(net, **kwargs) == pytest.approx(4_000)


# ---------------------------------------------------------------------------
# Mixed price-unit test: one offer quoted per kg, one per maund, same economics.
#
# With a 40 kg maund, 100 per kg is 4,000 per maund. Same lot (400 kg = 10 maund),
# same 2% deduction, transport 1,000, fees 200:
#   gross = 40,000 -> minus 2% (800) = 39,200 -> minus 1,200 = 38,000
# So both must give 38,000, and the quantity unit must not matter either.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("quantity, quantity_unit", [(400, "kg"), (10, "maund")])
def test_price_quoted_per_kg_or_per_maund_gives_same_net(quantity, quantity_unit):
    common = dict(
        quantity=quantity, quantity_unit=quantity_unit,
        deduction_pct=2, transport=1000, fees=200, maund_kg=MAUND_KG,
    )
    net_quoted_per_kg = net_amount(price=100, price_unit="kg", **common)
    net_quoted_per_maund = net_amount(price=4000, price_unit="maund", **common)
    assert net_quoted_per_kg == pytest.approx(38_000)
    assert net_quoted_per_maund == pytest.approx(38_000)


# ---------------------------------------------------------------------------
# Step 4: input validation
#
# Bad input must raise ValueError with a message that names the input and says
# what is allowed, so the app can show it to the user as it is.
#
# Message wording the tests expect:
#   "<name> must be greater than 0, got <value>"
#   "<name> must be 0 or more, got <value>"
#   "<name> must be 0 or more and less than 100, got <value>"
# Zero is rejected for quantity, price and maund size (a lot of nothing, a free
# lot and a weightless maund make no sense; zero quantity also divides by zero
# in per_kg).
# ---------------------------------------------------------------------------

GREATER_THAN_0 = "must be greater than 0"
ZERO_OR_MORE = "must be 0 or more"
BELOW_100 = "must be 0 or more and less than 100"


def whole_message(name, rule, value):
    # re.escape: the message contains characters (like "-") that regex could misread.
    # ^...$: the whole message must match, not just a part of it.
    return "^" + re.escape(f"{name} {rule}, got {value}") + "$"


# A valid offer; each test below changes exactly one input.
VALID_OFFER = dict(
    quantity=10, quantity_unit="maund", price=4000, price_unit="maund",
    deduction_pct=2, transport=1000, fees=200, maund_kg=MAUND_KG,
)


def test_valid_offer_baseline_still_works():
    # Guards the tests below: if this failed, they would pass for the wrong reason.
    assert net_amount(**VALID_OFFER) == pytest.approx(38_000)


@pytest.mark.parametrize(
    "name, bad_value, rule",
    [
        ("quantity", -5, GREATER_THAN_0),
        ("quantity", 0, GREATER_THAN_0),
        ("price", -4000, GREATER_THAN_0),
        ("price", 0, GREATER_THAN_0),
        ("deduction_pct", -1, BELOW_100),
        ("deduction_pct", 100, BELOW_100),
        ("deduction_pct", 150, BELOW_100),
        ("transport", -1, ZERO_OR_MORE),
        ("fees", -1, ZERO_OR_MORE),
        ("maund_kg", 0, GREATER_THAN_0),
        ("maund_kg", -40, GREATER_THAN_0),
    ],
)
def test_net_amount_rejects_bad_input(name, bad_value, rule):
    offer = {**VALID_OFFER, name: bad_value}
    with pytest.raises(ValueError, match=whole_message(name, rule, bad_value)):
        net_amount(**offer)


def test_net_amount_accepts_boundary_values():
    # 99.99% deduction, zero transport and fees are all allowed.
    offer = {**VALID_OFFER, "deduction_pct": 99.99, "transport": 0, "fees": 0}
    assert net_amount(**offer) == pytest.approx(40_000 * 0.0001)


@pytest.mark.parametrize(
    "name, bad_value, rule",
    [
        ("delay_days", -1, ZERO_OR_MORE),
        ("waiting_cost_pct_per_month", -2, ZERO_OR_MORE),
    ],
)
def test_present_value_rejects_bad_input(name, bad_value, rule):
    inputs = dict(delay_days=30, waiting_cost_pct_per_month=2)
    inputs[name] = bad_value
    with pytest.raises(ValueError, match=whole_message(name, rule, bad_value)):
        present_value(38_270, **inputs)


@pytest.mark.parametrize("function", [per_kg, per_maund])
@pytest.mark.parametrize(
    "name, bad_value", [("quantity", 0), ("quantity", -10), ("maund_kg", 0), ("maund_kg", -40)]
)
def test_per_unit_functions_reject_bad_input(function, name, bad_value):
    inputs = dict(quantity=10, quantity_unit="maund", maund_kg=MAUND_KG)
    inputs[name] = bad_value
    with pytest.raises(ValueError, match=whole_message(name, GREATER_THAN_0, bad_value)):
        function(38_000, **inputs)


def test_net_amount_rejects_nan():
    # NaN compares false with everything, so a check like "value <= 0" would let it
    # through and the result would silently be NaN.
    nan = math.nan
    for name, rule in [
        ("quantity", GREATER_THAN_0), ("price", GREATER_THAN_0),
        ("maund_kg", GREATER_THAN_0), ("deduction_pct", BELOW_100),
        ("transport", ZERO_OR_MORE), ("fees", ZERO_OR_MORE),
    ]:
        with pytest.raises(ValueError, match=whole_message(name, rule, nan)):
            net_amount(**{**VALID_OFFER, name: nan})
    with pytest.raises(ValueError, match=whole_message("delay_days", ZERO_OR_MORE, nan)):
        present_value(38_000, delay_days=nan, waiting_cost_pct_per_month=2)
    with pytest.raises(
        ValueError, match=whole_message("waiting_cost_pct_per_month", ZERO_OR_MORE, nan)
    ):
        present_value(38_000, delay_days=30, waiting_cost_pct_per_month=nan)


def test_negative_net_amount_is_accepted():
    # Fees can exceed the sale value, so a net below zero is a real result (a loss),
    # not bad input. Only the inputs are validated, not the amount.
    # Hand calculation, net -1,000, 10 maund of 40 kg, 30 days at 2% per month:
    #   PV        = -1,000 / 1.02 = -980.39
    #   per kg    = -1,000 / 400  = -2.5
    #   per maund = -1,000 / 10   = -100
    kwargs = dict(quantity=10, quantity_unit="maund", maund_kg=MAUND_KG)
    pv = present_value(-1_000, delay_days=30, waiting_cost_pct_per_month=2)
    assert pv == pytest.approx(-980.39, abs=0.005)
    assert per_kg(-1_000, **kwargs) == pytest.approx(-2.5)
    assert per_maund(-1_000, **kwargs) == pytest.approx(-100)


# ---------------------------------------------------------------------------
# Step 5: break-even delay and break-even waiting cost
#
# Offer B is the offer being tested against offer A. A tie means PV_A == PV_B,
# where PV = net / (1 + r * t / 30).
#
# Break-even delay of B (given r and A's own delay t_A):
#   PV_A = Net_A / (1 + r * t_A / 30)
#   t_B* = (30 / r) * (Net_B / PV_A - 1)
# Break-even waiting cost (given both delays), as a fraction per month:
#   r* = 30 * (Net_B - Net_A) / (Net_A * t_B - Net_B * t_A)
#   (from Net_A * (1 + r*t_B/30) = Net_B * (1 + r*t_A/30), solved for r)
# Both functions work with the waiting cost as a PERCENTAGE per month, like the
# rest of the module: r = 2 means 2%, and r* is returned as a percentage.
#
# "No break-even exists" is returned as None. Bad inputs still raise ValueError.
#
# Hand calculation, Test 1 (Net_A 38,000 at 0 days, Net_B 38,270, r = 2% = 0.02):
#   PV_A = 38,000 / (1 + 0.02 * 0 / 30) = 38,000
#   t_B* = (30 / 0.02) * (38,270 / 38,000 - 1) = 1,500 * 0.0071053 = 10.658 days
#   With B's delay of 30 days:
#   r*   = 30 * (38,270 - 38,000) / (38,000 * 30 - 38,270 * 0)
#        = 8,100 / 1,140,000 = 0.0071053 per month = 0.7105% per month
# ---------------------------------------------------------------------------

NET_A, NET_B = 38_000, 38_270


def test_break_even_delay_test_1():
    t = break_even_delay_days(
        NET_A, NET_B, delay_a_days=0, waiting_cost_pct_per_month=2
    )
    assert t == pytest.approx(10.66, abs=0.005)


def test_break_even_waiting_cost_test_1():
    r = break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=0, delay_b_days=30)
    assert r == pytest.approx(0.7105, abs=0.0001)


def test_break_even_delay_makes_the_two_present_values_tie():
    t = break_even_delay_days(
        NET_A, NET_B, delay_a_days=0, waiting_cost_pct_per_month=2
    )
    pv_a = present_value(NET_A, delay_days=0, waiting_cost_pct_per_month=2)
    pv_b = present_value(NET_B, delay_days=t, waiting_cost_pct_per_month=2)
    assert pv_b == pytest.approx(pv_a, abs=0.005)  # within half a paisa


def test_break_even_waiting_cost_makes_the_two_present_values_tie():
    r = break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=0, delay_b_days=30)
    pv_a = present_value(NET_A, delay_days=0, waiting_cost_pct_per_month=r)
    pv_b = present_value(NET_B, delay_days=30, waiting_cost_pct_per_month=r)
    assert pv_b == pytest.approx(pv_a, abs=0.005)


def test_tie_round_trip_when_a_is_also_paid_late():
    # A paid after 10 days, B after 40 days: both break-evens must still tie.
    r = break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=10, delay_b_days=40)
    pv_a = present_value(NET_A, delay_days=10, waiting_cost_pct_per_month=r)
    pv_b = present_value(NET_B, delay_days=40, waiting_cost_pct_per_month=r)
    assert pv_b == pytest.approx(pv_a, abs=0.005)

    t = break_even_delay_days(
        NET_A, NET_B, delay_a_days=10, waiting_cost_pct_per_month=2
    )
    pv_a = present_value(NET_A, delay_days=10, waiting_cost_pct_per_month=2)
    pv_b = present_value(NET_B, delay_days=t, waiting_cost_pct_per_month=2)
    assert pv_b == pytest.approx(pv_a, abs=0.005)


def test_break_even_delay_when_b_has_lower_net_but_a_is_paid_late():
    # A: 38,000 paid after 30 days, B: 37,500. r = 2%.
    #   PV_A = 38,000 / 1.02 = 37,254.90
    #   t_B* = 1,500 * (37,500 / 37,254.90 - 1) = 1,500 * 0.0065789 = 9.868 days
    # B has less money but wins if it is paid within about 9.87 days.
    t = break_even_delay_days(
        38_000, 37_500, delay_a_days=30, waiting_cost_pct_per_month=2
    )
    assert t == pytest.approx(9.87, abs=0.01)


# --- B is currently the better offer ---------------------------------------
# Same offers as Test 1 but B is paid after only 5 days:
#   PV_B = 38,270 / (1 + 0.02 * 5 / 30) = 38,270 / 1.003333 = 38,143.0 > 38,000.
# The break-even delay does not depend on B's current delay: still 10.66 days, which
# is later than B's 5 days (B wins until its payment is later than that).
# r* = 30 * 270 / (38,000 * 5 - 0) = 8,100 / 190,000 = 0.042632 = 4.2632% per month,
# above the 2% in use (B stays ahead until waiting costs more than that).


def test_break_even_values_when_b_is_currently_better():
    pv_a = present_value(NET_A, delay_days=0, waiting_cost_pct_per_month=2)
    pv_b = present_value(NET_B, delay_days=5, waiting_cost_pct_per_month=2)
    assert pv_b > pv_a  # B really is the better offer here

    t = break_even_delay_days(
        NET_A, NET_B, delay_a_days=0, waiting_cost_pct_per_month=2
    )
    assert t == pytest.approx(10.66, abs=0.005)
    assert t > 5

    r = break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=0, delay_b_days=5)
    assert r == pytest.approx(4.2632, abs=0.0001)
    assert r > 2


# --- No break-even exists: None, never a crash ------------------------------


def test_break_even_delay_is_none_when_waiting_cost_is_zero():
    # With r = 0 the PVs equal the nets, so no delay changes anything.
    assert break_even_delay_days(
        NET_A, NET_B, delay_a_days=0, waiting_cost_pct_per_month=0
    ) is None


def test_break_even_delay_is_none_when_it_would_be_negative():
    # B's net (37,000) is below A's PV (38,000 / 1.02 = 37,254.90) even if B were
    # paid today, so t_B* = 1,500 * (37,000 / 37,254.90 - 1) is negative.
    assert break_even_delay_days(
        38_000, 37_000, delay_a_days=30, waiting_cost_pct_per_month=2
    ) is None
    # Same idea with A paid today: B's lower net can never catch up.
    assert break_even_delay_days(
        38_000, 37_000, delay_a_days=0, waiting_cost_pct_per_month=2
    ) is None


@pytest.mark.parametrize("delay", [0, 30])
def test_break_even_waiting_cost_is_none_when_delays_are_equal(delay):
    # Both PVs are divided by the same factor, so the offer with the higher net
    # always wins and no waiting cost can flip the result.
    assert break_even_waiting_cost_pct(
        NET_A, NET_B, delay_a_days=delay, delay_b_days=delay
    ) is None


def test_break_even_waiting_cost_is_none_for_identical_offers():
    # Same net, same delay: they tie at every waiting cost, so there is no single
    # break-even value to report (0 / 0).
    assert break_even_waiting_cost_pct(
        NET_A, NET_A, delay_a_days=10, delay_b_days=10
    ) is None


def test_break_even_waiting_cost_is_none_when_denominator_is_zero():
    # Net_A * t_B - Net_B * t_A = 1,000 * 20 - 2,000 * 10 = 0, numerator is not 0.
    # PV_A = 1,000 / (1 + 10k), PV_B = 2,000 / (1 + 20k) (k = r / 30): they never
    # tie, because 1,000 + 20,000k = 2,000 + 20,000k has no solution.
    assert break_even_waiting_cost_pct(
        1_000, 2_000, delay_a_days=10, delay_b_days=20
    ) is None


def test_break_even_waiting_cost_is_none_when_it_would_be_negative():
    # B worse on both counts (lower net, later payment): B never catches up.
    #   r* = 30 * (37,000 - 38,000) / (38,000 * 30 - 37,000 * 0) = -30,000 / 1,140,000
    assert break_even_waiting_cost_pct(
        38_000, 37_000, delay_a_days=0, delay_b_days=30
    ) is None
    # B better on both counts (higher net, earlier payment): B always wins.
    #   r* = 30 * 270 / (38,000 * 0 - 38,270 * 30) = 8,100 / -1,148,100 (negative)
    assert break_even_waiting_cost_pct(
        38_000, 38_270, delay_a_days=30, delay_b_days=0
    ) is None


def test_break_even_waiting_cost_is_zero_when_nets_are_equal():
    # Equal nets, B paid later: they tie only if waiting is free (r = 0), and B
    # loses at any positive waiting cost. 0 is a valid break-even, not "none".
    r = break_even_waiting_cost_pct(NET_A, NET_A, delay_a_days=0, delay_b_days=30)
    assert r == pytest.approx(0)


def test_break_even_waiting_cost_zero_has_no_negative_sign():
    # Equal nets, B paid EARLIER than A: the numerator is 0 and the denominator
    # (38,000 * 0 - 38,000 * 30) is negative, so 0 / negative would give -0.0.
    # The result must be a plain 0.0 (positive sign), or the app could show "-0.0".
    r = break_even_waiting_cost_pct(NET_A, NET_A, delay_a_days=30, delay_b_days=0)
    assert r == 0
    assert math.copysign(1, r) == 1


def test_break_even_is_none_when_a_net_is_not_positive():
    # A loss (net 0 or below) has no meaningful "worth the same" comparison.
    # Also avoids dividing by PV_A = 0.
    assert break_even_delay_days(
        0, NET_B, delay_a_days=0, waiting_cost_pct_per_month=2
    ) is None
    assert break_even_delay_days(
        NET_A, -100, delay_a_days=0, waiting_cost_pct_per_month=2
    ) is None
    assert break_even_waiting_cost_pct(
        0, NET_B, delay_a_days=0, delay_b_days=30
    ) is None
    assert break_even_waiting_cost_pct(
        NET_A, -100, delay_a_days=0, delay_b_days=30
    ) is None


def test_break_even_functions_reject_bad_inputs():
    with pytest.raises(ValueError, match=whole_message("delay_a_days", ZERO_OR_MORE, -1)):
        break_even_delay_days(NET_A, NET_B, delay_a_days=-1, waiting_cost_pct_per_month=2)
    with pytest.raises(
        ValueError, match=whole_message("waiting_cost_pct_per_month", ZERO_OR_MORE, -2)
    ):
        break_even_delay_days(NET_A, NET_B, delay_a_days=0, waiting_cost_pct_per_month=-2)
    with pytest.raises(ValueError, match=whole_message("delay_a_days", ZERO_OR_MORE, -1)):
        break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=-1, delay_b_days=30)
    with pytest.raises(ValueError, match=whole_message("delay_b_days", ZERO_OR_MORE, -1)):
        break_even_waiting_cost_pct(NET_A, NET_B, delay_a_days=0, delay_b_days=-1)

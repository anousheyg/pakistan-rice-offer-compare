"""Tests for rice_compare.calculator.

Every expected number below was worked out by hand (see the comments), not copied
from the code's output.
"""

import math
import re

import pytest

from rice_compare.calculator import net_amount, present_value, per_kg, per_maund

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

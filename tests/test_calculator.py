"""Tests for rice_compare.calculator.

Every expected number below was worked out by hand (see the comments), not copied
from the code's output.
"""

import pytest

from rice_compare.calculator import net_amount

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

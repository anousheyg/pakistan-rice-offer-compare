"""Offer-comparison calculations. Crop-neutral: all inputs come from the user.

Assumptions (also shown in the app):
- Percentage deductions (e.g. moisture) are a share of the gross amount.
- Transport and flat fees are lot totals, subtracted after the percentage deduction.
- The maund size is always passed in; it is never hard-coded here.
"""

UNITS = ("kg", "maund")


def _check_unit(unit):
    # Fail loudly: a typo like "maunds" would otherwise be silently treated as kg.
    if unit not in UNITS:
        raise ValueError(f"unit must be one of {UNITS}, got {unit!r}")


def _quantity_in_kg(quantity, quantity_unit, maund_kg):
    """Convert a quantity in kg or maund to kg. The one place this conversion lives."""
    _check_unit(quantity_unit)
    return quantity * maund_kg if quantity_unit == "maund" else quantity


def net_amount(
    quantity,
    *,
    quantity_unit,
    price,
    price_unit,
    deduction_pct,
    transport,
    fees,
    maund_kg,
):
    """Money the farmer takes home from one offer, before any waiting cost.

    Keyword-only after `quantity`, so a call can't silently swap price and fees.
    The quantity unit and the price unit are separate: an offer can quote the
    price per maund while the quantity is entered in kg, or the other way round.
    """
    _check_unit(price_unit)

    # Work in kg and price per kg so the unit mix cannot matter below.
    quantity_kg = _quantity_in_kg(quantity, quantity_unit, maund_kg)
    price_per_kg = price / maund_kg if price_unit == "maund" else price

    gross = quantity_kg * price_per_kg
    after_deduction = gross * (1 - deduction_pct / 100)
    return after_deduction - transport - fees


def present_value(net, *, delay_days, waiting_cost_pct_per_month):
    """What a payment received `delay_days` from now is worth today.

    PV = net / (1 + r * t / 30)

    Assumptions (also shown in the app):
    - The waiting cost is simple, not compounding: it grows in a straight line
      with the delay.
    - A month is 30 days.
    - The caller passes a percentage (2 means 2% per month); the conversion to
      a fraction happens here, so no caller can forget it.
    """
    r = waiting_cost_pct_per_month / 100  # percent per month -> fraction per month
    return net / (1 + r * delay_days / 30)


def per_kg(amount, *, quantity, quantity_unit, maund_kg):
    """An amount of money (a net or a present value) per kg of the lot."""
    return amount / _quantity_in_kg(quantity, quantity_unit, maund_kg)


def per_maund(amount, *, quantity, quantity_unit, maund_kg):
    """The same amount per maund. Depends on the maund size the user chose."""
    return per_kg(
        amount, quantity=quantity, quantity_unit=quantity_unit, maund_kg=maund_kg
    ) * maund_kg

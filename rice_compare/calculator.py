"""Offer-comparison calculations. Crop-neutral: all inputs come from the user.

Assumptions (also shown in the app):
- Percentage deductions (e.g. moisture) are a share of the gross amount.
- Transport and flat fees are lot totals, subtracted after the percentage deduction.
- The maund size is always passed in; it is never hard-coded here.

Known limitation: the user-entered inputs are validated (NaN is rejected too), but
an `amount` or `net` passed directly to present_value, per_kg or per_maund is not
checked, so NaN or infinity there is passed through. This is safe because the app only
passes values computed by net_amount from validated inputs. A negative net is allowed
on purpose: fees can exceed the sale value, which is a loss, not bad input.
"""

UNITS = ("kg", "maund")


def _check_unit(unit):
    # Fail loudly: a typo like "maunds" would otherwise be silently treated as kg.
    if unit not in UNITS:
        raise ValueError(f"unit must be one of {UNITS}, got {unit!r}")


# The checks below are written as "if not <good condition>" on purpose: NaN
# fails every comparison, so "not value > 0" rejects NaN, while "value <= 0"
# would let it through.


def _check_positive(name, value):
    if not value > 0:
        raise ValueError(f"{name} must be greater than 0, got {value}")


def _check_not_negative(name, value):
    if not value >= 0:
        raise ValueError(f"{name} must be 0 or more, got {value}")


def _check_percent_below_100(name, value):
    # 100% or more would leave nothing (or a negative amount) before transport and fees.
    if not 0 <= value < 100:
        raise ValueError(f"{name} must be 0 or more and less than 100, got {value}")


def _quantity_in_kg(quantity, quantity_unit, maund_kg):
    """Convert a quantity in kg or maund to kg. The one place this conversion lives."""
    _check_unit(quantity_unit)
    _check_positive("quantity", quantity)
    _check_positive("maund_kg", maund_kg)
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
    _check_positive("price", price)
    _check_percent_below_100("deduction_pct", deduction_pct)
    _check_not_negative("transport", transport)
    _check_not_negative("fees", fees)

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
    _check_not_negative("delay_days", delay_days)
    _check_not_negative("waiting_cost_pct_per_month", waiting_cost_pct_per_month)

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


# ---------------------------------------------------------------------------
# Break-even values. "Offer B ties offer A" means PV_A == PV_B, where
# PV = net / (1 + r * t / 30) (see present_value).
#
# Both functions return None when no such value exists. That is a normal answer
# ("no delay / no waiting cost would change the result"), not an error. Bad input
# (a negative delay or waiting cost) still raises ValueError.
# ---------------------------------------------------------------------------


def break_even_delay_days(net_a, net_b, *, delay_a_days, waiting_cost_pct_per_month):
    """The payment delay (days) at which offer B is worth exactly the same as offer A.

    Formula, with r as a fraction per month and PV_A computed from A's own delay:
        t_B* = (30 / r) * (Net_B / PV_A - 1)
    It comes from solving Net_B / (1 + r * t_B / 30) = PV_A for t_B.

    Returns None ("no such value exists", not an error) when:
    - the waiting cost is 0 (the PVs equal the nets, so no delay changes anything);
    - either net is 0 or below (a loss has no meaningful tie, and PV_A = 0 would
      divide by zero);
    - the result is negative (B is worth less than A even if B were paid today).
    """
    _check_not_negative("delay_a_days", delay_a_days)
    _check_not_negative("waiting_cost_pct_per_month", waiting_cost_pct_per_month)
    if not net_a > 0 or not net_b > 0 or waiting_cost_pct_per_month == 0:
        return None

    pv_a = present_value(
        net_a,
        delay_days=delay_a_days,
        waiting_cost_pct_per_month=waiting_cost_pct_per_month,
    )
    r = waiting_cost_pct_per_month / 100  # percent per month -> fraction per month
    delay_b = (30 / r) * (net_b / pv_a - 1)
    return delay_b if delay_b >= 0 else None


def break_even_waiting_cost_pct(net_a, net_b, *, delay_a_days, delay_b_days):
    """The waiting cost (percent per month) at which offers A and B are worth the same.

    Formula, with r as a fraction per month:
        r* = 30 * (Net_B - Net_A) / (Net_A * t_B - Net_B * t_A)
    It comes from solving Net_A / (1 + r * t_A / 30) = Net_B / (1 + r * t_B / 30)
    for r. The result is converted to a percentage before it is returned.

    Returns None ("no such value exists", not an error) when:
    - either net is 0 or below;
    - the denominator is 0 (equal delays at 0 days, or Net_A / Net_B equal to
      t_A / t_B), so the two PVs never meet, or the offers are identical and tie
      at every waiting cost (0 / 0);
    - the result is negative (e.g. equal delays with different nets: the higher
      net always wins, so no waiting cost can flip the result).
    A result of exactly 0 is returned as 0: with equal nets the offers tie only if
    waiting is free.
    """
    _check_not_negative("delay_a_days", delay_a_days)
    _check_not_negative("delay_b_days", delay_b_days)
    if not net_a > 0 or not net_b > 0:
        return None

    denominator = net_a * delay_b_days - net_b * delay_a_days
    if denominator == 0:
        return None

    r = 30 * (net_b - net_a) / denominator
    if r < 0:
        return None
    # "+ 0.0" is there to avoid a negative zero. With equal nets the numerator is 0,
    # and if B is paid earlier than A the denominator is negative, so 0 / negative
    # gives -0.0 in Python. It equals 0 but would print as "-0.0" in the app.
    # Adding 0.0 turns -0.0 into 0.0 and leaves every other value unchanged.
    return r * 100 + 0.0

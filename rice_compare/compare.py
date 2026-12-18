"""Compare two offers side by side. Combines the functions in calculator.py.

No formula lives here except the tie check. Everything else is a call to
calculator.py, so each formula exists in exactly one place.

Assumptions (also shown in the app):
- "Better" means the higher present value. It ignores the risk that a payment
  arrives late or never.
- Two offers whose present values are within TIE_TOLERANCE_PKR of each other are
  reported as a tie, because a difference that small is below what the inputs
  (prices, fees, delays) can be trusted to.
"""

from dataclasses import dataclass

from rice_compare.calculator import (
    break_even_delay_days,
    break_even_waiting_cost_pct,
    net_amount,
    per_kg,
    per_maund,
    present_value,
)

TIE_TOLERANCE_PKR = 1


@dataclass(frozen=True)
class Offer:
    """One buyer's offer. Frozen, so it cannot be changed after it is created."""

    price: float
    price_unit: str  # "kg" or "maund"
    deduction_pct: float
    transport: float  # lot total, PKR
    fees: float  # lot total, PKR
    delay_days: float


def _figures(offer, *, quantity, quantity_unit, maund_kg, waiting_cost_pct_per_month):
    """Net, present value and their per-kg and per-maund values for one offer."""
    net = net_amount(
        quantity,
        quantity_unit=quantity_unit,
        price=offer.price,
        price_unit=offer.price_unit,
        deduction_pct=offer.deduction_pct,
        transport=offer.transport,
        fees=offer.fees,
        maund_kg=maund_kg,
    )
    pv = present_value(
        net,
        delay_days=offer.delay_days,
        waiting_cost_pct_per_month=waiting_cost_pct_per_month,
    )
    # The same unit arguments are needed for all four per-unit figures.
    units = dict(quantity=quantity, quantity_unit=quantity_unit, maund_kg=maund_kg)
    return {
        "net": net,
        "per_kg": per_kg(net, **units),
        "per_maund": per_maund(net, **units),
        "present_value": pv,
        "pv_per_kg": per_kg(pv, **units),
        "pv_per_maund": per_maund(pv, **units),
    }


def compare_offers(
    *,
    quantity,
    quantity_unit,
    maund_kg,
    waiting_cost_pct_per_month,
    offer_a,
    offer_b,
):
    """Compare two offers for the same lot.

    Returns a dict with:
    - "a" and "b": net, per_kg, per_maund, present_value, pv_per_kg, pv_per_maund
      (per_kg and per_maund are of the net; pv_per_kg and pv_per_maund of the PV);
    - "better": "A", "B" or "tie" (highest present value, see the module note);
    - "pv_difference": how far apart the two present values are, in PKR, never
      negative (it says how big the gap is; "better" says who is ahead);
    - "break_even_delay_days": the delay at which B ties A, or None;
    - "break_even_waiting_cost_pct": the waiting cost at which they tie, or None.

    Invalid input raises ValueError (from calculator.py).
    """
    shared = dict(
        quantity=quantity,
        quantity_unit=quantity_unit,
        maund_kg=maund_kg,
        waiting_cost_pct_per_month=waiting_cost_pct_per_month,
    )
    a = _figures(offer_a, **shared)
    b = _figures(offer_b, **shared)

    # The only new logic in this file: pick the winner by present value.
    difference = a["present_value"] - b["present_value"]
    if abs(difference) <= TIE_TOLERANCE_PKR:
        better = "tie"
    elif difference > 0:
        better = "A"
    else:
        better = "B"

    return {
        "a": a,
        "b": b,
        "better": better,
        "pv_difference": abs(difference),
        "break_even_delay_days": break_even_delay_days(
            a["net"],
            b["net"],
            delay_a_days=offer_a.delay_days,
            waiting_cost_pct_per_month=waiting_cost_pct_per_month,
        ),
        "break_even_waiting_cost_pct": break_even_waiting_cost_pct(
            a["net"],
            b["net"],
            delay_a_days=offer_a.delay_days,
            delay_b_days=offer_b.delay_days,
        ),
    }

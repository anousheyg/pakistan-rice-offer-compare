"""Turn a compare_offers result into the sentences the app shows.

Pure functions that return strings. No formula lives here: every number comes from
the result of compare_offers. The only work is picking the right wording and
rounding for display (whole PKR, 1 decimal for days, 2 for percentages).

Which sentence is shown when a break-even value is None depends on a few simple
checks (waiting cost 0, a net of zero or below). They mirror the reasons
calculator.py gives for returning None.
"""

from rice_compare.compare import TIE_TOLERANCE_PKR


def _g(number):
    """Show an entered number without a useless '.0' (30.0 -> 30, 0.5 -> 0.5)."""
    return f"{number:g}"


def _has_loss(result):
    """True if either offer's net is zero or below (fees as large as the sale)."""
    return result["a"]["net"] <= 0 or result["b"]["net"] <= 0


def verdict_sentence(result):
    """One sentence: which offer is better and by how much (whole PKR)."""
    better = result["better"]
    if better == "tie":
        return (
            "The two offers are about equal: their present values are within "
            f"PKR {TIE_TOLERANCE_PKR} of each other."
        )
    other = "B" if better == "A" else "A"
    gap = f"{result['pv_difference']:,.0f}"
    return (
        f"Offer {better} is better: in today's money it is worth about PKR {gap} "
        f"more than Offer {other}."
    )


def break_even_delay_sentence(
    result, *, offer_a, offer_b, waiting_cost_pct_per_month
):
    """Explain the delay at which B ties A, or why there is none."""
    delay = result["break_even_delay_days"]
    if delay is not None:
        return (
            f"Offer B is worth exactly the same as Offer A if B is paid {delay:.1f} "
            f"days from now (you entered {_g(offer_b.delay_days)}), with A paid in "
            f"{_g(offer_a.delay_days)} days. "
            "If B pays sooner than that, B is better. If later, A is better."
        )
    if waiting_cost_pct_per_month == 0:
        return (
            "No break-even delay: you set the waiting cost to 0%, so a late payment "
            "costs you nothing and no delay can change which offer is better."
        )
    if _has_loss(result):
        return (
            "No break-even delay: at least one offer has a net amount of zero or "
            "less (its deductions and fees are as large as the sale), so there is "
            "no meaningful tie."
        )
    return (
        "No break-even delay: Offer B is worth less than Offer A even if B were "
        "paid today, so paying B sooner cannot make them equal."
    )


def break_even_waiting_cost_sentence(result, *, waiting_cost_pct_per_month):
    """Explain the waiting cost at which the offers tie, or why there is none."""
    cost = result["break_even_waiting_cost_pct"]
    if cost is None:
        if _has_loss(result):
            return (
                "No break-even waiting cost: at least one offer has a net amount of "
                "zero or less (its deductions and fees are as large as the sale), "
                "so there is no meaningful tie."
            )
        return (
            "No break-even waiting cost: one offer is better at every waiting cost "
            "(for example, it pays more and is also paid sooner, or both are paid "
            "at the same time), or the two offers are the same."
        )
    if cost == 0:
        return (
            "The two offers have the same net amount, so they are worth the same "
            "only if waiting costs nothing (0% per month). At any higher waiting "
            "cost, the offer that is paid sooner is better."
        )
    return (
        f"The two offers are worth the same at a waiting cost of {cost:.2f}% per "
        f"month (you entered {_g(waiting_cost_pct_per_month)}%). Below that, the "
        "offer with the higher net amount is better. Above it, the offer that is "
        "paid sooner is better."
    )

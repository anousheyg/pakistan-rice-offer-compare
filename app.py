"""Offer-comparison page. This file only collects inputs and shows results.

All calculations are in rice_compare/compare.py and all sentences are in
rice_compare/explain.py.
"""

import pandas as pd
import streamlit as st

from rice_compare.compare import Offer, compare_offers
from rice_compare.explain import (
    break_even_delay_sentence,
    break_even_waiting_cost_sentence,
    verdict_sentence,
)

UNITS = ["maund", "kg"]

st.title("Compare two offers for your crop")
st.caption(
    "All numbers come from you. Nothing here is taken from market data. "
    "The numbers shown at the start are an example: replace them with your own."
)

# Always visible, not inside an expander, so nobody can miss it.
st.warning(
    "**Read this first.** \"Best offer\" here means the highest present value. "
    "It ignores the risk that a buyer pays late or never pays. An offer that looks "
    "best on paper can be worse if you do not trust the buyer. "
    "A waiting cost does not cover that risk."
)

# --- Sidebar: settings that apply to both offers ---------------------------

st.sidebar.header("Settings")
maund_kg = st.sidebar.number_input(
    "Maund size (kg)",
    value=40.0,
    format="%.4f",
    help=(
        "Kilograms in one maund. 40 is common; the traditional maund is "
        "37.3242 kg. Per-maund figures change with this."
    ),
)
waiting_cost = st.sidebar.number_input(
    "Waiting cost (% per month)",
    value=2.0,
    help=(
        "What it costs you to wait one month for your money, as a % of the "
        "amount (for example, interest on a loan). Simple, not compounding. "
        "A month is 30 days."
    ),
)

# --- Main page: the lot being sold -----------------------------------------

quantity_col, unit_col = st.columns(2)
quantity = quantity_col.number_input(
    "Quantity", value=10.0, help="How much you are selling in total."
)
quantity_unit = unit_col.selectbox("Quantity unit", UNITS)


def offer_inputs(label, defaults):
    """Show the six inputs for one offer and return them as an Offer."""
    st.subheader(label)
    price = st.number_input(
        "Price",
        value=defaults["price"],
        key=f"{label} price",
        help="The price the buyer quotes.",
    )
    price_unit = st.selectbox(
        "Price unit",
        UNITS,
        key=f"{label} price unit",
        help="Can differ from the quantity unit.",
    )
    deduction_pct = st.number_input(
        "Deduction (%)",
        value=defaults["deduction_pct"],
        key=f"{label} deduction",
        help=(
            "Share of the gross amount the buyer takes off, "
            "such as for moisture or dirt."
        ),
    )
    transport = st.number_input(
        "Transport (PKR, whole lot)",
        value=defaults["transport"],
        key=f"{label} transport",
        help="Total for the whole lot, not per kg or maund.",
    )
    fees = st.number_input(
        "Other fees (PKR, whole lot)",
        value=defaults["fees"],
        key=f"{label} fees",
        help="Commission or other flat fees, for the whole lot.",
    )
    delay_days = st.number_input(
        "Payment delay (days)",
        value=defaults["delay_days"],
        key=f"{label} delay",
        help="Days from now until the money is in your hand.",
    )
    return Offer(
        price=price,
        price_unit=price_unit,
        deduction_pct=deduction_pct,
        transport=transport,
        fees=fees,
        delay_days=delay_days,
    )


column_a, column_b = st.columns(2)
with column_a:
    offer_a = offer_inputs(
        "Offer A",
        dict(price=4000.0, deduction_pct=2.0, transport=1000.0, fees=200.0, delay_days=0.0),
    )
with column_b:
    offer_b = offer_inputs(
        "Offer B",
        dict(price=4100.0, deduction_pct=3.0, transport=1500.0, fees=0.0, delay_days=30.0),
    )

# --- Results ----------------------------------------------------------------

st.header("Results")

try:
    result = compare_offers(
        quantity=quantity,
        quantity_unit=quantity_unit,
        maund_kg=maund_kg,
        waiting_cost_pct_per_month=waiting_cost,
        offer_a=offer_a,
        offer_b=offer_b,
    )
except ValueError as error:
    st.error(str(error))
else:
    a, b = result["a"], result["b"]
    # Rounding here is for display only. Amounts in whole PKR, per-kg with 2 decimals.
    rows = [
        ("Net amount (PKR)", "net", "{:,.0f}"),
        ("Net per kg (PKR)", "per_kg", "{:,.2f}"),
        ("Net per maund (PKR)", "per_maund", "{:,.0f}"),
        ("Present value (PKR)", "present_value", "{:,.0f}"),
        ("Present value per kg (PKR)", "pv_per_kg", "{:,.2f}"),
        ("Present value per maund (PKR)", "pv_per_maund", "{:,.0f}"),
    ]
    table = pd.DataFrame(
        {
            "Offer A": [fmt.format(a[key]) for _, key, fmt in rows],
            "Offer B": [fmt.format(b[key]) for _, key, fmt in rows],
        },
        index=[name for name, _, _ in rows],
    )
    st.table(table)

    st.success(verdict_sentence(result))
    st.write(
        break_even_delay_sentence(
            result,
            offer_a=offer_a,
            offer_b=offer_b,
            waiting_cost_pct_per_month=waiting_cost,
        )
    )
    st.write(
        break_even_waiting_cost_sentence(
            result, waiting_cost_pct_per_month=waiting_cost
        )
    )

with st.expander("Assumptions behind these numbers"):
    st.markdown(
        """
- **Better** means the higher present value: net amount ÷ (1 + waiting cost × days ÷ 30).
- The waiting cost is simple, not compounding, and a month is 30 days.
- The percentage deduction is a share of the gross amount. Transport and fees are
  totals for the whole lot, subtracted after the deduction.
- Both offers are for the same quantity of the same crop and quality.
- The maund size is the one set in the sidebar, and per-maund figures depend on it.
- Delays are counted from today.
- Offers whose present values are within PKR 1 of each other are called a tie.
- Each break-even value changes one thing and holds everything else fixed.
- The risk of late or missed payment is ignored.
- Amounts are rounded for display only.
"""
    )

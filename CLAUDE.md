# CLAUDE.md

Guidance for AI-assisted work on this repo. The owner must be able to understand and
explain every file, so keep things simple.

## Scope

A portfolio project for a fellowship on technology for smallholder farmers in Pakistan.

1. **Offer-comparison calculator (core).** Crop-neutral. All offer inputs are entered by
   the user; none come from a dataset.
2. **Price-context explorer (secondary).** WFP retail city prices for rice, with gaps
   shown as gaps.

Out of scope: forecasting, external CPI, saving or exporting offers, accounts, other
commodities (except wheat flour for the rice/wheat ratio), Urdu UI, deployment.

## Conventions

- Python 3.11+, pandas, pytest, Streamlit. Charts with Altair (ships with Streamlit).
- Prefer simple, readable code over clever code. Short functions, clear names, comments
  that explain why.
- **Calculation logic lives in plain functions in `rice_compare/`, never in `app.py`.**
  `app.py` only collects inputs and displays results.
- Maund-to-kg is a setting (default 40, help text mentions 37.3242). Never hard-code it
  inside a calculation.
- State assumptions where formulas are written, and in the UI where the user sees them.

## Tests

- **Every calculation needs a test**, including hand-calculable numbers. Write the test
  before or with the function.
- Tests must not depend on the real WFP file. Use `tests/fixtures/mini_wfp.csv`.
- Run `pytest` before every commit.

## Data and honesty rules

- Record the source and units of every dataset in `DATA.md`.
- Explorer charts must always say: retail city prices, milled rice (not paddy),
  nominal PKR/kg, not farm-gate. Never put an offer next to a market price.
- Do not call YoY change or the rice/wheat ratio "real" prices.
- "Best offer" means highest present value and ignores non-payment risk. Say so.

## No secrets or personal data

- Never commit credentials, API keys, `.env` files, or personal information.
- `data/raw/` stays gitignored. Do not commit the WFP CSV.

## Workflow

- Small commits, one branch and PR per feature.
- Do not commit or push until the owner has reviewed.
- Log AI assistance in `docs/ai-log.md`.

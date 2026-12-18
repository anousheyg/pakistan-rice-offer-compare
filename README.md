# pakistan-rice-offer-compare

A prototype for comparing buyer offers, designed with smallholder farmers in Pakistan in
mind. It has not yet been tested with farmers.

**Live demo:** https://pakistan-rice-offer-compare.streamlit.app/

1. **Offer-comparison calculator (core).** Enter your quantity, two buyer offers (price,
   transport, percentage deductions, flat fees, payment delay), and what it costs you to
   wait for payment. The app shows what you would take home from each offer (total, per
   kg and per maund), what each offer is worth in today's money given the wait, which
   offer is better, and what change would flip the result. All offer details come from
   you. It works for any crop.
2. **Price-context explorer (planned, not built yet).** Charts of retail rice prices from
   public WFP data, for background only.

A maund is a traditional unit of weight. The app uses 40 kg by default, and you can
change it.

> **Status:** The offer calculator and its app are built and tested. The price explorer is planned and not built yet.

Built by Anoushey Gajial with Claude Code; see [docs/ai-log.md](docs/ai-log.md) for how AI
was used and what was checked by hand.

## Run it

Python 3.11 or newer.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `pytest`.

![The top of the app](docs/screenshot-intro.png)

![The offer inputs](docs/screenshot-inputs.png)

![The results](docs/screenshot-results.png)

*Screenshots use the built-in example numbers.*

## How it works

1. **Net take-home:** quantity × price, minus the percentage deduction (a share of the
   gross amount), minus transport and fees (totals for the whole lot).
2. **Discounting for the wait:** present value = net ÷ (1 + waiting cost × days ÷ 30),
   with a simple (not compounding) waiting cost and a 30-day month. The offer with the
   higher present value is "better"; present values within PKR 1 are a tie.
3. **Break-evens:** the payment delay at which Offer B would be worth the same as Offer A,
   and the waiting cost at which the two offers are worth the same.

The app lists these assumptions in its "Assumptions behind these numbers" expander.

## Important limitations

- **"Best offer" means highest present value only.** It ignores the risk that a buyer
  pays late, pays less than promised, or does not pay at all. A higher offer from an
  unreliable buyer may be worse in practice.
- **The waiting cost is a user estimate** (percent per month). Results depend on it, which
  is why the app also shows the break-even values.
- **Break-even values are not calculated when an offer's net is zero or negative.** A
  loss has no meaningful "worth the same" point, so the break-even delay and waiting cost
  are reported as not available. They are also not available in other cases where no such
  value exists, for example when the waiting cost is 0.
- **Planned explorer: prices will be retail city prices, not farm-gate prices, and they are for milled
  rice, not paddy.** Never compare an offer directly with them.
- **Planned explorer: prices will be nominal** (not adjusted for inflation).
- **The deduction types and the way the waiting cost is framed are assumptions.**

## Getting the data (explorer only)

The app doesn't use this data yet. The download is only for the planned explorer. The
WFP file is not stored in this repo (it is gitignored).

1. Open <https://data.humdata.org/dataset/wfp-food-prices-for-pakistan>.
2. Download the Pakistan food prices CSV.
3. Save it as `data/raw/wfp_food_prices_pak.csv`.

The file has an HXL tag row directly under the header, which must be skipped when loading (`skiprows=[1]`). See
[DATA.md](DATA.md) for the source, units and known data issues.

Price data: WFP, via the Humanitarian Data Exchange, from the Pakistan Bureau of Statistics
(FPMA) via FAO GIEWS. Licensed CC BY-IGO. This project is not endorsed by WFP, FAO or HDX.


## Project layout

- `rice_compare/calculator.py`: the formulas
- `rice_compare/compare.py`: compares two offers
- `rice_compare/explain.py`: builds the sentences
- `app.py`: display only
- `tests/`: tests for the above

## What's next

- The price explorer
- An Urdu interface
- Testing with farmers

## Project docs

- [CLAUDE.md](CLAUDE.md): scope and conventions for AI-assisted work on this repo
- [DATA.md](DATA.md): data source, units, quality findings
- [docs/ai-log.md](docs/ai-log.md): log of AI assistance

## License

See [LICENSE](LICENSE).

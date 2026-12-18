# pakistan-rice-offer-compare

A prototype for comparing buyer offers, designed with smallholder farmers in Pakistan in
mind. It has not yet been tested with farmers.

1. **Offer-comparison calculator (core).** Enter your quantity, 2–3 buyer offers (price,
   transport, percentage deductions, flat fees, payment delay), and what it costs you to
   wait for payment. The app shows what you would take home from each offer (total, per
   kg and per maund), what each offer is worth in today's money given the wait, which
   offer is better, and what change would flip the result. All offer details come from
   you. It works for any crop.
2. **Price-context explorer (secondary).** Charts of retail rice prices in five Pakistani
   cities, for background only.

A maund is a traditional unit of weight. The app uses 40 kg by default, and you can
change it.

> **Status:** the calculator functions are done and tested, but there is no app yet.

Built by Anoushey Gajial with Claude Code; see [docs/ai-log.md](docs/ai-log.md) for how AI
was used and what was checked by hand.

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
- **Explorer prices are retail city prices, not farm-gate prices, and they are for milled
  rice, not paddy.** Never compare an offer directly with them.
- **Explorer prices are nominal** (not adjusted for inflation).

## Requirements

Python 3.11 or newer.

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Getting the data (explorer only)

The calculator needs no data. The explorer needs the WFP file, which is **not stored in
this repo** (it is gitignored).

1. Open <https://data.humdata.org/dataset/wfp-food-prices-for-pakistan>.
2. Download the Pakistan food prices CSV.
3. Save it as `data/raw/wfp_food_prices_pak.csv`.

The file has an HXL tag row directly under the header, which the code skips. See
[DATA.md](DATA.md) for the source, units and known data issues.

Price data: WFP, via the Humanitarian Data Exchange, from the Pakistan Bureau of Statistics
(FPMA) via FAO GIEWS. Licensed CC BY-IGO. This project is not endorsed by WFP, FAO or HDX.

## Tests

```
pytest
```

## Project docs

- [CLAUDE.md](CLAUDE.md): scope and conventions for AI-assisted work on this repo
- [DATA.md](DATA.md): data source, units, quality findings
- [docs/ai-log.md](docs/ai-log.md): log of AI assistance

## License

See [LICENSE](LICENSE).

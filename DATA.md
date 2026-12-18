# Data

Every dataset used in this project is recorded here with its source and units.

## WFP Pakistan food prices

| Item | Value |
|---|---|
| Publisher | World Food Programme (WFP), distributed via the Humanitarian Data Exchange (HDX) |
| Page | <https://data.humdata.org/dataset/wfp-food-prices-for-pakistan> |
| Local path | `data/raw/wfp_food_prices_pak.csv` (gitignored, not committed) |
| Downloaded on | 2026-12-17 |
| Licence | Creative Commons Attribution for Intergovernmental Organisations (CC-BY-IGO), as stated in the HDX Dataset metadata. Credit: WFP; underlying data from the Pakistan Bureau of Statistics (FPMA) via FAO GIEWS. Changes made in this project: filtering to rice and wheat flour, computing year-over-year change and ratios. |
| Used by | Price-context explorer only. The calculator uses no dataset. |
| Update frequency | Monthly, though HDX notes updates may come more or less often. Last modified on HDX: 22 November 2026. |

### How the file is read

- Row index 1 is an HXL tag row, so load with `skiprows=[1]`.
- Dates are all the 15th of the month (one observation per month).

### Columns and units for the rows we use

| Column | Meaning |
|---|---|
| `date` | Month of observation (day is always 15) |
| `market` | City: Karachi, Lahore, Multan, Peshawar, Quetta |
| `commodity` | `Rice (basmati, broken)`, `Rice (coarse)`, and `Wheat flour` (for the ratio view) |
| `unit` | `KG` |
| `currency` | `PKR` |
| `price` | Nominal retail price in PKR per kg |
| `pricetype` / `priceflag` | `Retail` / `actual` for every row |

### What the data is not

- **Retail city prices, not farm-gate prices.**
- **Milled rice, not paddy.** "Basmati, broken" is a lower grade of milled rice.
- **Nominal PKR**, not adjusted for inflation.

## Findings from data-quality checks

_To be filled in on the `feature/data-checks` branch._

# AI assistance log

A short record of where and how AI (Claude Code) was used, and what the human checked.
Add an entry for each working session.

## Log

### 2026-12-17 · `project-setup`

- **What the AI did:** read the repo and the WFP file (read-only checks); proposed the
  plan, formulas and test cases; drafted README, DATA.md, CLAUDE.md, requirements.txt,
  pytest.ini and the package skeleton.
- **What I reviewed or verified myself:**  
  - Read every file Claude Code created before committing.
  - Found that CLAUDE.md referred to a plan in PR descriptions that doesn't exist and had it removed
  - Noticed the version minimums in requirements.txt were guesses that were never tested and
    had them replaced with the versions the project was actually run against
  - Removed a redundant "Entry format" section from this log
  - Dropped "FAO" from the README, since only WFP data is used
  - Checked the HDX dataset page and API for the license: CC BY-IGO (As an extra check to verify the license on the dataset page, I queried the HDX API with the dataset
  ID; it reported CC BY-IGO. Recorded it and the attribution requirements in DATA.md.)
  - Filled in DATA.md with the source (Pakistan Bureau of Statistics via FAO GIEWS,
    distributed by WFP on HDX) and the download date
- **Decisions I made:** waiting cost as % per month; per-offer price unit; transport and
  fees as lot totals; maund default 40 kg; local-only data; calculator is crop-neutral;
  drop FAO from README; Python 3.11+; "best offer" ignores non-payment risk.

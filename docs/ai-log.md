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

### 2026-12-17 · `feature/calculator-core`

- **What the AI did:** wrote tests first and then implemented net_amount, present_value,
  per_kg, per_maund, input validation, and the two break-even functions, in five
  reviewed steps.
- **What I reviewed or verified myself:**
  - Worked Test 1 by hand on paper before any code existed; the code's numbers match
    (net 38,000 and 38,270, PV 37,519.61, break-even about 10.66 days and 0.7105%).
  - Claude Code declined to write Test 1 without its inputs because back-solving them
    would have made the test circular. I shared them from my own calculation.
  - Asked for pytest.approx and keyword-only arguments. The positional-arguments test
    had never been seen failing, so I removed the `*` myself, confirmed it failed, and
    restored it.
  - Noticed auto mode was on and turned it off. Caught a commit command that piped pytest
    through tail and could hide a failure, and had it run pytest on its own line.
  - During the refactor a validation line moved; I confirmed with grep and a passing test
    that the unit check survived.
  - Asked for NaN to be rejected and for negative net amounts to stay allowed, since fees
    can exceed gross.
  - Confirmed the -0.0 test fails when "+ 0.0" is removed.
- **Decisions I made:** None for "no break-even exists" instead of an error; break-even
  skipped when a net is zero or negative; maund size is always a parameter; simple
  (non-compounding) waiting cost.

### 2026-12-17 · `feature/app`

- **What the AI did:** wrote tests first, then compare_offers with a frozen Offer
  dataclass, explain.py (the verdict and break-even sentences), the Streamlit app, and
  README updates, with a commit after each reviewed step.
- **What I reviewed or verified myself:**
  - Read each plan before approval; the plan used "day 0" for Offer A's delay in the break-even
    sentence, which would be wrong when A has a delay, so I asked for A's actual delay.
  - Asked for the tie rule to use a 1 PKR tolerance instead of exact equality, plus a
    test for the same deal quoted per kg and per maund.
  - Asked for the sentence-building to live in explain.py with tests, so app.py contains
    no logic.
  - Ran the app and checked the on-screen numbers against my hand calculation (net
    38,000 and 38,270, PV of B 37,520, about 10.7 days, 0.71%).
  - Entered a deduction of 100 and a negative transport and confirmed the page shows an
    error and no results.
  - Checked the screenshots for personal information.
- **Decisions I made:** two offers only; price explorer left out and described as
  planned; error messages left using parameter names for now.

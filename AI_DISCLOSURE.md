# AI Disclosure

## My work
I chose the validation rules, the duplicate-id policy (keep the first valid row,
report the rest) and the rule that currencies are never added together.
I ran every command, including the invalid inputs, compared the output with numbers
I calculated by hand, and ran the tests ([N passed]).
I [changed / wrote] [e.g. the error messages, the sample data values, one test
myself: name it].

## AI use
I used Claude (Anthropic) for first drafts of `data_quality.py`, `analysis.py`,
`reports.py`, the new commands in `cli.py`, the sample CSVs, `tests/test_analysis.py`
and the README/DESIGN text, and for help with uv and git. I reviewed these drafts
and [list what you corrected or changed].

## Two things I checked
**1. Monthly summary**
- Input: `data/sample_valid.csv`, command `analyze`
- Expected (by hand): EUR 2026-08 income 2000.00, expenses 968.60, balance 1031.40
- Actual: [what your run printed]
- Correction: [what you changed, or "none needed"]

**2. Filter**
- Input: `filter data/sample_valid.csv --month 2026-09 --category food`
- Expected: 4 rows (T011, T013, T017 in EUR and T020 in USD)
- Actual: [what your run printed]
- Correction: [what you changed, or "none needed"]

## How it works
- **Monthly grouping:** When the CSV is checked, I add a `month` column made from the
  date, so `2026-09-04` becomes `2026-09`. Then `monthly_summary` groups the valid rows
  by currency, month and kind (income or expense) and adds up the amounts. The
  income/expense values become two columns, and a missing one is filled with 0.
  Balance is income minus expenses. Currency is part of the grouping, so EUR and USD
  are never added together.

- **Category percentage:** For each currency separately, I take only the expense rows.
  The denominator is the total expenses of that same currency. Each category's total is
  divided by that denominator and multiplied by 100, rounded to 2 decimals, and the
  categories are sorted from highest to lowest. If the total expenses of a currency
  are 0, the program shows `N/A` instead of dividing by zero.

- **Invalid rows:** The CSV is read as plain text so pandas can't change any value.
  Each row is checked in order: the id format, then whether the id was already used
  (duplicate), then date, kind, category, currency and amount with the same
  `validate_transaction` function as Practice 1. The first problem found becomes the
  reason. Valid rows go into the analysis. Invalid rows are listed with their row
  number (the header is row 1) and the reason. The original file is never changed or
  deleted from.
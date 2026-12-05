# Budget Manager

## AI Disclosure
I used Claude (Anthropic) as a coding assistant. It drafted the initial project structure, the first version of the tests, the sample data and the first drafts of the documentation, and it helped with `uv` setup and the GitHub push. I read every file, ran all the commands (including invalid inputs) and the tests myself. I can explain each module and the design choices. Full details are in [AI_DISCLOSURE.md].

A command-line personal budget manager: add, list, summarize, import and back up transactions.

## Setup
Install [uv](https://docs.astral.sh/uv/), then:
```
uv sync
```

## Run
```
uv run python -m budget_manager.cli --help
uv run python -m budget_manager.cli import data/sample_transactions.csv
uv run python -m budget_manager.cli list
uv run python -m budget_manager.cli summary
uv run python -m budget_manager.cli add 2026-09-10 expense food 12.50
uv run python -m budget_manager.cli backup data/backup1.json
```

## Example
Importing the sample file imports 4 rows and rejects 3 with messages
such as `Row 5: amount must be > 0, got '-5'`.
`summary` then shows income 2000.00, expense 770.90, balance 1229.10.

## Test
```
uv run python -m pytest
```

## Release 2: pandas analysis

Input is a CSV with the columns `id,date,kind,category,amount,currency`.
Practice 1 stores JSON, so `to-csv` is an adapter that converts it to CSV.

### Commands
```
uv run python -m budget_manager.cli check data/sample_invalid.csv
uv run python -m budget_manager.cli analyze data/sample_valid.csv
uv run python -m budget_manager.cli filter data/sample_valid.csv --month 2026-09 --category food
uv run python -m budget_manager.cli export data/sample_valid.csv --out-dir reports
uv run python -m budget_manager.cli to-csv data/transactions_export.csv
```
`export` writes `reports/monthly_summary.csv` and `reports/category_ranking.csv`.
It refuses to overwrite the input file. Exported examples are in `reports/`.

### Data quality rules
- id: letter T followed by digits (T001); duplicate ids: the first valid row is kept
- date: real date as YYYY-MM-DD; kind: expense or income
- category: food, transport, rent, salary, entertainment, health, other
- amount: a finite number > 0; currency: EUR, USD or GBP
- Invalid rows are reported with row number and reason. They are ignored in the
  analysis and never deleted or changed in the original file.

### Currencies and percentages
Every total and percentage is calculated per currency; currencies are never added.
A category's share is its spending divided by the total expenses of the same
currency. If that total is 0, the share is shown as N/A.

### Test
```
uv run python -m pytest
```

### Interpretation (data/sample_valid.csv)
1. Rent is 76.59% of EUR expenses (1500.00 of 1958.59), far more than any other category.
2. September EUR expenses (989.99) were 21.39 higher than August (968.60),
   and the EUR balance over both months is 2161.41.

Limitation: only two months of invented data, so these results show no real trend.
USD values are not converted, so there is no single overall total.

### Known limitations
- The Practice 1 `summary` command assumes one currency; use `analyze` for several.
- No currency conversion; importing a CSV twice duplicates data in the JSON store.
- Money is stored as floats and rounded to 2 decimals in reports.

### Reviewed version
Commit: `PASTE-COMMIT-ID-HERE`

## Known limitations
- Importing the same CSV twice creates duplicates
- No edit or delete command
- Money stored as floats (Release 2: use `decimal`)
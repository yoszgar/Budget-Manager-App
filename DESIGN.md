# Design Rationale

I split the project into five modules (`models`, `validation`, `services`, `storage`, `cli`) so that each one has a single responsibility and can be tested on its own. The key decision is that **all validation lives in one place**, `validation.py`, and is called by `services.add_transaction`. Because of this, a transaction typed in the terminal and a row imported from a CSV file follow exactly the same rules, and the CLI contains no business logic. Invalid input is rejected with a specific message (for example `Row 5: amount must be > 0, got '-5'`) instead of being corrected silently. The trade-off I accepted is that a small typo such as "Food" instead of "food" is rejected rather than fixed automatically, because silent fixes hide bugs and make the data harder to trust. A second trade-off is that Release 1 supports only EUR, so totals can never accidentally mix currencies.

## Release 2

**Cleaning decision:** the CSV is read as text (`dtype=str`) so pandas cannot silently
convert or fix values. Each row is checked with the same `validate_transaction` function
as Practice 1, so there is one set of rules. Invalid rows are reported with their row number
and reason and left out of the analysis; the original file is never modified. For
duplicate ids, the first valid row is kept and later ones are reported, because choosing
silently between two records would hide a data problem.

**Architectural choice:** pandas is used only in `data_quality.py`, `analysis.py` and
`reports.py`; `cli.py` just reads arguments and prints. This keeps the analysis functions
testable with small DataFrames, without files or a terminal.
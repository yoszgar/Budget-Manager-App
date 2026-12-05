from pathlib import Path

import pandas as pd

from budget_manager import models, validation

INVALID_COLUMNS = ["row"] + models.COLUMNS + ["reason"]


def load_csv(path):
    """Read the CSV as text (nothing is converted or corrected silently)."""
    path = Path(path)
    if not path.exists():
        raise ValueError(f"file not found: {path}")
    try:
        raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise ValueError(f"{path} is empty (no header row)")
    except pd.errors.ParserError:
        raise ValueError(f"{path} could not be read as CSV (rows with a wrong number of fields?)")
    missing = [name for name in models.COLUMNS if name not in raw.columns]
    if missing:
        raise ValueError(f"{path} is missing column(s): {', '.join(missing)}. "
                         f"Expected: {', '.join(models.COLUMNS)}")
    return raw[models.COLUMNS].fillna("")


def is_valid_id(transaction_id):
    """An id is the letter T followed by digits, like T001."""
    return (len(transaction_id) >= 2
            and transaction_id[0] == "T"
            and transaction_id[1:].isdigit())


def find_problem(row, seen_ids):
    """Return the reason a row is invalid, or None if it is fine."""
    transaction_id = row["id"]
    if not is_valid_id(transaction_id):
        return f"id must look like T001 (letter T followed by digits), got {transaction_id!r}"
    if transaction_id in seen_ids:
        return f"duplicate id {transaction_id!r}, only the first valid row is kept"
    try:
        validation.validate_transaction(
            row["date"], row["kind"], row["category"], row["amount"], row["currency"]
        )
    except ValueError as error:
        return str(error)
    return None


def validate_rows(raw):
    """Split raw rows into (valid, invalid). The original data is never changed."""
    valid_rows = []
    invalid_rows = []
    seen_ids = set()
    for position, row in raw.iterrows():
        reason = find_problem(row, seen_ids)
        record = row.to_dict()
        if reason is None:
            valid_rows.append(record)
            seen_ids.add(record["id"])
        else:
            record["row"] = position + 2  # row 1 of the file is the header
            record["reason"] = reason
            invalid_rows.append(record)

    valid = pd.DataFrame(valid_rows, columns=models.COLUMNS)
    valid["amount"] = valid["amount"].astype(float)
    valid["month"] = pd.to_datetime(valid["date"]).dt.strftime("%Y-%m")  # derived column
    invalid = pd.DataFrame(invalid_rows, columns=INVALID_COLUMNS)
    return valid, invalid


def load_and_validate(path):
    raw = load_csv(path)
    if raw.empty:
        raise ValueError(f"{path} has a header but no transactions")
    return validate_rows(raw)
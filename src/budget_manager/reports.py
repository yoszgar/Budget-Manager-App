from pathlib import Path

import pandas as pd

from budget_manager import models


def export_report(table, destination, source):
    """Write a table to CSV. Refuses to overwrite the original input file."""
    destination = Path(destination)
    if destination.resolve() == Path(source).resolve():
        raise ValueError(f"refusing to overwrite the original file {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(destination, index=False)


def export_transactions(transactions, destination, source):
    """Adapter: Practice 1 JSON transactions -> CSV with the six schema columns."""
    table = pd.DataFrame(transactions, columns=models.COLUMNS)
    export_report(table, destination, source)
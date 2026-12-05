COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]
KINDS = ["expense", "income"]
CATEGORIES = ["food", "transport", "rent", "salary", "entertainment", "health", "other"]
CURRENCIES = ["EUR", "USD", "GBP"]


def make_transaction(transaction_id, date, kind, category, amount, currency="EUR"):
    """Build one transaction. All 6 fields are always present."""
    return {
        "id": transaction_id,
        "date": date,
        "kind": kind,
        "category": category,
        "amount": amount,
        "currency": currency,
    }
from datetime import datetime

import pandas as pd

from budget_manager import models

OVERVIEW_COLUMNS = ["currency", "transactions", "total_income", "total_expenses", "balance"]
RANKING_COLUMNS = ["currency", "category", "total_spent", "share_of_expenses_pct"]


def overview(valid):
    """Totals for each currency (currencies are never added together)."""
    rows = []
    for currency, group in valid.groupby("currency"):
        income = group.loc[group["kind"] == "income", "amount"].sum()
        expenses = group.loc[group["kind"] == "expense", "amount"].sum()
        rows.append({
            "currency": currency,
            "transactions": len(group),
            "total_income": round(float(income), 2),
            "total_expenses": round(float(expenses), 2),
            "balance": round(float(income - expenses), 2),
        })
    return pd.DataFrame(rows, columns=OVERVIEW_COLUMNS)


def monthly_summary(valid):
    """Income, expenses and balance for each currency and year-month."""
    if valid.empty:
        return pd.DataFrame(columns=["currency", "month", "total_income",
                                     "total_expenses", "balance"])
    totals = valid.groupby(["currency", "month", "kind"])["amount"].sum().unstack(fill_value=0)
    totals = totals.reindex(columns=["income", "expense"], fill_value=0)
    totals["balance"] = totals["income"] - totals["expense"]
    totals = totals.rename(columns={"income": "total_income", "expense": "total_expenses"})
    totals.columns.name = None
    return totals.reset_index().round(2)


def category_ranking(valid):
    """Spending per category, highest first, with each category's share (%)
    of that currency's total expenses. If the total is 0, the share is N/A."""
    rows = []
    for currency, group in valid.groupby("currency"):
        expenses = group[group["kind"] == "expense"]
        total = expenses["amount"].sum()
        if total == 0:
            rows.append({"currency": currency, "category": "(no expenses)",
                         "total_spent": 0.0, "share_of_expenses_pct": "N/A"})
            continue
        by_category = expenses.groupby("category")["amount"].sum()
        by_category = by_category.sort_values(ascending=False, kind="stable")
        for category, spent in by_category.items():
            rows.append({
                "currency": currency,
                "category": category,
                "total_spent": round(float(spent), 2),
                "share_of_expenses_pct": round(float(spent / total * 100), 2),
            })
    return pd.DataFrame(rows, columns=RANKING_COLUMNS)


def filter_transactions(valid, month=None, category=None):
    """Keep only rows of one year-month (like 2026-09) and/or one category."""
    result = valid
    if month is not None:
        try:
            datetime.strptime(month, "%Y-%m")
            if len(month) != 7:
                raise ValueError("wrong length")
        except ValueError:
            raise ValueError(f"month must look like 2026-09, got {month!r}")
        result = result[result["month"] == month]
    if category is not None:
        if category not in models.CATEGORIES:
            raise ValueError(f"category must be one of {models.CATEGORIES}, got {category!r}")
        result = result[result["category"] == category]
    return result
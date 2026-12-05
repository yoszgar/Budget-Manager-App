from pathlib import Path

import pandas as pd
import pytest

from budget_manager import analysis, data_quality, models, reports, validation

DATA = Path(__file__).resolve().parents[1] / "data"

ROWS = [
    ["T001", "2026-09-01", "income", "salary", "100.00", "EUR"],
    ["T002", "2026-09-02", "expense", "food", "30.00", "EUR"],
    ["T003", "2026-10-01", "expense", "rent", "20.00", "EUR"],
    ["T004", "2026-09-03", "income", "salary", "50.00", "USD"],
]


def make_valid(rows):
    raw = pd.DataFrame(rows, columns=models.COLUMNS)
    valid, invalid = data_quality.validate_rows(raw)
    assert invalid.empty
    return valid


def test_normal_overview_and_monthly_summary():
    valid = make_valid(ROWS)
    overview = analysis.overview(valid).set_index("currency")
    assert overview.loc["EUR", "transactions"] == 3
    assert overview.loc["EUR", "total_income"] == 100.0
    assert overview.loc["EUR", "total_expenses"] == 50.0
    assert overview.loc["EUR", "balance"] == 50.0
    assert overview.loc["USD", "balance"] == 50.0  # not mixed with EUR

    monthly = analysis.monthly_summary(valid)
    october = monthly[(monthly["currency"] == "EUR") & (monthly["month"] == "2026-10")].iloc[0]
    assert october["total_income"] == 0.0
    assert october["total_expenses"] == 20.0
    assert october["balance"] == -20.0


def test_filter_by_month_and_category():
    valid = make_valid(ROWS)
    assert list(analysis.filter_transactions(valid, month="2026-09")["id"]) == ["T001", "T002", "T004"]
    both = analysis.filter_transactions(valid, month="2026-09", category="food")
    assert list(both["id"]) == ["T002"]
    with pytest.raises(ValueError, match="month must look like"):
        analysis.filter_transactions(valid, month="2026-9")


def test_category_ranking_percentages_per_currency():
    ranking = analysis.category_ranking(make_valid(ROWS))
    assert list(ranking["category"]) == ["food", "rent", "(no expenses)"]
    assert list(ranking["share_of_expenses_pct"]) == [60.0, 40.0, "N/A"]  # USD has no expenses


def test_boundary_zero_expenses_gives_na_and_smallest_amount():
    only_income = make_valid([["T001", "2026-09-01", "income", "salary", "10.00", "EUR"]])
    ranking = analysis.category_ranking(only_income)
    assert list(ranking["share_of_expenses_pct"]) == ["N/A"]

    raw = pd.DataFrame([["T001", "2026-09-01", "expense", "food", "0.01", "EUR"],
                        ["T002", "2026-09-01", "expense", "food", "0", "EUR"]],
                       columns=models.COLUMNS)
    valid, invalid = data_quality.validate_rows(raw)
    assert list(valid["id"]) == ["T001"]    # 0.01 is accepted
    assert list(invalid["id"]) == ["T002"]  # 0 is rejected


def test_date_must_be_zero_padded():
    with pytest.raises(ValueError, match="date must be a real date"):
        validation.validate_transaction("2026-9-4", "expense", "food", "5", "EUR")
    assert validation.validate_transaction("2026-09-04", "expense", "food", "5", "EUR") == 5.0


def test_invalid_rows_are_reported_and_original_file_is_untouched():
    path = DATA / "sample_invalid.csv"
    before = path.read_text()
    valid, invalid = data_quality.load_and_validate(path)
    assert len(valid) == 2
    assert len(invalid) == 8
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert "duplicate" in reasons[4]
    assert "date" in reasons[5]
    assert "amount must be > 0" in reasons[6]
    assert path.read_text() == before


def test_export_and_read_back(tmp_path):
    monthly = analysis.monthly_summary(make_valid(ROWS))
    destination = tmp_path / "monthly.csv"
    reports.export_report(monthly, destination, source=tmp_path / "input.csv")
    back = pd.read_csv(destination)
    assert list(back.columns) == ["currency", "month", "total_income", "total_expenses", "balance"]
    assert len(back) == 3
    assert back.loc[0, "month"] == "2026-09"
    assert back.loc[0, "balance"] == 70.0


def test_export_refuses_to_overwrite_original(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text("keep me")
    with pytest.raises(ValueError, match="refusing to overwrite"):
        reports.export_report(pd.DataFrame(), source, source)
    assert source.read_text() == "keep me"


def test_missing_file_empty_file_missing_columns_and_no_rows(tmp_path):
    with pytest.raises(ValueError, match="not found"):
        data_quality.load_and_validate(tmp_path / "nope.csv")

    empty = tmp_path / "empty.csv"
    empty.write_text("")
    with pytest.raises(ValueError, match="empty"):
        data_quality.load_and_validate(empty)

    no_columns = tmp_path / "no_columns.csv"
    no_columns.write_text("id,date\nT001,2026-09-01\n")
    with pytest.raises(ValueError, match="missing column"):
        data_quality.load_and_validate(no_columns)

    header_only = tmp_path / "header_only.csv"
    header_only.write_text(",".join(models.COLUMNS) + "\n")
    with pytest.raises(ValueError, match="no transactions"):
        data_quality.load_and_validate(header_only)
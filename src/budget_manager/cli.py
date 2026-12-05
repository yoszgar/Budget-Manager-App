import argparse
import sys
from pathlib import Path

from budget_manager import analysis, data_quality, models, reports, services, storage

# Always <project>/data/transactions.json, whatever folder you run from.
DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "transactions.json"


def build_parser():
    parser = argparse.ArgumentParser(description="Personal budget manager")
    commands = parser.add_subparsers(dest="command", required=True)

    # ---- Practice 1 commands ----
    add = commands.add_parser("add", help="add one transaction")
    add.add_argument("date", help="YYYY-MM-DD")
    add.add_argument("kind", help="expense or income")
    add.add_argument("category")
    add.add_argument("amount")
    add.add_argument("--currency", default="EUR")

    show_cmd = commands.add_parser("list", help="show transactions")
    show_cmd.add_argument("--kind")
    show_cmd.add_argument("--category")

    commands.add_parser("summary", help="show totals")

    backup = commands.add_parser("backup", help="save a copy of the data")
    backup.add_argument("destination")

    load = commands.add_parser("import", help="import transactions from a CSV file")
    load.add_argument("csv_file")

    # ---- Practice 2 commands ----
    check = commands.add_parser("check", help="list invalid rows in a CSV file")
    check.add_argument("csv_file")

    analyze = commands.add_parser("analyze", help="overview, monthly summary, category ranking")
    analyze.add_argument("csv_file")

    filter_cmd = commands.add_parser("filter", help="show transactions of a month and/or category")
    filter_cmd.add_argument("csv_file")
    filter_cmd.add_argument("--month", help="year-month, e.g. 2026-09")
    filter_cmd.add_argument("--category")

    export = commands.add_parser("export", help="export monthly summary and category ranking")
    export.add_argument("csv_file")
    export.add_argument("--out-dir", default="reports")

    to_csv = commands.add_parser("to-csv", help="convert Practice 1 JSON data to CSV")
    to_csv.add_argument("destination")

    return parser


def format_transaction(t):
    return (f"{t['id']}  {t['date']}  {t['kind']:<8} "
            f"{t['category']:<14} {t['amount']:>10.2f} {t['currency']}")


# ---------------- Practice 1 commands ----------------

def run_add(args, transactions):
    t = services.add_transaction(
        transactions, args.date, args.kind, args.category, args.amount, args.currency
    )
    storage.save_transactions(DATA_FILE, transactions)
    print("Added " + format_transaction(t))
    return 0


def run_list(args, transactions):
    for t in services.filter_transactions(transactions, args.kind, args.category):
        print(format_transaction(t))
    return 0


def run_summary(args, transactions):
    s = services.summarize(transactions)
    print(f"Transactions: {len(transactions)}")
    print(f"Income:  {s['income']:.2f} EUR")
    print(f"Expense: {s['expense']:.2f} EUR")
    print(f"Balance: {s['balance']:.2f} EUR")
    for category, total in s["expense_by_category"].items():
        print(f"  {category}: {total:.2f}")
    return 0


def run_backup(args, transactions):
    storage.backup_transactions(transactions, args.destination)
    print("Backup saved to " + args.destination)
    return 0


def run_import(args, transactions):
    rows = storage.read_csv_rows(args.csv_file)
    added = 0
    rejected = 0
    for number, row in enumerate(rows, start=2):  # row 1 is the header
        try:
            services.add_transaction(
                transactions,
                row.get("date"), row.get("kind"), row.get("category"),
                row.get("amount"), row.get("currency", "EUR"),
            )
            added += 1
        except ValueError as error:
            print(f"Row {number}: {error}", file=sys.stderr)
            rejected += 1
    storage.save_transactions(DATA_FILE, transactions)
    print(f"Imported {added} rows, rejected {rejected} rows")
    return 1 if rejected else 0


# ---------------- Practice 2 commands ----------------

def show(title, table):
    print(title)
    if table.empty:
        print("  (none)")
    else:
        print(table.to_string(index=False))
    print()


def load_valid(path):
    """Load a CSV and return only the valid rows (warn about the rest)."""
    valid, invalid = data_quality.load_and_validate(path)
    if not invalid.empty:
        print(f"warning: {len(invalid)} invalid row(s) ignored "
              f"(run the check command for details)", file=sys.stderr)
    if valid.empty:
        raise ValueError("no valid transactions to analyse")
    return valid


def run_check(args, transactions):
    valid, invalid = data_quality.load_and_validate(args.csv_file)
    print(f"Valid rows: {len(valid)}")
    print(f"Invalid rows: {len(invalid)}")
    for _, row in invalid.iterrows():
        print(f"Row {row['row']}: {row['reason']}", file=sys.stderr)
    return 1 if len(invalid) > 0 else 0


def run_analyze(args, transactions):
    valid = load_valid(args.csv_file)
    show("Overview (per currency)", analysis.overview(valid))
    show("Monthly summary (per currency)", analysis.monthly_summary(valid))
    show("Expense ranking (share = % of that currency's total expenses)",
         analysis.category_ranking(valid))
    return 0


def run_filter(args, transactions):
    valid = load_valid(args.csv_file)
    result = analysis.filter_transactions(valid, args.month, args.category)
    show(f"{len(result)} matching transaction(s)", result[models.COLUMNS])
    return 0


def run_export(args, transactions):
    valid = load_valid(args.csv_file)
    out_dir = Path(args.out_dir)
    monthly_path = out_dir / "monthly_summary.csv"
    ranking_path = out_dir / "category_ranking.csv"
    reports.export_report(analysis.monthly_summary(valid), monthly_path, args.csv_file)
    reports.export_report(analysis.category_ranking(valid), ranking_path, args.csv_file)
    print(f"Wrote {monthly_path} and {ranking_path}")
    return 0


def run_to_csv(args, transactions):
    if not transactions:
        raise ValueError("no transactions saved yet, nothing to export")
    reports.export_transactions(transactions, args.destination, DATA_FILE)
    print(f"Exported {len(transactions)} transactions to {args.destination}")
    return 0


COMMANDS = {
    "add": run_add,
    "list": run_list,
    "summary": run_summary,
    "backup": run_backup,
    "import": run_import,
    "check": run_check,
    "analyze": run_analyze,
    "filter": run_filter,
    "export": run_export,
    "to-csv": run_to_csv,
}

# These commands read the CSV they are given, not the Practice 1 JSON file.
ANALYSIS_COMMANDS = ["check", "analyze", "filter", "export"]


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        transactions = None
        if args.command not in ANALYSIS_COMMANDS:
            transactions = storage.load_transactions(DATA_FILE)
        return COMMANDS[args.command](args, transactions)
    except (ValueError, OSError) as error:
        print("error: " + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
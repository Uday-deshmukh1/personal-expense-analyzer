"""Monthly budgets and safe spreadsheet exports for local use."""
import csv
import io
import json
from decimal import Decimal
from pathlib import Path
import data_manager as storage
from validation import validate_amount, validate_date


def _month(value):
    if not validate_date(value + "-01"):
        raise ValueError("Month must use YYYY-MM.")
    return value


def set_budget(month, amount):
    _month(month)
    valid, value = validate_amount(amount)
    if not valid:
        raise ValueError(value)
    path = Path(storage.CSV_FILE).parent / "budgets.json"
    with storage.storage_lock():
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data[month] = str(value)
        storage.atomic_write(path, json.dumps(data, indent=2))


def budget_status(month):
    _month(month)
    path = Path(storage.CSV_FILE).parent / "budgets.json"
    budgets = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    spent = sum((row["amount"] for row in storage.load_all_expenses() if row["date"].startswith(month + "-")), Decimal("0.00"))
    limit = Decimal(budgets[month]) if month in budgets else None
    return {"month": month, "spent": spent, "budget": limit, "remaining": limit - spent if limit is not None else None}


def export_csv(path):
    target = Path(path)
    if target.resolve() == Path(storage.CSV_FILE).resolve():
        raise ValueError("Choose an export path different from the working expense file.")
    if target.exists():
        raise ValueError("Export file already exists. Choose a new filename.")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=storage.COLUMNS)
    writer.writeheader()
    for row in storage.load_all_expenses():
        safe = dict(row)
        for key, value in safe.items():
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
                safe[key] = "'" + value
        writer.writerow(safe)
    storage.atomic_write(target, output.getvalue())
    return target


def manage_budget():
    month = input("Month (YYYY-MM): ").strip()
    amount = input("Monthly budget (blank to view): ").strip()
    if amount:
        set_budget(month, amount)
    result = budget_status(month)
    print(f"Spent in {month}: {result['spent']:.2f}")
    if result["budget"] is None:
        print("No budget set for this month.")
    else:
        print(f"Budget: {result['budget']:.2f}; remaining: {result['remaining']:.2f}")
        if result["remaining"] < 0:
            print("Budget exceeded.")

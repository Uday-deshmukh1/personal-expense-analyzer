"""Validated CSV persistence with atomic replacement and a single-writer lock."""
import csv
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from validation import validate_amount, validate_date, VALID_CATEGORIES, VALID_PAYMENT_METHODS

DATA_DIR = Path(os.environ.get("EXPENSE_DATA_DIR", Path(__file__).parent / "data"))
CSV_FILE = DATA_DIR / "expenses.csv"
COLUMNS = ["expense_id", "date", "category", "description", "amount", "payment_method"]


def ensure_data_directory():
    Path(CSV_FILE).parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def storage_lock():
    ensure_data_directory()
    path = Path(str(CSV_FILE) + ".lock")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("Expense storage is busy. Retry after the other process exits.") from None
    try:
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".expense-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _write_rows(rows):
    import io
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    atomic_write(CSV_FILE, output.getvalue())


def ensure_csv_file():
    if not Path(CSV_FILE).exists():
        with storage_lock():
            if not Path(CSV_FILE).exists():
                _write_rows([])


def _validated(row):
    if set(row) != set(COLUMNS) or any(value is None for value in row.values()):
        raise ValueError("Expected exactly the six documented expense columns.")
    result = dict(row)
    expense_id = str(row["expense_id"])
    if not expense_id.isdigit() or int(expense_id) < 1:
        raise ValueError("Expense ID must be a positive integer.")
    result["expense_id"] = str(int(expense_id))
    if not validate_date(row["date"]):
        raise ValueError("Date must be a valid YYYY-MM-DD date.")
    if row["category"] not in VALID_CATEGORIES:
        raise ValueError("Unknown category.")
    if row["payment_method"] not in VALID_PAYMENT_METHODS:
        raise ValueError("Unknown payment method.")
    if not isinstance(row["description"], str) or not row["description"].strip():
        raise ValueError("Description cannot be empty.")
    if len(row["description"]) > 500:
        raise ValueError("Description must be at most 500 characters.")
    valid, amount = validate_amount(row["amount"])
    if not valid:
        raise ValueError(amount)
    result["amount"] = amount
    return result


def load_all_expenses():
    ensure_csv_file()
    result, ids = [], set()
    with open(CSV_FILE, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError("Invalid CSV header. Restore the documented columns; data was not modified.")
        for number, row in enumerate(reader, start=2):
            try:
                item = _validated(row)
                if item["expense_id"] in ids:
                    raise ValueError("Duplicate expense ID.")
            except (ValueError, TypeError) as error:
                raise ValueError(f"Invalid expense CSV row {number}: {error}") from error
            ids.add(item["expense_id"])
            result.append(item)
    return result


def get_next_id():
    return max((int(row["expense_id"]) for row in load_all_expenses()), default=0) + 1


def save_expense(expense_dict):
    ensure_csv_file()
    with storage_lock():
        rows = load_all_expenses()
        item = dict(expense_dict)
        if item.get("expense_id") is None:
            item["expense_id"] = max((int(row["expense_id"]) for row in rows), default=0) + 1
        item = _validated(item)
        if any(row["expense_id"] == item["expense_id"] for row in rows):
            raise ValueError("Expense ID already exists.")
        _write_rows([*rows, item])
        return int(item["expense_id"])


def delete_expense_by_id(expense_id):
    ensure_csv_file()
    with storage_lock():
        rows = load_all_expenses()
        updated = [row for row in rows if row["expense_id"] != str(expense_id)]
        if len(updated) == len(rows):
            return False
        _write_rows(updated)
        return True

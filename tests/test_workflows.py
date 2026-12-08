import csv
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import data_manager as storage
import validation
import budgets
import analyzer
import report


class Workflows(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.patch = patch.object(storage, "CSV_FILE", self.path / "data" / "expenses.csv")
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def add(self, amount="12.50", date="2026-12-08", description="Lunch", **extra):
        row = dict(expense_id=None, date=date, category="Food", description=description, amount=amount, payment_method="UPI")
        row.update(extra)
        return storage.save_expense(row)

    def test_decimal_totals_and_delete(self):
        first = self.add("0.10")
        second = self.add("0.20")
        self.assertNotEqual(first, second)
        self.assertEqual(analyzer.get_total_expense(), Decimal("0.30"))
        self.assertTrue(storage.delete_expense_by_id(first))
        self.assertFalse(storage.delete_expense_by_id(999))
        self.assertEqual(analyzer.get_total_expense(), Decimal("0.20"))

    def test_reject_invalid_money_and_dates(self):
        for amount in ["NaN", "Infinity", "-Infinity", "0", "-1", "0.001", "1e999", "abc"]:
            with self.subTest(amount=amount):
                self.assertFalse(validation.validate_amount(amount)[0])
        for date in ["2026-2-01", "2026-02-29", "2026-13-01", ""]:
            self.assertFalse(validation.validate_date(date))
        self.assertTrue(validation.validate_date("2024-02-29"))

    def test_upi_input_is_accepted(self):
        with patch("builtins.input", side_effect=["2026-12-08", "food", "Tea", "10", "upi"]):
            self.assertEqual(validation.get_validated_expense_input()[-1], "UPI")

    def test_unicode_and_csv_quoting(self):
        self.add(description='Chai, "tea" — चहा')
        self.assertEqual(storage.load_all_expenses()[0]["description"], 'Chai, "tea" — चहा')

    def test_corruption_does_not_overwrite_original(self):
        self.add()
        with open(storage.CSV_FILE, "a", encoding="utf-8") as f:
            f.write("broken,row\n")
        original = storage.CSV_FILE.read_bytes()
        with self.assertRaisesRegex(ValueError, "row 3"):
            self.add()
        self.assertEqual(original, storage.CSV_FILE.read_bytes())

    def test_duplicate_id_is_rejected(self):
        self.add(expense_id=1)
        with self.assertRaises(ValueError):
            self.add(expense_id=1)
        self.assertEqual(len(storage.load_all_expenses()), 1)

    def test_failed_replace_preserves_file(self):
        self.add()
        original = storage.CSV_FILE.read_bytes()
        with patch("data_manager.os.replace", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                self.add()
        self.assertEqual(original, storage.CSV_FILE.read_bytes())
        self.assertFalse(Path(str(storage.CSV_FILE) + ".lock").exists())

    def test_second_writer_is_rejected(self):
        storage.ensure_csv_file()
        with storage.storage_lock():
            with self.assertRaisesRegex(ValueError, "busy"):
                self.add()

    def test_month_budget_boundaries(self):
        self.add("10.10", "2026-11-30")
        self.add("20.20", "2026-12-01")
        budgets.set_budget("2026-12", "20.00")
        self.assertEqual(budgets.budget_status("2026-12")["remaining"], Decimal("-0.20"))
        self.assertEqual(budgets.budget_status("2026-11")["spent"], Decimal("10.10"))
        self.assertIsNone(budgets.budget_status("2026-11")["budget"])

    def test_export_neutralizes_formulas_without_changing_source(self):
        self.add(description="=1+1")
        target = self.path / "export.csv"
        budgets.export_csv(target)
        with target.open(encoding="utf-8", newline="") as stream:
            self.assertEqual(next(csv.DictReader(stream))["description"], "'=1+1")
        self.assertEqual(storage.load_all_expenses()[0]["description"], "=1+1")
        with self.assertRaises(ValueError):
            budgets.export_csv(storage.CSV_FILE)
        with self.assertRaises(ValueError):
            budgets.export_csv(target)

    def test_reports_and_charts(self):
        self.add("10.10", "2026-11-30")
        self.add("20.20", "2026-12-01")
        with patch.object(report, "GRAPHS_DIR", str(self.path / "graphs")), patch.object(report, "REPORTS_DIR", str(self.path / "reports")), redirect_stdout(io.StringIO()):
            report.generate_category_graph()
            report.generate_monthly_graph()
            report.generate_summary_report()
        self.assertIn("30.30", (self.path / "reports/expense_report.txt").read_text())
        for image in (self.path / "graphs").glob("*.png"):
            self.assertTrue(image.read_bytes().startswith(b"\x89PNG"))
        self.assertEqual(len(list((self.path / "graphs").glob("*.png"))), 2)

    def test_empty_dataset(self):
        self.assertEqual(analyzer.get_total_expense(), 0)
        with redirect_stdout(io.StringIO()) as out:
            report.generate_summary_report()
        self.assertIn("No expenses", out.getvalue())

    def test_cli_persists_across_processes_and_eof_exits(self):
        root = Path(__file__).resolve().parents[1]
        env = dict(os.environ, EXPENSE_DATA_DIR=str(self.path / "cli-data"))
        first = subprocess.run([sys.executable, str(root / "main.py")], input="1\n2026-12-08\nFood\nLunch\n12.50\nupi\n12\n", text=True, capture_output=True, env=env, cwd=self.path, timeout=30)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("added successfully", first.stdout)
        second = subprocess.run([sys.executable, str(root / "main.py")], input="4\n", text=True, capture_output=True, env=env, cwd=self.path, timeout=30)
        self.assertEqual(second.returncode, 0)
        self.assertIn("12.50", second.stdout)
        self.assertIn("Goodbye", second.stdout)


if __name__ == "__main__":
    unittest.main()

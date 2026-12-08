from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

VALID_CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Entertainment", "Health", "Bills", "Other"]
VALID_PAYMENT_METHODS = ["UPI", "Cash", "Card", "Net Banking", "Wallet"]


def validate_date(date_string):
    if not isinstance(date_string, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date_string):
        return False
    try:
        datetime.strptime(date_string, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_amount(amount_string):
    try:
        amount = Decimal(str(amount_string))
        if not amount.is_finite() or amount <= 0 or amount > Decimal("1000000000000"):
            return False, "Amount must be finite, positive and at most 1,000,000,000,000."
        if amount != amount.quantize(Decimal("0.01")):
            return False, "Use at most two decimal places."
        return True, amount.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        return False, "Invalid amount. Please enter a number."


def canonical_choice(value, choices):
    return next((choice for choice in choices if choice.casefold() == value.strip().casefold()), value.strip())


def validate_category(category):
    if category in VALID_CATEGORIES:
        return True
    return False


def validate_payment_method(method):
    if method in VALID_PAYMENT_METHODS:
        return True
    return False


def get_validated_expense_input():
    while True:
        date = input("Enter date (YYYY-MM-DD): ").strip()
        if not date:
            print("Date cannot be empty.")
            continue
        if not validate_date(date):
            print("Invalid date format. Use YYYY-MM-DD.")
            continue
        break

    while True:
        print(f"Categories: {', '.join(VALID_CATEGORIES)}")
        category = canonical_choice(input("Enter category: "), VALID_CATEGORIES)
        if not category:
            print("Category cannot be empty.")
            continue
        if not validate_category(category):
            print("Invalid category. Choose from the list.")
            continue
        break

    while True:
        description = input("Enter description: ").strip()
        if not description or len(description) > 500:
            print("Description must contain 1 to 500 characters.")
            continue
        break

    while True:
        amount_input = input("Enter amount: ").strip()
        if not amount_input:
            print("Amount cannot be empty.")
            continue
        valid, result = validate_amount(amount_input)
        if not valid:
            print(result)
            continue
        amount = result
        break

    while True:
        print(f"Payment methods: {', '.join(VALID_PAYMENT_METHODS)}")
        payment_method = canonical_choice(input("Enter payment method: "), VALID_PAYMENT_METHODS)
        if not payment_method:
            print("Payment method cannot be empty.")
            continue
        if not validate_payment_method(payment_method):
            print("Invalid payment method. Choose from the list.")
            continue
        break

    return date, category, description, amount, payment_method

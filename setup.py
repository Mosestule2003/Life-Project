"""
Setup script — seeds initial data into Supabase.
Run once after creating the database schema.

Usage:
    python setup.py
"""

from datetime import date
from cfo_engine.database import SupabaseClient
from cfo_engine.models import Account, BudgetLine, RecurringBill, SavingsGoal, IncomeSource
from cfo_engine.sheets import GoogleSheetsSync
from config.settings import BUDGET_CATEGORIES


def seed_accounts(db: SupabaseClient):
    accounts = [
        Account(name="TD Checking", institution="TD Bank", account_type="Checking", current_balance=0),
        Account(name="TD Savings", institution="TD Bank", account_type="Savings", current_balance=0),
        Account(name="CIBC", institution="CIBC", account_type="Checking", current_balance=0),
        Account(name="Credit Card", institution="TD Bank", account_type="Credit Card", current_balance=0),
        Account(name="Cash", institution="Personal", account_type="Cash", current_balance=0),
    ]
    for a in accounts:
        db.upsert_account(a)
    print(f"Seeded {len(accounts)} accounts")


def seed_budget(db: SupabaseClient):
    today = date.today()
    defaults = {
        "Housing": 1200, "Food": 500, "Transportation": 200, "Tuition": 0,
        "Startup": 100, "Phone": 60, "Subscriptions": 50, "Entertainment": 100,
        "Savings": 300, "Healthcare": 50, "Personal": 100, "Debt Payments": 200, "Other": 50,
    }
    for cat in BUDGET_CATEGORIES:
        line = BudgetLine(category=cat, budgeted=defaults.get(cat, 0))
        db.upsert_budget(today.year, today.month, line)
    print(f"Seeded budget for {today.year}-{today.month:02d}")


def seed_savings_goals(db: SupabaseClient):
    goals = [
        SavingsGoal(name="Emergency Fund", target=5000, current=0),
        SavingsGoal(name="Tuition Fund", target=10000, current=0),
        SavingsGoal(name="Startup Fund", target=3000, current=0),
        SavingsGoal(name="Travel Fund", target=2000, current=0),
    ]
    for g in goals:
        db.upsert_savings_goal(g)
    print(f"Seeded {len(goals)} savings goals")


def seed_recurring_bills(db: SupabaseClient):
    bills = [
        RecurringBill(name="Rent", amount=1200, due_date=1, category="Housing"),
        RecurringBill(name="Phone", amount=60, due_date=15, category="Phone"),
        RecurringBill(name="Internet", amount=70, due_date=20, category="Housing", autopay=True),
    ]
    for b in bills:
        db.upsert_bill(b)
    print(f"Seeded {len(bills)} recurring bills")


def setup_sheets():
    try:
        sheets = GoogleSheetsSync()
        sheets.setup_all_tabs()
        print("Google Sheets tabs created")
    except Exception as e:
        print(f"Sheets setup skipped: {e}")


def main():
    print("Setting up Personal CFO...\n")
    db = SupabaseClient()

    seed_accounts(db)
    seed_budget(db)
    seed_savings_goals(db)
    seed_recurring_bills(db)
    setup_sheets()

    print("\nSetup complete! Update .env with your credentials and adjust seed values.")


if __name__ == "__main__":
    main()

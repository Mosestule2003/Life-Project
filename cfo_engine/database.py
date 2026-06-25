from __future__ import annotations
from datetime import date, datetime
from typing import Optional
from supabase import create_client, Client
from config.settings import SUPABASE_URL, SUPABASE_KEY
from cfo_engine.models import (
    Transaction, Account, BudgetLine, DebtAccount,
    IncomeSource, RecurringBill, SavingsGoal, FinancialDecision,
)


class SupabaseClient:
    def __init__(self):
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # --- Transactions ---

    def add_transaction(self, txn: Transaction) -> dict:
        data = txn.model_dump(mode="json")
        return self.client.table("transactions").insert(data).execute().data

    def get_transactions(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        category: Optional[str] = None,
        limit: int = 500,
    ) -> list[dict]:
        query = self.client.table("transactions").select("*").order("date", desc=True).limit(limit)
        if start_date:
            query = query.gte("date", start_date.isoformat())
        if end_date:
            query = query.lte("date", end_date.isoformat())
        if category:
            query = query.eq("category", category)
        return query.execute().data

    def get_transactions_for_month(self, year: int, month: int) -> list[dict]:
        start = date(year, month, 1)
        if month == 12:
            end = date(year + 1, 1, 1)
        else:
            end = date(year, month + 1, 1)
        return self.get_transactions(start_date=start, end_date=end)

    # --- Accounts ---

    def upsert_account(self, account: Account) -> dict:
        data = account.model_dump(mode="json")
        return self.client.table("accounts").upsert(data).execute().data

    def get_accounts(self) -> list[dict]:
        return self.client.table("accounts").select("*").execute().data

    def update_account_balance(self, account_id: str, balance: float) -> dict:
        return (
            self.client.table("accounts")
            .update({"current_balance": balance, "last_updated": datetime.now().isoformat()})
            .eq("id", account_id)
            .execute()
            .data
        )

    # --- Budget ---

    def upsert_budget(self, year: int, month: int, line: BudgetLine) -> dict:
        data = {
            "year": year,
            "month": month,
            "category": line.category,
            "budgeted": line.budgeted,
            "actual": line.actual,
        }
        return self.client.table("monthly_budget").upsert(data, on_conflict="year,month,category").execute().data

    def get_budget(self, year: int, month: int) -> list[dict]:
        return (
            self.client.table("monthly_budget")
            .select("*")
            .eq("year", year)
            .eq("month", month)
            .execute()
            .data
        )

    # --- Debt ---

    def upsert_debt(self, debt: DebtAccount) -> dict:
        data = debt.model_dump(mode="json")
        return self.client.table("debts").upsert(data).execute().data

    def get_debts(self) -> list[dict]:
        return self.client.table("debts").select("*").execute().data

    # --- Income ---

    def upsert_income(self, income: IncomeSource) -> dict:
        data = income.model_dump(mode="json")
        return self.client.table("income_sources").upsert(data).execute().data

    def get_income_sources(self) -> list[dict]:
        return self.client.table("income_sources").select("*").execute().data

    # --- Recurring Bills ---

    def upsert_bill(self, bill: RecurringBill) -> dict:
        data = bill.model_dump(mode="json")
        return self.client.table("recurring_bills").upsert(data).execute().data

    def get_recurring_bills(self) -> list[dict]:
        return self.client.table("recurring_bills").select("*").execute().data

    # --- Savings Goals ---

    def upsert_savings_goal(self, goal: SavingsGoal) -> dict:
        data = goal.model_dump(mode="json")
        return self.client.table("savings_goals").upsert(data).execute().data

    def get_savings_goals(self) -> list[dict]:
        return self.client.table("savings_goals").select("*").execute().data

    def update_savings_progress(self, goal_id: str, amount: float) -> dict:
        return (
            self.client.table("savings_goals")
            .update({"current": amount})
            .eq("id", goal_id)
            .execute()
            .data
        )

    # --- Financial Decisions ---

    def add_decision(self, decision: FinancialDecision) -> dict:
        data = decision.model_dump(mode="json")
        return self.client.table("financial_decisions").insert(data).execute().data

    def get_decisions(self, limit: int = 50) -> list[dict]:
        return (
            self.client.table("financial_decisions")
            .select("*")
            .order("date", desc=True)
            .limit(limit)
            .execute()
            .data
        )

    # --- Startup Expenses ---

    def get_startup_expenses(self, start_date: Optional[date] = None, end_date: Optional[date] = None) -> list[dict]:
        query = (
            self.client.table("transactions")
            .select("*")
            .eq("category", "Startup")
            .order("date", desc=True)
        )
        if start_date:
            query = query.gte("date", start_date.isoformat())
        if end_date:
            query = query.lte("date", end_date.isoformat())
        return query.execute().data

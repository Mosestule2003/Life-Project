from __future__ import annotations
from datetime import date
from cfo_engine.models import BudgetLine, BudgetStatus
from cfo_engine.database import SupabaseClient


class BudgetManager:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def get_current_budget(self) -> list[BudgetLine]:
        today = date.today()
        rows = self.db.get_budget(today.year, today.month)
        return [BudgetLine(category=r["category"], budgeted=r["budgeted"], actual=r["actual"]) for r in rows]

    def update_spending(self, category: str, amount: float) -> BudgetLine:
        today = date.today()
        rows = self.db.get_budget(today.year, today.month)
        existing = next((r for r in rows if r["category"] == category), None)

        if existing:
            line = BudgetLine(
                category=category,
                budgeted=existing["budgeted"],
                actual=existing["actual"] + amount,
            )
        else:
            line = BudgetLine(category=category, budgeted=0, actual=amount)

        self.db.upsert_budget(today.year, today.month, line)
        return line

    def set_budget(self, category: str, amount: float) -> BudgetLine:
        today = date.today()
        rows = self.db.get_budget(today.year, today.month)
        existing = next((r for r in rows if r["category"] == category), None)
        actual = existing["actual"] if existing else 0.0
        line = BudgetLine(category=category, budgeted=amount, actual=actual)
        self.db.upsert_budget(today.year, today.month, line)
        return line

    def get_budget_summary(self) -> dict:
        lines = self.get_current_budget()
        total_budgeted = sum(l.budgeted for l in lines)
        total_actual = sum(l.actual for l in lines)
        return {
            "budgeted": total_budgeted,
            "spent": total_actual,
            "remaining": total_budgeted - total_actual,
            "categories": [
                {
                    "category": l.category,
                    "budgeted": l.budgeted,
                    "actual": l.actual,
                    "difference": l.difference,
                    "status": l.status.value,
                }
                for l in lines
            ],
        }

    def get_alerts(self) -> list[str]:
        alerts = []
        for line in self.get_current_budget():
            if line.status == BudgetStatus.RED:
                alerts.append(f"{line.category} budget exceeded: ${line.actual:.2f} / ${line.budgeted:.2f}")
            elif line.status == BudgetStatus.YELLOW:
                pct = (line.actual / line.budgeted * 100) if line.budgeted > 0 else 0
                alerts.append(f"{line.category} budget at {pct:.0f}%: ${line.actual:.2f} / ${line.budgeted:.2f}")
        return alerts

    def get_weekly_budget(self) -> dict:
        today = date.today()
        day_of_month = today.day
        days_in_month = 30
        weekly_fraction = 7 / days_in_month
        lines = self.get_current_budget()
        total_budgeted = sum(l.budgeted for l in lines)
        weekly_budget = total_budgeted * weekly_fraction

        txns = self.db.get_transactions_for_month(today.year, today.month)
        week_start = today.day - today.weekday()
        week_spending = sum(
            t["amount"] for t in txns
            if date.fromisoformat(t["date"]).day >= week_start
        )
        return {
            "weekly_budget": weekly_budget,
            "weekly_spent": week_spending,
            "weekly_remaining": weekly_budget - week_spending,
        }

from __future__ import annotations
from datetime import date
from dateutil.relativedelta import relativedelta
from cfo_engine.models import SavingsGoal
from cfo_engine.database import SupabaseClient


class SavingsManager:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def get_all_goals(self) -> list[SavingsGoal]:
        rows = self.db.get_savings_goals()
        goals = []
        for r in rows:
            g = SavingsGoal(**r)
            g.projected_completion_date = self._project_completion(g)
            goals.append(g)
        return goals

    def get_summary(self) -> dict:
        goals = self.get_all_goals()
        return {
            "goals": [
                {
                    "name": g.name,
                    "target": g.target,
                    "current": g.current,
                    "remaining": g.remaining,
                    "projected_completion": g.projected_completion_date.isoformat() if g.projected_completion_date else None,
                    "progress_pct": round((g.current / g.target * 100) if g.target > 0 else 0, 1),
                }
                for g in goals
            ],
            "total_saved": sum(g.current for g in goals),
            "total_targets": sum(g.target for g in goals),
        }

    def add_to_goal(self, goal_id: str, amount: float) -> SavingsGoal:
        goals = self.db.get_savings_goals()
        goal = next((g for g in goals if g["id"] == goal_id), None)
        if not goal:
            raise ValueError(f"Goal {goal_id} not found")
        new_amount = goal["current"] + amount
        self.db.update_savings_progress(goal_id, new_amount)
        return SavingsGoal(**{**goal, "current": new_amount})

    def weekly_savings_target(self) -> float:
        income_sources = self.db.get_income_sources()
        bills = self.db.get_recurring_bills()
        debts = self.db.get_debts()

        monthly_income = sum(s.get("amount", 0) for s in income_sources)
        monthly_expenses = sum(b.get("amount", 0) for b in bills)
        monthly_debt = sum(d.get("minimum_payment", 0) for d in debts)
        monthly_surplus = monthly_income - monthly_expenses - monthly_debt
        target = monthly_surplus * 0.5
        return round(max(0, target / 4.33), 2)

    def _project_completion(self, goal: SavingsGoal) -> date | None:
        if goal.remaining <= 0:
            return date.today()
        weekly = self.weekly_savings_target()
        if weekly <= 0:
            return None
        weeks_remaining = goal.remaining / weekly
        return date.today() + relativedelta(weeks=int(weeks_remaining))

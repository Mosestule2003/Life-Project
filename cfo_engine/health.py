from __future__ import annotations
from datetime import date
from config.settings import HEALTH_SCORE_WEIGHTS
from cfo_engine.database import SupabaseClient


class FinancialHealthScorer:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def calculate(self) -> dict:
        scores = {
            "budget_adherence": self._budget_adherence_score(),
            "savings_rate": self._savings_rate_score(),
            "debt_ratio": self._debt_ratio_score(),
            "emergency_fund": self._emergency_fund_score(),
            "bill_payments": self._bill_payments_score(),
            "forecast_stability": self._forecast_stability_score(),
        }

        weighted = sum(scores[k] * HEALTH_SCORE_WEIGHTS[k] for k in scores)
        total = round(weighted, 1)

        return {
            "score": total,
            "breakdown": scores,
            "grade": self._grade(total),
        }

    def _budget_adherence_score(self) -> float:
        today = date.today()
        budget = self.db.get_budget(today.year, today.month)
        if not budget:
            return 50.0
        on_track = sum(1 for b in budget if b["actual"] <= b["budgeted"])
        return (on_track / len(budget)) * 100

    def _savings_rate_score(self) -> float:
        income_sources = self.db.get_income_sources()
        monthly_income = sum(s.get("amount", 0) for s in income_sources)
        if monthly_income == 0:
            return 50.0

        goals = self.db.get_savings_goals()
        monthly_savings = sum(g.get("current", 0) for g in goals) / max(1, len(goals))
        rate = monthly_savings / monthly_income
        return min(100, rate * 500)

    def _debt_ratio_score(self) -> float:
        debts = self.db.get_debts()
        total_debt = sum(d.get("balance", 0) for d in debts)
        income_sources = self.db.get_income_sources()
        annual_income = sum(s.get("amount", 0) for s in income_sources) * 12

        if annual_income == 0:
            return 50.0 if total_debt == 0 else 20.0

        ratio = total_debt / annual_income
        if ratio <= 0.1:
            return 100
        if ratio <= 0.3:
            return 80
        if ratio <= 0.5:
            return 60
        if ratio <= 1.0:
            return 40
        return 20

    def _emergency_fund_score(self) -> float:
        goals = self.db.get_savings_goals()
        ef = next((g for g in goals if "emergency" in g.get("name", "").lower()), None)
        if not ef:
            return 30.0
        if ef["target"] == 0:
            return 50.0
        progress = ef["current"] / ef["target"]
        return min(100, progress * 100)

    def _bill_payments_score(self) -> float:
        bills = self.db.get_recurring_bills()
        if not bills:
            return 80.0
        active = [b for b in bills if b.get("status") == "Active"]
        autopay = sum(1 for b in active if b.get("autopay", False))
        return min(100, (autopay / max(1, len(active))) * 100 + 30)

    def _forecast_stability_score(self) -> float:
        income_sources = self.db.get_income_sources()
        bills = self.db.get_recurring_bills()
        debts = self.db.get_debts()

        monthly_in = sum(s.get("amount", 0) for s in income_sources)
        monthly_out = sum(b.get("amount", 0) for b in bills) + sum(d.get("minimum_payment", 0) for d in debts)

        if monthly_in == 0:
            return 30.0
        surplus_ratio = (monthly_in - monthly_out) / monthly_in
        if surplus_ratio >= 0.3:
            return 100
        if surplus_ratio >= 0.15:
            return 80
        if surplus_ratio >= 0.05:
            return 60
        if surplus_ratio >= 0:
            return 40
        return 20

    def _grade(self, score: float) -> str:
        if score >= 90:
            return "A+"
        if score >= 80:
            return "A"
        if score >= 70:
            return "B"
        if score >= 60:
            return "C"
        if score >= 50:
            return "D"
        return "F"

from __future__ import annotations
from datetime import date, timedelta
from cfo_engine.database import SupabaseClient
from cfo_engine.models import Forecast


class ForecastEngine:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def _monthly_income(self) -> float:
        sources = self.db.get_income_sources()
        total = 0.0
        for s in sources:
            freq = s.get("frequency", "Monthly")
            amt = s.get("amount", 0)
            if freq == "Weekly":
                total += amt * 4.33
            elif freq == "Bi-Weekly":
                total += amt * 2.17
            elif freq == "Monthly":
                total += amt
            elif freq == "One-Time":
                pass
            else:
                total += amt
        return total

    def _monthly_expenses(self) -> float:
        bills = self.db.get_recurring_bills()
        return sum(b.get("amount", 0) for b in bills)

    def _monthly_debt_payments(self) -> float:
        debts = self.db.get_debts()
        return sum(d.get("minimum_payment", 0) for d in debts)

    def _total_cash(self) -> float:
        accounts = self.db.get_accounts()
        return sum(
            a.get("current_balance", 0)
            for a in accounts
            if a.get("account_type") in ("Checking", "Savings", "Cash")
        )

    def _total_debt(self) -> float:
        debts = self.db.get_debts()
        return sum(d.get("balance", 0) for d in debts)

    def _total_savings(self) -> float:
        goals = self.db.get_savings_goals()
        return sum(g.get("current", 0) for g in goals)

    def forecast_period(self, days: int) -> Forecast:
        months = days / 30.0
        monthly_income = self._monthly_income()
        monthly_expenses = self._monthly_expenses()
        monthly_debt = self._monthly_debt_payments()
        total_monthly_out = monthly_expenses + monthly_debt

        expected_income = monthly_income * months
        expected_expenses = total_monthly_out * months
        expected_savings = (monthly_income - total_monthly_out) * months

        cash = self._total_cash()
        debt = self._total_debt()
        savings = self._total_savings()

        if days <= 7:
            period = "7 Days"
        elif days <= 30:
            period = "30 Days"
        elif days <= 90:
            period = "90 Days"
        else:
            period = "1 Year"

        return Forecast(
            period=period,
            expected_income=round(expected_income, 2),
            expected_expenses=round(expected_expenses, 2),
            expected_savings=round(expected_savings, 2),
            cash_position=round(cash + expected_income - expected_expenses, 2),
            debt_position=round(debt - (monthly_debt * months), 2),
            savings_position=round(savings + max(0, expected_savings), 2),
        )

    def all_forecasts(self) -> dict[str, Forecast]:
        return {
            "7_days": self.forecast_period(7),
            "30_days": self.forecast_period(30),
            "90_days": self.forecast_period(90),
            "1_year": self.forecast_period(365),
        }

    def can_afford(self, amount: float, timeframe_days: int = 30) -> dict:
        forecast = self.forecast_period(timeframe_days)
        remaining_cash = forecast.cash_position - amount
        monthly_income = self._monthly_income()
        monthly_out = self._monthly_expenses() + self._monthly_debt_payments()
        monthly_surplus = monthly_income - monthly_out

        affordable = remaining_cash > 0 and remaining_cash > (monthly_out * 0.5)
        impact_on_savings = amount / monthly_surplus if monthly_surplus > 0 else float("inf")

        return {
            "affordable": affordable,
            "remaining_cash_after": round(remaining_cash, 2),
            "months_of_savings_impact": round(impact_on_savings, 1),
            "recommendation": (
                "This purchase fits your budget."
                if affordable
                else "This purchase would strain your finances. Consider waiting."
            ),
        }

    def scenario(self, changes: dict) -> dict:
        monthly_income = self._monthly_income() + changes.get("income_change", 0)
        monthly_expenses = self._monthly_expenses() + changes.get("expense_change", 0)
        monthly_debt = self._monthly_debt_payments()
        cash = self._total_cash()

        surplus = monthly_income - monthly_expenses - monthly_debt
        months_until_broke = cash / abs(surplus) if surplus < 0 else float("inf")

        return {
            "new_monthly_surplus": round(surplus, 2),
            "months_until_cash_depleted": round(months_until_broke, 1) if surplus < 0 else "N/A",
            "annual_impact": round(surplus * 12, 2),
            "viable": surplus > 0,
        }

from __future__ import annotations
from datetime import date
from cfo_engine.models import FinancialDecision, BudgetStatus
from cfo_engine.database import SupabaseClient


class DecisionEngine:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def evaluate_purchase(self, item: str, amount: float) -> dict:
        from cfo_engine.forecasting import ForecastEngine
        from cfo_engine.budget import BudgetManager

        forecast = ForecastEngine(self.db)
        budget = BudgetManager(self.db)

        affordability = forecast.can_afford(amount)
        budget_summary = budget.get_budget_summary()

        decision = FinancialDecision(
            recommendation="Approved" if affordability["affordable"] else "Not Recommended",
            reason=affordability["recommendation"],
            category="Purchase Approval",
            impact=f"${amount:.2f} — {item}",
        )
        self.db.add_decision(decision)

        return {
            "item": item,
            "amount": amount,
            "approved": affordability["affordable"],
            "reason": affordability["recommendation"],
            "cash_after": affordability["remaining_cash_after"],
            "savings_impact_months": affordability["months_of_savings_impact"],
            "budget_remaining": budget_summary["remaining"],
        }

    def generate_recommendations(self) -> list[FinancialDecision]:
        from cfo_engine.budget import BudgetManager
        from cfo_engine.debt import DebtManager
        from cfo_engine.savings import SavingsManager

        recommendations = []
        budget = BudgetManager(self.db)
        debt = DebtManager(self.db)
        savings = SavingsManager(self.db)

        for alert in budget.get_alerts():
            cat = alert.split(" budget")[0] if " budget" in alert else "Budget"
            rec = FinancialDecision(
                recommendation=f"Reduce {cat} spending",
                reason=alert,
                category="Budget",
            )
            recommendations.append(rec)

        debts = debt.get_all_debts()
        high_interest = [d for d in debts if d.interest_rate > 15]
        if high_interest:
            names = ", ".join(d.name for d in high_interest)
            rec = FinancialDecision(
                recommendation=f"Prioritize paying off: {names}",
                reason=f"High interest rates (>{15}%) costing you money",
                category="Debt",
            )
            recommendations.append(rec)

        goals = savings.get_all_goals()
        for g in goals:
            if g.target > 0 and g.current / g.target < 0.25:
                rec = FinancialDecision(
                    recommendation=f"Increase contributions to {g.name}",
                    reason=f"Only {g.current/g.target*100:.0f}% of target reached",
                    category="Savings",
                )
                recommendations.append(rec)

        for rec in recommendations:
            self.db.add_decision(rec)

        return recommendations

    def debt_vs_savings(self) -> dict:
        from cfo_engine.debt import DebtManager
        from cfo_engine.savings import SavingsManager

        debts = DebtManager(self.db).get_all_debts()
        goals = SavingsManager(self.db).get_all_goals()

        avg_interest = (
            sum(d.interest_rate for d in debts) / len(debts) if debts else 0
        )
        has_emergency = any("emergency" in g.name.lower() for g in goals)
        emergency_funded = any(
            g.current >= g.target * 0.5
            for g in goals
            if "emergency" in g.name.lower()
        )

        if not has_emergency or not emergency_funded:
            strategy = "Build emergency fund first (at least 50% of target), then attack debt."
        elif avg_interest > 10:
            strategy = "Focus on debt repayment. High interest rates are costing more than savings would earn."
        else:
            strategy = "Split surplus 50/50 between debt and savings."

        return {
            "avg_debt_interest": round(avg_interest, 1),
            "has_emergency_fund": has_emergency,
            "emergency_funded": emergency_funded,
            "strategy": strategy,
        }

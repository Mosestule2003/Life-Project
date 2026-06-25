from __future__ import annotations
import math
from datetime import date
from dateutil.relativedelta import relativedelta
from cfo_engine.models import DebtAccount
from cfo_engine.database import SupabaseClient


class DebtManager:
    def __init__(self, db: SupabaseClient):
        self.db = db

    def get_all_debts(self) -> list[DebtAccount]:
        rows = self.db.get_debts()
        debts = []
        for r in rows:
            d = DebtAccount(**r)
            d.recommended_payment = self._recommended_payment(d)
            d.payoff_date = self._payoff_date(d, d.recommended_payment)
            d.total_interest_cost = self._total_interest(d, d.recommended_payment)
            debts.append(d)
        return debts

    def get_summary(self) -> dict:
        debts = self.get_all_debts()
        total_balance = sum(d.balance for d in debts)
        total_min = sum(d.minimum_payment for d in debts)
        total_recommended = sum(d.recommended_payment for d in debts)
        latest_payoff = max((d.payoff_date for d in debts if d.payoff_date), default=None)

        return {
            "total_debt": total_balance,
            "monthly_minimum": total_min,
            "monthly_recommended": total_recommended,
            "debt_free_date": latest_payoff.isoformat() if latest_payoff else None,
            "debts": [d.model_dump(mode="json") for d in debts],
        }

    def _recommended_payment(self, debt: DebtAccount) -> float:
        if debt.balance <= 0:
            return 0
        monthly_rate = debt.interest_rate / 100 / 12
        if monthly_rate == 0:
            return max(debt.minimum_payment, debt.balance / 12)
        # aim for 2-year payoff if possible
        target_months = 24
        try:
            payment = debt.balance * (monthly_rate * (1 + monthly_rate) ** target_months) / (
                (1 + monthly_rate) ** target_months - 1
            )
        except (ZeroDivisionError, OverflowError):
            payment = debt.minimum_payment * 2
        return round(max(payment, debt.minimum_payment), 2)

    def _payoff_date(self, debt: DebtAccount, payment: float) -> date | None:
        if debt.balance <= 0 or payment <= 0:
            return None
        monthly_rate = debt.interest_rate / 100 / 12
        if monthly_rate == 0:
            months = math.ceil(debt.balance / payment)
        else:
            if payment <= debt.balance * monthly_rate:
                return None
            months = math.ceil(
                -math.log(1 - (debt.balance * monthly_rate / payment)) / math.log(1 + monthly_rate)
            )
        return date.today() + relativedelta(months=months)

    def _total_interest(self, debt: DebtAccount, payment: float) -> float:
        if debt.balance <= 0 or payment <= 0:
            return 0
        monthly_rate = debt.interest_rate / 100 / 12
        balance = debt.balance
        total_paid = 0
        while balance > 0 and total_paid < debt.balance * 5:
            interest = balance * monthly_rate
            principal = min(payment - interest, balance)
            if principal <= 0:
                break
            balance -= principal
            total_paid += payment
        return round(total_paid - debt.balance, 2)

    def avalanche_strategy(self) -> list[dict]:
        debts = self.get_all_debts()
        return [
            {"name": d.name, "balance": d.balance, "rate": d.interest_rate, "priority": i + 1}
            for i, d in enumerate(sorted(debts, key=lambda x: x.interest_rate, reverse=True))
        ]

    def snowball_strategy(self) -> list[dict]:
        debts = self.get_all_debts()
        return [
            {"name": d.name, "balance": d.balance, "rate": d.interest_rate, "priority": i + 1}
            for i, d in enumerate(sorted(debts, key=lambda x: x.balance))
        ]

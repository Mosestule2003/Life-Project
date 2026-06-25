from __future__ import annotations
from datetime import date
import json
from cfo_engine.database import SupabaseClient
from cfo_engine.categorizer import TransactionCategorizer
from cfo_engine.budget import BudgetManager
from cfo_engine.forecasting import ForecastEngine
from cfo_engine.health import FinancialHealthScorer
from cfo_engine.debt import DebtManager
from cfo_engine.savings import SavingsManager
from cfo_engine.decisions import DecisionEngine
from cfo_engine.sheets import GoogleSheetsSync
from cfo_engine.ai_router import AIRouter
from cfo_engine.models import Transaction, TransactionSource


class CFOEngine:
    def __init__(self):
        self.db = SupabaseClient()
        self.categorizer = TransactionCategorizer()
        self.budget = BudgetManager(self.db)
        self.forecast = ForecastEngine(self.db)
        self.health = FinancialHealthScorer(self.db)
        self.debt = DebtManager(self.db)
        self.savings = SavingsManager(self.db)
        self.decisions = DecisionEngine(self.db)
        self.ai = AIRouter()
        try:
            self.sheets = GoogleSheetsSync()
        except Exception:
            self.sheets = None

    def record_expense(self, amount: float, merchant: str, account: str = "TD Checking",
                       notes: str = "", source: str = "Manual") -> dict:
        category, subcategory = self.categorizer.categorize(merchant, notes)

        txn = Transaction(
            date=date.today(),
            merchant=merchant,
            category=category,
            subcategory=subcategory,
            amount=amount,
            account=account,
            notes=notes,
            source=TransactionSource(source),
        )
        self.db.add_transaction(txn)

        budget_line = self.budget.update_spending(category, amount)
        weekly = self.budget.get_weekly_budget()
        forecast = self.forecast.forecast_period(30)
        savings_impact = self._savings_impact(amount)

        self.sync_all()

        return {
            "status": "Expense recorded",
            "transaction": txn.model_dump(mode="json"),
            "budget": {
                "category": category,
                "spent": budget_line.actual,
                "budgeted": budget_line.budgeted,
                "status": budget_line.status.value,
            },
            "weekly": {
                "spent": weekly["weekly_spent"],
                "budget": weekly["weekly_budget"],
            },
            "forecast": forecast.period,
            "forecast_status": "On Track" if forecast.expected_savings > 0 else "Over Budget",
            "savings_impact": savings_impact,
        }

    def can_i_buy(self, item: str, amount: float) -> dict:
        result = self.decisions.evaluate_purchase(item, amount)
        self.sync_all()
        return result

    def get_snapshot(self) -> dict:
        health = self.health.calculate()
        budget_summary = self.budget.get_budget_summary()
        debt_summary = self.debt.get_summary()
        savings_summary = self.savings.get_summary()
        forecasts = self.forecast.all_forecasts()
        alerts = self.budget.get_alerts()

        bills = self.db.get_recurring_bills()
        today = date.today()
        for b in bills:
            due_day = b.get("due_date", 0)
            if 0 < due_day - today.day <= 3:
                alerts.append(f"{b['name']} due in {due_day - today.day} days")

        accounts = self.db.get_accounts()
        total_cash = sum(
            a.get("current_balance", 0)
            for a in accounts
            if a.get("account_type") in ("Checking", "Savings", "Cash")
        )

        return {
            "health_score": health["score"],
            "grade": health["grade"],
            "health_breakdown": health["breakdown"],
            "total_cash": total_cash,
            "total_debt": debt_summary["total_debt"],
            "monthly_debt_payments": debt_summary["monthly_minimum"],
            "debt_free_date": debt_summary["debt_free_date"],
            "budget_total": budget_summary["budgeted"],
            "budget_spent": budget_summary["spent"],
            "budget_remaining": budget_summary["remaining"],
            "budget_categories": budget_summary["categories"],
            "savings_goals": savings_summary["goals"],
            "total_saved": savings_summary["total_saved"],
            "forecasts": {k: v.model_dump() for k, v in forecasts.items()},
            "alerts": alerts,
            "debts": debt_summary["debts"],
        }

    def process_message(self, message: str, attachment_base64: str = "",
                        attachment_type: str = "image") -> dict:
        """Main entry point — routes message through the right AI model."""
        has_attachment = bool(attachment_base64)
        snapshot = self.get_snapshot()
        context = json.dumps(snapshot, indent=2, default=str)

        tier, ai_response = self.ai.route(
            message, context, has_attachment, attachment_base64, attachment_type
        )

        if has_attachment and tier == "ocr":
            try:
                extracted = json.loads(ai_response)
                if "amount" in extracted and "merchant" in extracted:
                    result = self.record_expense(
                        amount=extracted["amount"],
                        merchant=extracted["merchant"],
                        source="Screenshot" if attachment_type == "image" else "PDF",
                    )
                    return {"tier": tier, "extracted": extracted, "recorded": result}
            except (json.JSONDecodeError, KeyError):
                pass
            return {"tier": tier, "response": ai_response}

        return {"tier": tier, "response": ai_response}

    def cfo_ask(self, question: str) -> str:
        """Force a question through the CFO model (Nemotron Ultra)."""
        snapshot = self.get_snapshot()
        context = json.dumps(snapshot, indent=2, default=str)
        return self.ai.cfo_analyze(question, context)

    def process_receipt(self, image_base64: str) -> dict:
        """Process a receipt image through OCR (Gemma 4)."""
        extracted = self.ai.ocr_extract(image_base64, "image")
        if "amount" in extracted and "merchant" in extracted:
            result = self.record_expense(
                amount=extracted["amount"],
                merchant=extracted["merchant"],
                source="Screenshot",
            )
            return {"extracted": extracted, "recorded": result}
        return {"extracted": extracted, "error": "Could not extract amount/merchant"}

    def sync_all(self):
        if not self.sheets:
            return
        try:
            snapshot = self.get_snapshot()
            self.sheets.sync_dashboard(snapshot)
            self.sheets.sync_transactions(self.db.get_transactions(limit=1000))
            self.sheets.sync_accounts(self.db.get_accounts())
            self.sheets.sync_budget(snapshot["budget_categories"])
            self.sheets.sync_debts(snapshot["debts"])
            self.sheets.sync_income(self.db.get_income_sources())
            self.sheets.sync_bills(self.db.get_recurring_bills())
            self.sheets.sync_savings(snapshot["savings_goals"])
            self.sheets.sync_startup(self.db.get_startup_expenses())
            self.sheets.sync_forecasts(snapshot["forecasts"])
            self.sheets.sync_decisions(self.db.get_decisions())
        except Exception as e:
            print(f"Google Sheets sync error: {e}")

    def get_weekly_summary(self) -> dict:
        weekly = self.budget.get_weekly_budget()
        debt_summary = self.debt.get_summary()
        savings_target = self.savings.weekly_savings_target()
        return {
            "weekly_budget": weekly["weekly_budget"],
            "weekly_spent": weekly["weekly_spent"],
            "weekly_remaining": weekly["weekly_remaining"],
            "weekly_savings_target": savings_target,
            "debt_payments_due": debt_summary["monthly_minimum"],
        }

    def get_startup_summary(self, month: int = None, year: int = None) -> dict:
        today = date.today()
        m = month or today.month
        y = year or today.year
        start = date(y, m, 1)
        end = date(y, m + 1, 1) if m < 12 else date(y + 1, 1, 1)
        expenses = self.db.get_startup_expenses(start, end)
        by_subcategory = {}
        for e in expenses:
            sub = e.get("subcategory", "Other")
            by_subcategory[sub] = by_subcategory.get(sub, 0) + e.get("amount", 0)
        return {
            "month": f"{y}-{m:02d}",
            "total": sum(e.get("amount", 0) for e in expenses),
            "by_category": by_subcategory,
            "transactions": expenses,
        }

    def get_recommendations(self) -> list[dict]:
        recs = self.decisions.generate_recommendations()
        return [r.model_dump(mode="json") for r in recs]

    def scenario_analysis(self, changes: dict) -> dict:
        return self.forecast.scenario(changes)

    def _savings_impact(self, amount: float) -> str:
        weekly_target = self.savings.weekly_savings_target()
        if weekly_target <= 0:
            return "No savings target set"
        if amount < weekly_target * 0.1:
            return "None"
        if amount < weekly_target * 0.5:
            return "Minor"
        return "Significant"

from __future__ import annotations
from datetime import date
import gspread
from google.oauth2.service_account import Credentials
from config.settings import GOOGLE_SHEETS_CREDENTIALS_FILE, GOOGLE_SHEET_ID


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

TAB_NAMES = [
    "Executive Dashboard",
    "Transactions",
    "Accounts",
    "Monthly Budget",
    "Debt Manager",
    "Income",
    "Recurring Bills",
    "Savings Goals",
    "Startup Expenses",
    "Forecasting Engine",
    "Financial Decisions",
]


class GoogleSheetsSync:
    def __init__(self):
        creds = Credentials.from_service_account_file(GOOGLE_SHEETS_CREDENTIALS_FILE, scopes=SCOPES)
        self.gc = gspread.authorize(creds)
        self.spreadsheet = self.gc.open_by_key(GOOGLE_SHEET_ID)

    def _get_or_create_sheet(self, name: str) -> gspread.Worksheet:
        try:
            return self.spreadsheet.worksheet(name)
        except gspread.WorksheetNotFound:
            return self.spreadsheet.add_worksheet(title=name, rows=1000, cols=20)

    def setup_all_tabs(self):
        for name in TAB_NAMES:
            self._get_or_create_sheet(name)

    # --- TAB 1: Executive Dashboard ---

    def sync_dashboard(self, snapshot: dict):
        ws = self._get_or_create_sheet("Executive Dashboard")
        ws.clear()

        data = [
            ["PERSONAL CFO — EXECUTIVE DASHBOARD", "", "", ""],
            ["Updated", date.today().isoformat(), "", ""],
            ["", "", "", ""],
            ["FINANCIAL HEALTH SCORE", "", "", ""],
            ["Score", f"{snapshot.get('health_score', 0):.0f} / 100", "", ""],
            ["Grade", snapshot.get("grade", "N/A"), "", ""],
            ["", "", "", ""],
            ["CASH POSITION", "", "", ""],
            ["Total Available", f"${snapshot.get('total_cash', 0):,.2f}", "", ""],
            ["", "", "", ""],
            ["DEBT SUMMARY", "", "", ""],
            ["Total Debt", f"${snapshot.get('total_debt', 0):,.2f}", "", ""],
            ["Monthly Payments", f"${snapshot.get('monthly_debt_payments', 0):,.2f}", "", ""],
            ["Debt-Free Date", snapshot.get("debt_free_date", "N/A"), "", ""],
            ["", "", "", ""],
            ["BUDGET SUMMARY", "", "", ""],
            ["Budgeted", f"${snapshot.get('budget_total', 0):,.2f}", "", ""],
            ["Spent", f"${snapshot.get('budget_spent', 0):,.2f}", "", ""],
            ["Remaining", f"${snapshot.get('budget_remaining', 0):,.2f}", "", ""],
            ["", "", "", ""],
        ]

        savings = snapshot.get("savings_goals", [])
        if savings:
            data.append(["SAVINGS GOALS", "", "", ""])
            for g in savings:
                data.append([g["name"], f"${g['current']:,.2f}", f"/ ${g['target']:,.2f}", f"{g['progress_pct']:.0f}%"])
            data.append(["", "", "", ""])

        forecasts = snapshot.get("forecasts", {})
        if forecasts:
            data.append(["FORECAST SUMMARY", "", "", ""])
            for key, f in forecasts.items():
                data.append([f["period"], f"Cash: ${f['cash_position']:,.2f}", f"Debt: ${f['debt_position']:,.2f}", ""])
            data.append(["", "", "", ""])

        alerts = snapshot.get("alerts", [])
        if alerts:
            data.append(["ALERTS", "", "", ""])
            for a in alerts:
                data.append([a, "", "", ""])

        ws.update(range_name="A1", values=data)

    # --- TAB 2: Transactions ---

    def sync_transactions(self, transactions: list[dict]):
        ws = self._get_or_create_sheet("Transactions")
        ws.clear()

        headers = ["Transaction ID", "Date", "Merchant", "Category", "Subcategory", "Amount", "Account", "Payment Method", "Notes", "Source", "Created At"]
        rows = [headers]
        for t in transactions:
            rows.append([
                t.get("id", ""),
                t.get("date", ""),
                t.get("merchant", ""),
                t.get("category", ""),
                t.get("subcategory", ""),
                t.get("amount", 0),
                t.get("account", ""),
                t.get("payment_method", ""),
                t.get("notes", ""),
                t.get("source", ""),
                t.get("created_at", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 3: Accounts ---

    def sync_accounts(self, accounts: list[dict]):
        ws = self._get_or_create_sheet("Accounts")
        ws.clear()
        headers = ["Account Name", "Institution", "Type", "Current Balance", "Last Updated"]
        rows = [headers]
        for a in accounts:
            rows.append([
                a.get("name", ""),
                a.get("institution", ""),
                a.get("account_type", ""),
                a.get("current_balance", 0),
                a.get("last_updated", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 4: Monthly Budget ---

    def sync_budget(self, budget_lines: list[dict]):
        ws = self._get_or_create_sheet("Monthly Budget")
        ws.clear()
        headers = ["Category", "Budget", "Actual", "Difference", "Status"]
        rows = [headers]
        for b in budget_lines:
            rows.append([
                b.get("category", ""),
                b.get("budgeted", 0),
                b.get("actual", 0),
                b.get("difference", 0),
                b.get("status", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 5: Debt Manager ---

    def sync_debts(self, debts: list[dict]):
        ws = self._get_or_create_sheet("Debt Manager")
        ws.clear()
        headers = ["Name", "Type", "Balance", "Interest Rate", "Min Payment", "Recommended Payment", "Payoff Date", "Total Interest Cost"]
        rows = [headers]
        for d in debts:
            rows.append([
                d.get("name", ""),
                d.get("debt_type", ""),
                d.get("balance", 0),
                f"{d.get('interest_rate', 0)}%",
                d.get("minimum_payment", 0),
                d.get("recommended_payment", 0),
                d.get("payoff_date", ""),
                d.get("total_interest_cost", 0),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 6: Income ---

    def sync_income(self, sources: list[dict]):
        ws = self._get_or_create_sheet("Income")
        ws.clear()
        headers = ["Source", "Type", "Amount", "Frequency", "Expected Date"]
        rows = [headers]
        for s in sources:
            rows.append([
                s.get("source", ""),
                s.get("income_type", ""),
                s.get("amount", 0),
                s.get("frequency", ""),
                s.get("expected_date", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 7: Recurring Bills ---

    def sync_bills(self, bills: list[dict]):
        ws = self._get_or_create_sheet("Recurring Bills")
        ws.clear()
        headers = ["Name", "Amount", "Due Date (Day)", "Category", "Status", "Autopay"]
        rows = [headers]
        for b in bills:
            rows.append([
                b.get("name", ""),
                b.get("amount", 0),
                b.get("due_date", ""),
                b.get("category", ""),
                b.get("status", ""),
                "Yes" if b.get("autopay") else "No",
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 8: Savings Goals ---

    def sync_savings(self, goals: list[dict]):
        ws = self._get_or_create_sheet("Savings Goals")
        ws.clear()
        headers = ["Goal", "Target", "Current", "Remaining", "Progress %", "Projected Completion"]
        rows = [headers]
        for g in goals:
            rows.append([
                g.get("name", ""),
                g.get("target", 0),
                g.get("current", 0),
                g.get("remaining", 0),
                f"{g.get('progress_pct', 0):.0f}%",
                g.get("projected_completion", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 9: Startup Expenses ---

    def sync_startup(self, expenses: list[dict]):
        ws = self._get_or_create_sheet("Startup Expenses")
        ws.clear()
        headers = ["Date", "Merchant", "Subcategory", "Amount", "Notes"]
        rows = [headers]
        for e in expenses:
            rows.append([
                e.get("date", ""),
                e.get("merchant", ""),
                e.get("subcategory", ""),
                e.get("amount", 0),
                e.get("notes", ""),
            ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 10: Forecasting Engine ---

    def sync_forecasts(self, forecasts: dict):
        ws = self._get_or_create_sheet("Forecasting Engine")
        ws.clear()
        rows = [["Period", "Expected Income", "Expected Expenses", "Expected Savings", "Cash Position", "Debt Position", "Savings Position"]]
        for key, f in forecasts.items():
            if isinstance(f, dict):
                rows.append([
                    f.get("period", key),
                    f.get("expected_income", 0),
                    f.get("expected_expenses", 0),
                    f.get("expected_savings", 0),
                    f.get("cash_position", 0),
                    f.get("debt_position", 0),
                    f.get("savings_position", 0),
                ])
        ws.update(range_name="A1", values=rows)

    # --- TAB 11: Financial Decisions ---

    def sync_decisions(self, decisions: list[dict]):
        ws = self._get_or_create_sheet("Financial Decisions")
        ws.clear()
        headers = ["Date", "Recommendation", "Reason", "Category", "Impact", "Status"]
        rows = [headers]
        for d in decisions:
            rows.append([
                d.get("date", ""),
                d.get("recommendation", ""),
                d.get("reason", ""),
                d.get("category", ""),
                d.get("impact", ""),
                d.get("status", ""),
            ])
        ws.update(range_name="A1", values=rows)

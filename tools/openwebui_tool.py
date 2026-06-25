"""
Open WebUI Tool — Personal CFO Engine with Multi-Model Routing

Model Routing:
  Tier 1 (CFO):  Nemotron 3 Ultra  — forecasting, debt strategy, purchase approval, scenarios
  Tier 2 (Chat): Qwen3 Next 80B   — expense recording, budget queries, daily questions
  Tier 3 (OCR):  Gemma 4 31B      — receipts, PDFs, bank statements, screenshots
  Tier 4 (Dev):  Laguna M.1       — internal code generation

Deploy as an Open WebUI Function/Tool.
"""

import json
import re
import base64
from cfo_engine.engine import CFOEngine


class Tools:
    def __init__(self):
        self.cfo = CFOEngine()

    class Valves:
        pass

    def personal_cfo(self, message: str, image: str = "") -> str:
        """Process a financial message through the CFO Engine with intelligent model routing.

        :param message: The user's financial message or question.
        :param image: Optional base64-encoded image (receipt, statement, screenshot).
        :return: CFO Engine response with financial data and recommendations.
        """
        message_lower = message.lower().strip()

        # --- OCR Path: attachment provided ---
        if image:
            return self._handle_ocr(image, message)

        # --- Expense recording (handled locally + Qwen3 chat) ---
        if self._is_expense(message_lower):
            return self._handle_expense(message)

        # --- CFO-tier questions (routed to Nemotron Ultra) ---
        if self._is_cfo_question(message_lower):
            return self._handle_cfo(message)

        # --- Quick data lookups (handled locally, no AI needed) ---
        if self._is_weekly_check(message_lower):
            return self._handle_weekly()
        if self._is_debt_check(message_lower):
            return self._handle_debt()
        if self._is_startup_check(message_lower):
            return self._handle_startup()
        if self._is_snapshot(message_lower):
            return self._handle_snapshot()

        # --- Everything else: Qwen3 chat with financial context ---
        return self._handle_chat(message)

    # --- Routing logic ---

    def _is_expense(self, msg: str) -> bool:
        patterns = [r"i spent", r"i paid", r"bought", r"purchase[d]?", r"record.*expense", r"add.*expense"]
        return any(re.search(p, msg) for p in patterns)

    def _is_cfo_question(self, msg: str) -> bool:
        triggers = [
            "can i buy", "can i afford", "should i buy", "should i pay",
            "forecast", "scenario", "what if", "debt strategy", "debt first or save",
            "how much should i save", "when will i", "cut spending",
            "recommend", "financial plan", "net worth", "pay off",
            "cash flow", "runway", "cost reduction", "optimize",
            "what should i cut", "how do i", "plan", "strategy",
        ]
        return any(t in msg for t in triggers)

    def _is_weekly_check(self, msg: str) -> bool:
        return any(k in msg for k in ["this week", "weekly", "week budget", "spend this week"])

    def _is_debt_check(self, msg: str) -> bool:
        return any(k in msg for k in ["debt", "owe", "credit card", "loan"])

    def _is_startup_check(self, msg: str) -> bool:
        return any(k in msg for k in ["rezlv", "startup", "business expense"])

    def _is_snapshot(self, msg: str) -> bool:
        return any(k in msg for k in ["snapshot", "overview", "summary", "finances", "dashboard", "status", "show me"])

    # --- Handlers ---

    def _handle_ocr(self, image_b64: str, message: str) -> str:
        result = self.cfo.process_receipt(image_b64)
        if "recorded" in result:
            r = result["recorded"]
            b = r["budget"]
            return (
                f"Receipt processed (Gemma 4 OCR)\n\n"
                f"Merchant: {result['extracted'].get('merchant', 'Unknown')}\n"
                f"Amount: ${result['extracted'].get('amount', 0):.2f}\n"
                f"Date: {result['extracted'].get('date', 'Today')}\n\n"
                f"Expense recorded.\n"
                f"{b['category']} Budget: ${b['spent']:.2f} / ${b['budgeted']:.2f}\n"
                f"Status: {b['status']}"
            )
        return f"Receipt scanned (Gemma 4 OCR)\n\nExtracted data:\n{json.dumps(result['extracted'], indent=2)}\n\nCould not auto-record. Please confirm details."

    def _handle_expense(self, msg: str) -> str:
        amount = self._extract_amount(msg)
        merchant = self._extract_merchant(msg)
        if amount <= 0:
            return "I couldn't detect an amount. Please specify, e.g., 'I spent $17 at Starbucks.'"

        result = self.cfo.record_expense(amount, merchant)
        b = result["budget"]
        w = result["weekly"]

        return (
            f"Expense recorded.\n\n"
            f"{b['category']} Budget:\n${b['spent']:.2f} / ${b['budgeted']:.2f}\n\n"
            f"Weekly Spending:\n${w['spent']:.2f} / ${w['budget']:.2f}\n\n"
            f"Monthly Forecast:\n{result['forecast_status']}\n\n"
            f"Savings Goal Impact:\n{result['savings_impact']}"
        )

    def _handle_cfo(self, msg: str) -> str:
        response = self.cfo.cfo_ask(msg)
        return f"CFO Analysis (Nemotron Ultra)\n\n{response}"

    def _handle_chat(self, msg: str) -> str:
        result = self.cfo.process_message(msg)
        tier = result["tier"]
        model_label = {"cfo": "Nemotron Ultra", "chat": "Qwen3", "ocr": "Gemma 4"}.get(tier, tier)
        return f"{result['response']}\n\n— {model_label}"

    def _handle_weekly(self) -> str:
        w = self.cfo.get_weekly_summary()
        return (
            f"Weekly Summary\n\n"
            f"Budget: ${w['weekly_budget']:.2f}\n"
            f"Spent: ${w['weekly_spent']:.2f}\n"
            f"Remaining: ${w['weekly_remaining']:.2f}\n\n"
            f"Savings Target: ${w['weekly_savings_target']:.2f}/week"
        )

    def _handle_debt(self) -> str:
        summary = self.cfo.debt.get_summary()
        lines = [
            f"Debt Summary\n",
            f"Total Debt: ${summary['total_debt']:,.2f}",
            f"Monthly Minimum: ${summary['monthly_minimum']:,.2f}",
            f"Recommended Monthly: ${summary['monthly_recommended']:,.2f}",
            f"Debt-Free Date: {summary['debt_free_date'] or 'N/A'}\n",
        ]
        for d in summary["debts"]:
            lines.append(f"  {d['name']}: ${d['balance']:,.2f} @ {d['interest_rate']}%")
        return "\n".join(lines)

    def _handle_startup(self) -> str:
        s = self.cfo.get_startup_summary()
        lines = [f"Startup Expenses — {s['month']}\n", f"Total: ${s['total']:,.2f}\n"]
        for cat, amt in s["by_category"].items():
            lines.append(f"  {cat}: ${amt:,.2f}")
        return "\n".join(lines)

    def _handle_snapshot(self) -> str:
        s = self.cfo.get_snapshot()
        lines = [
            f"Financial Overview\n",
            f"Health Score: {s['health_score']:.0f}/100 ({s['grade']})\n",
            f"Cash: ${s['total_cash']:,.2f}",
            f"Debt: ${s['total_debt']:,.2f}",
            f"Saved: ${s['total_saved']:,.2f}\n",
            f"Budget: ${s['budget_spent']:,.2f} / ${s['budget_total']:,.2f} (${s['budget_remaining']:,.2f} remaining)\n",
        ]
        if s["alerts"]:
            lines.append("Alerts:")
            for a in s["alerts"]:
                lines.append(f"  {a}")
        return "\n".join(lines)

    def _extract_amount(self, msg: str) -> float:
        match = re.search(r'\$?([\d,]+\.?\d*)', msg)
        return float(match.group(1).replace(",", "")) if match else 0.0

    def _extract_merchant(self, msg: str) -> str:
        for p in [r"at (.+?)(?:\.|$)", r"from (.+?)(?:\.|$)", r"to (.+?)(?:\.|$)"]:
            match = re.search(p, msg, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return "Unknown"

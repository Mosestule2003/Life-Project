"""
CFO Engine API Server

The server EXECUTES financial actions first (writes to Supabase, updates budgets,
records expenses), then uses AI to provide intelligent commentary on the results.

The AI models never touch the database — the Python CFO Engine does all writes,
then feeds the results to AI for formatting and recommendations.
"""

import json
import re
import time
import uuid
from datetime import date, datetime
from fastapi import FastAPI, Request
from cfo_engine.engine import CFOEngine
from cfo_engine.ai_router import AIRouter
from cfo_engine.models import Transaction, TransactionSource, Account, IncomeSource, RecurringBill, SavingsGoal, DebtAccount

app = FastAPI(title="Personal CFO Engine")
cfo = CFOEngine()
ai = AIRouter()


@app.get("/v1/models")
async def list_models():
    return {
        "object": "list",
        "data": [{
            "id": "personal-cfo",
            "object": "model",
            "created": int(time.time()),
            "owned_by": "cfo-engine",
        }],
    }


def extract_amount(text):
    match = re.search(r'\$?([\d,]+\.?\d*)', text)
    return float(match.group(1).replace(",", "")) if match else None


def extract_merchant(text):
    for p in [r"at (.+?)(?:\.|,|$)", r"from (.+?)(?:\.|,|$)", r"to (.+?)(?:\.|,|$)"]:
        match = re.search(p, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def route_and_execute(user_message, image_data=""):
    """
    Step 1: Execute the action (write to Supabase)
    Step 2: Get AI commentary on the result
    """
    msg = user_message.lower().strip()
    result_data = None
    action_taken = None

    # --- OCR: receipt/image uploaded ---
    if image_data:
        try:
            result_data = cfo.process_receipt(image_data)
            action_taken = "ocr_receipt"
        except Exception as e:
            return f"Failed to process image: {e}"

    # --- RECORD EXPENSE ---
    elif re.search(r"(i spent|i paid|bought|purchase[d]?|record.*expense|add.*expense|spent \$)", msg):
        amount = extract_amount(user_message)
        merchant = extract_merchant(user_message)
        if amount and amount > 0:
            account = "TD Checking"
            for acc in ["credit card", "cibc", "td savings", "cash"]:
                if acc in msg:
                    account = {"credit card": "Credit Card", "cibc": "CIBC", "td savings": "TD Savings", "cash": "Cash"}[acc]
                    break
            result_data = cfo.record_expense(amount, merchant or "Unknown", account=account)
            action_taken = "expense_recorded"
        else:
            return "I couldn't detect an amount. Try: 'I spent $17 at Starbucks'"

    # --- UPDATE ACCOUNT BALANCE ---
    elif re.search(r"(balance is|balance:|set.*balance|update.*balance|have \$.*in)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            accounts = cfo.db.get_accounts()
            matched = None
            for a in accounts:
                if a["name"].lower() in msg:
                    matched = a
                    break
            if not matched:
                for a in accounts:
                    if a["institution"].lower() in msg or a["account_type"].lower() in msg:
                        matched = a
                        break
            if matched:
                cfo.db.update_account_balance(matched["id"], amount)
                cfo.sync_all()
                result_data = {"account": matched["name"], "new_balance": amount}
                action_taken = "balance_updated"
            else:
                return f"Which account? I have: {', '.join(a['name'] for a in accounts)}"
        else:
            return "What's the balance? Try: 'My TD Checking balance is $2,500'"

    # --- SET BUDGET ---
    elif re.search(r"(set.*budget|budget.*to|budget.*for|change.*budget)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            from config.settings import BUDGET_CATEGORIES
            matched_cat = None
            for cat in BUDGET_CATEGORIES:
                if cat.lower() in msg:
                    matched_cat = cat
                    break
            if matched_cat:
                cfo.budget.set_budget(matched_cat, amount)
                cfo.sync_all()
                result_data = {"category": matched_cat, "budget": amount}
                action_taken = "budget_set"
            else:
                return f"Which category? Options: {', '.join(BUDGET_CATEGORIES)}"
        else:
            return "What amount? Try: 'Set food budget to $400'"

    # --- ADD INCOME SOURCE ---
    elif re.search(r"(add.*income|income.*is|i earn|i make|my salary|my pay|paycheck)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            freq = "Monthly"
            for f in ["weekly", "bi-weekly", "biweekly", "monthly", "one-time"]:
                if f in msg:
                    freq = {"weekly": "Weekly", "bi-weekly": "Bi-Weekly", "biweekly": "Bi-Weekly", "monthly": "Monthly", "one-time": "One-Time"}[f]
                    break
            source_name = "Job Income"
            for s in ["freelance", "side", "gig", "refund", "bonus"]:
                if s in msg:
                    source_name = s.title()
                    break
            income = IncomeSource(source=source_name, income_type=source_name, amount=amount, frequency=freq)
            cfo.db.upsert_income(income)
            cfo.sync_all()
            result_data = {"source": source_name, "amount": amount, "frequency": freq}
            action_taken = "income_added"
        else:
            return "How much? Try: 'My salary is $2,000 monthly'"

    # --- ADD/UPDATE RECURRING BILL ---
    elif re.search(r"(add.*bill|bill.*is|rent is|phone.*is|internet.*is|subscription|my .* is \$)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            bill_name = "Bill"
            for b in ["rent", "phone", "internet", "insurance", "gym", "netflix", "spotify"]:
                if b in msg:
                    bill_name = b.title()
                    break
            due_day = 1
            day_match = re.search(r"(?:due|on the|every)\s*(\d{1,2})", msg)
            if day_match:
                due_day = int(day_match.group(1))

            category = "Other"
            cat_map = {"rent": "Housing", "phone": "Phone", "internet": "Housing", "insurance": "Housing",
                       "gym": "Entertainment", "netflix": "Subscriptions", "spotify": "Subscriptions"}
            for key, cat in cat_map.items():
                if key in msg:
                    category = cat
                    break

            autopay = "autopay" in msg or "auto pay" in msg
            bill = RecurringBill(name=bill_name, amount=amount, due_date=due_day, category=category, autopay=autopay)
            cfo.db.upsert_bill(bill)
            cfo.sync_all()
            result_data = {"bill": bill_name, "amount": amount, "due_date": due_day, "category": category}
            action_taken = "bill_added"
        else:
            return "How much? Try: 'My rent is $1,200 due on the 1st'"

    # --- ADD DEBT ---
    elif re.search(r"(add.*debt|i owe|debt.*is|credit card.*balance|loan|student.*debt)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            debt_name = "Debt"
            debt_type = "Other"
            for d, t in [("credit card", "Credit Card"), ("student", "Student Loan"), ("loan", "Loan"), ("car", "Car Loan")]:
                if d in msg:
                    debt_name = t
                    debt_type = t
                    break

            rate_match = re.search(r'(\d+\.?\d*)\s*%', user_message)
            rate = float(rate_match.group(1)) if rate_match else 0

            min_match = re.search(r'min(?:imum)?\s*(?:payment)?\s*(?:is|of)?\s*\$?([\d,]+\.?\d*)', msg)
            min_payment = float(min_match.group(1).replace(",", "")) if min_match else amount * 0.02

            debt = DebtAccount(name=debt_name, debt_type=debt_type, balance=amount, interest_rate=rate, minimum_payment=min_payment)
            cfo.db.upsert_debt(debt)
            cfo.sync_all()
            result_data = {"debt": debt_name, "balance": amount, "rate": rate, "min_payment": min_payment}
            action_taken = "debt_added"
        else:
            return "How much? Try: 'I owe $3,000 on my credit card at 19.99%'"

    # --- SET SAVINGS GOAL ---
    elif re.search(r"(savings.*goal|save.*for|target.*is|goal.*is|set.*goal|saving for)", msg):
        amount = extract_amount(user_message)
        if amount is not None:
            goal_name = "Savings Goal"
            for g in ["emergency", "tuition", "startup", "travel", "car", "house", "vacation"]:
                if g in msg:
                    goal_name = g.title() + " Fund"
                    break
            goals = cfo.db.get_savings_goals()
            existing = next((g for g in goals if g["name"].lower() == goal_name.lower()), None)
            if existing:
                cfo.db.client.table("savings_goals").update({"target": amount}).eq("id", existing["id"]).execute()
            else:
                goal = SavingsGoal(name=goal_name, target=amount, current=0)
                cfo.db.upsert_savings_goal(goal)
            cfo.sync_all()
            result_data = {"goal": goal_name, "target": amount}
            action_taken = "goal_set"
        else:
            return "What's the target? Try: 'Set emergency fund goal to $5,000'"

    # --- SNAPSHOT / OVERVIEW ---
    elif re.search(r"(show.*financ|overview|snapshot|summary|dashboard|status|how am i doing|where do i stand)", msg):
        result_data = cfo.get_snapshot()
        action_taken = "snapshot"

    # --- WEEKLY CHECK ---
    elif re.search(r"(this week|weekly|week budget|spend this week|how much can i spend)", msg):
        result_data = cfo.get_weekly_summary()
        action_taken = "weekly"

    # --- DEBT CHECK ---
    elif re.search(r"(my debt|how much.*owe|debt summary|debt status)", msg):
        result_data = cfo.debt.get_summary()
        action_taken = "debt_check"

    # --- STARTUP COSTS ---
    elif re.search(r"(rezlv|startup cost|startup expens|business expense)", msg):
        result_data = cfo.get_startup_summary()
        action_taken = "startup"

    # --- PURCHASE APPROVAL ---
    elif re.search(r"(can i buy|can i afford|should i buy|can i get)", msg):
        amount = extract_amount(user_message)
        item = extract_merchant(user_message) or "item"
        if not amount:
            item_match = re.search(r"(?:buy|afford|get)\s+(?:a\s+)?(.+?)(?:\s+for|\s*\?|$)", msg)
            item = item_match.group(1).strip() if item_match else "item"
            return f"What's the price? Try: 'Can I buy a {item} for $500?'"
        result_data = cfo.can_i_buy(item, amount)
        action_taken = "purchase_check"

    # --- RECOMMENDATIONS ---
    elif re.search(r"(recommend|what should i|cut.*spending|reduce|advice|suggest|optimize)", msg):
        result_data = cfo.get_recommendations()
        action_taken = "recommendations"

    # --- SCENARIO ---
    elif re.search(r"(what if|scenario|hypothetical|if i|what happens)", msg):
        changes = {}
        inc_match = re.search(r"(?:income|salary|pay).*?(?:increase|raise|go up).*?\$?([\d,]+)", msg)
        dec_match = re.search(r"(?:income|salary|pay).*?(?:drop|decrease|cut|lose).*?\$?([\d,]+)", msg)
        exp_match = re.search(r"(?:rent|expense|bill|cost).*?(?:increase|go up|raise).*?\$?([\d,]+)", msg)
        if inc_match:
            changes["income_change"] = float(inc_match.group(1).replace(",", ""))
        if dec_match:
            changes["income_change"] = -float(dec_match.group(1).replace(",", ""))
        if exp_match:
            changes["expense_change"] = float(exp_match.group(1).replace(",", ""))
        if changes:
            result_data = cfo.scenario_analysis(changes)
            action_taken = "scenario"
        else:
            return "Please specify a scenario, e.g., 'What if rent increases by $200?'"

    # --- No action matched: send to AI for general financial chat ---
    if action_taken is None:
        try:
            snapshot = cfo.get_snapshot()
            context = json.dumps(snapshot, indent=2, default=str)
            response = ai.cfo_analyze(user_message, context)
            return response
        except Exception as e:
            return f"I can help with that. Try specific commands like:\n\n" \
                   f"- 'I spent $50 at Walmart'\n" \
                   f"- 'My TD Checking balance is $2,500'\n" \
                   f"- 'Set food budget to $400'\n" \
                   f"- 'My salary is $2,000 monthly'\n" \
                   f"- 'My rent is $1,200 due on the 1st'\n" \
                   f"- 'I owe $3,000 on my credit card at 19.99%'\n" \
                   f"- 'Set emergency fund goal to $5,000'\n" \
                   f"- 'Show me my finances'\n" \
                   f"- 'Can I buy a laptop for $800?'\n" \
                   f"- 'What if rent increases by $200?'"

    # --- Format the result ---
    return format_result(action_taken, result_data, user_message)


def format_result(action, data, original_msg):
    """Format the action result into a readable response, then optionally enhance with AI."""

    if action == "expense_recorded":
        b = data["budget"]
        w = data["weekly"]
        text = (
            f"**Expense Recorded**\n\n"
            f"- Merchant: {data['transaction']['merchant']}\n"
            f"- Amount: ${data['transaction']['amount']:.2f}\n"
            f"- Category: {b['category']}\n"
            f"- Account: {data['transaction']['account']}\n\n"
            f"**{b['category']} Budget:** ${b['spent']:.2f} / ${b['budgeted']:.2f} ({b['status']})\n"
            f"**Weekly Spending:** ${w['spent']:.2f} / ${w['budget']:.2f}\n"
            f"**Forecast:** {data['forecast_status']}\n"
            f"**Savings Impact:** {data['savings_impact']}\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )
        return text

    elif action == "balance_updated":
        return (
            f"**Account Updated**\n\n"
            f"- {data['account']}: **${data['new_balance']:,.2f}**\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "budget_set":
        return (
            f"**Budget Updated**\n\n"
            f"- {data['category']}: **${data['budget']:,.2f}**/month\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "income_added":
        return (
            f"**Income Source Added**\n\n"
            f"- Source: {data['source']}\n"
            f"- Amount: ${data['amount']:,.2f}\n"
            f"- Frequency: {data['frequency']}\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "bill_added":
        return (
            f"**Recurring Bill Added**\n\n"
            f"- {data['bill']}: ${data['amount']:,.2f}/month\n"
            f"- Due: Day {data['due_date']}\n"
            f"- Category: {data['category']}\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "debt_added":
        return (
            f"**Debt Added**\n\n"
            f"- {data['debt']}: ${data['balance']:,.2f}\n"
            f"- Interest Rate: {data['rate']}%\n"
            f"- Minimum Payment: ${data['min_payment']:,.2f}/month\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "goal_set":
        return (
            f"**Savings Goal Set**\n\n"
            f"- {data['goal']}: **${data['target']:,.2f}** target\n\n"
            f"_Written to Supabase → syncing to Google Sheets_"
        )

    elif action == "snapshot":
        s = data
        lines = [
            f"**Financial Overview**\n",
            f"**Health Score:** {s['health_score']:.0f}/100 ({s['grade']})\n",
            f"| Metric | Amount |",
            f"|--------|--------|",
            f"| Cash | ${s['total_cash']:,.2f} |",
            f"| Debt | ${s['total_debt']:,.2f} |",
            f"| Saved | ${s['total_saved']:,.2f} |",
            f"| Budget Spent | ${s['budget_spent']:,.2f} / ${s['budget_total']:,.2f} |",
            f"| Budget Remaining | ${s['budget_remaining']:,.2f} |",
            "",
        ]
        if s.get("alerts"):
            lines.append("**Alerts:**")
            for a in s["alerts"]:
                lines.append(f"- {a}")
        if s.get("savings_goals"):
            lines.append("\n**Savings Goals:**")
            for g in s["savings_goals"]:
                lines.append(f"- {g['name']}: ${g['current']:,.2f} / ${g['target']:,.2f} ({g['progress_pct']:.0f}%)")
        return "\n".join(lines)

    elif action == "weekly":
        return (
            f"**Weekly Summary**\n\n"
            f"| Metric | Amount |\n"
            f"|--------|--------|\n"
            f"| Budget | ${data['weekly_budget']:,.2f} |\n"
            f"| Spent | ${data['weekly_spent']:,.2f} |\n"
            f"| Remaining | ${data['weekly_remaining']:,.2f} |\n"
            f"| Savings Target | ${data['weekly_savings_target']:,.2f}/week |"
        )

    elif action == "debt_check":
        lines = [
            f"**Debt Summary**\n",
            f"| Metric | Amount |",
            f"|--------|--------|",
            f"| Total Debt | ${data['total_debt']:,.2f} |",
            f"| Monthly Minimum | ${data['monthly_minimum']:,.2f} |",
            f"| Recommended Monthly | ${data['monthly_recommended']:,.2f} |",
            f"| Debt-Free Date | {data['debt_free_date'] or 'N/A'} |",
            "",
        ]
        for d in data.get("debts", []):
            lines.append(f"- {d['name']}: ${d['balance']:,.2f} @ {d['interest_rate']}%")
        return "\n".join(lines)

    elif action == "startup":
        lines = [f"**Startup Expenses — {data['month']}**\n", f"Total: ${data['total']:,.2f}\n"]
        for cat, amt in data.get("by_category", {}).items():
            lines.append(f"- {cat}: ${amt:,.2f}")
        return "\n".join(lines)

    elif action == "purchase_check":
        status = "Approved" if data.get("approved") else "Not Recommended"
        return (
            f"**Purchase Review**\n\n"
            f"- Item: {data.get('item', 'item')}\n"
            f"- Amount: ${data.get('amount', 0):,.2f}\n"
            f"- Decision: **{status}**\n"
            f"- Reason: {data.get('reason', '')}\n"
            f"- Cash After: ${data.get('cash_after', 0):,.2f}\n"
            f"- Savings Impact: {data.get('savings_impact_months', 0)} months"
        )

    elif action == "recommendations":
        if not data:
            return "No recommendations right now. Your finances look healthy."
        lines = ["**CFO Recommendations**\n"]
        for r in data:
            lines.append(f"- **{r.get('recommendation', '')}**")
            lines.append(f"  _{r.get('reason', '')}_\n")
        return "\n".join(lines)

    elif action == "scenario":
        return (
            f"**Scenario Analysis**\n\n"
            f"| Metric | Result |\n"
            f"|--------|--------|\n"
            f"| Monthly Surplus | ${data.get('new_monthly_surplus', 0):,.2f} |\n"
            f"| Viable | {'Yes' if data.get('viable') else 'No'} |\n"
            f"| Annual Impact | ${data.get('annual_impact', 0):,.2f} |\n"
            f"| Cash Runway | {data.get('months_until_cash_depleted', 'N/A')} |"
        )

    elif action == "ocr_receipt":
        if "recorded" in data:
            r = data["recorded"]
            b = r["budget"]
            return (
                f"**Receipt Processed (OCR)**\n\n"
                f"- Merchant: {data['extracted'].get('merchant', 'Unknown')}\n"
                f"- Amount: ${data['extracted'].get('amount', 0):.2f}\n"
                f"- Date: {data['extracted'].get('date', 'Today')}\n\n"
                f"**Expense recorded.**\n"
                f"{b['category']} Budget: ${b['spent']:.2f} / ${b['budgeted']:.2f}\n\n"
                f"_Written to Supabase → syncing to Google Sheets_"
            )
        return f"**Receipt Scanned**\n\n```json\n{json.dumps(data.get('extracted', {}), indent=2)}\n```\n\nCould not auto-record. Please confirm details."

    return json.dumps(data, indent=2, default=str)


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    body = await request.json()
    messages = body.get("messages", [])

    user_message = ""
    image_data = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, str):
                user_message = content
            elif isinstance(content, list):
                for part in content:
                    if isinstance(part, dict):
                        if part.get("type") == "text":
                            user_message = part.get("text", "")
                        elif part.get("type") == "image_url":
                            url = part.get("image_url", {}).get("url", "")
                            if url.startswith("data:"):
                                image_data = url.split(",", 1)[1] if "," in url else ""
            break

    if not user_message:
        user_message = "Show me my financial overview"

    try:
        response_text = route_and_execute(user_message, image_data)
    except Exception as e:
        response_text = f"Error: {str(e)}"

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "personal-cfo",
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": response_text},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


@app.get("/health")
async def health():
    return {"status": "ok", "date": date.today().isoformat()}


if __name__ == "__main__":
    import uvicorn
    print("Starting CFO Engine API on http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

"""
Redesign all Google Sheets tabs to match the Summary template design.
Merges Executive Dashboard into Summary, then removes the Executive Dashboard tab.
"""

import gspread
from google.oauth2.service_account import Credentials

creds = Credentials.from_service_account_file(
    "config/google_credentials.json",
    scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
)
gc = gspread.authorize(creds)
SHEET_ID = "1jo1gdv6ruxfWv-LJUutnkq6FSYFBDzjOE-4E5nvWpFA"
sh = gc.open_by_key(SHEET_ID)

# --- Design tokens from Summary template ---
DARK_HEADER = {"red": 0.20, "green": 0.29, "blue": 0.38}
WHITE = {"red": 1, "green": 1, "blue": 1}
ORANGE = {"red": 0.957, "green": 0.396, "blue": 0.141}
NAVY = {"red": 0.20, "green": 0.286, "blue": 0.376}
GRAY_TEXT = {"red": 0.341, "green": 0.392, "blue": 0.459}
DARK_GRAY = {"red": 0.263, "green": 0.263, "blue": 0.263}
PEACH = {"red": 0.99, "green": 0.93, "blue": 0.90}
LIGHT_GRAY = {"red": 0.92, "green": 0.93, "blue": 0.94}
CARD_BG = LIGHT_GRAY


def fmt_cell(bg=None, fg=None, bold=False, size=10, halign=None, number_format=None):
    f = {"textFormat": {"bold": bold, "fontSize": size}}
    if bg:
        f["backgroundColor"] = bg
    if fg:
        f["textFormat"]["foregroundColor"] = fg
    if halign:
        f["horizontalAlignment"] = halign
    if number_format:
        f["numberFormat"] = number_format
    return f


def build_requests(ws_id, rows_config):
    """Build batch update requests for formatting."""
    requests = []
    # Hide gridlines
    requests.append({
        "updateSheetProperties": {
            "properties": {"sheetId": ws_id, "gridProperties": {"hideGridlines": True}},
            "fields": "gridProperties.hideGridlines",
        }
    })
    for r in rows_config:
        row_idx = r["row"]
        col_start = r.get("col_start", 0)
        col_end = r.get("col_end", 13)
        fmt = r["format"]

        req = {
            "repeatCell": {
                "range": {
                    "sheetId": ws_id,
                    "startRowIndex": row_idx,
                    "endRowIndex": row_idx + 1,
                    "startColumnIndex": col_start,
                    "endColumnIndex": col_end,
                },
                "cell": {"userEnteredFormat": fmt},
                "fields": "userEnteredFormat",
            }
        }
        requests.append(req)
    return requests


def get_ws(name, rows=100, cols=13):
    try:
        return sh.worksheet(name)
    except gspread.WorksheetNotFound:
        return sh.add_worksheet(title=name, rows=rows, cols=cols)


def apply_formatting(ws, rows_config):
    reqs = build_requests(ws.id, rows_config)
    if reqs:
        sh.batch_update({"requests": reqs})


# ============================================================
# TAB: Summary (merge Executive Dashboard content into it)
# ============================================================
def redesign_summary():
    print("Redesigning Summary tab (+ Executive Dashboard merge)...")
    ws = get_ws("Summary")
    ws.clear()
    ws.resize(rows=70, cols=13)

    data = [
        # Row 1: spacer
        [""] * 13,
        # Row 2: header bar
        ["", "PERSONAL CFO", "", "", "", "", "", "", "FINANCIAL HEALTH", "", "", "", ""],
        # Row 3: subtext
        ["", "Your complete financial command center. Updated automatically by the CFO Engine.", "", "", "", "", "", "", "Score updates with every transaction.", "", "", "", ""],
        # Row 4: spacer
        [""] * 13,
        # Row 5: spacer
        [""] * 13,
        # Row 6-7: big title + starting balance
        [""] * 13,
        [""] * 13,
        # Row 8
        ["", "Monthly Budget", "", "", "", "", "", "", "", "Starting balance:", "", "", "$1,000"],
        # Row 9-12: spacer
        [""] * 13, [""] * 13, [""] * 13, [""] * 13,
        # Row 13-16: stats cards
        ["", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "", "", "", "", "", "", "", "0%", "", "", "", ""],
        ["", "", "", "", "", "", "", "", "Increase in total savings", "", "", "", ""],
        ["", "", "", "", "", "", "", "", "$0", "", "", "", ""],
        # Row 17
        ["", "", "", "START BALANCE", "", "END BALANCE", "", "", "", "Saved this month", "", "", ""],
        ["", "", "", "$1,000", "", "$1,000", "", "", "", "", "", "", ""],
        # Row 19: spacer
        [""] * 13,
        # Row 20: spacer
        [""] * 13,
        # Row 21: Expenses / Income headers
        ["", "Expenses", "", "", "", "", "", "Income", "", "", "", "", ""],
        # Row 22
        ["", "Planned", "$950", "", "", "", "", "Planned", "$1,450", "", "", "", ""],
        # Row 23
        ["", "Actual", "$0", "", "", "", "", "Actual", "$0", "", "", "", ""],
        # Row 24: spacer
        [""] * 13,
        # Row 25: table headers
        ["", "Expenses", "", "Planned", "Actual", "Diff.", "", "Income", "", "Planned", "Actual", "Diff.", ""],
        # Row 26: column headers
        ["", "", "", "Planned", "Actual", "Diff.", "", "", "", "Planned", "Actual", "Diff.", ""],
        # Row 27: Totals
        ["", "Totals", "", "$950", "$0", "+$950", "", "Totals", "", "$1,450", "$0", "-$1,450", ""],
        # Row 28: spacer
        [""] * 13,
        # Row 29-41: categories
        ["", "Housing", "", "$0", "$0", "$0", "", "Savings", "", "$0", "$0", "$0", ""],
        ["", "Food", "", "$0", "$0", "$0", "", "Paycheck", "", "$0", "$0", "$0", ""],
        ["", "Transportation", "", "$0", "$0", "$0", "", "Bonus", "", "$0", "$0", "$0", ""],
        ["", "Tuition", "", "$0", "$0", "$0", "", "Freelance", "", "$0", "$0", "$0", ""],
        ["", "Startup", "", "$0", "$0", "$0", "", "Refunds", "", "$0", "$0", "$0", ""],
        ["", "Phone", "", "$0", "$0", "$0", "", "Other", "", "$0", "$0", "$0", ""],
        ["", "Subscriptions", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        ["", "Entertainment", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        ["", "Healthcare", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        ["", "Personal", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        ["", "Debt Payments", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        ["", "Other", "", "$0", "$0", "$0", "", "", "", "", "", "", ""],
        # Row 41: spacer
        [""] * 13,
        # Row 42: spacer
        [""] * 13,
        # === EXECUTIVE DASHBOARD SECTION ===
        # Row 43: section header
        ["", "EXECUTIVE DASHBOARD", "", "", "", "", "", "", "", "", "", "", ""],
        # Row 44: spacer
        [""] * 13,
        # Row 45: Cash & Debt cards
        ["", "Cash Position", "", "", "", "", "", "Debt Summary", "", "", "", "", ""],
        ["", "Total Available", "$0", "", "", "", "", "Total Debt", "$0", "", "", "", ""],
        ["", "", "", "", "", "", "", "Monthly Payments", "$0", "", "", "", ""],
        ["", "", "", "", "", "", "", "Debt-Free Date", "N/A", "", "", "", ""],
        # Row 49: spacer
        [""] * 13,
        # Row 50: Savings Goals
        ["", "Savings Goals", "", "Target", "Current", "Remaining", "%", "", "", "", "", "", ""],
        ["", "Emergency Fund", "", "$5,000", "$0", "$5,000", "0%", "", "", "", "", "", ""],
        ["", "Tuition Fund", "", "$10,000", "$0", "$10,000", "0%", "", "", "", "", "", ""],
        ["", "Startup Fund", "", "$3,000", "$0", "$3,000", "0%", "", "", "", "", "", ""],
        ["", "Travel Fund", "", "$2,000", "$0", "$2,000", "0%", "", "", "", "", "", ""],
        # Row 55: spacer
        [""] * 13,
        # Row 56: Forecasts
        ["", "Forecast", "", "Income", "Expenses", "Savings", "Cash", "Debt", "", "", "", "", ""],
        ["", "7 Days", "", "$0", "$0", "$0", "$0", "$0", "", "", "", "", ""],
        ["", "30 Days", "", "$0", "$0", "$0", "$0", "$0", "", "", "", "", ""],
        ["", "90 Days", "", "$0", "$0", "$0", "$0", "$0", "", "", "", "", ""],
        ["", "1 Year", "", "$0", "$0", "$0", "$0", "$0", "", "", "", "", ""],
        # Row 61: spacer
        [""] * 13,
        # Row 62: Alerts
        ["", "Alerts", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "No alerts at this time.", "", "", "", "", "", "", "", "", "", "", ""],
    ]

    ws.update(range_name="A1", values=data)

    # Formatting
    fmt_rows = [
        # Dark header bar row 2-3
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        # Big title row 8
        {"row": 7, "col_start": 1, "col_end": 4, "format": fmt_cell(fg=ORANGE, bold=True, size=25)},
        # Starting balance label
        {"row": 7, "col_start": 9, "col_end": 12, "format": fmt_cell(fg=NAVY, bold=True, size=10)},
        # Stats cards
        {"row": 13, "col_start": 8, "col_end": 12, "format": fmt_cell(bg=CARD_BG, fg=NAVY, size=24)},
        {"row": 14, "col_start": 8, "col_end": 12, "format": fmt_cell(bg=CARD_BG, fg=GRAY_TEXT, size=10)},
        {"row": 15, "col_start": 8, "col_end": 12, "format": fmt_cell(bg=CARD_BG, fg=NAVY, size=24)},
        {"row": 16, "col_start": 3, "col_end": 6, "format": fmt_cell(fg=NAVY, bold=True, size=14)},
        # Expenses/Income section title
        {"row": 20, "col_start": 1, "col_end": 3, "format": fmt_cell(fg=NAVY, bold=True, size=14)},
        {"row": 20, "col_start": 7, "col_end": 9, "format": fmt_cell(fg=NAVY, bold=True, size=14)},
        {"row": 21, "format": fmt_cell(fg=GRAY_TEXT, bold=True, size=10)},
        {"row": 22, "format": fmt_cell(fg=NAVY, bold=True, size=10)},
        # Table headers
        {"row": 24, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 24, "col_start": 7, "col_end": 12, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 25, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
        # Totals row
        {"row": 26, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    # Data rows (peach bg)
    for i in range(28, 40):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})

    # Executive Dashboard section
    fmt_rows.append({"row": 42, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)})
    # Cash/Debt headers
    fmt_rows.append({"row": 44, "col_start": 1, "col_end": 4, "format": fmt_cell(fg=ORANGE, bold=True, size=17)})
    fmt_rows.append({"row": 44, "col_start": 7, "col_end": 10, "format": fmt_cell(fg=ORANGE, bold=True, size=17)})
    for i in range(45, 48):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    # Savings Goals header
    fmt_rows.append({"row": 49, "format": fmt_cell(fg=ORANGE, bold=True, size=17)})
    fmt_rows.append({"row": 50, "format": fmt_cell(fg=NAVY, bold=True, size=11)})
    for i in range(50, 54):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    # Forecast header
    fmt_rows.append({"row": 55, "format": fmt_cell(fg=ORANGE, bold=True, size=17)})
    fmt_rows.append({"row": 56, "format": fmt_cell(fg=NAVY, bold=True, size=11)})
    for i in range(56, 60):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    # Alerts header
    fmt_rows.append({"row": 61, "format": fmt_cell(fg=ORANGE, bold=True, size=17)})
    fmt_rows.append({"row": 62, "format": fmt_cell(fg=GRAY_TEXT, size=10)})

    apply_formatting(ws, fmt_rows)
    print("  Summary done.")


# ============================================================
# TAB: Transactions
# ============================================================
def redesign_transactions():
    print("Redesigning Transactions tab...")
    ws = get_ws("Transactions")
    ws.clear()
    ws.resize(rows=1000, cols=13)

    headers = [
        [""] * 13,
        ["", "TRANSACTIONS", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Master ledger — every transaction recorded by the CFO Engine.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Transaction ID", "Date", "Merchant", "Category", "Subcategory", "Amount", "Account", "Payment Method", "Notes", "Source", "Created At", ""],
    ]
    ws.update(range_name="A1", values=headers)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=10)},
    ]
    apply_formatting(ws, fmt_rows)
    print("  Transactions done.")


# ============================================================
# TAB: Accounts
# ============================================================
def redesign_accounts():
    print("Redesigning Accounts tab...")
    ws = get_ws("Accounts")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "ACCOUNTS", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "All financial accounts tracked by the CFO Engine.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Account Overview", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Account Name", "", "Institution", "Type", "Current Balance", "Last Updated", "", "", "", "", "", ""],
        ["", "TD Checking", "", "TD Bank", "Checking", "$0", "", "", "", "", "", "", ""],
        ["", "TD Savings", "", "TD Bank", "Savings", "$0", "", "", "", "", "", "", ""],
        ["", "CIBC", "", "CIBC", "Checking", "$0", "", "", "", "", "", "", ""],
        ["", "Credit Card", "", "TD Bank", "Credit Card", "$0", "", "", "", "", "", "", ""],
        ["", "Cash", "", "Personal", "Cash", "$0", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    for i in range(7, 12):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    apply_formatting(ws, fmt_rows)
    print("  Accounts done.")


# ============================================================
# TAB: Monthly Budget
# ============================================================
def redesign_monthly_budget():
    print("Redesigning Monthly Budget tab...")
    ws = get_ws("Monthly Budget")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "MONTHLY BUDGET", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Active budget tracking. Status: Green (<75%), Yellow (75-100%), Red (>100%).", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Budget Breakdown", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Category", "", "Budget", "Actual", "Difference", "Status", "", "", "", "", "", ""],
        ["", "Housing", "", "$1,200", "$0", "$1,200", "Green", "", "", "", "", "", ""],
        ["", "Food", "", "$500", "$0", "$500", "Green", "", "", "", "", "", ""],
        ["", "Transportation", "", "$200", "$0", "$200", "Green", "", "", "", "", "", ""],
        ["", "Tuition", "", "$0", "$0", "$0", "Green", "", "", "", "", "", ""],
        ["", "Startup", "", "$100", "$0", "$100", "Green", "", "", "", "", "", ""],
        ["", "Phone", "", "$60", "$0", "$60", "Green", "", "", "", "", "", ""],
        ["", "Subscriptions", "", "$50", "$0", "$50", "Green", "", "", "", "", "", ""],
        ["", "Entertainment", "", "$100", "$0", "$100", "Green", "", "", "", "", "", ""],
        ["", "Savings", "", "$300", "$0", "$300", "Green", "", "", "", "", "", ""],
        ["", "Healthcare", "", "$50", "$0", "$50", "Green", "", "", "", "", "", ""],
        ["", "Personal", "", "$100", "$0", "$100", "Green", "", "", "", "", "", ""],
        ["", "Debt Payments", "", "$200", "$0", "$200", "Green", "", "", "", "", "", ""],
        ["", "Other", "", "$50", "$0", "$50", "Green", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Totals", "", "$2,910", "$0", "$2,910", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    for i in range(7, 20):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    fmt_rows.append({"row": 21, "format": fmt_cell(fg=NAVY, bold=True, size=11)})
    apply_formatting(ws, fmt_rows)
    print("  Monthly Budget done.")


# ============================================================
# TAB: Debt Manager
# ============================================================
def redesign_debt():
    print("Redesigning Debt Manager tab...")
    ws = get_ws("Debt Manager")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "DEBT MANAGER", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Track all debts with payoff strategy. The CFO Engine auto-calculates recommended payments.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Debt Overview", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Name", "", "Type", "Balance", "Interest Rate", "Min Payment", "Recommended", "Payoff Date", "Interest Cost", "", "", ""],
        ["", "No debts recorded yet.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        [""] * 13,
        ["", "Strategy", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Avalanche (highest interest first)", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Snowball (smallest balance first)", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
        {"row": 7, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
        {"row": 10, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 12, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
        {"row": 13, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
    ]
    apply_formatting(ws, fmt_rows)
    print("  Debt Manager done.")


# ============================================================
# TAB: Income
# ============================================================
def redesign_income():
    print("Redesigning Income tab...")
    ws = get_ws("Income")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "INCOME", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "All income sources and expected payments.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Income Sources", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Source", "", "Type", "Amount", "Frequency", "Expected Date", "", "", "", "", "", ""],
        ["", "No income sources recorded yet.", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
        {"row": 7, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
    ]
    apply_formatting(ws, fmt_rows)
    print("  Income done.")


# ============================================================
# TAB: Recurring Bills
# ============================================================
def redesign_bills():
    print("Redesigning Recurring Bills tab...")
    ws = get_ws("Recurring Bills")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "RECURRING BILLS", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Monthly obligations. Autopay status tracked for bill payment scoring.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Bills", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Name", "", "Amount", "Due Date (Day)", "Category", "Status", "Autopay", "", "", "", "", ""],
        ["", "Rent", "", "$1,200", "1", "Housing", "Active", "No", "", "", "", "", ""],
        ["", "Phone", "", "$60", "15", "Phone", "Active", "No", "", "", "", "", ""],
        ["", "Internet", "", "$70", "20", "Housing", "Active", "Yes", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    for i in range(7, 10):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    apply_formatting(ws, fmt_rows)
    print("  Recurring Bills done.")


# ============================================================
# TAB: Savings Goals
# ============================================================
def redesign_savings():
    print("Redesigning Savings Goals tab...")
    ws = get_ws("Savings Goals")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "SAVINGS GOALS", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Track progress toward each savings target. Projected completion auto-calculated.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Goals", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Goal", "", "Target", "Current", "Remaining", "Progress", "Projected Completion", "", "", "", "", ""],
        ["", "Emergency Fund", "", "$5,000", "$0", "$5,000", "0%", "N/A", "", "", "", "", ""],
        ["", "Tuition Fund", "", "$10,000", "$0", "$10,000", "0%", "N/A", "", "", "", "", ""],
        ["", "Startup Fund", "", "$3,000", "$0", "$3,000", "0%", "N/A", "", "", "", "", ""],
        ["", "Travel Fund", "", "$2,000", "$0", "$2,000", "0%", "N/A", "", "", "", "", ""],
        [""] * 13,
        ["", "Total Saved", "", "", "$0", "of $20,000", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    for i in range(7, 11):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    fmt_rows.append({"row": 12, "format": fmt_cell(fg=NAVY, bold=True, size=11)})
    apply_formatting(ws, fmt_rows)
    print("  Savings Goals done.")


# ============================================================
# TAB: Startup Expenses
# ============================================================
def redesign_startup():
    print("Redesigning Startup Expenses tab...")
    ws = get_ws("Startup Expenses")
    ws.clear()
    ws.resize(rows=100, cols=13)

    data = [
        [""] * 13,
        ["", "STARTUP EXPENSES", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Rezlv costs — separated from personal spending. Tracked by subcategory.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Startup Spending", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Date", "", "Merchant", "Subcategory", "Amount", "Notes", "", "", "", "", "", ""],
        ["", "No startup expenses recorded yet.", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
        {"row": 7, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
    ]
    apply_formatting(ws, fmt_rows)
    print("  Startup Expenses done.")


# ============================================================
# TAB: Forecasting Engine
# ============================================================
def redesign_forecasting():
    print("Redesigning Forecasting Engine tab...")
    ws = get_ws("Forecasting Engine")
    ws.clear()
    ws.resize(rows=50, cols=13)

    data = [
        [""] * 13,
        ["", "FORECASTING ENGINE", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Auto-generated projections based on income, expenses, and debt payments.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Projections", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Period", "", "Expected Income", "Expected Expenses", "Expected Savings", "Cash Position", "Debt Position", "Savings Position", "", "", "", ""],
        ["", "7 Days", "", "$0", "$0", "$0", "$0", "$0", "$0", "", "", "", ""],
        ["", "30 Days", "", "$0", "$0", "$0", "$0", "$0", "$0", "", "", "", ""],
        ["", "90 Days", "", "$0", "$0", "$0", "$0", "$0", "$0", "", "", "", ""],
        ["", "1 Year", "", "$0", "$0", "$0", "$0", "$0", "$0", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
    ]
    for i in range(7, 11):
        fmt_rows.append({"row": i, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)})
    apply_formatting(ws, fmt_rows)
    print("  Forecasting Engine done.")


# ============================================================
# TAB: Financial Decisions
# ============================================================
def redesign_decisions():
    print("Redesigning Financial Decisions tab...")
    ws = get_ws("Financial Decisions")
    ws.clear()
    ws.resize(rows=100, cols=13)

    data = [
        [""] * 13,
        ["", "FINANCIAL DECISIONS", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Every recommendation made by the CFO Engine — logged for accountability.", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Decision Log", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 13,
        ["", "Date", "", "Recommendation", "Reason", "Category", "Impact", "Status", "", "", "", "", ""],
        ["", "No decisions recorded yet.", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    ws.update(range_name="A1", values=data)

    fmt_rows = [
        {"row": 1, "format": fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9)},
        {"row": 2, "format": fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10)},
        {"row": 4, "col_start": 1, "col_end": 6, "format": fmt_cell(fg=ORANGE, bold=True, size=17)},
        {"row": 6, "format": fmt_cell(fg=NAVY, bold=True, size=11)},
        {"row": 7, "format": fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10)},
    ]
    apply_formatting(ws, fmt_rows)
    print("  Financial Decisions done.")


# ============================================================
# REMOVE Executive Dashboard tab
# ============================================================
def remove_executive_dashboard():
    print("Removing Executive Dashboard tab...")
    try:
        ws = sh.worksheet("Executive Dashboard")
        sh.del_worksheet(ws)
        print("  Executive Dashboard removed.")
    except gspread.WorksheetNotFound:
        print("  Executive Dashboard already removed.")


# ============================================================
# RUN ALL
# ============================================================
if __name__ == "__main__":
    print("Redesigning all tabs to match Summary template...\n")
    redesign_summary()
    redesign_transactions()
    redesign_accounts()
    redesign_monthly_budget()
    redesign_debt()
    redesign_income()
    redesign_bills()
    redesign_savings()
    redesign_startup()
    redesign_forecasting()
    redesign_decisions()
    remove_executive_dashboard()
    print("\nAll tabs redesigned. Executive Dashboard merged into Summary.")

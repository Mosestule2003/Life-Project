"""
Wire up all formulas across tabs so everything auto-calculates.
Then create an Analytics tab with charts.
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

# Design tokens
DARK_HEADER = {"red": 0.20, "green": 0.29, "blue": 0.38}
WHITE = {"red": 1, "green": 1, "blue": 1}
ORANGE = {"red": 0.957, "green": 0.396, "blue": 0.141}
NAVY = {"red": 0.20, "green": 0.286, "blue": 0.376}
GRAY_TEXT = {"red": 0.341, "green": 0.392, "blue": 0.459}
DARK_GRAY = {"red": 0.263, "green": 0.263, "blue": 0.263}
PEACH = {"red": 0.99, "green": 0.93, "blue": 0.90}
LIGHT_GRAY = {"red": 0.92, "green": 0.93, "blue": 0.94}


def fmt_cell(bg=None, fg=None, bold=False, size=10, halign=None):
    f = {"textFormat": {"bold": bold, "fontSize": size}}
    if bg:
        f["backgroundColor"] = bg
    if fg:
        f["textFormat"]["foregroundColor"] = fg
    if halign:
        f["horizontalAlignment"] = halign
    return f


def get_ws(name, rows=100, cols=13):
    try:
        return sh.worksheet(name)
    except gspread.WorksheetNotFound:
        return sh.add_worksheet(title=name, rows=rows, cols=cols)


# ============================================================
# TRANSACTIONS TAB — add SUMIFS-ready structure
# ============================================================
def wireup_transactions():
    print("Wiring Transactions tab...")
    ws = get_ws("Transactions")
    ws.batch_update([
        {"range": "B5:L5", "values": [["Transaction ID", "Date", "Merchant", "Category", "Subcategory",
                          "Amount", "Account", "Payment Method", "Notes", "Source", "Created At"]]},
    ])
    print("  Transactions headers confirmed.")


# ============================================================
# MONTHLY BUDGET TAB — Actuals pull from Transactions via SUMIFS
# ============================================================
def wireup_monthly_budget():
    print("Wiring Monthly Budget tab...")
    ws = get_ws("Monthly Budget")

    categories = [
        "Housing", "Food", "Transportation", "Tuition", "Startup",
        "Phone", "Subscriptions", "Entertainment", "Savings",
        "Healthcare", "Personal", "Debt Payments", "Other",
    ]

    updates = []
    for i, cat in enumerate(categories):
        row = 8 + i  # rows 8-20
        # E column = Actual: SUMIFS from Transactions where Category matches and Date is current month
        actual_formula = (
            f'=SUMIFS(Transactions!G:G, Transactions!E:E, B{row}, '
            f'Transactions!C:C, ">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1), '
            f'Transactions!C:C, "<"&DATE(YEAR(TODAY()),MONTH(TODAY())+1,1))'
        )
        # F column = Difference: Budget - Actual
        diff_formula = f'=D{row}-E{row}'
        # G column = Status
        status_formula = f'=IF(D{row}=0, IF(E{row}>0,"Red","Green"), IF(E{row}/D{row}<=0.75,"Green", IF(E{row}/D{row}<=1,"Yellow","Red")))'

        updates.append({"range": f"E{row}", "values": [[actual_formula]]})
        updates.append({"range": f"F{row}", "values": [[diff_formula]]})
        updates.append({"range": f"G{row}", "values": [[status_formula]]})

    # Totals row 22
    updates.append({"range": "D22", "values": [[f"=SUM(D8:D20)"]]})
    updates.append({"range": "E22", "values": [[f"=SUM(E8:E20)"]]})
    updates.append({"range": "F22", "values": [[f"=SUM(F8:F20)"]]})

    ws.batch_update(updates)
    print("  Monthly Budget wired.")


# ============================================================
# ACCOUNTS TAB — Total balance formula
# ============================================================
def wireup_accounts():
    print("Wiring Accounts tab...")
    ws = get_ws("Accounts")
    ws.batch_update([
        {"range": "B13:F13", "values": [["Total", "", "", "", "=SUM(F8:F12)"]]},
        {"range": "B14:F14", "values": [["Cash Position", "", "", "",
            '=SUMIFS(F8:F12, E8:E12, "Checking") + SUMIFS(F8:F12, E8:E12, "Savings") + SUMIFS(F8:F12, E8:E12, "Cash")']]},
    ])
    print("  Accounts wired.")


# ============================================================
# RECURRING BILLS TAB — Total and days-until-due
# ============================================================
def wireup_bills():
    print("Wiring Recurring Bills tab...")
    ws = get_ws("Recurring Bills")
    updates = [
        {"range": "B12:H12", "values": [["Total Monthly Bills", "", "=SUM(D8:D10)", "", "", "", ""]]},
        {"range": "I7", "values": [["Days Until Due"]]},
    ]
    for row in range(8, 11):
        updates.append({"range": f"I{row}", "values": [[f'=IF(E{row}-DAY(TODAY())>=0, E{row}-DAY(TODAY()), E{row}+30-DAY(TODAY()))']]})
    ws.batch_update(updates)
    print("  Recurring Bills wired.")


# ============================================================
# SAVINGS GOALS TAB — Progress % and remaining formulas
# ============================================================
def wireup_savings():
    print("Wiring Savings Goals tab...")
    ws = get_ws("Savings Goals")
    updates = []
    for row in range(8, 12):
        updates.append({"range": f"F{row}", "values": [[f"=D{row}-E{row}"]]})
        updates.append({"range": f"G{row}", "values": [[f'=IF(D{row}=0, "0%", TEXT(E{row}/D{row}, "0%"))']]})
    updates.append({"range": "B13", "values": [["Total"]]})
    updates.append({"range": "D13:G13", "values": [[f"=SUM(D8:D11)", f"=SUM(E8:E11)", f"=SUM(F8:F11)",
                        f'=IF(D13=0,"0%",TEXT(E13/D13,"0%"))']]})
    ws.batch_update(updates)
    print("  Savings Goals wired.")


# ============================================================
# DEBT MANAGER TAB — Interest cost and payoff calculations
# ============================================================
def wireup_debt():
    print("Wiring Debt Manager tab...")
    ws = get_ws("Debt Manager")
    updates = []
    for row in range(8, 13):
        updates.append({"range": f"H{row}", "values": [[f'=IF(E{row}=0, 0, IF(F{row}=0, E{row}/24, PMT(F{row}/100/12, 24, -E{row})))']]})
        updates.append({"range": f"J{row}", "values": [[f'=IF(E{row}=0, 0, IF(F{row}=0, 0, H{row}*24-E{row}))']]})
        updates.append({"range": f"I{row}", "values": [[f'=IF(E{row}=0, "", IF(F{row}=0, EDATE(TODAY(), ROUNDUP(E{row}/H{row},0)), EDATE(TODAY(), ROUNDUP(-LOG(1-E{row}*(F{row}/100/12)/H{row})/LOG(1+F{row}/100/12),0))))']]})
    updates.append({"range": "B14:J14", "values": [["Total Debt", "", "", "=SUM(E8:E12)", "", "=SUM(G8:G12)", "=SUM(H8:H12)", "", "=SUM(J8:J12)"]]})
    ws.batch_update(updates)
    print("  Debt Manager wired.")


# ============================================================
# INCOME TAB — Monthly total formula
# ============================================================
def wireup_income():
    print("Wiring Income tab...")
    ws = get_ws("Income")
    updates = [{"range": "H7", "values": [["Monthly Equivalent"]]}]
    for row in range(8, 15):
        updates.append({"range": f"H{row}", "values": [[
            f'=IF(F{row}="Weekly", E{row}*4.33, IF(F{row}="Bi-Weekly", E{row}*2.17, IF(F{row}="Monthly", E{row}, IF(F{row}="One-Time", 0, E{row}))))'
        ]]})
    updates.append({"range": "B16:I16", "values": [["Total Monthly Income", "", "", "", "=SUM(E8:E15)", "", "", "=SUM(H8:H15)"]]})
    ws.batch_update(updates)
    print("  Income wired.")


# ============================================================
# FORECASTING ENGINE TAB — Pull from other tabs
# ============================================================
def wireup_forecasting():
    print("Wiring Forecasting Engine tab...")
    ws = get_ws("Forecasting Engine")

    periods = [
        (8, 7, "7 Days"),
        (9, 30, "30 Days"),
        (10, 90, "90 Days"),
        (11, 365, "1 Year"),
    ]

    updates = []
    for row, days, label in periods:
        months = round(days / 30, 2)
        updates.append({"range": f"B{row}", "values": [[label]]})
        updates.append({"range": f"D{row}", "values": [[f"='Income'!H16*{months}"]]})
        updates.append({"range": f"E{row}", "values": [[f"=('Recurring Bills'!D12+'Debt Manager'!G14)*{months}"]]})
        updates.append({"range": f"F{row}", "values": [[f"=D{row}-E{row}"]]})
        updates.append({"range": f"G{row}", "values": [[f"='Accounts'!F14+D{row}-E{row}"]]})
        updates.append({"range": f"H{row}", "values": [[f"='Debt Manager'!E14-('Debt Manager'!G14*{months})"]]})
        updates.append({"range": f"I{row}", "values": [[f"='Savings Goals'!E13+MAX(0,F{row})"]]})

    ws.batch_update(updates)
    print("  Forecasting Engine wired.")


# ============================================================
# STARTUP EXPENSES TAB — Subtotals by subcategory
# ============================================================
def wireup_startup():
    print("Wiring Startup Expenses tab...")
    ws = get_ws("Startup Expenses")
    updates = [{"range": "B20:F20", "values": [["MONTHLY BREAKDOWN", "", "", "", ""]]}]
    subcats = ["Domains", "Hosting", "Claude", "OpenAI", "Marketing", "Tools", "Other"]
    for i, sub in enumerate(subcats):
        row = 22 + i
        updates.append({"range": f"B{row}:F{row}", "values": [[sub, "", "",
            f'=SUMIFS(F8:F18, E8:E18, B{row}, B8:B18, ">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1), B8:B18, "<"&DATE(YEAR(TODAY()),MONTH(TODAY())+1,1))',
            ""]]})
    updates.append({"range": "B30:F30", "values": [["Total This Month", "", "", "=SUM(F22:F28)", ""]]})
    updates.append({"range": "B31:F31", "values": [["All-Time Total", "", "", "=SUM(F8:F18)", ""]]})
    ws.batch_update(updates)
    print("  Startup Expenses wired.")


# ============================================================
# SUMMARY TAB — Wire everything to pull from other tabs
# ============================================================
def wireup_summary():
    print("Wiring Summary tab...")
    ws = get_ws("Summary")

    updates = []

    # --- Budget Section (rows 22-23) ---
    # Expenses Planned/Actual
    updates.append({"range": "C22", "values": [["='Monthly Budget'!D22"]]})  # Expenses Planned
    updates.append({"range": "C23", "values": [["='Monthly Budget'!E22"]]})  # Expenses Actual
    # Income Planned/Actual
    updates.append({"range": "I22", "values": [["='Income'!H16"]]})  # Income Planned
    updates.append({"range": "I23", "values": [[
        '=SUMIFS(Transactions!G:G, Transactions!E:E, "<>*", '
        'Transactions!C:C, ">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1), '
        'Transactions!C:C, "<"&DATE(YEAR(TODAY()),MONTH(TODAY())+1,1))'
    ]]})

    # --- Expenses table (rows 25-26) ---
    updates.append({"range": "D27", "values": [["='Monthly Budget'!D22"]]})  # Expenses total planned
    updates.append({"range": "E27", "values": [["='Monthly Budget'!E22"]]})  # Expenses total actual
    updates.append({"range": "F27", "values": [["=D27-E27"]]})  # Diff

    # Income totals
    updates.append({"range": "J27", "values": [["='Income'!H16"]]})
    updates.append({"range": "K27", "values": [["=I23"]]})
    updates.append({"range": "L27", "values": [["=J27-K27"]]})

    # --- Expense categories (rows 29-40) linking to Monthly Budget ---
    budget_cats = [
        "Housing", "Food", "Transportation", "Tuition", "Startup",
        "Phone", "Subscriptions", "Entertainment", "Healthcare",
        "Personal", "Debt Payments", "Other",
    ]
    for i, cat in enumerate(budget_cats):
        row = 29 + i
        budget_row = 8 + i
        updates.append({"range": f"D{row}", "values": [[f"='Monthly Budget'!D{budget_row}"]]})
        updates.append({"range": f"E{row}", "values": [[f"='Monthly Budget'!E{budget_row}"]]})
        updates.append({"range": f"F{row}", "values": [[f"=D{row}-E{row}"]]})

    # --- Income categories (rows 29-34) ---
    income_labels = ["Savings", "Paycheck", "Freelance", "Refunds", "Other"]
    for i, label in enumerate(income_labels):
        row = 29 + i
        updates.append({"range": f"J{row}", "values": [[f"='Income'!E{8+i}"]]})
        formula = (
            f'=SUMIFS(Transactions!G:G, Transactions!E:E, H{row}, '
            f'Transactions!C:C, ">="&DATE(YEAR(TODAY()),MONTH(TODAY()),1), '
            f'Transactions!C:C, "<"&DATE(YEAR(TODAY()),MONTH(TODAY())+1,1))'
        )
        updates.append({"range": f"K{row}", "values": [[formula]]})
        updates.append({"range": f"L{row}", "values": [[f"=J{row}-K{row}"]]})

    # --- Start/End Balance ---
    updates.append({"range": "D17", "values": [["=M8"]]})  # Start balance from L8
    updates.append({"range": "E17", "values": [["='Accounts'!F13"]]})  # End balance = total accounts

    # --- Savings cards ---
    updates.append({"range": "I14", "values": [["=IF(D17=0,\"0%\",TEXT((E17-D17)/D17,\"0%\"))"]]})  # % change
    updates.append({"range": "I16", "values": [["=E17-D17"]]})  # Saved this month

    # === EXECUTIVE DASHBOARD SECTION ===

    # Cash Position (row 46)
    updates.append({"range": "C46", "values": [["='Accounts'!F14"]]})

    # Debt Summary (rows 46-48)
    updates.append({"range": "I46", "values": [["='Debt Manager'!E14"]]})  # Total Debt
    updates.append({"range": "I47", "values": [["='Debt Manager'!G14"]]})  # Monthly Payments
    updates.append({"range": "I48", "values": [[
        '=IF(\'Debt Manager\'!E14=0, "No Debt", TEXT(MIN(\'Debt Manager\'!I8:I12), "MMM YYYY"))'
    ]]})

    # Savings Goals (rows 51-54)
    for i in range(4):
        row = 51 + i
        goal_row = 8 + i
        updates.append({"range": f"D{row}", "values": [[f"='Savings Goals'!D{goal_row}"]]})
        updates.append({"range": f"E{row}", "values": [[f"='Savings Goals'!E{goal_row}"]]})
        updates.append({"range": f"F{row}", "values": [[f"='Savings Goals'!F{goal_row}"]]})
        updates.append({"range": f"G{row}", "values": [[f"='Savings Goals'!G{goal_row}"]]})

    # Forecasts (rows 57-60)
    for i in range(4):
        row = 57 + i
        fc_row = 8 + i
        updates.append({"range": f"D{row}", "values": [[f"='Forecasting Engine'!D{fc_row}"]]})
        updates.append({"range": f"E{row}", "values": [[f"='Forecasting Engine'!E{fc_row}"]]})
        updates.append({"range": f"F{row}", "values": [[f"='Forecasting Engine'!F{fc_row}"]]})
        updates.append({"range": f"G{row}", "values": [[f"='Forecasting Engine'!G{fc_row}"]]})
        updates.append({"range": f"H{row}", "values": [[f"='Forecasting Engine'!H{fc_row}"]]})

    # Alerts (row 63) — dynamic alerts
    updates.append({"range": "B63", "values": [[
        '=IF(\'Monthly Budget\'!E22>\'Monthly Budget\'!D22, "OVER BUDGET: Spending exceeds plan by $"&TEXT(\'Monthly Budget\'!E22-\'Monthly Budget\'!D22,"#,##0"), '
        '"Budget on track: $"&TEXT(\'Monthly Budget\'!D22-\'Monthly Budget\'!E22,"#,##0")&" remaining")'
    ]]})
    updates.append({"range": "B64", "values": [[
        '=IF(\'Debt Manager\'!E14>0, "Debt: $"&TEXT(\'Debt Manager\'!E14,"#,##0")&" remaining | Min payment: $"&TEXT(\'Debt Manager\'!G14,"#,##0")&"/mo", "No active debt")'
    ]]})
    updates.append({"range": "B65", "values": [[
        '=IF(\'Savings Goals\'!E13<\'Savings Goals\'!D13*0.25, "Savings below 25% of targets — increase contributions", '
        '"Savings progress: "&\'Savings Goals\'!G13&" of target")'
    ]]})

    # Health Score — weighted composite
    updates.append({"range": "L2", "values": [[
        '=ROUND('
        'IF(\'Monthly Budget\'!D22=0,50,COUNTIF(\'Monthly Budget\'!G8:G20,"Green")/COUNTA(\'Monthly Budget\'!G8:G20)*100)*0.25 + '
        'IF(\'Income\'!H16=0,50,MIN(100,\'Savings Goals\'!E13/MAX(1,\'Income\'!H16)*500))*0.20 + '
        'IF(\'Income\'!H16=0,50,IF(\'Debt Manager\'!E14=0,100,IF(\'Debt Manager\'!E14/(\'Income\'!H16*12)<0.1,100,IF(\'Debt Manager\'!E14/(\'Income\'!H16*12)<0.3,80,IF(\'Debt Manager\'!E14/(\'Income\'!H16*12)<0.5,60,40)))))*0.20 + '
        'IF(\'Savings Goals\'!D8=0,30,MIN(100,\'Savings Goals\'!E8/\'Savings Goals\'!D8*100))*0.15 + '
        'MIN(100,COUNTIF(\'Recurring Bills\'!H8:H10,"Yes")/MAX(1,COUNTA(\'Recurring Bills\'!H8:H10))*100+30)*0.10 + '
        'IF(\'Income\'!H16=0,30,IF((\'Income\'!H16-\'Recurring Bills\'!D12-\'Debt Manager\'!G14)/\'Income\'!H16>=0.3,100,IF((\'Income\'!H16-\'Recurring Bills\'!D12-\'Debt Manager\'!G14)/\'Income\'!H16>=0.15,80,IF((\'Income\'!H16-\'Recurring Bills\'!D12-\'Debt Manager\'!G14)/\'Income\'!H16>=0,60,20))))*0.10'
        ', 0)'
    ]]})

    ws.batch_update(updates)
    print("  Summary wired.")


# ============================================================
# ANALYTICS TAB — Charts and graphs
# ============================================================
def create_analytics():
    print("Creating Analytics tab...")
    ws = get_ws("Analytics", rows=80, cols=20)
    ws.clear()

    # --- Layout the data tables that charts will reference ---
    data = [
        [""] * 15,
        # Row 2: header
        ["", "ANALYTICS", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Visual breakdown of your financial position. All charts auto-update.", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 15,
        # Row 5: spacer
        [""] * 15,

        # --- CHART DATA: Budget by Category ---
        # Row 6
        ["", "Budget vs Actual by Category", "", "", "", "", "", "Spending Breakdown", "", "", "", "", "", "", ""],
        # Row 7: headers
        ["", "Category", "Budget", "Actual", "% Used", "", "", "Category", "Amount", "", "", "", "", "", ""],
        # Rows 8-20: data from Monthly Budget
        ["", "Housing", "='Monthly Budget'!D8", "='Monthly Budget'!E8", '=IF(C8=0,0,D8/C8)', "", "",
         "Housing", "='Monthly Budget'!E8", "", "", "", "", "", ""],
        ["", "Food", "='Monthly Budget'!D9", "='Monthly Budget'!E9", '=IF(C9=0,0,D9/C9)', "", "",
         "Food", "='Monthly Budget'!E9", "", "", "", "", "", ""],
        ["", "Transportation", "='Monthly Budget'!D10", "='Monthly Budget'!E10", '=IF(C10=0,0,D10/C10)', "", "",
         "Transportation", "='Monthly Budget'!E10", "", "", "", "", "", ""],
        ["", "Tuition", "='Monthly Budget'!D11", "='Monthly Budget'!E11", '=IF(C11=0,0,D11/C11)', "", "",
         "Tuition", "='Monthly Budget'!E11", "", "", "", "", "", ""],
        ["", "Startup", "='Monthly Budget'!D12", "='Monthly Budget'!E12", '=IF(C12=0,0,D12/C12)', "", "",
         "Startup", "='Monthly Budget'!E12", "", "", "", "", "", ""],
        ["", "Phone", "='Monthly Budget'!D13", "='Monthly Budget'!E13", '=IF(C13=0,0,D13/C13)', "", "",
         "Phone", "='Monthly Budget'!E13", "", "", "", "", "", ""],
        ["", "Subscriptions", "='Monthly Budget'!D14", "='Monthly Budget'!E14", '=IF(C14=0,0,D14/C14)', "", "",
         "Subscriptions", "='Monthly Budget'!E14", "", "", "", "", "", ""],
        ["", "Entertainment", "='Monthly Budget'!D15", "='Monthly Budget'!E15", '=IF(C15=0,0,D15/C15)', "", "",
         "Entertainment", "='Monthly Budget'!E15", "", "", "", "", "", ""],
        ["", "Savings", "='Monthly Budget'!D16", "='Monthly Budget'!E16", '=IF(C16=0,0,D16/C16)', "", "",
         "Savings", "='Monthly Budget'!E16", "", "", "", "", "", ""],
        ["", "Healthcare", "='Monthly Budget'!D17", "='Monthly Budget'!E17", '=IF(C17=0,0,D17/C17)', "", "",
         "Healthcare", "='Monthly Budget'!E17", "", "", "", "", "", ""],
        ["", "Personal", "='Monthly Budget'!D18", "='Monthly Budget'!E18", '=IF(C18=0,0,D18/C18)', "", "",
         "Personal", "='Monthly Budget'!E18", "", "", "", "", "", ""],
        ["", "Debt Payments", "='Monthly Budget'!D19", "='Monthly Budget'!E19", '=IF(C19=0,0,D19/C19)', "", "",
         "Debt", "='Monthly Budget'!E19", "", "", "", "", "", ""],
        ["", "Other", "='Monthly Budget'!D20", "='Monthly Budget'!E20", '=IF(C20=0,0,D20/C20)', "", "",
         "Other", "='Monthly Budget'!E20", "", "", "", "", "", ""],
        [""] * 15,

        # --- CHART DATA: Financial Position ---
        # Row 22
        ["", "Financial Position", "", "", "", "", "", "Net Worth Snapshot", "", "", "", "", "", "", ""],
        # Row 23
        ["", "Metric", "Amount", "", "", "", "", "Asset", "Value", "", "", "", "", "", ""],
        ["", "Total Cash", "='Accounts'!F14", "", "", "", "", "Cash", "='Accounts'!F14", "", "", "", "", "", ""],
        ["", "Total Debt", "='Debt Manager'!E14", "", "", "", "", "Debt", "='Debt Manager'!E14", "", "", "", "", "", ""],
        ["", "Net Worth", "=C24-C25", "", "", "", "", "Savings", "='Savings Goals'!E13", "", "", "", "", "", ""],
        ["", "Monthly Income", "='Income'!H16", "", "", "", "", "Net Worth", "=C26", "", "", "", "", "", ""],
        ["", "Monthly Expenses", "='Recurring Bills'!D12+'Debt Manager'!G14", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Monthly Surplus", "=C27-C28", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Savings Rate", '=IF(C27=0,"0%",TEXT(C29/C27,"0%"))', "", "", "", "", "", "", "", "", "", "", "", ""],
        [""] * 15,

        # --- CHART DATA: Savings Goals Progress ---
        # Row 32
        ["", "Savings Goals Progress", "", "", "", "", "", "Debt Breakdown", "", "", "", "", "", "", ""],
        ["", "Goal", "Target", "Current", "% Complete", "", "", "Debt", "Balance", "Interest", "", "", "", "", ""],
        ["", "Emergency Fund", "='Savings Goals'!D8", "='Savings Goals'!E8", '=IF(C34=0,0,D34/C34)', "", "",
         "='Debt Manager'!B8", "='Debt Manager'!E8", "='Debt Manager'!F8", "", "", "", "", ""],
        ["", "Tuition Fund", "='Savings Goals'!D9", "='Savings Goals'!E9", '=IF(C35=0,0,D35/C35)', "", "",
         "='Debt Manager'!B9", "='Debt Manager'!E9", "='Debt Manager'!F9", "", "", "", "", ""],
        ["", "Startup Fund", "='Savings Goals'!D10", "='Savings Goals'!E10", '=IF(C36=0,0,D36/C36)', "", "",
         "='Debt Manager'!B10", "='Debt Manager'!E10", "='Debt Manager'!F10", "", "", "", "", ""],
        ["", "Travel Fund", "='Savings Goals'!D11", "='Savings Goals'!E11", '=IF(C37=0,0,D37/C37)', "", "",
         "='Debt Manager'!B11", "='Debt Manager'!E11", "='Debt Manager'!F11", "", "", "", "", ""],
        [""] * 15,

        # --- CHART DATA: Forecast ---
        # Row 39
        ["", "Forecast Projections", "", "", "", "", "", "Monthly Cash Flow", "", "", "", "", "", "", ""],
        ["", "Period", "Income", "Expenses", "Savings", "Cash", "", "Flow", "Amount", "", "", "", "", "", ""],
        ["", "7 Days", "='Forecasting Engine'!D8", "='Forecasting Engine'!E8", "='Forecasting Engine'!F8", "='Forecasting Engine'!G8", "",
         "Income", "='Income'!H16", "", "", "", "", "", ""],
        ["", "30 Days", "='Forecasting Engine'!D9", "='Forecasting Engine'!E9", "='Forecasting Engine'!F9", "='Forecasting Engine'!G9", "",
         "Bills", "='Recurring Bills'!D12", "", "", "", "", "", ""],
        ["", "90 Days", "='Forecasting Engine'!D10", "='Forecasting Engine'!E10", "='Forecasting Engine'!F10", "='Forecasting Engine'!G10", "",
         "Debt Payments", "='Debt Manager'!G14", "", "", "", "", "", ""],
        ["", "1 Year", "='Forecasting Engine'!D11", "='Forecasting Engine'!E11", "='Forecasting Engine'!F11", "='Forecasting Engine'!G11", "",
         "Surplus", "=I41-I42-I43", "", "", "", "", "", ""],
        [""] * 15,

        # --- CHART DATA: Startup ---
        # Row 46
        ["", "Startup Costs (Rezlv)", "", "", "", "", "", "Account Balances", "", "", "", "", "", "", ""],
        ["", "Category", "Amount", "", "", "", "", "Account", "Balance", "", "", "", "", "", ""],
        ["", "Domains", "='Startup Expenses'!F22", "", "", "", "", "='Accounts'!B8", "='Accounts'!F8", "", "", "", "", "", ""],
        ["", "Hosting", "='Startup Expenses'!F23", "", "", "", "", "='Accounts'!B9", "='Accounts'!F9", "", "", "", "", "", ""],
        ["", "Claude", "='Startup Expenses'!F24", "", "", "", "", "='Accounts'!B10", "='Accounts'!F10", "", "", "", "", "", ""],
        ["", "OpenAI", "='Startup Expenses'!F25", "", "", "", "", "='Accounts'!B11", "='Accounts'!F11", "", "", "", "", "", ""],
        ["", "Marketing", "='Startup Expenses'!F26", "", "", "", "", "='Accounts'!B12", "='Accounts'!F12", "", "", "", "", "", ""],
        ["", "Tools", "='Startup Expenses'!F27", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Other", "='Startup Expenses'!F28", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Total", "='Startup Expenses'!F30", "", "", "", "", "", "", "", "", "", "", "", ""],
    ]

    ws.update(range_name="A1", values=data)

    # --- Apply formatting ---
    fmt_requests = []
    # Hide gridlines
    fmt_requests.append({
        "updateSheetProperties": {
            "properties": {"sheetId": ws.id, "gridProperties": {"hideGridlines": True}},
            "fields": "gridProperties.hideGridlines",
        }
    })

    def add_fmt(row, fmt, col_start=0, col_end=15):
        fmt_requests.append({
            "repeatCell": {
                "range": {"sheetId": ws.id, "startRowIndex": row, "endRowIndex": row + 1,
                          "startColumnIndex": col_start, "endColumnIndex": col_end},
                "cell": {"userEnteredFormat": fmt},
                "fields": "userEnteredFormat",
            }
        })

    # Header bar
    add_fmt(1, fmt_cell(bg=DARK_HEADER, fg=WHITE, bold=True, size=9))
    add_fmt(2, fmt_cell(bg=DARK_HEADER, fg={"red": 0.8, "green": 0.8, "blue": 0.8}, size=10))

    # Section titles (orange)
    section_rows = [5, 21, 31, 38, 45]
    for r in section_rows:
        add_fmt(r, fmt_cell(fg=ORANGE, bold=True, size=17), 1, 6)
        add_fmt(r, fmt_cell(fg=ORANGE, bold=True, size=17), 7, 12)

    # Column header rows (navy bold)
    header_rows = [6, 22, 32, 39, 46]
    for r in header_rows:
        add_fmt(r, fmt_cell(fg=NAVY, bold=True, size=11))

    # Data rows (peach)
    data_ranges = [
        range(7, 20),   # Budget
        range(23, 30),  # Financial position
        range(33, 37),  # Savings goals
        range(40, 44),  # Forecast
        range(47, 55),  # Startup + accounts
    ]
    for dr in data_ranges:
        for r in dr:
            add_fmt(r, fmt_cell(bg=PEACH, fg=DARK_GRAY, bold=True, size=10))

    # % columns format
    for r in range(7, 20):
        fmt_requests.append({
            "repeatCell": {
                "range": {"sheetId": ws.id, "startRowIndex": r, "endRowIndex": r + 1,
                          "startColumnIndex": 4, "endColumnIndex": 5},
                "cell": {"userEnteredFormat": {"numberFormat": {"type": "PERCENT", "pattern": "0%"}}},
                "fields": "userEnteredFormat.numberFormat",
            }
        })

    sh.batch_update({"requests": fmt_requests})

    # --- CREATE CHARTS ---
    print("  Creating charts...")
    chart_requests = []

    # Chart 1: Budget vs Actual (bar chart)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Budget vs Actual",
                    "basicChart": {
                        "chartType": "COLUMN",
                        "legendPosition": "BOTTOM_LEGEND",
                        "axis": [
                            {"position": "BOTTOM_AXIS", "title": "Category"},
                            {"position": "LEFT_AXIS", "title": "Amount ($)"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 7, "endRowIndex": 20,
                             "startColumnIndex": 1, "endColumnIndex": 2}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 7, "endRowIndex": 20,
                                 "startColumnIndex": 2, "endColumnIndex": 3}
                            ]}}, "targetAxis": "LEFT_AXIS",
                             "color": {"red": 0.2, "green": 0.29, "blue": 0.38}},
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 7, "endRowIndex": 20,
                                 "startColumnIndex": 3, "endColumnIndex": 4}
                            ]}}, "targetAxis": "LEFT_AXIS",
                             "color": {"red": 0.957, "green": 0.396, "blue": 0.141}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 55, "columnIndex": 1},
                    "widthPixels": 700, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 2: Spending Breakdown (pie chart)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Spending Breakdown",
                    "pieChart": {
                        "legendPosition": "RIGHT_LEGEND",
                        "domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 7, "endRowIndex": 20,
                             "startColumnIndex": 7, "endColumnIndex": 8}
                        ]}},
                        "series": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 7, "endRowIndex": 20,
                             "startColumnIndex": 8, "endColumnIndex": 9}
                        ]}},
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 55, "columnIndex": 8},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 3: Net Worth Breakdown (bar chart)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Net Worth Snapshot",
                    "basicChart": {
                        "chartType": "COLUMN",
                        "legendPosition": "NO_LEGEND",
                        "axis": [
                            {"position": "BOTTOM_AXIS"},
                            {"position": "LEFT_AXIS", "title": "$"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 23, "endRowIndex": 27,
                             "startColumnIndex": 7, "endColumnIndex": 8}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 23, "endRowIndex": 27,
                                 "startColumnIndex": 8, "endColumnIndex": 9}
                            ]}}, "color": {"red": 0.2, "green": 0.5, "blue": 0.38}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 73, "columnIndex": 1},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 4: Savings Goals Progress (stacked bar)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Savings Goals Progress",
                    "basicChart": {
                        "chartType": "BAR",
                        "legendPosition": "BOTTOM_LEGEND",
                        "stackedType": "STACKED",
                        "axis": [
                            {"position": "BOTTOM_AXIS", "title": "$"},
                            {"position": "LEFT_AXIS"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 33, "endRowIndex": 37,
                             "startColumnIndex": 1, "endColumnIndex": 2}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 33, "endRowIndex": 37,
                                 "startColumnIndex": 3, "endColumnIndex": 4}
                            ]}}, "color": {"red": 0.957, "green": 0.396, "blue": 0.141}},
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 33, "endRowIndex": 37,
                                 "startColumnIndex": 2, "endColumnIndex": 3}
                            ]}}, "color": {"red": 0.92, "green": 0.93, "blue": 0.94}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 73, "columnIndex": 8},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 5: Forecast Projections (line chart)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Forecast — Cash Position Over Time",
                    "basicChart": {
                        "chartType": "LINE",
                        "legendPosition": "BOTTOM_LEGEND",
                        "axis": [
                            {"position": "BOTTOM_AXIS"},
                            {"position": "LEFT_AXIS", "title": "$"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                             "startColumnIndex": 1, "endColumnIndex": 2}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                                 "startColumnIndex": 2, "endColumnIndex": 3}
                            ]}}, "color": {"red": 0.2, "green": 0.6, "blue": 0.3}},
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                                 "startColumnIndex": 3, "endColumnIndex": 4}
                            ]}}, "color": {"red": 0.9, "green": 0.3, "blue": 0.3}},
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                                 "startColumnIndex": 5, "endColumnIndex": 6}
                            ]}}, "color": {"red": 0.2, "green": 0.29, "blue": 0.38}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 91, "columnIndex": 1},
                    "widthPixels": 700, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 6: Monthly Cash Flow (waterfall-style bar)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Monthly Cash Flow",
                    "basicChart": {
                        "chartType": "COLUMN",
                        "legendPosition": "NO_LEGEND",
                        "axis": [
                            {"position": "BOTTOM_AXIS"},
                            {"position": "LEFT_AXIS", "title": "$"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                             "startColumnIndex": 7, "endColumnIndex": 8}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 40, "endRowIndex": 44,
                                 "startColumnIndex": 8, "endColumnIndex": 9}
                            ]}}, "color": {"red": 0.2, "green": 0.29, "blue": 0.38}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 91, "columnIndex": 8},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 7: Startup Costs (pie)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Startup Costs (Rezlv)",
                    "pieChart": {
                        "legendPosition": "RIGHT_LEGEND",
                        "domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 47, "endRowIndex": 54,
                             "startColumnIndex": 1, "endColumnIndex": 2}
                        ]}},
                        "series": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 47, "endRowIndex": 54,
                             "startColumnIndex": 2, "endColumnIndex": 3}
                        ]}},
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 109, "columnIndex": 1},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    # Chart 8: Account Balances (bar)
    chart_requests.append({
        "addChart": {
            "chart": {
                "spec": {
                    "title": "Account Balances",
                    "basicChart": {
                        "chartType": "BAR",
                        "legendPosition": "NO_LEGEND",
                        "axis": [
                            {"position": "BOTTOM_AXIS", "title": "$"},
                            {"position": "LEFT_AXIS"},
                        ],
                        "domains": [{"domain": {"sourceRange": {"sources": [
                            {"sheetId": ws.id, "startRowIndex": 47, "endRowIndex": 52,
                             "startColumnIndex": 7, "endColumnIndex": 8}
                        ]}}}],
                        "series": [
                            {"series": {"sourceRange": {"sources": [
                                {"sheetId": ws.id, "startRowIndex": 47, "endRowIndex": 52,
                                 "startColumnIndex": 8, "endColumnIndex": 9}
                            ]}}, "color": {"red": 0.957, "green": 0.396, "blue": 0.141}},
                        ],
                        "headerCount": 0,
                    },
                },
                "position": {"overlayPosition": {
                    "anchorCell": {"sheetId": ws.id, "rowIndex": 109, "columnIndex": 8},
                    "widthPixels": 500, "heightPixels": 350,
                }},
            }
        }
    })

    sh.batch_update({"requests": chart_requests})
    print("  Analytics tab with 8 charts created.")


# ============================================================
# RUN
# ============================================================
if __name__ == "__main__":
    import time
    print("Wiring up all formulas and calculations...\n")
    wireup_transactions()
    wireup_monthly_budget()
    wireup_accounts()
    wireup_bills()
    time.sleep(5)
    wireup_savings()
    wireup_debt()
    wireup_income()
    wireup_forecasting()
    time.sleep(5)
    wireup_startup()
    wireup_summary()
    time.sleep(5)
    create_analytics()
    print("\nAll tabs wired. Analytics tab created with 8 charts.")

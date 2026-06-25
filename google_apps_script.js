// ============================================================
// PERSONAL CFO — SUPABASE ↔ GOOGLE SHEETS SYNC
//
// Install: Google Sheet → Extensions → Apps Script → paste this
// Then: Run → setupTriggers() to auto-sync every 1 minute
// ============================================================

const SUPABASE_URL = "YOUR_SUPABASE_URL";
const SUPABASE_KEY = "YOUR_SUPABASE_KEY";

function supabaseGet(table, query) {
  const url = SUPABASE_URL + "/rest/v1/" + table + (query ? "?" + query : "");
  const options = {
    method: "get",
    headers: {
      "apikey": SUPABASE_KEY,
      "Authorization": "Bearer " + SUPABASE_KEY,
      "Content-Type": "application/json",
    },
    muteHttpExceptions: true,
  };
  const resp = UrlFetchApp.fetch(url, options);
  return JSON.parse(resp.getContentText());
}

function supabaseUpsert(table, data) {
  const url = SUPABASE_URL + "/rest/v1/" + table;
  const options = {
    method: "post",
    headers: {
      "apikey": SUPABASE_KEY,
      "Authorization": "Bearer " + SUPABASE_KEY,
      "Content-Type": "application/json",
      "Prefer": "resolution=merge-duplicates",
    },
    payload: JSON.stringify(data),
    muteHttpExceptions: true,
  };
  return UrlFetchApp.fetch(url, options);
}

function supabaseDelete(table, column, value) {
  const url = SUPABASE_URL + "/rest/v1/" + table + "?" + column + "=eq." + encodeURIComponent(value);
  const options = {
    method: "delete",
    headers: {
      "apikey": SUPABASE_KEY,
      "Authorization": "Bearer " + SUPABASE_KEY,
    },
    muteHttpExceptions: true,
  };
  return UrlFetchApp.fetch(url, options);
}

// ============================================================
// MASTER SYNC — pulls all Supabase tables into sheets
// ============================================================

function syncAll() {
  syncAccounts();
  syncMonthlyBudget();
  syncTransactions();
  syncDebts();
  syncIncomeSources();
  syncRecurringBills();
  syncSavingsGoals();
  syncStartupExpenses();
  syncForecastingEngine();
  syncFinancialDecisions();
  syncSummaryDashboard();
  SpreadsheetApp.getActive().toast("Supabase sync complete", "CFO Engine", 3);
}

// ============================================================
// TAB: Accounts (rows 8-12)
// ============================================================

function syncAccounts() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Accounts");
  if (!ws) return;

  const rows = supabaseGet("accounts", "order=name.asc");

  // Clear data rows (keep headers rows 1-7)
  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.name || "");
    ws.getRange(r, 4).setValue(row.institution || "");
    ws.getRange(r, 5).setValue(row.account_type || "");
    ws.getRange(r, 6).setValue(row.current_balance || 0);
    ws.getRange(r, 7).setValue(row.last_updated || "");
  });

  // Total formulas
  const count = rows.length;
  if (count > 0) {
    ws.getRange(8 + count + 1, 2).setValue("Total");
    ws.getRange(8 + count + 1, 6).setFormula("=SUM(F8:F" + (7 + count) + ")");
    ws.getRange(8 + count + 2, 2).setValue("Cash Position");
    ws.getRange(8 + count + 2, 6).setFormula(
      '=SUMIFS(F8:F' + (7 + count) + ', E8:E' + (7 + count) + ', "Checking") + ' +
      'SUMIFS(F8:F' + (7 + count) + ', E8:E' + (7 + count) + ', "Savings") + ' +
      'SUMIFS(F8:F' + (7 + count) + ', E8:E' + (7 + count) + ', "Cash")'
    );
  }
}

// ============================================================
// TAB: Monthly Budget (rows 8-20)
// ============================================================

function syncMonthlyBudget() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Monthly Budget");
  if (!ws) return;

  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth() + 1;
  const rows = supabaseGet("monthly_budget", "year=eq." + year + "&month=eq." + month + "&order=category.asc");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.category || "");
    ws.getRange(r, 4).setValue(row.budgeted || 0);
    ws.getRange(r, 5).setValue(row.actual || 0);
    ws.getRange(r, 6).setFormula("=D" + r + "-E" + r);
    ws.getRange(r, 7).setFormula(
      '=IF(D' + r + '=0, IF(E' + r + '>0,"Red","Green"), IF(E' + r + '/D' + r + '<=0.75,"Green", IF(E' + r + '/D' + r + '<=1,"Yellow","Red")))'
    );
  });

  // Totals
  const count = rows.length;
  if (count > 0) {
    const totRow = 8 + count + 1;
    ws.getRange(totRow, 2).setValue("Totals");
    ws.getRange(totRow, 4).setFormula("=SUM(D8:D" + (7 + count) + ")");
    ws.getRange(totRow, 5).setFormula("=SUM(E8:E" + (7 + count) + ")");
    ws.getRange(totRow, 6).setFormula("=SUM(F8:F" + (7 + count) + ")");
  }
}

// ============================================================
// TAB: Transactions (rows 6+)
// ============================================================

function syncTransactions() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Transactions");
  if (!ws) return;

  const rows = supabaseGet("transactions", "order=date.desc&limit=500");

  if (ws.getLastRow() > 5) ws.getRange(6, 1, ws.getLastRow() - 5, 13).clearContent();

  rows.forEach(function(row, i) {
    const r = 6 + i;
    ws.getRange(r, 2).setValue(row.id || "");
    ws.getRange(r, 3).setValue(row.date || "");
    ws.getRange(r, 4).setValue(row.merchant || "");
    ws.getRange(r, 5).setValue(row.category || "");
    ws.getRange(r, 6).setValue(row.subcategory || "");
    ws.getRange(r, 7).setValue(row.amount || 0);
    ws.getRange(r, 8).setValue(row.account || "");
    ws.getRange(r, 9).setValue(row.payment_method || "");
    ws.getRange(r, 10).setValue(row.notes || "");
    ws.getRange(r, 11).setValue(row.source || "");
    ws.getRange(r, 12).setValue(row.created_at || "");
  });
}

// ============================================================
// TAB: Debt Manager (rows 8+)
// ============================================================

function syncDebts() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Debt Manager");
  if (!ws) return;

  const rows = supabaseGet("debts", "order=balance.desc");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No debts recorded.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.name || "");
    ws.getRange(r, 4).setValue(row.debt_type || "");
    ws.getRange(r, 5).setValue(row.balance || 0);
    ws.getRange(r, 6).setValue((row.interest_rate || 0) + "%");
    ws.getRange(r, 7).setValue(row.minimum_payment || 0);
    // Recommended payment formula (24-month payoff)
    ws.getRange(r, 8).setFormula(
      '=IF(E' + r + '=0, 0, IF(VALUE(SUBSTITUTE(F' + r + ',"%",""))=0, E' + r + '/24, PMT(VALUE(SUBSTITUTE(F' + r + ',"%",""))/100/12, 24, -E' + r + ')))'
    );
    ws.getRange(r, 9).setValue(row.payoff_date || "");
    // Interest cost
    ws.getRange(r, 10).setFormula('=IF(E' + r + '=0, 0, H' + r + '*24-E' + r + ')');
  });

  // Total row
  const count = rows.length;
  const totRow = 8 + count + 1;
  ws.getRange(totRow, 2).setValue("Total Debt");
  ws.getRange(totRow, 5).setFormula("=SUM(E8:E" + (7 + count) + ")");
  ws.getRange(totRow, 7).setFormula("=SUM(G8:G" + (7 + count) + ")");
  ws.getRange(totRow, 8).setFormula("=SUM(H8:H" + (7 + count) + ")");
  ws.getRange(totRow, 10).setFormula("=SUM(J8:J" + (7 + count) + ")");
}

// ============================================================
// TAB: Income (rows 8+)
// ============================================================

function syncIncomeSources() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Income");
  if (!ws) return;

  const rows = supabaseGet("income_sources", "order=source.asc");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No income sources recorded.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.source || "");
    ws.getRange(r, 4).setValue(row.income_type || "");
    ws.getRange(r, 5).setValue(row.amount || 0);
    ws.getRange(r, 6).setValue(row.frequency || "");
    ws.getRange(r, 7).setValue(row.expected_date || "");
    // Monthly equivalent
    ws.getRange(r, 8).setFormula(
      '=IF(F' + r + '="Weekly", E' + r + '*4.33, IF(F' + r + '="Bi-Weekly", E' + r + '*2.17, IF(F' + r + '="Monthly", E' + r + ', IF(F' + r + '="One-Time", 0, E' + r + '))))'
    );
  });

  // Total row
  const count = rows.length;
  const totRow = 8 + count + 1;
  ws.getRange(totRow, 2).setValue("Total Monthly Income");
  ws.getRange(totRow, 5).setFormula("=SUM(E8:E" + (7 + count) + ")");
  ws.getRange(totRow, 8).setFormula("=SUM(H8:H" + (7 + count) + ")");
}

// ============================================================
// TAB: Recurring Bills (rows 8+)
// ============================================================

function syncRecurringBills() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Recurring Bills");
  if (!ws) return;

  const rows = supabaseGet("recurring_bills", "order=due_date.asc");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No recurring bills recorded.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.name || "");
    ws.getRange(r, 4).setValue(row.amount || 0);
    ws.getRange(r, 5).setValue(row.due_date || "");
    ws.getRange(r, 6).setValue(row.category || "");
    ws.getRange(r, 7).setValue(row.status || "Active");
    ws.getRange(r, 8).setValue(row.autopay ? "Yes" : "No");
    // Days until due
    ws.getRange(r, 9).setFormula(
      '=IF(E' + r + '-DAY(TODAY())>=0, E' + r + '-DAY(TODAY()), E' + r + '+30-DAY(TODAY()))'
    );
  });

  // Total row
  const count = rows.length;
  const totRow = 8 + count + 1;
  ws.getRange(totRow, 2).setValue("Total Monthly Bills");
  ws.getRange(totRow, 4).setFormula("=SUM(D8:D" + (7 + count) + ")");
}

// ============================================================
// TAB: Savings Goals (rows 8+)
// ============================================================

function syncSavingsGoals() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Savings Goals");
  if (!ws) return;

  const rows = supabaseGet("savings_goals", "order=name.asc");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No savings goals recorded.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.name || "");
    ws.getRange(r, 4).setValue(row.target || 0);
    ws.getRange(r, 5).setValue(row.current || 0);
    ws.getRange(r, 6).setFormula("=D" + r + "-E" + r);
    ws.getRange(r, 7).setFormula('=IF(D' + r + '=0, "0%", TEXT(E' + r + '/D' + r + ', "0%"))');
    ws.getRange(r, 8).setValue(row.projected_completion_date || "N/A");
  });

  // Total row
  const count = rows.length;
  const totRow = 8 + count + 1;
  ws.getRange(totRow, 2).setValue("Total");
  ws.getRange(totRow, 4).setFormula("=SUM(D8:D" + (7 + count) + ")");
  ws.getRange(totRow, 5).setFormula("=SUM(E8:E" + (7 + count) + ")");
  ws.getRange(totRow, 6).setFormula("=SUM(F8:F" + (7 + count) + ")");
  ws.getRange(totRow, 7).setFormula('=IF(D' + totRow + '=0,"0%",TEXT(E' + totRow + '/D' + totRow + ',"0%"))');
}

// ============================================================
// TAB: Startup Expenses (rows 8+)
// ============================================================

function syncStartupExpenses() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Startup Expenses");
  if (!ws) return;

  const rows = supabaseGet("transactions", "category=eq.Startup&order=date.desc&limit=100");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No startup expenses recorded.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.date || "");
    ws.getRange(r, 4).setValue(row.merchant || "");
    ws.getRange(r, 5).setValue(row.subcategory || "");
    ws.getRange(r, 6).setValue(row.amount || 0);
    ws.getRange(r, 7).setValue(row.notes || "");
  });

  // Subcategory breakdown
  const count = rows.length;
  const breakRow = Math.max(8 + count + 2, 20);
  ws.getRange(breakRow, 2).setValue("MONTHLY BREAKDOWN");
  const subcats = ["Domains", "Hosting", "Claude", "OpenAI", "Marketing", "Tools", "Other"];
  subcats.forEach(function(sub, i) {
    const r = breakRow + 2 + i;
    ws.getRange(r, 2).setValue(sub);
    ws.getRange(r, 6).setFormula(
      '=SUMIFS(F8:F' + (7 + count) + ', E8:E' + (7 + count) + ', B' + r + ')'
    );
  });
  const totalRow = breakRow + 2 + subcats.length + 1;
  ws.getRange(totalRow, 2).setValue("Total");
  ws.getRange(totalRow, 6).setFormula("=SUM(F8:F" + (7 + count) + ")");
}

// ============================================================
// TAB: Forecasting Engine (rows 8-11)
// ============================================================

function syncForecastingEngine() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Forecasting Engine");
  if (!ws) return;

  // Pull live data for calculations
  var income = supabaseGet("income_sources", "");
  var bills = supabaseGet("recurring_bills", "");
  var debts = supabaseGet("debts", "");
  var accounts = supabaseGet("accounts", "");
  var goals = supabaseGet("savings_goals", "");

  // Calculate monthly totals
  var monthlyIncome = 0;
  income.forEach(function(s) {
    var amt = s.amount || 0;
    if (s.frequency === "Weekly") monthlyIncome += amt * 4.33;
    else if (s.frequency === "Bi-Weekly") monthlyIncome += amt * 2.17;
    else if (s.frequency === "Monthly") monthlyIncome += amt;
  });

  var monthlyBills = 0;
  bills.forEach(function(b) { monthlyBills += b.amount || 0; });

  var monthlyDebt = 0;
  debts.forEach(function(d) { monthlyDebt += d.minimum_payment || 0; });

  var totalCash = 0;
  accounts.forEach(function(a) {
    if (["Checking", "Savings", "Cash"].indexOf(a.account_type) >= 0) totalCash += a.current_balance || 0;
  });

  var totalDebt = 0;
  debts.forEach(function(d) { totalDebt += d.balance || 0; });

  var totalSaved = 0;
  goals.forEach(function(g) { totalSaved += g.current || 0; });

  var monthlyOut = monthlyBills + monthlyDebt;

  var periods = [
    { row: 8, label: "7 Days", months: 7 / 30 },
    { row: 9, label: "30 Days", months: 1 },
    { row: 10, label: "90 Days", months: 3 },
    { row: 11, label: "1 Year", months: 12 },
  ];

  periods.forEach(function(p) {
    var expIncome = Math.round(monthlyIncome * p.months * 100) / 100;
    var expExpenses = Math.round(monthlyOut * p.months * 100) / 100;
    var expSavings = Math.round((monthlyIncome - monthlyOut) * p.months * 100) / 100;
    var cashPos = Math.round((totalCash + expIncome - expExpenses) * 100) / 100;
    var debtPos = Math.round((totalDebt - monthlyDebt * p.months) * 100) / 100;
    var savingsPos = Math.round((totalSaved + Math.max(0, expSavings)) * 100) / 100;

    ws.getRange(p.row, 2).setValue(p.label);
    ws.getRange(p.row, 4).setValue(expIncome);
    ws.getRange(p.row, 5).setValue(expExpenses);
    ws.getRange(p.row, 6).setValue(expSavings);
    ws.getRange(p.row, 7).setValue(cashPos);
    ws.getRange(p.row, 8).setValue(debtPos);
    ws.getRange(p.row, 9).setValue(savingsPos);
  });
}

// ============================================================
// TAB: Financial Decisions (rows 8+)
// ============================================================

function syncFinancialDecisions() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Financial Decisions");
  if (!ws) return;

  const rows = supabaseGet("financial_decisions", "order=date.desc&limit=50");

  if (ws.getLastRow() > 7) ws.getRange(8, 1, ws.getLastRow() - 7, 13).clearContent();

  if (rows.length === 0) {
    ws.getRange(8, 2).setValue("No decisions recorded yet.");
    return;
  }

  rows.forEach(function(row, i) {
    const r = 8 + i;
    ws.getRange(r, 2).setValue(row.date || row.decision_date || "");
    ws.getRange(r, 4).setValue(row.recommendation || "");
    ws.getRange(r, 5).setValue(row.reason || "");
    ws.getRange(r, 6).setValue(row.category || "");
    ws.getRange(r, 7).setValue(row.impact || "");
    ws.getRange(r, 8).setValue(row.status || "");
  });
}

// ============================================================
// TAB: Summary — pull key metrics from Supabase
// ============================================================

function syncSummaryDashboard() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Summary");
  if (!ws) return;

  var accounts = supabaseGet("accounts", "");
  var debts = supabaseGet("debts", "");
  var goals = supabaseGet("savings_goals", "order=name.asc");
  var income = supabaseGet("income_sources", "");
  var bills = supabaseGet("recurring_bills", "");

  // Cash position
  var totalCash = 0;
  accounts.forEach(function(a) {
    if (["Checking", "Savings", "Cash"].indexOf(a.account_type) >= 0) totalCash += a.current_balance || 0;
  });

  // Debt
  var totalDebt = 0, monthlyDebtPay = 0;
  debts.forEach(function(d) {
    totalDebt += d.balance || 0;
    monthlyDebtPay += d.minimum_payment || 0;
  });

  // Income
  var monthlyIncome = 0;
  income.forEach(function(s) {
    var amt = s.amount || 0;
    if (s.frequency === "Weekly") monthlyIncome += amt * 4.33;
    else if (s.frequency === "Bi-Weekly") monthlyIncome += amt * 2.17;
    else if (s.frequency === "Monthly") monthlyIncome += amt;
  });

  // --- Executive Dashboard section ---
  // Row 46: Cash Position
  ws.getRange(46, 3).setValue(totalCash);
  // Row 46-48: Debt
  ws.getRange(46, 9).setValue(totalDebt);
  ws.getRange(47, 9).setValue(monthlyDebtPay);
  ws.getRange(48, 9).setValue(totalDebt === 0 ? "No Debt" : "See Debt Manager");

  // Savings Goals (rows 51-54)
  goals.forEach(function(g, i) {
    if (i >= 4) return;
    var r = 51 + i;
    ws.getRange(r, 2).setValue(g.name || "");
    ws.getRange(r, 4).setValue(g.target || 0);
    ws.getRange(r, 5).setValue(g.current || 0);
    ws.getRange(r, 6).setFormula("=D" + r + "-E" + r);
    ws.getRange(r, 7).setFormula('=IF(D' + r + '=0,"0%",TEXT(E' + r + '/D' + r + ',"0%"))');
  });

  // End balance = total of all accounts
  var totalAll = 0;
  accounts.forEach(function(a) { totalAll += a.current_balance || 0; });
  ws.getRange(17, 5).setValue(totalAll);

  // Alerts
  var now = new Date();
  var alerts = [];

  // Budget alerts
  var budgetRows = supabaseGet("monthly_budget", "year=eq." + now.getFullYear() + "&month=eq." + (now.getMonth() + 1));
  budgetRows.forEach(function(b) {
    if (b.budgeted > 0 && b.actual > b.budgeted) {
      alerts.push(b.category + " budget exceeded: $" + b.actual.toFixed(2) + " / $" + b.budgeted.toFixed(2));
    }
  });

  // Bill alerts
  bills.forEach(function(b) {
    var daysUntil = b.due_date - now.getDate();
    if (daysUntil < 0) daysUntil += 30;
    if (daysUntil <= 3 && daysUntil >= 0) {
      alerts.push(b.name + " due in " + daysUntil + " days");
    }
  });

  if (alerts.length === 0) alerts.push("No alerts — finances on track.");

  // Write alerts starting row 63
  ws.getRange(63, 2, 5, 1).clearContent();
  alerts.forEach(function(a, i) {
    ws.getRange(63 + i, 2).setValue(a);
  });
}

// ============================================================
// REVERSE SYNC — push edits FROM sheets TO Supabase
// ============================================================

function pushAccountsToSupabase() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Accounts");
  if (!ws) return;

  const existing = supabaseGet("accounts", "order=name.asc");

  existing.forEach(function(acct, i) {
    var r = 8 + i;
    var newBalance = ws.getRange(r, 6).getValue();
    if (newBalance !== acct.current_balance) {
      supabaseUpsert("accounts", {
        id: acct.id,
        name: acct.name,
        institution: acct.institution,
        account_type: acct.account_type,
        current_balance: newBalance,
        last_updated: new Date().toISOString(),
      });
    }
  });
  SpreadsheetApp.getActive().toast("Account balances pushed to Supabase", "CFO Engine", 3);
}

function pushBudgetsToSupabase() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Monthly Budget");
  if (!ws) return;

  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth() + 1;
  const existing = supabaseGet("monthly_budget", "year=eq." + year + "&month=eq." + month + "&order=category.asc");

  existing.forEach(function(b, i) {
    var r = 8 + i;
    var newBudget = ws.getRange(r, 4).getValue();
    if (newBudget !== b.budgeted) {
      supabaseUpsert("monthly_budget", {
        id: b.id,
        year: year,
        month: month,
        category: b.category,
        budgeted: newBudget,
        actual: b.actual,
      });
    }
  });
  SpreadsheetApp.getActive().toast("Budget amounts pushed to Supabase", "CFO Engine", 3);
}

function pushSavingsGoalsToSupabase() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ws = ss.getSheetByName("Savings Goals");
  if (!ws) return;

  const existing = supabaseGet("savings_goals", "order=name.asc");

  existing.forEach(function(g, i) {
    var r = 8 + i;
    var newTarget = ws.getRange(r, 4).getValue();
    var newCurrent = ws.getRange(r, 5).getValue();
    if (newTarget !== g.target || newCurrent !== g.current) {
      supabaseUpsert("savings_goals", {
        id: g.id,
        name: g.name,
        target: newTarget,
        current: newCurrent,
      });
    }
  });
  SpreadsheetApp.getActive().toast("Savings goals pushed to Supabase", "CFO Engine", 3);
}

// ============================================================
// CUSTOM MENU
// ============================================================

function onOpen() {
  SpreadsheetApp.getUi().createMenu("CFO Engine")
    .addItem("Sync All from Supabase", "syncAll")
    .addSeparator()
    .addItem("Sync Accounts", "syncAccounts")
    .addItem("Sync Budget", "syncMonthlyBudget")
    .addItem("Sync Transactions", "syncTransactions")
    .addItem("Sync Debts", "syncDebts")
    .addItem("Sync Income", "syncIncomeSources")
    .addItem("Sync Bills", "syncRecurringBills")
    .addItem("Sync Savings Goals", "syncSavingsGoals")
    .addItem("Sync Startup Expenses", "syncStartupExpenses")
    .addItem("Sync Forecasts", "syncForecastingEngine")
    .addItem("Sync Decisions", "syncFinancialDecisions")
    .addSeparator()
    .addSubMenu(SpreadsheetApp.getUi().createMenu("Push to Supabase")
      .addItem("Push Account Balances", "pushAccountsToSupabase")
      .addItem("Push Budget Amounts", "pushBudgetsToSupabase")
      .addItem("Push Savings Goals", "pushSavingsGoalsToSupabase")
    )
    .addSeparator()
    .addItem("Setup Auto-Sync (every 1 min)", "setupTriggers")
    .addItem("Remove Auto-Sync", "removeTriggers")
    .toUi();
}

// ============================================================
// AUTO-SYNC TRIGGERS
// ============================================================

function setupTriggers() {
  removeTriggers();
  ScriptApp.newTrigger("syncAll")
    .timeBased()
    .everyMinutes(1)
    .create();
  ScriptApp.newTrigger("onOpen")
    .forSpreadsheet(SpreadsheetApp.getActive())
    .onOpen()
    .create();
  SpreadsheetApp.getActive().toast("Auto-sync set up: every 1 minute", "CFO Engine", 5);
}

function removeTriggers() {
  var triggers = ScriptApp.getProjectTriggers();
  triggers.forEach(function(t) { ScriptApp.deleteTrigger(t); });
}

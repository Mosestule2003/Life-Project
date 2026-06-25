// ============================================================
// CFO MOBILE API — Google Apps Script Web App
//
// This turns your Google Sheet into a REST API that you can
// call from your phone, from Claude, from Gemini, from anywhere.
//
// Deploy: Extensions → Apps Script → paste this into a NEW script
// Then: Deploy → New Deployment → Web App → Anyone → Deploy
// Copy the URL — that's your CFO API endpoint.
//
// Usage from phone/AI:
//   GET: https://script.google.com/macros/s/YOUR_ID/exec?action=snapshot
//   POST: https://script.google.com/macros/s/YOUR_ID/exec
//         body: {"message": "I spent $17 at Starbucks"}
// ============================================================

const SUPABASE_URL = "YOUR_SUPABASE_URL";
const SUPABASE_KEY = "YOUR_SUPABASE_KEY";
const OPENROUTER_API_KEY = "YOUR_OPENROUTER_API_KEY";
const OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions";

// --- Supabase helpers ---

function sbGet(table, query) {
  var url = SUPABASE_URL + "/rest/v1/" + table + (query ? "?" + query : "");
  var resp = UrlFetchApp.fetch(url, {
    headers: {"apikey": SUPABASE_KEY, "Authorization": "Bearer " + SUPABASE_KEY},
    muteHttpExceptions: true,
  });
  return JSON.parse(resp.getContentText());
}

function sbInsert(table, data) {
  UrlFetchApp.fetch(SUPABASE_URL + "/rest/v1/" + table, {
    method: "post",
    headers: {
      "apikey": SUPABASE_KEY,
      "Authorization": "Bearer " + SUPABASE_KEY,
      "Content-Type": "application/json",
      "Prefer": "resolution=merge-duplicates",
    },
    payload: JSON.stringify(data),
    muteHttpExceptions: true,
  });
}

function sbUpdate(table, id, data) {
  UrlFetchApp.fetch(SUPABASE_URL + "/rest/v1/" + table + "?id=eq." + id, {
    method: "patch",
    headers: {
      "apikey": SUPABASE_KEY,
      "Authorization": "Bearer " + SUPABASE_KEY,
      "Content-Type": "application/json",
    },
    payload: JSON.stringify(data),
    muteHttpExceptions: true,
  });
}

function generateUUID() {
  return Utilities.getUuid();
}

// --- AI helper ---

function askAI(prompt, context) {
  var models = [
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "google/gemma-4-31b-it:free",
    "openai/gpt-oss-120b:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
  ];

  for (var m = 0; m < models.length; m++) {
    try {
      var resp = UrlFetchApp.fetch(OPENROUTER_URL, {
        method: "post",
        headers: {
          "Authorization": "Bearer " + OPENROUTER_API_KEY,
          "Content-Type": "application/json",
        },
        payload: JSON.stringify({
          model: models[m],
          messages: [
            {role: "system", content: "You are a Personal CFO. Analyze the financial data and give specific, actionable advice. Be concise."},
            {role: "user", content: "FINANCIAL DATA:\n" + context + "\n\nQUESTION:\n" + prompt},
          ],
        }),
        muteHttpExceptions: true,
      });

      var code = resp.getResponseCode();
      if (code === 429) continue;
      var data = JSON.parse(resp.getContentText());
      if (data.choices && data.choices[0]) return data.choices[0].message.content;
    } catch (e) {
      continue;
    }
  }
  return "All AI models are temporarily rate limited. Try again in 30 seconds.";
}

// --- Core actions ---

function recordExpense(amount, merchant, account) {
  var cats = {
    starbucks: ["Food","Coffee"], "tim hortons": ["Food","Coffee"], mcdonalds: ["Food","Fast Food"],
    "uber eats": ["Food","Delivery"], walmart: ["Food","Groceries"], amazon: ["Personal","Shopping"],
    netflix: ["Subscriptions","Streaming"], spotify: ["Subscriptions","Streaming"],
    openai: ["Startup","OpenAI"], uber: ["Transportation","Rideshare"],
  };

  var category = "Other", subcategory = null;
  var ml = merchant.toLowerCase();
  for (var key in cats) {
    if (ml.indexOf(key) >= 0) {
      category = cats[key][0];
      subcategory = cats[key][1];
      break;
    }
  }

  var txn = {
    id: generateUUID(),
    date: new Date().toISOString().split("T")[0],
    merchant: merchant,
    category: category,
    subcategory: subcategory,
    amount: amount,
    account: account || "TD Checking",
    source: "Mobile",
    created_at: new Date().toISOString(),
  };
  sbInsert("transactions", txn);

  // Update budget actuals
  var now = new Date();
  var budgets = sbGet("monthly_budget", "year=eq." + now.getFullYear() + "&month=eq." + (now.getMonth()+1) + "&category=eq." + encodeURIComponent(category));
  if (budgets.length > 0) {
    sbUpdate("monthly_budget", budgets[0].id, {actual: (budgets[0].actual || 0) + amount});
  }

  return {
    status: "recorded",
    merchant: merchant,
    amount: amount,
    category: category,
    account: txn.account,
  };
}

function updateBalance(accountName, amount) {
  var accounts = sbGet("accounts", "order=name.asc");
  var matched = null;
  var nameLower = accountName.toLowerCase();
  for (var i = 0; i < accounts.length; i++) {
    if (accounts[i].name.toLowerCase().indexOf(nameLower) >= 0) {
      matched = accounts[i];
      break;
    }
  }
  if (!matched) return {error: "Account not found: " + accountName};
  sbUpdate("accounts", matched.id, {current_balance: amount, last_updated: new Date().toISOString()});
  return {status: "updated", account: matched.name, balance: amount};
}

function getSnapshot() {
  var accounts = sbGet("accounts", "");
  var debts = sbGet("debts", "");
  var goals = sbGet("savings_goals", "");
  var now = new Date();
  var budget = sbGet("monthly_budget", "year=eq." + now.getFullYear() + "&month=eq." + (now.getMonth()+1));
  var bills = sbGet("recurring_bills", "");

  var totalCash = 0;
  accounts.forEach(function(a) {
    if (["Checking","Savings","Cash"].indexOf(a.account_type) >= 0) totalCash += a.current_balance || 0;
  });
  var totalDebt = 0;
  debts.forEach(function(d) { totalDebt += d.balance || 0; });
  var totalSaved = 0;
  goals.forEach(function(g) { totalSaved += g.current || 0; });
  var budgeted = 0, spent = 0;
  budget.forEach(function(b) { budgeted += b.budgeted || 0; spent += b.actual || 0; });

  return {
    cash: totalCash,
    debt: totalDebt,
    saved: totalSaved,
    budgeted: budgeted,
    spent: spent,
    remaining: budgeted - spent,
    accounts: accounts.map(function(a) { return {name: a.name, balance: a.current_balance}; }),
    goals: goals.map(function(g) { return {name: g.name, target: g.target, current: g.current}; }),
    debts: debts.map(function(d) { return {name: d.name, balance: d.balance, rate: d.interest_rate}; }),
  };
}

// --- Message router ---

function processMessage(message) {
  var msg = message.toLowerCase().trim();

  // Record expense
  var expenseMatch = msg.match(/(?:i spent|i paid|bought|spent)\s*\$?([\d,.]+)\s*(?:at|from|on)\s+(.+?)(?:\.|,|$)/i);
  if (expenseMatch) {
    var amount = parseFloat(expenseMatch[1].replace(",",""));
    var merchant = expenseMatch[2].trim();
    var account = "TD Checking";
    if (msg.indexOf("credit card") >= 0) account = "Credit Card";
    else if (msg.indexOf("cibc") >= 0) account = "CIBC";
    else if (msg.indexOf("cash") >= 0) account = "Cash";
    var result = recordExpense(amount, merchant, account);
    return "**Expense Recorded**\n\n- " + result.merchant + ": $" + result.amount.toFixed(2) + "\n- Category: " + result.category + "\n- Account: " + result.account + "\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Update balance
  var balanceMatch = msg.match(/(?:balance is|have)\s*\$?([\d,.]+)/i);
  if (balanceMatch && msg.match(/(?:checking|savings|cibc|credit|cash)/i)) {
    var amount = parseFloat(balanceMatch[1].replace(",",""));
    var acctName = "TD Checking";
    if (msg.indexOf("savings") >= 0) acctName = "TD Savings";
    else if (msg.indexOf("cibc") >= 0) acctName = "CIBC";
    else if (msg.indexOf("credit") >= 0) acctName = "Credit Card";
    else if (msg.indexOf("cash") >= 0) acctName = "Cash";
    var result = updateBalance(acctName, amount);
    if (result.error) return result.error;
    return "**Balance Updated**\n\n- " + result.account + ": $" + result.balance.toFixed(2) + "\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Set budget
  var budgetMatch = msg.match(/(?:set|change).*budget.*(?:to|at)\s*\$?([\d,.]+)/i);
  if (budgetMatch) {
    var amount = parseFloat(budgetMatch[1].replace(",",""));
    var categories = ["Housing","Food","Transportation","Tuition","Startup","Phone","Subscriptions","Entertainment","Savings","Healthcare","Personal","Debt Payments","Other"];
    var matchedCat = "Other";
    for (var i = 0; i < categories.length; i++) {
      if (msg.indexOf(categories[i].toLowerCase()) >= 0) { matchedCat = categories[i]; break; }
    }
    var now = new Date();
    var existing = sbGet("monthly_budget", "year=eq." + now.getFullYear() + "&month=eq." + (now.getMonth()+1) + "&category=eq." + encodeURIComponent(matchedCat));
    if (existing.length > 0) {
      sbUpdate("monthly_budget", existing[0].id, {budgeted: amount});
    }
    return "**Budget Set**\n\n- " + matchedCat + ": $" + amount.toFixed(2) + "/month\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Add income
  var incomeMatch = msg.match(/(?:salary|pay|income|earn|make).*?\$?([\d,.]+)/i);
  if (incomeMatch && msg.match(/(?:salary|pay|income|earn|make|weekly|monthly|bi-weekly)/i)) {
    var amount = parseFloat(incomeMatch[1].replace(",",""));
    var freq = "Monthly";
    if (msg.indexOf("weekly") >= 0 && msg.indexOf("bi") < 0) freq = "Weekly";
    else if (msg.indexOf("bi-weekly") >= 0 || msg.indexOf("biweekly") >= 0) freq = "Bi-Weekly";
    sbInsert("income_sources", {id: generateUUID(), source: "Job Income", income_type: "Job Income", amount: amount, frequency: freq});
    return "**Income Added**\n\n- $" + amount.toFixed(2) + " " + freq + "\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Add bill
  var billMatch = msg.match(/(?:rent|phone|internet|insurance|gym|netflix|spotify).*?\$?([\d,.]+)/i);
  if (billMatch && msg.match(/(?:is \$|due|pay|costs)/i)) {
    var amount = parseFloat(billMatch[1].replace(",",""));
    var billName = "Bill";
    ["rent","phone","internet","insurance","gym","netflix","spotify"].forEach(function(b) {
      if (msg.indexOf(b) >= 0) billName = b.charAt(0).toUpperCase() + b.slice(1);
    });
    var dueMatch = msg.match(/(?:due|on the|every)\s*(\d{1,2})/);
    var dueDay = dueMatch ? parseInt(dueMatch[1]) : 1;
    sbInsert("recurring_bills", {id: generateUUID(), name: billName, amount: amount, due_date: dueDay, category: "Other", status: "Active", autopay: false});
    return "**Bill Added**\n\n- " + billName + ": $" + amount.toFixed(2) + "/month, due day " + dueDay + "\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Add debt
  var debtMatch = msg.match(/(?:owe|debt|credit card balance|loan).*?\$?([\d,.]+)/i);
  if (debtMatch) {
    var amount = parseFloat(debtMatch[1].replace(",",""));
    var rateMatch = msg.match(/([\d.]+)\s*%/);
    var rate = rateMatch ? parseFloat(rateMatch[1]) : 0;
    var debtName = "Debt";
    if (msg.indexOf("credit card") >= 0) debtName = "Credit Card";
    else if (msg.indexOf("student") >= 0) debtName = "Student Loan";
    else if (msg.indexOf("car") >= 0) debtName = "Car Loan";
    sbInsert("debts", {id: generateUUID(), name: debtName, debt_type: debtName, balance: amount, interest_rate: rate, minimum_payment: amount * 0.02});
    return "**Debt Added**\n\n- " + debtName + ": $" + amount.toFixed(2) + " @ " + rate + "%\n\n_Saved to Supabase → Google Sheets updating_";
  }

  // Snapshot
  if (msg.match(/(?:show|overview|snapshot|summary|finances|status|dashboard|how am i)/)) {
    var s = getSnapshot();
    var lines = [
      "**Financial Overview**\n",
      "Cash: $" + s.cash.toFixed(2),
      "Debt: $" + s.debt.toFixed(2),
      "Saved: $" + s.saved.toFixed(2),
      "Budget: $" + s.spent.toFixed(2) + " / $" + s.budgeted.toFixed(2) + " ($" + s.remaining.toFixed(2) + " remaining)",
    ];
    if (s.accounts.length > 0) {
      lines.push("\n**Accounts:**");
      s.accounts.forEach(function(a) { lines.push("- " + a.name + ": $" + (a.balance || 0).toFixed(2)); });
    }
    return lines.join("\n");
  }

  // Fallback: ask AI with financial context
  var snapshot = getSnapshot();
  return askAI(message, JSON.stringify(snapshot));
}

// --- Web App endpoints ---

function doGet(e) {
  var action = (e.parameter.action || "").toLowerCase();

  if (action === "snapshot") {
    return ContentService.createTextOutput(JSON.stringify(getSnapshot())).setMimeType(ContentService.MimeType.JSON);
  }

  if (action === "message" && e.parameter.msg) {
    var response = processMessage(e.parameter.msg);
    return ContentService.createTextOutput(JSON.stringify({response: response})).setMimeType(ContentService.MimeType.JSON);
  }

  return ContentService.createTextOutput(JSON.stringify({
    status: "ok",
    usage: {
      snapshot: "?action=snapshot",
      message: "?action=message&msg=I spent $15 at Starbucks",
    }
  })).setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  var body = JSON.parse(e.postData.contents);
  var message = body.message || body.msg || body.text || "";

  if (!message) {
    return ContentService.createTextOutput(JSON.stringify({error: "No message provided"})).setMimeType(ContentService.MimeType.JSON);
  }

  var response = processMessage(message);
  return ContentService.createTextOutput(JSON.stringify({response: response})).setMimeType(ContentService.MimeType.JSON);
}

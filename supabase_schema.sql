-- ============================================
-- PERSONAL CFO — SUPABASE SCHEMA
-- Run this in the Supabase SQL Editor
-- ============================================

-- Transactions (master ledger)
CREATE TABLE IF NOT EXISTS transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    merchant TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT,
    amount NUMERIC(12,2) NOT NULL,
    account TEXT NOT NULL,
    payment_method TEXT,
    notes TEXT,
    source TEXT DEFAULT 'Manual',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_transactions_date ON transactions(date);
CREATE INDEX idx_transactions_category ON transactions(category);

-- Accounts
CREATE TABLE IF NOT EXISTS accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT UNIQUE NOT NULL,
    institution TEXT NOT NULL,
    account_type TEXT NOT NULL,
    current_balance NUMERIC(12,2) DEFAULT 0,
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

-- Monthly Budget
CREATE TABLE IF NOT EXISTS monthly_budget (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    category TEXT NOT NULL,
    budgeted NUMERIC(12,2) DEFAULT 0,
    actual NUMERIC(12,2) DEFAULT 0,
    UNIQUE(year, month, category)
);

CREATE INDEX idx_budget_period ON monthly_budget(year, month);

-- Debts
CREATE TABLE IF NOT EXISTS debts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    debt_type TEXT NOT NULL,
    balance NUMERIC(12,2) NOT NULL,
    interest_rate NUMERIC(5,2) DEFAULT 0,
    minimum_payment NUMERIC(12,2) DEFAULT 0,
    recommended_payment NUMERIC(12,2) DEFAULT 0,
    payoff_date DATE,
    total_interest_cost NUMERIC(12,2) DEFAULT 0
);

-- Income Sources
CREATE TABLE IF NOT EXISTS income_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source TEXT NOT NULL,
    income_type TEXT NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    frequency TEXT DEFAULT 'Monthly',
    expected_date DATE
);

-- Recurring Bills
CREATE TABLE IF NOT EXISTS recurring_bills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    due_date INTEGER NOT NULL,  -- day of month
    category TEXT NOT NULL,
    status TEXT DEFAULT 'Active',
    autopay BOOLEAN DEFAULT FALSE
);

-- Savings Goals
CREATE TABLE IF NOT EXISTS savings_goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT UNIQUE NOT NULL,
    target NUMERIC(12,2) NOT NULL,
    current NUMERIC(12,2) DEFAULT 0,
    projected_completion_date DATE
);

-- Financial Decisions (CFO recommendation log)
CREATE TABLE IF NOT EXISTS financial_decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    date DATE DEFAULT CURRENT_DATE,
    recommendation TEXT NOT NULL,
    reason TEXT NOT NULL,
    category TEXT,
    impact TEXT,
    status TEXT DEFAULT 'Pending'
);

CREATE INDEX idx_decisions_date ON financial_decisions(date);

-- ============================================
-- ROW LEVEL SECURITY (enable for production)
-- ============================================
-- ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE monthly_budget ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE debts ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE income_sources ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE recurring_bills ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE savings_goals ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE financial_decisions ENABLE ROW LEVEL SECURITY;

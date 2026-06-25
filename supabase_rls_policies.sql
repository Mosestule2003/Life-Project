-- Run this in the Supabase SQL Editor to allow full access via anon key.
-- This is safe for a single-user personal app.

-- Transactions
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on transactions" ON transactions;
CREATE POLICY "Allow all on transactions" ON transactions FOR ALL USING (true) WITH CHECK (true);

-- Accounts
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on accounts" ON accounts;
CREATE POLICY "Allow all on accounts" ON accounts FOR ALL USING (true) WITH CHECK (true);

-- Monthly Budget
ALTER TABLE monthly_budget ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on monthly_budget" ON monthly_budget;
CREATE POLICY "Allow all on monthly_budget" ON monthly_budget FOR ALL USING (true) WITH CHECK (true);

-- Debts
ALTER TABLE debts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on debts" ON debts;
CREATE POLICY "Allow all on debts" ON debts FOR ALL USING (true) WITH CHECK (true);

-- Income Sources
ALTER TABLE income_sources ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on income_sources" ON income_sources;
CREATE POLICY "Allow all on income_sources" ON income_sources FOR ALL USING (true) WITH CHECK (true);

-- Recurring Bills
ALTER TABLE recurring_bills ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on recurring_bills" ON recurring_bills;
CREATE POLICY "Allow all on recurring_bills" ON recurring_bills FOR ALL USING (true) WITH CHECK (true);

-- Savings Goals
ALTER TABLE savings_goals ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on savings_goals" ON savings_goals;
CREATE POLICY "Allow all on savings_goals" ON savings_goals FOR ALL USING (true) WITH CHECK (true);

-- Financial Decisions
ALTER TABLE financial_decisions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Allow all on financial_decisions" ON financial_decisions;
CREATE POLICY "Allow all on financial_decisions" ON financial_decisions FOR ALL USING (true) WITH CHECK (true);

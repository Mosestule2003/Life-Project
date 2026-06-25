from __future__ import annotations
from datetime import date, datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class BudgetStatus(str, Enum):
    GREEN = "Green"
    YELLOW = "Yellow"
    RED = "Red"


class TransactionSource(str, Enum):
    MANUAL = "Manual"
    CSV = "CSV"
    PDF = "PDF"
    SCREENSHOT = "Screenshot"
    BANK_STATEMENT = "Bank Statement"


class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    date: date
    merchant: str
    category: str
    subcategory: Optional[str] = None
    amount: float
    account: str
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    source: TransactionSource = TransactionSource.MANUAL
    created_at: datetime = Field(default_factory=datetime.now)


class Account(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    institution: str
    account_type: str
    current_balance: float
    last_updated: datetime = Field(default_factory=datetime.now)


class BudgetLine(BaseModel):
    category: str
    budgeted: float
    actual: float = 0.0

    @property
    def difference(self) -> float:
        return self.budgeted - self.actual

    @property
    def status(self) -> BudgetStatus:
        if self.budgeted == 0:
            return BudgetStatus.RED if self.actual > 0 else BudgetStatus.GREEN
        ratio = self.actual / self.budgeted
        if ratio <= 0.75:
            return BudgetStatus.GREEN
        if ratio <= 1.0:
            return BudgetStatus.YELLOW
        return BudgetStatus.RED


class DebtAccount(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    debt_type: str
    balance: float
    interest_rate: float
    minimum_payment: float
    recommended_payment: float = 0.0
    payoff_date: Optional[date] = None
    total_interest_cost: float = 0.0


class IncomeSource(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    income_type: str
    amount: float
    frequency: str
    expected_date: Optional[date] = None


class RecurringBill(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    amount: float
    due_date: int  # day of month
    category: str
    status: str = "Active"
    autopay: bool = False


class SavingsGoal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    target: float
    current: float = 0.0
    projected_completion_date: Optional[date] = None

    @property
    def remaining(self) -> float:
        return max(0, self.target - self.current)


class FinancialDecision(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    decision_date: date = Field(default_factory=date.today, alias="date")
    recommendation: str
    reason: str
    category: str
    impact: Optional[str] = None
    status: str = "Pending"

    model_config = {"populate_by_name": True}


class Forecast(BaseModel):
    period: str
    expected_income: float
    expected_expenses: float
    expected_savings: float
    cash_position: float
    debt_position: float
    savings_position: float


class FinancialSnapshot(BaseModel):
    health_score: float = 0.0
    total_cash: float = 0.0
    total_debt: float = 0.0
    monthly_debt_payments: float = 0.0
    debt_free_date: Optional[date] = None
    budget_spent: float = 0.0
    budget_total: float = 0.0
    budget_remaining: float = 0.0
    alerts: list[str] = Field(default_factory=list)
    forecasts: dict[str, Forecast] = Field(default_factory=dict)

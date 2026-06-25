import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

GOOGLE_SHEETS_CREDENTIALS_FILE = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "config/google_credentials.json")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

# --- Model Routing ---
MODELS = {
    "cfo": "nvidia/nemotron-3-ultra-550b-a55b:free",       # Tier 1 — CFO reasoning, forecasting, decisions
    "chat": "qwen/qwen3-next-80b-a3b-instruct:free",       # Tier 2 — Daily chat, expense recording, queries
    "ocr": "google/gemma-4-31b-it:free",                    # Tier 3 — Receipts, PDFs, screenshots, statements
    "dev": "poolside/laguna-m.1:free",                      # Tier 4 — Code generation, architecture
}

BUDGET_CATEGORIES = [
    "Housing", "Food", "Transportation", "Tuition", "Startup",
    "Phone", "Subscriptions", "Entertainment", "Savings",
    "Healthcare", "Personal", "Debt Payments", "Other",
]

STARTUP_CATEGORIES = [
    "Domains", "Hosting", "Claude", "OpenAI", "Marketing", "Tools", "Other",
]

INCOME_FREQUENCIES = ["Weekly", "Bi-Weekly", "Monthly", "One-Time", "Irregular"]

ACCOUNT_TYPES = ["Checking", "Savings", "Credit Card", "Cash", "Investment", "Loan"]

HEALTH_SCORE_WEIGHTS = {
    "budget_adherence": 0.25,
    "savings_rate": 0.20,
    "debt_ratio": 0.20,
    "emergency_fund": 0.15,
    "bill_payments": 0.10,
    "forecast_stability": 0.10,
}

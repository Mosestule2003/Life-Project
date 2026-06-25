from __future__ import annotations
from config.settings import BUDGET_CATEGORIES, STARTUP_CATEGORIES

MERCHANT_MAP = {
    "starbucks": ("Food", "Coffee"),
    "tim hortons": ("Food", "Coffee"),
    "mcdonalds": ("Food", "Fast Food"),
    "uber eats": ("Food", "Delivery"),
    "doordash": ("Food", "Delivery"),
    "walmart": ("Food", "Groceries"),
    "no frills": ("Food", "Groceries"),
    "loblaws": ("Food", "Groceries"),
    "costco": ("Food", "Groceries"),
    "amazon": ("Personal", "Shopping"),
    "netflix": ("Subscriptions", "Streaming"),
    "spotify": ("Subscriptions", "Streaming"),
    "disney": ("Subscriptions", "Streaming"),
    "apple": ("Subscriptions", "Tech"),
    "google": ("Subscriptions", "Tech"),
    "openai": ("Startup", "OpenAI"),
    "anthropic": ("Startup", "Claude"),
    "claude": ("Startup", "Claude"),
    "namecheap": ("Startup", "Domains"),
    "godaddy": ("Startup", "Domains"),
    "vercel": ("Startup", "Hosting"),
    "railway": ("Startup", "Hosting"),
    "supabase": ("Startup", "Hosting"),
    "uber": ("Transportation", "Rideshare"),
    "lyft": ("Transportation", "Rideshare"),
    "presto": ("Transportation", "Transit"),
    "ttc": ("Transportation", "Transit"),
    "shell": ("Transportation", "Gas"),
    "esso": ("Transportation", "Gas"),
    "shoppers": ("Healthcare", "Pharmacy"),
    "rexall": ("Healthcare", "Pharmacy"),
}

KEYWORD_MAP = {
    "rent": ("Housing", "Rent"),
    "mortgage": ("Housing", "Mortgage"),
    "hydro": ("Housing", "Utilities"),
    "electric": ("Housing", "Utilities"),
    "water": ("Housing", "Utilities"),
    "internet": ("Housing", "Internet"),
    "phone": ("Phone", "Mobile"),
    "tuition": ("Tuition", "Tuition"),
    "university": ("Tuition", "Tuition"),
    "college": ("Tuition", "Tuition"),
    "insurance": ("Housing", "Insurance"),
    "gym": ("Entertainment", "Fitness"),
    "cinema": ("Entertainment", "Movies"),
    "restaurant": ("Food", "Dining"),
    "grocery": ("Food", "Groceries"),
    "gas": ("Transportation", "Gas"),
    "parking": ("Transportation", "Parking"),
    "pharmacy": ("Healthcare", "Pharmacy"),
    "doctor": ("Healthcare", "Medical"),
    "dentist": ("Healthcare", "Dental"),
}


class TransactionCategorizer:
    def categorize(self, merchant: str, notes: str = "") -> tuple[str, str | None]:
        merchant_lower = merchant.lower().strip()

        for key, (cat, subcat) in MERCHANT_MAP.items():
            if key in merchant_lower:
                return cat, subcat

        combined = f"{merchant_lower} {notes.lower()}"
        for key, (cat, subcat) in KEYWORD_MAP.items():
            if key in combined:
                return cat, subcat

        return "Other", None

"""
AI Model Router — routes requests to the right model tier.

Tier 1 (CFO):   Nemotron 3 Ultra  — forecasting, debt strategy, purchase approval, scenario planning
Tier 2 (Chat):  Qwen3 Next 80B    — expense recording, budget queries, daily questions
Tier 3 (OCR):   Gemma 4 31B       — receipts, PDFs, bank statements, screenshots
Tier 4 (Dev):   Laguna M.1        — code generation (internal use)
"""

from __future__ import annotations
import json
import requests
import base64
from pathlib import Path
from config.settings import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, MODELS


HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
}

CFO_SYSTEM_PROMPT = """You are a Personal CFO — a senior financial advisor managing a single person's finances.
You have access to their full financial data: income, expenses, debts, savings goals, budgets, and forecasts.

When answering:
- Be direct and specific with numbers
- Always reference their actual data
- Give actionable recommendations
- Flag risks proactively
- Think in terms of cash flow, not just balances

You are not a chatbot. You are a financial decision engine."""

CHAT_SYSTEM_PROMPT = """You are a friendly financial assistant. You help record expenses, answer budget questions,
and provide quick financial info. Be concise. When recording expenses, confirm the details back.
Format currency with $ and two decimals."""

OCR_SYSTEM_PROMPT = """You are a document extraction engine. Extract financial data from images and documents.
Return structured JSON with these fields when found:
- merchant: string
- amount: number
- date: YYYY-MM-DD
- category: string (guess from merchant name)
- items: list of line items if visible
- payment_method: string if visible

Return ONLY valid JSON. No explanation."""


FALLBACK_MODELS = [
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "google/gemma-4-31b-it:free",
    "openai/gpt-oss-120b:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "poolside/laguna-m.1:free",
    "google/gemma-4-26b-a4b-it:free",
]


class AIRouter:
    def _call(self, model: str, messages: list[dict]) -> str:
        models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]

        last_error = None
        for m in models_to_try:
            try:
                payload = {"model": m, "messages": messages}
                resp = requests.post(OPENROUTER_BASE_URL, headers=HEADERS, data=json.dumps(payload), timeout=120)

                if resp.status_code == 429:
                    data = resp.json()
                    retry_after = data.get("error", {}).get("metadata", {}).get("retry_after_seconds", 0)
                    if retry_after and retry_after <= 10:
                        import time
                        time.sleep(retry_after + 1)
                        resp = requests.post(OPENROUTER_BASE_URL, headers=HEADERS, data=json.dumps(payload), timeout=120)

                    if resp.status_code == 429:
                        last_error = f"Rate limited on {m}"
                        continue

                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]

            except requests.exceptions.HTTPError as e:
                last_error = str(e)
                continue
            except (KeyError, IndexError) as e:
                last_error = f"Bad response from {m}: {e}"
                continue

        raise RuntimeError(f"All models rate limited. Last error: {last_error}")

    def cfo_analyze(self, prompt: str, financial_context: str) -> str:
        messages = [
            {"role": "system", "content": CFO_SYSTEM_PROMPT},
            {"role": "user", "content": f"FINANCIAL DATA:\n{financial_context}\n\nQUESTION:\n{prompt}"},
        ]
        return self._call(MODELS["cfo"], messages)

    def chat(self, prompt: str, context: str = "") -> str:
        messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
        if context:
            messages.append({"role": "user", "content": f"Current financial context:\n{context}"})
            messages.append({"role": "assistant", "content": "Got it. I have your financial context loaded."})
        messages.append({"role": "user", "content": prompt})
        return self._call(MODELS["chat"], messages)

    def ocr_extract(self, image_base64: str, file_type: str = "image") -> dict:
        if file_type == "image":
            content = [
                {"type": "text", "text": OCR_SYSTEM_PROMPT},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
            ]
        else:
            content = [
                {"type": "text", "text": f"{OCR_SYSTEM_PROMPT}\n\nDocument content:\n{image_base64}"},
            ]
        messages = [{"role": "user", "content": content}]
        result = self._call(MODELS["ocr"], messages)
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            start = result.find("{")
            end = result.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(result[start:end])
            return {"raw": result}

    def ocr_extract_from_file(self, file_path: str) -> dict:
        path = Path(file_path)
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode()

        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            return self.ocr_extract(encoded, "image")
        return self.ocr_extract(encoded, "document")

    def route(self, message: str, financial_context: str = "", has_attachment: bool = False,
              attachment_base64: str = "", attachment_type: str = "image") -> tuple[str, str]:
        """Route a message to the right model. Returns (tier_name, response)."""

        if has_attachment and attachment_base64:
            extracted = self.ocr_extract(attachment_base64, attachment_type)
            return "ocr", json.dumps(extracted, indent=2)

        msg_lower = message.lower()

        cfo_triggers = [
            "can i buy", "can i afford", "should i buy", "should i pay",
            "forecast", "scenario", "what if", "debt strategy",
            "how much should i save", "when will i", "cut spending",
            "recommend", "financial plan", "net worth", "pay off",
            "debt first or save", "cash flow", "runway", "project",
            "cost reduction", "optimize", "investment",
        ]

        if any(trigger in msg_lower for trigger in cfo_triggers):
            response = self.cfo_analyze(message, financial_context)
            return "cfo", response

        response = self.chat(message, financial_context)
        return "chat", response

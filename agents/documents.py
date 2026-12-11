"""Conservative invoice-field extraction from text. Results are suggestions for human review."""
import re
from agents.llm import chat


def extract_invoice_fields(text: str):
    clean = (text or "")[:20000]
    prompt = (
        "Extract only clearly present invoice fields from this text. Return strict JSON with keys "
        "customer, invoice_number, amount, due_date, description. Use null when absent. "
        "Never infer missing values. Text:\n" + clean
    )
    answer = chat("You extract document fields conservatively. Output JSON only.", prompt)
    if answer:
        try:
            match = re.search(r"\{.*\}", answer, re.S)
            if match:
                data = __import__("json").loads(match.group(0))
                return {"fields": data, "method": "llm", "needs_human_review": True}
        except (ValueError, TypeError):
            pass
    amount_match = re.search(r"(?:total|amount due|grand total)\s*[:₹$-]*\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", clean, re.I)
    date_match = re.search(r"(?:due date|due)\s*[:：-]\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", clean, re.I)
    number_match = re.search(r"(?:invoice|inv)\s*(?:no|number|#)?\s*[:：#-]?\s*([A-Z0-9/-]{3,})", clean, re.I)
    customer_match = re.search(r"(?:bill to|customer)\s*[:：-]\s*([^\n]+)", clean, re.I)
    fields = {
        "customer": customer_match.group(1).strip() if customer_match else None,
        "invoice_number": number_match.group(1).strip() if number_match else None,
        "amount": float(amount_match.group(1).replace(",", "")) if amount_match else None,
        "due_date": date_match.group(1) if date_match else None,
        "description": None,
    }
    return {"fields": fields, "method": "local_pattern_extraction", "needs_human_review": True}

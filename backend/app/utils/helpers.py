import re
import secrets
from decimal import Decimal


def generate_api_token() -> str:
    return secrets.token_hex(24)


def generate_reset_token() -> str:
    return secrets.token_hex(32)


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")


def mask_account_number(number: str) -> str:
    if not number or len(number) < 4:
        return "****"
    return "*" * (len(number) - 4) + number[-4:]


def calculate_commission(amount: Decimal, rate: Decimal) -> Decimal:
    return (amount * rate) / Decimal("100")

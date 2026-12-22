"""Kenyan phone number normalization shared by registration and payments."""
from fastapi import HTTPException


def normalize_ke_phone(value: str) -> str:
    digits = "".join(ch for ch in value.strip() if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif (digits.startswith("7") or digits.startswith("1")) and len(digits) == 9:
        digits = "254" + digits
    if len(digits) != 12 or not digits.startswith("254") or digits[3] not in ("7", "1"):
        raise HTTPException(status_code=422, detail="Enter a valid Kenyan mobile number, e.g. 0712345678")
    return digits

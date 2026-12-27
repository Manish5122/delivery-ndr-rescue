import re

_PHONE = re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)")
_PIN = re.compile(r"(?<!\d)\d{6}(?!\d)")

def mask_pii(text: str) -> str:
    text = _PHONE.sub("[PHONE_REDACTED]", text)
    return _PIN.sub("[PINCODE_REDACTED]", text)

def is_stop(text: str) -> bool:
    return text.strip().casefold() in {"stop", "unsubscribe", "रोकें", "बंद करो", "நிறுத்து"}

def is_abusive(text: str) -> bool:
    terms = ("idiot", "stupid", "abuse", "போடா", "முட்டாள்")
    return any(term in text.casefold() for term in terms)

from typing import Final

PHONE_PATTERN: Final[str] = r"^\+?[0-9][0-9\-\s()]{6,}$"
EMAIL_PATTERN: Final[str] = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

def normalize_phone(raw: str) -> str:
    """TODO: return normalized phone string."""
    raise NotImplementedError("TODO: implement normalize_phone")

def validate_phone(raw: str) -> bool:
    """TODO: validate phone with PHONE_PATTERN."""
    raise NotImplementedError("TODO: implement validate_phone")

def validate_email(raw: str) -> bool:
    """TODO: validate email with EMAIL_PATTERN."""
    raise NotImplementedError("TODO: implement validate_email")
# coment
from datetime import datetime, timezone
from uuid import uuid4


def generate_id(prefix: str) -> str:
    """Generate a short unique identifier with the provided prefix."""
    clean_prefix = prefix or ""
    slug = uuid4().hex[:10]
    return f"{clean_prefix}{slug}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()

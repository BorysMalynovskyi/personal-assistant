from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4


DATE_FORMAT = "%d.%m.%Y"


def generate_id(prefix: str) -> str:
    """Generate a short unique identifier with the provided prefix."""
    clean_prefix = prefix or ""
    slug = uuid4().hex[:10]
    return f"{clean_prefix}{slug}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sort(
        sort_field: Optional[str],
        list_to_sort: List[Dict[str, Any]]
        ) -> List[Dict[str, Any]]:
    """
    Sort contacts alphabetically (case-insensitive) by the given field.
    If no field is provided, return the list as-is.
    """
    if not sort_field:
        return list_to_sort
    return sorted(
        list_to_sort,
        key=lambda c: str(c.get(sort_field, "")).casefold())

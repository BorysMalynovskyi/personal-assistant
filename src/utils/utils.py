from datetime import datetime, timezone
from typing import List, Optional, TypeVar
from uuid import uuid4


DATE_FORMAT = "%Y-%m-%d"


def generate_id() -> str:
    """Return a random UUID string for new entities."""
    return str(uuid4())


def now() -> str:
    """Return current UTC time formatted as an ISO 8601 string.
    The returned value is timezone-aware and uses UTC to ensure consistent
    timestamps across environments.
    """
    return datetime.now(timezone.utc).isoformat()

T = TypeVar("T")

def sort(sort_field: Optional[str], list_to_sort: List[T]) -> List[T]:
    """
    Sort objects alphabetically (case-insensitive) by the given attribute.
    Works with Contact, Note, or any object with attributes.
    If no field is provided, return the list as-is.
    """

    if not sort_field:
        return list_to_sort

    return sorted(
        list_to_sort,
        key=lambda obj: str(getattr(obj, sort_field, "") or "").casefold()
    )

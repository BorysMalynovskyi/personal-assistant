from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4


DATE_FORMAT = "%Y-%m-%d"


def generate_id(prefix: str) -> str:
    """Generate a short unique identifier with the provided prefix."""
    clean_prefix = prefix or ""
    slug = uuid4().hex[:10]
    return f"{clean_prefix}{slug}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sort(
<<<<<<< HEAD
    sort_field: Optional[str], list_to_sort: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
=======
        sort_field: Optional[str],
        list_to_sort: List[Dict[str, Any]]
        ) -> List[Dict[str, Any]]:
>>>>>>> origin/feature/birthdayList
    """
    Sort contacts alphabetically (case-insensitive) by the given field.
    If no field is provided, return the list as-is.
    """
    if not sort_field:
        return list_to_sort
<<<<<<< HEAD
    return sorted(list_to_sort, key=lambda c: str(c.get(sort_field, "")).casefold())
=======
    return sorted(
        list_to_sort,
        key=lambda c: str(c.get(sort_field, "")).casefold())
>>>>>>> origin/feature/birthdayList

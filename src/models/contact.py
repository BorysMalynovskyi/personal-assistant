from dataclasses import dataclass, field
from datetime import date
from typing import Optional, List
from ..utils import now


@dataclass
class Contact:
    """Represents an address-book entry with optional channels."""

    id: str
    name: str
    address: Optional[str] = None
    phones: List[str] = field(default_factory=list)
    emails: List[str] = field(default_factory=list)
    birthday: Optional[str] = None
    congrats_date: Optional[date] = None
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

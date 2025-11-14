from dataclasses import dataclass, field
from typing import Optional, List
<<<<<<< HEAD
from ..utils import now
=======
from ..utils.utils import now
>>>>>>> 7f6c6d0 (fix)


@dataclass
class Contact:
    """Represents an address-book entry with optional channels."""

    id: str
    name: str
    address: Optional[str] = None
    phones: List[str] = field(default_factory=list)
    emails: List[str] = field(default_factory=list)
    birthday: Optional[str] = None
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

"""A data model for a Note in a note-taking application."""

from dataclasses import dataclass, field
from typing import List
<<<<<<< HEAD
<<<<<<< HEAD
from ..utils import now
=======
from ..utils.utils import now
>>>>>>> 7f6c6d0 (fix)
=======
from ..utils.utils import now
>>>>>>> 7f6c6d057da88a4b61570613f5007d5a335e9a32


@dataclass
class Note:
    """A data model for a Note in a note-taking application."""

    id: str
    text: str
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

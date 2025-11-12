from dataclasses import dataclass, field
from typing import List
from utils import now


@dataclass
class Note:
    id: str
    text: str
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

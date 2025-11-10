from .contacts import ContactService
from .notes import NoteService
from .suggest import suggest
from .validation import *

__all__ = ["ContactService", "NoteService", "suggest", "normalize_phone", "validate_email", "validate_phone"]
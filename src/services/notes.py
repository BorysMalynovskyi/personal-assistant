from typing import List, Optional
from models import Note

class NoteService:
    def __init__(self, storage):
        self.storage = storage
        """TODO: keep reference to storage and prepare any indices."""
        # raise NotImplementedError("TODO: implement NoteService.__init__")

    def add(self, text: str, tags: Optional[List[str]] = None) -> Note:
        """TODO: create and persist a note with optional tags."""
        raise NotImplementedError("TODO: implement NoteService.add")

    def list(self, tags: Optional[List[str]] = None, sort: str = "created") -> List[Note]:
        """TODO: list notes filtered by tags and sorted by 'created' or 'text'."""
        raise NotImplementedError("TODO: implement NoteService.list")

    def find(self, query: str) -> List[Note]:
        """TODO: case-insensitive substring search across text and tags."""
        raise NotImplementedError("TODO: implement NoteService.find")

    def edit(self, ident: str, **fields) -> Note:
        """TODO: update note text/tags; return updated Note."""
        raise NotImplementedError("TODO: implement NoteService.edit")

    def delete(self, ident: str) -> None:
        """TODO: delete a note by id."""
        raise NotImplementedError("TODO: implement NoteService.delete")

from typing import List, Optional
from models import Contact

class ContactService:
    def __init__(self, storage):
        self.storage = storage
        """TODO: keep reference to storage and prepare any indices."""
        # raise NotImplementedError("TODO: implement ContactService.__init__")

    def add(self, name: str, address: Optional[str] = None,
            phones: Optional[List[str]] = None, emails: Optional[List[str]] = None,
            birthday: Optional[str] = None) -> Contact:
        """TODO: validate fields, enforce unique name, persist and return Contact."""
        raise NotImplementedError("TODO: implement ContactService.add")

    def list(self, sort: str = "name", upcoming: Optional[int] = None) -> List[Contact]:
        """TODO: return list of contacts with optional sorting and upcoming birthdays filter."""
        raise NotImplementedError("TODO: implement ContactService.list")

    def find(self, query: str) -> List[Contact]:
        """TODO: case-insensitive search across name/address/phones/emails."""
        raise NotImplementedError("TODO: implement ContactService.find")

    def edit(self, ident: str, **fields) -> Contact:
        """TODO: update fields by id or unique name; return updated Contact."""
        raise NotImplementedError("TODO: implement ContactService.edit")

    def delete(self, ident: str) -> None:
        """TODO: delete a contact by id or unique name."""
        raise NotImplementedError("TODO: implement ContactService.delete")

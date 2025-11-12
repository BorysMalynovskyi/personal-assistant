from dataclasses import asdict
from typing import Any, Dict, List, Optional

from models import Contact
from utils import generate_id, now


class ContactService:
    def __init__(self, storage):
        """Keep a minimal reference to storage."""
        self.storage = storage

    def _load_contacts(self) -> List[Dict[str, Any]]:
        payload = self.storage.load()
        contacts = payload.get("contacts", [])
        if not isinstance(contacts, list):
            raise ValueError("Storage payload is corrupted.")
        return contacts

    def _save_contacts(self, contacts: List[Dict[str, Any]]) -> None:
        self.storage.save({"contacts": contacts})

    def _require_name(self, raw: str) -> str:
        if not isinstance(raw, str):
            raise ValueError("Name must be a string.")
        name = raw.strip()
        if not name:
            raise ValueError("Name cannot be empty.")
        return name

    def add(
        self,
        name: str,
        address: Optional[str] = None,
        phones: Optional[List[str]] = None,
        emails: Optional[List[str]] = None,
        birthday: Optional[str] = None,
    ) -> Contact:
        """Simple creation flow with only basic checks."""
        name = self._require_name(name)

        contacts = self._load_contacts()
        name_key = name.casefold()
        if any(
            isinstance(item.get("name"), str)
            and item["name"].strip().casefold() == name_key
            for item in contacts
        ):
            raise ValueError(f"Contact '{name}' already exists.")

        contact = Contact(
            id=generate_id(""),
            name=name,
            address=address.strip() if isinstance(address, str) else address,
            phones=phones or [],
            emails=emails or [],
            birthday=birthday.strip() if isinstance(birthday, str) else birthday,
        )

        contacts.append(asdict(contact))
        self._save_contacts(contacts)
        return contact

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

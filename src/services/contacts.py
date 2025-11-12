from dataclasses import asdict
from typing import Any, Dict, List, Optional

from models import Contact
from utils import generate_id, now


class ContactService:
    EDITABLE_FIELDS = frozenset({"name", "address", "birthday", "phones", "emails"})

    def __init__(self, storage):
        """Keep a minimal reference to storage."""
        self.storage = storage

    @staticmethod
    def _normalize_optional_string(value: Optional[str], field: str) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string.")
        cleaned = value.strip()
        return cleaned or None

    @staticmethod
    def _normalize_sequence(values: Optional[List[str]], field: str) -> List[str]:
        if values is None:
            return []
        if not isinstance(values, list):
            raise ValueError(f"{field} must be a list of strings.")
        normalized: List[str] = []
        for idx_value, item in enumerate(values):
            if not isinstance(item, str):
                raise ValueError(f"{field}[{idx_value}] must be a string.")
            cleaned = item.strip()
            if not cleaned:
                raise ValueError(f"{field}[{idx_value}] cannot be empty.")
            normalized.append(cleaned)
        return normalized

    def _is_name_unique(
        self,
        contacts: List[Dict[str, Any]],
        name: str,
        *,
        skip_index: Optional[int] = None,
    ) -> bool:
        key = name.casefold()
        for idx, item in enumerate(contacts):
            if skip_index is not None and idx == skip_index:
                continue
            existing = item.get("name")
            if isinstance(existing, str) and existing.strip().casefold() == key:
                return False
        return True

    def _load_contacts(self) -> List[Dict[str, Any]]:
        payload = self.storage.load()
        contacts = payload.get("contacts", [])
        if not isinstance(contacts, list):
            raise ValueError("Storage payload is corrupted.")
        return contacts

    def _save_contacts(self, contacts: List[Dict[str, Any]]) -> None:
        self.storage.save({"contacts": contacts})

    def _find_index(self, contacts: List[Dict[str, Any]], ident: str) -> Optional[int]:
        needle = ident.strip()
        _key = needle.casefold()
        for idx, item in enumerate(contacts):
            raw_id = item.get("id")
            if isinstance(raw_id, str) and raw_id.strip() == needle:
                return idx
            name = item.get("name", "")
            if isinstance(name, str) and name.strip().casefold() == _key:
                return idx
        return None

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
        if not self._is_name_unique(contacts, name):
            raise ValueError(f"Contact '{name}' already exists.")

        normalized_address = self._normalize_optional_string(address, "address")
        normalized_birthday = self._normalize_optional_string(birthday, "birthday")
        normalized_phones = self._normalize_sequence(phones, "phones")
        normalized_emails = self._normalize_sequence(emails, "emails")

        contact = Contact(
            id=generate_id(""),
            name=name,
            address=normalized_address,
            phones=normalized_phones,
            emails=normalized_emails,
            birthday=normalized_birthday,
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
        """Minimal update: change only provided fields and bump timestamp."""
        if not isinstance(ident, str) or not ident.strip():
            raise ValueError("Identifier must be provided.")

        if not fields:
            raise ValueError("No fields to update.")

        unknown_fields = sorted(set(fields).difference(self.EDITABLE_FIELDS))
        if unknown_fields:
            raise ValueError(
                f"Unsupported field(s): {', '.join(unknown_fields)}."
            )

        ident = ident.strip()
        contacts = self._load_contacts()
        idx = self._find_index(contacts, ident)
        if idx is None:
            raise ValueError(f"Contact '{ident}' not found.")

        entry = dict(contacts[idx])
        pending_changes: Dict[str, Any] = {}

        if "name" in fields:
            new_name = self._require_name(fields["name"])
            current_name = entry.get("name")
            if current_name is None or not isinstance(current_name, str):
                raise ValueError("Stored contact is corrupted: 'name' is invalid.")
            if current_name != new_name:
                if not self._is_name_unique(contacts, new_name, skip_index=idx):
                    raise ValueError(f"Contact '{new_name}' already exists.")
                pending_changes["name"] = new_name

        for field in ("address", "birthday"):
            if field in fields:
                cleaned = self._normalize_optional_string(fields[field], field)
                current_value = entry.get(field)
                if current_value is not None and not isinstance(current_value, str):
                    raise ValueError(
                        f"Stored contact is corrupted: '{field}' must be a string or None."
                    )
                if current_value != cleaned:
                    pending_changes[field] = cleaned

        for field in ("phones", "emails"):
            if field in fields:
                cleaned_list = self._normalize_sequence(fields[field], field)
                current_value = entry.get(field)
                if current_value is None:
                    current_list: List[str] = []
                elif isinstance(current_value, list):
                    current_list = current_value
                    for idx_value, item in enumerate(current_list):
                        if not isinstance(item, str):
                            raise ValueError(
                                f"Stored contact is corrupted: '{field}[{idx_value}]' must be a string."
                            )
                else:
                    raise ValueError(
                        f"Stored contact is corrupted: '{field}' must be a list."
                    )
                if current_list != cleaned_list:
                    pending_changes[field] = cleaned_list

        if not pending_changes:
            raise ValueError("No changes detected.")

        entry.update(pending_changes)
        entry["updated_at"] = now()
        contacts[idx] = entry
        self._save_contacts(contacts)
        return Contact(**entry)

    def delete(self, ident: str) -> None:
        """TODO: delete a contact by id or unique name."""
        raise NotImplementedError("TODO: implement ContactService.delete")

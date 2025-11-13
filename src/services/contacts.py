import calendar
from dataclasses import asdict
from datetime import datetime, date, timedelta
from typing import Any, Callable, Dict, List, Optional

from rich.console import Console

from models import Contact
from utils import generate_id, now


PromptFn = Callable[..., Optional[str]]
PromptSequenceFn = Callable[[str], Optional[List[str]]]


class ContactService:
    EDITABLE_FIELDS = frozenset({"name", "address", "birthday", "phones", "emails"})
    DATE_FORMAT = "%d.%m.%Y"

    def __init__(self, storage):
        """Keep a minimal reference to storage."""
        self.storage = storage

    @staticmethod
    def _clean_optional_string(raw_value: Optional[str], field_name: str) -> Optional[str]:
        """Ensure optional string fields are stripped and non-empty."""
        if raw_value is None:
            return None
        if not isinstance(raw_value, str):
            raise ValueError(f"{field_name} must be a string.")
        cleaned = raw_value.strip()
        return cleaned or None

    @staticmethod
    def _clean_string_sequence(
        raw_values: Optional[List[str]], field_name: str
    ) -> List[str]:
        """Validate and strip a list of string entries."""
        if raw_values is None:
            return []
        if not isinstance(raw_values, list):
            raise ValueError(f"{field_name} must be a list of strings.")
        cleaned_items: List[str] = []
        for idx_value, item in enumerate(raw_values):
            if not isinstance(item, str):
                raise ValueError(f"{field_name}[{idx_value}] must be a string.")
            cleaned = item.strip()
            if not cleaned:
                raise ValueError(f"{field_name}[{idx_value}] cannot be empty.")
            cleaned_items.append(cleaned)
        return cleaned_items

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

    # TODO: fix saving to different files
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

    def get(self, ident: str) -> Contact:
        """Retrieve a single contact by id or unique name."""
        if not isinstance(ident, str) or not ident.strip():
            raise ValueError("Identifier must be provided.")
        ident = ident.strip()
        contacts = self._load_contacts()
        idx = self._find_index(contacts, ident)
        if idx is None:
            raise ValueError(f"Contact '{ident}' not found.")
        entry = contacts[idx]
        if not isinstance(entry, dict):
            raise ValueError("Stored contact is corrupted: entry must be a mapping.")
        return Contact(**entry)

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

        normalized_address = self._clean_optional_string(address, "address")
        normalized_birthday = self._clean_optional_string(birthday, "birthday")
        normalized_phones = self._clean_string_sequence(phones, "phones")
        normalized_emails = self._clean_string_sequence(emails, "emails")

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

    def handle_add(
        self,
        console: Console,
        prompt: PromptFn,
        prompt_sequence: PromptSequenceFn,
    ) -> None:
        name = prompt("Name: ", required=True)
        address = prompt("Address (optional): ")
        birthday = prompt("Birthday YYYY-MM-DD (optional): ")
        phones = prompt_sequence("Phones (comma-separated, blank=skip): ")
        emails = prompt_sequence("Emails (comma-separated, blank=skip): ")

        contact = self.add(
            name=name or "",
            address=address,
            birthday=birthday,
            phones=phones,
            emails=emails,
        )
        console.print("[bold green]Contact created successfully[/]")
        console.print(asdict(contact))

    def list(self, sort: str = "name", upcoming: int = 7) -> List[Dict[str, Any]]:
        """
        Return contacts who have upcoming birthdays within the given number of days.
        Handles leap-year birthdays and moves weekend birthdays to Monday.
        Optionally sorts contacts by a given key.
        """
        today = datetime.today()
        lookup_end_dt = today + timedelta(days=upcoming)
        congrats_list = []
        for i, contact in enumerate(self._load_contacts()):
            birthday_str = contact["birthday"]
            if not birthday_str:
                continue

            birthday = datetime.strptime(birthday_str, self.DATE_FORMAT)
            bday_this_year = self.__get_bday_this_year(birthday, today)
            if today <= bday_this_year <= lookup_end_dt:
                congrats_date = self.__move_date_to_monday(bday_this_year)
                congrats_list.append({**contact, "congratulation_date": congrats_date.strftime(self.DATE_FORMAT)})

        if sort and congrats_list:
            congrats_list.sort(key=lambda c: c.get(sort, "").casefold())

        return congrats_list

    @staticmethod
    def __get_bday_this_year(birthday: datetime, today: datetime) -> datetime:
        """
        Return birthday adjusted for this or next year, handling leap years.
        """
        is_leap_birthday = (birthday.month == 2
                            and birthday.day == 29
                            and not calendar.isleap(today.year))
        if is_leap_birthday:
            bday_this_year = date(today.year, 2, 28)
        else:
            bday_this_year = birthday.replace(year=today.year)

        if bday_this_year < today:
            bday_this_year = bday_this_year.replace(year=today.year + 1)

        return bday_this_year

    @staticmethod
    def __move_date_to_monday(congrats_date: datetime) -> datetime:
        """If birthday falls on weekend, move it to Monday."""
        if congrats_date.weekday() == 5:
            congrats_date += timedelta(days=2)
        elif congrats_date.weekday() == 6:
            congrats_date += timedelta(days=1)

        return congrats_date

    def handle_list(
        self,
        console: Console,
        prompt: PromptFn
    ) -> None:
        print(self.list())

    def find(self, query: str) -> List[Contact]:
        """TODO: case-insensitive search across name/address/phones/emails."""
        raise NotImplementedError("TODO: implement ContactService.find")

    def edit(self, contact: Contact) -> Contact:
        """Update a contact using strongly-typed data."""
        if not isinstance(contact, Contact):
            raise ValueError("Contact payload must be provided.")

        ident = (contact.id or "").strip()
        if not ident:
            raise ValueError("Contact id must be provided.")

        contacts = self._load_contacts()
        idx = self._find_index(contacts, ident)
        if idx is None:
            raise ValueError(f"Contact '{ident}' not found.")

        entry = dict(contacts[idx])
        pending_changes: Dict[str, Any] = {}

        normalized_name = self._require_name(contact.name)
        current_name = entry.get("name")
        if current_name is None or not isinstance(current_name, str):
            raise ValueError("Stored contact is corrupted: 'name' is invalid.")
        if current_name != normalized_name:
            if not self._is_name_unique(contacts, normalized_name, skip_index=idx):
                raise ValueError(f"Contact '{normalized_name}' already exists.")
            pending_changes["name"] = normalized_name

        for field, normalized_value in (
            ("address", self._clean_optional_string(contact.address, "address")),
            ("birthday", self._clean_optional_string(contact.birthday, "birthday")),
        ):
            current_value = entry.get(field)
            if current_value is not None and not isinstance(current_value, str):
                raise ValueError(
                    f"Stored contact is corrupted: '{field}' must be a string or None."
                )
            if current_value != normalized_value:
                pending_changes[field] = normalized_value

        for field, normalized_list in (
            ("phones", self._clean_string_sequence(contact.phones, "phones")),
            ("emails", self._clean_string_sequence(contact.emails, "emails")),
        ):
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
            if current_list != normalized_list:
                pending_changes[field] = normalized_list

        if not pending_changes:
            raise ValueError("No changes detected.")

        entry.update(pending_changes)
        entry["updated_at"] = now()
        contacts[idx] = entry
        self._save_contacts(contacts)
        return Contact(**entry)

    def handle_edit(
        self,
        console: Console,
        prompt: PromptFn,
        prompt_sequence: PromptSequenceFn,
    ) -> None:
        ident = prompt("Identifier (id or unique name): ", required=True) or ""
        contact = self.get(ident)
        has_updates = False

        name = prompt("New name (blank=skip): ")
        if name:
            contact.name = name
            has_updates = True

        address = prompt("New address (blank=skip): ")
        if address is not None:
            contact.address = address
            has_updates = True

        birthday = prompt("New birthday YYYY-MM-DD (blank=skip): ")
        if birthday is not None:
            contact.birthday = birthday
            has_updates = True

        phones = prompt_sequence("New phones (comma-separated, blank=skip): ")
        if phones is not None:
            contact.phones = phones
            has_updates = True

        emails = prompt_sequence("New emails (comma-separated, blank=skip): ")
        if emails is not None:
            contact.emails = emails
            has_updates = True

        if not has_updates:
            console.print("[bold yellow]No updates provided.[/]")
            return

        contact = self.edit(contact)
        console.print("[bold green]Contact updated successfully[/]")
        console.print(asdict(contact))

    def delete(self, ident: str) -> bool:
        """
        Delete all encounters of id or name (case insensitive).
        Returns True if deleted.
        """
        contacts = self._load_contacts()
        filtered = [c for c in contacts if c["id"] != ident
                    and c["name"].casefold() != ident.casefold()]
        if len(filtered) == len(contacts):
            return False
        self._save_contacts(filtered)
        return True

    def handle_delete(
        self,
        console: Console,
        prompt: PromptFn
    ) -> None:
        ident = prompt("Name or Id: ", required=True)
        if self.delete(ident):
            console.print("[bold green]Contact deleted successfully[/]")
        else:
            console.print("[bold red]No such name or id in the address book[/]")

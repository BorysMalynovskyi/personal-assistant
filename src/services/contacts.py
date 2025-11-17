import calendar
from dataclasses import asdict
from datetime import datetime, date, timedelta
from typing import Any, Callable, Dict, List, Optional, Union
from rich.console import Console
from rich.table import Table
from uuid import uuid4
from ..utils import now, DATE_FORMAT, sort
from ..storage import JSONStorage, StoragePayload
from ..models import Contact
from .validation import (
    InvalidBirthdayException,
    InvalidEmailException,
    InvalidPhoneException,
    Validation,
)


PromptFn = Callable[..., Optional[str]]
PromptSequenceFn = Callable[[str], Optional[List[str]]]


class ContactService:
    EDITABLE_FIELDS = frozenset({"name", "address", "birthday", "phones", "emails"})

    def __init__(self, storage: JSONStorage, validator: Optional[Validation] = None):
        """Keep a minimal reference to storage."""
        self.storage = storage
        self.validator = validator or Validation()

    @staticmethod
    def _clean_optional_string(
        raw_value: Optional[str], field_name: str
    ) -> Optional[str]:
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

    def _normalize_and_validate_phones(
        self, raw_values: Optional[List[str]]
    ) -> List[str]:
        """Normalize phone list and ensure each entry matches expected format."""
        normalized = self._clean_string_sequence(raw_values, "phones")
        for idx_value, phone in enumerate(normalized, start=1):
            try:
                self.validator.validate_phone(phone)
            except InvalidPhoneException as exc:
                raise ValueError(f"phones[{idx_value}]: {exc}") from exc
        return normalized

    def _normalize_and_validate_emails(
        self, raw_values: Optional[List[str]]
    ) -> List[str]:
        """Normalize email list and ensure each entry matches expected format."""
        normalized = self._clean_string_sequence(raw_values, "emails")
        for idx_value, email in enumerate(normalized, start=1):
            try:
                self.validator.validate_email(email)
            except InvalidEmailException as exc:
                raise ValueError(f"emails[{idx_value}]: {exc}") from exc
        return normalized

    def _normalize_and_validate_birthday(
        self, raw_value: Optional[str]
    ) -> Optional[str]:
        """Strip optional birthday value and ensure it is a valid date."""
        normalized = self._clean_optional_string(raw_value, "birthday")
        if normalized is None:
            return None
        try:
            self.validator.validate_birthday(normalized)
        except InvalidBirthdayException as exc:
            raise ValueError(f"birthday: {exc}") from exc
        return normalized

    def _is_name_unique(
        self,
        contacts: List[Contact],
        name: str,
        *,
        skip_index: Optional[int] = None,
    ) -> bool:
        key = name.casefold()
        for idx, item in enumerate(contacts):
            if skip_index is not None and idx == skip_index:
                continue
            existing = item.name
            if isinstance(existing, str) and existing.strip().casefold() == key:
                return False
        return True

    def _load_contacts(self) -> List[Contact]:
        payload = self.storage.load()
        contacts_data = payload.get("contacts", []) # Отримуємо список dicts
        if not isinstance(contacts_data, list):
            raise ValueError("Storage payload is corrupted.")
        
        # --- ВИПРАВЛЕНО: Перетворюємо dicts на об'єкти Contact ---
        try:
            return [Contact(**data) for data in contacts_data]
        except TypeError:
            # Це може статися, якщо дані в JSON не відповідають моделі Contact
            raise ValueError("Storage data does not match Contact model.")

    
    def _save_contacts(self, contacts: List[Contact]) -> None:
        # Перетворюємо об'єкти Contact на dicts
        contacts_data = [asdict(contact) for contact in contacts]
        
        # Завантажуємо поточний payload, щоб не стерти нотатки
        payload = self.storage.load()
        current_notes_data = payload.get("notes", [])
        
        # Зберігаємо ОБИДВА ключі
        self.storage.save(StoragePayload(contacts=contacts_data, notes=current_notes_data))

    def _find_index(self, contacts: List[Contact], ident: str) -> Optional[int]:
        needle = ident.strip()
        _key = needle.casefold()
        for idx, item in enumerate(contacts):
            raw_id = item.id
            if isinstance(raw_id, str) and raw_id.strip() == needle:
                return idx
            name = item.name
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
        
        # 'entry' ВЖЕ є об'єктом Contact, оскільки _load_contacts() 
        # повертає List[Contact]. Просто повертаємо його.
        return entry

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
        normalized_birthday = self._normalize_and_validate_birthday(birthday)
        normalized_phones = self._normalize_and_validate_phones(phones)
        normalized_emails = self._normalize_and_validate_emails(emails)

        contact = Contact(
            id=str(uuid4()),
            name=name,
            address=normalized_address,
            phones=normalized_phones,
            emails=normalized_emails,
            birthday=normalized_birthday,
        )

        contacts.append(contact)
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

    # TODO: Olesia Baliuha - test please
    def list(
        self,
        sort_field: Optional[str] = None,
        lookup_days: Optional[Union[str, int]] = None,
    ) -> List[Contact]:
        """
        Return a list of all contacts.
        Optionally filter contacts by upcoming birthdays within a given number of days
        and/or sort the results by a specific field.
        """
        contacts = self._load_contacts()

        if isinstance(lookup_days, str):
            lookup_days = lookup_days.strip()

        if not lookup_days:
            return sort(sort_field, contacts)

        if isinstance(lookup_days, str) and not lookup_days.isdigit():
            raise ValueError("Please enter a valid number of days.")

        today = datetime.today()
        lookup_end_dt = today + timedelta(days=int(lookup_days))
        congrats_list: List[Contact] = []
        for contact in contacts:
            birthday_str = contact.birthday
            if not birthday_str:
                continue

            birthday = datetime.strptime(birthday_str, DATE_FORMAT)
            bday_this_year = self.__get_bday_this_year(birthday, today)
            if today <= bday_this_year <= lookup_end_dt:
                contact.congrats_date = self.__move_date_to_monday(bday_this_year)
                congrats_list.append(contact)

        return sort(sort_field, congrats_list)

    @staticmethod
    def __get_bday_this_year(birthday: datetime, today: datetime) -> datetime | date:
        """
        Return birthday adjusted for this or next year, handling leap years.
        """
        is_leap_birthday = (
            birthday.month == 2
            and birthday.day == 29
            and not calendar.isleap(today.year)
        )
        if is_leap_birthday:
            bday_this_year = date(today.year, 2, 28)
        else:
            bday_this_year = birthday.replace(year=today.year)

        if bday_this_year < today:
            bday_this_year = bday_this_year.replace(year=today.year + 1)

        return bday_this_year

    @staticmethod
    def __move_date_to_monday(congrats_date: datetime | date) -> datetime | date:
        """If birthday falls on weekend, move it to Monday."""
        if congrats_date.weekday() == 5:
            congrats_date += timedelta(days=2)
        elif congrats_date.weekday() == 6:
            congrats_date += timedelta(days=1)

        return congrats_date

    @staticmethod
    def __pretty_print(console: Console, contacts: List[Contact]) -> None:
        """Display a formatted table of contacts."""
        if not contacts:
            console.print("[bold red]No contacts to show.[/]")
            return

        table = Table(
            title="Your Contacts", show_lines=True, header_style="bold magenta"
        )
        table.add_column("Name", style="bold cyan")
        table.add_column("Address", style="dim")
        table.add_column("Birthday", justify="center")
        table.add_column("Phones", style="dim")
        table.add_column("Emails", style="dim")
        table.add_column("Created At", justify="center", style="dim")
        table.add_column("Updated At", justify="center", style="dim")

        # --- ВИПРАВЛЕНО ТУТ ---
        # Безпечно перевіряємо, чи існує атрибут, перш ніж його читати
        should_congratulate = (
            hasattr(contacts[0], 'congrats_date') and 
            contacts[0].congrats_date is not None
        )
        if should_congratulate:
            table.add_column("Congrats Date", justify="center")

        for contact in contacts:
            created_date = ""
            updated_date = ""
            
            if contact.created_at:
                try:
                    # Перетворюємо ISO datetime на читабельний формат
                    dt = datetime.fromisoformat(contact.created_at.replace("Z", "+00:00"))
                    created_date = dt.strftime('%Y-%m-%d %H:%M')
                except (ValueError, AttributeError):
                    created_date = contact.created_at
                    
            if contact.updated_at:
                try:
                    dt = datetime.fromisoformat(contact.updated_at.replace("Z", "+00:00"))
                    updated_date = dt.strftime('%Y-%m-%d %H:%M')
                except (ValueError, AttributeError):
                    updated_date = contact.updated_at
            
            row = [
                contact.name or "",
                contact.address or "",
                contact.birthday or "",
                ", ".join(contact.phones) if contact.phones else "",
                ", ".join(contact.emails) if contact.emails else "",
                created_date,
                updated_date,
            ]
            if should_congratulate:
                congrats_date = getattr(contact, 'congrats_date', None)
                if congrats_date:
                    if hasattr(congrats_date, 'strftime'):
                        row.append(congrats_date.strftime('%Y-%m-%d'))
                    else:
                        row.append(str(congrats_date))
                else:
                    row.append('N/A')
            table.add_row(*row)

        console.print(table)

    def handle_list(self, console: Console, prompt: PromptFn) -> None:
        '''
        Handle user interaction for listing contacts with optional filters.
        '''
        lookup_days = prompt(
            "Number of days to lookup upcoming birthdays (leave blank to list all): "
        )
        
        # Show available sorting options
        console.print("[bold cyan]Available sort fields:[/] name, address, birthday, created_at, updated_at")
        sort_field = prompt("Field to sort output (optional): ")
        
        contacts = self.list(sort_field, lookup_days)
        self.__pretty_print(console, contacts)

    def find(self, query: str) -> List[Contact]:
        """
        Case-insensitive search across name/address/phones/emails.
        Returns a list of matching Contact objects.
        """
        query = query.strip().casefold()
        if not query:
            return []

        contacts = self._load_contacts()  # Це поверне List[Contact]
        found_contacts: List[Contact] = []

        for entry in contacts:  # 'entry' - це об'єкт Contact
            is_match = False

            # ВИПРАВЛЕНО: Використовуємо 'entry.name' (атрибут об'єкта)
            name = entry.name
            if isinstance(name, str) and query in name.casefold():
                is_match = True

            if not is_match:
                # ВИПРАВЛЕНО: Використовуємо 'entry.address'
                address = entry.address
                if address and isinstance(address, str) and query in address.casefold():
                    is_match = True

            if not is_match:
                # ВИПРАВЛЕНО: Використовуємо 'entry.phones'
                phones = entry.phones
                if isinstance(phones, list):
                    for phone in phones:
                        if isinstance(phone, str) and query in phone:
                            is_match = True
                            break

            if not is_match:
                # ВИПРАВЛЕНО: Використовуємо 'entry.emails'
                emails = entry.emails
                if isinstance(emails, list):
                    for email in emails:
                        if isinstance(email, str) and query in email.casefold():
                            is_match = True
                            break

            if is_match:
                # 'entry' - це вже об'єкт Contact,
                # тому нам не потрібно його перетворювати
                found_contacts.append(entry)

        return found_contacts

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

        entry = contacts[idx]
        pending_changes: Dict[str, Any] = {}

        normalized_name = self._require_name(contact.name)
        current_name = entry.name
        if current_name is None or not isinstance(current_name, str):
            raise ValueError("Stored contact is corrupted: 'name' is invalid.")
        if current_name != normalized_name:
            if not self._is_name_unique(contacts, normalized_name, skip_index=idx):
                raise ValueError(f"Contact '{normalized_name}' already exists.")
            pending_changes["name"] = normalized_name

        for field, normalized_value in (
            ("address", self._clean_optional_string(contact.address, "address")),
            ("birthday", self._normalize_and_validate_birthday(contact.birthday)),
        ):
            current_value = getattr(entry, field, "")
            if current_value is not None and not isinstance(current_value, str):
                raise ValueError(
                    f"Stored contact is corrupted: '{field}' must be a string or None."
                )
            if current_value != normalized_value:
                pending_changes[field] = normalized_value

        for field, normalized_list in (
            ("phones", self._normalize_and_validate_phones(contact.phones)),
            ("emails", self._normalize_and_validate_emails(contact.emails)),
        ):
            current_value = getattr(entry, field, "")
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

        # TODO: Valsyl please test
        for field, value in pending_changes.items():
            setattr(entry, field, value)

        entry.updated_at = now()
        contacts[idx] = entry
        self._save_contacts(contacts)
        return entry

    def handle_find(self, console: Console, prompt: PromptFn) -> None:
        query = prompt("Enter search query, \n(type some entry in Names,Address,Phones,Emails): ", required=True)
        if not query:
            console.print("[bold red]Search query cannot be empty.[/]")
            return

        try:
            self.__pretty_print(console, self.find(query))
        except ValueError as e:
            console.print(f"[bold red]Error during search: {e}[/]")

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
        filtered = [
            c
            for c in contacts
            if c.id != ident and c.name.casefold() != ident.casefold()
        ]
        if len(filtered) == len(contacts):
            return False
        self._save_contacts(filtered)
        return True

    def handle_delete(self, console: Console, prompt: PromptFn) -> None:
        ident = prompt("Name or Id: ", required=True)
        if self.delete(ident or ""):
            console.print("[bold green]Contact deleted successfully[/]")
        else:
            console.print("[bold red]No such name or id in the address book[/]")

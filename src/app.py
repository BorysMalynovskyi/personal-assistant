from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Optional

from rich.console import Console

from services import ContactService, NoteService
from settings_dev import CONTACTS_DATA_PATH, NOTES_DATA_PATH
from storage import JSONStorage


def init_services() -> tuple[ContactService, Optional[NoteService]]:
    """Instantiate storages and services so the app can start from persisted data."""
    contacts_storage = JSONStorage(Path(CONTACTS_DATA_PATH).expanduser())
    notes_storage = JSONStorage(Path(NOTES_DATA_PATH).expanduser())
    contact_service = ContactService(contacts_storage)
    try:
        note_service = NoteService(notes_storage)
    except NotImplementedError:
        note_service = None
    return contact_service, note_service


def _prompt(message: str, *, required: bool = False) -> Optional[str]:
    while True:
        value = input(message).strip()
        if value or not required:
            return value if value else None
        print("Value is required.")


def _prompt_sequence(message: str) -> Optional[list[str]]:
    raw = input(message).strip()
    if not raw:
        return None
    items = [item.strip() for item in raw.split(",")]
    cleaned = [item for item in items if item]
    return cleaned if cleaned else []


def _handle_add(console: Console, service: ContactService) -> None:
    name = _prompt("Name: ", required=True)
    address = _prompt("Address (optional): ")
    birthday = _prompt("Birthday YYYY-MM-DD (optional): ")
    phones = _prompt_sequence("Phones (comma-separated, blank=skip): ")
    emails = _prompt_sequence("Emails (comma-separated, blank=skip): ")

    contact = service.add(
        name=name or "",
        address=address,
        birthday=birthday,
        phones=phones,
        emails=emails,
    )
    console.print("[bold green]Contact created successfully[/]")
    console.print(asdict(contact))


def _handle_edit(console: Console, service: ContactService) -> None:
    ident = _prompt("Identifier (id or unique name): ", required=True)
    fields: dict[str, object] = {}

    name = _prompt("New name (blank=skip): ")
    if name:
        fields["name"] = name

    address = _prompt("New address (blank=skip): ")
    if address is not None:
        fields["address"] = address

    birthday = _prompt("New birthday YYYY-MM-DD (blank=skip): ")
    if birthday is not None:
        fields["birthday"] = birthday

    phones = _prompt_sequence("New phones (comma-separated, blank=skip): ")
    if phones is not None:
        fields["phones"] = phones

    emails = _prompt_sequence("New emails (comma-separated, blank=skip): ")
    if emails is not None:
        fields["emails"] = emails

    if not fields:
        console.print("[bold yellow]No updates provided.[/]")
        return

    contact = service.edit(ident or "", **fields)
    console.print("[bold green]Contact updated successfully[/]")
    console.print(asdict(contact))


def run_cli(console: Console, contact_service: ContactService) -> None:
    console.print("[bold cyan]Available commands: add, edit, exit[/]")
    while True:
        command = _prompt("Command: ")
        if not command:
            continue
        cmd = command.lower()
        try:
            if cmd == "add":
                _handle_add(console, contact_service)
            elif cmd == "edit":
                _handle_edit(console, contact_service)
            elif cmd == "exit":
                console.print("[bold cyan]Bye![/]")
                break
            else:
                console.print(f"[bold red]Unknown command: {command}[/]")
        except Exception as exc:  # noqa: BLE001
            console.print(f"[bold red]Error:[/] {exc}")


def main() -> tuple[ContactService, Optional[NoteService]]:
    console = Console()
    contact_service, note_service = init_services()
    if note_service is None:
        console.print("[bold yellow]NoteService is not implemented yet. Notes are disabled.[/]")
    run_cli(console, contact_service)
    return contact_service, note_service


if __name__ == "__main__":
    main()

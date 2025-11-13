from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console

from services import ContactService, NoteService
from settings_dev import CONTACTS_DATA_PATH
from storage import JSONStorage


def init_services() -> tuple[ContactService, Optional[NoteService]]:
    """Instantiate storages and services so the app can start from persisted data."""
    shared_storage = JSONStorage(Path(CONTACTS_DATA_PATH).expanduser())
    contact_service = ContactService(shared_storage)
    try:
        note_service = NoteService(shared_storage)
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


def run_cli(
    console: Console,
    contact_service: ContactService,
    note_service: Optional[NoteService],
) -> None:
    """Run a simple command-line interface for the services."""
    if note_service:
        console.print("[bold cyan]Available commands:[/]")
        console.print(
            "[bold cyan]Contacts:[/] add-contact, edit-contact, list-contacts, delete-contact"
        )
        console.print(
            "[bold cyan]Notes:[/] add-note, edit-note, list-notes, delete-note"
        )
        console.print("[bold cyan]General:[/] exit")
    else:
        console.print(
            "[bold cyan]Available commands: add-contact, edit-contact, list-contacts, delete-contact, exit[/]"
        )

    while True:
        command = _prompt("Command: ")
        if not command:
            continue
        cmd = command.lower()
        try:
            # Contact commands
            if cmd in ["add", "add-contact"]:
                contact_service.handle_add(console, _prompt, _prompt_sequence)
            elif cmd in ["edit", "edit-contact"]:
                contact_service.handle_edit(console, _prompt, _prompt_sequence)
            elif cmd in ["list", "list-contacts"]:
                contacts = contact_service.list()
                console.print(contacts)
            elif cmd in ["delete", "delete-contact"]:
                contact_service.handle_delete(console, _prompt)
            elif cmd == "notes":  # Legacy compatibility
                contact_service.handle_notes(console, _prompt, _prompt_sequence)

            # Note commands (if service available)
            elif note_service and cmd in ["add-note", "note-add"]:
                note_service.handle_add(console, _prompt, _prompt_sequence)
            elif note_service and cmd in ["edit-note", "note-edit"]:
                note_service.handle_edit(console, _prompt, _prompt_sequence)
            elif note_service and cmd in ["list-notes", "note-list"]:
                note_service.handle_list(console)
            elif note_service and cmd in ["delete-note", "note-delete"]:
                note_service.handle_delete(console, _prompt)

            elif cmd in ["close", "exit"]:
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
        console.print(
            "[bold yellow]NoteService is not implemented yet. Notes are disabled.[/]"
        )
    run_cli(console, contact_service, note_service)
    return contact_service, note_service


if __name__ == "__main__":
    main()

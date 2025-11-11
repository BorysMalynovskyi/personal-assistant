from pathlib import Path

from rich.console import Console

from services import ContactService, NoteService
from storage import JSONStorage
from settings_dev import CONTACTS_DATA_PATH, NOTES_DATA_PATH


def init_services() -> tuple[ContactService, NoteService]:
    """Instantiate storages and services so the app can start from persisted data."""
    contacts_storage = JSONStorage(Path(CONTACTS_DATA_PATH).expanduser())
    notes_storage = JSONStorage(Path(NOTES_DATA_PATH).expanduser())
    return ContactService(contacts_storage), NoteService(notes_storage)


def main() -> tuple[ContactService, NoteService]:
    console = Console()
    contact_service, note_service = init_services()
    console.print("[bold green]Personal Assistant ready.[/]")
    return contact_service, note_service


if __name__ == "__main__":
    main()

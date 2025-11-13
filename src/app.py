from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console

from services import ContactService, NoteService
from settings_dev import CONTACTS_DATA_PATH
from storage import JSONStorage

from functools import partial
import difflib  
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import NestedCompleter
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory



def parse_input(user_input):
    """
    Розбиває введений рядок на команду та аргументи.
    """
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args

def _prompt(session: PromptSession, console: Console, message: str, *, required: bool = False) -> Optional[str]:
    while True:
        # Використовуємо session.prompt() замість input()
        value = session.prompt(message, completer=None, auto_suggest=None).strip()
        if value or not required:
            return value if value else None
        console.print("[bold red]Value is required.[/]")

def _prompt_sequence(session: PromptSession, console: Console, message: str) -> Optional[list[str]]:
    # Використовуємо session.prompt() замість input()
    raw = session.prompt(message, completer=None, auto_suggest=None).strip()
    if not raw:
        return None
    items = [item.strip() for item in raw.split(",")]
    cleaned = [item for item in items if item]
    return cleaned if cleaned else []

# --- (init_services залишається без змін) ---

def init_services() -> tuple[ContactService, Optional[NoteService]]:
    """Instantiate storages and services so the app can start from persisted data."""
    shared_storage = JSONStorage(Path(CONTACTS_DATA_PATH).expanduser())
    contact_service = ContactService(shared_storage)
    try:
        note_service = NoteService(shared_storage)
    except NotImplementedError:
        note_service = None
    return contact_service, note_service

# --- (get_closest_command залишається без змін) ---

def get_closest_command(user_command, all_commands):
    """
    (РЕЗЕРВНИЙ МЕТОД "Did you mean...?")
    """
    matches = difflib.get_close_matches(
        user_command, all_commands, n=1, cutoff=0.6
    )
    if matches:
        return matches[0]
    return None

# --- ОНОВЛЕНА ФУНКЦІЯ run_cli ---

def run_cli(
    console: Console,
    contact_service: ContactService,
    note_service: Optional[NoteService],
) -> None:
    """
    Запускає CLI з інтегрованим prompt_toolkit.
    """
    
    # --- Налаштування prompt_toolkit (перенесено сюди) ---
    all_commands = [
        "add", "add-contact",
        "edit", "edit-contact",
        "list", "list-contacts",
        "delete", "delete-contact",
        "notes",
        "add-note", "note-add",
        "edit-note", "note-edit",
        "list-notes", "note-list",
        "delete-note", "note-delete",
        "close", "exit"
    ]
    command_options = {command: None for command in all_commands}
    command_completer = NestedCompleter.from_nested_dict(command_options)
    command_session = PromptSession(
        completer=command_completer,
        auto_suggest=AutoSuggestFromHistory()
    )
    # СЕСІЯ ДЛЯ ВВЕДЕННЯ ДАНИХ (проста, без підказок команд)
    input_session = PromptSession(
        auto_suggest=AutoSuggestFromHistory()
    )
    prompt_with_session = partial(_prompt, input_session, console)
    prompt_seq_with_session = partial(_prompt_sequence, input_session, console)
    # --- Кінець налаштування ---

    # (Виведення доступних команд залишаємо без змін)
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
        try:
            # === ЗАМІНА _prompt НА session.prompt ===
            user_input = command_session.prompt("Command: ")

            if not user_input:
                continue
            
            # Використовуємо parse_input замість .lower()
            cmd, *args = parse_input(user_input)

            # Contact commands
            if cmd in ["add", "add-contact"]:
                contact_service.handle_add(console, prompt_with_session, prompt_seq_with_session)
            elif cmd in ["edit", "edit-contact"]:
                contact_service.handle_edit(console, prompt_with_session, prompt_seq_with_session)
            elif cmd in ["list", "list-contacts"]:
                contacts = contact_service.list()
                console.print(contacts)
            elif cmd in ["delete", "delete-contact"]:
                contact_service.handle_delete(console, prompt_with_session)
            elif cmd == "notes":  # Legacy compatibility
                contact_service.handle_notes(console, prompt_with_session, prompt_seq_with_session)

            # Note commands
            elif note_service and cmd in ["add-note", "note-add"]:
                note_service.handle_add(console, prompt_with_session, prompt_seq_with_session)
            elif note_service and cmd in ["edit-note", "note-edit"]:
                note_service.handle_edit(console, prompt_with_session, prompt_seq_with_session)
            elif note_service and cmd in ["list-notes", "note-list"]:
                note_service.handle_list(console)
            elif note_service and cmd in ["delete-note", "note-delete"]:
                note_service.handle_delete(console, prompt_with_session)

            elif cmd in ["close", "exit"]:
                # TODO: Додати логіку збереження тут
                # contact_service.storage.save(contact_service.contacts)
                # note_service.storage.save(note_service.notes)
                console.print("[bold cyan]Bye![/]")
                break
            
            # --- Блок "Вгадування" (difflib) ---
            else:
                suggestion = get_closest_command(cmd, all_commands)
                if suggestion:
                    console.print(
                        f"[bold red]Unknown command. Did you mean: '{suggestion}'?[/]"
                    )
                else:
                    console.print(f"[bold red]Unknown command: {cmd}[/]")
        
        except (KeyboardInterrupt, EOFError):
            # Обробка Ctrl+C / Ctrl+D
            # TODO: Додати логіку збереження тут
            console.print("\n[bold cyan]Bye![/]")
            break
        except Exception as exc:  # noqa: BLE001
            console.print(f"[bold red]Error:[/] {exc}")


def main() -> tuple[ContactService, Optional[NoteService]]:
    console = Console()
    contact_service, note_service = init_services()
    console.print("[bold green]Personal Assistant ready.[/]")

    # (Видаляємо старий цикл while True звідси)
    
    if note_service is None:
        console.print(
            "[bold yellow]NoteService is not implemented yet. Notes are disabled.[/]"
        )
    
    # Тепер main() просто запускає run_cli()
    run_cli(console, contact_service, note_service)
    return contact_service, note_service


if __name__ == "__main__":
    main()
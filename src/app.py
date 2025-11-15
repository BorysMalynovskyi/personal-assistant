from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table

from .services import ContactService, NoteService
from .settings_dev import CONTACTS_DATA_PATH
from .storage import JSONStorage

from functools import partial
import difflib

from prompt_toolkit import PromptSession
from prompt_toolkit.completion import NestedCompleter
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory


def parse_input(user_input):
    """Split raw CLI input into a normalized command and trailing args."""
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


def _prompt(
    session: PromptSession, console: Console, message: str, *, required: bool = False
) -> Optional[str]:
    while True:
        value = session.prompt(message, completer=None, auto_suggest=None).strip()
        if value or not required:
            return value if value else None
        console.print("[bold red]Value is required.[/]")


def _prompt_sequence(
    session: PromptSession, console: Console, message: str
) -> Optional[list[str]]:
    # Use session.prompt() instead of input()
    raw = session.prompt(message, completer=None, auto_suggest=None).strip()
    if not raw:
        return None
    items = [item.strip() for item in raw.split(",")]
    cleaned = [item for item in items if item]
    return cleaned if cleaned else []


def init_services() -> tuple[ContactService, Optional[NoteService]]:
    """Instantiate storages and services so the app can start from persisted data."""
    shared_storage = JSONStorage(Path(CONTACTS_DATA_PATH).expanduser())
    contact_service = ContactService(shared_storage)
    try:
        note_service = NoteService(shared_storage)
    except NotImplementedError:
        note_service = None
    return contact_service, note_service


def get_closest_command(user_command, all_commands):
    matches = difflib.get_close_matches(user_command, all_commands, n=1, cutoff=0.6)
    if matches:
        return matches[0]
    return None


def show_help(console: Console):
    print_console = Console()

    table = Table(
        title="Available Commands", show_header=True, header_style="bold magenta"
    )

    table.add_column("Command", style="cyan", width=20)
    table.add_column("Description", style="green", overflow="fold")

    table.add_row("add-contact", "Add a new contact \\[name] \\[phone]")
    table.add_row("edit-contact", "Change a contact's phone \\[name] \\[old] \\[new]")
    table.add_row("list-contacts", "Show all contacts")
    table.add_row("delete-contact", "Delete a contact \\[name]")
    table.add_row("search-contact", "Enter search query: \\[query]")
    table.add_row("notes", "Legacy command (deprecated)")
    table.add_row("", "")
    table.add_row("add-note", "Add a new note \\[text]")
    table.add_row("edit-note", "Edit a note \\[id] \\[new text]")
    table.add_row("list-notes", "Show all notes")
    table.add_row("delete-note", "Delete a note \\[id]")
    table.add_row("search-note", "Enter search query: \\[query]")
    table.add_row("", "")
    table.add_row("help", "Show this help table")
    table.add_row("close / exit", "Exit the program")

    print_console.print(table)


def run_cli(
    console: Console,
    contact_service: ContactService,
    note_service: Optional[NoteService],
) -> None:
    """
    Run CLI with integrated prompt_toolkit.
    """

    all_commands = [
        "add",
        "add-contact",
        "edit",
        "edit-contact",
        "list",
        "list-contacts",
        "search-contact",
        "delete",
        "delete-contact",
        "notes",
        "add-note",
        "note-add",
        "edit-note",
        "note-edit",
        "list-notes",
        "note-list",
        "delete-note",
        "note-delete",
        "search-notes",
        "search-note",
        "close",
        "exit",
        "help",
    ]
    command_options = {command: None for command in all_commands}
    command_completer = NestedCompleter.from_nested_dict(command_options)
    command_session = PromptSession(
        completer=command_completer, auto_suggest=AutoSuggestFromHistory()
    )
    input_session = PromptSession(auto_suggest=AutoSuggestFromHistory())
    prompt_with_session = partial(_prompt, input_session, console)
    prompt_seq_with_session = partial(_prompt_sequence, input_session, console)
    # --- End of setup ---

    if note_service:
        console.print("[bold cyan]Available commands:[/]")
        console.print(
            "[bold cyan]Contacts:[/] add-contact, edit-contact, list-contacts, delete-contact"
        )
        console.print(
            "[bold cyan]Notes:[/] add-note, edit-note, list-notes, delete-note, search-notes"
        )
        console.print("[bold cyan]General:[/] exit")
    else:
        console.print(
            "[bold cyan]Available commands: add-contact, edit-contact, list-contacts, delete-contact, exit[/]"
        )

    while True:
        try:
            user_input = command_session.prompt("Command: ")

            if not user_input:
                continue

            cmd, *args = parse_input(user_input)

            if cmd in ["add", "add-contact"]:
                contact_service.handle_add(
                    console, prompt_with_session, prompt_seq_with_session
                )
            elif cmd in ["edit", "edit-contact"]:
                contact_service.handle_edit(
                    console, prompt_with_session, prompt_seq_with_session
                )
            elif cmd in ["list", "list-contacts"]:
                contact_service.handle_list(console, prompt_with_session)
            elif cmd in ["delete", "delete-contact"]:
                contact_service.handle_delete(console, prompt_with_session)

            elif note_service and cmd in ["add-note", "note-add"]:
                note_service.handle_add(
                    console, prompt_with_session, prompt_seq_with_session
                )
            elif note_service and cmd in ["edit-note", "note-edit"]:
                note_service.handle_edit(
                    console, prompt_with_session, prompt_seq_with_session
                )
            elif note_service and cmd in ["list-notes", "note-list"]:
                note_service.handle_list(console, prompt_seq_with_session)
            elif note_service and cmd in ["delete-note", "note-delete"]:
                note_service.handle_delete(console, prompt_with_session)
            elif note_service and cmd in ["search-notes", "note-search"]:
                note_service.handle_search(console, prompt_with_session)
            elif cmd == "search-contact":
                contact_service.handle_find(console, prompt_with_session)
                note_service.handle_search(console, prompt_seq_with_session)
            elif cmd == "help":
                show_help(console)

            elif cmd in ["close", "exit"]:
                console.print("[bold cyan]Bye![/]")
                break

            else:
                suggestion = get_closest_command(cmd, all_commands)
                if suggestion:
                    console.print(
                        f"[bold red]Unknown command. Did you mean: '{suggestion}'?[/]"
                    )
                else:
                    console.print(f"[bold red]Unknown command: {cmd}[/]")

        except (KeyboardInterrupt, EOFError):
            console.print("\n[bold cyan]Bye![/]")
            break
        except Exception as exc:  # noqa: BLE001
            console.print(f"[bold red]Error:[/] {exc}")


def main() -> tuple[ContactService, Optional[NoteService]]:
    """Boot the services, notify the user, and start the CLI loop."""
    console = Console()
    contact_service, note_service = init_services()
    console.print("[bold green]Personal Assistant ready.[/]")

    if note_service is None:
        console.print(
            "[bold yellow]NoteService is not implemented yet. Notes are disabled.[/]"
        )

    run_cli(console, contact_service, note_service)
    return contact_service, note_service


if __name__ == "__main__":
    main()

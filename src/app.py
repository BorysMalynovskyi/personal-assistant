from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console

from services import ContactService, NoteService
from settings_dev import CONTACTS_DATA_PATH
from storage import JSONStorage

import difflib  # Імпортуємо для "вгадування" неправильно введених команд
# імпорти з prompt_toolkit для інтерактивних підказок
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

def get_closest_command(user_command, all_commands):
    """
    (РЕЗЕРВНИЙ МЕТОД "Did you mean...?")
    Ця функція спрацьовує ПІСЛЯ того, як користувач ввів
    невідому команду (тобто, її не було в 'elif' блоці).
    Вона порівнює введену команду (user_command) зі списком
    всіх дійсних команд (all_commands).
    """
    # Знаходить список найбільш схожих слів.
    matches = difflib.get_close_matches(
        user_command,  # Що ввів користувач (напр. "ad")
        all_commands,  # З чим порівнювати (список всіх команд)
        n=1,           # Просимо повернути тільки 1 найкращий збіг
        cutoff=0.6     # Мінімальний рівень схожості (60%).
                       # Це запобігає дивним підказкам.
    )

    if matches:
        return matches[0]  # Повертаємо найкращий збіг (напр. "add-contact")
    return None  # Якщо схожих не знайдено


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
    console.print("[bold green]Personal Assistant ready.[/]")
    
    # Список всіх доступних команд.
    # Він використовується ДЛЯ ОБОХ систем "вгадування":
    # 1. Для інтерактивних підказок (prompt_toolkit)
    # 2. Для резервного "Did you mean...?" (difflib)
    all_commands = [
        "close", "exit", "hello",
        "add-contact", "change-contact", "find-contact", "all-contacts",
        "add-birthday", "show-birthday", "birthdays",
        "add-note", "find-notes", "edit-note", "delete-note",
        "find-by-tag", "sort-by-tags"
    ]

    # --- Налаштування prompt_toolkit  ---

    # 1. Створюємо словник правил для NestedCompleter.
    #    Ми кажемо: "Коли користувач вводить команду (ключ),
    #    ми НЕ пропонуємо жодних підказок для аргументів (значення None)".
    #    Це вирішує проблему, коли підказки з'являлися
    #    під час введення імені або номера телефону.
    command_options = {command: None for command in all_commands}

    # 2. Створюємо 'Completer'.
    #    NestedCompleter - це "розумний" комплітер, який розуміє
    #    структуру команди (команда + аргументи).
    command_completer = NestedCompleter.from_nested_dict(command_options)

    # 3. Створюємо 'PromptSession'. Це об'єкт, який замінить
    #    стандартний input() і буде використовувати наші підказки.
    session = PromptSession(
        # completer=... : каже сесії, які слова використовувати
        # для спливаючого меню підказок.
        completer=command_completer,
        # auto_suggest=... : каже сесії пропонувати "сірий текст"
        # (як у браузері) на основі команд,
        # які користувач вже вводив раніше.
        auto_suggest=AutoSuggestFromHistory()
    )
    # --- Кінець налаштування ---

    while True:
        try:
            # === ЗАМІНА input() НА session.prompt() ===
            # Тепер, коли користувач почне вводити "add", він побачить
            # спливаюче меню з "add-contact", "add-birthday" тощо.
            user_input = session.prompt("Enter a command: ")

            if not user_input:
                continue

            command, *args = parse_input(user_input)

            if command in ["close", "exit"]:
                
                print("TODO Implement Save ->тут запуск збереження даних у файли json")
                
                print("Good bye!")
                break

            elif command == "hello":
                print("How can I help you?")

            # --- Команди контактів ---
            elif command == "add-contact":
                print("TODO Implement add-contact")
            elif command == "change-contact":
                print("TODO Implement change-contact")
            elif command == "find-contact":
                print("TODO Implement find-contact")
            elif command == "all-contacts":
                print("TODO Implement all-contacts")
            elif command == "add-birthday":
                print("TODO Implement add-birthday")
            elif command == "show-birthday":
                print("TODO Implement show-birthday")
            elif command == "birthdays":
                print("TODO Implement birthdays")

            # --- Команди нотаток ---
            elif command == "add-note":
                print("TODO Implement add-note")
            elif command == "find-notes":
                print("TODO Implement find-notes")
            elif command == "edit-note":
                print("TODO Implement edit-note")
            elif command == "delete-note":
                print("TODO Implement delete-note")
            elif command == "find-by-tag":
                print("TODO Implement find-by-tag")
            elif command == "sort-by-tags":
                print("TODO Implement sort-by-tags")

            # --- Блок "Вгадування" (РЕЗЕРВНИЙ МЕТОД) ---
            else:
                # Цей блок спрацює, якщо команда не "close", не "add" тощо.
                # Тобто, користувач проігнорував інтерактивні підказки
                # і ввів щось невідоме (напр. "hellp" або "ad").
                suggestion = get_closest_command(command, all_commands)

                if suggestion:
                    # Якщо difflib знайшов схожий варіант:
                    print(f"Невірна команда. Можливо, ви мали на увазі: "
                          f"'{suggestion}'?")
                else:
                    # Якщо навіть difflib нічого не знайшов:
                    print("Невірна команда. Спробуйте 'hello' або іншу команду.")

        except (KeyboardInterrupt, EOFError):
            # Обробка Ctrl+C або Ctrl+D
            
              # TODO Implement Save ->тут запуск збереження даних у файли json
            print("TODO Implement Save ->тут запуск збереження даних у файли json")
              
            print("\nGood bye!")
            break

    
    if note_service is None:
        console.print(
            "[bold yellow]NoteService is not implemented yet. Notes are disabled.[/]"
        )
    run_cli(console, contact_service, note_service)
    return contact_service, note_service


if __name__ == "__main__":
    main()

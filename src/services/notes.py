from typing import  List, Optional, cast
from datetime import datetime, timedelta
from uuid import uuid4
from rich.console import Console
import re
from ..storage import JSONStorage, StoragePayload
from ..utils import now
from ..models import Note
from dataclasses import asdict


class NoteService:
    """Service for managing notes."""

    def __init__(self, storage: JSONStorage):
        self.storage = storage

    def _format_datetime(self, iso_datetime: str) -> str:
        """Convert ISO datetime to readable local time."""
        try:
            dt = datetime.fromisoformat(iso_datetime.replace("Z", "+00:00"))
            # Convert to local time and format
            local_dt = dt.astimezone()
            return local_dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, AttributeError):
            return iso_datetime  # Return original if parsing fails

    def _load_notes(self) -> List[Note]:
        payload = self.storage.load()
        # ВИПРАВЛЕНО: Використовуємо .get() для доступу до ключа "notes"
        notes_data = payload.get("notes", []) 
        if not isinstance(notes_data, list):
            raise ValueError("Storage payload is corrupted.")
        
        # ВИПРАВЛЕНО: Перетворюємо dicts на об'єкти Note
        try:
            return [Note(**data) for data in notes_data]
        except TypeError:
            raise ValueError("Storage data does not match Note model.")

    def _save_notes(self, notes: List[Note]) -> None:
        """Перетворює об'єкти Note на dicts та зберігає у StoragePayload."""
        # Перетворюємо об'єкти Note назад на словники
        # print("---!!! Я ВИКОРИСТОВУЮ НОВИЙ ФАЙЛ notes.py !!!---")
        notes_data = [asdict(note) for note in notes]

        # Завантажуємо поточні контакти, щоб не стерти їх
        # (Це припускає, що storage.load() швидкий)
        
        # --- ОСЬ ТУТ МАЄ БУТИ .get() ---
        current_contacts_data = self.storage.load().get("contacts", [])
        print("current", current_contacts_data) 
        # Зберігаємо ОБИДВА ключі
        self.storage.save(
        StoragePayload(contacts=current_contacts_data, notes=notes_data)
        )

    def _find_index(self, notes: List[Note], ident: str) -> Optional[int]:
        needle = ident.strip()
        for idx, item in enumerate(notes):
            raw_id = item.id
            if isinstance(raw_id, str) and raw_id.strip() == needle:
                return idx
        return None

    def add(self, text: str, tags: Optional[List[str]] = None) -> Note:
        """Create and persist a note with optional tags."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Note text cannot be empty.")

        cleaned_text = text.strip()

        timestamp = now()
        note = Note(
            id=str(uuid4()),
            text=cleaned_text,
            created_at=timestamp,
            updated_at=timestamp,
        )

        # Work by Volodymyr Yusyp beneath (Add tags) 57-67
        # Check if not None
        if tags:
            if isinstance(tags, list):
                for tag in tags:
                    if str(tag) not in note.tags:
                        note.tags.append(str(tag))
            else:
                raise TypeError(f"{tags} must be List type!")

        notes = self._load_notes()
        notes.append(note)
        self._save_notes(notes)
        return note

    def list_by_tag(
        self, tags: Optional[List[str]] = None, sort: str = "created"
    ) -> List[Note]:
        """List notes filtered by tags and sorted by 'created' or 'text'."""
        
        # ВИПРАВЛЕНО: Використовуємо _load_notes() для отримання ОБ'ЄКТІВ Note
        notes = self._load_notes() 
        res = list()

        if tags:
            if isinstance(tags, list):
                for tag in tags:
                    for note in notes: # 'note' - це вже об'єкт Note
                        if tag in note.tags:
                            if note not in res: # Уникаємо дублікатів
                                res.append(note)
            else:
                raise TypeError(f"{tags} must be List type!")
        else:  # if None check
            res = notes

        if sort == "created":
            res = sorted(res, key=lambda x: x.created_at)
        elif sort == "text":
            res = sorted(res, key=lambda x: x.text)

        return res

    # TODO: Volodymyr test please
    def edit(self, ident: str, **fields) -> Note:
        """Update note text/tags; return updated Note."""
        notes = self._load_notes()
        idx = self._find_index(notes, ident)
        if idx is None:
            raise ValueError(f"Note '{ident}' not found.")

        entry = notes[idx]
        has_changes = False

        if "text" in fields:
            new_text = fields["text"]
            if not isinstance(new_text, str) or not new_text.strip():
                raise ValueError("Note text cannot be empty.")
            if entry.text != new_text.strip():
                entry.text = new_text.strip()
                has_changes = True

        if "tags" in fields:
            new_tags = fields["tags"] or []
            if not isinstance(new_tags, list):
                raise ValueError("Tags must be a list of strings.")
            cleaned_tags = [
                tag.strip() for tag in new_tags if isinstance(tag, str) and tag.strip()
            ]
            if entry.tags != cleaned_tags:
                entry.tags = cleaned_tags
                has_changes = True

        if not has_changes:
            raise ValueError("No changes detected.")

        entry.updated_at = now()
        notes[idx] = entry
        self._save_notes(notes)
        return entry

    def delete(self, ident: str) -> bool:
        """Delete a note by id. Returns True if deleted."""
        notes = self._load_notes()
        idx = self._find_index(notes, ident)
        if idx is None:
            return False

        notes.pop(idx)
        self._save_notes(notes)
        return True

    def handle_add(self, console, prompt_func, prompt_sequence_func):
        """Handle adding a new note via CLI."""
        text = prompt_func("Note text: ", required=True)
        if not text:
            console.print("[bold red]Note text is required.[/]")
            return

        tags_input = prompt_sequence_func("Tags (comma-separated, optional): ")
        tags = tags_input if tags_input else []

        try:
            note = self.add(text, tags)
            console.print("[bold green]✅ Note added successfully![/]")
            console.print(f"[bold cyan]Text:[/] {note.text}")
            if note.tags:
                console.print(f"[bold cyan]Tags:[/] {', '.join(note.tags)}")
            console.print(
                f"[bold cyan]Created:[/] {self._format_datetime(note.created_at)}"
            )
        except (ValueError, OSError) as e:
            console.print(f"[bold red]Error adding note: {e}[/]")

    def handle_list(self, console, prompt_sequence_func):
        """Handle listing all notes via CLI."""
        try:
            tags_input = prompt_sequence_func(
                "Tags filter (comma-separated, optional): "
            )
            tags = tags_input if tags_input else None
            sort_input = prompt_sequence_func(
                "Sort filter (created[default]/text) (optional): "
            )
            sort, *_ = sort_input if sort_input else "created"
            notes = self.list_by_tag(tags, sort)
            if not notes:
                console.print("[bold yellow]No notes found.[/]")
                return

            console.print(f"[bold cyan]Found {len(notes)} note(s):[/]")
            for i, note in enumerate(notes, 1):
                console.print(f"[bold green]{i}.[/] {note.text}")
                if note.tags:
                    console.print(f"   [bold cyan]Tags:[/] {', '.join(note.tags)}")
                console.print(
                    f"   [bold cyan]Created:[/] {self._format_datetime(note.created_at)}"
                )
                if note.updated_at != note.created_at:
                    console.print(
                        f"   [bold cyan]Updated:[/] {self._format_datetime(note.updated_at)}"
                    )
                console.print()
        except (ValueError, OSError) as e:
            console.print(f"[bold red]Error listing notes: {e}[/]")

    def handle_edit(self, console, prompt_func, prompt_sequence_func):
        """Handle editing a note via CLI."""
        notes = self.list_by_tag()
        if not notes:
            console.print("[bold yellow]No notes found.[/]")
            return

        console.print("[bold cyan]Your notes:[/]")
        for i, note in enumerate(notes, 1):
            text_preview = note.text[:50]
            if len(note.text) > 50:
                text_preview += "..."
            console.print(f"[bold green]{i}.[/] {text_preview}")

        note_num = prompt_func("Enter note number to edit: ", required=True)
        if not note_num:
            console.print("[bold red]Note number is required.[/]")
            return

        try:
            num = int(note_num)
            if num < 1 or num > len(notes):
                error_msg = (
                    f"[bold red]Invalid note number. Please enter 1-{len(notes)}.[/]"
                )
                console.print(error_msg)
                return

            note_to_edit = notes[num - 1]
            console.print("[bold cyan]Current note:[/]")
            console.print(f"[bold cyan]Text:[/] {note_to_edit.text}")
            tags_display = ", ".join(note_to_edit.tags) if note_to_edit.tags else "None"
            console.print(f"[bold cyan]Tags:[/] {tags_display}")

            new_text = prompt_func("New text (press Enter to keep current): ")
            new_tags_prompt = (
                "New tags (comma-separated, press Enter to keep current): "
            )
            new_tags_input = prompt_sequence_func(new_tags_prompt)

            fields = {}
            if new_text:
                fields["text"] = new_text
            if new_tags_input is not None:
                fields["tags"] = new_tags_input

            if not fields:
                console.print("[bold yellow]No changes made.[/]")
                return

            updated_note = self.edit(note_to_edit.id, **fields)
            console.print("[bold green]✅ Note updated![/]")
            console.print(f"[bold cyan]Text:[/] {updated_note.text}")
            if updated_note.tags:
                console.print(f"[bold cyan]Tags:[/] {', '.join(updated_note.tags)}")

        except ValueError:
            console.print("[bold red]Please enter a valid number.[/]")
        except (OSError, KeyError) as e:
            console.print(f"[bold red]Error editing note: {e}[/]")

    def handle_delete(self, console, prompt_func):
        """Handle deleting a note via CLI."""
        notes = self.list_by_tag()
        if not notes:
            console.print("[bold yellow]No notes found.[/]")
            return

        console.print("[bold cyan]Your notes:[/]")
        for i, note in enumerate(notes, 1):
            text_preview = note.text[:50]
            if len(note.text) > 50:
                text_preview += "..."
            console.print(f"[bold green]{i}.[/] {text_preview}")

        note_num = prompt_func("Enter note number to delete: ", required=True)
        if not note_num:
            console.print("[bold red]Note number is required.[/]")
            return

        try:
            num = int(note_num)
            if num < 1 or num > len(notes):
                error_msg = (
                    f"[bold red]Invalid note number. Please enter 1-{len(notes)}.[/]"
                )
                console.print(error_msg)
                return

            note_to_delete = notes[num - 1]
            console.print("[bold cyan]Note to delete:[/]")
            console.print(f"[bold cyan]Text:[/] {note_to_delete.text}")

            confirm = prompt_func("Are you sure? (yes/no): ", required=True)
            if confirm and confirm.lower() in ["yes", "y"]:
                if self.delete(note_to_delete.id):
                    console.print("[bold green]✅ Note deleted![/]")
                else:
                    console.print("[bold red]Failed to delete note.[/]")
            else:
                console.print("[bold yellow]Deletion cancelled.[/]")

        except ValueError:
            console.print("[bold red]Please enter a valid number.[/]")
        except (OSError, KeyError) as e:
            console.print(f"[bold red]Error deleting note: {e}[/]") 

    # Mariia Ruda - Search notes 📝

    # notes.py

    def handle_search(self, console, prompt_func):
        # handle search function
        while True:  # Використовуємо цикл, а не рекурсію
            console.print(
                f"""[bold white on bright_magenta]You are in Search: Notes 🔎 listed below are search parameters 👇👇👇 [/]
                                                                                                                                
                    [bright_green on green]content[/]   [magenta on bright_white]created_at[/]   [bright_yellow on bright_yellow]updated_at[/]     [bold]exit[/]
                    """
            )

            user = prompt_func("Please enter a name of parameter (or 'exit') 👉")
            
            if not user or user.lower() == 'exit':
                break # Вихід з циклу

            search_key = None
            result = []

            match user:
                case "content":
                    console.print(f"[bright_green on bright_green].              Search in content 🔎            [/]")                                                                                                     
                    search_key = prompt_func("Please enter a keyword  🔑: ")
                    if search_key:
                        result = self.__search(user, search_key)
                
                case "created_at" | "updated_at":
                    console.print(
                        f"""[magenta on bright_white] You are in Search by date in Notes 🔎 this is what you can type 👇👇👇 [/]
                                                                                                                                    
                                [magenta on bright_white]today[/]   [magenta on bright_white]yesterday[/]   [magenta on bright_white]YYYY-MM-DD[/]     
                                """
                    )
                    # ВИПРАВЛЕНО: передаємо 'console'
                    date_keyword = prompt_func("Please enter a date 📅 : ")
                    search_key = self.__keyword_to_date(date_keyword, console)
                    
                    if search_key: # __keyword_to_date поверне None при помилці
                        result = self.__search(user, search_key)

                case _:
                    console.print(
                        f"[bright_black on bright_black]Nothing seems to match provided key...{user}[/]"
                    )
                    continue # Повертаємось на початок циклу

            # __handle_choice тепер повертає True/False, щоб контролювати цикл
            if not self.__handle_choice(result, console, prompt_func):
                break # Якщо __handle_choice повернув False (Вийти з пошуку), виходимо

    def __handle_choice(self, result, console, prompt_func) -> bool:
        # Повертає True, щоб продовжити пошук, або False, щоб вийти
        if not result:
            console.print(
                "[bright_black on bright_black]I've found...nothing. unfortunatelly 🥹[/]"
            )
            console.print("""[bright_blue on bright_blue]You can:[/]
                [bold white on bright_magenta]1[/] - Return to Search 🏠
                [bright_red on bright_red]2[/] - Quit Search 💃🏾""")
            choice = prompt_func(f"Enter a key: ")
            
            match choice:
                case "1":
                    return True  # Продовжити цикл
                case "2":
                    return False # Зупинити цикл
            return True # За замовчуванням
        
        else:
            console.print("[magenta on bright_white] 🥳 I've found: [/]")
            for note in range(len(result)):
                console.print(f"{note+1}. {result[note].text}")
            console.print("[magenta on bright_white]                                         [/]")
            
            try:
                note_num_str = prompt_func(f"Select a note by number (or '0' to go back): ")
                if not note_num_str:
                     return True # Повернутися до пошуку
                     
                note_id = int(note_num_str) - 1
                
                if note_id == -1: # Користувач ввів '0'
                    return True # Повернутися до пошуку
                    
                if not (0 <= note_id < len(result)):
                    console.print("[bold red]Invalid number.[/]")
                    return True # Повернутися до пошуку

            except ValueError:
                console.print("[bold red]Invalid input. Please enter a number.[/]")
                return True # Повернутися до пошуку

            console.print(f"""[bright_blue on bright_blue]You can:[/]
                [bold white on bright_magenta]1[/] - Edit ✍️
                [bright_red on bright_red]2[/] - Delete 🗑️ 
                [bright_blue]Any other key[/] - Back to search 🏠""")

            action = prompt_func(f"Enter key: ") 
            note_obj = result[note_id]
            
            if isinstance(note_obj, dict):
                note_obj = Note(**note_obj)

            match action:
                case "1":
                    # Це складно реалізувати тут. 
                    # Простіше сказати користувачу вийти і використати edit-note.
                    console.print("[bold yellow]To edit a note, please exit search "
                                  "and use the command 'edit-note'.[/]")
                    # Або ви можете реалізувати логіку редагування прямо тут,
                    # викликавши self.edit(note_obj.id, ...)
                case "2":
                    if self.delete(note_obj.id):
                         console.print("[bold green]✅ Note deleted![/]")
                    else:
                         console.print("[bold red]Failed to delete note.[/]")
            
            return True # Завжди повертаємось до пошуку після дії

    # to work with keywords for dates? like..fast dial

    def __keyword_to_date(self, keyword, console) -> datetime.date:
        keyword = keyword.lower().strip()  # на всяк випадок робимо lowercase
        today = datetime.today().date()
        
        if keyword == "today":
            return today
        elif keyword == "yesterday":
            return today - timedelta(days=1)
        else:
            try:
                return datetime.strptime(keyword, "%Y-%m-%d").date()
            except ValueError:
                console.print(
                    "[red on red]Can't recognize a date 🔍👀 Try YYYY-MM-DD[/]"
                )
                return None  
             
        
    
    def __filter(self, user, search_key):
        notes = self._load_notes()
        
        if user == "content":
            # Переконуємося, що search_key - це рядок
            query_str = str(search_key).lower()
            return [note for note in notes if re.search(query_str, note.text.lower())]

        elif user == "created_at":
            # search_key - це вже об'єкт datetime.date
            if not isinstance(search_key, date):
                return [] # Або кидати помилку, якщо дата недійсна
            return [
                note
                for note in notes
                if datetime.fromisoformat(note.created_at.replace("Z", "+00:00")).date() == search_key
            ]
            
        elif user == "updated_at":
            if not isinstance(search_key, date):
                return []
            return [
                note
                for note in notes
                if datetime.fromisoformat(note.updated_at.replace("Z", "+00:00")).date() == search_key
            ]
            
        return []

    # SEARCH_loop

    def __search(self, parameter: str, query: str):
        # Цикл 'while True:' тут непотрібний
        search_results = self.__filter(parameter, query)
        return search_results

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
        # ВИПРАВЛЕНО: Перетворюємо об'єкти Note на dicts
        notes_data = [asdict(note) for note in notes]
        self.storage.save(StoragePayload(notes=notes_data))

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

    def handle_search(self, console, prompt_func):
        # handle search function
        # when user passes search command. we show search.home

        console.print(
            f"""[bold white on bright_magenta]You are in Search: Notes 🔎 listed below are search parameters 👇👇👇 [/]
                                                                                                                            
                [bright_green on green]content[/]   [magenta on bright_white]created_at[/]   [bright_yellow on bright_yellow]updated_at[/]     
                """
        )

        user=prompt_func("Please enter a name of parameter 👉")
        
        match user:
            case "content":
                console.print(f"[bright_green on bright_green].              Search in content 🔎            [/]")                                                                                                     
                search_key = prompt_func("Please enter a keyword  🔑: ")
                return self.__handle_choice(self.__search(user, search_key), console, prompt_func)

            case "created_at" | "updated_at":
                console.print(
                    f"""[magenta on bright_white] You are in Search by date in Notes 🔎 this is what you can type 👇👇👇 [/]
                                                                                                                                
                            [magenta on bright_white]today[/]   [magenta on bright_white]yesterday[/]   [magenta on bright_white]YYYY-MM-DD[/]     
                            """
                )

                search_key = (
                    self.keyword_to_date(prompt_func("Please enter a date 📅 : "))
                )
                return self.__handle_choice(self.__search(user, search_key), console, prompt_func)

            case " ":
                console.print(
                    f"[bright_black on bright_black]Nothing seems to match provided key...{user}[/]"
                )
                self.__handle_choice((self.__search(user, search_key), console, prompt_func))

    def __handle_choice(self,  result, console, prompt_func):
        if not result:
            console.print(
                "[bright_black on bright_black]I've found...nothing. unfortunatelly 🥹[/]"
            )
            console.print("""[bright_blue on bright_blue]You can:[/]
                [bold white on bright_magenta]1[/] - Return to Seacrh 🏠
                [bright_red on bright_red]2[/] - Quit Search 💃🏾""")
            choice = prompt_func(f"Enter a key: ")
            match choice:
                case "1":
                    return self.handle_search()
                case "2":
                    return
        
                                
        else:
            console.print("[magenta on bright_white] 🥳 I've found: [/]")
            for note in range(len(result)):
                console.print(f"{note+1}. {result[note].text}")
            console.print("[magenta on bright_white]                                         [/]")
            ####вибрати нотатку
            
            note_id = int(prompt_func(f"Select a note by number: "))-1
            console.print(f"""[bright_blue on bright_blue]You can:[/]
                [bold white on bright_magenta]1[/] - Edit ✍️
                [bright_red on bright_red]2[/] - Delete 🗑️ """)

            action = prompt_func(f"Enter key: ") 
            note_obj = result[note_id]
            
            # Переконуємося, що note_obj - це об'єкт, а не dict (про всяк випадок)
            if isinstance(note_obj, dict):
                note_obj = Note(**note_obj)

            match action:
                case "1":
                    # ВИПРАВЛЕНО: Викликаємо handle_edit, 
                    # який проведе користувача через процес редагування
                    # (або викликаємо self.edit(note_obj.id, ...), 
                    # але handle_edit краще)
                    
                    # Потрібно передати console та prompt_func, 
                    # але ми їх не маємо в __handle_choice.
                    # Давайте змінимо логіку:
                    
                    console.print("[bold yellow]To edit a note, please exit search"
                                  "and use the command "
                                  "'edit-note'.[/]")
                    return # Повертаємось у головне меню
                case "2":
                    # ВИПРАВЛЕНО: Передаємо ID, а не об'єкт
                    if self.delete(note_obj.id):
                         console.print("[bold green]✅ Note deleted![/]")
                    else:
                         console.print("[bold red]Failed to delete note.[/]")
                    return # Повертаємось у головне меню
    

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
        payload=self.storage.load()
        notes = [ Note(**d) for d in payload.get('notes')]
        
        if user == "content":
            return [note for note in notes if re.search(search_key, note.text.lower())]

        elif user == "created_at":
            return [note for note in notes if re.search(self.__keyword_to_date(search_key),note.created_at)]
            
        elif user == "updated_at":
            return [note for note in notes if re.search(self.__keyword_to_date(search_key),note.updated_at)]
            
        return []

    # SEARCH_loop

    def __search(self, parameter: str, query: str):
        while True:
            search_results = self.__filter(parameter, query)
            return search_results

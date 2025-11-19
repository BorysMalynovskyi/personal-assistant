from typing import  List, Optional, cast
from datetime import datetime, timedelta
from uuid import uuid4
from rich.console import Console
import re
from ..storage import JSONStorage, StoragePayload
from ..utils import now
from ..models import Note
from rich.table import Table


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
        notes = self.storage.load().notes
        if not isinstance(notes, list[Note]):
            raise ValueError("Storage payload is corrupted.")
        return  notes

    def _save_notes(self, notes: List[Note]) -> None:
        notes_dict = [note.__dict__ for note in notes]
        self.storage.save(StoragePayload(notes=notes_dict))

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
        # Work by Volodymyr Yusyp beneath (Filter by tags)
        payload: StoragePayload = self.storage.load()
        notes = cast(List[Note], payload.notes)
        res = list()

        if tags:
            if isinstance(tags, list):
                for tag in tags:
                    for note in notes:
                        if tag in note.tags:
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




    # Mariia Ruda - Search notes 📝 and handlers for post-results
    
    # Search  offers:
    # Home screen with allowed parameters to search by: 
    # - content of note, created_at date, updated_at date 
    # - each parameter enters separate search logic and returns list of objects or not 
    # - on returned value from search, logic of post-search actions starts
    # - if list(Notes) returned - result table is shown
    # - - - user can select element from the list
    # - - - and chose the action to perform upon it : delete or edit 
    # - - - each of flows is handled by separate hendlers
    # - - - on each end of logic - user can return to the start page
    # - if none returned - user is offered to :
    # - - continue with search (homepage) or quit search and return to external CLI

    # SEARCH_loop =) passes 2 parameters from handle_search() down to filter, and back up to _handle_choice
                          
   #Handler: post_search_action_edit
    def __handle_edit_for_note(self, note_obj:Note, console, prompt_func, prompt_sequence_func):
            has_changes=False
            console.print(f"[blue on blue]      Edit note:     [/]")
            console.print(f"[blue on blue] Text: [/]{note_obj.text}")
            
            tags_to_show=", ".join(note_obj.tags) if note_obj.tags else "None"
            console.print(f"[blue on blue] 🔖 Tags: [/]{tags_to_show}")
            
            new_text = prompt_func("New text (press Enter to keep current)☔️: ")
            
            if prompt_sequence_func is None:
                new_tags=prompt_func("🔖 New tags (comma-separated, press Enter to keep current): ")
            else:
                new_tags = prompt_sequence_func("🔖 New tags (comma-separated, press Enter to keep current): ")
            
            if new_text:
                note_obj.text=new_text
                has_changes = True
            if new_tags:
                note_obj.tags=[tag.strip() for tag in new_tags.split(",") if tag.strip()]
                has_changes= True  
            
            if has_changes:
            
                notes= self.storage.load().notes
                idx=self._find_index(notes, note_obj.id)
                if idx is not None:
                    note_obj.updated_at = now() 
                    notes[idx]=note_obj                       
                    self._save_notes(notes)
                
                console.print("[bright_blue on bright_blue] Updated ✅ [/]")  
                
            self.__handle_choice(1, console, prompt_func)
            
                
 #Handler: post_search_action_delete       
    def __handle_delete_for_note(self, note_obj:Note, console, prompt_func):
        
        def delete_post_search(note_id: str):
            notes= self.storage.load().notes
            idx=self._find_index(notes, note_obj.id)
            if idx is not None:
                notes.pop(idx)
                self._save_notes(notes)
                return 1
                    
            
        console.print(f"""[white on red]      Preview before deletion     [/]
                        
        {note_obj.text}
        {note_obj.tags}
                            
        [white on red]      Delete it?    [/] 1 - yes👍, 2 - no👎
                            """)
        confirm=prompt_func("Your answer ? ").strip()
        if confirm not in ['1', '2']:
            console.print("[bright_yellow on bright_yellow] Bad key, try again [/]")
            confirm=prompt_func("Your answer ? ").strip() #self.__handle_delete_for_note()
        if confirm =='1':
            console.print('[bright_green on bright_green] Done 🥳 [/' if delete_post_search(note_obj.id) else '[red on red] Not found ❌ [/]')   
            return self.__handle_choice(1, console, prompt_func) 
                    
        if confirm == '2':
            return self.handle_search(console, prompt_func)   
   
     
        
    def handle_search(self, console, prompt_func):
        #homescreen with search types
        console.print(
            f"""[bold white on bright_magenta]You are in Search: Notes 🔎 listed below are search parameters 👇👇👇 [/]
                                                                                                                            
                [bright_green on green]content[/]   [magenta on bright_white]created_at[/]   [bright_yellow on bright_yellow]updated_at[/]     
                """
        )
    
        user=prompt_func("Please enter a name of parameter 👉") #stores search type
        
        if user not in ["content", "created_at", "updated_at"]:
            console.print(f"[red on red]Nothing seems to match provided key...{user}[/]")
            self.handle_search(console, prompt_func)
            
        if user == "content":
            
            console.print(f"[bright_green on bright_green].              Search in content 🔎            [/]") 
                                                                                                                
            search_key = prompt_func("Please enter a keyword  🔑: ") #stores search_keyword within a search type 
            return self.__handle_choice(self.__search(user, search_key), console, prompt_func) 
            #user/search_key passed to Search loop. results returned by __search are handled by __handle_choice
            
            
        else :
            
            console.print(
                f"""[magenta on bright_white] You are in Search by date in Notes 🔎 this is what you can type 👇👇👇 [/]
                                                                                                                                    
                        [magenta on bright_white]today[/]   [magenta on bright_white]yesterday[/]   [magenta on bright_white]YYYY-MM-DD[/]     
                         """
                ) # if search by date - user switches to the search-by-date screen with allowed parameters displayed

            search_key = self.__keyword_to_date(prompt_func("Please enter a date 📅 : ")) #user enters search_keyword
            return self.__handle_choice(self.__search(user, search_key), console, prompt_func)
             #user/search_key passed to Search loop. results returned by __search are handled by __handle_choice
    
             
    def __filter(self, user, search_key):
        payload=self.storage.load()
        notes=payload.notes
                
        if user == "content":
            return [note for note in notes if re.search(search_key, note.text.lower())]

        elif user == "created_at":
            return [note for note in notes if datetime.strptime(note.created_at, "%Y-%m-%dT%H:%M:%S").date()==search_key ]
                
        elif user == "updated_at":
            return [note for note in notes if datetime.strptime(note.updated_at, "%Y-%m-%dT%H:%M:%S").date()==search_key]
                    
        return 
             
    def __handle_choice(self,  result, console, prompt_func): #handler for post-search, receives result of _search() as parameter
            if not result:
                console.print(
                    "[bright_black on bright_black]I've found...nothing. unfortunatelly 🥹[/]" #user choses what to do next
                )
                console.print("""[bright_blue on bright_blue]You can:[/] 
                    [bold white on bright_magenta]1[/] - Return to Seacrh 🏠
                    [bright_yellow on bright_yellow]2[/] - Quit Search 💃🏾""")
                
                choice = prompt_func(f"Enter a key: ") #enters choice
                    
                match choice:
                    case "1":
                        self.handle_search(console, prompt_func) #start over from homescreen
                    case "Q" | "q":
                        console.print(f'[bright_yellow on bright_yellow]       Bye Bye     😘 [/]')
                        return # quits search completely
            if result == '1':
                console.print("""[bright_blue on bright_blue]You can:[/] 
                [bold white on bright_magenta]1[/] - Return to Seacrh 🏠
                [bright_red on bright_red]Q[/] - Quit Search 💃🏾""")
                
                choice = prompt_func(f"Enter a key: ") #enters choice
                    
                match choice:
                    case "1":
                        self.handle_search(console, prompt_func) #start over from homescreen
                    case "2":
                        return # quits search completely
                    case "3":
                        console.print(f'[bright_yellow on bright_yellow]       Bye Bye     😘 [/]')
            else:
                table = Table(title="[magenta on bright_white] 🥳 I've found: [/]")
                table.add_column("№", justify="right", style="cyan", no_wrap=True)
                table.add_column("Text", style="white", max_width=40)  # обрізає довгі тексти красиво
                table.add_column("Created At", style="magenta")
                table.add_column("Updated At", style="bright_yellow")
            
                for note in range(len(result)):
                    table.add_row(
                                    str(note+1),
                                    result[note].text,
                                    str(result[note].created_at)[:10], 
                                    str(result[note].updated_at)[:10]
                                )
                console.print(table) # table with results is printed
                console.print("[magenta on bright_white]                                         [/]")
                console.print("[bright_yellow on bright_yellow]Q[/] - Quit Search 💃🏾")
                
                note_id = int(prompt_func(f"Select a note by number: "))-1 
                if note_id=='Q':
                    console.print(f'[bright_yellow on bright_yellow]       Bye Bye     😘 [/]')
                    return#note_id stores a number to note in a table (1st column)
                if note_id<0 or note_id>len(result):
                    console.print(f"[bright_red on bright_red] Invalid number. Enter 1-{len(result)}[/]")
                    self.handle_search(console, prompt_func)
                
                
                else:
                    console.print(f"""[bright_blue on bright_blue]You can:[/]
                        [bold white on bright_magenta]1[/] - Edit ✍️
                        [bright_red on bright_red]2[/] - Delete 🗑️ 
                        [bright_yellow on bright_yellow]Q[/] - Quit Search 💃🏾""")
                
                    action = prompt_func(f"Enter key: ")  # stores a key to post-search action upon selected result if
                    note_obj = result[note_id] if isinstance(result[note_id], Note) else Note(**result[note_id]) # list[Note]
                    
                    match action:
                        
                        case "1":
                            return self.__handle_edit_for_note(note_obj, console, prompt_func, None) #edit selected option
                        case "2":
                            return  self.__handle_delete_for_note(note_obj, console, prompt_func) #delete selected option      
                        case "Q":
                            console.print(f'[bright_yellow on bright_yellow]       Bye Bye     😘 [/]')

 #this function normalizes search_key IF search:by_date, used only in date-logic-branches
    def __keyword_to_date(self, keyword):
        keyword = keyword.lower().strip()  
        today = datetime.today().date()
        
        if keyword == "today":
            return today
        elif keyword == "yesterday":
            return today - timedelta(days=1)
        else:
            return datetime.strptime(keyword, "%Y-%m-%d").date()
           
   
    def __search(self, parameter: str, query: str):    
        while True:
            search_results = self.__filter(parameter, query)
            return search_results 
        
   
    
   


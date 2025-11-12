from typing import List, Optional
from models import Note
from utils.utils import generate_id


class NoteService:
    def __init__(self, storage):
        """TODO: keep reference to storage and prepare any indices."""
        self.storage = storage
        # raise NotImplementedError("TODO: implement NoteService.__init__")

    def add(self, text: str, tags: Optional[List[str]] = None) -> Note:
        """TODO: create and persist a note with optional tags."""
        note = Note(generate_id, text)

        # Work by Volodymyr Yusyp beneath (Add tags)
        # перевірка на тег
        if tags:
            if isinstance(tags, list):
            # перевірка чи тег вже існує
                for tag in tags:
                    if tag not in note.tags:
                        note.tags.append(tag)
            else: # якщо теги виявились не списком, це помилка)
                raise TypeError(f"{tags} must be List type!")

        return note
        # raise NotImplementedError("TODO: implement NoteService.add")

    def list_by_tag(self, tags: Optional[List[str]] = None, sort: str = "created") -> List[Note]:
        """TODO: list notes filtered by tags and sorted by 'created' or 'text'."""
        # Work by Volodymyr Yusyp beneath (Filter by tags)
        # Завантажуємо наші дані
        payload: dict = self.storage.load()
        notes: list[Note] = payload.get('notes')
        res = list() # тут будуть Note фільтровані за тегом

        # перевіряємо чи заданий тег
        if tags: # якщо не None
            if isinstance(tags, list):
                # проходим по тегах
                for tag in tags: 
                # для звірки з нотаткою
                    for note in notes:
                        if tag in note.tags:
                            res.append(note)
            else: # якщо теги виявились не списком, це помилка)
                raise TypeError(f"{tags} must be List type!")
        
        # проводимо сортування нотаток відібраних за тегами (або не відібраних :))
        if sort == 'created':
            res = sorted(res, key=lambda x: x.created_at)
        elif sort == 'text':
            res = sorted(res, key=lambda x: x.text)

        return res

        # raise NotImplementedError("TODO: implement NoteService.list")

    def find(self, query: str) -> List[Note]:
        """TODO: case-insensitive substring search across text and tags."""
        raise NotImplementedError("TODO: implement NoteService.find")

    def edit(self, ident: str, **fields) -> Note:
        """TODO: update note text/tags; return updated Note."""
        raise NotImplementedError("TODO: implement NoteService.edit")

    def delete(self, ident: str) -> None:
        """TODO: delete a note by id."""
        raise NotImplementedError("TODO: implement NoteService.delete")

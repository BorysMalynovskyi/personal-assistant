import pytest

from models import Note
from services import NoteService
from storage import StoragePayload


class FakeStorage:
    def __init__(self, notes=None):
        self.payload = StoragePayload(notes=list(notes or []))
        self.saved_payloads = []

    def load(self):
        return self.payload

    def save(self, payload):
        self.saved_payloads.append(payload)
        self.payload.notes = payload.notes


def make_note(**overrides):
    base = {
        "id": "note-1",
        "text": "original",
        "tags": ["old"],
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00",
    }
    base.update(overrides)
    return Note(**base)


def test_find_index_returns_matching_position():
    service = NoteService(FakeStorage([]))
    notes = [make_note(id="one"), make_note(id="two")]

    assert service._find_index(notes, " two ") == 1
    assert service._find_index(notes, "missing") is None


def test_add_creates_note_and_preserves_unique_tags(monkeypatch):
    storage = FakeStorage([])
    service = NoteService(storage)
    monkeypatch.setattr("services.notes.now", lambda: "2025-03-01T10:00:00")

    note = service.add("  Hello world  ", tags=["work", "work", " personal "])

    assert note.text == "Hello world"
    # Implementation keeps tags as provided but enforces uniqueness.
    assert note.tags == ["work", " personal "]
    assert storage.saved_payloads, "notes should be persisted"
    assert storage.saved_payloads[-1].notes[-1] == note


def test_add_validates_inputs():
    service = NoteService(FakeStorage([]))

    with pytest.raises(ValueError):
        service.add("  ")  # empty text

    with pytest.raises(TypeError):
        service.add("valid", tags="not-a-list")  # type: ignore[arg-type]


def test_edit_updates_text_and_tags(monkeypatch):
    existing = make_note(id="note-123", text="Before", tags=["old"])
    storage = FakeStorage([existing])
    service = NoteService(storage)
    monkeypatch.setattr("services.notes.now", lambda: "2025-03-02T12:34:00")

    updated = service.edit(
        "note-123",
        text="After ",
        tags=[" new ", "", "another"],
    )

    assert updated.text == "After"
    assert updated.tags == ["new", "another"]
    assert updated.updated_at == "2025-03-02T12:34:00"
    assert storage.saved_payloads[-1].notes[0] == updated


def test_edit_raises_for_missing_or_no_changes():
    existing = make_note(id="note-321", text="Content", tags=["tag"])
    service = NoteService(FakeStorage([existing]))

    with pytest.raises(ValueError, match="not found"):
        service.edit("missing", text="anything")

    with pytest.raises(ValueError, match="No changes"):
        service.edit("note-321", text="Content", tags=["tag"])


def test_delete_removes_note_and_returns_status():
    existing = make_note(id="x")
    storage = FakeStorage([existing])
    service = NoteService(storage)

    assert service.delete("x") is True
    assert storage.payload.notes == []
    assert storage.saved_payloads, "delete should save changes"

    assert service.delete("missing") is False

import json
from pathlib import Path

import pytest

from storage import JSONStorage, StoragePayload

#.\.venv\Scripts\python.exe -m pytest tests/storage/test_storage.py

@pytest.fixture
def storage_file(tmp_path: Path) -> Path:
    """Create a temporary JSON storage file with sample data."""
    path = tmp_path / "storage.json"
    path.write_text(
        json.dumps(
            {
                "contacts": [
                    {"id": "1", "name": "Initial User"},
                ],
                "notes": [
                    {"id": "n1", "text": "Base note"},
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def storage(storage_file: Path) -> JSONStorage:
    return JSONStorage(storage_file)


def test_init_requires_existing_file(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        JSONStorage(missing)


def test_load_returns_parsed_payload(storage: JSONStorage) -> None:
    payload = storage.load()
    # The current implementation returns the raw dictionary produced by json.load.
    assert isinstance(payload, dict)
    assert payload["contacts"][0]["name"] == "Initial User"
    assert payload["notes"][0]["text"] == "Base note"


def test_load_raises_if_file_disappears(storage: JSONStorage, storage_file: Path) -> None:
    storage_file.unlink()
    with pytest.raises(FileNotFoundError):
        storage.load()


def test_merge_updates_only_specified_collections(storage: JSONStorage) -> None:
    existing = StoragePayload(
        contacts=[{"id": "existing"}],
        notes=[{"id": "keep"}],
    )
    update = StoragePayload(
        contacts=[{"id": "replacement"}],
        notes=None,
    )

    merged = storage._merge(update, existing)

    assert merged.contacts == [{"id": "replacement"}]
    assert merged.notes == [{"id": "keep"}]


def test_merge_validates_collection_types(storage: JSONStorage) -> None:
    existing = StoragePayload(contacts=[], notes=[])
    update = StoragePayload(contacts="invalid")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="`contacts` entry must be a list."):
        storage._merge(update, existing)

    update = StoragePayload(notes="invalid")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="`notes` entry must be a list."):
        storage._merge(update, existing)


def test_write_json_creates_backup_copy(storage: JSONStorage) -> None:
    payload = {
        "contacts": [{"id": "c1"}],
        "notes": [{"id": "n1"}],
    }

    storage._write_json(storage.path, payload)

    written = json.loads(storage.path.read_text(encoding="utf-8"))
    backup = json.loads(storage.backup_path.read_text(encoding="utf-8"))

    assert written == payload
    assert backup == payload

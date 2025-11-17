import json
from pathlib import Path
from typing import Optional, Tuple

import pytest

from src.storage import JSONStorage, StoragePayload


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload))


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def _make_initial_payload() -> dict:
    return {
        "contacts": [
            {
                "id": "1",
                "name": "Alice",
                "phones": ["123-456-7890"],
                "emails": ["alice@example.com"],
            }
        ],
        "notes": [
            {
                "id": "n1",
                "text": "remember the milk",
                "tags": ["todo"],
            }
        ],
    }


def _seed_storage(tmp_path: Path, payload: Optional[dict] = None) -> Tuple[Path, JSONStorage]:
    payload_to_use = payload if payload is not None else _make_initial_payload()
    storage_path = tmp_path / "storage.json"
    _write_json(storage_path, payload_to_use)
    return storage_path, JSONStorage(storage_path)


def test_init_requires_existing_file(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        JSONStorage(missing)


def test_load_returns_data_from_disk(tmp_path: Path) -> None:
    payload = _make_initial_payload()
    _, storage = _seed_storage(tmp_path, payload)

    assert storage.load() == payload


def test_load_raises_when_file_missing(tmp_path: Path) -> None:
    storage_path, storage = _seed_storage(tmp_path, _make_initial_payload())
    storage_path.unlink()

    with pytest.raises(FileNotFoundError):
        storage.load()


def test_save_preserves_missing_collections_and_creates_backup(tmp_path: Path) -> None:
    initial_payload = _make_initial_payload()
    storage_path, storage = _seed_storage(tmp_path, initial_payload)
    new_note = {"id": "n2", "text": "buy flowers", "tags": ["reminder"]}

    storage.save(StoragePayload(notes=[new_note])) # type: ignore

    saved_payload = _read_json(storage_path)
    assert saved_payload["contacts"] == initial_payload["contacts"]
    assert saved_payload["notes"] == [new_note]

    backup_path = storage_path.with_suffix(storage_path.suffix + ".bak")
    assert backup_path.exists()
    assert _read_json(backup_path) == saved_payload


def test_save_rejects_non_list_collections(tmp_path: Path) -> None:
    initial_payload = _make_initial_payload()
    storage_path, storage = _seed_storage(tmp_path, initial_payload)

    with pytest.raises(ValueError):
        storage.save(StoragePayload(contacts="not-a-list"))  # type: ignore[arg-type]

    assert _read_json(storage_path) == initial_payload

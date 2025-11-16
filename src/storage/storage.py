import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional
from dataclasses import asdict
from ..models import Contact, Note


class StoragePayload:
    def __init__(
        self,
        contacts: Optional[List[Contact]] = None,
        notes: Optional[List[Note]] = None,
    ):
        self.contacts = contacts
        self.notes = notes


class JSONStorage:
    def __init__(self, path: Path):
        """
        Initialize storage at the given path.

        Raises
        ------
        FileNotFoundError
            If the resolved path does not exist.
        """
        base = Path(path)
        self.path = base.expanduser()
        if not self.path.exists():
            raise FileNotFoundError(f"Storage file not found: {self.path}")
        self.backup_path = self.path.with_suffix(self.path.suffix + ".bak")

    def load(self) -> StoragePayload:
        """
        Load JSON data from the main storage file.

        Raises
        ------
        FileNotFoundError
            If the storage file disappeared after initialization.
        ValueError
            If the JSON payload cannot be parsed or does not satisfy
            the schema.
        """
        if not self.path.exists():
            raise FileNotFoundError(f"Storage file not found: {self.path}")

        payload = self._read_json(self.path)
        if payload is None:
            raise ValueError(f"Corrupted storage data at {self.path}")
        return payload

    def save(self, data: StoragePayload) -> None:
        """
        Write data atomically and update the backup copy.

        Missing collections in the provided payload keep their existing values
        to prevent accidental data loss.
        """
        existing = self.load()
        payload = self._merge(data, existing)
        self._write_json(self.path, payload)

    def _merge(
        self, dataToUpdate: StoragePayload, existing: StoragePayload
    ) -> StoragePayload:
        payload = StoragePayload(
            contacts=list(existing.contacts) if existing.contacts is not None else [],
            notes=list(existing.notes) if existing.notes is not None else [],
        )

        if dataToUpdate.contacts is not None:
            if not isinstance(dataToUpdate.contacts, list):
                raise ValueError("`contacts` entry must be a list.")
            payload.contacts = list(dataToUpdate.contacts)

        if dataToUpdate.notes is not None:
            if not isinstance(dataToUpdate.notes, list):
                raise ValueError("`notes` entry must be a list.")
            payload.notes = list(dataToUpdate.notes)

        return payload

    def _ensure_parent_dir(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

    def _read_json(self, path: Path) -> StoragePayload:
        with path.open("r", encoding="utf-8") as fp:
            raw_data = json.load(fp)

        contacts = None
        notes = None

        if "contacts" in raw_data and raw_data["contacts"]:
            contacts = [
                Contact(**contact_data) for contact_data in raw_data["contacts"]
            ]

        if "notes" in raw_data and raw_data["notes"]:
            notes = [Note(**note_data) for note_data in raw_data["notes"]]

        return StoragePayload(contacts=contacts, notes=notes)

    def _write_json(self, path: Path, payload: StoragePayload) -> None:
        self._ensure_parent_dir(path)

        data_to_write = {}

        if payload.contacts is not None:
            data_to_write["contacts"] = [
                asdict(contact) for contact in payload.contacts
            ]

        if payload.notes is not None:
            data_to_write["notes"] = [asdict(note) for note in payload.notes]

        serialized = json.dumps(data_to_write, indent=2, ensure_ascii=False)

        tmp_fd, tmp_name = tempfile.mkstemp(dir=str(path.parent))
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(serialized)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_name, path)
            shutil.copy2(path, self.backup_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
            raise

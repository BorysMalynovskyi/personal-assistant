import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, TypedDict, List


class StoragePayload(TypedDict):
    contacts: List[Dict[str, Any]]
    notes: List[Dict[str, Any]]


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
            If the JSON payload cannot be parsed or does not satisfy the schema.
        """
        if not self.path.exists():
            raise FileNotFoundError(f"Storage file not found: {self.path}")

        payload = self._read_json(self.path)
        if payload is None:
            raise ValueError(f"Corrupted storage data at {self.path}")
        return payload

    def save(self, data: Dict[str, Any]) -> None:
        """
        Write data atomically and update the backup copy.

        Missing collections in the provided payload keep their existing values
        to prevent accidental data loss.
        """
        existing = self.load()
        payload = self._normalize_payload(data, base=existing)
        self._write_json(self.path, payload)

    def _normalize_payload(
        self, data: Dict[str, Any], base: Optional[StoragePayload] = None
    ) -> StoragePayload:
        """Ensure mandatory keys exist and have the expected types."""
        if not isinstance(data, dict):
            raise ValueError("Storage payload must be a dict.")

        payload: StoragePayload = {
            "contacts": [],
            "notes": [],
        }

        if isinstance(base, dict):
            if "contacts" in base:
                payload["contacts"] = base["contacts"]
            if "notes" in base:
                payload["notes"] = base["notes"]

        if "contacts" in data:
            contacts = data["contacts"]
            if not isinstance(contacts, list):
                raise ValueError("`contacts` entry must be a list.")
            payload["contacts"] = contacts

        if "notes" in data:
            notes = data["notes"]
            if not isinstance(notes, list):
                raise ValueError("`notes` entry must be a list.")
            payload["notes"] = notes

        return payload

    def _ensure_parent_dir(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

    def _read_json(self, path: Path) -> Optional[StoragePayload]:
        try:
            with path.open("r", encoding="utf-8") as fp:
                payload = json.load(fp)
        except FileNotFoundError:
            return None
        except (json.JSONDecodeError, OSError, PermissionError):
            return None

        try:
            return self._normalize_payload(payload)
        except ValueError:
            return None

    def _write_json(self, path: Path, payload: StoragePayload) -> None:
        self._ensure_parent_dir(path)
        serialized = json.dumps(payload, indent=2, ensure_ascii=False)

        tmp_fd, tmp_name = tempfile.mkstemp(dir=str(path.parent))
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(serialized)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_name, path)
            shutil.copy2(path, self.backup_path)
        except Exception:
            # Ensure no temporary files are left behind on failure.
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
            raise

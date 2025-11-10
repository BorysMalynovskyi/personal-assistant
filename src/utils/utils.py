from pathlib import Path
from datetime import datetime, timezone

def data_path() -> Path:
    """TODO: resolve data.json path in user home or from env variable."""
    raise NotImplementedError("TODO: implement data_path")

def atomic_write(path: Path, text: str) -> None:
    """TODO: write to a temp file then atomically replace target."""
    raise NotImplementedError("TODO: implement atomic_write")

def generate_id(prefix: str) -> str:
    """TODO: generate a short unique id with the given prefix, e.g., 'c_' or 'n_'."""
    raise NotImplementedError("TODO: implement generate_id")

def now() -> str:
    return datetime.now(timezone.utc).isoformat()
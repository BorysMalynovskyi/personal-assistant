import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# TODO: move to README
# run tests with this commant -> py -m unittest -v tests.test_storage

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from storage import JSONStorage  # noqa: E402


class JSONStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp_path = Path(self._tmp.name)
        self.storage_path = self.tmp_path / "data.json"
        self.storage_path.write_text(
            json.dumps({"contacts": [], "notes": []}), encoding="utf-8"
        )
        self.storage = JSONStorage(self.storage_path)

    def test_save_creates_file_and_backup(self) -> None:
        payload = {"contacts": [{"id": "c_1"}], "notes": [{"id": "n_1"}]}
        self.storage.save(payload)

        self.assertTrue(self.storage_path.exists())
        self.assertTrue(self.storage.backup_path.exists())

        with self.storage_path.open("r", encoding="utf-8") as fp:
            saved = json.load(fp)
        self.assertEqual(saved, payload)

    def test_load_returns_saved_payload(self) -> None:
        payload = {"contacts": [{"id": "c_2"}], "notes": []}
        self.storage.save(payload)
        loaded = self.storage.load()
        self.assertEqual(loaded, payload)

    def test_load_raises_when_primary_corrupted(self) -> None:
        payload = {"contacts": [{"id": "c_3"}], "notes": [{"id": "n_3"}]}
        self.storage.save(payload)

        # Corrupt the primary file to force fallback logic.
        self.storage_path.write_text("{broken", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.storage.load()

    def test_init_raises_when_file_missing(self) -> None:
        missing_path = self.tmp_path / "fresh.json"
        with self.assertRaises(FileNotFoundError):
            JSONStorage(missing_path)

    def test_save_preserves_unprovided_collections(self) -> None:
        initial_payload = {"contacts": [], "notes": [{"id": "n_keep"}]}
        self.storage.save(initial_payload)

        payload = {"contacts": [{"id": "c_new"}]}
        self.storage.save(payload)

        with self.storage_path.open("r", encoding="utf-8") as fp:
            saved = json.load(fp)
        self.assertEqual(saved["contacts"], payload["contacts"])
        self.assertEqual(saved["notes"], initial_payload["notes"])

    def test_load_raises_from_invalid_structure(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage_path.write_text('{"contacts": "oops"}', encoding="utf-8")

        with self.assertRaises(ValueError):
            self.storage.load()


if __name__ == "__main__":
    unittest.main()

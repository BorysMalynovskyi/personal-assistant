import sys
from pathlib import Path
import unittest
from datetime import datetime, timedelta

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from services.notes import NoteService  # noqa: E402


class TestNotesSearch(unittest.TestCase):
    def setUp(self):
        # Sample notes that will be used in tests
        self.notes_data = [
            {
                "text": "hello world",
                "created_at": datetime(2025, 11, 14),
                "updated_at": datetime(2025, 11, 14),
            },
            {
                "text": "python testing",
                "created_at": datetime(2025, 11, 13),
                "updated_at": datetime(2025, 11, 14),
            },
        ]

        self.notes_obj = NoteService(storage={})
        self.notes_obj._load_notes = lambda: self.notes_data

    def test_filter_content_found(self):
        # testing content search
        results = self.notes_obj.filter("content", "hello world")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["text"], "hello world")

    def test_filter_content_not_found(self):
        results = self.notes_obj.filter("content", "nonexistent")
        self.assertEqual(results, [])

    def test_filter_created_at_found(self):
        results = self.notes_obj.filter("created_at", "2025-11-14")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["text"], "hello world")

    def test_keyword_to_date_today(self):
        today = datetime.today().date()
        self.assertEqual(self.notes_obj.keyword_to_date("today"), today)

    def test_keyword_to_date_yesterday(self):
        yesterday = datetime.today().date() - timedelta(days=1)
        self.assertEqual(self.notes_obj.keyword_to_date("yesterday"), yesterday)

    def test_keyword_to_date_format(self):
        date_str = "2025-11-14"
        date_obj = datetime(2025, 11, 14).date()
        self.assertEqual(self.notes_obj.keyword_to_date(date_str), date_obj)


if __name__ == "__main__":
    unittest.main()

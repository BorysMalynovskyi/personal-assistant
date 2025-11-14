import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Import models and services after setting up the path
from services.notes import NoteService  # noqa: E402


class MemoryStorage:
    """In-memory stand-in for JSONStorage used by NoteService."""

    def __init__(self, seed=None):
        self.payload = seed or {"contacts": [], "notes": []}

    def load(self):
        return deepcopy(self.payload)

    def save(self, data):
        # Merge with existing data to preserve both contacts and notes
        merged = deepcopy(self.payload)
        merged.update(data)
        self.payload = merged


class NoteServiceTests(unittest.TestCase):
    def setUp(self):
        self.storage = MemoryStorage()
        self.service = NoteService(self.storage)

    def test_add_normalizes_fields_and_sets_timestamps(self):
        with patch("services.notes.now", return_value="2024-01-01T00:00:00Z"):
            note = self.service.add(
                text="  My first note  ", tags=[" work ", " important ", ""]
            )
        self.assertEqual(note.text, "My first note")
        self.assertEqual(note.tags, ["work", "important"])
        self.assertTrue(note.id.startswith("n_"))
        self.assertEqual(len(self.storage.payload["notes"]), 1)

    def test_add_without_tags(self):
        note = self.service.add("Simple note")
        self.assertEqual(note.text, "Simple note")
        self.assertEqual(note.tags, [])

    def test_add_rejects_empty_text(self):
        with self.assertRaises(ValueError) as cm:
            self.service.add("")
        self.assertIn("Note text cannot be empty", str(cm.exception))

        with self.assertRaises(ValueError) as cm:
            self.service.add("   ")
        self.assertIn("Note text cannot be empty", str(cm.exception))

    def test_add_validates_tags_type(self):
        with self.assertRaises(ValueError) as cm:
            self.service.add("Test note", tags="invalid")
        self.assertIn("Tags must be a list of strings", str(cm.exception))

        with self.assertRaises(ValueError) as cm:
            self.service.add("Test note", tags=[123, "valid"])
        self.assertIn("Each tag must be a string", str(cm.exception))

    def test_list_empty(self):
        notes = self.service.list()
        self.assertEqual(notes, [])

    def test_list_returns_all_notes(self):
        with patch("services.notes.generate_id", side_effect=["n_1", "n_2"]):
            self.service.add("First note", ["tag1"])
            self.service.add("Second note", ["tag2"])

        notes = self.service.list()
        self.assertEqual(len(notes), 2)
        self.assertEqual(notes[0].text, "First note")
        self.assertEqual(notes[1].text, "Second note")

    def test_list_filters_by_tags(self):
        with patch("services.notes.generate_id", side_effect=["n_1", "n_2", "n_3"]):
            self.service.add("Work note", ["work", "important"])
            self.service.add("Personal note", ["personal"])
            self.service.add("Mixed note", ["work", "personal"])

        # Filter by single tag
        work_notes = self.service.list(tags=["work"])
        self.assertEqual(len(work_notes), 2)

        # Filter by multiple tags (OR logic)
        personal_notes = self.service.list(tags=["personal"])
        self.assertEqual(len(personal_notes), 2)

    def test_list_sorts_by_created_date(self):
        with patch(
            "services.notes.now",
            side_effect=["2024-01-01T00:00:00Z", "2024-01-02T00:00:00Z"],
        ):
            with patch("services.notes.generate_id", side_effect=["n_1", "n_2"]):
                self.service.add("First note")
                self.service.add("Second note")

        notes = self.service.list(sort="created")
        self.assertEqual(notes[0].text, "First note")
        self.assertEqual(notes[1].text, "Second note")

    def test_list_sorts_by_text(self):
        with patch("services.notes.generate_id", side_effect=["n_1", "n_2"]):
            self.service.add("Zebra note")
            self.service.add("Apple note")

        notes = self.service.list(sort="text")
        self.assertEqual(notes[0].text, "Apple note")
        self.assertEqual(notes[1].text, "Zebra note")

    def test_edit_updates_text(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Original text", ["tag1"])

        with patch("services.notes.now", return_value="2024-01-02T00:00:00Z"):
            updated_note = self.service.edit(note.id, text="Updated text")

        self.assertEqual(updated_note.text, "Updated text")
        self.assertEqual(updated_note.tags, ["tag1"])  # Tags unchanged
        self.assertEqual(updated_note.updated_at, "2024-01-02T00:00:00Z")

    def test_edit_updates_tags(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Test note", ["old_tag"])

        with patch("services.notes.now", return_value="2024-01-02T00:00:00Z"):
            updated_note = self.service.edit(note.id, tags=["new_tag", "another_tag"])

        self.assertEqual(updated_note.text, "Test note")  # Text unchanged
        self.assertEqual(updated_note.tags, ["new_tag", "another_tag"])
        self.assertEqual(updated_note.updated_at, "2024-01-02T00:00:00Z")

    def test_edit_clears_tags_with_empty_list(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Test note", ["tag1", "tag2"])

        updated_note = self.service.edit(note.id, tags=[])
        self.assertEqual(updated_note.tags, [])

    def test_edit_rejects_nonexistent_note(self):
        with self.assertRaises(ValueError) as cm:
            self.service.edit("nonexistent_id", text="New text")
        self.assertIn("Note 'nonexistent_id' not found", str(cm.exception))

    def test_edit_rejects_empty_text(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Original text")

        with self.assertRaises(ValueError) as cm:
            self.service.edit(note.id, text="")
        self.assertIn("Note text cannot be empty", str(cm.exception))

    def test_edit_rejects_no_changes(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Test note", ["tag1"])

        with self.assertRaises(ValueError) as cm:
            self.service.edit(note.id)
        self.assertIn("No changes detected", str(cm.exception))

    def test_edit_validates_tags_type(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Test note")

        with self.assertRaises(ValueError) as cm:
            self.service.edit(note.id, tags="invalid")
        self.assertIn("Tags must be a list of strings", str(cm.exception))

    def test_delete_existing_note(self):
        with patch("services.notes.generate_id", return_value="n_1"):
            note = self.service.add("Note to delete")

        result = self.service.delete(note.id)
        self.assertTrue(result)
        self.assertEqual(len(self.storage.payload["notes"]), 0)

    def test_delete_nonexistent_note(self):
        result = self.service.delete("nonexistent_id")
        self.assertFalse(result)

    def test_storage_corruption_handling(self):
        # Test that service handles corrupted storage gracefully
        self.storage.payload = {"contacts": [], "notes": "invalid"}

        # Most operations should fail gracefully
        with self.assertRaises(ValueError):
            self.service.list()

    def test_multiple_notes_workflow(self):
        """Test a complete workflow with multiple notes."""
        # Add several notes
        note1 = self.service.add("Meeting notes", ["work", "important"])
        note2 = self.service.add("Shopping list", ["personal"])
        self.service.add("Project ideas", ["work", "creative"])

        # List all notes
        all_notes = self.service.list()
        self.assertEqual(len(all_notes), 3)

        # Filter by work tag
        work_notes = self.service.list(tags=["work"])
        self.assertEqual(len(work_notes), 2)

        # Edit a note
        updated_note = self.service.edit(
            note2.id, text="Updated shopping list", tags=["personal", "urgent"]
        )
        self.assertEqual(updated_note.text, "Updated shopping list")
        self.assertEqual(updated_note.tags, ["personal", "urgent"])

        # Delete a note
        deleted = self.service.delete(note1.id)
        self.assertTrue(deleted)

        # Verify final state
        final_notes = self.service.list()
        self.assertEqual(len(final_notes), 2)

        note_texts = [note.text for note in final_notes]
        self.assertIn("Updated shopping list", note_texts)
        self.assertIn("Project ideas", note_texts)
        self.assertNotIn("Meeting notes", note_texts)


if __name__ == "__main__":
    unittest.main()

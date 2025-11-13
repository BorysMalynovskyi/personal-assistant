import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from services.contacts import ContactService  # noqa: E402


class MemoryStorage:
    """In-memory stand-in for JSONStorage used by ContactService."""
    def __init__(self, seed=None):
        self.payload = seed or {"contacts": []}

    def load(self):
        return deepcopy(self.payload)

    def save(self, data):
        self.payload = deepcopy(data)


class ContactServiceTests(unittest.TestCase):

    def setUp(self):
        self.storage = MemoryStorage()
        self.service = ContactService(self.storage)

    def test_add_normalizes_fields_and_sets_timestamps(self):
        with patch("services.contacts.now", return_value="2024-01-01T00:00:00Z"), patch(
            "models.contact.now", return_value="2024-01-01T00:00:00Z"
        ):
            contact = self.service.add(
                name="  Alice ",
                address="  Main Street  ",
                phones=[" +380501234567 ", " +380671112233 "],
                emails=[" alice@example.com ", " bob@example.com "],
                birthday=" 1990-01-01 ",
            )
        self.assertEqual(contact.name, "Alice")
        self.assertEqual(contact.address, "Main Street")
        self.assertEqual(contact.birthday, "1990-01-01")
        self.assertEqual(contact.phones, ["+380501234567", "+380671112233"])
        self.assertEqual(contact.emails, ["alice@example.com", "bob@example.com"])
        self.assertTrue(contact.created_at)
        self.assertTrue(contact.updated_at)
        self.assertEqual(len(self.storage.payload["contacts"]), 1)

    def test_add_rejects_duplicate_name(self):
        self.service.add(name="Bob")
        with self.assertRaises(ValueError):
            self.service.add(name=" bob ")

    def test_add_rejects_invalid_phone_format(self):
        with self.assertRaises(ValueError):
            self.service.add(name="Phoney", phones=["not-a-phone"])

    def test_add_rejects_invalid_email_format(self):
        with self.assertRaises(ValueError):
            self.service.add(name="Emaily", emails=["invalid@"])

    def test_edit_updates_selected_fields(self):
        with patch("services.contacts.now") as mocked_now, patch(
            "models.contact.now", return_value="2024-01-01T00:00:00Z"
        ):
            mocked_now.return_value = "2024-01-01T00:00:00Z"
            contact = self.service.add(name="Charlie", phones=["+380501234567"])
            mocked_now.return_value = "2024-01-02T00:00:00Z"
            contact.address = "  Baker St  "
            contact.phones = ["  +380507778899  "]
            updated = self.service.edit(contact)
        self.assertEqual(updated.address, "Baker St")
        self.assertEqual(updated.phones, ["+380507778899"])
        self.assertEqual(updated.updated_at, "2024-01-02T00:00:00Z")

    def test_edit_rejects_no_changes(self):
        contact = self.service.add(name="Dana", phones=["+111"])
        with self.assertRaises(ValueError):
            self.service.edit(contact)

    def test_edit_rejects_invalid_phone_format(self):
        contact = self.service.add(name="Ivan", phones=["+380501234567"])
        contact.phones = ["123-abc"]
        with self.assertRaises(ValueError):
            self.service.edit(contact)

    def test_edit_rejects_invalid_email_format(self):
        contact = self.service.add(name="Julia", emails=["julia@example.com"])
        contact.emails = ["bad@@domain"]
        with self.assertRaises(ValueError):
            self.service.edit(contact)

    def test_edit_detects_corrupted_storage(self):
        contact = self.service.add(name="Evan")
        self.storage.payload["contacts"][0]["phones"] = "oops"
        contact.phones = ["+222"]
        with self.assertRaises(ValueError):
            self.service.edit(contact)

    def test_delete_by_id(self):
        contact = self.service.add(name="Geto")
        self.service.add(name="Gojo")

        is_deleted = self.service.delete(contact.id)
        self.assertTrue(is_deleted)

        remaining = [c["name"] for c in self.storage.payload["contacts"]]
        self.assertEqual(remaining, ["Gojo"])

    def test_delete_by_name_case_insensitive(self):
        self.service.add(name="sukuna")

        is_deleted = self.service.delete("SukunA")
        self.assertTrue(is_deleted)
        self.assertEqual(self.storage.payload["contacts"], [])

    def test_delete_non_existing_returns_false(self):
        self.service.add(name="Megumi")

        is_deleted = self.service.delete("666")
        self.assertFalse(is_deleted)

        remaining = [c["name"] for c in self.storage.payload["contacts"]]
        self.assertEqual(remaining, ["Megumi"])


if __name__ == "__main__":
    unittest.main()

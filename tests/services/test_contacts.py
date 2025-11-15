import pytest

from models import Contact
from services import ContactService
from storage import StoragePayload


class FakeStorage:
    def __init__(self, contacts=None):
        self.payload = StoragePayload(contacts=list(contacts or []))
        self.saved_payloads = []

    def load(self):
        return self.payload

    def save(self, payload):
        self.saved_payloads.append(payload)
        self.payload.contacts = payload.contacts


class StubValidator:
    def __init__(self):
        self.phone_calls = []
        self.email_calls = []
        self.birthday_calls = []

    def validate_phone(self, value):
        self.phone_calls.append(value)
        return True

    def validate_email(self, value):
        self.email_calls.append(value)
        return True

    def validate_birthday(self, value):
        self.birthday_calls.append(value)
        return True


def test_clean_string_sequence_trims_and_validates():
    result = ContactService._clean_string_sequence(
        [" 1234567890 ", "test@example.com "], "phones"
    )
    assert result == ["1234567890", "test@example.com"]

    with pytest.raises(ValueError, match="must be a list of strings"):
        ContactService._clean_string_sequence("invalid", "phones")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="cannot be empty"):
        ContactService._clean_string_sequence([" "], "phones")


def test_find_index_matches_by_id_and_name():
    service = ContactService(FakeStorage([]))
    contacts = [
        Contact(id="id-1", name="Alice"),
        Contact(id="id-2", name="Bob"),
    ]

    assert service._find_index(contacts, "id-2") == 1
    assert service._find_index(contacts, " alice ") == 0
    assert service._find_index(contacts, "unknown") is None


def test_add_normalizes_inputs_and_saves_contact():
    storage = FakeStorage([])
    validator = StubValidator()
    service = ContactService(storage, validator)

    contact = service.add(
        name="  Alice  ",
        address="  123 Main St ",
        phones=["  +1234567890  "],
        emails=["  alice@example.com  "],
        birthday=" 2000-01-02 ",
    )

    assert contact.name == "Alice"
    assert contact.address == "123 Main St"
    assert contact.phones == ["+1234567890"]
    assert contact.emails == ["alice@example.com"]
    assert contact.birthday == "2000-01-02"

    assert validator.phone_calls == ["+1234567890"]
    assert validator.email_calls == ["alice@example.com"]
    assert validator.birthday_calls == ["2000-01-02"]

    assert storage.saved_payloads, "Add should persist contacts"
    assert storage.saved_payloads[-1].contacts[-1] == contact


def test_add_rejects_duplicate_name_case_insensitive():
    existing = Contact(id="1", name="Existing User")
    storage = FakeStorage([existing])
    service = ContactService(storage, StubValidator())

    with pytest.raises(ValueError, match="already exists"):
        service.add(" existing user ")

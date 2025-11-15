# ✨ Personal Assistant

A command-line personal assistant application for managing contacts and notes with an interactive interface built with Python.

Personal Assistant is a terminal-based application that helps you organize your contacts and notes efficiently. It features an intuitive CLI interface with autocomplete, command suggestions, and rich formatting for better user experience. The application uses JSON-based storage for data persistence and provides comprehensive validation for contact information including phone numbers, emails, and birthdays.

## 🚀 Features

### Contact Management
- **Add contacts** with multiple phone numbers, email addresses, and birthday
- **Edit contacts** including name, address, phones, emails, and birthday
- **List contacts** with formatted table output and search/filter capabilities
- **Delete contacts** with confirmation prompts
- **Search contacts** 
- **Birthday tracking** with upcoming birthday notifications
- **Phone and email validation** ensuring data integrity

### Note Management
- **Create notes** with text content and tags for organization
- **Edit notes** to update content and tags
- **List notes** with filtering by tags
- **Delete notes**
- **Search notes**
- **Tag-based organization** for easy categorization

### User Interface
- **Interactive CLI** with command autocomplete
- **Validation prompts** for required fields

## 📦 Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd personal-assistant
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On Linux/macOS
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## 🖥️ Usage

### Starting the Application

Run the application using one of the following methods:

```bash
# Method 1: Run as a module
python -m src

# Method 2: Run directly
python src/app.py
```

### Available Commands

#### Contact Commands
- `add-contact` or `add` - Add a new contact
- `edit-contact` or `edit` - Edit an existing contact
- `list-contacts` or `list` - Display all contacts
- `delete-contact` or `delete` - Remove a contact
- `search-contacts` - Searches contacts

#### Note Commands
- `add-note` or `note-add` - Create a new note
- `edit-note` or `note-edit` - Modify an existing note
- `list-notes` or `note-list` - Show all notes
- `delete-note` or `note-delete` - Delete a note
- `search-notes` - Searches notes

#### General Commands
- `help` - Display help information
- `exit` or `close` - Exit the application

### Example Workflow

```
Command: add-contact
Enter name: John Doe
Enter address: 123 Main Street
Enter phones (comma-separated): +380501234567, +380671234567
Enter emails (comma-separated): john@example.com
Enter birthday (YYYY-MM-DD): 1990-01-01

Command: add-note
Enter text: Meeting notes from today's standup
Enter tags (comma-separated): work, meetings

Command: list-contacts

Command: exit
```

### Data Storage

The application stores data in JSON format at:
- Default location: `~/.personal_assistant/contacts.json`
- Backup files are created automatically with `.bak` extension
- Data structure includes both contacts and notes

## 🛠️ Development

### Project Structure

```
personal-assistant/
├── src/
│   ├── models/           # Data models (Contact, Note)
│   │   ├── contact.py
│   │   ├── note.py
│   │   └── __init__.py
│   ├── services/         # Business logic
│   │   ├── contacts.py   # Contact management service
│   │   ├── notes.py      # Note management service
│   │   ├── validation.py # Input validation logic
│   │   └── __init__.py
│   ├── storage/          # Data persistence
│   │   ├── storage.py    # JSON storage implementation
│   │   └── __init__.py
│   ├── utils/           # Helper utilities
│   ├── app.py           # Main application logic
│   ├── settings_dev.py  # Development settings
│   ├── __init__.py
│   └── __main__.py      # Entry point
├── tests/               # Test suite
│   ├── test_contacts_service.py
│   ├── test_notes_service.py
│   ├── test_storage.py
│   └── test_validation_service.py
├── pyproject.toml       # Project configuration
├── requirements.txt     # Production dependencies
├── .gitignore
└── README.md
```

### Dependencies
- **prompt-toolkit** (>=3.0) - Interactive CLI with autocomplete
- **rich** (>=13) - Beautiful terminal formatting and tables

### Running Tests

Example on how to run:

```bash
# Run specific test file
py -m unittest -v tests.test_storage

```

### Writing Tests

Tests are located in the `tests/` directory. Each service has corresponding test files:

**Example test structure:**
```python
import unittest
from services.contacts import ContactService

class ContactServiceTests(unittest.TestCase):
    def setUp(self):
        self.storage = MemoryStorage()
        self.service = ContactService(self.storage)
    
    def test_add_contact(self):
        contact = self.service.add(name="Test User")
        self.assertEqual(contact.name, "Test User")
```

**Best practices for writing tests:**
- Use `MemoryStorage` for testing instead of actual file I/O
- Mock time-dependent functions using `unittest.mock.patch`
- Test both valid and invalid inputs
- Test edge cases and boundary conditions
- Keep tests isolated and independent

## 📚 License

This project is developed as part of a Python course assignment.

## 👥 Authors

- [@BorysMalynovskyi](https://github.com/BorysMalynovskyi)
- [@MariiaRuda](https://github.com/MariiaRuda)
- [@VasylPylypiv](https://github.com/VasylPylypiv)
- [@baliuha](https://github.com/baliuha)
- [@ivan-bilchenko](https://github.com/ivan-bilchenko)
- [@Astronaut-08](https://github.com/Astronaut-08)
- [@Andre7425](https://github.com/Andre7425)

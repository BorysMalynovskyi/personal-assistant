# ✨ Personal Assistant

A command-line personal assistant application for managing contacts and notes with an interactive interface built with Python.

Personal Assistant is a terminal-based application that helps you organize your contacts and notes efficiently. It features an intuitive CLI interface with autocomplete, command suggestions, and rich formatting for better user experience. The application uses JSON-based storage for data persistence and provides comprehensive validation for contact information including phone numbers, emails, and birthdays.

## 🚀 Features

### Contact Management
- **Add contacts**: Create contacts with support for multiple phone numbers, email addresses, and an optional birthday. Inputs are validated for common phone and email formats.
- **Edit contacts**: Update any contact field (name, address, phones, emails, birthday) through interactive prompts that enforce validation.
- **List contacts**: Display contacts in a readable, formatted table. Listing supports search and simple filtering to narrow results.
- **Delete contacts**: Remove contacts with a confirmation prompt; the storage backend keeps a backup copy to reduce accidental data loss.
- **Search contacts**: Search across names, phone numbers, emails and addresses to quickly find entries.
- **Birthday tracking**: Store birthdays and surface upcoming birthdays when listing contacts.
- **Phone and email validation**: Built-in checks ensure phone numbers and email addresses follow expected formats.

### Note Management
- **Create notes**: Add free-text notes with optional comma-separated tags for organization.
- **Edit notes**: Modify note content and tags via interactive prompts.
- **List notes**: View notes in a concise list; filter by tag(s) to focus on related notes.
- **Delete notes**: Remove notes with a confirmation step; data backups help recover from mistakes.
- **Search notes**: Full-text search within note content to find relevant notes quickly.
- **Tag-based organization**: Use tags to categorize notes and filter the note list.

### User Interface
- **Interactive CLI**: Built with `prompt-toolkit` for autocomplete, command suggestions, and a pleasant REPL-like experience.
- **Validation prompts**: Required fields are validated and helpful error messages are shown to guide correct input.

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
│   ├── utils/            # Helper utilities
│   ├── app.py            # Main application logic
│   ├── settings_dev.py   # Development settings
│   ├── __init__.py
│   └── __main__.py       # Entry point
├── tests/                # Test suite
│   ├── services/
│   │   ├── test_contacts.py
│   │   ├── test_notes.py
│   │   └── test_validation.py
│   └── storage/
│       └── test_storage.py
├── pyproject.toml        # Project configuration
├── requirements.txt      # Production dependencies
├── .gitignore
└── README.md
```

### Dependencies
- **prompt-toolkit** (>=3.0) - Interactive CLI with autocomplete
- **rich** (>=13) - Beautiful terminal formatting and tables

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

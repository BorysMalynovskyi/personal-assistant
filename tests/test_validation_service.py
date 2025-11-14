import unittest
from src.services.validation import (
    Validation,
    InvalidEmailException,
    InvalidPhoneException,
)
# запускати командою PYTHONPATH=src python3 -m unittest -v tests.test_validation_service


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.validate = Validation()

    # ===== PHONE VALIDATION =====
    def test_valid_phones(self):
        valid_phones = ["380971234567", "+380971234567", "0971234567"]
        for phone in valid_phones:
            try:
                self.validate.validate_phone(phone)
            except InvalidPhoneException:
                self.fail(f"VALID phone failed: {phone}")

    def test_invalid_phones(self):
        invalid_phones = [
            "123",
            "0-12",
            "+1 2",
            "+38097123456789123",
            "12345678901234567890",
            "(097)123-45-6",
            "097 123-45-67)",
            "097--123-4567",
            "097  123 4567",
            "++380971234567",
            "097)-123-4567",
            "097-)-123-4567",
            "380+971234567",
            "0+971234567",
            "097+1234567",
            "abcdefg",
            "@#$%^&*",
            "123-abc-4567",
            "097 123 45 67 xyz",
        ]
        for phone in invalid_phones:
            with self.assertRaises(
                InvalidPhoneException, msg=f"INVALID phone passed: {phone}"
            ):
                self.validate.validate_phone(phone)

    # ===== EMAIL VALIDATION =====
    def test_valid_emails(self):
        valid_emails = [
            "user@example.com",
            "john.doe@domain.com",
            "jane_doe123@sub.domain.co",
            "firstname.lastname@company.org",
            "user+label@domain.com",
            "simple123@domain.net",
            "u.ser_name@domain.info",
            "user-name@domain.io",
            "user_name@sub.domain.co.uk",
            "firstname+lastname@company.com",
        ]
        for email in valid_emails:
            try:
                self.validate.validate_email(email)
            except InvalidEmailException:
                self.fail(f"VALID email failed: {email}")

    def test_invalid_emails(self):
        invalid_emails = [
            "",
            "    ",
            ".username@example.com",
            ".user@domain.com",
            "user..name@example.com",
            "john..doe@domain.com",
            "user name@example.com",
            "user@domain com",
            "user @domain.com",
            "userdomain.com",
            "user.domain.com",
            "username.domain.com",
            "user@domaincom",
            "user@localhost",
            "user@domain",
            "abcdefg",
            "@#$%^&*",
            "user@domain,com",
            "user@domain..com",
        ]
        for email in invalid_emails:
            with self.assertRaises(
                InvalidEmailException, msg=f"INVALID email passed: {email}"
            ):
                self.validate.validate_email(email)


if __name__ == "__main__":
    unittest.main()

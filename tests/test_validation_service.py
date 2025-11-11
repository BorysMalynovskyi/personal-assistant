import unittest
from src.services.validation import Validation
import re
import sys
import os

#run tests with this command -> PYTHONPATH=src python3 -m unittest -v tests.test_validation_service

def test_valid_phones():
    validate= Validation()
    valid_phones = [
    "380971234567",         # без плюса, просто цифри
    "+380971234567",        # міжнародний формат
    "0971234567",           # український номер без коду країни
    "+38 097 123 4567",     # з пробілами
    "+380-97-123-4567",     # з дефісами
    "(097)1234567",         # з дужками
    "(097) 123-45-67",      # повний формат з дужками, пробілами і дефісами
    "+380 (97) 123 45 67",  # з усіма роздільниками
    "+3809712345678",       # валідна довжина цифр 11
    "0 97 123 45 67",       # локальний варіант з пробілами
]

    for phone in valid_phones:
        assert validate.validate_phone(phone) is True
        
        
def test_invalid_phones():
    validate= Validation()
    invalid_phones = [
    # 1) Порожній рядок
    "",
    "    ",

    # 2) Замало цифр (<7)
    "123",
    "0-12",
    "+1 2",

    # 3) Забагато цифр (>15)
    "+38097123456789123",
    "12345678901234567890",

    # 4) Непарні дужки
    "(097)123-45-6",
    "097)123(4567",
    "(097 123-45-67",
    "097 123-45-67)",

    # 5) Явні дивні послідовності (bad_patterns)
    "097--123-4567",
    "097  123 4567",
    "++380971234567",
    "097)(123-4567",
    "097)-123-4567",
    "097-)-123-4567",

    # 6) Плюс десь всередині номера
    "380+971234567",
    "0+971234567",
    "097+1234567",

    # 7) Не відповідає regex
    "abcdefg",
    "@#$%^&*",
    "123-abc-4567",
    "097 123 45 67 xyz",
]
    for phone in invalid_phones:
        assert validate.validate_phone(phone) is False
        
        
def test_valid_email():
    validate= Validation()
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
        assert validate.validate_email(email) is True
        
def test_ivalid_email():
    validate= Validation()
    invalid_emails = [
    # 1) Порожній рядок
    "",
    "    ",

    # 2) Починається з крапки
    ".username@example.com",
    ".user@domain.com",

    # 3) Подвійні крапки в локальній частині
    "user..name@example.com",
    "john..doe@domain.com",

    # 4) Пробіли
    "user name@example.com",
    "user@domain com",
    "user @domain.com",

    # 5) Відсутня '@'
    "userdomain.com",
    "user.domain.com",
    "username.domain.com",

    # 6) Відсутня крапка в домені
    "user@domaincom",
    "user@localhost",
    "user@domain",

    # 7) Інші «сміттєві» формати
    "abcdefg",
    "@#$%^&*",
    "user@domain,com",
    "user@domain..com",
]
    for email in invalid_emails:
        assert validate.validate_email(email) is False
        
def test_normalize_phone():
    validate= Validation()
    valid_phones = [
    "380971234567",         # без плюса, просто цифри
    "+380971234567",        # міжнародний формат
    "0971234567",           # український номер без коду країни
    "+38 097 123 4567",     # з пробілами
    "+380-97-123-4567",     # з дефісами
    "(097)1234567",         # з дужками
    "(097) 123-45-67",      # повний формат з дужками, пробілами і дефісами
    "+380 (97) 123 45 67",  # з усіма роздільниками
    "+3809712345678",       # валідна довжина цифр 11
    "0 97 123 45 67",       # локальний варіант з пробілами
]

    pattern = r"\+\d{1,3}-\d{2,3}-\d{3}-\d{4}"

    for phone in valid_phones:
        result=validate.normalize_phone_phone(phone)
        assert isinstance(result, str)
        assert re.match(pattern, result) 
        
        
if __name__ == "__main__":
    unittest.main()

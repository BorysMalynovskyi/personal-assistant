import pytest

from services import (
    InvalidBirthdayException,
    InvalidEmailException,
    InvalidPhoneException,
    Validation,
)


@pytest.fixture
def validator() -> Validation:
    return Validation()


def test_validate_phone_accepts_valid_patterns(validator: Validation) -> None:
    assert validator.validate_phone("+123456789012")
    assert validator.validate_phone(" 123456789 ")  # trims whitespace


def test_validate_phone_rejects_invalid_pattern(validator: Validation) -> None:
    with pytest.raises(InvalidPhoneException):
        validator.validate_phone("12-345")


def test_validate_email_accepts_basic_address(validator: Validation) -> None:
    assert validator.validate_email(" user.name@example-domain.com ")


def test_validate_email_rejects_double_symbols(validator: Validation) -> None:
    with pytest.raises(InvalidEmailException):
        validator.validate_email("hello..world@example.com")


def test_validate_email_requires_alpha_numeric_start(validator: Validation) -> None:
    with pytest.raises(InvalidEmailException):
        validator.validate_email(".bad@example.com")


def test_validate_email_requires_domain_suffix(validator: Validation) -> None:
    with pytest.raises(InvalidEmailException):
        validator.validate_email("user@localhost")


def test_validate_birthday_accepts_valid_date(validator: Validation) -> None:
    assert validator.validate_birthday("1990-02-03")


def test_validate_birthday_rejects_format_and_invalid_date(
    validator: Validation,
) -> None:
    with pytest.raises(InvalidBirthdayException):
        validator.validate_birthday("1990/02/03")
    with pytest.raises(InvalidBirthdayException):
        validator.validate_birthday("1990-13-01")

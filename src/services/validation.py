from typing import Final
import re


class InvalidEmailException(ValueError):
    pass


class InvalidPhoneException(ValueError):
    pass


class Validation:
    PHONE_PATTERN: Final[str] = r"^\+?\d{9,12}$"
    EMAIL_PATTERN: Final[str] = (
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
    )

    # PHONE валідація

    def validate_phone(self, phone: str) -> bool:
        phone = phone.strip()

        if not re.match(self.PHONE_PATTERN, phone):
            raise InvalidPhoneException(
                f"🚨 Bad format {phone} Expected '+123456789123'✅ or '123456789123'✅ or '123456789'✅  "
            )
        else:
            return True

    # EMAIL валідація
    def validate_email(self, email: str) -> bool:
        email = email.strip()

        if re.search(r"([^\w])\1{1,}", email):
            raise InvalidEmailException(f"{email} - this is bad pattern 🤓")
        if re.match(r"\W\w+", email):
            raise InvalidEmailException(
                "🫠 No. Email should start with number or letter"
            )

        if not re.match(self.EMAIL_PATTERN, email):
            raise InvalidEmailException(
                "🚨 Nothing matches email pattern 'example@mail.domain'...unfortunatelly💔🥹"
            )
        else:
            return True

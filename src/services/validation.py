from datetime import datetime
from typing import Final
import re

from ..utils.utils import DATE_FORMAT


class InvalidEmailException(ValueError):
    pass


class InvalidPhoneException(ValueError):
    pass


<<<<<<< HEAD
class InvalidBirthdayException(ValueError):
    pass

=======
>>>>>>> origin/feature/birthdayList

class Validation:
    PHONE_PATTERN: Final[str] = r"^\+?\d{9,12}$"
    EMAIL_PATTERN: Final[str] = (
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
    )
    BIRTHDAY_PATTERN: Final[str] = r"^\d{4}-\d{2}-\d{2}$"

<<<<<<< HEAD

    def validate_phone(self, phone: str) -> bool:
        phone = phone.strip()
=======
    PHONE_PATTERN: Final[str] = r'^\+?\d{9,12}$'
    EMAIL_PATTERN: Final[str] = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"


 #PHONE валідація

    def validate_phone(self, phone: str) -> bool:
        phone=phone.strip()
>>>>>>> origin/feature/birthdayList

        if not re.match(self.PHONE_PATTERN, phone):
            raise InvalidPhoneException(
                f"🚨 Bad format {phone} Expected '+123456789123'✅ or '123456789123'✅ or '123456789'✅  "
            )
        else:
            return True

    def validate_email(self, email: str) -> bool:
        email = email.strip()

        if re.search(r"([^\w])\1{1,}", email):
            raise InvalidEmailException(f"{email} - this is bad pattern 🤓")
        if re.match(r"\W\w+", email):
<<<<<<< HEAD
            raise InvalidEmailException(
                "🫠 No. Email should start with number or letter"
            )

        if not re.match(self.EMAIL_PATTERN, email):
            raise InvalidEmailException(
                "🚨 Nothing matches email pattern 'example@mail.domain'...unfortunatelly💔🥹"
            )
        else:
            return True

    # BIRTHDAY валідація
    def validate_birthday(self, birthday: str) -> bool:
        birthday = birthday.strip()

        if not birthday:
            raise InvalidBirthdayException("🫥 Birthday cannot be empty.")

        if not re.match(self.BIRTHDAY_PATTERN, birthday):
            raise InvalidBirthdayException(
                "🫠 Expected birthday format YYYY-MM-DD (e.g. 1990-01-31)."
            )

        try:
            datetime.strptime(birthday, DATE_FORMAT)
        except ValueError as exc:
            raise InvalidBirthdayException(
                "🚨 Invalid calendar date. Make sure the day/month exist."
            ) from exc

        return True
=======
            raise InvalidEmailException("🫠 No. Email should start with number or letter")

        if not re.match(self.EMAIL_PATTERN, email): 
            raise InvalidEmailException("🚨 Nothing matches email pattern 'example@mail.domain'...unfortunatelly💔🥹") 
        else:
            return True
>>>>>>> origin/feature/birthdayList

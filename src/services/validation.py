from typing import Final
import re
from dataclasses import dataclass

@dataclass
class InvalidEmailException(Exception):
    message: str
    
    
    
@dataclass
class InvalidPhoneException(Exception):
    message: str 
    
    
    
class Validation:

    PHONE_PATTERN: Final[str] = r"^\+?[0-9][0-9\-\s()]{6,}$"
    EMAIL_PATTERN: Final[str] = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    

#PHONE валідація

    def validate_phone(self, phone: str) -> bool:
        phone=phone.strip() 
        digits=[ch for ch in phone if ch.isdigit] #рахуємо цифри 
        bad_patterns = ["--", "  ", "++", ")(", ")-", "-)"]
        
        if not phone: #пусто
            raise InvalidPhoneException("Oh my..🙊 where is phone number 🔍👀?")
        
        if not re.match(self.PHONE_PATTERN, phone): #шаблон
            if len(digits)<7: #замало цифр
                raise InvalidPhoneException("👁️ we need more digits...7+ to be precise🧐")
        
            if len(digits)>15: #забагато цифр
                raise InvalidPhoneException("🌍UNIVERSAL number it is 😄, lets..make it...🤏")
        
            if phone.count("(") != phone.count(")"): #чи дужок парна кількість
                raise InvalidPhoneException("Looks like the parentheses ran away 🥲")
        
            if any(bp in phone for bp in bad_patterns): #Явні дивацтва (подвійні спецсимволи)
                raise InvalidPhoneException("This is weird 👽")
        
            if "+" in phone[1:]: #якщо + десь в номері
                raise InvalidPhoneException("☝️ '+' can be only one, and only at the start ✨")
            
            raise InvalidPhoneException("🚨 Nothing matches phone pattern ...unfortunatelly💔🥹") #дефолтний меседж
        return True


#EMAIL валідація

    def validate_email(self, email: str) -> bool:
        email = email.strip()
        local_part = email.split("@")[0] if "@" in email else ""
        
        if not email: # якщо поле обовязкове*
            raise InvalidEmailException("Oh my..🙊 where is email 🔍👀?")

        if not re.match(self.EMAIL_PATTERN, email): 
            if local_part.startswith("."): #крапка на початоку
                raise InvalidEmailException("❗️Local part can't start with '.' 🫣 🤌 only letters or numbers")
            if ".." in local_part: #подвійні крапки
                raise InvalidEmailException("❗️'..' now allowed in local part 🙃")
            if " " in email: #пробіли в імейлі
                raise InvalidEmailException("❗️no spaces in email 😅")
            if "@" not in email: #собачка в імейлі
                raise InvalidEmailException("❗️'@' is missing 🔍👀")
            if "." not in email.split("@")[-1]: #крапки перед доменом
                raise InvalidEmailException("❗️'.' in domain is missing 🔍👀")
            raise InvalidEmailException("🚨 Nothing matches email pattern ...unfortunatelly💔🥹") #дефолтний меседж
        return True
 
#PHONE - нормалізація 
    def normalize_phone(self, phone: str) -> str:
        """TODO: return normalized phone string."""
        pattern=r"\+?(\d{1,3})?\D*(\d{2,3})\D*(\d{3})\D*(\d{4})"
        replacement=r"\+\1-\2-\3-\4"
        phone=re.sub(pattern,replacement, phone)
        return phone
    
    
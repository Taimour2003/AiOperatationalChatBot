import re

from pydantic_core import core_schema

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailStr(str):
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        return core_schema.no_info_after_validator_function(cls.validate, core_schema.str_schema())

    @classmethod
    def validate(cls, value):
        if not isinstance(value, str):
            raise TypeError("Email must be a string")

        normalized_value = value.strip()
        if not EMAIL_PATTERN.fullmatch(normalized_value):
            raise ValueError("Invalid email format")

        return cls(normalized_value)


__all__ = ["EmailStr"]

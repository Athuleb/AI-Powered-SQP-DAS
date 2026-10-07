"""Reusable validated field types."""

from typing import Annotated

from pydantic import AfterValidator, EmailStr, StringConstraints

from app.core.security import validate_password_strength


def _normalise_email(value: str) -> str:
    return value.strip().lower()


def _check_password(value: str) -> str:
    return validate_password_strength(value)


# E-mail addresses are compared case-insensitively, so always store lower case.
Email = Annotated[EmailStr, AfterValidator(_normalise_email)]
Password = Annotated[str, AfterValidator(_check_password)]

# Free text that must contain something other than whitespace.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def text(max_length: int, *, required: bool = False):
    """Trimmed string type with a maximum length; empty strings become invalid when required."""
    return Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1 if required else 0, max_length=max_length
        ),
    ]

import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.ai import AIAnalysis


class ContactRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=40)
    email: EmailStr
    comment: str = Field(min_length=5, max_length=3000)

    @field_validator("name", "comment", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[+\d\s().-]+", value):
            raise ValueError("phone contains unsupported characters")
        digits = re.sub(r"\D", "", value)
        if not 10 <= len(digits) <= 15:
            raise ValueError("phone must contain from 10 to 15 digits")
        return f"+{digits}" if value.startswith("+") else digits


class ContactResponse(BaseModel):
    success: bool = True
    message: str = "Обращение успешно отправлено"
    request_id: str
    ai: AIAnalysis

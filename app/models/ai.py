from enum import Enum

from pydantic import BaseModel


class ContactCategory(str, Enum):
    PROJECT_REQUEST = "project_request"
    JOB_OFFER = "job_offer"
    CONSULTATION = "consultation"
    SUPPORT = "support"
    SPAM = "spam"
    OTHER = "other"


class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    UNKNOWN = "unknown"


class AIAnalysis(BaseModel):
    category: ContactCategory = ContactCategory.OTHER
    sentiment: Sentiment = Sentiment.UNKNOWN
    summary: str | None = None
    suggested_reply: str = "Спасибо за обращение! Я свяжусь с вами в ближайшее время."
    source: str = "fallback"

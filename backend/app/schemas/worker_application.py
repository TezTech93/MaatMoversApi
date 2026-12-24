"""Request bodies for worker applications."""
from pydantic import BaseModel


class ApplicationSubmitBody(BaseModel):
    """Metadata for an application submission. Answers + file come via FormData."""

    answers: dict  # arbitrary key/value questionnaire answers
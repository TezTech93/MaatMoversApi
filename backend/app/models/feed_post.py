"""Workers feed posts."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text

from app.core.database import Base
from app.models.mixins import utcnow


class FeedPost(Base):
    __tablename__ = "feed_posts"

    id = Column(Integer, primary_key=True)
    author_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    body = Column(Text, nullable=False)
    tag = Column(String(32), nullable=True)
    is_hidden = Column(Boolean, nullable=False, default=False)
    hidden_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    hidden_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
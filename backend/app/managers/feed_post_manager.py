"""DB logic for feed posts."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.feed_post import FeedPost


def create(db: Session, *, author_user_id: int, body: str, tag: str | None = None) -> FeedPost:
    post = FeedPost(author_user_id=author_user_id, body=body, tag=tag)
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_by_id(db: Session, post_id: int) -> FeedPost | None:
    return db.query(FeedPost).filter(FeedPost.id == post_id).first()


def list_visible(db: Session, *, tag: str | None = None, page: int = 1, page_size: int = 30):
    base = db.query(FeedPost).filter(FeedPost.is_hidden.is_(False))
    if tag:
        base = base.filter(FeedPost.tag == tag)
    total = base.count()
    offset = (page - 1) * page_size
    rows = base.order_by(FeedPost.created_at.desc()).offset(offset).limit(page_size).all()
    return rows, total


def hide(db: Session, post: FeedPost, *, hidden_by_id: int, reason: str) -> FeedPost:
    post.is_hidden = True
    post.hidden_by_id = hidden_by_id
    post.hidden_reason = reason
    db.commit()
    db.refresh(post)
    return post


def delete(db: Session, post: FeedPost) -> None:
    db.delete(post)
    db.commit()
"""Workers feed."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_admin
from app.core.serializers import serialize_feed_post
from app.managers import feed_post_manager, notification_manager, user_manager
from app.models.user import User
from app.schemas.feed_post import CreateFeedPostRequest, HideFeedPostRequest


router = APIRouter(prefix="/feed", tags=["feed"])


def _serialize_with_author(db: Session, post) -> dict:
    author = user_manager.get_by_id(db, post.author_user_id)
    return serialize_feed_post(post, author_username=author.username if author else None)


@router.get("")
def list_feed(
    tag: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows, total = feed_post_manager.list_visible(
        db, tag=tag, page=page, page_size=page_size
    )
    return {
        "posts": [_serialize_with_author(db, p) for p in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{post_id}")
def get_feed_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    post = feed_post_manager.get_by_id(db, post_id)
    if post is None or post.is_hidden:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"post": _serialize_with_author(db, post)}


@router.post("", status_code=201)
def create_feed_post(
    payload: CreateFeedPostRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")
    post = feed_post_manager.create(
        db, author_user_id=current_user.id, body=payload.body, tag=payload.tag
    )
    return {"post": _serialize_with_author(db, post)}


@router.delete("/{post_id}", status_code=204)
def delete_feed_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    post = feed_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    feed_post_manager.delete(db, post)


@router.post("/{post_id}/hide")
def hide_feed_post(
    post_id: int,
    payload: HideFeedPostRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    post = feed_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    post = feed_post_manager.hide(
        db, post, hidden_by_id=current_user.id, reason=payload.reason
    )
    try:
        notification_manager.create(
            db,
            user_id=post.author_user_id,
            kind="feed_post_hidden",
            title="Your feed post was removed",
            body=f"Reason: {payload.reason}",
            data={},
        )
    except Exception as e:
        print(f"[feed] hide notification failed: {e}")
    print(f"[feed] post {post.id} hidden by admin {current_user.id}")
    return {"post": _serialize_with_author(db, post)}
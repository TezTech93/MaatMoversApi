"""DB logic for services."""
from sqlalchemy.orm import Session

from app.models.service import Service


def list_active(db: Session):
    return db.query(Service).filter(Service.is_active.is_(True)).order_by(Service.id).all()


def list_all(db: Session):
    return db.query(Service).order_by(Service.id).all()


def get_by_id(db: Session, service_id: int) -> Service | None:
    return db.query(Service).filter(Service.id == service_id).first()


def create(db: Session, **fields) -> Service:
    s = Service(**fields)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def update(db: Session, service: Service, **fields) -> Service:
    for k, v in fields.items():
        setattr(service, k, v)
    db.commit()
    db.refresh(service)
    return service


def delete(db: Session, service: Service) -> None:
    """Soft-deactivate a service."""
    service.is_active = False
    db.commit()


def list_admin(
    db: Session,
    *,
    q: str | None = None,
    include_inactive: bool = True,
    page: int = 1,
    page_size: int = 25,
):
    """Admin list with search and pagination. Returns (rows, total)."""
    base = db.query(Service)
    if not include_inactive:
        base = base.filter(Service.is_active.is_(True))
    if q:
        pattern = f"%{q.lower()}%"
        base = base.filter(Service.name.ilike(pattern))
    total = base.count()
    offset = (page - 1) * page_size
    rows = base.order_by(Service.id).offset(offset).limit(page_size).all()
    return rows, total
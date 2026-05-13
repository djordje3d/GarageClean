"""Garage use cases."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.repositories.garages import GarageRepository


class GarageNotFoundError(Exception):
    pass


class GarageDeleteConflictError(Exception):
    pass


def garage_overview(
    db: Session, garage_id: int | None
) -> list[schemas.GarageOverviewRow]:
    rows = GarageRepository(db).overview_rows(garage_id)
    return [
        schemas.GarageOverviewRow(
            garage_id=r["garage_id"],
            name=r["name"],
            total_spots=r["total_spots"],
            free_spots=r["free_spots"],
            occupied_spots=r["occupied_spots"],
            rentable_spots=r["rentable_spots"],
        )
        for r in rows
    ]


def list_garages(
    db: Session, *, limit: int, offset: int
) -> schemas.PaginatedResponse[schemas.GarageResponse]:
    repo = GarageRepository(db)
    total, items = repo.list_page(limit=limit, offset=offset)
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def get_garage(db: Session, garage_id: int) -> models.ParkingConfig:
    g = GarageRepository(db).get(garage_id)
    if not g:
        raise GarageNotFoundError
    return g


def create_garage(db: Session, data: schemas.GarageCreate) -> models.ParkingConfig:
    repo = GarageRepository(db)
    g = models.ParkingConfig(
        name=data.name,
        capacity=data.capacity,
        default_rate=data.default_rate,
        lost_ticket_fee=data.lost_ticket_fee,
        night_rate=data.night_rate,
        day_rate=data.day_rate,
        open_time=data.open_time,
        close_time=data.close_time,
        allow_subscription=data.allow_subscription,
        created_at=data.created_at if data.created_at else None,
    )
    repo.add(g)
    db.commit()
    db.refresh(g)
    return g


def update_garage(
    db: Session, garage_id: int, data: schemas.GarageCreate
) -> models.ParkingConfig:
    repo = GarageRepository(db)
    g = repo.get(garage_id)
    if not g:
        raise GarageNotFoundError
    g.name = data.name
    g.capacity = data.capacity
    g.default_rate = data.default_rate
    g.lost_ticket_fee = data.lost_ticket_fee
    g.night_rate = data.night_rate
    g.day_rate = data.day_rate
    g.open_time = data.open_time
    g.close_time = data.close_time
    g.allow_subscription = data.allow_subscription
    db.commit()
    db.refresh(g)
    return g


def patch_garage(
    db: Session, garage_id: int, data: schemas.GarageUpdate
) -> models.ParkingConfig:
    repo = GarageRepository(db)
    g = repo.get(garage_id)
    if not g:
        raise GarageNotFoundError
    update = data.model_dump(exclude_unset=True)
    for key, value in update.items():
        setattr(g, key, value)
    db.commit()
    db.refresh(g)
    return g


def delete_garage(db: Session, garage_id: int) -> dict[str, bool]:
    repo = GarageRepository(db)
    g = repo.get(garage_id)
    if not g:
        raise GarageNotFoundError
    repo.delete(g)
    try:
        db.commit()
        return {"deleted": True}
    except IntegrityError:
        db.rollback()
        raise GarageDeleteConflictError from None

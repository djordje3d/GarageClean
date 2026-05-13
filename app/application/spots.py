"""Parking spot use cases."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.repositories.garages import GarageRepository
from app.repositories.spots import SpotRepository
from app.services import spots as spots_service


class GarageNotFoundForSpotError(Exception):
    pass


class SpotNotFoundError(Exception):
    pass


class SpotCodeConflictError(Exception):
    pass


class SpotHasOpenTicketError(Exception):
    pass


def list_spots(
    db: Session,
    *,
    garage_id: int | None,
    active_only: bool,
    rentable_only: bool,
    only_free: bool,
    limit: int,
    offset: int,
) -> schemas.PaginatedResponse[schemas.SpotResponse]:
    repo = SpotRepository(db)
    total, items = repo.list_page(
        garage_id=garage_id,
        active_only=active_only,
        rentable_only=rentable_only,
        only_free=only_free,
        limit=limit,
        offset=offset,
    )
    occupied_ids = spots_service.spot_ids_with_open_tickets(db, [s.id for s in items])
    return schemas.PaginatedResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[
            spots_service.to_spot_response(db, s, occupied=s.id in occupied_ids)
            for s in items
        ],
    )


def get_spot(db: Session, spot_id: int) -> schemas.SpotResponse:
    spot = SpotRepository(db).get(spot_id)
    if not spot:
        raise SpotNotFoundError
    return spots_service.to_spot_response(db, spot)


def create_spot(db: Session, data: schemas.SpotCreate) -> schemas.SpotResponse:
    garages = GarageRepository(db)
    spots = SpotRepository(db)
    garage = garages.get(data.garage_id)
    if not garage:
        raise GarageNotFoundForSpotError
    spot = models.ParkingSpot(
        garage_id=data.garage_id,
        code=data.code,
        is_rentable=data.is_rentable,
        is_active=data.is_active,
    )
    spots.add(spot)
    try:
        db.commit()
        db.refresh(spot)
        return spots_service.to_spot_response(db, spot)
    except IntegrityError:
        db.rollback()
        raise SpotCodeConflictError from None


def update_spot(
    db: Session, spot_id: int, data: schemas.SpotUpdate
) -> schemas.SpotResponse:
    spots = SpotRepository(db)
    spot = spots.get(spot_id)
    if not spot:
        raise SpotNotFoundError
    if data.code is not None:
        spot.code = data.code
    if data.is_rentable is not None:
        spot.is_rentable = data.is_rentable
    if data.is_active is not None:
        spot.is_active = data.is_active
    try:
        db.commit()
        db.refresh(spot)
        return spots_service.to_spot_response(db, spot)
    except IntegrityError:
        db.rollback()
        raise SpotCodeConflictError from None


def delete_spot(db: Session, spot_id: int) -> dict[str, str | int]:
    spots = SpotRepository(db)
    spot = spots.get(spot_id)
    if not spot:
        raise SpotNotFoundError
    if spots.has_open_ticket_on_spot(spot_id):
        raise SpotHasOpenTicketError
    spot.is_active = False
    db.commit()
    return {"message": "Parking spot successfully deactivated", "spot_id": spot_id}


def activate_spot(db: Session, spot_id: int) -> schemas.SpotResponse:
    spots = SpotRepository(db)
    spot = spots.get(spot_id)
    if not spot:
        raise SpotNotFoundError
    spot.is_active = True
    db.commit()
    db.refresh(spot)
    return spots_service.to_spot_response(db, spot)

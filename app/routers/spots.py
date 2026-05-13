from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import spots as spots_app
from app.db import get_db
from app.errors import api_error

router = APIRouter(prefix="/spots", tags=["Parking Spots"])


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.SpotResponse],
)
def list_spots(
    db: Session = Depends(get_db),
    garage_id: int | None = Query(default=None),
    active_only: bool = Query(default=True),
    rentable_only: bool = Query(default=False),
    only_free: bool = Query(default=False),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return spots_app.list_spots(
        db,
        garage_id=garage_id,
        active_only=active_only,
        rentable_only=rentable_only,
        only_free=only_free,
        limit=limit,
        offset=offset,
    )


@router.get("/{spot_id}", response_model=schemas.SpotResponse)
def get_spot(spot_id: int, db: Session = Depends(get_db)):
    try:
        return spots_app.get_spot(db, spot_id)
    except spots_app.SpotNotFoundError:
        raise api_error(404, "SPOT_NOT_FOUND", "Parking spot not found.")


@router.post("", response_model=schemas.SpotResponse)
def create_spot(data: schemas.SpotCreate, db: Session = Depends(get_db)):
    try:
        return spots_app.create_spot(db, data)
    except spots_app.GarageNotFoundForSpotError:
        raise api_error(404, "GARAGE_NOT_FOUND", "Garage not found.")
    except spots_app.SpotCodeConflictError:
        raise api_error(
            409,
            "SPOT_CODE_CONFLICT",
            "Spot code already exists in this garage.",
        )


@router.patch("/{spot_id}", response_model=schemas.SpotResponse)
def update_spot(spot_id: int, data: schemas.SpotUpdate, db: Session = Depends(get_db)):
    try:
        return spots_app.update_spot(db, spot_id, data)
    except spots_app.SpotNotFoundError:
        raise api_error(404, "SPOT_NOT_FOUND", "Parking spot not found.")
    except spots_app.SpotCodeConflictError:
        raise api_error(
            409,
            "SPOT_CODE_CONFLICT",
            "Spot code already exists in this garage.",
        )


@router.delete("/{spot_id}")
def delete_spot(spot_id: int, db: Session = Depends(get_db)):
    try:
        return spots_app.delete_spot(db, spot_id)
    except spots_app.SpotNotFoundError:
        raise api_error(404, "SPOT_NOT_FOUND", "Parking spot not found.")
    except spots_app.SpotHasOpenTicketError:
        raise api_error(
            409,
            "SPOT_HAS_OPEN_TICKET",
            "Cannot deactivate spot because it has an OPEN ticket.",
        )


@router.patch("/{spot_id}/activate", response_model=schemas.SpotResponse)
def activate_spot(spot_id: int, db: Session = Depends(get_db)):
    try:
        return spots_app.activate_spot(db, spot_id)
    except spots_app.SpotNotFoundError:
        raise api_error(404, "SPOT_NOT_FOUND", "Parking spot not found.")

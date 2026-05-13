from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import garages as garages_app
from app.db import get_db
from app.errors import api_error

router = APIRouter(prefix="/garages", tags=["Garages"])


@router.get(
    "/overview",
    response_model=list[schemas.GarageOverviewRow],
    summary="Garage overview (counts only)",
    description=(
        "Returns one row per garage with spot counts (total, free, occupied, "
        "rentable). Use for dashboard overview without loading full spot "
        "lists. Optional garage_id to filter a single garage."
    ),
)
def garage_overview(
    db: Session = Depends(get_db),
    garage_id: int | None = Query(
        default=None,
        description="If set, return only this garage's overview.",
    ),
):
    return garages_app.garage_overview(db, garage_id)


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.GarageResponse],
)
def list_garages(
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return garages_app.list_garages(db, limit=limit, offset=offset)


@router.get("/{garage_id}", response_model=schemas.GarageResponse)
def get_garage(garage_id: int, db: Session = Depends(get_db)):
    try:
        return garages_app.get_garage(db, garage_id)
    except garages_app.GarageNotFoundError:
        raise api_error(404, "GARAGE_NOT_FOUND", "Garage not found.")


@router.post("", response_model=schemas.GarageResponse)
def create_garage(data: schemas.GarageCreate, db: Session = Depends(get_db)):
    return garages_app.create_garage(db, data)


@router.put("/{garage_id}", response_model=schemas.GarageResponse)
def update_garage(
    garage_id: int, data: schemas.GarageCreate, db: Session = Depends(get_db)
):
    """Full replace: send all garage fields."""
    try:
        return garages_app.update_garage(db, garage_id, data)
    except garages_app.GarageNotFoundError:
        raise api_error(404, "GARAGE_NOT_FOUND", "Garage not found.")


@router.patch("/{garage_id}", response_model=schemas.GarageResponse)
def patch_garage(
    garage_id: int, data: schemas.GarageUpdate, db: Session = Depends(get_db)
):
    """Partial update: send only the fields you want to change."""
    try:
        return garages_app.patch_garage(db, garage_id, data)
    except garages_app.GarageNotFoundError:
        raise api_error(404, "GARAGE_NOT_FOUND", "Garage not found.")


@router.delete("/{garage_id}")
def delete_garage(garage_id: int, db: Session = Depends(get_db)):
    try:
        return garages_app.delete_garage(db, garage_id)
    except garages_app.GarageNotFoundError:
        raise api_error(404, "GARAGE_NOT_FOUND", "Garage not found.")
    except garages_app.GarageDeleteConflictError:
        raise api_error(
            409,
            "GARAGE_DELETE_CONFLICT",
            "Cannot delete garage because it has parking spots or tickets.",
        )

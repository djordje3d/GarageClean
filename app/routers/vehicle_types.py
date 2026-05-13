from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import vehicle_types as vehicle_types_app
from app.db import get_db
from app.errors import api_error

router = APIRouter(prefix="/vehicle-types", tags=["Vehicle Types"])


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.VehicleTypeResponse],
)
def list_vehicle_types(
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return vehicle_types_app.list_vehicle_types(db, limit=limit, offset=offset)


@router.get("/{vt_id}", response_model=schemas.VehicleTypeResponse)
def get_vehicle_type(vt_id: int, db: Session = Depends(get_db)):
    try:
        return vehicle_types_app.get_vehicle_type(db, vt_id)
    except vehicle_types_app.VehicleTypeNotFoundError:
        raise api_error(404, "VEHICLE_TYPE_NOT_FOUND", "Vehicle type not found.")


@router.post("", response_model=schemas.VehicleTypeResponse)
def create_vehicle_type(data: schemas.VehicleTypeCreate, db: Session = Depends(get_db)):
    return vehicle_types_app.create_vehicle_type(db, data)


@router.put("/{vt_id}", response_model=schemas.VehicleTypeResponse)
def update_vehicle_type(
    vt_id: int, data: schemas.VehicleTypeCreate, db: Session = Depends(get_db)
):
    try:
        return vehicle_types_app.update_vehicle_type(db, vt_id, data)
    except vehicle_types_app.VehicleTypeNotFoundError:
        raise api_error(404, "VEHICLE_TYPE_NOT_FOUND", "Vehicle type not found.")
    except vehicle_types_app.VehicleTypeNameConflictError:
        raise api_error(
            409,
            "VEHICLE_TYPE_ALREADY_EXISTS",
            "Vehicle type name already exists.",
        )


@router.delete("/{vt_id}")
def delete_vehicle_type(vt_id: int, db: Session = Depends(get_db)):
    try:
        return vehicle_types_app.delete_vehicle_type(db, vt_id)
    except vehicle_types_app.VehicleTypeNotFoundError:
        raise api_error(404, "VEHICLE_TYPE_NOT_FOUND", "Vehicle type not found.")
    except vehicle_types_app.VehicleTypeDeleteConflictError:
        raise api_error(
            409,
            "VEHICLE_TYPE_DELETE_CONFLICT",
            "Cannot delete vehicle type because vehicles use it.",
        )

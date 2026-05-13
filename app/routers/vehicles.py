from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import vehicles as vehicles_app
from app.db import get_db
from app.errors import api_error

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.VehicleResponse],
)
def list_vehicles(
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return vehicles_app.list_vehicles(db, limit=limit, offset=offset)


@router.get("/by-plate/{plate}", response_model=schemas.VehicleResponse)
def get_vehicle_by_plate(plate: str, db: Session = Depends(get_db)):
    try:
        return vehicles_app.get_vehicle_by_plate(db, plate)
    except vehicles_app.VehicleNotFoundError:
        raise api_error(404, "VEHICLE_NOT_FOUND", "Vehicle not found.")


@router.get("/{vehicle_id}", response_model=schemas.VehicleResponse)
def get_vehicle(vehicle_id: int, db: Session = Depends(get_db)):
    try:
        return vehicles_app.get_vehicle(db, vehicle_id)
    except vehicles_app.VehicleNotFoundError:
        raise api_error(404, "VEHICLE_NOT_FOUND", "Vehicle not found.")


@router.post("", response_model=schemas.VehicleResponse)
def create_vehicle(data: schemas.VehicleCreate, db: Session = Depends(get_db)):
    try:
        return vehicles_app.create_vehicle(db, data)
    except vehicles_app.VehicleTypeNotFoundForVehicleError:
        raise api_error(404, "VEHICLE_TYPE_NOT_FOUND", "Vehicle type does not exist.")
    except vehicles_app.VehicleAlreadyExistsError:
        raise api_error(
            409,
            "VEHICLE_ALREADY_EXISTS",
            "Vehicle with this licence plate already exists.",
        )


@router.patch("/{vehicle_id}", response_model=schemas.VehicleResponse)
def patch_vehicle(
    vehicle_id: int,
    data: schemas.VehicleUpdate,
    db: Session = Depends(get_db),
):
    try:
        return vehicles_app.patch_vehicle(db, vehicle_id, data)
    except vehicles_app.VehicleNotFoundError:
        raise api_error(404, "VEHICLE_NOT_FOUND", "Vehicle not found.")
    except vehicles_app.VehicleTypeNotFoundForVehicleError:
        raise api_error(
            404, "VEHICLE_TYPE_NOT_FOUND", "Vehicle type does not exist."
        )


@router.delete("/{vehicle_id}")
def delete_vehicle(vehicle_id: int, db: Session = Depends(get_db)):
    try:
        return vehicles_app.delete_vehicle(db, vehicle_id)
    except vehicles_app.VehicleNotFoundError:
        raise api_error(404, "VEHICLE_NOT_FOUND", "Vehicle not found.")
    except vehicles_app.VehicleDeleteConflictError:
        raise api_error(
            409,
            "VEHICLE_DELETE_CONFLICT",
            "Cannot delete vehicle because it has tickets.",
        )

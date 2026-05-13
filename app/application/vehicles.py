"""Vehicle use cases."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.repositories.vehicles import VehicleRepository
from app.repositories.vehicle_types import VehicleTypeRepository


class VehicleNotFoundError(Exception):
    pass


class VehicleTypeNotFoundForVehicleError(Exception):
    pass


class VehicleAlreadyExistsError(Exception):
    pass


class VehicleDeleteConflictError(Exception):
    pass


def list_vehicles(
    db: Session, *, limit: int, offset: int
) -> schemas.PaginatedResponse[schemas.VehicleResponse]:
    repo = VehicleRepository(db)
    total, items = repo.list_page(limit=limit, offset=offset)
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def get_vehicle_by_plate(db: Session, plate: str) -> models.Vehicle:
    v = VehicleRepository(db).get_by_plate(plate)
    if not v:
        raise VehicleNotFoundError
    return v


def get_vehicle(db: Session, vehicle_id: int) -> models.Vehicle:
    v = VehicleRepository(db).get(vehicle_id)
    if not v:
        raise VehicleNotFoundError
    return v


def create_vehicle(db: Session, data: schemas.VehicleCreate) -> models.Vehicle:
    vtypes = VehicleTypeRepository(db)
    vehicles = VehicleRepository(db)
    vt = vtypes.get(data.vehicle_type_id)
    if not vt:
        raise VehicleTypeNotFoundForVehicleError
    if data.licence_plate is not None:
        if vehicles.exists_plate(data.licence_plate):
            raise VehicleAlreadyExistsError
    v = models.Vehicle(
        licence_plate=data.licence_plate,
        vehicle_type_id=data.vehicle_type_id,
        status=data.status,
    )
    vehicles.add(v)
    db.commit()
    db.refresh(v)
    return v


def patch_vehicle(
    db: Session, vehicle_id: int, data: schemas.VehicleUpdate
) -> models.Vehicle:
    vehicles = VehicleRepository(db)
    vtypes = VehicleTypeRepository(db)
    v = vehicles.get(vehicle_id)
    if not v:
        raise VehicleNotFoundError
    if data.licence_plate is not None:
        v.licence_plate = data.licence_plate
    if data.status is not None:
        v.status = data.status
    if data.vehicle_type_id is not None:
        vt = vtypes.get(data.vehicle_type_id)
        if not vt:
            raise VehicleTypeNotFoundForVehicleError
        v.vehicle_type_id = data.vehicle_type_id
    db.commit()
    db.refresh(v)
    return v


def delete_vehicle(db: Session, vehicle_id: int) -> dict[str, bool]:
    vehicles = VehicleRepository(db)
    v = vehicles.get(vehicle_id)
    if not v:
        raise VehicleNotFoundError
    vehicles.delete(v)
    try:
        db.commit()
        return {"deleted": True}
    except IntegrityError:
        db.rollback()
        raise VehicleDeleteConflictError from None

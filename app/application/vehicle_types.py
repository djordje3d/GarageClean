"""Vehicle type use cases."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.repositories.vehicle_types import VehicleTypeRepository


class VehicleTypeNotFoundError(Exception):
    pass


class VehicleTypeNameConflictError(Exception):
    pass


class VehicleTypeDeleteConflictError(Exception):
    pass


def list_vehicle_types(
    db: Session, *, limit: int, offset: int
) -> schemas.PaginatedResponse[schemas.VehicleTypeResponse]:
    repo = VehicleTypeRepository(db)
    total, items = repo.list_page(limit=limit, offset=offset)
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def get_vehicle_type(db: Session, vt_id: int) -> models.VehicleType:
    vt = VehicleTypeRepository(db).get(vt_id)
    if not vt:
        raise VehicleTypeNotFoundError
    return vt


def create_vehicle_type(
    db: Session, data: schemas.VehicleTypeCreate
) -> models.VehicleType:
    repo = VehicleTypeRepository(db)
    vt = models.VehicleType(type=data.type, rate=data.rate)
    repo.add(vt)
    db.commit()
    db.refresh(vt)
    return vt


def update_vehicle_type(
    db: Session, vt_id: int, data: schemas.VehicleTypeCreate
) -> models.VehicleType:
    repo = VehicleTypeRepository(db)
    vt = repo.get(vt_id)
    if not vt:
        raise VehicleTypeNotFoundError
    vt.type = data.type
    vt.rate = data.rate
    try:
        db.commit()
        db.refresh(vt)
        return vt
    except IntegrityError:
        db.rollback()
        raise VehicleTypeNameConflictError from None


def delete_vehicle_type(db: Session, vt_id: int) -> dict[str, bool]:
    repo = VehicleTypeRepository(db)
    vt = repo.get(vt_id)
    if not vt:
        raise VehicleTypeNotFoundError
    repo.delete(vt)
    try:
        db.commit()
        return {"deleted": True}
    except IntegrityError:
        db.rollback()
        raise VehicleTypeDeleteConflictError from None

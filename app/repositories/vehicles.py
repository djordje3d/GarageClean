"""Vehicle persistence."""

from sqlalchemy.orm import Session

from app import models


class VehicleRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_page(self, *, limit: int, offset: int) -> tuple[int, list[models.Vehicle]]:
        q = self._db.query(models.Vehicle).order_by(models.Vehicle.id)
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def get_by_plate(self, plate: str) -> models.Vehicle | None:
        return (
            self._db.query(models.Vehicle)
            .filter(models.Vehicle.licence_plate == plate)
            .first()
        )

    def get(self, vehicle_id: int) -> models.Vehicle | None:
        return self._db.get(models.Vehicle, vehicle_id)

    def exists_plate(self, licence_plate: str) -> bool:
        return (
            self._db.query(models.Vehicle)
            .filter(models.Vehicle.licence_plate == licence_plate)
            .first()
            is not None
        )

    def add(self, vehicle: models.Vehicle) -> None:
        self._db.add(vehicle)

    def delete(self, vehicle: models.Vehicle) -> None:
        self._db.delete(vehicle)

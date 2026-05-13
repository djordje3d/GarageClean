"""Vehicle type persistence."""

from sqlalchemy.orm import Session

from app import models


class VehicleTypeRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_page(self, *, limit: int, offset: int) -> tuple[int, list[models.VehicleType]]:
        q = self._db.query(models.VehicleType).order_by(models.VehicleType.id)
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def get(self, vt_id: int) -> models.VehicleType | None:
        return self._db.get(models.VehicleType, vt_id)

    def add(self, vt: models.VehicleType) -> None:
        self._db.add(vt)

    def delete(self, vt: models.VehicleType) -> None:
        self._db.delete(vt)

"""Garage (parking_config) persistence."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models


class GarageRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def overview_rows(self, garage_id: int | None) -> list[dict]:
        q = text(
            """
        SELECT
            pc.id AS garage_id,
            pc.name,
            COUNT(p.id)::int AS total_spots,
            COUNT(p.id) FILTER (WHERE p.is_active AND NOT EXISTS (
                SELECT 1 FROM tickets t
                WHERE t.spot_id = p.id AND t.ticket_state = 'OPEN'
            ))::int AS free_spots,
            COUNT(p.id) FILTER (WHERE p.is_active AND EXISTS (
                SELECT 1 FROM tickets t
                WHERE t.spot_id = p.id AND t.ticket_state = 'OPEN'
            ))::int AS occupied_spots,
            COUNT(p.id) FILTER (WHERE p.is_active AND p.is_rentable)::int
                AS rentable_spots
        FROM parking_config pc
        LEFT JOIN parking_spot p ON p.garage_id = pc.id
        WHERE (:garage_id IS NULL OR pc.id = :garage_id)
        GROUP BY pc.id, pc.name
        ORDER BY pc.id
    """
        )
        rows = self._db.execute(q, {"garage_id": garage_id}).mappings().all()
        return [dict(r) for r in rows]

    def list_page(self, *, limit: int, offset: int) -> tuple[int, list[models.ParkingConfig]]:
        q = self._db.query(models.ParkingConfig).order_by(models.ParkingConfig.id)
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def get(self, garage_id: int) -> models.ParkingConfig | None:
        return self._db.get(models.ParkingConfig, garage_id)

    def add(self, garage: models.ParkingConfig) -> None:
        self._db.add(garage)

    def delete(self, garage: models.ParkingConfig) -> None:
        self._db.delete(garage)

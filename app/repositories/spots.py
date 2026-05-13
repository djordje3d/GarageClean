"""Parking spot persistence."""

from sqlalchemy import exists
from sqlalchemy.orm import Session

from app import models


class SpotRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_page(
        self,
        *,
        garage_id: int | None,
        active_only: bool,
        rentable_only: bool,
        only_free: bool,
        limit: int,
        offset: int,
    ) -> tuple[int, list[models.ParkingSpot]]:
        q = self._db.query(models.ParkingSpot)
        if garage_id is not None:
            q = q.filter(models.ParkingSpot.garage_id == garage_id)
        if active_only:
            q = q.filter(models.ParkingSpot.is_active == True)  # noqa: E712
        if rentable_only:
            q = q.filter(models.ParkingSpot.is_rentable == True)  # noqa: E712
        if only_free:
            q = q.filter(
                ~exists().where(
                    (models.Ticket.spot_id == models.ParkingSpot.id)
                    & (models.Ticket.ticket_state == "OPEN")
                )
            )
        q = q.order_by(models.ParkingSpot.id.desc())
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def get(self, spot_id: int) -> models.ParkingSpot | None:
        return self._db.get(models.ParkingSpot, spot_id)

    def add(self, spot: models.ParkingSpot) -> None:
        self._db.add(spot)

    def has_open_ticket_on_spot(self, spot_id: int) -> bool:
        return bool(
            self._db.query(
                exists().where(
                    (models.Ticket.spot_id == spot_id)
                    & (models.Ticket.ticket_state == "OPEN")
                )
            ).scalar()
        )

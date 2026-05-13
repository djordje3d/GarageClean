"""Payment and payment-related ticket reads."""

from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app import models


class PaymentRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_payments_paginated(
        self,
        *,
        from_date: date | None,
        to_date: date | None,
        garage_id: int | None,
        limit: int,
        offset: int,
    ) -> tuple[int, list[models.Payment]]:
        q = self._db.query(models.Payment).order_by(models.Payment.paid_at.desc())
        if garage_id is not None:
            q = q.join(models.Ticket).filter(models.Ticket.garage_id == garage_id)
        if from_date is not None:
            start = datetime.fromisoformat(from_date.isoformat() + "T00:00:00+00:00")
            q = q.filter(models.Payment.paid_at >= start)
        if to_date is not None:
            end_exclusive = datetime.fromisoformat(
                (to_date + timedelta(days=1)).isoformat() + "T00:00:00+00:00"
            )
            q = q.filter(models.Payment.paid_at < end_exclusive)
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def sum_amounts_for_ticket(self, ticket_id: int) -> float:
        total = (
            self._db.query(func.coalesce(func.sum(models.Payment.amount), 0))
            .filter(models.Payment.ticket_id == ticket_id)
            .scalar()
        )
        return total or 0

    def payments_by_ticket_paginated(
        self, ticket_id: int, *, limit: int, offset: int
    ) -> tuple[int, list[models.Payment]]:
        q = (
            self._db.query(models.Payment)
            .filter(models.Payment.ticket_id == ticket_id)
            .order_by(models.Payment.id)
        )
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def get_by_id(self, payment_id: int) -> models.Payment | None:
        return self._db.get(models.Payment, payment_id)

    def add(self, payment: models.Payment) -> None:
        self._db.add(payment)

    def delete(self, payment: models.Payment) -> None:
        self._db.delete(payment)

    def tickets_for_outstanding(
        self, garage_id: int | None
    ) -> list[models.Ticket]:
        q = (
            self._db.query(models.Ticket)
            .options(
                joinedload(models.Ticket.vehicle).joinedload(
                    models.Vehicle.vehicle_type
                ),
            )
            .filter(
                models.Ticket.ticket_state == "CLOSED",
                models.Ticket.payment_status.in_(["UNPAID", "PARTIALLY_PAID"]),
            )
        )
        if garage_id is not None:
            q = q.filter(models.Ticket.garage_id == garage_id)
        return q.all()

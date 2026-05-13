"""Ticket persistence queries."""

from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session, joinedload

from app import models, schemas


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, ticket_id: int) -> models.Ticket | None:
        return self._db.get(models.Ticket, ticket_id)

    def list_dashboard_page(
        self,
        *,
        garage_id: int | None,
        ticket_state: schemas.TicketState | None,
        from_date: date | None,
        to_date: date | None,
        limit: int,
        offset: int,
    ) -> tuple[int, list[models.Ticket]]:
        q = (
            self._db.query(models.Ticket)
            .options(
                joinedload(models.Ticket.vehicle).joinedload(
                    models.Vehicle.vehicle_type
                ),
                joinedload(models.Ticket.spot),
                joinedload(models.Ticket.garage),
            )
            .order_by(models.Ticket.id.desc())
        )
        if garage_id is not None:
            q = q.filter(models.Ticket.garage_id == garage_id)
        if ticket_state is not None:
            q = q.filter(models.Ticket.ticket_state == ticket_state)
        if from_date is not None:
            start = datetime.fromisoformat(from_date.isoformat() + "T00:00:00+00:00")
            q = q.filter(models.Ticket.entry_time >= start)
        if to_date is not None:
            end_exclusive = datetime.fromisoformat(
                (to_date + timedelta(days=1)).isoformat() + "T00:00:00+00:00"
            )
            q = q.filter(models.Ticket.entry_time < end_exclusive)
        total = q.count()
        tickets = q.limit(limit).offset(offset).all()
        return total, tickets

    def list_tickets_page(
        self,
        *,
        state: schemas.TicketState | None,
        payment_status: schemas.PaymentStatus | None,
        garage_id: int | None,
        limit: int,
        offset: int,
    ) -> tuple[int, list[models.Ticket]]:
        q = self._db.query(models.Ticket)
        if state:
            q = q.filter(models.Ticket.ticket_state == state)
        if payment_status:
            q = q.filter(models.Ticket.payment_status == payment_status)
        if garage_id is not None:
            q = q.filter(models.Ticket.garage_id == garage_id)
        q = q.order_by(models.Ticket.id.desc())
        total = q.count()
        items = q.limit(limit).offset(offset).all()
        return total, items

    def delete(self, ticket: models.Ticket) -> None:
        self._db.delete(ticket)

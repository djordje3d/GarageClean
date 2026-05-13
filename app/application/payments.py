"""Payment use cases."""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import USE_API_PAYMENT_STATUS
from app.repositories.payments import PaymentRepository
from app.repositories.tickets import TicketRepository
from app.services.payments import recalc_ticket_payment_status
from app.services.pricing import get_ticket_fee


class PaymentTicketNotFoundError(Exception):
    pass


class PaymentNotAllowedForOpenTicketError(Exception):
    pass


class OverpaymentNotAllowedError(Exception):
    def __init__(
        self, ticket_id: int, remaining_balance: float, attempted_amount: float
    ) -> None:
        self.ticket_id = ticket_id
        self.remaining_balance = remaining_balance
        self.attempted_amount = attempted_amount


class PaymentNotFoundError(Exception):
    pass


class PaymentDeleteConflictError(Exception):
    pass


class PaymentPersistenceError(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason


def list_payments(
    db: Session,
    *,
    from_date,
    to_date,
    garage_id: int | None,
    limit: int,
    offset: int,
) -> schemas.PaginatedResponse[schemas.PaymentResponse]:
    repo = PaymentRepository(db)
    total, items = repo.list_payments_paginated(
        from_date=from_date,
        to_date=to_date,
        garage_id=garage_id,
        limit=limit,
        offset=offset,
    )
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def create_payment(db: Session, data: schemas.PaymentCreate) -> models.Payment:
    tickets = TicketRepository(db)
    payments = PaymentRepository(db)
    ticket = tickets.get(data.ticket_id)
    if not ticket:
        raise PaymentTicketNotFoundError

    if ticket.ticket_state != "CLOSED":
        raise PaymentNotAllowedForOpenTicketError

    if ticket.fee is not None and ticket.fee > 0:
        total_paid = payments.sum_amounts_for_ticket(data.ticket_id)
        if total_paid + data.amount > ticket.fee:
            remaining = float(ticket.fee - total_paid)
            raise OverpaymentNotAllowedError(
                data.ticket_id,
                remaining,
                float(data.amount),
            )

    p = models.Payment(
        ticket_id=data.ticket_id,
        amount=data.amount,
        method=data.method,
        currency=data.currency,
        paid_at=data.paid_at or datetime.now(timezone.utc),
    )
    payments.add(p)
    try:
        if USE_API_PAYMENT_STATUS:
            recalc_ticket_payment_status(db, data.ticket_id)
        db.commit()
        db.refresh(p)
        return p
    except Exception as e:
        db.rollback()
        raise PaymentPersistenceError(e.__class__.__name__) from e


def get_outstanding(db: Session, garage_id: int | None) -> schemas.OutstandingResponse:
    payments = PaymentRepository(db)
    tickets = payments.tickets_for_outstanding(garage_id)
    total = 0.0
    for t in tickets:
        if t.entry_time is not None and t.exit_time is not None:
            fee = float(get_ticket_fee(t, db))
        else:
            fee = float(t.fee or 0)
        paid = payments.sum_amounts_for_ticket(t.id)
        total += float(fee) - float(paid)
    return schemas.OutstandingResponse(total_outstanding=max(0.0, total))


def payments_by_ticket(
    db: Session, ticket_id: int, *, limit: int, offset: int
) -> schemas.PaginatedResponse[schemas.PaymentResponse]:
    repo = PaymentRepository(db)
    total, items = repo.payments_by_ticket_paginated(
        ticket_id, limit=limit, offset=offset
    )
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def get_payment(db: Session, payment_id: int) -> models.Payment:
    p = PaymentRepository(db).get_by_id(payment_id)
    if not p:
        raise PaymentNotFoundError
    return p


def update_payment(
    db: Session, payment_id: int, data: schemas.PaymentUpdate
) -> models.Payment:
    repo = PaymentRepository(db)
    p = repo.get_by_id(payment_id)
    if not p:
        raise PaymentNotFoundError
    p.amount = data.amount
    p.method = data.method
    p.currency = data.currency
    p.paid_at = data.paid_at or datetime.now(timezone.utc)
    if USE_API_PAYMENT_STATUS:
        recalc_ticket_payment_status(db, p.ticket_id)
    db.commit()
    db.refresh(p)
    return p


def delete_payment(db: Session, payment_id: int) -> dict[str, bool]:
    repo = PaymentRepository(db)
    p = repo.get_by_id(payment_id)
    if not p:
        raise PaymentNotFoundError
    ticket_id = p.ticket_id
    repo.delete(p)
    if USE_API_PAYMENT_STATUS:
        recalc_ticket_payment_status(db, ticket_id)
    try:
        db.commit()
        return {"deleted": True}
    except IntegrityError:
        db.rollback()
        raise PaymentDeleteConflictError from None

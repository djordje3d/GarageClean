from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import payments as payments_app
from app.db import get_db
from app.errors import api_error

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.PaymentResponse],
)
def list_payments(
    db: Session = Depends(get_db),
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    garage_id: int | None = Query(default=None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """List payments, filtered by paid_at date range (inclusive) and garage."""
    return payments_app.list_payments(
        db,
        from_date=from_date,
        to_date=to_date,
        garage_id=garage_id,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=schemas.PaymentResponse)
def create_payment(data: schemas.PaymentCreate, db: Session = Depends(get_db)):
    try:
        return payments_app.create_payment(db, data)
    except payments_app.PaymentTicketNotFoundError:
        raise api_error(404, "TICKET_NOT_FOUND", "Ticket not found.")
    except payments_app.PaymentNotAllowedForOpenTicketError:
        raise api_error(
            409,
            "PAYMENT_NOT_ALLOWED_FOR_OPEN_TICKET",
            "Payment is allowed only for closed tickets.",
        )
    except payments_app.OverpaymentNotAllowedError as e:
        raise api_error(
            409,
            "OVERPAYMENT_NOT_ALLOWED",
            "Payment amount exceeds the remaining balance.",
            details={
                "ticket_id": e.ticket_id,
                "remaining_balance": e.remaining_balance,
                "attempted_amount": e.attempted_amount,
            },
        )
    except payments_app.PaymentPersistenceError as e:
        raise api_error(
            500,
            "DATABASE_ERROR",
            "Payment could not be saved.",
            details={"reason": e.reason},
        )


@router.get(
    "/outstanding",
    response_model=schemas.OutstandingResponse,
)
def get_outstanding(
    garage_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Total still to pay for closed UNPAID/PARTIALLY_PAID tickets.
    Uses computed fee from entry_time/exit_time when both are set, so direct DB
    changes to times are reflected (same logic as /tickets/dashboard)."""
    return payments_app.get_outstanding(db, garage_id)


@router.get(
    "/by-ticket/{ticket_id}",
    response_model=schemas.PaginatedResponse[schemas.PaymentResponse],
)
def payments_by_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return payments_app.payments_by_ticket(db, ticket_id, limit=limit, offset=offset)


@router.get("/{payment_id}", response_model=schemas.PaymentResponse)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    try:
        return payments_app.get_payment(db, payment_id)
    except payments_app.PaymentNotFoundError:
        raise api_error(404, "PAYMENT_NOT_FOUND", "Payment not found.")


@router.put("/{payment_id}", response_model=schemas.PaymentResponse)
def update_payment(
    payment_id: int, data: schemas.PaymentUpdate, db: Session = Depends(get_db)
):
    """Full replace of a payment by ID. Use PUT for updates (not POST)."""
    try:
        return payments_app.update_payment(db, payment_id, data)
    except payments_app.PaymentNotFoundError:
        raise api_error(404, "PAYMENT_NOT_FOUND", "Payment not found.")


@router.delete("/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    try:
        return payments_app.delete_payment(db, payment_id)
    except payments_app.PaymentNotFoundError:
        raise api_error(404, "PAYMENT_NOT_FOUND", "Payment not found.")
    except payments_app.PaymentDeleteConflictError:
        raise api_error(409, "PAYMENT_DELETE_CONFLICT", "Cannot delete payment.")

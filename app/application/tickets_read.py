"""Ticket read/update/delete use cases that belong at the application layer (beyond entry/exit in services)."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.repositories.tickets import TicketRepository
from app.services.dashboard_analytics import (
    batch_payment_totals_by_ticket,
    compute_rest_to_pay_for_ticket,
)
from app.services.pricing import get_ticket_fee


class TicketLookupNotFoundError(Exception):
    pass


class TicketDeleteConflictError(Exception):
    pass


def list_tickets_dashboard(
    db: Session,
    *,
    garage_id: int | None,
    ticket_state: schemas.TicketState | None,
    from_date,
    to_date,
    limit: int,
    offset: int,
) -> schemas.PaginatedResponse[schemas.TicketDashboardRow]:
    repo = TicketRepository(db)
    total, tickets = repo.list_dashboard_page(
        garage_id=garage_id,
        ticket_state=ticket_state,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )
    pay_map = batch_payment_totals_by_ticket(db, [t.id for t in tickets])
    items = []
    for t in tickets:
        fee = t.fee
        if t.entry_time is not None and t.exit_time is not None:
            fee = get_ticket_fee(t, db)
        paid = pay_map.get(t.id, 0.0)
        rest = compute_rest_to_pay_for_ticket(db, t, paid)
        items.append(
            schemas.TicketDashboardRow(
                id=t.id,
                entry_time=t.entry_time,
                exit_time=t.exit_time,
                fee=fee,
                ticket_state=t.ticket_state,
                payment_status=t.payment_status,
                operational_status=t.operational_status,
                vehicle_id=t.vehicle_id,
                garage_id=t.garage_id,
                spot_id=t.spot_id,
                ticket_token=t.ticket_token,
                licence_plate=t.vehicle.licence_plate if t.vehicle else None,
                spot_code=t.spot.code if t.spot else None,
                garage_name=t.garage.name if t.garage else None,
                vehicle_type=(
                    t.vehicle.vehicle_type.type
                    if t.vehicle and t.vehicle.vehicle_type
                    else None
                ),
                image_url=t.image_url,
                rest_to_pay=rest,
            )
        )
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def list_tickets(
    db: Session,
    *,
    state: schemas.TicketState | None,
    payment_status: schemas.PaymentStatus | None,
    garage_id: int | None,
    limit: int,
    offset: int,
) -> schemas.PaginatedResponse[schemas.TicketResponse]:
    repo = TicketRepository(db)
    total, items = repo.list_tickets_page(
        state=state,
        payment_status=payment_status,
        garage_id=garage_id,
        limit=limit,
        offset=offset,
    )
    return schemas.PaginatedResponse(
        total=total, limit=limit, offset=offset, items=items
    )


def get_ticket(db: Session, ticket_id: int) -> models.Ticket:
    t = TicketRepository(db).get(ticket_id)
    if not t:
        raise TicketLookupNotFoundError
    return t


def delete_ticket(db: Session, ticket_id: int) -> dict[str, bool]:
    repo = TicketRepository(db)
    t = repo.get(ticket_id)
    if not t:
        raise TicketLookupNotFoundError
    repo.delete(t)
    try:
        db.commit()
        return {"deleted": True}
    except IntegrityError:
        db.rollback()
        raise TicketDeleteConflictError from None

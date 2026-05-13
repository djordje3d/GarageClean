from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import tickets_read as tickets_read_app
from app.db import get_db
from app.services.tickets import (
    InvalidSpotError,
    InvalidVehicleError,
    NoFreeSpotError,
    SpotGarageMismatchError,
    SpotInactiveError,
    SpotOccupiedError,
    TicketNotFoundError,
    TicketPersistenceError,
    TicketStateError,
    TicketTokenRetryExceededError,
    apply_ticket_update,
    close_ticket,
    create_ticket_entry,
)
from app.errors import api_error

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.get(
    "/dashboard",
    response_model=schemas.PaginatedResponse[schemas.TicketDashboardRow],
)
def list_tickets_dashboard(
    db: Session = Depends(get_db),
    garage_id: int | None = Query(default=None),
    ticket_state: schemas.TicketState | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(1000, ge=1, le=5000),
    offset: int = Query(0, ge=0),
):
    """List tickets with licence_plate and spot_code for dashboard."""
    return tickets_read_app.list_tickets_dashboard(
        db,
        garage_id=garage_id,
        ticket_state=ticket_state,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.TicketResponse],
)
def list_tickets(
    db: Session = Depends(get_db),
    state: schemas.TicketState | None = Query(default=None),
    payment_status: schemas.PaymentStatus | None = Query(default=None),
    garage_id: int | None = Query(default=None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return tickets_read_app.list_tickets(
        db,
        state=state,
        payment_status=payment_status,
        garage_id=garage_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{ticket_id}", response_model=schemas.TicketResponse)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    try:
        return tickets_read_app.get_ticket(db, ticket_id)
    except tickets_read_app.TicketLookupNotFoundError:
        raise api_error(404, "TICKET_NOT_FOUND", "Ticket not found.")


@router.put("/{ticket_id}", response_model=schemas.TicketResponse)
def update_ticket(
    ticket_id: int,
    data: schemas.TicketUpdate,
    db: Session = Depends(get_db),
):
    try:
        return apply_ticket_update(db, ticket_id, data)
    except TicketNotFoundError:
        raise api_error(404, "TICKET_NOT_FOUND", "Ticket not found.")
    except InvalidSpotError as e:
        raise api_error(400, "INVALID_SPOT_UPDATE", str(e))
    except SpotGarageMismatchError:
        raise api_error(
            409,
            "SPOT_GARAGE_MISMATCH",
            "Selected parking spot does not belong to this ticket's garage.",
        )
    except SpotInactiveError:
        raise api_error(409, "SPOT_INACTIVE", "Selected parking spot is inactive.")
    except SpotOccupiedError:
        raise api_error(
            409,
            "SPOT_OCCUPIED",
            "The selected parking spot is already occupied.",
        )
    except TicketStateError as e:
        raise api_error(409, "TICKET_NOT_OPEN", str(e))


@router.delete("/{ticket_id}")
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    try:
        return tickets_read_app.delete_ticket(db, ticket_id)
    except tickets_read_app.TicketLookupNotFoundError:
        raise api_error(404, "TICKET_NOT_FOUND", "Ticket not found.")
    except tickets_read_app.TicketDeleteConflictError:
        raise api_error(
            409,
            "TICKET_DELETE_CONFLICT",
            "Cannot delete ticket because it has payments.",
        )


@router.post("/entry", response_model=schemas.TicketResponse)
def ticket_entry(data: schemas.TicketEntry, db: Session = Depends(get_db)):
    try:
        return create_ticket_entry(db, data)
    except (
        InvalidVehicleError,
        InvalidSpotError,
        SpotGarageMismatchError,
        SpotInactiveError,
    ) as e:
        if isinstance(e, InvalidVehicleError):
            raise api_error(404, "VEHICLE_NOT_FOUND", "Vehicle does not exist.")
        if isinstance(e, InvalidSpotError):
            raise api_error(404, "SPOT_NOT_FOUND", "Parking spot does not exist.")
        if isinstance(e, SpotGarageMismatchError):
            raise api_error(
                409,
                "SPOT_GARAGE_MISMATCH",
                "Selected parking spot does not belong to selected garage.",
            )
        raise api_error(409, "SPOT_INACTIVE", "Selected parking spot is inactive.")
    except (SpotOccupiedError, NoFreeSpotError) as e:
        if isinstance(e, SpotOccupiedError):
            raise api_error(
                409,
                "SPOT_OCCUPIED",
                "The selected parking spot is already occupied.",
            )
        raise api_error(
            409,
            "NO_FREE_SPOTS_AVAILABLE",
            "No free spots available for this garage.",
        )
    except (TicketPersistenceError, TicketTokenRetryExceededError) as e:
        raise api_error(
            500,
            "DATABASE_ERROR",
            "Ticket could not be saved.",
            details={"reason": e.__class__.__name__},
        )


@router.post("/{ticket_id}/exit", response_model=schemas.TicketResponse)
def ticket_exit(
    ticket_id: int, data: schemas.TicketExit, db: Session = Depends(get_db)
):
    try:
        return close_ticket(db, ticket_id, data)
    except TicketNotFoundError:
        raise api_error(404, "TICKET_NOT_FOUND", "Ticket not found.")
    except TicketStateError:
        raise api_error(
            409,
            "TICKET_ALREADY_CLOSED",
            "Ticket is not open.",
        )

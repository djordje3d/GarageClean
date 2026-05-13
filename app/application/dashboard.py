"""Dashboard analytics use case (orchestrates existing analytics service)."""

from datetime import date

from sqlalchemy.orm import Session

from app import schemas
from app.services.dashboard_analytics import (
    compute_spot_ticket_counts,
    compute_total_outstanding,
    count_unpaid_and_partial,
    sum_payments_in_range,
)


def dashboard_analytics(
    db: Session,
    *,
    garage_id: int | None,
    today: date,
    month_from: date,
    month_to: date,
) -> schemas.DashboardAnalyticsResponse:
    free, occupied, inactive, open_t = compute_spot_ticket_counts(db, garage_id)
    today_rev = sum_payments_in_range(db, garage_id, today, today)
    month_rev = sum_payments_in_range(db, garage_id, month_from, month_to)
    unpaid_partial = count_unpaid_and_partial(db, garage_id)
    outstanding = compute_total_outstanding(db, garage_id)
    return schemas.DashboardAnalyticsResponse(
        free_spots=free,
        occupied_spots=occupied,
        inactive_spots=inactive,
        open_tickets=open_t,
        today_revenue=today_rev,
        month_revenue=month_rev,
        unpaid_partially_paid_count=unpaid_partial,
        total_outstanding=outstanding,
    )

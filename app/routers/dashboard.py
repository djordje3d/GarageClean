from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import schemas
from app.application import dashboard as dashboard_app
from app.db import get_db

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/analytics",
    response_model=schemas.DashboardAnalyticsResponse,
    summary="Dashboard analytics (status + revenue)",
    description=(
        "Returns spot/ticket counts and revenue/outstanding in one response. "
        "Pass today, month_from, month_to as calendar dates (YYYY-MM-DD) "
        "matching the dashboard client (typically local date strings)."
    ),
)
def dashboard_analytics(
    db: Session = Depends(get_db),
    garage_id: int | None = Query(default=None),
    today: date = Query(
        ...,
        description=("Calendar date for 'today' revenue (inclusive, UTC day bounds)."),
    ),
    month_from: date = Query(
        ...,
        description="First day of month (inclusive).",
    ),
    month_to: date = Query(
        ...,
        description="Last day of month (inclusive).",
    ),
):
    return dashboard_app.dashboard_analytics(
        db,
        garage_id=garage_id,
        today=today,
        month_from=month_from,
        month_to=month_to,
    )

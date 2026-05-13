"""SQLAlchemy persistence adapters (CA-lite: infrastructure / data access)."""

from app.repositories.garages import GarageRepository
from app.repositories.payments import PaymentRepository
from app.repositories.spots import SpotRepository
from app.repositories.tickets import TicketRepository
from app.repositories.vehicles import VehicleRepository
from app.repositories.vehicle_types import VehicleTypeRepository

__all__ = [
    "GarageRepository",
    "PaymentRepository",
    "SpotRepository",
    "TicketRepository",
    "VehicleRepository",
    "VehicleTypeRepository",
]

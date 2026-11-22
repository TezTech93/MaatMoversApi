"""Request bodies for /bookings."""
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, model_validator


LABOR_TYPES = {
    "loading", "unloading", "construction", "general", "heavy",
    "warehouse", "material_handling", "cleanup", "event", "furniture",
}


class CreateBookingRequest(BaseModel):
    """Moving-service booking — requires service + route."""

    service_id: int
    pickup_address: str = Field(min_length=1, max_length=500)
    pickup_lat: float
    pickup_lng: float
    dropoff_address: str = Field(min_length=1, max_length=500)
    dropoff_lat: float
    dropoff_lng: float
    scheduled_at: datetime


class CreateLaborBookingRequest(BaseModel):
    """Labor-only booking (no route). Labor fields required, service optional."""

    labor_type: str
    crew_size: int = Field(ge=1, le=20)
    hours: float = Field(gt=0, le=24)
    scheduled_at: datetime
    site_address: str = Field(min_length=1, max_length=500)
    site_lat: float | None = Field(default=None, ge=-90, le=90)
    site_lng: float | None = Field(default=None, ge=-180, le=180)
    site_instructions: str | None = None
    equipment_needed: str | None = None
    service_id: int | None = None

    @model_validator(mode="after")
    def _labor_type_valid(self):
        if self.labor_type not in LABOR_TYPES:
            raise ValueError(f"labor_type must be one of {sorted(LABOR_TYPES)}")
        return self


class CreateGuestLaborBookingRequest(BaseModel):
    """Guest booking — no account. Token is issued on success."""

    labor_type: str
    crew_size: int = Field(ge=1, le=20)
    hours: float = Field(gt=0, le=24)
    scheduled_at: datetime
    site_address: str = Field(min_length=1, max_length=500)
    site_lat: float | None = Field(default=None, ge=-90, le=90)
    site_lng: float | None = Field(default=None, ge=-180, le=180)
    site_instructions: str | None = None
    equipment_needed: str | None = None
    guest_email: EmailStr
    guest_phone: str | None = Field(default=None, max_length=32)

    @model_validator(mode="after")
    def _labor_type_valid(self):
        if self.labor_type not in LABOR_TYPES:
            raise ValueError(f"labor_type must be one of {sorted(LABOR_TYPES)}")
        return self


class CancelBookingRequest(BaseModel):
    reason: str | None = None


class BookingSearchParams(BaseModel):
    status: str | None = None
    labor_type: str | None = None
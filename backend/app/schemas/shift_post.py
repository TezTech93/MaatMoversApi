"""Request bodies for /shifts."""
from datetime import datetime

from pydantic import BaseModel, Field, model_validator


VALID_LABOR_TYPES = {
    "loading", "unloading", "construction", "general", "heavy",
    "warehouse", "material_handling", "cleanup", "event", "furniture",
    "packing", "appliance",
}


class CreateShiftPostRequest(BaseModel):
    kind: str  # 'available' | 'cover'
    labor_type: str | None = None
    scheduled_at: datetime | None = None
    hours: float | None = Field(default=None, gt=0, le=24)
    location: str | None = Field(default=None, max_length=500)
    booking_id: int | None = None
    description: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def _validate(self):
        if self.kind not in ("available", "cover"):
            raise ValueError("kind must be 'available' or 'cover'")
        if self.kind == "cover":
            if not self.booking_id:
                raise ValueError("booking_id is required for cover posts")
        else:
            if self.labor_type and self.labor_type not in VALID_LABOR_TYPES:
                raise ValueError(f"labor_type must be one of {sorted(VALID_LABOR_TYPES)}")
        return self


class ClaimShiftPostRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class CancelShiftPostRequest(BaseModel):
    reason: str | None = None
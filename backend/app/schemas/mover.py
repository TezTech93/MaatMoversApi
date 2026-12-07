"""Request bodies for /movers."""
from pydantic import BaseModel, Field, field_validator


VALID_SKILLS = {
    "loading", "unloading", "construction", "general", "heavy",
    "warehouse", "material_handling", "cleanup", "event", "furniture",
    "packing", "appliance",
}


def _validate_skills(v):
    if v is None:
        return v
    unknown = set(v) - VALID_SKILLS
    if unknown:
        raise ValueError(f"Unknown skills: {sorted(unknown)}")
    return sorted(set(v))


class BecomeMoverRequest(BaseModel):
    service_radius_miles: int = Field(ge=1, le=25)
    home_address: str = Field(min_length=1, max_length=500)
    home_lat: float = Field(ge=-90, le=90)
    home_lng: float = Field(ge=-180, le=180)
    bio: str | None = None
    skills: list[str] | None = None

    @field_validator("skills")
    @classmethod
    def _skills_valid(cls, v):
        return _validate_skills(v)


class UpdateMoverRequest(BaseModel):
    service_radius_miles: int | None = Field(default=None, ge=1, le=25)
    bio: str | None = None
    home_address: str | None = None
    home_lat: float | None = Field(default=None, ge=-90, le=90)
    home_lng: float | None = Field(default=None, ge=-180, le=180)
    skills: list[str] | None = None

    @field_validator("skills")
    @classmethod
    def _skills_valid(cls, v):
        return _validate_skills(v)


class DeclineRequest(BaseModel):
    reason: str | None = None
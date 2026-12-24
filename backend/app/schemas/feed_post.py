"""Request bodies for /feed."""
from pydantic import BaseModel, Field, field_validator


VALID_TAGS = {
    "looking", "offering", "question", "general",
    "loading", "unloading", "construction", "general_labor", "heavy",
    "warehouse", "material_handling", "cleanup", "event", "furniture",
    "packing", "appliance",
}


class CreateFeedPostRequest(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    tag: str | None = None

    @field_validator("tag")
    @classmethod
    def _tag_valid(cls, v):
        if v is not None and v not in VALID_TAGS:
            raise ValueError(f"tag must be one of {sorted(VALID_TAGS)}")
        return v


class HideFeedPostRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
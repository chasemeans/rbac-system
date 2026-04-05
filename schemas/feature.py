"""Feature schemas."""

from pydantic import BaseModel


class FeatureOut(BaseModel):
    id: int
    code: str
    name: str
    required_points: int
    description: str
    is_unlocked: bool = False

    class Config:
        from_attributes = True

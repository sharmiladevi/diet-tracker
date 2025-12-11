from pydantic import BaseModel, validator
from typing import Optional
from datetime import date
from .config.family_members import is_valid_family_member_id

class DietEntry(BaseModel):
    date: date
    family_member: int
    weight: Optional[float] = None
    bmr: Optional[int] = None
    calories_burned: Optional[int] = None
    food_item: Optional[str] = None
    food_calories: Optional[int] = None

    @validator('family_member')
    def validate_family_member(cls, v):
        if not is_valid_family_member_id(v):
            raise ValueError('Invalid family member ID')
        return v
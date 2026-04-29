from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class AlertBase(BaseModel):
    ticker: str
    type: str
    value: float
    note: Optional[str] = None
    channels: List[str] = ["app"]

class AlertCreate(AlertBase):
    pass

class AlertUpdate(BaseModel):
    active: Optional[bool] = None
    triggered: Optional[bool] = None
    note: Optional[str] = None
    channels: Optional[List[str]] = None

class AlertSchema(AlertBase):
    id: str
    active: bool
    triggered: bool
    created_at: datetime
    triggered_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AlertStats(BaseModel):
    total: int
    active: int
    triggered: int
    inactive: int

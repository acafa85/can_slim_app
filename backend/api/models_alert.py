from sqlalchemy import Column, String, Float, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.sql import func
from backend.api.database import Base

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, index=True)
    ticker = Column(String, index=True)
    type = Column(String) # price_above, price_below, percent_change, rsi_above, rsi_below
    value = Column(Float)
    condition_data = Column(JSON, nullable=True) # For complex conditions
    active = Column(Boolean, default=True)
    triggered = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    triggered_at = Column(DateTime(timezone=True), nullable=True)
    note = Column(String, nullable=True)
    channels = Column(JSON, default=lambda: ["app"]) # app, email, sms
    user_id = Column(String, default="default_user") # Placeholder for future auth

class AlertHistory(Base):
    __tablename__ = "alert_history"

    id = Column(String, primary_key=True, index=True)
    alert_id = Column(String, ForeignKey("alerts.id"))
    ticker = Column(String)
    trigger_value = Column(Float)
    triggered_at = Column(DateTime(timezone=True), server_default=func.now())
    message = Column(String)

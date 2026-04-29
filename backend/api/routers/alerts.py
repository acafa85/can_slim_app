from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from uuid import uuid4
from datetime import datetime

from backend.api.database import get_db
from backend.api.models_alert import Alert, AlertHistory
from backend.api.schemas_alert import AlertSchema, AlertCreate, AlertUpdate, AlertStats

router = APIRouter()

@router.get("/", response_model=List[AlertSchema])
def get_alerts(db: Session = Depends(get_db)):
    return db.query(Alert).order_by(Alert.created_at.desc()).all()

@router.post("/", response_model=AlertSchema)
def create_alert(alert_in: AlertCreate, db: Session = Depends(get_db)):
    new_alert = Alert(
        id=str(uuid4()),
        ticker=alert_in.ticker.upper(),
        type=alert_in.type,
        value=alert_in.value,
        note=alert_in.note,
        channels=alert_in.channels,
        active=True,
        triggered=False,
        created_at=datetime.now()
    )
    db.add(new_alert)
    db.commit()
    db.refresh(new_alert)
    return new_alert

@router.patch("/{alert_id}", response_model=AlertSchema)
def update_alert(alert_id: str, alert_in: AlertUpdate, db: Session = Depends(get_db)):
    db_alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not db_alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    
    update_data = alert_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_alert, key, value)
    
    if "triggered" in update_data and update_data["triggered"] == False:
        db_alert.triggered_at = None

    db.commit()
    db.refresh(db_alert)
    return db_alert

@router.delete("/{alert_id}")
def delete_alert(alert_id: str, db: Session = Depends(get_db)):
    db_alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not db_alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    
    db.delete(db_alert)
    db.commit()
    return {"status": "success"}

@router.get("/stats", response_model=AlertStats)
def get_alert_stats(db: Session = Depends(get_db)):
    total = db.query(Alert).count()
    active = db.query(Alert).filter(Alert.active == True, Alert.triggered == False).count()
    triggered = db.query(Alert).filter(Alert.triggered == True).count()
    inactive = db.query(Alert).filter(Alert.active == False).count()
    return {
        "total": total,
        "active": active,
        "triggered": triggered,
        "inactive": inactive
    }

@router.get("/history")
def get_alert_history(limit: int = 20, db: Session = Depends(get_db)):
    return db.query(AlertHistory).order_by(AlertHistory.triggered_at.desc()).limit(limit).all()

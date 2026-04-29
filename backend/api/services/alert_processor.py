import asyncio
import logging
from datetime import datetime
from uuid import uuid4
from sqlalchemy.orm import Session
from backend.api.database import SessionLocal, engine, Base
from backend.api.models_alert import Alert, AlertHistory
from backend.api.cache_warmer import get_all_realtime_prices

logger = logging.getLogger(__name__)

# Initialize DB tables
Base.metadata.create_all(bind=engine)

async def alert_processor_loop():
    """
    Background task that checks active alerts against realtime prices.
    Runs every 10 seconds.
    """
    logger.info("🚀 Alert Processor started")
    while True:
        try:
            # 1. Get all realtime prices from cache
            prices = get_all_realtime_prices()
            if not prices:
                await asyncio.sleep(10)
                continue

            # 2. Get active alerts from DB
            if not isinstance(prices, dict):
                logger.error(f"Critical: prices is NOT a dict, it is {type(prices)}: {prices}")
                await asyncio.sleep(10)
                continue

            with SessionLocal() as db:
                active_alerts = db.query(Alert).filter(Alert.active == True, Alert.triggered == False).all()

                for alert in active_alerts:
                    ticker = alert.ticker.upper()
                    if ticker not in prices:
                        continue

                    current_price = prices[ticker]
                    if not isinstance(current_price, (int, float)):
                        logger.warning(f"Skipping alert for {ticker}: price is {type(current_price)}")
                        continue
                        
                    triggered = False
                    
                    if alert.type == "price_above" and current_price >= alert.value:
                        triggered = True
                    elif alert.type == "price_below" and current_price <= alert.value:
                        triggered = True
                    # Add more types here (percent_change, RSI, etc.)

                    if triggered:
                        logger.info(f"🔔 ALERT TRIGGERED: {ticker} at {current_price} (Target: {alert.value} {alert.type})")
                        
                        # Update alert status
                        alert.triggered = True
                        alert.triggered_at = datetime.now()
                        
                        # Create history record
                        history = AlertHistory(
                            id=str(uuid4()),
                            alert_id=alert.id,
                            ticker=ticker,
                            trigger_value=current_price,
                            message=f"{ticker} alcanzó {current_price} ({alert.type})"
                        )
                        db.add(history)
                        
                        # Placeholder for multi-channel notification (Email, SMS, etc.)
                        # await notify_user(alert, current_price)

                db.commit()

        except Exception as e:
            logger.error(f"Error in alert_processor_loop: {e}")
        
        await asyncio.sleep(10)

_processor_task = None

async def start_alert_processor():
    global _processor_task
    _processor_task = asyncio.create_task(alert_processor_loop())

async def stop_alert_processor():
    global _processor_task
    if _processor_task:
        _processor_task.cancel()
        try:
            await _processor_task
        except asyncio.CancelledError:
            pass
        _processor_task = None

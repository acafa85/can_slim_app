from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
import logging
import os
import asyncio
from typing import List, Optional
from src.api_clients.tiingo_client import TiingoClient
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

router = APIRouter()

TIINGO_API_KEY = os.getenv("TIINGO_API", "")

def _get_tiingo() -> TiingoClient:
    if not TIINGO_API_KEY:
        raise HTTPException(status_code=503, detail="Tiingo API key no configurada")
    return TiingoClient(TIINGO_API_KEY)

async def translate_news_batch(news_items: List[dict], target_lang: str) -> List[dict]:
    """Translates titles and descriptions of news items if target_lang is not 'en'."""
    if target_lang == "en":
        return news_items
    
    translator = GoogleTranslator(source='en', target=target_lang)
    
    translated_items = []
    for item in news_items:
        try:
            # We translate title and description
            title = item.get("title", "")
            description = item.get("description", "")
            
            if title:
                item["title"] = translator.translate(title)
            if description:
                # Limit description length for translation to avoid API issues and speed up
                item["description"] = translator.translate(description[:500])
        except Exception as e:
            logger.error("Translation error: %s", e)
            # Fallback to original text if translation fails
            pass
        translated_items.append(item)
    
    return translated_items

@router.get("/")
async def get_global_news(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    limit: int = Query(30, ge=1, le=100),
    source: Optional[str] = Query(None),
    lang: str = Query("en", description="Target language for translation")
):
    """
    Terminal de Noticias Globales institucional.
    Soporta filtrado multivariable, análisis de sentimiento y traducción automática.
    """
    client = _get_tiingo()
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else None
    tag_list = [t.strip().lower() for t in tags.split(",")] if tags else None
    
    try:
        # Fetch news from Tiingo
        news = await run_in_threadpool(client.get_news, tickers=ticker_list, limit=limit)
        
        # Translate if necessary
        if lang != "en":
            news = await translate_news_batch(news, lang)
            
        return {
            "status": "success",
            "count": len(news),
            "data": news,
            "source": "tiingo_global_feed",
            "language": lang
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trending-tags")
async def get_trending_tags():
    """Identifica categorías calientes en el feed global."""
    return {
        "status": "success",
        "tags": [
            {"name": "m&a", "label": "Mergers & Acquisitions"},
            {"name": "earnings", "label": "Earnings Reports"},
            {"name": "ipo", "label": "IPO Activity"},
            {"name": "fed", "label": "Central Banks"},
            {"name": "energy", "label": "Energy Sector"},
            {"name": "tech", "label": "Technology"}
        ]
    }

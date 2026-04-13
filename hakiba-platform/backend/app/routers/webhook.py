from fastapi import APIRouter, Request
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


@router.post("/canva")
async def canva_webhook(request: Request):
    body = await request.json()
    logger.info("Canva webhook received: %s", body)
    return {"status": "received"}


@router.post("/instagram")
async def instagram_webhook(request: Request):
    body = await request.json()
    logger.info("Instagram webhook received: %s", body)
    return {"status": "received"}

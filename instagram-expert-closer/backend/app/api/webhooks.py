from fastapi import APIRouter, Request, HTTPException
from aiogram.types import Update
from app.telegram_bot.bot import bot, dp
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/telegram")
async def telegram_webhook(request: Request):
    """Webhook для Telegram бота"""
    
    try:
        data = await request.json()
        update = Update.model_validate(data)
        
        # Передаем обновление в диспетчер
        await dp.feed_update(bot, update)
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/telegram/set-webhook")
async def set_telegram_webhook(url: str):
    """Установить webhook для Telegram бота"""
    
    webhook_url = f"{url}/api/webhooks/telegram"
    
    try:
        await bot.set_webhook(webhook_url)
        return {"status": "webhook set", "url": webhook_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/telegram/delete-webhook")
async def delete_telegram_webhook():
    """Удалить webhook"""
    
    try:
        await bot.delete_webhook()
        return {"status": "webhook deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/payment/notification")
async def payment_notification(request: Request):
    """Webhook для уведомлений об оплате (если будет интеграция с платежной системой)"""
    
    data = await request.json()
    logger.info(f"Payment notification received: {data}")
    
    # Здесь будет логика обработки webhook от платежной системы
    # Пока возвращаем OK
    
    return {"status": "received"}
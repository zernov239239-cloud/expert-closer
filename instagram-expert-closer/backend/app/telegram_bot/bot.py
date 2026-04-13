from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from app.settings import settings
from app.core.redis_client import redis_client
import logging

logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(
    token=settings.TELEGRAM_BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

# Хранилище состояний
storage = RedisStorage(redis_client) if redis_client else MemoryStorage()

# Диспетчер
dp = Dispatcher(storage=storage)

async def start_bot():
    """Запуск бота"""
    logger.info("Starting Telegram bot...")
    
    # Импортируем хендлеры
    from app.telegram_bot.handlers import admin, callbacks, payments, dialogs
    
    # Регистрируем роутеры
    dp.include_router(admin.router)
    dp.include_router(callbacks.router)
    dp.include_router(payments.router)
    dp.include_router(dialogs.router)
    
    # Устанавливаем команды
    await bot.set_my_commands([
        types.BotCommand(command="start", description="Главное меню"),
        types.BotCommand(command="stats", description="Статистика"),
        types.BotCommand(command="calls_today", description="Созвоны на сегодня"),
        types.BotCommand(command="pending", description="Ожидают оплату"),
        types.BotCommand(command="add_slot", description="Добавить слот"),
        types.BotCommand(command="close", description="Закрыть сделку (+)"),
        types.BotCommand(command="lost", description="Проиграно (-)"),
        types.BotCommand(command="blacklist", description="В черный список"),
    ])
    
    logger.info("Telegram bot started")
    
    # Запускаем поллинг
    await dp.start_polling(bot)
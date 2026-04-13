from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.settings import settings
from app.core.database import engine, Base
from app.api import experts, parsing, stats, webhooks
from app.telegram_bot.bot import start_bot, bot, dp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Expert Closer system...")
    
    # Создаем таблицы в БД
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Запускаем Telegram бота в фоне
    import asyncio
    asyncio.create_task(start_bot())
    
    # Инициализируем Google Sheets если нужно
    from app.services.sheets.client import sheets_client
    if not sheets_client.spreadsheet_id:
        logger.info("Creating new Google Spreadsheet...")
        spreadsheet_id = sheets_client.create_spreadsheet()
        logger.info(f"Created spreadsheet: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")
    
    logger.info("System started successfully!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await bot.session.close()

app = FastAPI(
    title="Expert Closer API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(experts.router, prefix="/api/experts", tags=["experts"])
app.include_router(parsing.router, prefix="/api/parsing", tags=["parsing"])
app.include_router(stats.router, prefix="/api/stats", tags=["stats"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])

@app.get("/")
async def root():
    return {
        "name": "Expert Closer API",
        "version": "1.0.0",
        "status": "running",
        "spreadsheet_id": settings.GOOGLE_SHEETS_SPREADSHEET_ID
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
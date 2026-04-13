from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import List, Optional
import json

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = Field(default="postgresql://expert_closer:expert_closer_2024@postgres:5432/expert_closer")
    REDIS_URL: str = Field(default="redis://:expert_redis_2024@redis:6379/0")
    
    # Telegram
    TELEGRAM_BOT_TOKEN: str = Field(...)
    TELEGRAM_ADMIN_ID: int = Field(...)
    
    # DeepSeek API
    DEEPSEEK_API_KEY: Optional[str] = Field(default=None)
    DEEPSEEK_BASE_URL: str = Field(default="https://api.deepseek.com/v1")
    
    # Google Sheets
    GOOGLE_SHEETS_CREDENTIALS: str = Field(default="/app/credentials/google_credentials.json")
    GOOGLE_SHEETS_SPREADSHEET_ID: Optional[str] = Field(default=None)
    
    # Instagram Accounts
    INSTAGRAM_ACCOUNTS: str = Field(default="[]")
    
    @property
    def instagram_accounts_list(self) -> List[dict]:
        return json.loads(self.INSTAGRAM_ACCOUNTS)
    
    # Payment
    TINKOFF_CARD: str = Field(default="2200702124480521")
    TINKOFF_PHONE: str = Field(default="+79516682633")
    
    # Security
    SECRET_KEY: str = Field(default="your_secret_key_change_in_production_min_32_chars")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Admin
    ADMIN_USERNAME: str = Field(default="admin")
    ADMIN_PASSWORD: str = Field(default="admin_2024_secure")
    
    # Limits
    MAX_EXPERTS_PER_DAY: int = Field(default=300)
    MAX_MESSAGES_PER_ACCOUNT: int = Field(default=50)
    RATE_LIMIT_SECONDS: int = Field(default=30)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
import redis.asyncio as redis
from app.settings import settings

redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True
)

class RedisKeys:
    # Queues
    PARSE_QUEUE = "parse_queue"
    OUTREACH_QUEUE = "outreach_queue"
    ANALYTICS_QUEUE = "analytics_queue"
    
    # Locks
    ACCOUNT_LOCK_PREFIX = "account_lock:"
    
    # Rate limits
    RATE_LIMIT_PREFIX = "rate_limit:"
    
    # Cache
    NICHE_CACHE = "niches"
    TEMPLATE_CACHE = "templates"
    
    @classmethod
    def account_lock(cls, account_id: int) -> str:
        return f"{cls.ACCOUNT_LOCK_PREFIX}{account_id}"
    
    @classmethod
    def rate_limit(cls, account_id: int, action: str) -> str:
        return f"{cls.RATE_LIMIT_PREFIX}{account_id}:{action}"
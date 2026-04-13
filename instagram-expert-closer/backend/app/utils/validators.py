import re

def validate_instagram_username(username: str) -> bool:
    """Проверяет валидность Instagram username"""
    
    if not username:
        return False
    
    # Instagram username: буквы, цифры, точка, подчеркивание, длина 1-30
    pattern = r'^[a-zA-Z0-9._]{1,30}$'
    
    # Не может начинаться или заканчиваться точкой
    if username.startswith('.') or username.endswith('.'):
        return False
    
    # Не может содержать две точки подряд
    if '..' in username:
        return False
    
    return bool(re.match(pattern, username))

def validate_telegram_username(username: str) -> bool:
    """Проверяет валидность Telegram username"""
    
    if not username:
        return False
    
    pattern = r'^[a-zA-Z0-9_]{5,32}$'
    return bool(re.match(pattern, username))
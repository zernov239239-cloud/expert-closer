from typing import List, Any, Iterator
import re

def parse_number(num_str: str) -> int:
    """Парсит число с суффиксами K, M, B"""
    
    if not num_str:
        return 0
    
    num_str = str(num_str).upper().strip().replace(',', '.').replace(' ', '')
    
    multipliers = {
        'K': 1000,
        'M': 1000000,
        'B': 1000000000
    }
    
    for suffix, multiplier in multipliers.items():
        if suffix in num_str:
            num_str = num_str.replace(suffix, '')
            return int(float(num_str) * multiplier)
    
    try:
        return int(float(num_str))
    except ValueError:
        # Пробуем извлечь число из строки
        match = re.search(r'[\d.]+', num_str)
        if match:
            return int(float(match.group()))
        return 0

def chunks(lst: List[Any], n: int) -> Iterator[List[Any]]:
    """Разбивает список на чанки размером n"""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def truncate_string(text: str, max_length: int = 100) -> str:
    """Обрезает строку до максимальной длины"""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

def extract_hashtags(text: str) -> List[str]:
    """Извлекает хэштеги из текста"""
    if not text:
        return []
    pattern = r'#([a-zA-Z0-9_]+)'
    return re.findall(pattern, text)

def extract_mentions(text: str) -> List[str]:
    """Извлекает упоминания из текста"""
    if not text:
        return []
    pattern = r'@([a-zA-Z0-9_.]+)'
    return re.findall(pattern, text)
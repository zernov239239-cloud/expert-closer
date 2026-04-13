"""Шаблоны офферов"""
from typing import Dict, Any

class OfferTemplates:
    """Управление шаблонами офферов"""
    
    DEFAULT_TEMPLATES = {
        'rational': {
            'subject': 'Цифры и результат',
            'template': '{name}, проанализировал твой аккаунт. У тебя {followers} подписчиков, но охваты ниже потенциала.\n\nМои запуски дают ROI 300-500%. С твоей аудиторией это +{potential_revenue} к выручке.\n\nУсловия: 50% с продаж + 15к фикс. Созвон?'
        },
        'emotional': {
            'subject': 'Признание и масштаб',
            'template': '{name}, ты крутой эксперт в {niche}! Но контент недополучает охваты.\n\nЯ помогаю масштабироваться. Мои клиенты растут в 2-3 раза.\n\n50% с продаж + 15к фикс. Давай сделаем из тебя топ-эксперта?'
        },
        'anxious': {
            'subject': 'Безопасность',
            'template': '{name}, понимаю сомнения. Я беру ВСЕ риски на себя. Работаем по договору.\n\n15к только когда убедишься в результате. Остальное — 50% с продаж.\n\nБезопасно и прозрачно. Созвон?'
        },
        'ambitious': {
            'subject': 'Скорость и прорыв',
            'template': '{name}, готов стать №1 в {niche}? У меня есть план.\n\nТвои {followers} подписчиков — спящий актив. Я делаю запуски, которые взрывают кассу.\n\n50% с продаж + 15к фикс. Погнали?'
        }
    }
    
    @classmethod
    def get_template(cls, psychotype: str) -> Dict[str, str]:
        """Получить шаблон по психотипу"""
        return cls.DEFAULT_TEMPLATES.get(psychotype, cls.DEFAULT_TEMPLATES['rational'])
    
    @classmethod
    def get_all(cls) -> Dict[str, Any]:
        """Получить все шаблоны"""
        return cls.DEFAULT
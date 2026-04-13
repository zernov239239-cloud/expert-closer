"""Генератор хуков для Reels"""
import random
from typing import List, Dict, Any

class HookGenerator:
    """Генератор вирусных хуков"""
    
    def __init__(self):
        self.hook_templates = {
            'эксперт': [
                "Почему 90% экспертов в {niche} теряют деньги",
                "3 ошибки, которые убивают твои охваты в {niche}",
                "Как я вырос с 0 до {followers} подписчиков за 3 месяца",
                "Секрет успешных экспертов {niche}, о котором молчат"
            ],
            'проблема': [
                "Устал от низких охватов? Вот что делать",
                "Не можешь продать свой продукт? Причина в этом",
                "Твои Reels не залетают? Исправь эти 3 ошибки",
                "Почему твой контент не продаёт — разбор"
            ],
            'лайфхак': [
                "1 простой приём, который увеличит охваты на 200%",
                "Как снимать вирусные Reels без монтажа",
                "Секретная фишка Instagram для {niche}",
                "Делай это перед публикацией — и охваты взлетят"
            ],
            'тренд': [
                "Что будет с {niche} в 2025 году",
                "Новый алгоритм Instagram: как адаптироваться",
                "Тренды {niche}, которые взорвут рынок",
                "Это изменит {niche} навсегда"
            ],
            'результат': [
                "Как я заработал {amount} на запуске в {niche}",
                "От 0 до {followers} подписчиков: полный разбор",
                "Кейс: +{percent}% к выручке за 1 месяц",
                "Реальные цифры запуска в {niche}"
            ]
        }
        
        self.structures = {
            'быстрый совет': "0-3с: хук → 3-10с: проблема → 10-15с: решение → 15-20с: CTA",
            'история': "0-5с: интрига → 5-15с: развитие → 15-25с: кульминация → 25-30с: вывод",
            'разбор': "0-3с: что разбираем → 3-12с: ошибки → 12-20с: исправление → 20-25с: CTA",
            'туториал': "0-3с: результат → 3-20с: шаги → 20-25с: фишка → 25-30с: CTA"
        }
    
    def generate_hooks(
        self, 
        niche: str, 
        followers: int, 
        content_gaps: List[str],
        count: int = 20
    ) -> List[Dict[str, str]]:
        """Генерация хуков"""
        hooks = []
        
        # Заменяем плейсхолдеры
        niche_short = niche.split()[0] if niche else "вашей нише"
        
        for category, templates in self.hook_templates.items():
            for template in templates[:4]:  # Берем по 4 из каждой категории
                hook_text = template.format(
                    niche=niche_short,
                    followers=self._format_number(followers),
                    amount=self._format_number(followers * 100),
                    percent=random.choice([30, 50, 100, 200])
                )
                
                structure_type = random.choice(list(self.structures.keys()))
                
                hooks.append({
                    'hook': hook_text,
                    'structure': self.structures[structure_type],
                    'category': category,
                    'why_viral': self._get_viral_reason(category)
                })
                
                if len(hooks) >= count:
                    break
            
            if len(hooks) >= count:
                break
        
        # Дополняем с учетом контент-гэпов
        for gap in content_gaps[:5]:
            if len(hooks) < count:
                hooks.append({
                    'hook': f"Как исправить: {gap[:50]}...",
                    'structure': self.structures['разбор'],
                    'category': 'проблема',
                    'why_viral': 'Решает конкретную боль аудитории'
                })
        
        return hooks[:count]
    
    def _format_number(self, num: int) -> str:
        """Форматирование числа"""
        if num >= 1000000:
            return f"{num//1000000}М"
        elif num >= 1000:
            return f"{num//1000}К"
        return str(num)
    
    def _get_viral_reason(self, category: str) -> str:
        """Причина виральности"""
        reasons = {
            'эксперт': 'Экспертное мнение вызывает доверие и желание сохранить',
            'проблема': 'Цепляет боль аудитории, люди хотят решение',
            'лайфхак': 'Полезная информация = сохранения и репосты',
            'тренд': 'Люди хотят быть в курсе новостей ниши',
            'результат': 'Социальное доказательство работает безотказно'
        }
        return reasons.get(category, 'Цепляющий хук привлекает внимание')
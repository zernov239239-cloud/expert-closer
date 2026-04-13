"""Генератор офферов"""
import json
import os
import random
from typing import Optional

class OfferGenerator:
    """Генератор персонализированных офферов"""
    
    def __init__(self):
        self.templates = self._load_templates()
    
    def _load_templates(self) -> dict:
        """Загрузка шаблонов"""
        path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'offer_templates.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('templates', {})
        except:
            return {}
    
    def generate(
        self,
        name: str,
        niche: str,
        followers: int,
        psychotype: str,
        pain_points: list = None
    ) -> str:
        """Генерация оффера"""
        
        template = self.templates.get(psychotype, self.templates.get('rational', {}))
        template_text = template.get('template', self._default_template())
        
        # Расчет потенциальной выручки
        potential = followers * 100 if followers else 500000
        
        # Замена плейсхолдеров
        offer = template_text.format(
            name=name or "эксперт",
            niche=niche or "вашей нише",
            followers=self._format_number(followers),
            potential_revenue=self._format_number(potential)
        )
        
        # Добавляем упоминание болей
        if pain_points:
            offer = offer.replace('{pain_points}', ', '.join(pain_points[:2]))
        else:
            offer = offer.replace('{pain_points}', 'низкие охваты, мало продаж')
        
        return offer
    
    def _format_number(self, num: int) -> str:
        """Форматирование числа"""
        if num >= 1000000:
            return f"{num//1000000} млн"
        elif num >= 1000:
            return f"{num//1000} тыс"
        return str(num)
    
    def _default_template(self) -> str:
        return "{name}, проанализировал твой аккаунт. Вижу потенциал роста. 50% с продаж + 15к фикс. Созвон?"
"""Обработчик возражений"""
import json
import os
import random
from typing import Dict, Optional

class ObjectionHandler:
    """Обработка возражений экспертов"""
    
    def __init__(self):
        self.answers = self._load_answers()
    
    def _load_answers(self) -> Dict:
        """Загрузка ответов на возражения"""
        path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'objection_answers.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return self._default_answers()
    
    def _default_answers(self) -> Dict:
        return {
            'price': [
                "Давай посчитаем: с твоей аудиторией даже 1% конверсия — это уже окупает 15к. Я беру риски на себя.",
                "15к — инвестиция, которая возвращается с первых продаж. Плюс я делаю всю работу."
            ],
            'time': [
                "Я на это и нужен — ты экономишь время. 15 минут на созвон, остальное — я.",
                "Времени нет у всех. Поэтому я беру операционку на себя."
            ],
            'trust': [
                "Давай на созвоне покажу кейсы и отзывы. Работаю по договору.",
                "Могу дать контакты клиентов — они подтвердят результат."
            ]
        }
    
    def handle(self, objection_type: str, context: Dict = None) -> str:
        """Обработать возражение"""
        answers = self.answers.get(objection_type, ["Давай созвонимся и обсудим детально?"])
        answer = random.choice(answers)
        
        if context:
            for key, value in context.items():
                answer = answer.replace(f'{{{key}}}', str(value))
        
        return answer
    
    def classify_objection(self, message: str) -> str:
        """Классифицировать возражение"""
        msg_lower = message.lower()
        
        if any(w in msg_lower for w in ['дорого', 'цена', 'деньги', 'платить']):
            return 'price'
        elif any(w in msg_lower for w in ['время', 'занят', 'некогда']):
            return 'time'
        elif any(w in msg_lower for w in ['обман', 'доверие', 'гарант']):
            return 'trust'
        elif any(w in msg_lower for w in ['опыт', 'кейс', 'результат']):
            return 'experience'
        else:
            return 'unknown'
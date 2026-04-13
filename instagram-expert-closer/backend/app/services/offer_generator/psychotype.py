"""Определение психотипа эксперта"""
import json
import os
from typing import Dict, List

class PsychotypeDetector:
    """Детектор психотипа на основе текста"""
    
    def __init__(self):
        self.keywords = self._load_keywords()
    
    def _load_keywords(self) -> Dict:
        """Загрузка ключевых слов"""
        path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'psychotype_keywords.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {
                'rational': {'keywords': ['цифры', 'результат', 'roi'], 'weight': 1.0},
                'emotional': {'keywords': ['признание', 'миссия'], 'weight': 1.0},
                'anxious': {'keywords': ['стабильность', 'гарантия'], 'weight': 1.0},
                'ambitious': {'keywords': ['лидер', 'прорыв'], 'weight': 1.0}
            }
    
    def detect(self, bio: str, posts_text: str = "") -> str:
        """Определение психотипа"""
        text = (bio + " " + posts_text).lower()
        
        scores = {}
        for ptype, data in self.keywords.items():
            score = 0
            for keyword in data.get('keywords', []):
                if keyword in text:
                    score += 1
            scores[ptype] = score * data.get('weight', 1.0)
        
        if max(scores.values()) == 0:
            return 'rational'
        
        return max(scores, key=scores.get)
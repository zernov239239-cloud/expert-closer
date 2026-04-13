"""Анализ Telegram каналов"""
import re
from typing import Dict, Any, List, Optional

class TelegramAnalyzer:
    """Анализатор Telegram каналов"""
    
    def analyze_channel(self, channel_info: Dict[str, Any]) -> Dict[str, Any]:
        """Анализ канала"""
        analysis = {
            'has_sales': False,
            'sales_signals': [],
            'content_type': 'unknown',
            'estimated_views_per_post': 0,
            'engagement_estimate': 0,
            'monetization_potential': 0
        }
        
        description = channel_info.get('description', '').lower()
        subscribers = channel_info.get('subscribers', 0)
        
        # Поиск признаков продаж
        sales_keywords = {
            'курс': 10, 'обучение': 8, 'наставничество': 10,
            'вебинар': 7, 'интенсив': 7, 'консультация': 8,
            'клуб': 6, 'закрытый': 8, 'платный': 9,
            'подписка': 7, 'доступ': 6
        }
        
        sales_score = 0
        for keyword, weight in sales_keywords.items():
            if keyword in description:
                analysis['sales_signals'].append({
                    'type': 'keyword',
                    'text': keyword,
                    'confidence': weight / 10
                })
                sales_score += weight
        
        if sales_score >= 15:
            analysis['has_sales'] = True
            analysis['monetization_potential'] = min(100, sales_score * 2)
        
        # Оценка просмотров
        if subscribers > 0:
            analysis['estimated_views_per_post'] = int(subscribers * 0.15)
            analysis['engagement_estimate'] = int(subscribers * 0.03)
        
        # Тип контента
        if 'новости' in description or 'news' in description:
            analysis['content_type'] = 'news'
        elif any(k in description for k in ['курс', 'обучение', 'вебинар']):
            analysis['content_type'] = 'education'
        elif 'блог' in description or 'blog' in description:
            analysis['content_type'] = 'blog'
        else:
            analysis['content_type'] = 'personal'
        
        return analysis
    
    def estimate_daily_views(self, subscribers: int, has_sales: bool = False) -> int:
        """Оценка дневных просмотров"""
        base_rate = 0.20 if has_sales else 0.12
        return int(subscribers * base_rate)
    
    def detect_sales_signals(self, text: str) -> List[Dict[str, Any]]:
        """Поиск сигналов продаж в тексте"""
        signals = []
        
        patterns = {
            'price_mention': r'\d+[\d\s]*[₽$€]',
            'course_link': r'(?:курс|course|обучение).*?(?:https?://\S+)',
            'consultation': r'(?:запись|консультация|разбор)',
            'closed_channel': r'(?:закрытый|приватный|private)\s+(?:канал|channel)'
        }
        
        text_lower = text.lower()
        
        for signal_type, pattern in patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                signals.append({
                    'type': signal_type,
                    'confidence': 0.8
                })
        
        return signals
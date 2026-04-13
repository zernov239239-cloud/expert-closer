import re
import asyncio
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)

class TelegramFinder:
    """Поиск и анализ Telegram каналов"""
    
    def __init__(self):
        self.client = None
        self.patterns = [
            # Прямые ссылки
            r'(?:https?://)?(?:t\.me|telegram\.me)/([a-zA-Z0-9_]+)',
            # Упоминания с @
            r'(?:^|\s)@([a-zA-Z0-9_]+)(?:\s|$).*?(?:telegram|tg)',
            # Просто @username рядом с telegram
            r'telegram[:\s]*@?([a-zA-Z0-9_]+)',
            # tg: username
            r'tg[:\s]+@?([a-zA-Z0-9_]+)',
            # Ссылки в био
            r'([a-zA-Z0-9_]+)\s*\(?(?:telegram|tg)\)?',
        ]
    
    async def _init_client(self):
        """Инициализация HTTP клиента"""
        if self.client is None:
            import httpx
            self.client = httpx.AsyncClient(
                timeout=30.0,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                }
            )
    
    async def find_in_profile(self, expert: Any) -> List[Dict[str, Any]]:
        """Ищет Telegram в профиле эксперта"""
        
        found_links = []
        
        # Ищем в био Instagram
        if expert.instagram_bio:
            links = self._extract_from_text(expert.instagram_bio)
            for link in links:
                link['source'] = 'instagram_bio'
                link['confidence'] = self._calculate_confidence(link, 'bio')
                found_links.append(link)
        
        # Ищем в website
        if expert.instagram_website:
            links = self._extract_from_text(expert.instagram_website)
            for link in links:
                link['source'] = 'instagram_website'
                link['confidence'] = self._calculate_confidence(link, 'website')
                found_links.append(link)
        
        # Ищем в постах если есть
        if expert.instagram_top_posts:
            for post in expert.instagram_top_posts[:5]:
                caption = post.get('caption', '')
                if caption:
                    links = self._extract_from_text(caption)
                    for link in links:
                        link['source'] = 'post_caption'
                        link['confidence'] = self._calculate_confidence(link, 'post') * 0.7
                        found_links.append(link)
        
        # Убираем дубликаты
        unique_links = {}
        for link in found_links:
            username = link['username']
            if username not in unique_links or link['confidence'] > unique_links[username]['confidence']:
                unique_links[username] = link
        
        result = list(unique_links.values())
        result.sort(key=lambda x: x['confidence'], reverse=True)
        
        return result
    
    def _extract_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Извлекает Telegram username из текста"""
        
        if not text:
            return []
        
        text_lower = text.lower()
        found = []
        
        for pattern in self.patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                
                # Фильтруем явно не Telegram username
                if match and len(match) >= 5 and not self._is_false_positive(match):
                    found.append({
                        'username': match,
                        'url': f'https://t.me/{match}',
                        'type': 'channel',
                        'raw_match': match
                    })
        
        return found
    
    def _is_false_positive(self, username: str) -> bool:
        """Проверяет, не является ли это ложным срабатыванием"""
        false_positives = [
            'instagram', 'facebook', 'youtube', 'tiktok', 'twitter',
            'whatsapp', 'viber', 'vk', 'ok', 'pinterest', 'linkedin',
            'gmail', 'mail', 'email', 'www', 'http', 'https'
        ]
        
        username_lower = username.lower()
        return any(fp in username_lower for fp in false_positives)
    
    def _calculate_confidence(self, link: Dict, source_type: str) -> float:
        """Рассчитывает уверенность, что это реальный Telegram канал"""
        
        base_confidence = 0.5
        
        # Бонусы в зависимости от источника
        if source_type == 'website':
            base_confidence = 0.9
        elif source_type == 'bio':
            base_confidence = 0.8
        elif source_type == 'post':
            base_confidence = 0.6
        
        # Проверяем контекст
        username = link['username']
        
        # Если username содержит ключевые слова
        business_keywords = ['club', 'channel', 'blog', 'expert', 'pro', 'official', 'tv']
        if any(kw in username.lower() for kw in business_keywords):
            base_confidence += 0.1
        
        # Слишком короткий username - меньше доверия
        if len(username) < 5:
            base_confidence -= 0.1
        
        return min(1.0, max(0.0, base_confidence))
    
    async def get_channel_info(self, username: str) -> Optional[Dict[str, Any]]:
        """Получает информацию о Telegram канале"""
        
        await self._init_client()
        
        try:
            # Пробуем получить через t.me
            url = f'https://t.me/{username}'
            response = await self.client.get(url)
            
            if response.status_code != 200:
                return None
            
            html = response.text
            
            channel_info = {
                'username': username,
                'url': url,
                'has_sales': False,
                'sales_signals': []
            }
            
            # Парсим HTML
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Ищем описание канала
            desc_meta = soup.find('meta', property='og:description')
            if desc_meta:
                description = desc_meta.get('content', '')
                channel_info['description'] = description
                
                # Анализируем на признаки продаж
                sales_keywords = [
                    'курс', 'обучение', 'наставничество', 'коуч', 'ментор',
                    'разбор', 'консультация', 'вебинар', 'интенсив', 'марафон',
                    'запуск', 'продюсер', 'наставник', 'клуб', 'сообщество',
                    'подписка', 'закрытый канал', 'pay', 'buy', 'price', 'стоимость'
                ]
                
                description_lower = description.lower()
                
                for keyword in sales_keywords:
                    if keyword in description_lower:
                        channel_info['has_sales'] = True
                        channel_info['sales_signals'].append({
                            'type': 'keyword',
                            'text': keyword,
                            'confidence': 0.8
                        })
                
                # Ищем признаки платного контента
                paid_keywords = ['закрытый', 'платный', 'подписка', 'доступ', 'paywall']
                for keyword in paid_keywords:
                    if keyword in description_lower:
                        channel_info['sales_signals'].append({
                            'type': 'paid_content',
                            'text': keyword,
                            'confidence': 0.9
                        })
            
            # Ищем количество подписчиков
            subscribers_meta = soup.find('meta', property='og:title')
            if subscribers_meta:
                title = subscribers_meta.get('content', '')
                
                # Парсим число подписчиков
                import re
                match = re.search(r'(\d+[\d\s]*)\s*(?:subscribers|подписчиков)', title, re.IGNORECASE)
                if match:
                    subscribers_str = match.group(1).replace(' ', '')
                    channel_info['subscribers'] = int(subscribers_str)
            
            # Если не нашли через meta, пробуем другие методы
            if 'subscribers' not in channel_info:
                # Ищем в тексте страницы
                match = re.search(r'(\d+[\d\s,.Kk]+)\s*(?:subscribers|подписчиков)', html, re.IGNORECASE)
                if match:
                    subscribers_str = match.group(1).replace(' ', '').replace(',', '')
                    channel_info['subscribers'] = self._parse_number(subscribers_str)
            
            # Оцениваем дневные просмотры
            if 'subscribers' in channel_info:
                # Примерная оценка: 10-30% от подписчиков
                subscribers = channel_info['subscribers']
                channel_info['daily_views_avg'] = int(subscribers * 0.15)
                
                # Если есть продажи, корректируем
                if channel_info['has_sales']:
                    channel_info['daily_views_avg'] = int(subscribers * 0.25)
            
            # Ищем ID канала
            id_match = re.search(r'data-peer-id="(-?\d+)"', html)
            if id_match:
                channel_info['id'] = int(id_match.group(1))
            
            return channel_info
            
        except Exception as e:
            logger.error(f"Error getting channel info for {username}: {e}")
            return None
    
    def _parse_number(self, num_str: str) -> int:
        """Парсит число с суффиксами K, M"""
        num_str = num_str.upper().replace(',', '.').replace(' ', '')
        
        if 'K' in num_str:
            return int(float(num_str.replace('K', '')) * 1000)
        elif 'M' in num_str:
            return int(float(num_str.replace('M', '')) * 1000000)
        else:
            return int(float(num_str)) if '.' in num_str else int(num_str)
    
    async def close(self):
        """Закрытие клиента"""
        if self.client:
            await self.client.aclose()
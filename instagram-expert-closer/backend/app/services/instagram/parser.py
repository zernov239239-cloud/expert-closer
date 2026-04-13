import asyncio
import random
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class InstagramParser:
    """Парсер данных Instagram без авторизации (публичные данные)"""
    
    def __init__(self):
        self.client = None
    
    async def _init_client(self):
        """Инициализация HTTP клиента"""
        if self.client is None:
            import httpx
            self.client = httpx.AsyncClient(
                timeout=30.0,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json',
                    'Accept-Language': 'en-US,en;q=0.9',
                }
            )
    
    async def get_profile_info(self, username: str) -> Optional[Dict[str, Any]]:
        """Получает публичную информацию о профиле"""
        
        await self._init_client()
        
        try:
            # Используем публичный API Instagram
            url = f'https://www.instagram.com/{username}/?__a=1&__d=dis'
            
            response = await self.client.get(url)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'graphql' in data:
                    user = data['graphql']['user']
                    
                    return {
                        'user_id': user.get('id'),
                        'username': user.get('username'),
                        'full_name': user.get('full_name'),
                        'biography': user.get('biography'),
                        'follower_count': user.get('edge_followed_by', {}).get('count', 0),
                        'following_count': user.get('edge_follow', {}).get('count', 0),
                        'media_count': user.get('edge_owner_to_timeline_media', {}).get('count', 0),
                        'is_private': user.get('is_private', False),
                        'is_business': user.get('is_business_account', False),
                        'business_email': user.get('business_email'),
                        'business_phone': user.get('business_phone_number'),
                        'category': user.get('category_name'),
                        'external_url': user.get('external_url'),
                        'profile_pic_url': user.get('profile_pic_url_hd') or user.get('profile_pic_url'),
                    }
            
            # Если не получилось через API, пробуем парсить HTML
            response = await self.client.get(f'https://www.instagram.com/{username}/')
            
            if response.status_code == 200:
                return await self._parse_profile_html(response.text, username)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting profile info for {username}: {e}")
            return None
    
    async def _parse_profile_html(self, html: str, username: str) -> Dict[str, Any]:
        """Парсит HTML профиля"""
        
        from bs4 import BeautifulSoup
        import json
        import re
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Ищем JSON данные в скриптах
        scripts = soup.find_all('script', type='application/ld+json')
        
        profile_data = {
            'username': username,
            'is_private': False
        }
        
        for script in scripts:
            try:
                data = json.loads(script.string)
                if '@type' in data and data['@type'] == 'Person':
                    profile_data['full_name'] = data.get('name')
                    profile_data['biography'] = data.get('description')
                    profile_data['profile_pic_url'] = data.get('image')
                    break
            except:
                pass
        
        # Ищем данные в window._sharedData
        pattern = r'window\._sharedData = ({.*?});'
        match = re.search(pattern, html)
        
        if match:
            try:
                shared_data = json.loads(match.group(1))
                user_data = shared_data.get('entry_data', {}).get('ProfilePage', [{}])[0].get('graphql', {}).get('user', {})
                
                if user_data:
                    profile_data['user_id'] = user_data.get('id')
                    profile_data['is_private'] = user_data.get('is_private', False)
                    profile_data['follower_count'] = user_data.get('edge_followed_by', {}).get('count', 0)
                    profile_data['following_count'] = user_data.get('edge_follow', {}).get('count', 0)
                    profile_data['media_count'] = user_data.get('edge_owner_to_timeline_media', {}).get('count', 0)
                    profile_data['is_business'] = user_data.get('is_business_account', False)
                    profile_data['category'] = user_data.get('category_name')
                    profile_data['external_url'] = user_data.get('external_url')
            except:
                pass
        
        return profile_data
    
    async def get_recent_posts(self, username: str, limit: int = 12) -> List[Dict[str, Any]]:
        """Получает последние посты пользователя"""
        
        await self._init_client()
        
        posts = []
        
        try:
            url = f'https://www.instagram.com/{username}/?__a=1&__d=dis'
            response = await self.client.get(url)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'graphql' in data:
                    user = data['graphql']['user']
                    edges = user.get('edge_owner_to_timeline_media', {}).get('edges', [])
                    
                    for edge in edges[:limit]:
                        node = edge['node']
                        
                        post_data = {
                            'id': node.get('id'),
                            'shortcode': node.get('shortcode'),
                            'url': f"https://www.instagram.com/p/{node.get('shortcode')}/",
                            'timestamp': node.get('taken_at_timestamp'),
                            'caption': node.get('edge_media_to_caption', {}).get('edges', [{}])[0].get('node', {}).get('text', ''),
                            'likes': node.get('edge_media_preview_like', {}).get('count', 0),
                            'comments': node.get('edge_media_to_comment', {}).get('count', 0),
                            'is_video': node.get('is_video', False),
                            'video_views': node.get('video_view_count', 0) if node.get('is_video') else 0,
                            'thumbnail': node.get('thumbnail_src') or node.get('display_url'),
                        }
                        
                        # Расчет engagement rate
                        if post_data['likes'] > 0:
                            post_data['engagement_rate'] = (post_data['likes'] + post_data['comments']) / post_data['likes']
                        
                        # Определяем хук (первые слова)
                        caption = post_data['caption']
                        if caption:
                            words = caption.split()[:10]
                            post_data['hook_text'] = ' '.join(words) + '...' if len(words) == 10 else ' '.join(words)
                        
                        posts.append(post_data)
            
            return posts
            
        except Exception as e:
            logger.error(f"Error getting posts for {username}: {e}")
            return []
    
    async def close(self):
        """Закрытие клиента"""
        if self.client:
            await self.client.aclose()
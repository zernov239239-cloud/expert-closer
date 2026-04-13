import asyncio
import random
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class InstagramCollector:
    """Коллектор для сбора данных из Instagram"""
    
    def __init__(self, account: Any):
        self.account = account
        self.username = account.username
        self.password = account.password
        self.proxy = account.proxy
        self.client = None
        self.is_logged_in = False
        
    async def _init_client(self):
        """Инициализация клиента"""
        if self.client is None:
            from playwright.async_api import async_playwright
            
            self.playwright = await async_playwright().start()
            
            # Настройки браузера
            browser_args = [
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-dev-shm-usage',
            ]
            
            if self.proxy:
                browser_args.append(f'--proxy-server={self.proxy}')
            
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=browser_args
            )
            
            context_options = {
                'viewport': {'width': 1280, 'height': 800},
                'user_agent': self.account.user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            self.context = await self.browser.new_context(**context_options)
            
            # Загружаем куки если есть
            if self.account.cookies:
                await self.context.add_cookies(json.loads(self.account.cookies))
            
            self.page = await self.context.new_page()
            
            # Скрываем автоматизацию
            await self.page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
    
    async def login(self) -> bool:
        """Вход в Instagram"""
        if self.is_logged_in:
            return True
        
        await self._init_client()
        
        try:
            await self.page.goto('https://www.instagram.com/', wait_until='networkidle')
            
            # Проверяем, не залогинены ли уже
            if await self.page.locator('svg[aria-label="Profile"]').count() > 0:
                self.is_logged_in = True
                return True
            
            # Вводим логин и пароль
            await self.page.locator('input[name="username"]').fill(self.username)
            await self.page.locator('input[name="password"]').fill(self.password)
            await self.page.locator('button[type="submit"]').click()
            
            await asyncio.sleep(random.uniform(3, 5))
            
            # Проверяем успешность входа
            if await self.page.locator('svg[aria-label="Profile"]').count() > 0:
                self.is_logged_in = True
                
                # Сохраняем куки
                cookies = await self.context.cookies()
                self.account.cookies = json.dumps(cookies)
                
                logger.info(f"Successfully logged in as {self.username}")
                return True
            
            # Проверяем на запрос кода подтверждения
            if await self.page.locator('input[name="verificationCode"]').count() > 0:
                logger.warning(f"Verification required for {self.username}")
                return False
            
            return False
            
        except Exception as e:
            logger.error(f"Login error for {self.username}: {e}")
            return False
    
    async def parse_experts(
        self,
        source_type: str,
        source_value: str,
        max_experts: int = 100,
        niche_id: int = None
    ) -> int:
        """Парсинг экспертов из источника"""
        
        if not await self.login():
            logger.error(f"Failed to login as {self.username}")
            return 0
        
        experts_found = 0
        
        try:
            if source_type == 'influencer':
                experts_found = await self._parse_followers(source_value, max_experts, niche_id)
            elif source_type == 'hashtag':
                experts_found = await self._parse_hashtag(source_value, max_experts, niche_id)
            elif source_type == 'explore':
                experts_found = await self._parse_explore(niche_id, max_experts)
            
            # Обновляем счетчик действий
            self.account.daily_actions_count += experts_found
            
            return experts_found
            
        except Exception as e:
            logger.error(f"Parse error: {e}")
            return experts_found
    
    async def _parse_followers(self, username: str, max_experts: int, niche_id: int = None) -> int:
        """Парсинг подписчиков пользователя"""
        
        logger.info(f"Parsing followers of {username}")
        
        # Переходим в профиль
        await self.page.goto(f'https://www.instagram.com/{username}/', wait_until='networkidle')
        await asyncio.sleep(random.uniform(2, 4))
        
        # Открываем список подписчиков
        followers_link = self.page.locator(f'a[href="/{username}/followers/"]')
        if await followers_link.count() > 0:
            await followers_link.first.click()
            await asyncio.sleep(random.uniform(2, 3))
            
            # Ждем появления модального окна
            modal = self.page.locator('div[role="dialog"]')
            await modal.wait_for(state='visible')
            
            # Скроллим и собираем пользователей
            experts_found = 0
            scroll_attempts = 0
            processed_users = set()
            
            while experts_found < max_experts and scroll_attempts < 20:
                # Получаем видимых пользователей
                user_elements = await modal.locator('a[role="link"]').all()
                
                for user_el in user_elements:
                    try:
                        user_href = await user_el.get_attribute('href')
                        if user_href and '/p/' not in user_href:
                            username_found = user_href.strip('/').split('/')[0]
                            
                            if username_found and username_found not in processed_users:
                                processed_users.add(username_found)
                                
                                # Сохраняем эксперта
                                await self._save_expert(username_found, niche_id, f"followers_of_{username}")
                                experts_found += 1
                                
                                if experts_found >= max_experts:
                                    break
                    except:
                        continue
                
                # Скроллим вниз
                await modal.locator('div').last.evaluate('el => el.scrollTop = el.scrollHeight')
                await asyncio.sleep(random.uniform(2, 3))
                scroll_attempts += 1
            
            # Закрываем модальное окно
            close_btn = modal.locator('svg[aria-label="Close"]')
            if await close_btn.count() > 0:
                await close_btn.first.click()
            
            return experts_found
        
        return 0
    
    async def _parse_hashtag(self, hashtag: str, max_experts: int, niche_id: int = None) -> int:
        """Парсинг по хэштегу"""
        
        tag = hashtag.lstrip('#')
        logger.info(f"Parsing hashtag #{tag}")
        
        await self.page.goto(f'https://www.instagram.com/explore/tags/{tag}/', wait_until='networkidle')
        await asyncio.sleep(random.uniform(3, 5))
        
        experts_found = 0
        processed_users = set()
        
        # Кликаем на первый пост
        posts = self.page.locator('article a[href*="/p/"]')
        if await posts.count() > 0:
            await posts.first.click()
            await asyncio.sleep(random.uniform(2, 3))
            
            while experts_found < max_experts:
                # Получаем автора текущего поста
                post_dialog = self.page.locator('div[role="dialog"]')
                author_link = post_dialog.locator('header a[role="link"]').first
                
                if await author_link.count() > 0:
                    author_href = await author_link.get_attribute('href')
                    if author_href:
                        username = author_href.strip('/').split('/')[0]
                        
                        if username and username not in processed_users:
                            processed_users.add(username)
                            
                            # Проверяем, эксперт ли это
                            if await self._is_expert(username):
                                await self._save_expert(username, niche_id, f"hashtag_{tag}")
                                experts_found += 1
                
                # Переходим к следующему посту
                next_btn = post_dialog.locator('svg[aria-label="Next"]').first
                if await next_btn.count() > 0:
                    await next_btn.click()
                    await asyncio.sleep(random.uniform(1, 2))
                else:
                    break
                
                if experts_found >= max_experts:
                    break
        
        return experts_found
    
    async def _parse_explore(self, niche_id: int = None, max_experts: int = 100) -> int:
        """Парсинг из рекомендованного"""
        
        logger.info("Parsing explore feed")
        
        await self.page.goto('https://www.instagram.com/explore/', wait_until='networkidle')
        await asyncio.sleep(random.uniform(3, 5))
        
        experts_found = 0
        processed_users = set()
        scroll_attempts = 0
        
        while experts_found < max_experts and scroll_attempts < 30:
            # Получаем все посты
            posts = self.page.locator('article a[href*="/p/"]')
            
            for i in range(min(await posts.count(), 20)):
                try:
                    post = posts.nth(i)
                    
                    # Получаем автора из data атрибутов или из ссылки
                    post_html = await post.evaluate('el => el.outerHTML')
                    
                    # Простой парсинг username из HTML
                    import re
                    usernames = re.findall(r'@([a-zA-Z0-9_.]+)', post_html)
                    
                    for username in usernames[:1]:
                        if username and username not in processed_users:
                            processed_users.add(username)
                            
                            if await self._is_expert(username):
                                await self._save_expert(username, niche_id, "explore")
                                experts_found += 1
                                
                except Exception as e:
                    continue
            
            # Скроллим
            await self.page.evaluate('window.scrollBy(0, window.innerHeight)')
            await asyncio.sleep(random.uniform(2, 4))
            scroll_attempts += 1
        
        return experts_found
    
    async def _is_expert(self, username: str) -> bool:
        """Проверяет, является ли пользователь экспертом"""
        
        try:
            # Переходим в профиль
            response = await self.page.goto(f'https://www.instagram.com/{username}/', wait_until='networkidle')
            
            if response and response.status != 200:
                return False
            
            await asyncio.sleep(random.uniform(1, 2))
            
            # Проверяем количество подписчиков
            followers_text = await self.page.locator('a[href*="/followers/"] span').first.text_content()
            
            if followers_text:
                # Парсим число
                import re
                match = re.search(r'([\d,.]+[KMB]?)', followers_text)
                if match:
                    followers_str = match.group(1)
                    
                    # Конвертируем в число
                    multiplier = 1
                    if 'K' in followers_str:
                        multiplier = 1000
                        followers_str = followers_str.replace('K', '')
                    elif 'M' in followers_str:
                        multiplier = 1000000
                        followers_str = followers_str.replace('M', '')
                    
                    followers = int(float(followers_str.replace(',', '.')) * multiplier)
                    
                    # Эксперт если больше 1000 подписчиков
                    return followers >= 1000
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking expert {username}: {e}")
            return False
    
    async def _save_expert(self, username: str, niche_id: int, source: str):
        """Сохраняет эксперта в базу данных"""
        
        from app.core.database import async_session_factory
        from app.models.expert import Expert
        from sqlalchemy import select
        
        async with async_session_factory() as session:
            # Проверяем, существует ли уже
            existing = await session.scalar(
                select(Expert).where(Expert.instagram_username == username)
            )
            
            if existing:
                return
            
            expert = Expert(
                instagram_username=username,
                instagram_url=f"https://www.instagram.com/{username}/",
                niche_id=niche_id,
                discovered_by_source=source,
                discovered_by_account_id=self.account.id,
                funnel_status='discovered'
            )
            
            session.add(expert)
            await session.commit()
            
            logger.debug(f"Saved expert: {username}")
    
    async def get_followers(self, username: str, max_followers: int = 100) -> List[Dict]:
        """Получает список подписчиков пользователя"""
        
        if not await self.login():
            return []
        
        followers = []
        
        try:
            await self.page.goto(f'https://www.instagram.com/{username}/')
            await asyncio.sleep(2)
            
            followers_link = self.page.locator(f'a[href="/{username}/followers/"]')
            if await followers_link.count() > 0:
                await followers_link.first.click()
                await asyncio.sleep(2)
                
                modal = self.page.locator('div[role="dialog"]')
                
                scroll_attempts = 0
                while len(followers) < max_followers and scroll_attempts < 15:
                    user_elements = await modal.locator('a[role="link"]').all()
                    
                    for user_el in user_elements:
                        try:
                            user_href = await user_el.get_attribute('href')
                            if user_href and '/p/' not in user_href:
                                username_found = user_href.strip('/').split('/')[0]
                                
                                # Получаем имя
                                name_el = user_el.locator('span').first
                                full_name = await name_el.text_content() if await name_el.count() > 0 else None
                                
                                follower_data = {
                                    'username': username_found,
                                    'full_name': full_name,
                                    'url': f"https://www.instagram.com/{username_found}/"
                                }
                                
                                if follower_data not in followers:
                                    followers.append(follower_data)
                                
                                if len(followers) >= max_followers:
                                    break
                        except:
                            continue
                    
                    await modal.locator('div').last.evaluate('el => el.scrollTop = el.scrollHeight')
                    await asyncio.sleep(2)
                    scroll_attempts += 1
                
                close_btn = modal.locator('svg[aria-label="Close"]')
                if await close_btn.count() > 0:
                    await close_btn.first.click()
            
        except Exception as e:
            logger.error(f"Error getting followers: {e}")
        
        return followers[:max_followers]
    
    async def get_profile_info(self, username: str) -> Optional[Dict[str, Any]]:
        """Получает информацию о профиле"""
        
        if not await self.login():
            return None
        
        try:
            response = await self.page.goto(f'https://www.instagram.com/{username}/')
            
            if response and response.status != 200:
                return None
            
            await asyncio.sleep(2)
            
            profile_data = {}
            
            # Проверяем приватность
            private_text = await self.page.locator('h2:has-text("This Account is Private")').count()
            profile_data['is_private'] = private_text > 0
            
            # Биография
            bio_el = self.page.locator('header section div._aa_c')
            if await bio_el.count() > 0:
                profile_data['biography'] = await bio_el.text_content()
            
            # Имя
            name_el = self.page.locator('header section h1, header section span._ap3a')
            if await name_el.count() > 0:
                profile_data['full_name'] = await name_el.first.text_content()
            
            # Количество постов, подписчиков, подписок
            stats = self.page.locator('header section ul li')
            
            for i in range(min(3, await stats.count())):
                stat_text = await stats.nth(i).text_content()
                
                import re
                numbers = re.findall(r'([\d,.]+[KMB]?)', stat_text)
                
                if i == 0:
                    profile_data['media_count'] = self._parse_number(numbers[0]) if numbers else 0
                elif i == 1:
                    profile_data['follower_count'] = self._parse_number(numbers[0]) if numbers else 0
                elif i == 2:
                    profile_data['following_count'] = self._parse_number(numbers[0]) if numbers else 0
            
            # Категория
            category_el = self.page.locator('header section div._aa_c + div')
            if await category_el.count() > 0:
                profile_data['category'] = await category_el.text_content()
            
            # Сайт
            website_el = self.page.locator('header section a[href*="http"]')
            if await website_el.count() > 0:
                profile_data['external_url'] = await website_el.get_attribute('href')
            
            return profile_data
            
        except Exception as e:
            logger.error(f"Error getting profile info for {username}: {e}")
            return None
    
    def _parse_number(self, num_str: str) -> int:
        """Парсит число с суффиксами K, M"""
        num_str = num_str.upper().replace(',', '.')
        
        if 'K' in num_str:
            return int(float(num_str.replace('K', '')) * 1000)
        elif 'M' in num_str:
            return int(float(num_str.replace('M', '')) * 1000000)
        else:
            return int(float(num_str)) if '.' in num_str else int(num_str)
    
    async def close(self):
        """Закрытие соединений"""
        if hasattr(self, 'browser'):
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()
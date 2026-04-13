"""Playwright клиент для Instagram автоматизации"""
import asyncio
import json
import random
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
import logging

logger = logging.getLogger(__name__)

class PlaywrightInstagramClient:
    """Клиент Instagram на Playwright с антидетектом"""
    
    def __init__(self, username: str, password: str, proxy: Optional[str] = None):
        self.username = username
        self.password = password
        self.proxy = proxy
        
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        self.is_logged_in = False
        self.cookies = None
    
    async def start(self):
        """Запуск браузера"""
        self.playwright = await async_playwright().start()
        
        browser_args = [
            '--disable-blink-features=AutomationControlled',
            '--no-sandbox',
            '--disable-dev-shm-usage',
            '--disable-web-security',
            '--disable-features=IsolateOrigins,site-per-process',
        ]
        
        if self.proxy:
            browser_args.append(f'--proxy-server={self.proxy}')
        
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=browser_args
        )
        
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        # Загружаем куки если есть
        if self.cookies:
            await self.context.add_cookies(json.loads(self.cookies))
        
        self.page = await self.context.new_page()
        
        # Антидетект
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
        """)
        
        logger.info(f"Browser started for {self.username}")
    
    async def login(self) -> bool:
        """Вход в Instagram"""
        if self.is_logged_in:
            return True
        
        try:
            await self.page.goto('https://www.instagram.com/', wait_until='networkidle')
            await asyncio.sleep(random.uniform(2, 4))
            
            # Проверяем, не залогинены ли
            if await self.page.locator('svg[aria-label="Profile"]').count() > 0:
                self.is_logged_in = True
                return True
            
            # Ввод логина
            await self.page.locator('input[name="username"]').fill(self.username)
            await asyncio.sleep(random.uniform(1, 2))
            
            # Ввод пароля
            await self.page.locator('input[name="password"]').fill(self.password)
            await asyncio.sleep(random.uniform(1, 2))
            
            # Submit
            await self.page.locator('button[type="submit"]').click()
            await asyncio.sleep(random.uniform(3, 5))
            
            # Проверка
            if await self.page.locator('svg[aria-label="Profile"]').count() > 0:
                self.is_logged_in = True
                
                # Сохраняем куки
                cookies = await self.context.cookies()
                self.cookies = json.dumps(cookies)
                
                logger.info(f"Login successful: {self.username}")
                return True
            
            # Проверка на ошибку
            if await self.page.locator('[data-testid="login-error-message"]').count() > 0:
                error = await self.page.locator('[data-testid="login-error-message"]').text_content()
                logger.error(f"Login error for {self.username}: {error}")
                return False
            
            return False
            
        except Exception as e:
            logger.error(f"Login exception for {self.username}: {e}")
            return False
    
    async def goto_profile(self, username: str) -> bool:
        """Перейти в профиль"""
        try:
            await self.page.goto(f'https://www.instagram.com/{username}/')
            await asyncio.sleep(random.uniform(2, 3))
            
            # Проверяем, не заблокированы ли
            if await self.page.locator('h2:has-text("Sorry, this page isn\'t available")').count() > 0:
                return False
            
            return True
        except Exception as e:
            logger.error(f"Error going to profile {username}: {e}")
            return False
    
    async def get_followers_count(self) -> Optional[int]:
        """Получить количество подписчиков"""
        try:
            selector = 'a[href$="/followers/"] span'
            if await self.page.locator(selector).count() > 0:
                text = await self.page.locator(selector).first.text_content()
                return self._parse_number(text)
            return None
        except Exception as e:
            logger.error(f"Error getting followers: {e}")
            return None
    
    async def get_bio(self) -> Optional[str]:
        """Получить био"""
        try:
            selector = 'header section div._aa_c'
            if await self.page.locator(selector).count() > 0:
                return await self.page.locator(selector).text_content()
            return None
        except Exception as e:
            logger.error(f"Error getting bio: {e}")
            return None
    
    async def get_profile_info(self, username: str) -> Dict[str, Any]:
        """Получить информацию о профиле"""
        info = {'username': username}
        
        if not await self.goto_profile(username):
            return info
        
        # Проверка на приватность
        private = await self.page.locator('h2:has-text("This Account is Private")').count()
        info['is_private'] = private > 0
        
        if info['is_private']:
            return info
        
        # Подписчики
        followers = await self.get_followers_count()
        if followers:
            info['followers'] = followers
        
        # Био
        bio = await self.get_bio()
        if bio:
            info['bio'] = bio
        
        # Имя
        name_selector = 'header section h1, header section span._ap3a'
        if await self.page.locator(name_selector).count() > 0:
            info['full_name'] = await self.page.locator(name_selector).first.text_content()
        
        # Сайт
        website_selector = 'header section a[href*="http"]'
        if await self.page.locator(website_selector).count() > 0:
            info['website'] = await self.page.locator(website_selector).get_attribute('href')
        
        return info
    
    async def send_dm(self, username: str, message: str) -> bool:
        """Отправить сообщение в Direct"""
        try:
            await self.page.goto('https://www.instagram.com/direct/new/')
            await asyncio.sleep(2)
            
            # Поиск получателя
            search_input = self.page.locator('input[placeholder="Search..."]')
            if await search_input.count() > 0:
                await search_input.fill(username)
                await asyncio.sleep(2)
                
                # Выбор
                first_result = self.page.locator('div[role="dialog"] div[role="button"]').first
                if await first_result.count() > 0:
                    await first_result.click()
                    await asyncio.sleep(1)
                    
                    # Чат
                    chat_btn = self.page.locator('div[role="dialog"] div[role="button"]:has-text("Chat")')
                    if await chat_btn.count() > 0:
                        await chat_btn.click()
                        await asyncio.sleep(2)
                        
                        # Сообщение
                        msg_input = self.page.locator('div[role="textbox"]')
                        if await msg_input.count() > 0:
                            await msg_input.fill(message)
                            await asyncio.sleep(1)
                            await self.page.keyboard.press('Enter')
                            
                            logger.info(f"DM sent to {username}")
                            return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error sending DM: {e}")
            return False
    
    def _parse_number(self, text: str) -> int:
        """Парсинг числа из текста"""
        if not text:
            return 0
        
        text = text.replace(',', '').replace(' ', '')
        
        if 'K' in text.upper():
            return int(float(text.upper().replace('K', '')) * 1000)
        elif 'M' in text.upper():
            return int(float(text.upper().replace('M', '')) * 1000000)
        else:
            try:
                return int(text)
            except:
                return 0
    
    async def close(self):
        """Закрытие браузера"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info(f"Browser closed for {self.username}")
    
    async def __aenter__(self):
        await self.start()
        return self
    
    async def __aexit__(self, *args):
        await self.close()
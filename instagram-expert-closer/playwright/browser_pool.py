#!/usr/bin/env python3
"""Пул браузеров для Instagram автоматизации"""

import asyncio
import json
import os
import redis.asyncio as redis
from playwright.async_api import async_playwright
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BrowserPool:
    def __init__(self):
        self.redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
        self.redis = None
        self.playwright = None
        self.browsers = {}
        self.contexts = {}
        self.pages = {}
        
        # Загружаем аккаунты
        accounts_json = os.getenv('INSTAGRAM_ACCOUNTS', '[]')
        self.accounts = json.loads(accounts_json)
        
    async def init(self):
        self.redis = redis.from_url(self.redis_url, decode_responses=True)
        self.playwright = await async_playwright().start()
        
        # Инициализируем браузеры для каждого аккаунта
        for account in self.accounts:
            await self._init_browser(account)
    
    async def _init_browser(self, account: dict):
        username = account['username']
        
        browser_args = [
            '--disable-blink-features=AutomationControlled',
            '--no-sandbox',
            '--disable-dev-shm-usage',
        ]
        
        if account.get('proxy'):
            browser_args.append(f'--proxy-server={account["proxy"]}')
        
        browser = await self.playwright.chromium.launch(
            headless=True,
            args=browser_args
        )
        
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent=account.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        )
        
        # Загружаем куки если есть
        if account.get('cookies'):
            await context.add_cookies(json.loads(account['cookies']))
        
        page = await context.new_page()
        
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)
        
        self.browsers[username] = browser
        self.contexts[username] = context
        self.pages[username] = page
        
        logger.info(f"Browser initialized for {username}")
        
        # Проверяем сессию
        await self._ensure_logged_in(username)
    
    async def _ensure_logged_in(self, username: str):
        page = self.pages[username]
        
        await page.goto('https://www.instagram.com/')
        await asyncio.sleep(2)
        
        if await page.locator('svg[aria-label="Profile"]').count() == 0:
            logger.warning(f"Not logged in for {username}, attempting login...")
            
            account = next(a for a in self.accounts if a['username'] == username)
            
            await page.locator('input[name="username"]').fill(account['username'])
            await page.locator('input[name="password"]').fill(account['password'])
            await page.locator('button[type="submit"]').click()
            
            await asyncio.sleep(5)
            
            if await page.locator('svg[aria-label="Profile"]').count() > 0:
                logger.info(f"Logged in successfully: {username}")
                
                # Сохраняем куки
                cookies = await self.contexts[username].cookies()
                account['cookies'] = json.dumps(cookies)
            else:
                logger.error(f"Login failed for {username}")
    
    async def get_page(self, username: str = None):
        """Получает страницу для аккаунта"""
        if username:
            return self.pages.get(username)
        # Возвращаем первую доступную
        for page in self.pages.values():
            return page
        return None
    
    async def health_check(self):
        """Проверка здоровья всех браузеров"""
        for username, page in self.pages.items():
            try:
                await page.goto('https://www.instagram.com/')
                await asyncio.sleep(2)
                
                if await page.locator('svg[aria-label="Profile"]').count() > 0:
                    await self.redis.hset('browser_health', username, 'healthy')
                else:
                    await self.redis.hset('browser_health', username, 'need_login')
                    await self._ensure_logged_in(username)
            except Exception as e:
                logger.error(f"Health check failed for {username}: {e}")
                await self.redis.hset('browser_health', username, f'error: {e}')
    
    async def run(self):
        """Запуск пула браузеров"""
        await self.init()
        
        logger.info(f"Browser pool running with {len(self.accounts)} accounts")
        
        while True:
            await self.health_check()
            await asyncio.sleep(60)
    
    async def close(self):
        for browser in self.browsers.values():
            await browser.close()
        await self.playwright.stop()

async def main():
    pool = BrowserPool()
    try:
        await pool.run()
    except KeyboardInterrupt:
        await pool.close()

if __name__ == "__main__":
    asyncio.run(main())
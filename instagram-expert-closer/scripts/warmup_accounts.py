#!/usr/bin/env python3
"""Скрипт для прогрева Instagram аккаунтов"""

import asyncio
import json
import random
from playwright.async_api import async_playwright

async def warmup_account(username: str, password: str, proxy: str = None):
    """Прогревает один Instagram аккаунт"""
    
    print(f"Warming up {username}...")
    
    async with async_playwright() as p:
        browser_args = ['--disable-blink-features=AutomationControlled']
        if proxy:
            browser_args.append(f'--proxy-server={proxy}')
        
        browser = await p.chromium.launch(headless=False, args=browser_args)
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        page = await context.new_page()
        
        # Скрываем автоматизацию
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)
        
        try:
            # Логин
            await page.goto('https://www.instagram.com/')
            await asyncio.sleep(3)
            
            await page.locator('input[name="username"]').fill(username)
            await page.locator('input[name="password"]').fill(password)
            await page.locator('button[type="submit"]').click()
            
            await asyncio.sleep(5)
            
            # Проверяем успешность
            if await page.locator('svg[aria-label="Profile"]').count() > 0:
                print(f"  ✅ Logged in successfully")
                
                # Прогрев: просмотр ленты
                print(f"  📱 Scrolling feed...")
                for _ in range(5):
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await asyncio.sleep(random.uniform(3, 7))
                
                # Просмотр explore
                print(f"  🔍 Browsing explore...")
                await page.goto('https://www.instagram.com/explore/')
                await asyncio.sleep(3)
                
                for _ in range(3):
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await asyncio.sleep(random.uniform(2, 5))
                
                # Просмотр нескольких профилей
                profiles = ['instagram', 'natgeo', 'nike']
                for profile in profiles:
                    print(f"  👤 Viewing @{profile}...")
                    await page.goto(f'https://www.instagram.com/{profile}/')
                    await asyncio.sleep(random.uniform(5, 10))
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await asyncio.sleep(2)
                
                # Сохраняем куки
                cookies = await context.cookies()
                
                print(f"  ✅ Warmup completed for {username}")
                
                return {
                    'success': True,
                    'cookies': json.dumps(cookies)
                }
            else:
                print(f"  ❌ Login failed for {username}")
                return {'success': False}
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return {'success': False}
        finally:
            await browser.close()

async def main():
    """Запуск прогрева для аккаунтов из .env"""
    
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    accounts_json = os.getenv('INSTAGRAM_ACCOUNTS', '[]')
    accounts = json.loads(accounts_json)
    
    results = []
    for account in accounts:
        result = await warmup_account(
            account['username'],
            account['password'],
            account.get('proxy')
        )
        results.append({
            'username': account['username'],
            **result
        })
    
    print("\n" + "="*50)
    print("WARMUP RESULTS:")
    for r in results:
        status = "✅" if r['success'] else "❌"
        print(f"  {status} {r['username']}")

if __name__ == "__main__":
    asyncio.run(main())
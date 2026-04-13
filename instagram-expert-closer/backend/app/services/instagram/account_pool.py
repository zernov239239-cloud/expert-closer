"""Пул Instagram аккаунтов для распределения нагрузки"""
import asyncio
import json
import random
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class InstagramAccountPool:
    """Управление пулом Instagram аккаунтов"""
    
    def __init__(self, accounts: List[Dict[str, Any]]):
        self.accounts = accounts
        self.account_status = {}  # username -> status
        self.daily_actions = {}   # username -> count
        self.last_used = {}       # username -> datetime
        self.locks = {}           # username -> asyncio.Lock
        
        for acc in accounts:
            username = acc['username']
            self.account_status[username] = 'ready'
            self.daily_actions[username] = 0
            self.locks[username] = asyncio.Lock()
    
    async def get_available_account(self) -> Optional[Dict[str, Any]]:
        """Получить свободный аккаунт"""
        available = []
        
        for acc in self.accounts:
            username = acc['username']
            
            # Проверяем статус
            if self.account_status.get(username) != 'ready':
                continue
            
            # Проверяем дневной лимит
            if self.daily_actions.get(username, 0) >= 200:
                continue
            
            # Проверяем паузу между действиями
            last = self.last_used.get(username)
            if last and datetime.now() - last < timedelta(seconds=30):
                continue
            
            available.append(acc)
        
        if not available:
            return None
        
        # Выбираем наименее использованный
        return min(available, key=lambda a: self.daily_actions.get(a['username'], 0))
    
    async def acquire_account(self, username: str) -> bool:
        """Заблокировать аккаунт для использования"""
        async with self.locks[username]:
            if self.account_status.get(username) == 'ready':
                self.account_status[username] = 'parsing'
                self.last_used[username] = datetime.now()
                return True
            return False
    
    async def release_account(self, username: str, actions_performed: int = 1):
        """Освободить аккаунт"""
        async with self.locks[username]:
            self.account_status[username] = 'ready'
            self.daily_actions[username] = self.daily_actions.get(username, 0) + actions_performed
    
    async def mark_blocked(self, username: str):
        """Отметить аккаунт как заблокированный"""
        async with self.locks[username]:
            self.account_status[username] = 'blocked'
            logger.warning(f"Account {username} marked as blocked")
    
    async def reset_daily_stats(self):
        """Сбросить дневную статистику"""
        for username in self.daily_actions:
            self.daily_actions[username] = 0
        logger.info("Daily stats reset")
    
    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику пула"""
        return {
            "total_accounts": len(self.accounts),
            "statuses": self.account_status.copy(),
            "daily_actions": self.daily_actions.copy()
        }
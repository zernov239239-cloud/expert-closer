#!/usr/bin/env python3
"""Скрипт для импорта ниш из JSON файла"""

import asyncio
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import async_session_factory
from app.models.niche import Niche
from sqlalchemy import select

async def import_niches(json_path: str):
    """Импортирует ниши из JSON файла"""
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    niches = data.get('niches', [])
    
    async with async_session_factory() as session:
        imported = 0
        updated = 0
        
        for niche_data in niches:
            # Проверяем, существует ли уже
            existing = await session.scalar(
                select(Niche).where(Niche.name == niche_data['name'])
            )
            
            if existing:
                # Обновляем
                existing.keywords = niche_data.get('keywords', [])
                existing.description = niche_data.get('description')
                existing.priority = niche_data.get('priority', 1)
                updated += 1
                print(f"Updated: {niche_data['name']}")
            else:
                # Создаем новую
                niche = Niche(
                    name=niche_data['name'],
                    keywords=niche_data.get('keywords', []),
                    description=niche_data.get('description'),
                    priority=niche_data.get('priority', 1),
                    is_active=True
                )
                session.add(niche)
                imported += 1
                print(f"Imported: {niche_data['name']}")
        
        await session.commit()
    
    print(f"\n✅ Импорт завершен!")
    print(f"   Новых ниш: {imported}")
    print(f"   Обновлено: {updated}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'niches.json')
    else:
        json_path = sys.argv[1]
    
    asyncio.run(import_niches(json_path))
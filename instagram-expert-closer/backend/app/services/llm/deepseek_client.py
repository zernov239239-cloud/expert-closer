import httpx
from typing import Optional, List, Dict, Any
import json
from app.settings import settings
from app.core.redis_client import redis_client

class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL
        self.model = "deepseek-chat"
        
    async def generate_offer(
        self,
        expert_name: str,
        niche: str,
        followers: int,
        pain_points: List[str],
        psychotype: str,
        telegram_subscribers: Optional[int] = None
    ) -> str:
        """Генерирует персонализированный оффер"""
        
        prompt = f"""Ты — продажник-продюсер с 50-летним опытом. Твоя задача — написать оффер эксперту, который заставит его захотеть работать с тобой.

Эксперт: {expert_name}
Ниша: {niche}
Подписчики Instagram: {followers}
Подписчики Telegram: {telegram_subscribers or 'нет канала'}
Болевые точки: {', '.join(pain_points)}
Психотип: {psychotype}

Условия сотрудничества:
- Фиксированная плата: 15 000 рублей до старта
- Процент с запуска: 50% от выручки

Требования к офферу:
1. Первые 2 предложения — мощный хук, цепляющий внимание
2. Давить на боли: {', '.join(pain_points[:3])}
3. Показать понимание ниши и конкретные результаты
4. Предложить понятный путь к результату
5. Завершить вопросом, на который хочется ответить "да"
6. Тон: {"уверенный, напористый, с легкой агрессией" if psychotype == "ambitious" else "уверенный, экспертный, с цифрами" if psychotype == "rational" else "поддерживающий, но настойчивый"}

Длина: 3-4 коротких абзаца. Без приветствий, сразу к делу.

Напиши оффер:"""

        messages = [
            {"role": "system", "content": "Ты — опытный продажник и продюсер. Отвечаешь коротко, уверенно, по делу."},
            {"role": "user", "content": prompt}
        ]
        
        response = await self._call_api(messages)
        return response
    
    async def generate_hooks(
        self,
        username: str,
        niche: str,
        top_posts: List[Dict],
        content_gaps: List[str]
    ) -> List[Dict[str, str]]:
        """Генерирует 20 сценариев для Reels"""
        
        top_posts_str = json.dumps(top_posts[:5], ensure_ascii=False)
        gaps_str = ', '.join(content_gaps[:5])
        
        prompt = f"""Ты — reels-продюсер с 10-летним опытом и насмотренностью 10,000+ вирусных видео.

Проанализируй аккаунт @{username}:
- Ниша: {niche}
- Топ-посты: {top_posts_str}
- Проблемы контента: {gaps_str}

Создай ровно 20 сценариев для Reels. Каждый сценарий должен содержать:
1. hook — первые 3 секунды (текст, который цепляет)
2. structure — структура ролика с таймингом
3. why_viral — почему это залетит (1 предложение)

Формат вывода — JSON массив из 20 объектов:
[
  {{
    "hook": "текст хука",
    "structure": "описание структуры с таймингом",
    "why_viral": "обоснование"
  }},
  ...
]

Сценарии должны быть разнообразными: экспертные, разоблачения, лайфхаки, истории, тренды, ошибки, результаты, процесс.

Выведи ТОЛЬКО JSON, без дополнительного текста."""

        messages = [
            {"role": "system", "content": "Ты — эксперт по вирусному контенту. Отвечаешь только валидным JSON."},
            {"role": "user", "content": prompt}
        ]
        
        response = await self._call_api(messages, temperature=0.8)
        
        try:
            # Пытаемся распарсить JSON
            hooks = json.loads(response)
            return hooks[:20]
        except:
            # Fallback — возвращаем пустой список
            return []
    
    async def analyze_content_gaps(
        self,
        bio: str,
        posts_sample: List[Dict],
        followers: int
    ) -> List[Dict[str, Any]]:
        """Анализирует ошибки и недоработки контента"""
        
        prompt = f"""Проанализируй Instagram аккаунт эксперта:

Био: {bio}
Подписчики: {followers}
Примеры постов: {json.dumps(posts_sample[:3], ensure_ascii=False)}

Найди ошибки и недоработки, которые мешают росту. Для каждой ошибки укажи:
- type: тип ошибки (bio, content, engagement, consistency, niche)
- description: описание проблемы
- impact_score: важность исправления (1-10)
- fix_suggestion: конкретный совет по исправлению

Формат вывода — JSON массив:
[
  {{
    "type": "bio",
    "description": "текст",
    "impact_score": 8,
    "fix_suggestion": "текст"
  }}
]

Выведи ТОЛЬКО JSON."""

        messages = [
            {"role": "system", "content": "Ты — эксперт по Instagram-продвижению. Отвечаешь только JSON."},
            {"role": "user", "content": prompt}
        ]
        
        response = await self._call_api(messages)
        
        try:
            return json.loads(response)
        except:
            return []
    
    async def detect_psychotype(self, bio: str, posts_text: str) -> str:
        """Определяет психотип эксперта"""
        
        prompt = f"""Определи психотип эксперта на основе его контента.

Био: {bio}
Тексты постов: {posts_text[:1000]}

Психотипы:
- rational: ценит цифры, ROI, конверсии, окупаемость
- emotional: ценит признание, масштаб, миссию, вдохновение
- anxious: ценит стабильность, понятность, гарантии, безопасность
- ambitious: ценит скорость, прорыв, лидерство, быть номером 1

Ответь одним словом — названием психотипа."""

        messages = [
            {"role": "user", "content": prompt}
        ]
        
        response = await self._call_api(messages, temperature=0.3, max_tokens=20)
        
        response_lower = response.lower()
        if "rational" in response_lower:
            return "rational"
        elif "emotional" in response_lower:
            return "emotional"
        elif "anxious" in response_lower:
            return "anxious"
        elif "ambitious" in response_lower:
            return "ambitious"
        else:
            return "rational"
    
    async def _call_api(
        self,
        messages: List[Dict],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Вызов DeepSeek API"""
        
        if not self.api_key:
            return "API ключ не настроен"
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return data["choices"][0]["message"]["content"]
            else:
                return f"Ошибка API: {response.status_code}"

# Singleton instance
deepseek_client = DeepSeekClient()
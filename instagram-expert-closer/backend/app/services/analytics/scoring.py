import math
from typing import List, Dict, Any
from app.models.expert import Expert

class ExpertScorer:
    """Расчет скоринга экспертов"""
    
    def calculate_virality_score(self, expert: Expert) -> float:
        """Рассчитывает виральность контента (0-100)"""
        
        if not expert.instagram_top_posts:
            # Если нет данных о постах, даем среднюю оценку
            return 50.0
        
        posts = expert.instagram_top_posts[:10]  # Анализируем до 10 последних постов
        
        if not posts:
            return 50.0
        
        total_engagement = 0
        total_views = 0
        consistency_scores = []
        
        for post in posts:
            likes = post.get('likes', 0)
            comments = post.get('comments', 0)
            views = post.get('video_views', 0) if post.get('is_video') else likes * 10  # Оценка для фото
            
            if views > 0:
                # Engagement rate для поста
                engagement = (likes + comments * 2) / views
                total_engagement += engagement
                total_views += views
                
                # Для консистентности
                consistency_scores.append(engagement)
        
        if not consistency_scores:
            return 50.0
        
        # Средний engagement rate
        avg_engagement = total_engagement / len(consistency_scores)
        
        # Фактор размера аудитории (логарифмический)
        followers = expert.instagram_followers or 1000
        follower_factor = math.log(followers + 1) / 15  # Нормализация
        
        # Фактор консистентности (низкое отклонение = лучше)
        if len(consistency_scores) > 1:
            mean = sum(consistency_scores) / len(consistency_scores)
            variance = sum((x - mean) ** 2 for x in consistency_scores) / len(consistency_scores)
            std_dev = math.sqrt(variance)
            consistency_factor = 1 / (1 + std_dev * 10)  # 0-1
        else:
            consistency_factor = 0.5
        
        # Базовый скор
        base_score = avg_engagement * follower_factor * 1000
        
        # Применяем фактор консистентности
        virality_score = base_score * (0.5 + 0.5 * consistency_factor)
        
        # Ограничиваем 0-100
        virality_score = min(100, max(0, virality_score))
        
        # Бонус за видео-контент
        video_posts = [p for p in posts if p.get('is_video')]
        if video_posts:
            video_ratio = len(video_posts) / len(posts)
            virality_score *= (1 + 0.2 * video_ratio)
        
        # Бонус за хэштеги (если есть в постах)
        hashtag_bonus = 0
        for post in posts[:3]:
            caption = post.get('caption', '')
            if caption:
                hashtags = caption.count('#')
                if hashtags >= 5:
                    hashtag_bonus += 0.05
        
        virality_score *= (1 + min(0.15, hashtag_bonus))
        
        return min(100, virality_score)
    
    def calculate_sales_score(self, expert: Expert) -> float:
        """Рассчитывает готовность к продажам (0-100)"""
        
        score = 0.0
        
        # 1. Анализ био Instagram (макс 30 баллов)
        if expert.instagram_bio:
            bio_lower = expert.instagram_bio.lower()
            
            sales_keywords = {
                'курс': 10, 'обучение': 8, 'наставничество': 10,
                'коуч': 8, 'ментор': 8, 'тренер': 7,
                'эксперт': 5, 'консультация': 8, 'разбор': 6,
                'вебинар': 7, 'интенсив': 7, 'марафон': 6,
                'запуск': 8, 'продюсер': 5, 'продажа': 5,
                'доход': 4, 'результат': 4, 'клиент': 4,
            }
            
            bio_score = 0
            for keyword, weight in sales_keywords.items():
                if keyword in bio_lower:
                    bio_score += weight
            
            score += min(30, bio_score)
        
        # 2. Наличие бизнес-аккаунта (макс 15 баллов)
        if expert.instagram_is_business:
            score += 10
        if expert.instagram_business_email:
            score += 5
        if expert.instagram_business_phone:
            score += 3
        if expert.instagram_category:
            business_categories = ['entrepreneur', 'business', 'coach', 'consultant', 'education']
            if any(cat in expert.instagram_category.lower() for cat in business_categories):
                score += 5
        
        # 3. Наличие Telegram и признаки продаж (макс 35 баллов)
        if expert.telegram_channel_username:
            score += 10
            
            if expert.has_telegram_sales:
                score += 15
                
                # Дополнительные сигналы
                if expert.telegram_sales_signals:
                    for signal in expert.telegram_sales_signals:
                        if signal.get('type') == 'paid_content':
                            score += 5
                        else:
                            score += 3
            else:
                # Просто наличие канала
                score += 5
        
        # 4. Количество подписчиков (макс 10 баллов)
        followers = expert.instagram_followers or 0
        if followers >= 100000:
            score += 10
        elif followers >= 50000:
            score += 8
        elif followers >= 10000:
            score += 6
        elif followers >= 5000:
            score += 4
        elif followers >= 1000:
            score += 2
        
        # 5. Наличие сайта (макс 10 баллов)
        if expert.instagram_website:
            score += 5
            
            # Проверяем, не лендинг ли это
            website_lower = expert.instagram_website.lower()
            landing_keywords = ['kurs', 'course', 'school', 'academy', 'training', 'coach', 'consult']
            if any(kw in website_lower for kw in landing_keywords):
                score += 5
        
        # 6. Частота постинга (из top_posts)
        if expert.instagram_top_posts and len(expert.instagram_top_posts) >= 5:
            # Если есть минимум 5 постов, значит активен
            score += 5
        
        # Ограничиваем 0-100
        return min(100, score)
    
    def calculate_overall_priority(self, expert: Expert) -> float:
        """Рассчитывает общий приоритет эксперта"""
        
        virality = expert.instagram_virality_score or 50
        sales = expert.sales_intent_score or 50
        
        # Веса: 40% виральность, 60% продажность
        priority = virality * 0.4 + sales * 0.6
        
        # Корректировка на нишу (если есть)
        if expert.niche:
            niche_weights = {
                'бизнес': 1.2,
                'инфобизнес': 1.3,
                'маркетинг': 1.2,
                'коучинг': 1.2,
                'психология': 1.1,
                'фитнес': 1.0,
                'красота': 0.9,
                'творчество': 0.8,
            }
            
            niche_name = expert.niche.name.lower()
            for key, weight in niche_weights.items():
                if key in niche_name:
                    priority *= weight
                    break
        
        # Бонус за наличие Telegram канала
        if expert.telegram_channel_username:
            priority *= 1.1
        
        # Бонус за большой охват
        if expert.telegram_24h_views_avg and expert.telegram_24h_views_avg > 1000:
            priority *= 1.05
        
        return min(100, priority)
    
    def get_expert_tier(self, score: float) -> str:
        """Определяет тир эксперта на основе скора"""
        
        if score >= 80:
            return "S"  # Топ-эксперт
        elif score >= 65:
            return "A"  # Отличный
        elif score >= 50:
            return "B"  # Хороший
        elif score >= 35:
            return "C"  # Средний
        else:
            return "D"  # Низкий приоритет
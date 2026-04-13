"""Анализ контента Instagram"""
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

class ContentAnalyzer:
    """Анализатор контента Instagram"""
    
    def analyze_posts(self, posts: List[Dict]) -> Dict[str, Any]:
        """Анализ постов"""
        if not posts:
            return self._empty_analysis()
        
        analysis = {
            'total_posts': len(posts),
            'avg_likes': 0,
            'avg_comments': 0,
            'avg_views': 0,
            'engagement_rate': 0,
            'best_posting_time': None,
            'top_performing_posts': [],
            'content_types': {'video': 0, 'image': 0, 'carousel': 0},
            'hashtags_analysis': {'avg_count': 0, 'top_hashtags': []},
            'captions_analysis': {'avg_length': 0, 'has_emoji': 0}
        }
        
        total_likes = 0
        total_comments = 0
        total_views = 0
        total_hashtags = 0
        hashtag_counts = {}
        
        for post in posts:
            # Метрики
            likes = post.get('likes', 0)
            comments = post.get('comments', 0)
            views = post.get('views', 0) or post.get('video_views', 0)
            
            total_likes += likes
            total_comments += comments
            total_views += views
            
            # Тип контента
            if post.get('is_video'):
                analysis['content_types']['video'] += 1
            elif post.get('is_carousel'):
                analysis['content_types']['carousel'] += 1
            else:
                analysis['content_types']['image'] += 1
            
            # Хэштеги
            caption = post.get('caption', '')
            hashtags = re.findall(r'#(\w+)', caption)
            total_hashtags += len(hashtags)
            
            for tag in hashtags:
                hashtag_counts[tag.lower()] = hashtag_counts.get(tag.lower(), 0) + 1
            
            # Длина подписи
            analysis['captions_analysis']['avg_length'] += len(caption)
            if any(char in caption for char in ['😀', '🔥', '💪', '✨', '📸']):
                analysis['captions_analysis']['has_emoji'] += 1
        
        # Средние значения
        n = len(posts)
        analysis['avg_likes'] = total_likes // n
        analysis['avg_comments'] = total_comments // n
        analysis['avg_views'] = total_views // n if total_views else total_likes * 10 // n
        analysis['captions_analysis']['avg_length'] //= n
        
        # Engagement rate
        if analysis['avg_views'] > 0:
            analysis['engagement_rate'] = round(
                (analysis['avg_likes'] + analysis['avg_comments']) / analysis['avg_views'] * 100, 2
            )
        
        # Топ хэштеги
        analysis['hashtags_analysis']['avg_count'] = total_hashtags // n
        analysis['hashtags_analysis']['top_hashtags'] = sorted(
            hashtag_counts.items(), key=lambda x: x[1], reverse=True
        )[:10]
        
        # Топ посты
        sorted_posts = sorted(posts, key=lambda p: p.get('likes', 0), reverse=True)
        analysis['top_performing_posts'] = [
            {
                'url': p.get('url'),
                'likes': p.get('likes', 0),
                'comments': p.get('comments', 0),
                'hook': p.get('caption', '')[:50] + '...' if p.get('caption') else ''
            }
            for p in sorted_posts[:5]
        ]
        
        return analysis
    
    def find_content_gaps(self, analysis: Dict[str, Any], followers: int) -> List[Dict[str, Any]]:
        """Поиск пробелов в контенте"""
        gaps = []
        
        # Низкий engagement
        if analysis['engagement_rate'] < 3:
            gaps.append({
                'type': 'engagement',
                'description': f"Низкий engagement rate: {analysis['engagement_rate']}%",
                'impact_score': 8,
                'fix_suggestion': 'Используйте более цепляющие хуки в первых 3 секундах, задавайте вопросы в конце постов'
            })
        
        # Мало видео
        video_ratio = analysis['content_types']['video'] / analysis['total_posts']
        if video_ratio < 0.5:
            gaps.append({
                'type': 'content',
                'description': f'Мало Reels: {analysis["content_types"]["video"]} из {analysis["total_posts"]}',
                'impact_score': 9,
                'fix_suggestion': 'Reels получают в 2-3 раза больше охватов. Снимайте 3-5 Reels в неделю'
            })
        
        # Мало хэштегов
        if analysis['hashtags_analysis']['avg_count'] < 5:
            gaps.append({
                'type': 'hashtags',
                'description': f'Мало хэштегов: в среднем {analysis["hashtags_analysis"]["avg_count"]}',
                'impact_score': 5,
                'fix_suggestion': 'Используйте 5-10 релевантных хэштегов для увеличения охвата'
            })
        
        # Короткие подписи
        if analysis['captions_analysis']['avg_length'] < 100:
            gaps.append({
                'type': 'captions',
                'description': 'Короткие подписи к постам',
                'impact_score': 6,
                'fix_suggestion': 'Пишите более длинные подписи (100-200 символов) с призывом к действию'
            })
        
        return gaps
    
    def _empty_analysis(self) -> Dict[str, Any]:
        return {
            'total_posts': 0,
            'avg_likes': 0,
            'avg_comments': 0,
            'avg_views': 0,
            'engagement_rate': 0,
            'content_types': {'video': 0, 'image': 0, 'carousel': 0},
            'hashtags_analysis': {'avg_count': 0, 'top_hashtags': []},
            'captions_analysis': {'avg_length': 0, 'has_emoji': 0}
        }
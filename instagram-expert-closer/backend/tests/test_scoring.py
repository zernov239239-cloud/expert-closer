import pytest
from app.services.analytics.scoring import ExpertScorer
from app.models.expert import Expert

def test_virality_score_calculation():
    scorer = ExpertScorer()
    expert = Expert(
        instagram_username="test",
        instagram_followers=10000,
        instagram_top_posts=[
            {"likes": 500, "comments": 50, "views": 5000},
            {"likes": 600, "comments": 60, "views": 6000},
        ]
    )
    
    score = scorer.calculate_virality_score(expert)
    assert 0 <= score <= 100

def test_sales_score_calculation():
    scorer = ExpertScorer()
    expert = Expert(
        instagram_bio="Эксперт по продажам. Курсы и наставничество",
        instagram_is_business=True,
        has_telegram_sales=True
    )
    
    score = scorer.calculate_sales_score(expert)
    assert 0 <= score <= 100
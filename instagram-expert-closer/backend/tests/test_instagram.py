"""Тесты Instagram модуля"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.services.instagram.parser import InstagramParser
from app.services.instagram.collector import InstagramCollector

@pytest.mark.asyncio
async def test_parser_get_profile():
    parser = InstagramParser()
    
    with patch.object(parser, '_init_client'):
        with patch.object(parser.client, 'get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'graphql': {
                    'user': {
                        'username': 'test_user',
                        'full_name': 'Test User',
                        'biography': 'Test bio',
                        'edge_followed_by': {'count': 1000},
                        'is_private': False
                    }
                }
            }
            mock_get.return_value = mock_response
            
            result = await parser.get_profile_info('test_user')
            
            assert result is not None
            assert result['username'] == 'test_user'
            assert result['follower_count'] == 1000

def test_parse_number():
    from app.utils.helpers import parse_number
    
    assert parse_number("1.5K") == 1500
    assert parse_number("2M") == 2000000
    assert parse_number("500") == 500
    assert parse_number("") == 0
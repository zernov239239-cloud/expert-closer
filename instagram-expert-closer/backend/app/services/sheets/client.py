import gspread
from google.oauth2.service_account import Credentials
from typing import List, Dict, Any, Optional
import pandas as pd
from datetime import datetime
import json
from app.settings import settings
from app.core.redis_client import redis_client

class GoogleSheetsClient:
    def __init__(self):
        self.credentials_path = settings.GOOGLE_SHEETS_CREDENTIALS
        self.spreadsheet_id = settings.GOOGLE_SHEETS_SPREADSHEET_ID
        self.client = None
        self.spreadsheet = None
        self._init_client()
    
    def _init_client(self):
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        
        creds = Credentials.from_service_account_file(
            self.credentials_path,
            scopes=scopes
        )
        
        self.client = gspread.authorize(creds)
    
    def create_spreadsheet(self, title: str = "Expert Closer CRM") -> str:
        """Создает новую таблицу и возвращает ID"""
        spreadsheet = self.client.create(title)
        self.spreadsheet_id = spreadsheet.id
        self.spreadsheet = spreadsheet
        
        # Создаем структуру
        self._setup_worksheets()
        
        # Делаем таблицу доступной для просмотра по ссылке
        spreadsheet.share(None, perm_type='anyone', role='reader')
        
        return spreadsheet.id
    
    def _setup_worksheets(self):
        """Создает все вкладки с заголовками"""
        
        # Вкладка CRM_Experts
        experts_ws = self.spreadsheet.sheet1
        experts_ws.update_title("CRM_Experts")
        
        headers_experts = [
            "ID", "Дата добавления", "Ниша", "Instagram", "Подписчики IG",
            "TG Канал", "Подписчики TG", "Virality Score", "Sales Score",
            "Priority", "Статус", "Оффер отправлен", "Созвон", "Результат",
            "Оплата статус", "Оплата подтверждена", "Сделка закрыта",
            "Сценарии", "Ошибки", "Заметки"
        ]
        experts_ws.append_row(headers_experts)
        
        # Форматирование
        experts_ws.format('A1:T1', {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.2}
        })
        
        # Вкладка Analytics
        analytics_ws = self.spreadsheet.add_worksheet("Analytics", 100, 10)
        
        analytics_data = [
            ["Метрика", "Значение"],
            ["Всего экспертов", '=COUNTIF(CRM_Experts!K:K, "<>")'],
            ["В работе", '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")'],
            ["Назначено созвонов", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")'],
            ["Закрыто сделок", '=COUNTIF(CRM_Experts!K:K, "closed_won")'],
            ["Конверсия", '=B5/B2'],
            ["Средний чек", "15000"],
            ["Прогноз выручки", '=B5*B7'],
            ["Конверсия в созвон", '=B4/COUNTIF(CRM_Experts!K:K, "offer_sent")'],
            ["Конверсия созвон→сделка", '=B5/B4'],
        ]
        
        for row in analytics_data:
            analytics_ws.append_row(row)
        
        # Вкладка Dashboards
        dashboard_ws = self.spreadsheet.add_worksheet("Dashboards", 50, 20)
        self._create_dashboard_charts(dashboard_ws)
        
        # Вкладка Niche_Stats
        niche_ws = self.spreadsheet.add_worksheet("Niche_Stats", 200, 10)
        niche_headers = ["Ниша", "Всего экспертов", "В работе", "Закрыто", "Конверсия", "Средний приоритет"]
        niche_ws.append_row(niche_headers)
    
    def _create_dashboard_charts(self, worksheet):
        """Создает формулы для графиков"""
        
        # Воронка продаж (данные для графика)
        funnel_data = [
            ["Этап", "Количество"],
            ["Найдено", '=COUNTIF(CRM_Experts!K:K, "discovered")'],
            ["Проанализировано", '=COUNTIF(CRM_Experts!K:K, "analyzed")'],
            ["Оффер отправлен", '=COUNTIF(CRM_Experts!K:K, "offer_sent")'],
            ["В диалоге", '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")'],
            ["Назначен созвон", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")'],
            ["Закрыто", '=COUNTIF(CRM_Experts!K:K, "closed_won")'],
        ]
        
        for i, row in enumerate(funnel_data, 1):
            worksheet.update(f"A{i}:B{i}", [row])
    
    async def sync_expert(self, expert_data: Dict[str, Any]):
        """Синхронизирует одного эксперта с таблицей"""
        if not self.spreadsheet_id:
            return
        
        if not self.spreadsheet:
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
        
        ws = self.spreadsheet.worksheet("CRM_Experts")
        
        # Ищем строку с экспертом по Instagram username
        try:
            cell = ws.find(expert_data['instagram_username'])
            row_num = cell.row
        except:
            # Добавляем новую строку
            row_num = len(ws.col_values(1)) + 1
        
        # Подготавливаем данные для строки
        row_data = [
            expert_data.get('id', ''),
            expert_data.get('discovered_at', datetime.now()).strftime('%Y-%m-%d %H:%M'),
            expert_data.get('niche_name', ''),
            expert_data.get('instagram_username', ''),
            expert_data.get('instagram_followers', 0),
            expert_data.get('telegram_channel_username', ''),
            expert_data.get('telegram_subscribers', 0),
            float(expert_data.get('instagram_virality_score', 0) or 0),
            float(expert_data.get('sales_intent_score', 0) or 0),
            f'=H{row_num}*0.4+I{row_num}*0.6',
            expert_data.get('funnel_status', 'discovered'),
            expert_data.get('outreach_sent_at', ''),
            expert_data.get('call_scheduled_at', ''),
            expert_data.get('call_outcome', ''),
            expert_data.get('payment_status', 'not_requested'),
            expert_data.get('payment_confirmed_at', ''),
            expert_data.get('closed_at', ''),
            json.dumps(expert_data.get('generated_hooks', []), ensure_ascii=False)[:500] + "...",
            json.dumps(expert_data.get('instagram_content_gaps', []), ensure_ascii=False)[:500] + "...",
            expert_data.get('notes', '')
        ]
        
        # Обновляем строку
        for col, value in enumerate(row_data, 1):
            ws.update_cell(row_num, col, value)
    
    async def sync_batch(self, experts: List[Dict[str, Any]]):
        """Пакетная синхронизация экспертов"""
        if not experts:
            return
        
        if not self.spreadsheet_id:
            return
        
        if not self.spreadsheet:
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
        
        ws = self.spreadsheet.worksheet("CRM_Experts")
        
        # Получаем существующие данные для обновления
        existing_data = ws.get_all_values()
        
        # Создаем словарь для быстрого поиска
        username_to_row = {}
        for i, row in enumerate(existing_data[1:], 2):
            if len(row) > 3:
                username_to_row[row[3]] = i
        
        # Подготавливаем батч обновлений
        updates = []
        for expert in experts:
            username = expert.get('instagram_username')
            row_num = username_to_row.get(username, len(existing_data) + len(updates) + 1)
            
            row_data = [
                expert.get('id', ''),
                expert.get('discovered_at', datetime.now()).strftime('%Y-%m-%d %H:%M') if isinstance(expert.get('discovered_at'), datetime) else str(expert.get('discovered_at', '')),
                expert.get('niche_name', ''),
                username,
                expert.get('instagram_followers', 0),
                expert.get('telegram_channel_username', ''),
                expert.get('telegram_subscribers', 0),
                float(expert.get('instagram_virality_score', 0) or 0),
                float(expert.get('sales_intent_score', 0) or 0),
                f'=H{row_num}*0.4+I{row_num}*0.6',
                expert.get('funnel_status', 'discovered'),
                str(expert.get('outreach_sent_at', '')),
                str(expert.get('call_scheduled_at', '')),
                expert.get('call_outcome', ''),
                expert.get('payment_status', 'not_requested'),
                str(expert.get('payment_confirmed_at', '')),
                str(expert.get('closed_at', '')),
                '',
                '',
                expert.get('notes', '')
            ]
            
            updates.append({
                'range': f'A{row_num}:T{row_num}',
                'values': [row_data]
            })
        
        # Отправляем батч
        if updates:
            ws.batch_update(updates)
    
    async def get_stats(self) -> Dict[str, Any]:
        """Получает статистику из таблицы"""
        if not self.spreadsheet:
            return {}
        
        ws = self.spreadsheet.worksheet("Analytics")
        data = ws.get_all_values()
        
        stats = {}
        for row in data[1:11]:
            if len(row) >= 2:
                stats[row[0]] = row[1]
        
        return stats

# Singleton instance
sheets_client = GoogleSheetsClient()
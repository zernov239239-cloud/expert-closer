#!/usr/bin/env python3
"""Скрипт для создания и настройки Google Sheets"""

import os
import sys
import json
import gspread
from google.oauth2.service_account import Credentials

def setup_google_sheets(credentials_path: str, spreadsheet_name: str = "Expert Closer CRM"):
    """Создает и настраивает Google Sheets"""
    
    # Авторизация
    scopes = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    
    creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
    client = gspread.authorize(creds)
    
    # Создаем таблицу
    print(f"Creating spreadsheet: {spreadsheet_name}")
    spreadsheet = client.create(spreadsheet_name)
    
    # Делаем доступной по ссылке
    spreadsheet.share(None, perm_type='anyone', role='reader')
    
    # Настраиваем вкладки
    print("Setting up worksheets...")
    
    # Вкладка CRM_Experts
    experts_ws = spreadsheet.sheet1
    experts_ws.update_title("CRM_Experts")
    
    headers = [
        "ID", "Дата добавления", "Ниша", "Instagram", "Подписчики IG",
        "TG Канал", "Подписчики TG", "Virality Score", "Sales Score",
        "Priority", "Статус", "Оффер отправлен", "Созвон", "Результат",
        "Оплата статус", "Оплата подтверждена", "Сделка закрыта",
        "Сценарии", "Ошибки", "Заметки"
    ]
    experts_ws.append_row(headers)
    
    # Форматирование заголовков
    experts_ws.format('A1:T1', {
        "textFormat": {"bold": True},
        "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.2},
        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}
    })
    
    # Фиксируем заголовки
    experts_ws.freeze(rows=1)
    
    # Вкладка Analytics
    analytics_ws = spreadsheet.add_worksheet("Analytics", 50, 10)
    
    analytics_data = [
        ["Метрика", "Значение", "Формула"],
        ["Всего экспертов", '=COUNTIF(CRM_Experts!K:K, "<>")', ""],
        ["В работе", '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")', ""],
        ["Назначено созвонов", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")', ""],
        ["Закрыто сделок", '=COUNTIF(CRM_Experts!K:K, "closed_won")', ""],
        ["Проиграно", '=COUNTIF(CRM_Experts!K:K, "closed_lost")', ""],
        ["Конверсия в сделку", '=IF(B2>0, B5/B2, 0)', "=TEXT(B6, \"0.0%\")"],
        ["Средний чек", "15000", ""],
        ["Прогноз выручки", '=B5*B8', '=TEXT(B9, "#,##0")'],
        ["Конверсия в созвон", '=IF(COUNTIF(CRM_Experts!K:K, "offer_sent")>0, B4/COUNTIF(CRM_Experts!K:K, "offer_sent"), 0)', "=TEXT(B10, \"0.0%\")"],
        ["Конверсия созвон→сделка", '=IF(B4>0, B5/B4, 0)', "=TEXT(B11, \"0.0%\")"],
        ["Ожидают оплату", '=COUNTIF(CRM_Experts!O:O, "expert_claims_paid")', ""],
        ["Оплачено", '=COUNTIF(CRM_Experts!O:O, "confirmed_by_admin")', ""],
    ]
    
    for i, row in enumerate(analytics_data, 1):
        analytics_ws.update(f"A{i}:C{i}", [row])
    
    analytics_ws.format('A1:C1', {"textFormat": {"bold": True}})
    
    # Вкладка Dashboards
    dashboard_ws = spreadsheet.add_worksheet("Dashboards", 50, 20)
    
    dashboard_data = [
        ["ВОРОНКА ПРОДАЖ", "", ""],
        ["Этап", "Количество", "Конверсия"],
        ["Найдено", '=COUNTIF(CRM_Experts!K:K, "discovered")', ""],
        ["Проанализировано", '=COUNTIF(CRM_Experts!K:K, "analyzed")', '=IF(B2>0, B3/B2, 0)'],
        ["Готовы к контакту", '=COUNTIF(CRM_Experts!K:K, "ready_for_outreach")', '=IF(B3>0, B4/B3, 0)'],
        ["Оффер отправлен", '=COUNTIF(CRM_Experts!K:K, "offer_sent")', '=IF(B4>0, B5/B4, 0)'],
        ["В диалоге", '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")', '=IF(B5>0, B6/B5, 0)'],
        ["Назначен созвон", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")', '=IF(B6>0, B7/B6, 0)'],
        ["Созвон проведен (+)", '=COUNTIF(CRM_Experts!K:K, "call_completed_yes")', '=IF(B7>0, B8/B7, 0)'],
        ["Оплата получена", '=COUNTIF(CRM_Experts!O:O, "confirmed_by_admin")', '=IF(B8>0, B9/B8, 0)'],
        ["Закрыто сделок", '=COUNTIF(CRM_Experts!K:K, "closed_won")', '=IF(B9>0, B10/B9, 0)'],
    ]
    
    for i, row in enumerate(dashboard_data, 1):
        dashboard_ws.update(f"A{i}:C{i}", [row])
    
    dashboard_ws.format('A1:C1', {"textFormat": {"bold": True}})
    dashboard_ws.format('C3:C11', {"numberFormat": {"type": "PERCENT", "pattern": "0.0%"}})
    
    # Вкладка Niche_Stats
    niche_ws = spreadsheet.add_worksheet("Niche_Stats", 200, 10)
    
    niche_headers = ["Ниша", "Всего", "В работе", "Закрыто", "Конверсия", "Приоритет"]
    niche_ws.append_row(niche_headers)
    niche_ws.format('A1:F1', {"textFormat": {"bold": True}})
    
    # Вкладка Settings
    settings_ws = spreadsheet.add_worksheet("Settings", 20, 5)
    
    settings_data = [
        ["Настройка", "Значение", "Описание"],
        ["Spreadsheet ID", spreadsheet.id, "ID таблицы"],
        ["Tinkoff Card", "2200702124480521", "Карта для оплаты"],
        ["Tinkoff Phone", "+79516682633", "СБП"],
        ["Fixed Payment", "15000", "Фиксированная плата"],
        ["Revenue Share", "50%", "Процент с запуска"],
    ]
    
    for row in settings_data:
        settings_ws.append_row(row)
    
    print(f"\n✅ Google Sheets настроена!")
    print(f"📊 URL: https://docs.google.com/spreadsheets/d/{spreadsheet.id}")
    print(f"\nДобавьте SPREADSHEET_ID в .env файл:")
    print(f"GOOGLE_SHEETS_SPREADSHEET_ID={spreadsheet.id}")
    
    return spreadsheet.id

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python setup_sheets.py <path_to_credentials.json> [spreadsheet_name]")
        sys.exit(1)
    
    creds_path = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "Expert Closer CRM"
    
    setup_google_sheets(creds_path, name)
"""Шаблоны для Google Sheets"""

SHEET_TEMPLATES = {
    'CRM_Experts': {
        'headers': [
            "ID", "Дата добавления", "Ниша", "Instagram", "Подписчики IG",
            "TG Канал", "Подписчики TG", "Virality Score", "Sales Score",
            "Priority", "Статус", "Оффер отправлен", "Созвон", "Результат",
            "Оплата статус", "Оплата подтверждена", "Сделка закрыта",
            "Сценарии", "Ошибки", "Заметки"
        ],
        'column_widths': [50, 150, 100, 150, 100, 150, 100, 100, 100, 100, 120, 150, 150, 80, 120, 150, 150, 300, 300, 200]
    },
    
    'Analytics': {
        'rows': [
            ["Метрика", "Значение", "Формула"],
            ["Всего экспертов", '=COUNTIF(CRM_Experts!K:K, "<>")', ""],
            ["В работе", '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")', ""],
            ["Назначено созвонов", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")', ""],
            ["Закрыто сделок", '=COUNTIF(CRM_Experts!K:K, "closed_won")', ""],
            ["Конверсия", '=IF(B2>0, B5/B2, 0)', "=TEXT(B6, \"0.0%\")"],
            ["Средний чек", "15000", ""],
            ["Прогноз выручки", '=B5*B7', '=TEXT(B8, "#,##0")'],
        ]
    },
    
    'Dashboards': {
        'rows': [
            ["ВОРОНКА ПРОДАЖ", "", ""],
            ["Этап", "Количество", "Конверсия"],
            ["Найдено", '=COUNTIF(CRM_Experts!K:K, "discovered")', ""],
            ["Оффер отправлен", '=COUNTIF(CRM_Experts!K:K, "offer_sent")', '=IF(B2>0, B3/B2, 0)'],
            ["Назначен созвон", '=COUNTIF(CRM_Experts!K:K, "call_scheduled")', '=IF(B3>0, B4/B3, 0)'],
            ["Закрыто", '=COUNTIF(CRM_Experts!K:K, "closed_won")', '=IF(B4>0, B5/B4, 0)'],
        ]
    }
}

def get_headers(sheet_name: str):
    """Получить заголовки для листа"""
    return SHEET_TEMPLATES.get(sheet_name, {}).get('headers', [])

def get_analytics_rows():
    """Получить строки для листа аналитики"""
    return SHEET_TEMPLATES.get('Analytics', {}).get('rows', [])

def get_dashboard_rows():
    """Получить строки для дашборда"""
    return SHEET_TEMPLATES.get('Dashboards', {}).get('rows', [])
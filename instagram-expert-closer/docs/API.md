# Expert Closer API Documentation

## Base URL
`http://localhost:8000/api`

## Endpoints

### Experts

#### GET `/experts/`
Список экспертов с пагинацией

**Query params:**
- `page` (int) - номер страницы
- `size` (int) - размер страницы
- `status` (string) - фильтр по статусу
- `niche_id` (int) - фильтр по нише

#### GET `/experts/{expert_id}`
Получить эксперта по ID

#### GET `/experts/username/{username}`
Получить эксперта по Instagram username

#### PATCH `/experts/{expert_id}`
Обновить данные эксперта

### Parsing

#### GET `/parsing/niches/`
Список ниш

#### POST `/parsing/niches/`
Добавить нишу

#### POST `/parsing/start/`
Запустить парсинг

#### POST `/parsing/parse-followers/{username}`
Запарсить подписчиков

### Stats

#### GET `/stats/dashboard`
Статистика для дашборда

#### GET `/stats/funnel`
Статистика по воронке

### Webhooks

#### POST `/webhooks/telegram`
Webhook для Telegram бота

#### POST `/webhooks/payment/notification`
Webhook для уведомлений об оплате
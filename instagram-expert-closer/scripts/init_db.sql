-- Инициализация базы данных

-- Создание расширений
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Ниши
CREATE TABLE IF NOT EXISTS niches (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    keywords TEXT[] DEFAULT '{}',
    description TEXT,
    priority INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP
);

-- Источники для парсинга
CREATE TABLE IF NOT EXISTS parse_sources (
    id SERIAL PRIMARY KEY,
    niche_id INTEGER REFERENCES niches(id) ON DELETE CASCADE,
    source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('influencer', 'hashtag', 'location', 'explore')),
    source_value VARCHAR(255) NOT NULL,
    priority INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    last_parsed_at VARCHAR(50),
    experts_found INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP
);

-- Instagram аккаунты
CREATE TABLE IF NOT EXISTS instagram_accounts (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    proxy VARCHAR(255),
    user_agent TEXT,
    cookies JSONB,
    session_data JSONB,
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    is_warmed_up BOOLEAN DEFAULT false,
    last_used_at TIMESTAMP,
    daily_actions_count INTEGER DEFAULT 0,
    max_daily_actions INTEGER DEFAULT 200,
    current_status VARCHAR(20) DEFAULT 'ready' CHECK (current_status IN ('ready', 'parsing', 'messaging', 'blocked', 'warming', 'error')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP
);

-- Статистика Instagram аккаунтов
CREATE TABLE IF NOT EXISTS instagram_account_stats (
    id SERIAL PRIMARY KEY,
    account_id INTEGER REFERENCES instagram_accounts(id) ON DELETE CASCADE,
    date DATE DEFAULT CURRENT_DATE,
    profiles_viewed INTEGER DEFAULT 0,
    followers_parsed INTEGER DEFAULT 0,
    posts_analyzed INTEGER DEFAULT 0,
    messages_sent INTEGER DEFAULT 0,
    messages_received INTEGER DEFAULT 0,
    actions_blocked INTEGER DEFAULT 0,
    captchas_encountered INTEGER DEFAULT 0,
    total_actions INTEGER DEFAULT 0,
    success_rate INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Эксперты
CREATE TABLE IF NOT EXISTS experts (
    id SERIAL PRIMARY KEY,
    
    -- Основное
    instagram_username VARCHAR(100) UNIQUE NOT NULL,
    instagram_url VARCHAR(255),
    instagram_user_id BIGINT,
    full_name VARCHAR(255),
    
    -- Метрики Instagram
    instagram_followers INTEGER,
    instagram_following INTEGER,
    instagram_posts_count INTEGER,
    instagram_bio TEXT,
    instagram_category VARCHAR(100),
    instagram_is_business BOOLEAN DEFAULT false,
    instagram_business_email VARCHAR(255),
    instagram_business_phone VARCHAR(50),
    instagram_website VARCHAR(500),
    instagram_profile_pic_url TEXT,
    instagram_is_private BOOLEAN DEFAULT false,
    
    -- Telegram
    telegram_links_found JSONB,
    telegram_channel_username VARCHAR(100),
    telegram_channel_id BIGINT,
    telegram_subscribers INTEGER,
    telegram_24h_views_avg INTEGER,
    telegram_description TEXT,
    has_telegram_sales BOOLEAN DEFAULT false,
    telegram_sales_signals JSONB,
    
    -- Аналитика контента
    instagram_stories_24h_estimate INTEGER,
    instagram_top_posts JSONB,
    instagram_content_gaps JSONB,
    instagram_virality_score DECIMAL(5,2),
    instagram_consistency_score DECIMAL(5,2),
    
    -- Скоринг
    sales_intent_score DECIMAL(5,2),
    overall_priority_score DECIMAL(5,2),
    psychotype VARCHAR(20),
    
    -- Ниша
    niche_id INTEGER REFERENCES niches(id) ON DELETE SET NULL,
    niche_confidence DECIMAL(3,2),
    sub_niches TEXT[],
    
    -- Сгенерированный контент
    generated_hooks JSONB,
    generated_offer TEXT,
    offer_template_used VARCHAR(50),
    
    -- Статус воронки
    funnel_status VARCHAR(30) DEFAULT 'discovered' CHECK (funnel_status IN (
        'discovered', 'analyzed', 'ready_for_outreach', 'offer_sent',
        'in_dialog', 'objection_handling', 'call_scheduled',
        'call_completed_yes', 'call_completed_no', 'payment_pending',
        'payment_received', 'closed_won', 'closed_lost', 'blacklist'
    )),
    
    -- Коммуникация
    outreach_message_sent TEXT,
    outreach_sent_at TIMESTAMP,
    outreach_account_used INTEGER REFERENCES instagram_accounts(id) ON DELETE SET NULL,
    last_message_at TIMESTAMP,
    last_message_from_expert BOOLEAN DEFAULT false,
    dialog_summary TEXT,
    
    -- Созвоны
    call_scheduled_at TIMESTAMP,
    call_timezone VARCHAR(50),
    call_duration_minutes INTEGER,
    call_notes TEXT,
    call_outcome VARCHAR(10) CHECK (call_outcome IN ('+', '-', NULL)),
    
    -- Оплата
    payment_expected_amount DECIMAL(10,2) DEFAULT 15000,
    payment_currency VARCHAR(3) DEFAULT 'RUB',
    payment_status VARCHAR(20) DEFAULT 'not_requested' CHECK (payment_status IN (
        'not_requested', 'requested', 'expert_claims_paid',
        'confirmed_by_admin', 'rejected_by_admin'
    )),
    payment_claimed_at TIMESTAMP,
    payment_confirmed_at TIMESTAMP,
    payment_confirmed_by VARCHAR(10) CHECK (payment_confirmed_by IN ('+', '-', NULL)),
    
    -- Метаданные
    discovered_at TIMESTAMP DEFAULT NOW(),
    discovered_by_source VARCHAR(255),
    discovered_by_account_id INTEGER REFERENCES instagram_accounts(id) ON DELETE SET NULL,
    closed_at TIMESTAMP,
    closed_by VARCHAR(10) CHECK (closed_by IN ('+', '-', NULL)),
    
    -- Дополнительно
    other_contacts JSONB,
    notes TEXT,
    tags TEXT[],
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Логи диалогов
CREATE TABLE IF NOT EXISTS dialog_logs (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id) ON DELETE CASCADE,
    direction VARCHAR(10) NOT NULL CHECK (direction IN ('incoming', 'outgoing')),
    message_text TEXT,
    message_type VARCHAR(20) CHECK (message_type IN ('offer', 'objection', 'scheduling', 'payment', 'other')),
    message_metadata JSONB,
    sent_at TIMESTAMP DEFAULT NOW(),
    response_time_seconds INTEGER,
    automated BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Слоты для созвонов
CREATE TABLE IF NOT EXISTS call_slots (
    id SERIAL PRIMARY KEY,
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    start_time VARCHAR(5) NOT NULL,
    end_time VARCHAR(5) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    buffer_minutes INTEGER DEFAULT 15,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Запланированные созвоны
CREATE TABLE IF NOT EXISTS scheduled_calls (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id) ON DELETE CASCADE,
    slot_start TIMESTAMP NOT NULL,
    slot_end TIMESTAMP NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    calendar_event_id VARCHAR(255),
    reminder_sent BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Индексы для оптимизации
CREATE INDEX IF NOT EXISTS idx_experts_funnel_status ON experts(funnel_status);
CREATE INDEX IF NOT EXISTS idx_experts_priority ON experts(overall_priority_score DESC);
CREATE INDEX IF NOT EXISTS idx_experts_niche ON experts(niche_id);
CREATE INDEX IF NOT EXISTS idx_experts_discovered ON experts(discovered_at DESC);
CREATE INDEX IF NOT EXISTS idx_experts_updated ON experts(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_experts_telegram ON experts(telegram_channel_username) WHERE telegram_channel_username IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_experts_payment_status ON experts(payment_status);

CREATE INDEX IF NOT EXISTS idx_dialog_logs_expert ON dialog_logs(expert_id, sent_at DESC);
CREATE INDEX IF NOT EXISTS idx_scheduled_calls_upcoming ON scheduled_calls(slot_start, status) WHERE status = 'scheduled';
CREATE INDEX IF NOT EXISTS idx_parse_sources_active ON parse_sources(is_active, priority);

-- Триггер для обновления updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_experts_updated_at BEFORE UPDATE ON experts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_niches_updated_at BEFORE UPDATE ON niches
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_accounts_updated_at BEFORE UPDATE ON instagram_accounts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Вставка начальных данных
INSERT INTO call_slots (day_of_week, start_time, end_time) VALUES
(0, '10:00', '11:00'),
(0, '14:00', '15:00'),
(0, '16:00', '17:00'),
(1, '10:00', '11:00'),
(1, '14:00', '15:00'),
(1, '16:00', '17:00'),
(2, '10:00', '11:00'),
(2, '14:00', '15:00'),
(2, '16:00', '17:00'),
(3, '10:00', '11:00'),
(3, '14:00', '15:00'),
(3, '16:00', '17:00'),
(4, '10:00', '11:00'),
(4, '14:00', '15:00')
ON CONFLICT DO NOTHING;
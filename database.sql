
-- База данных для бота


-- 1. Таблица пользователей (users)
-- Хранит информацию о игроках, привязанную к Telegram ID.
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) NOT NULL UNIQUE,     -- Никнейм игрока
    password_hash VARCHAR(255) NOT NULL,        -- Хешированный пароль (Argon2)
    telegram_id BIGINT NOT NULL UNIQUE,         -- Уникальный ID из Telegram (@username)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    registered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Таблица игр (games)
-- Хранит активные и завершённые сессии игры конкретного пользователя.
CREATE TABLE IF NOT EXISTS games (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID REFERENCES users(id) ON DELETE CASCADE, -- Связь с пользователем
    score INT DEFAULT 0,                           -- Текущий счет
    status ENUM('active', 'finished') DEFAULT 'active', -- Статус: идет или закончена
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    finished_at TIMESTAMP WITH TIME ZONE
);

-- 3. Таблица вопросов в игре (game_questions)
-- Хранит вопросы, генерированные для конкретной игры.
CREATE TABLE IF NOT EXISTS game_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID REFERENCES games(id) ON DELETE CASCADE, -- Связь с игрой
    question_text TEXT NOT NULL,                    -- Текст вопроса
    options_json JSONB NOT NULL,                    -- Массив вариантов ответов: [{"text": "...", "is_correct": true}, ...]
    answer_json JSONB NOT NULL                      -- Правильный ответ: {"correct_option_index": 1}
);

-- 4. Таблица ответов игрока (game_answers)
-- Хранит результаты ответов игрока на каждый вопрос.
CREATE TABLE IF NOT EXISTS game_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID REFERENCES games(id) ON DELETE CASCADE,
    question_id UUID REFERENCES game_questions(id) ON DELETE CASCADE,
    option_index INT NOT NULL CHECK(option_index >= 0 AND option_index <= 3), -- Номер выбранного ответа (0-3)
    is_correct BOOLEAN NOT NULL,                   -- Был ли ответ верным
    answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. Таблица соглашений (agreements)
-- Хранит факт принятия условий соглашения каждым пользователем.
CREATE TABLE IF NOT EXISTS agreements (
    id SERIAL PRIMARY KEY,                         -- Простой целочисленный ID для удобства
    text TEXT NOT NULL,                            -- Текст условий соглашения
    accepted_by_user UUID REFERENCES users(id)    -- Кто принял условия
);

-- ==========================================
-- ИНДЕКСЫ ДЛЯ ПРОИЗВОДИТЕЛЬНОСТИ
-- ==========================================
-- Быстрый поиск по игрокам
CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id);

-- Быстрый поиск вопросов по игре
CREATE INDEX IF NOT EXISTS idx_game_questions_game ON game_questions(game_id);

-- Быстрый поиск ответов по игре и вопросу
CREATE INDEX IF NOT EXISTS idx_game_answers_game ON game_answers(game_id);
CREATE INDEX IF NOT EXISTS idx_game_answers_question ON game_answers(question_id);

-- Быстрый поиск пользователя по Telegram ID
CREATE INDEX IF NOT EXISTS idx_users_telegram ON users(telegram_id);
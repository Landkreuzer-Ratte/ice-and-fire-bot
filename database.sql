--исправил вроде enum и прочее но надо проверить спаааааааааааааааааааать
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE game_status AS ENUM ('active', 'finished');

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) NOT NULL UNIQUE,     -- Никнейм игрока
    password_hash VARCHAR(255) NOT NULL,        -- Хешированный пароль (Argon2)
    telegram_id BIGINT NOT NULL UNIQUE,      -- никальный ID из Telegram (@username)
39 |answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();
    registered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
-- Таблица игр
-- Хранит активные и завершённые сессии игры конкретного пользователя.
CREATE TABLE IF NOT EXISTS games (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID REFERENCES users(id) ON DELETE CASCADE, -- Связь с пользователем
    status game_status DEFAULT 'active', -- Статус: 'active' или 'finished'
    score INT DEFAULT 0,   -- Текущий счет
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    finished_at TIMESTAMP WITH TIME ZONE
);
-- Хранит вопросы, генерированные для конкретной игры.
CREATE TABLE IF NOT EXISTS game_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID REFERENCES games(id) ON DELETE CASCADE, -- Связь с игрой
    question_text TEXT NOT NULL,  -- Текст вопроса
    options_json JSONB NOT NULL,    -- Массив вариантов ответов: [{"text": "...", "is_correct": true}, ...]
    answer_json JSONB NOT NULL    -- Правильный ответ: {"correct_option_index": 1}
);

CREATE TABLE IF NOT EXISTS game_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID REFERENCES games(id) ON DELETE CASCADE,
    question_id UUID REFERENCES game_questions(id) ON DELETE CASCADE,
    option_index INT NOT NULL CHECK(option_index >= 0 AND option_index <= 3), -- Номер выбранного ответа (0-3)
    is_correct BOOLEAN NOT NULL, -- Был ли ответ верным
    answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
-- Таблица соглашений
-- Хранит факт принятия условий соглашения каждым пользователем.
CREATE TABLE IF NOT EXISTS agreements (
    id SERIAL PRIMARY KEY,-- Простой целочисленный ID для удобства хотя serial же ненажен говорили может поменть лучше на generatae? позже рещк
    text TEXT NOT NULL,  -- Текст условий соглашения
    accepted_by_user UUID REFERENCES users(id)  -- ыКто принял условия
);

-- Быстрый поиск по игрокам
CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id);

-- Быстрый поиск вопросов по игре
CREATE INDEX IF NOT EXISTS idx_game_questions_game ON game_questions(game_id);

-- Быстрый поиск ответов по игре и вопросу
CREATE INDEX IF NOT EXISTS idx_game_answers_game ON game_answers(game_id);
CREATE INDEX IF NOT EXISTS idx_game_answers_question ON game_answers(question_id);

-- Быстрый поиск пользователя по Telegram ID
CREATE INDEX IF NOT EXISTS idx_users_telegram ON users(telegram_id);
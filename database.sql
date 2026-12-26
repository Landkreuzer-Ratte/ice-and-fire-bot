-- Пароль роли задаётся отдельно
-- ALTER ROLE ice_and_fire_app PASSWORD '<пароль из .env>';

CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'game_status') THEN
        CREATE TYPE game_status AS ENUM ('active', 'finished');
    END IF;
END$$;

-- Никнейм игрока, пароль (Argon2) и Telegram ID
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    telegram_id BIGINT NOT NULL UNIQUE,
    registered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Игровые сессии
CREATE TABLE IF NOT EXISTS games (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status game_status NOT NULL DEFAULT 'active',
    score INT NOT NULL DEFAULT 0,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    finished_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT chk_game_status_finished CHECK (
        (status = 'active' AND finished_at IS NULL)
        OR (status = 'finished' AND finished_at IS NOT NULL)
    )
);

-- Вопросы конкретной игры. position задаёт порядок выдачи
CREATE TABLE IF NOT EXISTS game_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    position INT NOT NULL DEFAULT 0,
    question_text TEXT NOT NULL,
    options_json JSONB NOT NULL,
    answer_json JSONB NOT NULL,
    UNIQUE (id, game_id)
);


CREATE TABLE IF NOT EXISTS game_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    game_id UUID NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    question_id UUID NOT NULL,
    option_index INT NOT NULL CHECK (option_index >= 0),
    is_correct BOOLEAN NOT NULL,
    answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE (game_id, question_id),
    FOREIGN KEY (question_id, game_id)
        REFERENCES game_questions(id, game_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agreements (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version INT NOT NULL UNIQUE,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_agreements (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    agreement_id INT NOT NULL REFERENCES agreements(id) ON DELETE RESTRICT,
    accepted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (user_id, agreement_id)
);

CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id);
CREATE INDEX IF NOT EXISTS idx_game_questions_game
    ON game_questions(game_id, position);

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ice_and_fire_app') THEN
        CREATE ROLE ice_and_fire_app LOGIN;
    END IF;
END$$;

GRANT CONNECT ON DATABASE ice_and_fire_bot TO ice_and_fire_app;
GRANT USAGE, CREATE ON SCHEMA public TO ice_and_fire_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO ice_and_fire_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ice_and_fire_app;

INSERT INTO agreements (version, text)
VALUES (
    1,
    'ПОЛЬЗОВАТЕЛЬСКОЕ СОГЛАШЕНИЕ

1. Общие положения
1.1. Настоящее Соглашение определяет условия использования Telegram-бота «Song of Ice and Fire Quiz» (далее — Бот).
1.2. Начало использования Бота означает согласие Пользователя с условиями Соглашения.

2. Предмет соглашения
2.1. Бот предоставляет Пользователю возможность проходить викторину по мотивам вселенной «Песнь Льда и Пламени» в развлекательных целях.
2.2. Бот не является официальным продуктом правообладателей вселенной.

3. Права и обязанности Пользователя
3.1. Пользователь обязуется не использовать Бот для противоправных действий, не пытаться нарушить его работу, не создавать чрезмерную нагрузку.
3.2. Пользователь понимает, что результаты викторины носят развлекательный характер и не являются оценкой знаний или профессиональной аттестацией.

4. Права и обязанности Администрации
4.1. Администрация вправе изменять условия Соглашения, уведомляя Пользователя через Бот.
4.2. Администрация вправе приостановить доступ Пользователя при нарушении Соглашения.

5. Ответственность
5.1. Бот предоставляется «как есть». Администрация не гарантирует бесперебойную работу и не несёт ответственности за возможные перерывы в работе.
5.2. Администрация не несёт ответственности за действия Пользователя, совершённые с использованием Бота.

6. Заключительные положения
6.1. Соглашение вступает в силу с момента начала использования Бота.
6.2. К отношениям сторон применяется законодательство Российской Федерации.
6.3. амогус тунтунтун

СОГЛАСИЕ НА ОБРАБОТКУ ПЕРСОНАЛЬНЫХ ДАННЫХ
(надо бы отдельно по законам но и так сойдёт а то кнопки преедельывть придется)
Пользователь, используя Telegram-бот «Song of Ice and Fire Quiz», даёт согласие на обработку своих персональных данных на следующих условиях:

1. Оператор: тополь-M 
2. Цель обработки: проведение викторины, ведение статистики и рейтинга игроков.
3. Перечень данных: Telegram ID, username, игровая статистика (количество правильных ответов, набранные очки, дата и время игр).
4. Перечень действий: сбор, запись, систематизация, хранение, использование, обезличивание, удаление.
5. Срок хранения: 8 (восемь) лет с момента последней активности Пользователя.
6. Порядок отзыва: Пользователь может отозвать согласие, направив сообщение Администрации по почте bibus@bibus.com. После отзыва данные будут удалены в течение 30 дней.
7. Согласие действует с момента начала использования Бота.
'
)
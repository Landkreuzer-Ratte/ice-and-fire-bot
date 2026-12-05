CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) NOT NULL UNIQUE,     -- Никнейм игрока
    password_hash VARCHAR(255) NOT NULL,        -- Хешированный пароль (Argon2)
    telegram_id BIGINT NOT NULL UNIQUE,       -- Уникальный ID из Telegram
    registered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
 

--CREATE TYPE game_status AS ENUM ('active', 'finished');

-- Хранит активные и завершённые сессии игры конкретного пользователя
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

-- Хранит вопросы, сгенерированные для конкретной игры
  CREATE TABLE IF NOT EXISTS game_questions (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      game_id UUID NOT NULL REFERENCES games(id) ON DELETE CASCADE,
      question_text TEXT NOT NULL,
      options_json JSONB NOT NULL, -- Массив вариантов: [{"text": "...", "is_correct": true}, ...]
      answer_json JSONB NOT NULL, -- Правильный ответ: {"correct_option_index": 1}
      UNIQUE (id, game_id) -- предотвращаем конфликт ответов
  );

  CREATE TABLE IF NOT EXISTS game_answers (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      game_id UUID NOT NULL,
      question_id UUID NOT NULL,
      option_index INT NOT NULL CHECK (option_index >= 0), 
      is_correct BOOLEAN NOT NULL,
      answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
      UNIQUE (game_id, question_id),
      FOREIGN KEY (question_id, game_id) REFERENCES game_questions(id, game_id) ON DELETE CASCADE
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
CREATE INDEX IF NOT EXISTS idx_game_questions_game ON game_questions(game_id);
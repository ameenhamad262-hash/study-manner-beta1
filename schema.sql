CREATE TABLE IF NOT EXISTS users (id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, salt TEXT NOT NULL, password_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS logins (token_hash TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id), expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS subjects (id BIGSERIAL PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id), name TEXT NOT NULL, UNIQUE(user_id,name));
CREATE TABLE IF NOT EXISTS tasks (id BIGSERIAL PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id), subject_id BIGINT NOT NULL REFERENCES subjects(id), title TEXT NOT NULL, kind TEXT NOT NULL, priority TEXT NOT NULL, deadline TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending', reminder_enabled INTEGER NOT NULL DEFAULT 0, deleted INTEGER NOT NULL DEFAULT 0, crossed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS study_sessions (id BIGSERIAL PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id), subject_id BIGINT NOT NULL REFERENCES subjects(id), task_id BIGINT REFERENCES tasks(id), title TEXT NOT NULL, starts_at TEXT NOT NULL, planned_minutes INTEGER NOT NULL, actual_minutes INTEGER);
CREATE TABLE IF NOT EXISTS reminders (id BIGSERIAL PRIMARY KEY, task_id BIGINT NOT NULL UNIQUE REFERENCES tasks(id), user_id BIGINT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL, read_at TEXT);
CREATE INDEX IF NOT EXISTS tasks_owner ON tasks(user_id,deleted,deadline);
CREATE INDEX IF NOT EXISTS sessions_owner ON study_sessions(user_id,starts_at);

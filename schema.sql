PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS accounts (
  uid          TEXT PRIMARY KEY,
  password     TEXT NOT NULL,
  token        TEXT,
  token_at     TEXT,
  state        TEXT NOT NULL DEFAULT 'registered',
  level        INTEGER NOT NULL DEFAULT 1,
  xp           INTEGER NOT NULL DEFAULT 0,
  region       TEXT NOT NULL,
  device_id    TEXT,
  squad_id     INTEGER,
  paused       INTEGER NOT NULL DEFAULT 0,
  matches_today INTEGER NOT NULL DEFAULT 0,
  glory_today   INTEGER NOT NULL DEFAULT 0,
  last_match   TEXT,
  ban_reason   TEXT,
  created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_state ON accounts(state, paused);

CREATE TABLE IF NOT EXISTS squad (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS daily_cap (
  uid TEXT NOT NULL, day TEXT NOT NULL,
  matches INTEGER NOT NULL, glory INTEGER NOT NULL,
  PRIMARY KEY (uid, day)
);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  level TEXT NOT NULL, msg TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events ON events(id DESC);

CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT NOT NULL);
INSERT OR IGNORE INTO settings VALUES ('day', date('now'));

-- Development migration only. Apply to a backed-up, persistent private database.
-- Never commit the database or user data to GitHub.
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS accounts (
  account_id TEXT PRIMARY KEY,
  email TEXT NOT NULL COLLATE NOCASE UNIQUE,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  verified_at TEXT,
  role TEXT NOT NULL DEFAULT 'player' CHECK(role IN ('player','owner'))
);
CREATE UNIQUE INDEX IF NOT EXISTS accounts_single_owner
ON accounts(role) WHERE role = 'owner';
-- Store only hashes of randomly generated session and email tokens.
CREATE TABLE IF NOT EXISTS account_sessions (
  token_hash TEXT PRIMARY KEY,
  account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
  expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS account_email_tokens (
  token_hash TEXT PRIMARY KEY,
  account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
  expires_at INTEGER NOT NULL,
  consumed_at INTEGER
);
CREATE INDEX IF NOT EXISTS account_sessions_expiry ON account_sessions(expires_at);
CREATE INDEX IF NOT EXISTS account_email_tokens_expiry ON account_email_tokens(expires_at);
-- Existing review tables remain unchanged. Ownership migration requires
-- verified authorization; do not trust client-supplied visitor IDs.
-- Owner role must be provisioned privately on the server, never by signup.

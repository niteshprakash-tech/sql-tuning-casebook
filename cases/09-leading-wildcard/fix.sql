-- Index every three-character piece of the text (contrib extension, shipped with PostgreSQL).
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX txn_narration_trgm_ix ON transactions USING gin (narration gin_trgm_ops);

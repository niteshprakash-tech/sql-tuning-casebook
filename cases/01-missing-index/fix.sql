-- Equality column first, range column second.
CREATE INDEX txn_account_time_ix ON transactions (account_id, txn_at);

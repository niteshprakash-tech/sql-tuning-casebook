-- Give one payment a known reference number to search for.
UPDATE transactions SET narration = 'NEFT/482915037766/PAYMENT' WHERE txn_id = 12345;

-- This index serves LIKE 'NEFT/4829%', but not a pattern that starts with %.
CREATE INDEX txn_narration_prefix_ix ON transactions (narration text_pattern_ops);
ANALYZE transactions;

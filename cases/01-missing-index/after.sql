-- One account's statement for a quarter.
SELECT txn_id, txn_at, channel, dr_cr, amount
FROM transactions
WHERE account_id = 462
  AND txn_at >= TIMESTAMP '2025-04-01'
  AND txn_at <  TIMESTAMP '2025-07-01'
ORDER BY txn_at;

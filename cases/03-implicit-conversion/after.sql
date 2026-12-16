SELECT txn_id, account_id, amount, status
FROM transactions
WHERE txn_id = 12345::bigint;

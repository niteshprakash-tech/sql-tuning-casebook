-- Page 1,001 of the transaction list, 20 rows per page.
SELECT txn_id, txn_at, channel, amount
FROM transactions
ORDER BY txn_id
LIMIT 20 OFFSET 20000;

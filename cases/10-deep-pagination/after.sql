-- 20000 is the last txn_id on the previous page.
SELECT txn_id, txn_at, channel, amount
FROM transactions
WHERE txn_id > 20000
ORDER BY txn_id
LIMIT 20;

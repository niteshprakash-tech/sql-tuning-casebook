-- What the server sees when a driver binds a decimal type (Java BigDecimal,
-- Python Decimal) to a bigint key. The query text itself has no cast on txn_id.
SELECT txn_id, account_id, amount, status
FROM transactions
WHERE txn_id = 12345::numeric;

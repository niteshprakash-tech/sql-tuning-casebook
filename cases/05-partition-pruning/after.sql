SELECT channel, count(*) AS txns, sum(amount) AS total
FROM txn_part
WHERE txn_at >= TIMESTAMP '2025-06-01'
  AND txn_at <  TIMESTAMP '2025-07-01'
GROUP BY channel;

-- June totals by channel.
SELECT channel, count(*) AS txns, sum(amount) AS total
FROM txn_part
WHERE date_trunc('month', txn_at) = TIMESTAMP '2025-06-01'
GROUP BY channel;

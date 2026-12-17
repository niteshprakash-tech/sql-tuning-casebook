-- Today's payments by reply received.
SELECT r.reply, count(*) AS payments
FROM settlement_sent s
JOIN settlement_reply r ON r.txn_id = s.txn_id AND r.settle_date = s.settle_date
WHERE s.settle_date = DATE '2025-12-31'
GROUP BY r.reply;

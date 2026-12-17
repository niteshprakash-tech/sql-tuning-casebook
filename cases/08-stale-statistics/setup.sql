-- Payments sent for settlement and the replies received, both loaded once a day.
CREATE TABLE settlement_sent (
    txn_id       bigint     NOT NULL,
    settle_date  date       NOT NULL
);
CREATE TABLE settlement_reply (
    txn_id       bigint     NOT NULL,
    settle_date  date       NOT NULL,
    reply        varchar(8) NOT NULL
);
CREATE INDEX settlement_sent_date_ix ON settlement_sent (settle_date);
CREATE INDEX settlement_reply_date_ix ON settlement_reply (settle_date);

-- 99 earlier days, then statistics.
INSERT INTO settlement_sent
SELECT txn_id, DATE '2025-12-31' - (txn_id % 100)::integer
FROM transactions
WHERE txn_id % 100 <> 0;

INSERT INTO settlement_reply
SELECT txn_id, settle_date, CASE WHEN txn_id % 7 = 0 THEN 'RETURNED' ELSE 'SETTLED' END
FROM settlement_sent;

ANALYZE settlement_sent;
ANALYZE settlement_reply;

-- Today's load has the usual size, but a date the statistics have never seen.
INSERT INTO settlement_sent
SELECT txn_id, DATE '2025-12-31'
FROM transactions
WHERE txn_id % 100 = 0;

INSERT INTO settlement_reply
SELECT txn_id, settle_date, CASE WHEN txn_id % 7 = 0 THEN 'RETURNED' ELSE 'SETTLED' END
FROM settlement_sent
WHERE settle_date = DATE '2025-12-31';

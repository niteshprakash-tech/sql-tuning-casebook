-- A copy of transactions, range-partitioned by month.
CREATE TABLE txn_part (
    txn_id   bigint         NOT NULL,
    txn_at   timestamp      NOT NULL,
    channel  varchar(10)    NOT NULL,
    amount   numeric(14, 2) NOT NULL,
    status   varchar(10)    NOT NULL
) PARTITION BY RANGE (txn_at);

DO $$
DECLARE
    month_start date;
BEGIN
    FOR m IN 1..12 LOOP
        month_start := make_date(2025, m, 1);
        EXECUTE format(
            'CREATE TABLE txn_part_%s PARTITION OF txn_part FOR VALUES FROM (%L) TO (%L)',
            to_char(month_start, 'YYYYMM'), month_start, month_start + interval '1 month');
    END LOOP;
END
$$;

INSERT INTO txn_part
SELECT txn_id, txn_at, channel, amount, status FROM transactions;

ANALYZE txn_part;

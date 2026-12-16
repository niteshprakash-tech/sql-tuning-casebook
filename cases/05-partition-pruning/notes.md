# Partition pruning

| Full data set | Before | After |
|---|---|---|
| Partitions read | 12 | 1 |
| Pages read | 2,507 | 206 |
| Time (one run) | about 35 ms | about 7 ms |

## Problem

The table is partitioned by month and the query wants one month, yet it reads
the whole year. The filter wraps the partition key in `date_trunc`, and the
planner can only compare partition bounds with the bare key. Eleven of the
twelve scans return no rows.

## Fix

Write the month as a half-open range on `txn_at`. The planner then discards
eleven partitions before execution, and they are absent from the plan.

Use `>=` and `<` rather than `BETWEEN`: `BETWEEN '2025-06-01' AND '2025-06-30'`
stops at midnight and loses almost all of the last day.

## In Oracle

Check the `Pstart` and `Pstop` columns in `DBMS_XPLAN`: `1` and `12` with
`PARTITION RANGE ALL` means no pruning, while `PARTITION RANGE SINGLE` means one
partition. `KEY` means that the partition is chosen at run time from a bind
variable. `TRUNC(txn_date, 'MM') = ...` is the usual cause of lost pruning, and
the range rewrite is the same.

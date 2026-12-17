# Stale statistics

| Full data set | Before | After |
|---|---|---|
| Estimated / actual rows for today | 1 / 3,000 | about 3,000 / 3,000 |
| Join | Nested Loop, 8,997,000 pairs rejected | Hash Join |
| Pages read | 72,021 | 45 |
| Time (median of 5) | about 1,171 ms | about 1.6 ms |

## Problem

The same SQL was fast yesterday. Today's rows were loaded after the last
`ANALYZE`, so according to the statistics the date `2025-12-31` does not exist,
and the planner estimates 1 row from each table. For 1 row a nested loop is the
cheapest join. In reality it compares 3,000 rows with 3,000 rows.

The signal is in the plan: `rows=1` in the estimate next to `rows=3000` in the
actual figures. When the two differ by a factor of 1,000, check the statistics
before touching the query or adding an index.

Autovacuum may not help. It analyzes a table after roughly 10% of its rows have
changed (`autovacuum_analyze_scale_factor`), and a daily load here is only 1%.

## Fix

Run `ANALYZE` as the last step of the load job. The query does not change:
`before.sql` and `after.sql` are identical. With a correct estimate the planner
chooses a hash join, which reads each side once.

## In Oracle

This is the "out-of-range" predicate: a date above the column's recorded high
value gets a very low cardinality estimate. The default staleness threshold is
also 10%, and the automatic job runs only in the maintenance window, which may
come after the batch. Call `DBMS_STATS.GATHER_TABLE_STATS` at the end of the
load, or for a new partition `DBMS_STATS.COPY_TABLE_STATS`.

# Missing index

| Full data set | Before | After |
|---|---|---|
| Access path | Seq Scan | Bitmap Index Scan on `txn_account_time_ix` |
| Pages read | 3,800 | 9 |
| Time (one run) | about 14 ms | under 0.1 ms |

## Problem

`transactions` has no index on `account_id`, so an account statement reads all
300,000 rows to return 6. The plan shows it as `Rows Removed by Filter: 299994`.

A foreign key does not help: PostgreSQL indexes the referenced primary key, not
the referencing column. Oracle behaves the same way.

## Fix

A composite index on `(account_id, txn_at)`. The equality column goes first, so
the matching entries sit next to each other and the date range narrows them
further. Both filters then appear in `Index Cond`. With the columns reversed,
the scan would have to read every account's entries for the quarter.

There is still a `Sort` node: for a handful of rows the planner prefers a bitmap
scan, which returns rows in table order, and sorting 6 rows costs nothing.

The price is slower inserts and more storage, so add an index for a query that
runs often, not for every column.

## In Oracle

The plan changes from `TABLE ACCESS FULL` to `INDEX RANGE SCAN` plus
`TABLE ACCESS BY INDEX ROWID`. On a live system, `CREATE INDEX ... ONLINE` avoids
blocking DML; the PostgreSQL equivalent is `CREATE INDEX CONCURRENTLY`.
Unindexed foreign keys have a second cost in Oracle: deleting a parent row can
take a table lock on the child.

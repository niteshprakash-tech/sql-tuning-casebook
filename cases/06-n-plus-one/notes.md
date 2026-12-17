# N+1 queries

| Full data set | Before | After |
|---|---|---|
| Access path | Seq Scan calling `customer_name()` 27,062 times | One Hash Join |
| Pages read | 81,496 | 526 |
| Time (median of 5) | about 99 ms | about 14 ms |

## Problem

One query fetches the accounts, then one more query per account fetches the
owner's name. Here the extra queries hide inside a function, and the plan does
not show them: it is a single `Seq Scan on accounts`. The clue is the page
count. `accounts` has 310 pages, but the scan touched 81,496.

The same pattern in application code is worse, because every lookup is also a
network round trip. Fetching the same rows from a Python loop took about 2.3 s
against 0.05 s for the join, with the client on the same machine as the
database. Each lookup on its own is fast, so a slow-query log never reports it;
look for a statement with a very high call count in `pg_stat_statements`.

## Fix

Ask for everything in one query. The join reads each table once, so the cost no
longer grows by one lookup per row.

The join is equivalent only because every account has a customer (a `NOT NULL`
foreign key). If the parent could be missing, it would have to be a `LEFT JOIN`:
the function returns `NULL` for a missing customer, but an inner join drops the
row.

## In Oracle

The same trap is a PL/SQL function called in a select list, where every call
also switches between the SQL and PL/SQL engines. The inner query shows up in
`V$SQL` as its own statement with a huge `EXECUTIONS` count. If the function has
to stay, `(SELECT customer_name(a.customer_id) FROM dual)` lets Oracle cache
results for repeated inputs. In PL/SQL loops, use a join or `BULK COLLECT`.

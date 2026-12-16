# Function on an indexed column

| Full data set | Before | After |
|---|---|---|
| Access path | Seq Scan | Index Scan on `customers_email_lower_ix` |
| Pages read | 216 | 3 |
| Time (one run) | about 6 ms | under 0.1 ms |

## Problem

`customers.email` is indexed, but the query filters on `lower(email)`. The index
is ordered by `email`, not by `lower(email)`, so it cannot be used.

The estimate is wrong too: the planner has no statistics on the expression and
falls back to a default guess of 0.5% (100 rows; the answer is 1). In a larger
query that guess can also lead to a bad join method.

## Fix

Index the expression itself, then run `ANALYZE` so that the planner also gets
statistics on it. The query does not change.

When the function can be removed from the column, do that instead; it needs no
new index. The usual example is `txn_at::date = DATE '2025-06-15'`, which can be
written as `txn_at >= DATE '2025-06-15' AND txn_at < DATE '2025-06-16'`.

## In Oracle

The same problem appears with `UPPER(name)` and `TRUNC(txn_date)`. The fix is a
function-based index: `CREATE INDEX ... ON customers (LOWER(email))`. Oracle
stores it as a hidden virtual column, so gather table statistics after creating
it. For dates, prefer the range form over `TRUNC`.

# Join order

| Full data set | Before | After |
|---|---|---|
| First join | `transactions` with `accounts` (300,000 rows) | `customers` with `accounts` (2 rows) |
| Pages read | 4,113, plus 2,145 written to temporary files | 27 |
| Time (median of 5) | about 209 ms | about 0.05 ms |

## Problem

The query wants one customer's 14 transactions. `AS MATERIALIZED` makes the
database finish the CTE first, so it joins every transaction to its account,
spills the result to disk, and only then looks at the customer filter. All the
needed indexes exist, but a filter outside the CTE cannot reach them.

## Fix

Write one flat join. The planner is then free to start from the most selective
condition (one customer by email), step to that customer's 2 accounts, and read
about 7 transactions for each through `txn_account_ix`. The order in which the
tables are written does not matter: `after.sql` still names `transactions`
first.

Good join order means making the row count small early and keeping it small.

Two ways to hit this without writing `MATERIALIZED`:

- before PostgreSQL 12, every CTE was materialized;
- with more than `join_collapse_limit` tables (default 8), the planner does not
  try every order, so the written order starts to matter.

## In Oracle

Oracle normally merges a `WITH` block that is used once; the `MATERIALIZE` hint,
or a view it cannot merge, gives the same problem. The `ORDERED` hint is another
common cause: it was right when written, and data growth made it wrong. In
`DBMS_XPLAN.DISPLAY_CURSOR` with `ALLSTATS LAST`, look for the first step where
`A-Rows` is far larger than the final result. `LEADING(c a t)` can test a better
order before changing the query.

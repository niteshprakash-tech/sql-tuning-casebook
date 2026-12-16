# OR versus UNION

| Full data set | Before | After |
|---|---|---|
| Access path | Hash Join over two Seq Scans | Two index-driven Nested Loops |
| Pages read | 526 | 13 |
| Time (one run) | about 13 ms | about 0.1 ms |

## Problem

The `OR` joins conditions on two different tables. Neither can be applied before
the join: a row that fails the account-number test may still pass the email
test. So the database joins all 30,000 accounts to their customers and filters
afterwards, as `Rows Removed by Join Filter: 29997` shows.

## Fix

Split the query into one branch per condition. Each branch starts from its own
index and joins only the rows it found.

Use `UNION`, not `UNION ALL`: an account can match both conditions and must be
returned once. This is safe here because the select list includes the key
`account_id`. Without a key, `UNION` would also merge genuinely separate rows.

An `OR` on columns of *one* table usually needs no rewrite, because PostgreSQL
can combine two indexes with a `BitmapOr`.

## In Oracle

The optimizer can do this rewrite itself, shown as `CONCATENATION` or, from
12.2, `VW_ORE` (cost-based OR expansion). The `OR_EXPAND` hint asks for it. When
it does not happen, the manual `UNION` works the same way.

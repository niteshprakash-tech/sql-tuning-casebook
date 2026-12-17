# Deep pagination

| Full data set | Before | After |
|---|---|---|
| Rows read to return 20 | 20,020 | 20 |
| Pages read | 307 | 4 |
| Time (median of 5) | about 3.2 ms | about 0.03 ms |

## Problem

`OFFSET 20000` does not skip to row 20,001. The database reads the first 20,000
rows in order and throws them away, as `rows=20020` under the `Limit` node
shows. The right index is already used; the work is simply proportional to the
page number. Page 1 is instant, and each later page is a little slower.

## Fix

Keyset pagination: remember the last key on the page and ask for the rows after
it. The index goes straight to that key, so every page costs the same.

The sort key must be unique. To sort by a column with ties, add the primary key
as a tie-breaker and compare both together:

```sql
WHERE (branch_id, account_id) > (7, 1234)
ORDER BY branch_id, account_id
LIMIT 20;
```

With `branch_id` alone, the rows that share a branch with the last row would be
skipped.

There is a second benefit: if rows are inserted or deleted while a user is
paging, `OFFSET` can repeat or miss rows, and a keyset does not. The cost is
that users can only go to the next page, not jump to page 500.

## In Oracle

`OFFSET ... FETCH NEXT` (12c onwards) is run as a `ROW_NUMBER()` filter, shown
as `WINDOW NOSORT STOPKEY` or `WINDOW SORT PUSHED RANK`, with the same cost
growth. The older nested `ROWNUM` query behaves the same way. Keyset works, but
Oracle does not accept `(a, b) > (:a, :b)`, so write it out:
`a > :a OR (a = :a AND b > :b)`, plus `a >= :a` to give the index a start point.

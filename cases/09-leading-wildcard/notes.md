# Leading-wildcard LIKE

| Full data set | Before | After |
|---|---|---|
| Access path | Seq Scan | Bitmap Index Scan on `txn_narration_trgm_ix` |
| Pages read | 3,800 | 32 |
| Time (median of 5) | about 34 ms | about 0.9 ms |

## Problem

A B-tree index is sorted from the first character, like a phone book.
`LIKE 'NEFT/4829%'` can jump to the right place; `LIKE '%482915037766%'` gives
no starting point, so the existing index on `narration` is ignored and all
300,000 rows are read to find 1.

## Fix

A trigram index. `pg_trgm` splits each narration into three-character pieces
(`482`, `829`, `291`, ...) and indexes every piece. The search looks up the
pieces of the pattern, intersects the lists, and rechecks the rows that are
left. The query does not change.

Limits to know:

- the pattern needs at least three characters in a row to be useful;
- a GIN index is slower to maintain than a B-tree, because one new row adds
  many entries. Size depends on the text: here both indexes take about 14 MB,
  but free text with more variety can make the trigram index much larger.

If users always search by the reference number, a better design is to store it
in its own column with an ordinary index. The trigram index is for text whose
structure you do not control.

## In Oracle

The plan shows `TABLE ACCESS FULL`, or a scan of the whole index, which still
checks every entry. There is no direct trigram equivalent: the usual choice
is an Oracle Text `CONTEXT` index queried with `CONTAINS`. For a pattern with a
wildcard only at the front (`'%7766'`), a function-based index on
`REVERSE(narration)` turns it into a prefix search.

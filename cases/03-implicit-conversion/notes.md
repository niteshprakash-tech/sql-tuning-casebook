# Implicit conversion

| Full data set | Before | After |
|---|---|---|
| Access path | Seq Scan | Index Scan on `transactions_pkey` |
| Pages read | 3,800 | 4 |
| Time (one run) | about 26 ms | under 0.1 ms |

## Problem

A primary-key lookup scans the whole table. `txn_id` is `bigint`, but the value
arrives as `numeric`, which is what a driver sends for a Java `BigDecimal` or a
Python `Decimal`. PostgreSQL converts the `bigint` side, so the plan shows

    Filter: ((txn_id)::numeric = '12345'::numeric)

This is a function on the column again, but one that nobody wrote. It is easy to
miss because the same query typed into `psql` with a plain `12345` is fast.

## Fix

Bind the value with the column's own type (`long` or `int`). The database needs
no change. `test_decimal_bind_from_python_causes_the_conversion` reproduces the
problem from Python.

## In Oracle

The classic form is a number compared with a `VARCHAR2` column:
`WHERE account_no = 80000000143`. Oracle applies `TO_NUMBER(account_no)`, which
disables the index and raises ORA-01722 if any value it reaches is not numeric.
Look for `TO_NUMBER` or `INTERNAL_FUNCTION` in the predicate section of
`DBMS_XPLAN`. PostgreSQL refuses that comparison with an error.

Oracle `NUMBER` columns do not have the `bigint`/`numeric` version of this
problem, so it can first appear after a migration to PostgreSQL.

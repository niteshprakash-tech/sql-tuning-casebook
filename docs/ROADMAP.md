# Roadmap

Target completion: 2026-12-18

- [x] Base schema (branches, customers, accounts, transactions) and a repeatable synthetic data generator
- [x] Case runner: load a case folder, run setup/before/fix/after, capture EXPLAIN (ANALYZE, BUFFERS) plans and timings
- [x] Cases 1-3: missing index, function on indexed column, implicit conversion (with tests)
- [x] GitHub Actions CI: PostgreSQL service container, run pytest
- [x] Cases 4-5: OR vs UNION, partition pruning (with tests)
- [x] Cases 6-7: N+1 queries, join order (with tests)
- [x] Cases 8-10: stale statistics, leading-wildcard LIKE, deep pagination (with tests)
- [x] CLI (`casebook list`, `casebook run`) and a Markdown before/after report
- [x] README: summary, quick start, sample output, layout, tests, why I built it

Status: complete

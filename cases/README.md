# Cases

One folder per case, named `NN-short-name`, each containing:

| File | Purpose |
|---|---|
| `setup.sql` | Puts the database into the "slow" state for this case |
| `before.sql` | The slow query |
| `fix.sql` | The change: an index, fresh statistics, or nothing if only the query changes |
| `after.sql` | The tuned query |
| `notes.md` | What the plan shows, why the fix works, and the Oracle equivalent |

# Maintenance checks

Every scheduled maintenance run answers each check yes or no and writes the answers to `docs/maintenance_log.md`. A run that cannot answer yes to all of them opens no pull request and reports why.

| # | Check | How |
| :-: | --- | --- |
| 1 | All tests pass on Python 3.12 | `uv run pytest` |
| 2 | Lint is clean | `uv run ruff check src tests` |
| 3 | No forecast uses its own day | `test_rolling_uses_only_the_past` passes |
| 4 | The demo reproduces the committed tables | `uv run plimsoll demo --out /tmp/demo` equals `demo/output/` to 6 decimals |
| 5 | Every method in `var.METHODS` appears in `docs/methodology.md` with a source | grep |
| 6 | No secrets, account numbers or real positions in the diff | review of `git diff` |

# AGENTS.md — Plimsoll

Market-risk engine (VaR, ES, backtests, allocation, limits) published as Derek's public risk-management lab; Derek-portfolio's middle office calls it as a library.

## Project facts

| Item | Value |
| --- | --- |
| Run | `uv sync --extra dev` · `uv run pytest` · `uv run ruff check src tests` · `uv run plimsoll demo` |
| Data | Demo data are simulated in `src/plimsoll/demo.py`; `demo/output/` holds the committed demo tables; `db/data/` (local PostgreSQL volume) is gitignored |
| Python | 3.14 via uv — `pyproject.toml` + `uv.lock` |
| Do not touch | `docs/methodology.md` sources and the pinning tests: a formula changes only with its test and its citation |

## Gotchas

- VaR and ES are **positive losses**; returns are gains-positive. `level` is the confidence level (0.99), the tail probability is `1 - level` (use `var._tail` to avoid 1 - 0.95 = 0.05000000000000004).
- A forecast for day t may use returns before t only. `tests/test_engine.py::test_rolling_uses_only_the_past` must pass after any change to `var.py`.
- The G7-VaR thesis code kept three thesis-specific test choices; this package follows the papers instead (see `backtest.py` docstring). Do not port the thesis variants back.
- This repository is public: no real positions, no account data, no licensed vendor data (Bloomberg, Refinitiv), nothing from Derek's employer.

## House rules not visible from the code

1. No silent fallbacks in numeric code: fail fast (skill 05 §5).
2. Every new method lands with its formula and citation in `docs/methodology.md` and a test that pins it.
3. Agents commit locally on `main`; the owner pushes; no pull requests unless asked (Derek-skills 03 §5.1).
4. Ask Derek before deleting data, force-pushing, or publishing anything.

## Skills

Derek's skills are installed platform-side and trigger on demand. Master repo: `D:\Github-2026\Derek-skills` (GitHub `zihjyunderek/Derek-skills`); skills 05, 16, 17, 18 and 21 apply most here.

This file wins over Derek's skills inside this repo; the skills fill what it leaves open. Agents commit locally; the owner pushes (Derek-skills 03 §5.1).

## Decisions & state

`docs/maintenance_log.md` logs each maintenance run; `evals/checks.md` lists the yes/no checks every run must pass.

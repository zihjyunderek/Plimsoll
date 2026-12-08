# Plimsoll

*A risk engine where every number traces to a paper and a test.*

| At a glance | |
| --- | --- |
| Purpose | Market-risk measurement for a multi-asset book: VaR and ES, model backtests, risk allocation, stress windows and limits |
| Status | v0.1: estimators, backtests, component VaR, limits and a reproducible demo; database schema ready; API and web interface in phase 2 |
| Run | `uv sync --extra dev`, `uv run pytest`, `uv run plimsoll demo` |
| Outputs | `plimsoll demo --out demo/output` writes `backtests.csv`, `components.csv`, `limits.csv` |
| Data | The demo is synthetic. Real books load open data (exchange and central-bank series) into PostgreSQL; no licensed vendor data is stored here |

The name comes from the Plimsoll line, the load line painted on a ship's hull: load past it and the ship is unsafe. A risk limit is the same line drawn on a book.

## Why another risk engine

Commercial risk platforms give a number; they rarely show how it was made or whether it held up. Plimsoll does the opposite. The estimators are the published ones (RiskMetrics EWMA, historical and filtered historical simulation, Student-t), each forecast uses only data before its day, and every model is judged by the standard backtests before anyone relies on it. [docs/methodology.md](docs/methodology.md) gives each formula, its source and the test that pins it.

## Demo

`uv run plimsoll demo` backtests five methods at 99% and 97.5% on a synthetic three-asset book (GARCH(1,1) with Student-t shocks, 2,500 days, fixed seed). Unconditional methods breach too often when volatility clusters; filtered historical simulation keeps coverage: at 99% it breaches on 1.2% of 2,000 days and passes the Kupiec and Christoffersen tests.

## The TAIEX, 1990-2026

`uv run python examples/taiex/run.py` runs every method on the TAIEX daily close published by the Taiwan Stock Exchange (9,470 closes from 1990-01-04 to 2026-11-27; 8,969 one-day forecasts after the 500-day window). At 99%:

| Method | Breaches | Rate | Kupiec p | Years in the red zone |
| --- | --: | --: | --: | --: |
| Historical simulation | 102 | 1.14% | 0.20 | 1 |
| Normal | 184 | 2.05% | < 0.001 | 17 |
| Student-t | 143 | 1.59% | < 0.001 | 9 |
| RiskMetrics EWMA | 193 | 2.15% | < 0.001 | 5 |
| Filtered historical simulation | 96 | 1.07% | 0.51 | 0 |

Filtered historical simulation is the only method with the right breach rate and no year in the red zone; its breaches still cluster more than chance allows (Christoffersen p = 0.013, dynamic quantile p < 0.001), so it is a better model, not a finished one. `examples/taiex/output/` holds every test, the zone of each year and the breaches in five stress episodes.

## Methods

| Area | Implemented | Phase 2 |
| --- | --- | --- |
| Volatility | RiskMetrics EWMA | GARCH, GJR-GARCH, HAR |
| VaR / ES | historical, normal, Student-t, EWMA, filtered historical simulation | EVT peaks over threshold, Monte Carlo |
| Backtests | Kupiec, Christoffersen (independence, conditional coverage), dynamic quantile, Basel traffic light, FZ0 loss | Acerbi-Székely ES tests, Model Confidence Set |
| Book | Euler component VaR, stress windows, limit utilisation | liquidity-adjusted VaR, scenario library |

## Repository

```text
Plimsoll/
├── src/plimsoll/
│   ├── var.py           # estimators and one-step-ahead rolling forecasts
│   ├── backtest.py      # coverage, independence, DQ, traffic light, FZ0
│   ├── portfolio.py     # book returns, component VaR, stress windows
│   ├── limits.py        # limit utilisation and status
│   ├── demo.py          # synthetic book, end to end
│   └── cli.py           # `plimsoll demo`, `plimsoll backtest`
├── db/migrations/       # PostgreSQL schema and least-privilege roles
├── docs/methodology.md  # formulas, sources, pinning tests
├── evals/checks.md      # yes/no checks for scheduled maintenance
├── tests/
├── db/00_setup.py      # creates the database on the local PostgreSQL, applies db/migrations
├── examples/taiex/      # the engine on 35 years of the TAIEX (TWSE data)
└── pyproject.toml       # Python 3.14, minimum versions; uv.lock pins them
```

## Backtest your own series

```bash
uv run plimsoll backtest returns.csv --column r --level 0.99 --method fhs --window 500
```

The CSV needs a date index and a column of daily returns.

## Database

PostgreSQL 17 runs natively (no Docker); install it once with `docs/database_setup.md`.

```powershell
Copy-Item .env.example .env       # set the passwords
uv sync --extra dev
uv run python db/00_setup.py      # database plimsoll on localhost:5432, migrations applied
```

Applications connect through `plimsoll_reader` (read-only) or `plimsoll_writer` (loads data, writes runs); neither can change the schema.

## License

BSD 3-Clause. See [LICENSE.txt](LICENSE.txt).

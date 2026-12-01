-- 001_core.sql: instruments, prices, books, positions, risk runs and limits.
-- Every table lives in schema plimsoll; nothing is created in public.

CREATE SCHEMA IF NOT EXISTS plimsoll;

CREATE TABLE plimsoll.instrument (
    instrument_id  text PRIMARY KEY,                       -- e.g. '0050.TW', 'VT', 'USDTWD'
    name           text NOT NULL,
    asset_class    text NOT NULL CHECK (asset_class IN ('equity', 'fixed_income', 'commodity', 'fx', 'derivative', 'cash')),
    currency       char(3) NOT NULL,
    exchange       text
);

CREATE TABLE plimsoll.price (
    instrument_id  text NOT NULL REFERENCES plimsoll.instrument,
    trade_date     date NOT NULL,
    close          numeric(18, 6) NOT NULL CHECK (close > 0),
    source         text NOT NULL,                           -- data provider, for lineage
    loaded_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (instrument_id, trade_date)
);

CREATE TABLE plimsoll.book (
    book_id        text PRIMARY KEY,
    desk           text NOT NULL,
    description    text
);

CREATE TABLE plimsoll.position (
    book_id        text NOT NULL REFERENCES plimsoll.book,
    instrument_id  text NOT NULL REFERENCES plimsoll.instrument,
    as_of          date NOT NULL,
    quantity       numeric(20, 4) NOT NULL,
    PRIMARY KEY (book_id, instrument_id, as_of)
);

CREATE TABLE plimsoll.risk_run (
    run_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id        text NOT NULL REFERENCES plimsoll.book,
    as_of          date NOT NULL,
    method         text NOT NULL CHECK (method IN ('historical', 'normal', 'student_t', 'ewma', 'fhs')),
    level          numeric(6, 5) NOT NULL CHECK (level > 0.5 AND level < 1),
    window_days    integer NOT NULL CHECK (window_days > 0),
    code_version   text NOT NULL,                           -- plimsoll.__version__ and git commit
    created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE plimsoll.risk_result (
    run_id         bigint NOT NULL REFERENCES plimsoll.risk_run ON DELETE CASCADE,
    metric         text NOT NULL,                           -- 'var', 'es', 'component_var:<instrument>', ...
    value          double precision NOT NULL,
    PRIMARY KEY (run_id, metric)
);

CREATE TABLE plimsoll.limit_def (
    limit_id       text PRIMARY KEY,
    book_id        text NOT NULL REFERENCES plimsoll.book,
    metric         text NOT NULL,
    threshold      double precision CHECK (threshold > 0),  -- null = not set yet
    warning_at     double precision NOT NULL DEFAULT 0.80 CHECK (warning_at > 0 AND warning_at <= 1)
);

CREATE INDEX price_by_date ON plimsoll.price (trade_date);
CREATE INDEX risk_run_by_book ON plimsoll.risk_run (book_id, as_of);

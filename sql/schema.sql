PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_benchmark;
DROP TABLE IF EXISTS fact_holdings;
DROP TABLE IF EXISTS fact_folio_count;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_sip_inflows;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

CREATE TABLE dim_fund (
    amfi_code           INTEGER PRIMARY KEY,
    fund_house          TEXT    NOT NULL,
    scheme_name         TEXT    NOT NULL,
    category            TEXT    NOT NULL,
    sub_category        TEXT    NOT NULL,
    plan                TEXT    NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date         TEXT    NOT NULL,
    benchmark           TEXT,
    expense_ratio_pct   REAL    NOT NULL CHECK (expense_ratio_pct BETWEEN 0.1 AND 2.5),
    exit_load_pct       REAL    CHECK (exit_load_pct >= 0),
    min_sip_amount      INTEGER CHECK (min_sip_amount > 0),
    min_lumpsum_amount  INTEGER CHECK (min_lumpsum_amount > 0),
    fund_manager        TEXT,
    risk_category       TEXT,
    sebi_category_code  TEXT
);

CREATE TABLE dim_date (
    date_key         INTEGER PRIMARY KEY,
    full_date        TEXT    NOT NULL UNIQUE,
    year             INTEGER NOT NULL,
    quarter          INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month            INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name       TEXT    NOT NULL,
    day              INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week_num  INTEGER NOT NULL CHECK (day_of_week_num BETWEEN 1 AND 7),
    day_of_week      TEXT    NOT NULL,
    is_weekend       INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    is_month_end     INTEGER NOT NULL CHECK (is_month_end IN (0, 1)),
    financial_year   TEXT    NOT NULL
);

CREATE TABLE fact_nav (
    amfi_code         INTEGER NOT NULL,
    date_key          INTEGER NOT NULL,
    nav               REAL    NOT NULL CHECK (nav > 0),
    is_forward_filled INTEGER NOT NULL DEFAULT 0 CHECK (is_forward_filled IN (0, 1)),
    PRIMARY KEY (amfi_code, date_key),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key)  REFERENCES dim_date (date_key)
);

CREATE TABLE fact_transactions (
    transaction_id      TEXT    PRIMARY KEY,
    investor_id         TEXT    NOT NULL,
    date_key            INTEGER NOT NULL,
    amfi_code           INTEGER NOT NULL,
    transaction_type    TEXT    NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          INTEGER NOT NULL CHECK (amount_inr > 0),
    state               TEXT,
    city                TEXT,
    city_tier           TEXT    CHECK (city_tier IN ('T30', 'B30')),
    age_group           TEXT,
    gender              TEXT,
    annual_income_lakh  REAL,
    payment_mode        TEXT,
    kyc_status          TEXT    NOT NULL CHECK (kyc_status IN ('Verified', 'Pending')),
    is_weekend          INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    below_min_sip       INTEGER NOT NULL CHECK (below_min_sip IN (0, 1)),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key)  REFERENCES dim_date (date_key)
);

CREATE TABLE fact_performance (
    amfi_code           INTEGER PRIMARY KEY,
    scheme_name         TEXT    NOT NULL,
    fund_house          TEXT    NOT NULL,
    category            TEXT    NOT NULL,
    plan                TEXT    NOT NULL,
    return_1yr_pct      REAL,
    return_3yr_pct      REAL,
    return_5yr_pct      REAL,
    benchmark_3yr_pct   REAL,
    alpha               REAL,
    beta                REAL,
    sharpe_ratio        REAL,
    sortino_ratio       REAL,
    std_dev_ann_pct     REAL,
    max_drawdown_pct    REAL,
    aum_crore           INTEGER CHECK (aum_crore > 0),
    expense_ratio_pct   REAL    CHECK (expense_ratio_pct BETWEEN 0.1 AND 2.5),
    morningstar_rating  INTEGER CHECK (morningstar_rating BETWEEN 1 AND 5),
    risk_grade          TEXT,
    anomaly_flag        INTEGER NOT NULL DEFAULT 0 CHECK (anomaly_flag IN (0, 1)),
    anomaly_notes       TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code)
);

CREATE TABLE fact_aum (
    date_key        INTEGER NOT NULL,
    fund_house      TEXT    NOT NULL,
    aum_lakh_crore  REAL    NOT NULL CHECK (aum_lakh_crore > 0),
    aum_crore       INTEGER NOT NULL CHECK (aum_crore > 0),
    num_schemes     INTEGER CHECK (num_schemes > 0),
    PRIMARY KEY (date_key, fund_house),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_sip_inflows (
    date_key                   INTEGER PRIMARY KEY,
    sip_inflow_crore           INTEGER NOT NULL CHECK (sip_inflow_crore > 0),
    active_sip_accounts_crore  REAL,
    new_sip_accounts_lakh      REAL,
    sip_aum_lakh_crore         REAL,
    yoy_growth_pct             REAL,
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_category_inflows (
    date_key          INTEGER NOT NULL,
    category          TEXT    NOT NULL,
    net_inflow_crore  REAL    NOT NULL,
    PRIMARY KEY (date_key, category),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_folio_count (
    date_key             INTEGER PRIMARY KEY,
    total_folios_crore   REAL NOT NULL,
    equity_folios_crore  REAL,
    debt_folios_crore    REAL,
    hybrid_folios_crore  REAL,
    others_folios_crore  REAL,
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_holdings (
    amfi_code          INTEGER NOT NULL,
    stock_symbol       TEXT    NOT NULL,
    date_key           INTEGER NOT NULL,
    stock_name         TEXT,
    sector             TEXT,
    weight_pct         REAL    NOT NULL CHECK (weight_pct > 0 AND weight_pct <= 100),
    market_value_cr    REAL    CHECK (market_value_cr > 0),
    current_price_inr  REAL    CHECK (current_price_inr > 0),
    PRIMARY KEY (amfi_code, stock_symbol, date_key),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key)  REFERENCES dim_date (date_key)
);

CREATE TABLE fact_benchmark (
    date_key     INTEGER NOT NULL,
    index_name   TEXT    NOT NULL,
    close_value  REAL    NOT NULL CHECK (close_value > 0),
    PRIMARY KEY (date_key, index_name),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE INDEX idx_nav_date          ON fact_nav (date_key);
CREATE INDEX idx_txn_fund          ON fact_transactions (amfi_code);
CREATE INDEX idx_txn_date          ON fact_transactions (date_key);
CREATE INDEX idx_txn_state         ON fact_transactions (state);
CREATE INDEX idx_txn_investor      ON fact_transactions (investor_id);
CREATE INDEX idx_dim_fund_house    ON dim_fund (fund_house);
CREATE INDEX idx_dim_fund_category ON dim_fund (category);

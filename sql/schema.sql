-- Mutual Fund Analytics SQLite star schema
PRAGMA foreign_keys = ON;

-- Fund dimension. amfi_code is the fund/scheme identifier shared by the
-- NAV, transaction, and performance datasets.
CREATE TABLE IF NOT EXISTS dim_fund (
    amfi_code INTEGER PRIMARY KEY,
    fund_house TEXT NOT NULL,
    scheme_name TEXT NOT NULL,
    category TEXT,
    sub_category TEXT,
    plan TEXT,
    launch_date TEXT,
    benchmark TEXT,
    expense_ratio_pct REAL,
    exit_load_pct REAL,
    min_sip_amount INTEGER,
    min_lumpsum_amount INTEGER,
    fund_manager TEXT,
    risk_category TEXT,
    sebi_category_code TEXT
);

-- Shared date dimension. Dates are stored as ISO text (YYYY-MM-DD), matching
-- the cleaned CSV date values and the date values in the AUM source.
CREATE TABLE IF NOT EXISTS dim_date (
    date TEXT PRIMARY KEY,
    year INTEGER,
    month INTEGER,
    day INTEGER
);

-- One NAV observation per fund and date.
CREATE TABLE IF NOT EXISTS fact_nav (
    amfi_code INTEGER NOT NULL,
    date TEXT NOT NULL,
    nav REAL NOT NULL,
    PRIMARY KEY (amfi_code, date),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code),
    FOREIGN KEY (date) REFERENCES dim_date(date)
);

-- One source transaction row per investor, date, fund, type, and amount.
-- These source columns form a practical composite key because the CSV has no
-- separate transaction_id column.
CREATE TABLE IF NOT EXISTS fact_transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id TEXT NOT NULL,
    transaction_date TEXT NOT NULL,
    amfi_code INTEGER NOT NULL,
    transaction_type TEXT NOT NULL,
    amount_inr INTEGER NOT NULL,
    state TEXT,
    city TEXT,
    city_tier TEXT,
    age_group TEXT,
    gender TEXT,
    annual_income_lakh REAL,
    payment_mode TEXT,
    kyc_status TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code),
    FOREIGN KEY (transaction_date) REFERENCES dim_date(date)
);

-- One performance snapshot per fund/scheme.
CREATE TABLE IF NOT EXISTS fact_performance (
    amfi_code INTEGER PRIMARY KEY,
    scheme_name TEXT,
    fund_house TEXT,
    category TEXT,
    plan TEXT,
    return_1yr_pct REAL,
    return_3yr_pct REAL,
    return_5yr_pct REAL,
    benchmark_3yr_pct REAL,
    alpha REAL,
    beta REAL,
    sharpe_ratio REAL,
    sortino_ratio REAL,
    std_dev_ann_pct REAL,
    max_drawdown_pct REAL,
    aum_crore INTEGER,
    expense_ratio_pct REAL,
    morningstar_rating INTEGER,
    risk_grade TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

-- Fund-house AUM observations by date. The source is aggregated at
-- fund_house level and does not contain amfi_code, so it cannot be linked
-- directly to one fund scheme. It still relates to dim_fund by fund_house
-- and relates to dim_date through date.
CREATE TABLE IF NOT EXISTS fact_aum (
    date TEXT NOT NULL,
    fund_house TEXT NOT NULL,
    aum_lakh_crore REAL,
    aum_crore INTEGER,
    num_schemes INTEGER,
    PRIMARY KEY (date, fund_house),
    FOREIGN KEY (date) REFERENCES dim_date(date)
);

-- Common lookups and joins.
CREATE INDEX IF NOT EXISTS idx_dim_fund_house
    ON dim_fund(fund_house);

CREATE INDEX IF NOT EXISTS idx_dim_fund_category
    ON dim_fund(category);

CREATE INDEX IF NOT EXISTS idx_dim_date_year_month
    ON dim_date(year, month);

CREATE INDEX IF NOT EXISTS idx_fact_nav_date
    ON fact_nav(date);

CREATE INDEX IF NOT EXISTS idx_fact_nav_amfi_date
    ON fact_nav(amfi_code, date);

CREATE INDEX IF NOT EXISTS idx_fact_transactions_amfi
    ON fact_transactions(amfi_code);

CREATE INDEX IF NOT EXISTS idx_fact_transactions_date
    ON fact_transactions(transaction_date);

CREATE INDEX IF NOT EXISTS idx_fact_transactions_investor
    ON fact_transactions(investor_id);

CREATE INDEX IF NOT EXISTS idx_fact_performance_fund_house
    ON fact_performance(fund_house);

CREATE INDEX IF NOT EXISTS idx_fact_aum_fund_house
    ON fact_aum(fund_house);

CREATE INDEX IF NOT EXISTS idx_fact_aum_date
    ON fact_aum(date);

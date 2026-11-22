# Mutual Fund Analytics Data Dictionary

## Project Overview

This project stores cleaned mutual fund data in a SQLite database for NAV
analysis, investor transaction analysis, scheme performance analysis, and
fund-house AUM reporting.

The database file is `data/processed/bluestock_mf.db`. It follows a simple
star-schema design with fund and date dimensions and NAV, transaction,
performance, and AUM facts.

## Database Architecture

- `dim_fund` identifies each mutual fund scheme using an AMFI code.
- `dim_date` provides normalized date values and calendar fields.
- `fact_nav` stores NAV observations by fund and date.
- `fact_transactions` stores individual investor transactions.
- `fact_performance` stores one performance snapshot for each fund scheme.
- `fact_aum` stores fund-house AUM observations by date.

## Relationships

- `fact_nav.amfi_code` references `dim_fund.amfi_code`.
- `fact_nav.date` references `dim_date.date`.
- `fact_transactions.amfi_code` references `dim_fund.amfi_code`.
- `fact_transactions.transaction_date` references `dim_date.date`.
- `fact_performance.amfi_code` references `dim_fund.amfi_code`.
- `fact_aum.date` references `dim_date.date`.
- `fact_aum.fund_house` does not have a foreign key because the table is
  aggregated at fund-house level. Its values are checked against
  `dim_fund.fund_house` during loading.

## AUM Definitions

There are two different AUM measures:

- `fact_performance.aum_crore` is scheme-level AUM. It belongs to one
  `amfi_code` and can be used to rank individual mutual fund schemes.
- `fact_aum.aum_crore` is fund-house-level AUM. It is reported for a fund
  house on a date and may cover multiple schemes. It must not be assigned to
  individual schemes.

## Data Cleaning Rules

- Original CSV files were not rewritten.
- Cleaned files were stored in `data/processed`.
- Dates used by fact tables and `dim_date` are normalized to ISO text in
  `YYYY-MM-DD` format.
- AMFI codes must exist in `dim_fund`.
- Fund-master and performance AMFI codes must be unique.
- NAV keys must be unique by `(amfi_code, date)`.
- Transaction composite keys are validated as
  `(investor_id, transaction_date, amfi_code, transaction_type, amount_inr)`.
- AUM keys must be unique by `(date, fund_house)`.
- AUM fund-house names are checked against `dim_fund.fund_house`.
- Foreign-key integrity is validated with `PRAGMA foreign_key_check`.

## Data Sources

| Data source | Used for |
|---|---|
| `data/raw/01_fund_master.csv` | `dim_fund` |
| `data/processed/nav_history_cleaned.csv` | `fact_nav` and `dim_date` |
| `data/processed/investor_transactions_cleaned.csv` | `fact_transactions` and `dim_date` |
| `data/processed/scheme_performance_cleaned.csv` | `fact_performance` |
| `data/raw/03_aum_by_fund_house.csv` | `fact_aum` and `dim_date` |

---

# Table: dim_fund

Fund and scheme dimension. Each row represents one AMFI scheme.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `amfi_code` | INTEGER | AMFI identifier for the fund scheme | Primary key | `01_fund_master.csv.amfi_code` |
| `fund_house` | TEXT | Name of the fund house managing the scheme | Not a key | `01_fund_master.csv.fund_house` |
| `scheme_name` | TEXT | Full name of the mutual fund scheme | Not a key | `01_fund_master.csv.scheme_name` |
| `category` | TEXT | Broad investment category | Not a key | `01_fund_master.csv.category` |
| `sub_category` | TEXT | More specific investment category | Not a key | `01_fund_master.csv.sub_category` |
| `plan` | TEXT | Regular or direct plan | Not a key | `01_fund_master.csv.plan` |
| `launch_date` | TEXT | Scheme launch date | Not a key | `01_fund_master.csv.launch_date` |
| `benchmark` | TEXT | Benchmark index used for scheme comparison | Not a key | `01_fund_master.csv.benchmark` |
| `expense_ratio_pct` | REAL | Annual fund expense ratio as a percentage | Not a key | `01_fund_master.csv.expense_ratio_pct` |
| `exit_load_pct` | REAL | Redemption exit load as a percentage | Not a key | `01_fund_master.csv.exit_load_pct` |
| `min_sip_amount` | INTEGER | Minimum SIP amount in INR | Not a key | `01_fund_master.csv.min_sip_amount` |
| `min_lumpsum_amount` | INTEGER | Minimum lump-sum investment amount in INR | Not a key | `01_fund_master.csv.min_lumpsum_amount` |
| `fund_manager` | TEXT | Fund manager name | Not a key | `01_fund_master.csv.fund_manager` |
| `risk_category` | TEXT | Scheme risk classification | Not a key | `01_fund_master.csv.risk_category` |
| `sebi_category_code` | TEXT | SEBI scheme category code | Not a key | `01_fund_master.csv.sebi_category_code` |

---

# Table: dim_date

Calendar dimension containing dates used by the NAV, transaction, and AUM
sources.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `date` | TEXT | ISO date in `YYYY-MM-DD` format | Primary key | Union of `nav_history_cleaned.csv.date`, `investor_transactions_cleaned.csv.transaction_date`, and `03_aum_by_fund_house.csv.date` |
| `year` | INTEGER | Calendar year for the date | Not a key | Derived from `date` |
| `month` | INTEGER | Calendar month number for the date | Not a key | Derived from `date` |
| `day` | INTEGER | Calendar day of month for the date | Not a key | Derived from `date` |

---

# Table: fact_nav

Daily NAV observations for mutual fund schemes.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `amfi_code` | INTEGER | AMFI scheme identifier | Composite primary key; foreign key to `dim_fund.amfi_code` | `nav_history_cleaned.csv.amfi_code` |
| `date` | TEXT | NAV observation date | Composite primary key; foreign key to `dim_date.date` | `nav_history_cleaned.csv.date` |
| `nav` | REAL | NAV value for the scheme on the date | Not a key | `nav_history_cleaned.csv.nav` |

---

# Table: fact_transactions

Investor transactions from the cleaned transaction source.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `transaction_id` | INTEGER | SQLite-generated unique transaction identifier | Primary key; `AUTOINCREMENT` | Automatically generated; no source CSV field |
| `investor_id` | TEXT | Investor identifier | Not a key | `investor_transactions_cleaned.csv.investor_id` |
| `transaction_date` | TEXT | Date of the transaction | Foreign key to `dim_date.date` | `investor_transactions_cleaned.csv.transaction_date` |
| `amfi_code` | INTEGER | AMFI scheme involved in the transaction | Foreign key to `dim_fund.amfi_code` | `investor_transactions_cleaned.csv.amfi_code` |
| `transaction_type` | TEXT | Transaction category, such as SIP or redemption | Not a key | `investor_transactions_cleaned.csv.transaction_type` |
| `amount_inr` | INTEGER | Transaction amount in INR | Not a key | `investor_transactions_cleaned.csv.amount_inr` |
| `state` | TEXT | Investor state | Not a key | `investor_transactions_cleaned.csv.state` |
| `city` | TEXT | Investor city | Not a key | `investor_transactions_cleaned.csv.city` |
| `city_tier` | TEXT | City classification recorded for the investor | Not a key | `investor_transactions_cleaned.csv.city_tier` |
| `age_group` | TEXT | Investor age band | Not a key | `investor_transactions_cleaned.csv.age_group` |
| `gender` | TEXT | Investor gender recorded in the source | Not a key | `investor_transactions_cleaned.csv.gender` |
| `annual_income_lakh` | REAL | Investor annual income in lakh INR | Not a key | `investor_transactions_cleaned.csv.annual_income_lakh` |
| `payment_mode` | TEXT | Method used for the transaction | Not a key | `investor_transactions_cleaned.csv.payment_mode` |
| `kyc_status` | TEXT | Investor KYC status | Not a key | `investor_transactions_cleaned.csv.kyc_status` |

`transaction_id` is not read from the source CSV. SQLite allocates it
automatically as each transaction row is inserted.

The source does not contain a unique transaction identifier. The practical
composite key used for duplicate validation is
`(investor_id, transaction_date, amfi_code, transaction_type, amount_inr)`.

---

# Table: fact_performance

Scheme-level performance snapshot. It contains one row per AMFI scheme.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `amfi_code` | INTEGER | AMFI identifier for the scheme | Primary key; foreign key to `dim_fund.amfi_code` | `scheme_performance_cleaned.csv.amfi_code` |
| `scheme_name` | TEXT | Scheme name | Not a key | `scheme_performance_cleaned.csv.scheme_name` |
| `fund_house` | TEXT | Fund house associated with the scheme | Not a key | `scheme_performance_cleaned.csv.fund_house` |
| `category` | TEXT | Scheme category | Not a key | `scheme_performance_cleaned.csv.category` |
| `plan` | TEXT | Regular or direct plan | Not a key | `scheme_performance_cleaned.csv.plan` |
| `return_1yr_pct` | REAL | One-year scheme return percentage | Not a key | `scheme_performance_cleaned.csv.return_1yr_pct` |
| `return_3yr_pct` | REAL | Three-year scheme return percentage | Not a key | `scheme_performance_cleaned.csv.return_3yr_pct` |
| `return_5yr_pct` | REAL | Five-year scheme return percentage | Not a key | `scheme_performance_cleaned.csv.return_5yr_pct` |
| `benchmark_3yr_pct` | REAL | Three-year benchmark return percentage | Not a key | `scheme_performance_cleaned.csv.benchmark_3yr_pct` |
| `alpha` | REAL | Scheme alpha measure | Not a key | `scheme_performance_cleaned.csv.alpha` |
| `beta` | REAL | Scheme beta measure | Not a key | `scheme_performance_cleaned.csv.beta` |
| `sharpe_ratio` | REAL | Scheme Sharpe ratio | Not a key | `scheme_performance_cleaned.csv.sharpe_ratio` |
| `sortino_ratio` | REAL | Scheme Sortino ratio | Not a key | `scheme_performance_cleaned.csv.sortino_ratio` |
| `std_dev_ann_pct` | REAL | Annualized standard deviation percentage | Not a key | `scheme_performance_cleaned.csv.std_dev_ann_pct` |
| `max_drawdown_pct` | REAL | Maximum drawdown percentage | Not a key | `scheme_performance_cleaned.csv.max_drawdown_pct` |
| `aum_crore` | INTEGER | Scheme-level assets under management in crore INR | Not a key | `scheme_performance_cleaned.csv.aum_crore` |
| `expense_ratio_pct` | REAL | Scheme expense ratio percentage | Not a key | `scheme_performance_cleaned.csv.expense_ratio_pct` |
| `morningstar_rating` | INTEGER | Morningstar rating stored for the scheme | Not a key | `scheme_performance_cleaned.csv.morningstar_rating` |
| `risk_grade` | TEXT | Risk grade assigned to the scheme | Not a key | `scheme_performance_cleaned.csv.risk_grade` |

---

# Table: fact_aum

Fund-house AUM observations. This table is aggregated by fund house and date,
not by individual AMFI scheme.

| Column | SQLite type | Business definition | Key status | Source or derivation |
|---|---|---|---|---|
| `date` | TEXT | AUM observation date | Composite primary key; foreign key to `dim_date.date` | `03_aum_by_fund_house.csv.date` |
| `fund_house` | TEXT | Fund house receiving the aggregated AUM observation | Composite primary key; no foreign key | `03_aum_by_fund_house.csv.fund_house` |
| `aum_lakh_crore` | REAL | Fund-house AUM in lakh crore | Not a key | `03_aum_by_fund_house.csv.aum_lakh_crore` |
| `aum_crore` | INTEGER | Fund-house AUM in crore | Not a key | `03_aum_by_fund_house.csv.aum_crore` |
| `num_schemes` | INTEGER | Number of schemes represented in the fund-house aggregate | Not a key | `03_aum_by_fund_house.csv.num_schemes` |

---

# Analytical SQL Queries

## 1. Top 5 funds by scheme-level AUM

Joins `fact_performance` to `dim_fund` on `amfi_code`, excludes missing scheme
AUM values, sorts descending, and returns five schemes. This uses
scheme-level AUM and does not assign fund-house aggregate AUM to schemes.

## 2. Average NAV per month

Joins NAV observations to `dim_date`, groups by year and month, and averages
NAV values across all schemes in each month.

## 3. SIP year-over-year growth

The database has no separate monthly-SIP table. The query instead aggregates
transactions with `transaction_type = 'SIP'` by year and month. A window
function compares each monthly total with the same month in the previous year.
The result is `NULL` when no prior-year value exists or the prior-year value
is zero.

## 4. Investor transactions by state

Groups `fact_transactions` by state and reports transaction count, total
transaction amount, and average transaction amount.

## 5. Funds with expense ratio below 1%

Joins performance data to fund names and returns schemes whose
`expense_ratio_pct` is below `1.0`.

## 6. Latest NAV for every fund

Uses a correlated maximum-date lookup to find the latest NAV row for each
AMFI code and joins the result to `dim_fund` for scheme names.

## 7. Top 10 funds by one-year return

Joins scheme performance to `dim_fund`, excludes missing one-year returns,
sorts descending, and returns ten schemes.

## 8. Performance summary by fund category

Groups scheme performance by category and calculates fund count and average
one-year return, three-year return, expense ratio, and scheme-level AUM.

## 9. Transaction count and amount by transaction type

Groups transactions by `transaction_type` and reports count, total amount,
and average amount in INR.

## 10. Investor distribution by city tier and age group

Groups transactions by city tier and age group, then reports transaction count,
distinct investor count, and total transaction amount.

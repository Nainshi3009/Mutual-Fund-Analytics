"""
Load the cleaned Mutual Fund Analytics CSV files into the SQLite star schema.

No source or cleaned CSV file is modified. The database is rebuilt from the
schema and source files, and all inserts run in a single transaction.
"""

from pathlib import Path
import sqlite3
import sys
import os

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
DATABASE_PATH = PROJECT_ROOT / "data" / "processed" / "bluestock_mf.db"

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

FUND_MASTER_PATH = RAW_DIR / "01_fund_master.csv"
AUM_PATH = RAW_DIR / "03_aum_by_fund_house.csv"
NAV_PATH = PROCESSED_DIR / "nav_history_cleaned.csv"
TRANSACTIONS_PATH = PROCESSED_DIR / "investor_transactions_cleaned.csv"
PERFORMANCE_PATH = PROCESSED_DIR / "scheme_performance_cleaned.csv"


def read_csv_required(path: Path) -> pd.DataFrame:
    """Read a required CSV or raise a clear error."""
    if not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")
    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise RuntimeError(f"Could not read {path}: {exc}") from exc


def require_columns(df: pd.DataFrame, required: list[str], source: Path) -> None:
    """Fail before loading if a source does not contain an expected column."""
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required columns in {source}: {', '.join(missing)}"
        )


def sql_value(value):
    """Convert Pandas/NumPy scalar values into SQLite-compatible values."""
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    return value


def normalize_dates(df: pd.DataFrame, column: str, source: Path) -> pd.Series:
    """Parse a source date to ISO text and reject unparseable dates."""
    parsed = pd.to_datetime(df[column], errors="coerce")
    invalid_count = int(parsed.isna().sum())
    if invalid_count:
        raise ValueError(
            f"{source} has {invalid_count} unparseable or missing value(s) "
            f"in column '{column}'."
        )
    df[column] = parsed.dt.strftime("%Y-%m-%d")
    return df[column]


def validate_amfi_codes(
    source_name: str,
    df: pd.DataFrame,
    fund_codes: set,
) -> None:
    """Ensure every AMFI fact key exists in dim_fund."""
    require_columns(df, ["amfi_code"], Path(source_name))
    if df["amfi_code"].isna().any():
        raise ValueError(f"{source_name} contains missing amfi_code values.")

    source_codes = set(df["amfi_code"].dropna().astype(int).tolist())
    missing = sorted(source_codes - fund_codes)
    if missing:
        raise ValueError(
            f"{source_name} contains amfi_code values absent from dim_fund: "
            f"{missing}"
        )


def executemany_named(
    connection: sqlite3.Connection,
    sql: str,
    df: pd.DataFrame,
    columns: list[str],
) -> int:
    """Insert selected DataFrame columns in a single executemany operation."""
    rows = [
        tuple(sql_value(row[column]) for column in columns)
        for _, row in df.iterrows()
    ]
    connection.executemany(sql, rows)
    return len(rows)


def table_count(connection: sqlite3.Connection, table: str) -> int:
    """Return a table row count."""
    return int(connection.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0])


def validate_no_missing_required_values(
    df: pd.DataFrame,
    columns: list[str],
    source_name: str,
) -> None:
    """Reject source-required values that are null."""
    for column in columns:
        null_count = int(df[column].isna().sum())
        if null_count:
            raise ValueError(
                f"{source_name} has {null_count} null value(s) in "
                f"required column '{column}'."
            )


def validate_no_duplicate_keys(
    df: pd.DataFrame,
    key_columns: list[str],
    source_name: str,
) -> None:
    """Reject duplicate rows for a table's primary or composite key."""
    duplicate_count = int(df.duplicated(key_columns).sum())
    if duplicate_count:
        raise ValueError(
            f"{source_name} has {duplicate_count} duplicate row(s) for "
            f"key {', '.join(key_columns)}."
        )


def validate_row_counts(
    connection: sqlite3.Connection,
    source_counts: dict[str, int],
) -> None:
    """Compare each database table count with its source DataFrame count."""
    mismatches = []
    for table, source_count in source_counts.items():
        database_count = table_count(connection, table)
        if database_count != source_count:
            mismatches.append(
                f"{table}: source={source_count}, database={database_count}"
            )

    if mismatches:
        raise RuntimeError(
            "Row-count verification failed: " + "; ".join(mismatches)
        )


def cleanup_temporary_database(temporary_database: Path) -> None:
    """Remove only the temporary database and its SQLite auxiliary files."""
    for suffix in ("", "-wal", "-shm"):
        auxiliary_path = Path(str(temporary_database) + suffix)
        if auxiliary_path.exists():
            auxiliary_path.unlink()


def main() -> None:
    if not SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    fund = read_csv_required(FUND_MASTER_PATH)
    nav = read_csv_required(NAV_PATH)
    transactions = read_csv_required(TRANSACTIONS_PATH)
    performance = read_csv_required(PERFORMANCE_PATH)
    aum = read_csv_required(AUM_PATH)

    fund_columns = [
        "amfi_code",
        "fund_house",
        "scheme_name",
        "category",
        "sub_category",
        "plan",
        "launch_date",
        "benchmark",
        "expense_ratio_pct",
        "exit_load_pct",
        "min_sip_amount",
        "min_lumpsum_amount",
        "fund_manager",
        "risk_category",
        "sebi_category_code",
    ]
    nav_columns = ["amfi_code", "date", "nav"]
    transaction_columns = [
        "investor_id",
        "transaction_date",
        "amfi_code",
        "transaction_type",
        "amount_inr",
        "state",
        "city",
        "city_tier",
        "age_group",
        "gender",
        "annual_income_lakh",
        "payment_mode",
        "kyc_status",
    ]
    performance_columns = [
        "amfi_code",
        "scheme_name",
        "fund_house",
        "category",
        "plan",
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "aum_crore",
        "expense_ratio_pct",
        "morningstar_rating",
        "risk_grade",
    ]
    aum_columns = ["date", "fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"]

    require_columns(fund, fund_columns, FUND_MASTER_PATH)
    require_columns(nav, nav_columns, NAV_PATH)
    require_columns(transactions, transaction_columns, TRANSACTIONS_PATH)
    require_columns(performance, performance_columns, PERFORMANCE_PATH)
    require_columns(aum, aum_columns, AUM_PATH)

    # Validate primary and composite source keys before database creation.
    validate_no_missing_required_values(
        fund,
        ["amfi_code", "fund_house", "scheme_name"],
        str(FUND_MASTER_PATH),
    )
    validate_no_duplicate_keys(
        fund,
        ["amfi_code"],
        str(FUND_MASTER_PATH),
    )

    validate_no_missing_required_values(
        nav,
        ["amfi_code", "date", "nav"],
        str(NAV_PATH),
    )
    validate_no_duplicate_keys(
        nav,
        ["amfi_code", "date"],
        str(NAV_PATH),
    )

    validate_no_missing_required_values(
        transactions,
        ["investor_id", "transaction_date", "amfi_code",
         "transaction_type", "amount_inr"],
        str(TRANSACTIONS_PATH),
    )
    validate_no_duplicate_keys(
        transactions,
        ["investor_id", "transaction_date", "amfi_code",
         "transaction_type", "amount_inr"],
        str(TRANSACTIONS_PATH),
    )

    validate_no_missing_required_values(
        performance,
        ["amfi_code"],
        str(PERFORMANCE_PATH),
    )
    validate_no_duplicate_keys(
        performance,
        ["amfi_code"],
        str(PERFORMANCE_PATH),
    )

    validate_no_missing_required_values(
        aum,
        ["date", "fund_house"],
        str(AUM_PATH),
    )
    validate_no_duplicate_keys(
        aum,
        ["date", "fund_house"],
        str(AUM_PATH),
    )

    # Normalize source dates in memory only. No CSV file is rewritten.
    normalize_dates(nav, "date", NAV_PATH)
    normalize_dates(transactions, "transaction_date", TRANSACTIONS_PATH)
    normalize_dates(aum, "date", AUM_PATH)

    fund_codes = set(
        fund["amfi_code"].dropna().astype(int).tolist()
    )
    validate_amfi_codes(str(NAV_PATH.relative_to(PROJECT_ROOT)), nav, fund_codes)
    validate_amfi_codes(
        str(TRANSACTIONS_PATH.relative_to(PROJECT_ROOT)),
        transactions,
        fund_codes,
    )
    validate_amfi_codes(
        str(PERFORMANCE_PATH.relative_to(PROJECT_ROOT)),
        performance,
        fund_codes,
    )

    if fund["amfi_code"].isna().any():
        raise ValueError("dim_fund source contains missing amfi_code values.")

    fund_house_values = set(
        fund["fund_house"].dropna().astype(str).str.strip().tolist()
    )
    aum_house_values = set(
        aum["fund_house"].dropna().astype(str).str.strip().tolist()
    )
    unknown_aum_houses = sorted(aum_house_values - fund_house_values)
    if unknown_aum_houses:
        raise ValueError(
            "03_aum_by_fund_house.csv contains fund_house values absent "
            f"from dim_fund: {unknown_aum_houses}"
        )

    # Build dim_date from the union of the three date-bearing sources.
    date_values = set(nav["date"].tolist())
    date_values.update(transactions["transaction_date"].tolist())
    date_values.update(aum["date"].tolist())

    dim_date = pd.DataFrame({"date": sorted(date_values)})
    date_objects = pd.to_datetime(dim_date["date"], errors="coerce")
    dim_date["year"] = date_objects.dt.year
    dim_date["month"] = date_objects.dt.month
    dim_date["day"] = date_objects.dt.day

    if dim_date["date"].isna().any():
        raise ValueError("An invalid date was found while building dim_date.")

    # Load and validate a temporary database. The existing final database is
    # replaced only after the complete load succeeds.
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_database = DATABASE_PATH.with_name(
        DATABASE_PATH.stem + ".tmp.db"
    )
    cleanup_temporary_database(temporary_database)

    connection = sqlite3.connect(temporary_database)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite foreign-key enforcement could not be enabled.")

        connection.executescript(schema_sql)
        connection.execute("BEGIN")

        executemany_named(
            connection,
            """
            INSERT INTO dim_fund (
                amfi_code, fund_house, scheme_name, category, sub_category,
                plan, launch_date, benchmark, expense_ratio_pct, exit_load_pct,
                min_sip_amount, min_lumpsum_amount, fund_manager,
                risk_category, sebi_category_code
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            fund,
            fund_columns,
        )

        executemany_named(
            connection,
            """
            INSERT INTO dim_date (date, year, month, day)
            VALUES (?, ?, ?, ?)
            """,
            dim_date,
            ["date", "year", "month", "day"],
        )

        executemany_named(
            connection,
            """
            INSERT INTO fact_nav (amfi_code, date, nav)
            VALUES (?, ?, ?)
            """,
            nav,
            nav_columns,
        )

        executemany_named(
            connection,
            """
            INSERT INTO fact_transactions (
                investor_id, transaction_date, amfi_code, transaction_type,
                amount_inr, state, city, city_tier, age_group, gender,
                annual_income_lakh, payment_mode, kyc_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            transactions,
            transaction_columns,
        )

        executemany_named(
            connection,
            """
            INSERT INTO fact_performance (
                amfi_code, scheme_name, fund_house, category, plan,
                return_1yr_pct, return_3yr_pct, return_5yr_pct,
                benchmark_3yr_pct, alpha, beta, sharpe_ratio, sortino_ratio,
                std_dev_ann_pct, max_drawdown_pct, aum_crore,
                expense_ratio_pct, morningstar_rating, risk_grade
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            performance,
            performance_columns,
        )

        executemany_named(
            connection,
            """
            INSERT INTO fact_aum (
                date, fund_house, aum_lakh_crore, aum_crore, num_schemes
            ) VALUES (?, ?, ?, ?, ?)
            """,
            aum,
            aum_columns,
        )

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign-key validation failed: {foreign_key_errors}"
            )

        source_counts = {
            "dim_fund": len(fund),
            "dim_date": len(dim_date),
            "fact_nav": len(nav),
            "fact_transactions": len(transactions),
            "fact_performance": len(performance),
            "fact_aum": len(aum),
        }
        validate_row_counts(connection, source_counts)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    # Reopen the temporary database for a final count report.
    report_connection = sqlite3.connect(temporary_database)
    try:
        report_connection.execute("PRAGMA foreign_keys = ON")
        print("Inserted row counts:")
        for table in (
            "dim_fund",
            "dim_date",
            "fact_nav",
            "fact_transactions",
            "fact_performance",
            "fact_aum",
        ):
            print(f"  {table}: {table_count(report_connection, table)}")
    finally:
        report_connection.close()

    # Only a fully validated temporary database reaches this replacement step.
    os.replace(temporary_database, DATABASE_PATH)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        temporary_database = DATABASE_PATH.with_name(
            DATABASE_PATH.stem + ".tmp.db"
        )
        cleanup_temporary_database(temporary_database)
        print(f"ERROR: Database load failed: {exc}", file=sys.stderr)
        sys.exit(1)

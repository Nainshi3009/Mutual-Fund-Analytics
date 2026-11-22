"""
Day 2 data-cleaning module for Mutual Fund Analytics.

This script reads only files under data/raw/ and writes cleaned CSV files to
data/processed/ plus a text report to reports/. The source CSV files are never
modified.
"""

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as np_pd
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
REPORT_PATH = REPORTS_DIR / "day2_cleaning_report.txt"


def read_csv_safely(path: Path) -> pd.DataFrame | None:
    """Read a CSV and return None when the file is missing or unreadable."""
    if not path.is_file():
        print(f"ERROR: Missing file: {path}")
        return None

    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        print(f"ERROR: Could not read {path}: {exc}")
        return None


def add_report_line(lines: list[str], text: str) -> None:
    """Append a report line and also print it to the console."""
    lines.append(text)
    print(text)


def missing_summary(df: pd.DataFrame) -> str:
    """Format missing-value counts, excluding columns with no missing values."""
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        return "0 total missing cells"
    return "; ".join(f"{column}={count}" for column, count in missing.items())


def example_rows(df: pd.DataFrame, mask: pd.Series, limit: int = 10) -> str:
    """Build a short text preview for invalid records."""
    if not mask.any():
        return "  None"

    preview = df.loc[mask].head(limit)
    rows = preview.to_string(index=True)
    suffix = "" if int(mask.sum()) <= limit else f"\n  ... and {int(mask.sum()) - limit} more"
    return f"  {rows}{suffix}"


def clean_nav_history(lines: list[str]) -> pd.DataFrame | None:
    """Clean the NAV history while never inventing or filling missing NAV values."""
    source_path = RAW_DIR / "02_nav_history.csv"
    df = read_csv_safely(source_path)
    if df is None:
        add_report_line(lines, "NAV History: skipped because the source file is unavailable.")
        return None

    original_count = len(df)

    # Duplicate detection is kept separate from validation for clear reporting.
    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    # Convert rather than fill. Coercion produces NaN/NaT for invalid values.
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    invalid_date = df["date"].isna()
    invalid_nav = df["nav"].isna() | (df["nav"] <= 0)
    invalid_mask = invalid_date | invalid_nav

    add_report_line(lines, "\nNAV History")
    add_report_line(lines, f"  Original row count: {original_count}")
    add_report_line(lines, f"  Cleaned row count: {len(df) - int(invalid_mask.sum())}")
    add_report_line(lines, f"  Duplicate records removed: {duplicate_count}")
    add_report_line(lines, f"  Invalid records: {int(invalid_mask.sum())}")
    add_report_line(lines, f"  Invalid/NaN dates: {int(invalid_date.sum())}")
    add_report_line(lines, f"  Invalid or missing NAV values: {int(invalid_nav.sum())}")
    add_report_line(lines, f"  Missing values after cleaning conversion: {missing_summary(df)}")

    if invalid_mask.any():
        add_report_line(lines, "  Invalid NAV records:")
        add_report_line(lines, example_rows(df, invalid_mask))
    else:
        add_report_line(lines, "  Invalid NAV records: None")

    # Remove only records that cannot be validly used as NAV observations.
    cleaned = df.loc[~invalid_mask].copy()
    cleaned = cleaned.sort_values(["amfi_code", "date"], ascending=True, kind="stable")
    cleaned = cleaned.reset_index(drop=True)

    cleaned_missing = missing_summary(cleaned)
    add_report_line(lines, f"  Missing values in saved cleaned data: {cleaned_missing}")
    add_report_line(lines, f"  Saved row count: {len(cleaned)}")

    output_path = PROCESSED_DIR / "nav_history_cleaned.csv"
    cleaned.to_csv(output_path, index=False)
    add_report_line(lines, f"  Saved to: {output_path.relative_to(PROJECT_ROOT)}")

    return cleaned


def standardize_transaction_type(value: object) -> str | float:
    """Map common transaction-type spellings to the three required categories."""
    if pd.isna(value):
        return value

    normalized = " ".join(str(value).strip().lower().replace("-", " ").split())
    aliases = {
        "sip": "SIP",
        "systematic investment plan": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "single": "Lumpsum",
        "lump": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
        "redemptions": "Redemption",
    }
    return aliases.get(normalized, str(value).strip())


def clean_investor_transactions(lines: list[str]) -> pd.DataFrame | None:
    """Clean investor transactions and report, rather than alter, invalid values."""
    source_path = RAW_DIR / "08_investor_transactions.csv"
    df = read_csv_safely(source_path)
    if df is None:
        add_report_line(lines, "Investor Transactions: skipped because the source file is unavailable.")
        return None

    original_count = len(df)

    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df["annual_income_lakh"] = pd.to_numeric(
        df["annual_income_lakh"], errors="coerce"
    )
    df["transaction_type"] = df["transaction_type"].map(
        standardize_transaction_type
    )

    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    invalid_date = df["transaction_date"].isna()
    invalid_amount = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    allowed_types = {"SIP", "Lumpsum", "Redemption"}
    invalid_type = df["transaction_type"].isna() | ~df["transaction_type"].isin(
        allowed_types
    )
    allowed_kyc = {"Verified", "Pending"}
    invalid_kyc = df["kyc_status"].isna() | ~df["kyc_status"].isin(allowed_kyc)

    invalid_mask = invalid_date | invalid_amount | invalid_type | invalid_kyc
    invalid_count = int(invalid_mask.sum())

    add_report_line(lines, "\nInvestor Transactions")
    add_report_line(lines, f"  Original row count: {original_count}")
    add_report_line(lines, f"  Cleaned row count: {len(df) - invalid_count}")
    add_report_line(lines, f"  Duplicate records removed: {duplicate_count}")
    add_report_line(lines, f"  Invalid records: {invalid_count}")
    add_report_line(lines, f"  Invalid/NaN transaction dates: {int(invalid_date.sum())}")
    add_report_line(lines, f"  Invalid, missing, or non-positive amount_inr: {int(invalid_amount.sum())}")
    add_report_line(lines, f"  Invalid or missing transaction_type: {int(invalid_type.sum())}")
    add_report_line(lines, f"  Invalid or missing kyc_status: {int(invalid_kyc.sum())}")
    add_report_line(lines, f"  Missing values after cleaning conversion: {missing_summary(df)}")

    if invalid_mask.any():
        add_report_line(lines, "  Invalid transaction records:")
        add_report_line(lines, example_rows(df, invalid_mask))
    else:
        add_report_line(lines, "  Invalid transaction records: None")

    # Invalid transaction rows are excluded from the cleaned dataset because
    # amount, date, type, and KYC validation cannot be preserved as valid rows.
    cleaned = df.loc[~invalid_mask].copy()
    cleaned = cleaned.reset_index(drop=True)

    add_report_line(lines, f"  Missing values in saved cleaned data: {missing_summary(cleaned)}")
    add_report_line(lines, f"  Saved row count: {len(cleaned)}")

    output_path = PROCESSED_DIR / "investor_transactions_cleaned.csv"
    cleaned.to_csv(output_path, index=False)
    add_report_line(lines, f"  Saved to: {output_path.relative_to(PROJECT_ROOT)}")

    return cleaned


def clean_scheme_performance(lines: list[str]) -> pd.DataFrame | None:
    """Convert scheme-performance numerics and identify validation anomalies."""
    source_path = RAW_DIR / "07_scheme_performance.csv"
    df = read_csv_safely(source_path)
    if df is None:
        add_report_line(lines, "Scheme Performance: skipped because the source file is unavailable.")
        return None

    original_count = len(df)
    numeric_columns = [
        "amfi_code",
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
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    invalid_numeric = pd.Series(False, index=df.index)
    missing_numeric_counts: dict[str, int] = {}

    for column in numeric_columns:
        if column not in df.columns:
            continue
        missing_mask = df[column].isna()
        missing_numeric_counts[column] = int(missing_mask.sum())
        invalid_numeric |= missing_mask

        # Non-finite values converted from numeric strings are also invalid.
        finite_values = pd.to_numeric(df[column], errors="coerce")
        invalid_numeric |= finite_values.notna() & ~np_pd.Series(
            np.isfinite(finite_values), index=df.index
        )

    expense_invalid = df["expense_ratio_pct"].isna()
    expense_invalid |= df["expense_ratio_pct"].notna() & ~df[
        "expense_ratio_pct"
    ].between(0.1, 2.5, inclusive="both")

    rating_invalid = df["morningstar_rating"].isna()
    rating_invalid |= df["morningstar_rating"].notna() & ~df[
        "morningstar_rating"
    ].between(1, 5, inclusive="both")

    anomaly_mask = pd.Series(False, index=df.index)
    anomaly_columns = [
        "beta",
        "std_dev_ann_pct",
        "sharpe_ratio",
        "sortino_ratio",
        "aum_crore",
    ]
    for column in anomaly_columns:
        if column not in df.columns:
            continue
        values = df[column]
        if column == "std_dev_ann_pct":
            anomaly_mask |= values.notna() & (values < 0)
        elif column == "beta":
            anomaly_mask |= values.notna() & (values < 0)
        elif column in {"sharpe_ratio", "sortino_ratio"}:
            anomaly_mask |= values.notna() & (values < 0)
        elif column == "aum_crore":
            anomaly_mask |= values.notna() & (values <= 0)

    if "max_drawdown_pct" in df.columns:
        anomaly_mask |= df["max_drawdown_pct"].notna() & (
            df["max_drawdown_pct"] > 0
        )

    add_report_line(lines, "\nScheme Performance")
    add_report_line(lines, f"  Original row count: {original_count}")
    add_report_line(lines, f"  Cleaned row count: {len(df)}")
    add_report_line(lines, f"  Duplicate records removed: {duplicate_count}")
    add_report_line(lines, f"  Invalid/missing numeric records: {int(invalid_numeric.sum())}")
    add_report_line(lines, f"  Expense ratio records outside 0.1-2.5: {int(expense_invalid.sum())}")
    add_report_line(lines, f"  Morningstar rating records outside 1-5: {int(rating_invalid.sum())}")
    add_report_line(lines, f"  Potential anomaly records: {int(anomaly_mask.sum())}")
    add_report_line(lines, "  Missing or invalid numeric values by column:")

    for column in numeric_columns:
        if column in df.columns:
            add_report_line(
                lines,
                f"    {column}: {missing_numeric_counts.get(column, 0)}",
            )

    add_report_line(lines, f"  Missing values after numeric conversion: {missing_summary(df)}")

    if expense_invalid.any():
        add_report_line(lines, "  Expense ratio validation records:")
        add_report_line(lines, example_rows(df, expense_invalid))
    if rating_invalid.any():
        add_report_line(lines, "  Morningstar rating validation records:")
        add_report_line(lines, example_rows(df, rating_invalid))
    if anomaly_mask.any():
        add_report_line(lines, "  Potential anomaly records:")
        add_report_line(lines, example_rows(df, anomaly_mask))
    if not expense_invalid.any() and not rating_invalid.any() and not anomaly_mask.any():
        add_report_line(lines, "  Validation/anomaly issues: None")

    # Numeric values and valid records are preserved. Invalid values remain NaN
    # rather than being removed or replaced with invented values.
    cleaned = df.copy().reset_index(drop=True)
    add_report_line(lines, f"  Missing values in saved cleaned data: {missing_summary(cleaned)}")
    add_report_line(lines, f"  Saved row count: {len(cleaned)}")

    output_path = PROCESSED_DIR / "scheme_performance_cleaned.csv"
    cleaned.to_csv(output_path, index=False)
    add_report_line(lines, f"  Saved to: {output_path.relative_to(PROJECT_ROOT)}")

    return cleaned


def main() -> None:
    """Run all three cleaning functions and write the final report."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_lines = [
        "Day 2 Data Cleaning Report",
        "===========================",
        "Source files are read from data/raw/ and are never modified.",
    ]

    print("MUTUAL FUND ANALYTICS - DAY 2 DATA CLEANING")
    print("Cleaning report will be written to reports/day2_cleaning_report.txt")

    clean_nav_history(report_lines)
    clean_investor_transactions(report_lines)
    clean_scheme_performance(report_lines)

    report_lines.append("\nCleaning completed.")
    REPORT_PATH.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"\nCleaning report saved to: {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: An unexpected error stopped the cleaning process: {exc}")
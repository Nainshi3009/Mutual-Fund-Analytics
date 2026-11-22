"""
Day 2 data-inspection report for the Mutual Fund Analytics project.

This script is read-only: it reads the raw CSV files and prints inspection
results only. It never writes to or modifies any file in data/raw/.
"""

from pathlib import Path

import numpy as np
import pandas as pd


# Resolve project paths from this script's location. This remains relative to
# the project layout while allowing the script to run from any working directory.
PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = {
    "NAV History": "02_nav_history.csv",
    "Investor Transactions": "08_investor_transactions.csv",
    "Scheme Performance": "07_scheme_performance.csv",
}

# Columns that are especially useful for understanding categorical data.
IMPORTANT_CATEGORICAL_COLUMNS = {
    "transaction_type",
    "state",
    "city",
    "city_tier",
    "age_group",
    "gender",
    "payment_mode",
    "kyc_status",
    "scheme_name",
    "fund_house",
    "category",
    "plan",
    "risk_grade",
}

MAX_UNIQUE_VALUES_TO_PRINT = 50


def is_date_like(column_name: str) -> bool:
    """Identify date columns using common column-name patterns."""
    name = column_name.lower()
    return "date" in name or name in {"day", "month", "year", "datetime", "timestamp"}


def print_unique_values(df: pd.DataFrame) -> None:
    """Print unique values for configured and low-cardinality categorical columns."""
    printed_any = False

    for column in df.columns:
        is_categorical = (
            isinstance(df[column].dtype, pd.CategoricalDtype)
            or pd.api.types.is_object_dtype(df[column].dtype)
            or pd.api.types.is_string_dtype(df[column].dtype)
        )
        is_configured = column in IMPORTANT_CATEGORICAL_COLUMNS

        if not (
            is_categorical
            and (is_configured or df[column].nunique(dropna=True) <= 30)
        ):
            continue

        printed_any = True
        unique_count = df[column].nunique(dropna=True)
        print(f"\n  {column}:")
        print(f"    Unique value count: {unique_count}")

        if unique_count <= MAX_UNIQUE_VALUES_TO_PRINT:
            for value in df[column].dropna().unique():
                print(f"    - {value}")
        else:
            print(
                f"    (Showing no individual values because "
                f"unique_count > {MAX_UNIQUE_VALUES_TO_PRINT})"
            )

    if not printed_any:
        print("\n  No important or low-cardinality categorical columns found.")


def print_numeric_ranges(df: pd.DataFrame) -> None:
    """Print minimum and maximum values for every numeric column."""
    numeric_columns = df.select_dtypes(include=[np.number]).columns

    print("\nNumeric minimum and maximum values:")
    if len(numeric_columns) == 0:
        print("  No numeric columns found.")
        return

    for column in numeric_columns:
        print(f"  {column}: min={df[column].min()}, max={df[column].max()}")


def print_date_checks(df: pd.DataFrame) -> None:
    """Report dtype and parsing status for date-like columns without modifying the dataframe."""
    date_columns = [column for column in df.columns if is_date_like(column)]

    print("\nDate-column check:")
    if not date_columns:
        print("  No date-like column names found.")
        return

    for column in date_columns:
        already_datetime = pd.api.types.is_datetime64_any_dtype(df[column].dtype)
        print(f"  {column}:")
        print(f"    Pandas datetime dtype: {'Yes' if already_datetime else 'No'}")
        print(f"    Stored dtype: {df[column].dtype}")

        if already_datetime:
            print("    Successfully parseable: 100.0%")
            continue

        parsed = pd.to_datetime(df[column], errors="coerce")
        valid_count = int(parsed.notna().sum())
        invalid_count = int(parsed.isna().sum())
        total_count = int(df[column].shape[0])
        valid_percent = (valid_count / total_count * 100.0) if total_count else 0.0

        print(f"    Successfully parseable: {valid_count}/{total_count} ({valid_percent:.2f}%)")
        print(f"    Unparseable or missing: {invalid_count}")


def print_quality_flags(df: pd.DataFrame) -> None:
    """Highlight likely data-quality concerns without changing the data."""
    issues: list[str] = []

    missing = df.isna().sum()
    for column, count in missing[missing > 0].items():
        percent = count / len(df) * 100.0 if len(df) else 0.0
        issues.append(f"Missing values: {column} has {count} ({percent:.2f}%).")

    duplicate_count = int(df.duplicated().sum())
    if duplicate_count:
        issues.append(f"Duplicate rows: {duplicate_count} complete duplicate row(s).")

    for column in df.columns:
        unique_count = df[column].nunique(dropna=True)
        if unique_count == 0:
            issues.append(f"All values missing or unusable: {column}.")
        elif unique_count == 1:
            issues.append(f"Constant column: {column} has only one unique value.")

    for column in df.select_dtypes(include=[np.number]).columns:
        values = df[column].dropna().to_numpy(dtype=float)
        if values.size:
            infinity_count = int(np.isinf(values).sum())
            if infinity_count:
                issues.append(f"Infinite numeric values: {column} has {infinity_count}.")

    for column in df.columns:
        if is_date_like(column) and not pd.api.types.is_datetime64_any_dtype(
            df[column].dtype
        ):
            parsed = pd.to_datetime(df[column], errors="coerce")
            invalid_count = int(parsed.isna().sum())
            if invalid_count:
                issues.append(
                    f"Date parsing concern: {column} has "
                    f"{invalid_count} unparseable or missing value(s)."
                )

    print("\nPotential data-quality issues:")
    if issues:
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("  - No common quality concerns detected.")


def inspect_dataset(label: str, filename: str) -> None:
    """Read one dataset and print a complete read-only inspection report."""
    file_path = RAW_DATA_DIR / filename

    print("\n" + "=" * 72)
    print(f"DATASET: {label}")
    print(f"FILE: data/raw/{filename}")
    print("=" * 72)

    if not file_path.is_file():
        print(f"  WARNING: File not found: {file_path}")
        return

    try:
        df = pd.read_csv(file_path)
    except Exception as exc:
        print(f"  ERROR: Could not read this file: {exc}")
        return

    print("\nShape:")
    print(f"  Rows: {df.shape[0]}")
    print(f"  Columns: {df.shape[1]}")

    print("\nColumn names:")
    for column in df.columns:
        print(f"  - {column}")

    print("\nData types:")
    for column, dtype in df.dtypes.items():
        print(f"  {column}: {dtype}")

    print("\nFirst five rows:")
    print(df.head(5).to_string())

    print("\nMissing values per column:")
    for column, count in df.isna().sum().items():
        print(f"  {column}: {count}")

    print("\nDuplicate rows:")
    print(f"  {int(df.duplicated().sum())}")

    print("\nUnique values for important categorical columns:")
    print_unique_values(df)

    print_numeric_ranges(df)
    print_date_checks(df)
    print_quality_flags(df)


def main() -> None:
    print("MUTUAL FUND ANALYTICS - DAY 2 DATA INSPECTION")
    print(
        "Raw files are read in read-only mode; "
        "no cleaning or file modification is performed."
    )

    for label, filename in DATASETS.items():
        inspect_dataset(label, filename)


if __name__ == "__main__":
    main()
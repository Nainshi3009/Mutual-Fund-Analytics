
import pandas as pd
from pathlib import Path

raw_dir = Path("data/raw")

files = [
    "HDFC_Large_Cap_NAV.csv",
    "SBI_Large_Cap_NAV.csv",
    "ICICI_Large_Cap_NAV.csv",
    "Nippon_Large_Cap_NAV.csv",
    "Axis_Large_Cap_NAV.csv",
    "Kotak_Large_Cap_NAV.csv"
]

print("\nNAV DATA VALIDATION")
print("=" * 60)

for filename in files:
    path = raw_dir / filename

    if not path.exists():
        print(f"\nMISSING FILE: {filename}")
        continue

    df = pd.read_csv(path)

    print(f"\nFile: {filename}")
    print("Shape:", df.shape)
    print("Missing values:", df.isnull().sum().sum())
    print("Duplicate rows:", df.duplicated().sum())
    print("Invalid NAV values:", (df["nav"] <= 0).sum())
    print("Date range:", df["date"].min(), "to", df["date"].max())
    print("Columns:", df.columns.tolist())
# Check invalid NAV records in Axis dataset
axis_file = raw_dir / "Axis_Large_Cap_NAV.csv"
axis_df = pd.read_csv(axis_file)

invalid_rows = axis_df[axis_df["nav"] <= 0]

print("\nInvalid Axis NAV Records:")
print(invalid_rows)
print("\nValidation completed!")

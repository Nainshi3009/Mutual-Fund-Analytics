
import pandas as pd

fund_master = pd.read_csv("data/raw/01_fund_master.csv")
nav_history = pd.read_csv("data/raw/02_nav_history.csv")

fund_codes = set(fund_master["amfi_code"])
nav_codes = set(nav_history["amfi_code"])

missing_codes = fund_codes - nav_codes

print("AMFI CODE VALIDATION")
print("=" * 50)

print("Total unique fund codes:", len(fund_codes))
print("Total unique NAV codes:", len(nav_codes))
print("Codes missing from NAV history:", len(missing_codes))

if missing_codes:
    print("\nMissing AMFI codes:")
    print(sorted(missing_codes))
else:
    print("\nAll fund master codes exist in NAV history!")

print("\nValidation completed!")



import requests
import pandas as pd

url = "https://api.mfapi.in/mf"

print("Downloading complete scheme master...")

response = requests.get(url, timeout=60)
response.raise_for_status()

schemes = response.json()
df = pd.DataFrame(schemes)

print("\nTotal schemes:", len(df))
print("\nColumns:")
print(df.columns.tolist())

# Save complete scheme master
df.to_csv("scheme_master_download.csv", index=False)

fund_keywords = [
    "HDFC",
    "SBI",
    "ICICI",
    "Nippon",
    "Axis",
    "Kotak"
]

for keyword in fund_keywords:
    print("\n" + "=" * 60)
    print("SEARCH:", keyword)

    matches = df[
        df["schemeName"].str.contains(
            keyword, case=False, na=False
        )
        &
        df["schemeName"].str.contains(
            "Direct Plan", case=False, na=False
        )
    ]

    print(
        matches[["schemeCode", "schemeName"]]
        .head(40)
        .to_string(index=False)
    )

print("\nScheme master downloaded successfully!")


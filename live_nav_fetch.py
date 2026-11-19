
import requests
import pandas as pd
from pathlib import Path

# Project data folder
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Verified scheme codes and expected names
schemes = {
    "HDFC_Large_Cap": {
        "code": 119018,
        "expected": "HDFC Large Cap Fund"
    },
    "SBI_Large_Cap": {
        "code": 119598,
        "expected": "SBI Large Cap Fund"
    },
    "ICICI_Large_Cap": {
        "code": 120586,
        "expected": "ICICI Prudential Large Cap Fund"
    },
    "Nippon_Large_Cap": {
        "code": 118632,
        "expected": "Nippon India Large Cap Fund"
    },
    "Axis_Large_Cap": {
        "code": 120465,
        "expected": "Axis Large Cap Fund"
    },
    "Kotak_Large_Cap": {
        "code": 120152,
        "expected": "Kotak Large Cap Fund"
    }
}

for label, details in schemes.items():
    code = details["code"]
    expected_name = details["expected"]

    print(f"\nFetching {label} NAV...")

    url = f"https://api.mfapi.in/mf/{code}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        result = response.json()

        actual_name = result["meta"]["scheme_name"]

        # Validate scheme name before saving
        if expected_name.lower() not in actual_name.lower():
            print("ERROR: Scheme name mismatch!")
            print("Expected:", expected_name)
            print("Received:", actual_name)
            continue

        nav_data = pd.DataFrame(result["data"])

        if nav_data.empty:
            print("No NAV records found.")
            continue

        nav_data["amfi_code"] = code
        nav_data["date"] = pd.to_datetime(
            nav_data["date"], format="%d-%m-%Y"
        )
        nav_data["nav"] = pd.to_numeric(nav_data["nav"])

        nav_data = nav_data[["amfi_code", "date", "nav"]]

        filename = RAW_DIR / f"{label}_NAV.csv"
        nav_data.to_csv(filename, index=False)

        print("Scheme:", actual_name)
        print("Records:", len(nav_data))
        print("Saved:", filename)

    except Exception as error:
        print(f"Failed to fetch {label}: {error}")

print("\nNAV fetching process completed!")

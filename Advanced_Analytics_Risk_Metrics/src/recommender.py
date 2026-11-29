"""Recommend up to three mutual funds using the cleaned project Sharpe ratios.

This is educational analytics only, not investment advice.
"""

from pathlib import Path
import pandas as pd


RISK_MAP = {
    "low": "Low",
    "moderate": "Moderate",
    "high": "High",
}


def find_project_root() -> Path:
    """Return the Mutual_Fund_Analytics project root."""
    current = Path(__file__).resolve()
    for candidate in [current.parent, *current.parents]:
        if (candidate / "data" / "processed" / "scheme_performance_cleaned.csv").exists():
            return candidate
    raise FileNotFoundError("Could not locate Mutual_Fund_Analytics/data/processed.")


def recommend(risk_appetite: str) -> tuple[pd.DataFrame, str]:
    """Return up to three funds matching an exact approved risk grade."""
    normalized = str(risk_appetite).strip().lower()
    if normalized not in RISK_MAP:
        valid = ", ".join(value.title() for value in RISK_MAP)
        return pd.DataFrame(), f"Invalid risk appetite. Enter one of: {valid}."

    risk_grade = RISK_MAP[normalized]
    project_root = find_project_root()
    performance_path = (
        project_root / "data" / "processed" / "scheme_performance_cleaned.csv"
    )
    performance = pd.read_csv(performance_path)

    performance["sharpe_ratio"] = pd.to_numeric(
        performance["sharpe_ratio"], errors="coerce"
    )
    matches = performance.loc[
        performance["risk_grade"].eq(risk_grade)
        & performance["sharpe_ratio"].notna()
    ].copy()
    matches = matches.sort_values(
        ["sharpe_ratio", "scheme_name"], ascending=[False, True], kind="stable"
    )

    columns = [
        "scheme_name",
        "risk_grade",
        "sharpe_ratio",
        "fund_house",
        "category",
        "plan",
        "aum_crore",
        "amfi_code",
    ]
    available_columns = [column for column in columns if column in matches.columns]
    return matches.head(3)[available_columns], risk_grade


def main() -> None:
    """Prompt for a risk appetite and display a clean recommendation table."""
    print("Educational mutual fund recommender")
    print(
        "Sharpe ratios come from scheme_performance_cleaned.csv. "
        "The observation period is not specified in that cleaned dataset."
    )
    print(
        "This recommender is for educational analytics only, not investment advice."
    )

    user_input = input("Enter risk appetite (Low, Moderate, High): ")
    recommendations, risk_result = recommend(user_input)

    if recommendations.empty:
        if risk_result.startswith("Invalid"):
            print(risk_result)
        else:
            print(f"No eligible funds found for exact risk grade: {risk_result}")
        return

    print(f"\nTop matching funds for {risk_result} risk grade:")
    display_columns = [
        "scheme_name",
        "risk_grade",
        "sharpe_ratio",
        "fund_house",
        "category",
        "plan",
        "aum_crore",
        "amfi_code",
    ]
    print(recommendations.to_string(index=False, columns=display_columns))


if __name__ == "__main__":
    main()

# Advanced Analytics + Risk Metrics

## Project objective

This module adds seven advanced analytics for the Mutual Fund Analytics project:

1. Historical NAV VaR and CVaR
2. 90-observation rolling Sharpe ratio
3. Investor cohort analysis
4. SIP continuity analysis
5. Mutual fund recommender
6. Sector HHI concentration
7. Five actual data-driven insights

All outputs are educational analytics and not investment advice.

## Folder structure

```text
Advanced_Analytics_Risk_Metrics/
|-- notebooks/
|   `-- Advanced_Analytics.ipynb
|-- reports/
|   `-- var_cvar_report.csv
|-- charts/
|   `-- rolling_sharpe_chart.png
|-- src/
|   `-- recommender.py
|-- README.md
`-- requirements.txt
```

## Dataset descriptions

- `data/processed/nav_history_cleaned.csv`: 46,000 NAV observations for 40 schemes.
- `data/processed/investor_transactions_cleaned.csv`: 32,778 investor transactions.
- `data/processed/fund_master_cleaned.csv`: 40 fund master records.
- `data/processed/scheme_performance_cleaned.csv`: 40 fund performance records.
- `data/processed/portfolio_holdings_cleaned.csv`: 322 sector holdings for 34 funds.
- `data/processed/bluestock_mf.db`: SQLite copy of the project data and dimensions.

## VaR and CVaR methodology

Daily return is:

```text
(today NAV - previous NAV) / previous NAV
```

Historical VaR at 95% confidence is the 5th percentile of scheme-specific daily returns. CVaR is the mean of returns less than or equal to that percentile threshold.

VaR and CVaR are stored as negative decimal return values. The CSV also provides positive loss percentages using `-100 * decimal_return`.

## Rolling Sharpe methodology

The rolling window contains 90 valid NAV-return observations. Standard deviation uses the sample standard deviation. The formula is:

```text
(rolling mean daily return / rolling standard deviation) × sqrt(252)
```

The risk-free rate is zero because no reliable annual risk-free rate exists in the cleaned project data. Zero-volatility windows and windows with fewer than 90 observations are excluded or missing.

The chart uses the five highest-AUM funds in the performance data that have at least 90 valid NAV returns. AUM is ranked descending and AMFI code ascending breaks ties.

## Cohort methodology

- Cohort year is the calendar year of an investor's first valid transaction.
- Average SIP amount uses SIP transactions only.
- Total invested sums SIP and Lumpsum transactions and excludes Redemptions.
- Preferred fund means the fund with the highest transaction count in the cohort.
- Redemptions do not reduce gross investment.

## SIP continuity methodology

Only investors with at least six valid SIP records are eligible. Same-day SIP investments in different funds remain separate and only exact duplicate transaction records are removed.

Consecutive SIP dates are sorted by investor and date. The average calendar-day gap is calculated for each eligible investor:

```text
average gap > 35 days = at-risk
average gap <= 35 days = consistent
```

Continuity rate is:

```text
100 × consistent eligible investors / all eligible SIP investors
```

## Fund recommender usage

The recommender uses the existing `sharpe_ratio` column from `scheme_performance_cleaned.csv`. The cleaned dataset does not specify that Sharpe ratio's observation period, so it is not described as a 90-day Sharpe ratio.

Risk-grade mappings are exact:

- Low → `Low`
- Moderate → `Moderate`
- High → `High`

`Moderately High` and `Very High` are not combined.

Exact Windows PowerShell commands:

```powershell
cd C:\Users\soura\OneDrive\Desktop\Bluestock_Internship_2026\Mutual_Fund_Analytics
.\.venv\Scripts\python.exe .\Advanced_Analytics_Risk_Metrics\src\recommender.py
```

Then enter `Low`, `Moderate`, or `High`.

## HHI methodology

Each fund's holdings are grouped by sector and repeated sector weights are summed. HHI uses percentage weights:

```text
HHI = sum(sector_weight_pct²)
```

The scale is 0 to 10,000. Higher HHI means greater sector concentration.

All 34 funds with available holdings are categorized as Equity. The six remaining funds have no holdings and are categorized as Debt, so they are excluded from equity HHI analysis. Funds are not normalized when weights are incomplete or sectors are missing. Normalization is performed only for a clearly justified rounding or weight-scale discrepancy, and any such action must be recorded.

## Installation

The existing virtual environment already contains the required packages. A clean install can use:

```powershell
cd C:\Users\soura\OneDrive\Desktop\Bluestock_Internship_2026\Mutual_Fund_Analytics
.\.venv\Scripts\python.exe -m pip install -r .\Advanced_Analytics_Risk_Metrics\requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name bluestock_venv --display-name "Bluestock Mutual Fund .venv"
```

## Run the notebook

```powershell
cd C:\Users\soura\OneDrive\Desktop\Bluestock_Internship_2026\Mutual_Fund_Analytics
.\.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace .\Advanced_Analytics_Risk_Metrics\notebooks\Advanced_Analytics.ipynb
.\.venv\Scripts\jupyter.exe notebook .\Advanced_Analytics_Risk_Metrics\notebooks\Advanced_Analytics.ipynb
```

## Outputs

- `reports/var_cvar_report.csv`
- `charts/rolling_sharpe_chart.png`
- `notebooks/Advanced_Analytics.ipynb`

## Assumptions and limitations

- NAV VaR and CVaR are historical estimates, not probabilities or forecasts.
- Rolling Sharpe uses zero risk-free rate and 252 annualization periods.
- Cohort observations are concentrated in 2024 and 2025.
- Gross invested amount is not net asset value or net investor inflow.
- SIP continuity uses average gaps, not a declared SIP schedule.
- HHI is limited to available 2025-12-31 portfolio holdings.
- The existing performance Sharpe ratio does not include a documented observation period.

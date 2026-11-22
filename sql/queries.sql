-- 1. Top 5 funds by scheme-level AUM
-- fact_performance contains one scheme-level AUM value for each AMFI code.
SELECT
    df.scheme_name AS scheme_name,
    df.fund_house AS fund_house,
    fp.category AS category,
    fp.plan AS plan,
    fp.aum_crore AS aum_crore
FROM fact_performance AS fp
INNER JOIN dim_fund AS df
    ON df.amfi_code = fp.amfi_code
WHERE fp.aum_crore IS NOT NULL
ORDER BY fp.aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT
    dd.year AS year,
    dd.month AS month,
    ROUND(AVG(fn.nav), 4) AS average_nav
FROM fact_nav AS fn
INNER JOIN dim_date AS dd
    ON dd.date = fn.date
GROUP BY dd.year, dd.month
ORDER BY dd.year, dd.month;

-- 3. SIP year-over-year growth by month
-- The schema does not contain a monthly-SIP fact table. This valid
-- alternative compares monthly SIP transaction amounts from fact_transactions
-- with the same month in the previous year.
WITH monthly_sip AS (
    SELECT
        CAST(SUBSTR(transaction_date, 1, 4) AS INTEGER) AS year,
        CAST(SUBSTR(transaction_date, 6, 2) AS INTEGER) AS month,
        SUM(amount_inr) AS sip_amount
    FROM fact_transactions
    WHERE transaction_type = 'SIP'
      AND transaction_date IS NOT NULL
    GROUP BY
        CAST(SUBSTR(transaction_date, 1, 4) AS INTEGER),
        CAST(SUBSTR(transaction_date, 6, 2) AS INTEGER)
),
monthly_sip_with_previous AS (
    SELECT
        year,
        month,
        sip_amount,
        LAG(sip_amount) OVER (
            PARTITION BY month
            ORDER BY year
        ) AS previous_year_sip_amount
    FROM monthly_sip
)
SELECT
    year,
    month,
    sip_amount,
    previous_year_sip_amount,
    CASE
        WHEN previous_year_sip_amount IS NULL
          OR previous_year_sip_amount = 0
        THEN NULL
        ELSE ROUND(
            ((sip_amount - previous_year_sip_amount)
             * 100.0 / previous_year_sip_amount),
            2
        )
    END AS yoy_growth_pct
FROM monthly_sip_with_previous
ORDER BY year, month;

-- 4. Investor transactions by state
SELECT
    state,
    COUNT(*) AS transaction_count,
    SUM(amount_inr) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS average_amount_inr
FROM fact_transactions
WHERE state IS NOT NULL
GROUP BY state
ORDER BY total_amount_inr DESC;

-- 5. Funds with expense ratio below 1%
SELECT
    fp.amfi_code,
    df.scheme_name,
    df.fund_house,
    fp.category,
    fp.plan,
    fp.expense_ratio_pct
FROM fact_performance AS fp
INNER JOIN dim_fund AS df
    ON df.amfi_code = fp.amfi_code
WHERE fp.expense_ratio_pct IS NOT NULL
  AND fp.expense_ratio_pct < 1.0
ORDER BY fp.expense_ratio_pct ASC, df.scheme_name ASC;

-- 6. Latest NAV for every fund
SELECT
    df.amfi_code,
    df.scheme_name,
    df.fund_house,
    fn.date AS latest_nav_date,
    fn.nav AS latest_nav
FROM fact_nav AS fn
INNER JOIN dim_fund AS df
    ON df.amfi_code = fn.amfi_code
WHERE fn.date = (
    SELECT MAX(latest_nav.date)
    FROM fact_nav AS latest_nav
    WHERE latest_nav.amfi_code = fn.amfi_code
)
ORDER BY fn.nav DESC;

-- 7. Top 10 funds by one-year return
SELECT
    fp.amfi_code,
    df.scheme_name,
    df.fund_house,
    fp.category,
    fp.plan,
    fp.return_1yr_pct
FROM fact_performance AS fp
INNER JOIN dim_fund AS df
    ON df.amfi_code = fp.amfi_code
WHERE fp.return_1yr_pct IS NOT NULL
ORDER BY fp.return_1yr_pct DESC
LIMIT 10;

-- 8. Performance summary by fund category
SELECT
    category,
    COUNT(*) AS fund_count,
    ROUND(AVG(return_1yr_pct), 2) AS average_1yr_return_pct,
    ROUND(AVG(return_3yr_pct), 2) AS average_3yr_return_pct,
    ROUND(AVG(expense_ratio_pct), 2) AS average_expense_ratio_pct,
    ROUND(AVG(aum_crore), 2) AS average_scheme_aum_crore
FROM fact_performance
WHERE category IS NOT NULL
GROUP BY category
ORDER BY average_1yr_return_pct DESC;

-- 9. Transaction count and amount by transaction type
SELECT
    transaction_type,
    COUNT(*) AS transaction_count,
    SUM(amount_inr) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS average_amount_inr
FROM fact_transactions
WHERE transaction_type IS NOT NULL
GROUP BY transaction_type
ORDER BY total_amount_inr DESC;

-- 10. Investor distribution by city tier and age group
SELECT
    city_tier,
    age_group,
    COUNT(*) AS investor_transaction_count,
    COUNT(DISTINCT investor_id) AS unique_investor_count,
    SUM(amount_inr) AS total_amount_inr
FROM fact_transactions
WHERE city_tier IS NOT NULL
  AND age_group IS NOT NULL
GROUP BY city_tier, age_group
ORDER BY city_tier, age_group;

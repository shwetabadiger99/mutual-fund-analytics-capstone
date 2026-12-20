SELECT f.scheme_name, f.fund_house, f.category, p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

SELECT f.scheme_name, d.year, d.month, d.month_name, ROUND(AVG(n.nav), 4) AS avg_nav
FROM fact_nav n
JOIN dim_fund f ON f.amfi_code = n.amfi_code
JOIN dim_date d ON d.date_key = n.date_key
WHERE n.amfi_code IN (119551, 120503, 118632, 119092, 120841)
GROUP BY f.scheme_name, d.year, d.month, d.month_name
ORDER BY f.scheme_name, d.year, d.month;

WITH monthly AS (
    SELECT d.full_date AS month_start, d.year, d.month, s.sip_inflow_crore, s.yoy_growth_pct AS reported_yoy_pct
    FROM fact_sip_inflows s
    JOIN dim_date d ON d.date_key = s.date_key
)
SELECT month_start, sip_inflow_crore,
       LAG(sip_inflow_crore, 12) OVER (ORDER BY month_start) AS sip_inflow_12m_ago,
       ROUND((sip_inflow_crore - LAG(sip_inflow_crore, 12) OVER (ORDER BY month_start)) * 100.0
             / LAG(sip_inflow_crore, 12) OVER (ORDER BY month_start), 2) AS yoy_growth_calc_pct,
       reported_yoy_pct
FROM monthly
ORDER BY month_start;

SELECT state,
       COUNT(*) AS total_transactions,
       SUM(CASE WHEN transaction_type = 'SIP' THEN 1 ELSE 0 END) AS sip_count,
       SUM(CASE WHEN transaction_type = 'Lumpsum' THEN 1 ELSE 0 END) AS lumpsum_count,
       SUM(CASE WHEN transaction_type = 'Redemption' THEN 1 ELSE 0 END) AS redemption_count,
       SUM(amount_inr) AS total_amount_inr,
       COUNT(DISTINCT investor_id) AS unique_investors
FROM fact_transactions
GROUP BY state
ORDER BY total_transactions DESC;

SELECT scheme_name, fund_house, plan, category, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct ASC, scheme_name;

SELECT f.category,
       SUM(CASE WHEN t.transaction_type IN ('SIP', 'Lumpsum') THEN t.amount_inr ELSE 0 END) AS gross_inflow_inr,
       SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END) AS redemptions_inr,
       SUM(CASE WHEN t.transaction_type = 'Redemption' THEN -t.amount_inr ELSE t.amount_inr END) AS net_flow_inr
FROM fact_transactions t
JOIN dim_fund f ON f.amfi_code = t.amfi_code
GROUP BY f.category
ORDER BY net_flow_inr DESC;

SELECT category, scheme_name, return_3yr_pct, sharpe_ratio, category_rank
FROM (
    SELECT f.category, f.scheme_name, p.return_3yr_pct, p.sharpe_ratio,
           RANK() OVER (PARTITION BY f.category ORDER BY p.return_3yr_pct DESC) AS category_rank
    FROM fact_performance p
    JOIN dim_fund f ON f.amfi_code = p.amfi_code
)
WHERE category_rank <= 3
ORDER BY category, category_rank;

SELECT f.plan,
       COUNT(*) AS funds,
       ROUND(AVG(f.expense_ratio_pct), 2) AS avg_expense_ratio_pct,
       ROUND(AVG(p.return_1yr_pct), 2) AS avg_return_1yr_pct,
       ROUND(AVG(p.return_3yr_pct), 2) AS avg_return_3yr_pct,
       ROUND(AVG(p.sharpe_ratio), 2) AS avg_sharpe_ratio
FROM dim_fund f
JOIN fact_performance p ON p.amfi_code = f.amfi_code
GROUP BY f.plan;

WITH bounds AS (
    SELECT fund_house, MIN(date_key) AS first_key, MAX(date_key) AS last_key
    FROM fact_aum
    GROUP BY fund_house
)
SELECT b.fund_house,
       a1.aum_crore AS first_aum_crore,
       a2.aum_crore AS latest_aum_crore,
       ROUND((a2.aum_crore - a1.aum_crore) * 100.0 / a1.aum_crore, 2) AS aum_growth_pct
FROM bounds b
JOIN fact_aum a1 ON a1.fund_house = b.fund_house AND a1.date_key = b.first_key
JOIN fact_aum a2 ON a2.fund_house = b.fund_house AND a2.date_key = b.last_key
ORDER BY aum_growth_pct DESC;

SELECT city_tier, age_group,
       COUNT(*) AS sip_transactions,
       ROUND(AVG(amount_inr), 0) AS avg_sip_amount_inr,
       ROUND(SUM(CASE WHEN kyc_status = 'Pending' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS kyc_pending_pct
FROM fact_transactions
WHERE transaction_type = 'SIP'
GROUP BY city_tier, age_group
ORDER BY city_tier, age_group;

# Day 1 - Data Quality Summary

## Datasets loaded

| Dataset | Rows | Columns |
|---|---|---|
| fund_master | 40 | 15 |
| nav_history | 46,000 | 3 |
| aum_by_fund_house | 90 | 5 |
| monthly_sip_inflows | 48 | 6 |
| category_inflows | 144 | 3 |
| industry_folio_count | 21 | 6 |
| scheme_performance | 40 | 19 |
| investor_transactions | 32,778 | 13 |
| portfolio_holdings | 322 | 8 |
| benchmark_indices | 8,050 | 3 |

## AMFI code validation

- fund_master has 40 unique codes; all present in nav_history: **YES**
- nav_history has 1,150 to 1,150 rows per fund
- Codes in scheme_performance, investor_transactions and portfolio_holdings all exist in fund_master.

## Anomalies / items to handle in Day 2

- monthly_sip_inflows: 12 nulls in 'yoy_growth_pct'
- Date columns load as text (str) - convert with pd.to_datetime in Day 2 cleaning
- nav_history covers 2022-01-03 to 2026-05-29 - a historical snapshot, so use live NAV for current values
- fund_master: sub_category has both 'Index' and 'Index/ETF' - inconsistent labelling
- fund_master: only categories ['Debt', 'Equity'] present (no Hybrid/Other)
- investor_transactions: 9231 transactions fall on weekends (markets closed)
- investor_transactions: 880 SIP amounts are below the fund's min_sip_amount
- investor_transactions: 2632 transactions have KYC status 'Pending'
- investor_transactions covers 2024-01-01 to 2025-05-30 - shorter than the nav_history window
- portfolio_holdings: no holdings for 6 funds [100025, 101208, 118636, 119120, 120507, 120844] (debt/liquid funds)
- portfolio_holdings: weights of 18 funds do not sum to exactly 100 (rounding)
- portfolio_holdings: current_price_inr spans 247-7943 for all stocks - looks synthetic, not real market prices
- monthly_sip_inflows: yoy_growth_pct is null for the first 12 months (expected - no prior year)
- industry_folio_count is quarterly (21 rows) while SIP/category data is monthly

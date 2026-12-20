# Day 2 - Cleaning Report

## Row counts: source vs cleaned

| Dataset | Source rows | Cleaned rows | Note |
|---|---|---|---|
| fund_master | 40 | 40 |  |
| nav_history | 46,000 | 64,320 | daily calendar with forward-fill |
| aum_by_fund_house | 90 | 90 |  |
| monthly_sip_inflows | 48 | 48 |  |
| category_inflows | 144 | 144 |  |
| industry_folio_count | 21 | 21 |  |
| scheme_performance | 40 | 40 |  |
| investor_transactions | 32,778 | 32,778 |  |
| portfolio_holdings | 322 | 322 |  |
| benchmark_indices | 8,050 | 8,050 |  |

## Cleaning log

- **fund_master**: standardised sub_category 'Index/ETF' -> 'Index' in 1 rows
- **fund_master**: 0 funds with expense_ratio outside 0.1-2.5%
- **nav_history**: source rows: 46,000
- **nav_history**: expanded to daily calendar: 64,320 rows, 18,320 forward-filled (weekends/holidays)
- **nav_history**: validated: all NAV values > 0
- **aum_by_fund_house**: 0 rows where aum_lakh_crore and aum_crore disagree
- **monthly_sip_inflows**: month converted to first-of-month date
- **industry_folio_count**: 0 rows where component folios do not add up to total (tolerance 0.05)
- **scheme_performance**: 0 rows flagged: expense_ratio outside 0.1-2.5%
- **scheme_performance**: 0 rows flagged: missing numeric value
- **scheme_performance**: 0 rows flagged: return_1yr_pct outlier (|z|>3)
- **scheme_performance**: 0 rows flagged: return_3yr_pct outlier (|z|>3)
- **scheme_performance**: 0 rows flagged: return_5yr_pct outlier (|z|>3)
- **scheme_performance**: 3 rows flagged: sharpe_ratio above 3 (unusually high)
- **scheme_performance**: 0 rows flagged: negative sharpe_ratio
- **scheme_performance**: 0 rows flagged: max_drawdown_pct should be negative
- **scheme_performance**: 0 rows flagged: beta outside 0-1.5
- **scheme_performance**: 0 rows flagged: alpha does not equal return_3yr - benchmark_3yr
- **scheme_performance**: 0 rows flagged: expense_ratio differs from fund_master
- **scheme_performance**: 0 rows flagged: risk_grade differs from fund_master
- **investor_transactions**: source rows: 32,778
- **investor_transactions**: transaction_type standardised: {'SIP': 19716, 'Lumpsum': 8095, 'Redemption': 4967}
- **investor_transactions**: validated: all amount_inr > 0
- **investor_transactions**: kyc_status values: {'Verified': 30146, 'Pending': 2632}
- **investor_transactions**: flagged 9,231 weekend transactions and 880 SIPs below fund minimum (kept, not dropped)

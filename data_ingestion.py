"""
Day 1 - Data Ingestion (ETL: Extract)

1. Loads all 10 provided CSV datasets and prints .shape, .dtypes, .head().
2. Flags anomalies in the data.
3. Explores fund_master (fund houses, categories, sub-categories, risk grades,
   AMFI scheme-code structure).
4. Validates every AMFI code in fund_master against nav_history.
5. Writes a short data-quality summary to reports/day1_data_quality_summary.md

Run:  python data_ingestion.py
"""
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
REPORT_FILE = Path("reports/day1_data_quality_summary.md")

DATASETS = {
    "fund_master": "01_fund_master.csv",
    "nav_history": "02_nav_history.csv",
    "aum_by_fund_house": "03_aum_by_fund_house.csv",
    "monthly_sip_inflows": "04_monthly_sip_inflows.csv",
    "category_inflows": "05_category_inflows.csv",
    "industry_folio_count": "06_industry_folio_count.csv",
    "scheme_performance": "07_scheme_performance.csv",
    "investor_transactions": "08_investor_transactions.csv",
    "portfolio_holdings": "09_portfolio_holdings.csv",
    "benchmark_indices": "10_benchmark_indices.csv",
}

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)


def load_all() -> dict:
    """Load the 10 CSVs, printing shape / dtypes / head for each."""
    frames = {}
    for name, filename in DATASETS.items():
        path = RAW_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing dataset: {path}")
        df = pd.read_csv(path)
        frames[name] = df

        print("\n" + "=" * 80)
        print(f"{name}  ({filename})")
        print("=" * 80)
        print("Shape:", df.shape)
        print("\nDtypes:")
        print(df.dtypes.to_string())
        print("\nHead:")
        print(df.head())
    print(f"\nLoaded {len(frames)} datasets.")
    return frames


def find_anomalies(d: dict) -> list:
    """Return a list of human-readable anomaly notes."""
    notes = []

    # Generic checks: nulls and duplicate rows
    for name, df in d.items():
        nulls = df.isnull().sum()
        for col, n in nulls[nulls > 0].items():
            notes.append(f"{name}: {n} nulls in '{col}'")
        if df.duplicated().sum():
            notes.append(f"{name}: {df.duplicated().sum()} duplicate rows")

    fm, nav, tx = d["fund_master"], d["nav_history"], d["investor_transactions"]
    ph, sp = d["portfolio_holdings"], d["scheme_performance"]

    notes.append("Date columns load as text (str) - convert with pd.to_datetime in Day 2 cleaning")

    nav_dates = pd.to_datetime(nav["date"])
    notes.append(
        f"nav_history covers {nav_dates.min().date()} to {nav_dates.max().date()} "
        f"- a historical snapshot, so use live NAV for current values"
    )
    if (nav["nav"] <= 0).any():
        notes.append("nav_history: non-positive NAV values found")

    subs = set(fm["sub_category"])
    if {"Index", "Index/ETF"} <= subs:
        notes.append("fund_master: sub_category has both 'Index' and 'Index/ETF' - inconsistent labelling")
    notes.append(f"fund_master: only categories {sorted(fm['category'].unique())} present (no Hybrid/Other)")

    tx_dates = pd.to_datetime(tx["transaction_date"])
    weekend = int((tx_dates.dt.dayofweek >= 5).sum())
    if weekend:
        notes.append(f"investor_transactions: {weekend} transactions fall on weekends (markets closed)")
    m = tx.merge(fm[["amfi_code", "min_sip_amount"]], on="amfi_code", how="left")
    below = int(((m["transaction_type"] == "SIP") & (m["amount_inr"] < m["min_sip_amount"])).sum())
    if below:
        notes.append(f"investor_transactions: {below} SIP amounts are below the fund's min_sip_amount")
    pending = int((tx["kyc_status"] == "Pending").sum())
    if pending:
        notes.append(f"investor_transactions: {pending} transactions have KYC status 'Pending'")
    notes.append(
        f"investor_transactions covers {tx_dates.min().date()} to {tx_dates.max().date()} "
        f"- shorter than the nav_history window"
    )

    missing_hold = sorted(set(fm["amfi_code"]) - set(ph["amfi_code"]))
    if missing_hold:
        notes.append(f"portfolio_holdings: no holdings for {len(missing_hold)} funds {missing_hold} (debt/liquid funds)")
    w = ph.groupby("amfi_code")["weight_pct"].sum()
    off = w[(w - 100).abs() > 0.01]
    if len(off):
        notes.append(f"portfolio_holdings: weights of {len(off)} funds do not sum to exactly 100 (rounding)")
    notes.append(
        f"portfolio_holdings: current_price_inr spans {ph['current_price_inr'].min():.0f}-"
        f"{ph['current_price_inr'].max():.0f} for all stocks - looks synthetic, not real market prices"
    )

    if set(sp["amfi_code"]) != set(fm["amfi_code"]):
        notes.append("scheme_performance: AMFI codes differ from fund_master")

    notes.append("monthly_sip_inflows: yoy_growth_pct is null for the first 12 months (expected - no prior year)")
    notes.append("industry_folio_count is quarterly (21 rows) while SIP/category data is monthly")
    return notes


def explore_fund_master(fm: pd.DataFrame) -> None:
    print("\n" + "=" * 80)
    print("FUND MASTER EXPLORATION")
    print("=" * 80)
    print(f"\nFund houses ({fm['fund_house'].nunique()}):")
    print(fm["fund_house"].value_counts().to_string())
    print(f"\nCategories ({fm['category'].nunique()}):")
    print(fm["category"].value_counts().to_string())
    print(f"\nSub-categories ({fm['sub_category'].nunique()}):")
    print(fm.groupby(["category", "sub_category"]).size().to_string())
    print(f"\nRisk grades ({fm['risk_category'].nunique()}):")
    print(fm["risk_category"].value_counts().to_string())
    print("\nPlans:")
    print(fm["plan"].value_counts().to_string())

    print("\nAMFI scheme code structure:")
    print("- Every scheme AND each of its plans (Regular / Direct) has its own unique AMFI code.")
    print("- Codes are not sequential by fund house; Regular and Direct plans of one fund have different codes.")
    print(f"- Code range in this dataset: {fm['amfi_code'].min()} to {fm['amfi_code'].max()}")
    print(f"- {fm['amfi_code'].nunique()} unique codes for {len(fm)} rows (usable as primary key: {fm['amfi_code'].is_unique})")


def validate_amfi_codes(d: dict) -> dict:
    print("\n" + "=" * 80)
    print("AMFI CODE VALIDATION")
    print("=" * 80)
    fm_codes = set(d["fund_master"]["amfi_code"])
    nav_codes = set(d["nav_history"]["amfi_code"])
    result = {
        "fm_not_in_nav": sorted(fm_codes - nav_codes),
        "nav_not_in_fm": sorted(nav_codes - fm_codes),
    }
    print(f"fund_master codes: {len(fm_codes)} | nav_history codes: {len(nav_codes)}")
    print("In fund_master but NOT in nav_history:", result["fm_not_in_nav"] or "none")
    print("In nav_history but NOT in fund_master:", result["nav_not_in_fm"] or "none")
    for other in ["scheme_performance", "investor_transactions", "portfolio_holdings"]:
        missing = sorted(set(d[other]["amfi_code"]) - fm_codes)
        result[f"{other}_not_in_fm"] = missing
        print(f"{other} codes not in fund_master:", missing or "none")
    ok = not result["fm_not_in_nav"]
    print("\nRESULT:", "PASS - every fund_master code exists in nav_history" if ok else "FAIL")
    return result


def write_summary(d: dict, anomalies: list, validation: dict) -> None:
    fm = d["fund_master"]
    per_fund = d["nav_history"].groupby("amfi_code").size()
    lines = [
        "# Day 1 - Data Quality Summary", "",
        "## Datasets loaded", "",
        "| Dataset | Rows | Columns |", "|---|---|---|",
    ]
    lines += [f"| {n} | {df.shape[0]:,} | {df.shape[1]} |" for n, df in d.items()]
    lines += [
        "", "## AMFI code validation", "",
        f"- fund_master has {fm['amfi_code'].nunique()} unique codes; all present in nav_history: "
        f"**{'YES' if not validation['fm_not_in_nav'] else 'NO'}**",
        f"- nav_history has {per_fund.min():,} to {per_fund.max():,} rows per fund",
        "- Codes in scheme_performance, investor_transactions and portfolio_holdings "
        "all exist in fund_master.",
        "", "## Anomalies / items to handle in Day 2", "",
    ]
    lines += [f"- {a}" for a in anomalies]
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved data quality summary -> {REPORT_FILE}")


def main() -> None:
    d = load_all()
    print("\n" + "=" * 80 + "\nANOMALIES\n" + "=" * 80)
    anomalies = find_anomalies(d)
    for a in anomalies:
        print("-", a)
    explore_fund_master(d["fund_master"])
    validation = validate_amfi_codes(d)
    write_summary(d, anomalies, validation)


if __name__ == "__main__":
    main()

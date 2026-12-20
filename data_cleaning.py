from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
REPORT_FILE = Path("reports/day2_cleaning_report.md")

FILES = {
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

TX_TYPE_MAP = {
    "sip": "SIP",
    "systematicinvestmentplan": "SIP",
    "lumpsum": "Lumpsum",
    "lumpsumpayment": "Lumpsum",
    "onetime": "Lumpsum",
    "redemption": "Redemption",
    "redeem": "Redemption",
    "withdrawal": "Redemption",
}
KYC_VALUES = {"Verified", "Pending"}
EXPENSE_MIN, EXPENSE_MAX = 0.1, 2.5

LOG = []


def log(dataset, message):
    LOG.append((dataset, message))
    print(f"[{dataset}] {message}")


def read(name):
    return pd.read_csv(RAW_DIR / FILES[name])


def strip_text(df):
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


def parse_dates(series):
    return pd.to_datetime(series, errors="coerce", format="mixed")


def drop_bad_dates(df, col, name):
    bad = df[col].isna()
    if bad.any():
        log(name, f"dropped {int(bad.sum())} rows with unparseable '{col}'")
        df = df[~bad]
    return df


def drop_duplicates(df, name, subset=None):
    n = int(df.duplicated(subset=subset).sum())
    if n:
        log(name, f"removed {n} duplicate rows")
        df = df.drop_duplicates(subset=subset, keep="first")
    return df


def clean_fund_master():
    name = "fund_master"
    df = strip_text(read(name))
    df = drop_duplicates(df, name, ["amfi_code"])
    n = int((df["sub_category"] == "Index/ETF").sum())
    df["sub_category"] = df["sub_category"].replace({"Index/ETF": "Index"})
    log(name, f"standardised sub_category 'Index/ETF' -> 'Index' in {n} rows")
    df["launch_date"] = parse_dates(df["launch_date"])
    df = drop_bad_dates(df, "launch_date", name)
    df["launch_date"] = df["launch_date"].dt.strftime("%Y-%m-%d")
    out_of_range = ~df["expense_ratio_pct"].between(EXPENSE_MIN, EXPENSE_MAX)
    log(name, f"{int(out_of_range.sum())} funds with expense_ratio outside {EXPENSE_MIN}-{EXPENSE_MAX}%")
    return df.reset_index(drop=True)


def clean_nav_history():
    name = "nav_history"
    df = strip_text(read(name))
    log(name, f"source rows: {len(df):,}")
    df["date"] = parse_dates(df["date"])
    df = drop_bad_dates(df, "date", name)
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = drop_duplicates(df, name, ["amfi_code", "date"])
    df = df.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    bad_nav = df["nav"].isna() | (df["nav"] <= 0)
    if bad_nav.any():
        log(name, f"set {int(bad_nav.sum())} NAV values <= 0 or non-numeric to missing (will be forward-filled)")
        df.loc[bad_nav, "nav"] = np.nan

    parts = []
    for code, grp in df.groupby("amfi_code"):
        grp = grp.set_index("date")
        full_index = pd.date_range(grp.index.min(), grp.index.max(), freq="D")
        grp = grp.reindex(full_index)
        grp["amfi_code"] = code
        grp["is_forward_filled"] = grp["nav"].isna().astype(int)
        grp["nav"] = grp["nav"].ffill()
        parts.append(grp.rename_axis("date").reset_index())
    out = pd.concat(parts, ignore_index=True)
    filled = int(out["is_forward_filled"].sum())
    log(name, f"expanded to daily calendar: {len(out):,} rows, {filled:,} forward-filled (weekends/holidays)")
    assert (out["nav"] > 0).all(), "NAV validation failed"
    log(name, "validated: all NAV values > 0")
    out["nav"] = out["nav"].round(4)
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out[["amfi_code", "date", "nav", "is_forward_filled"]]


def clean_aum():
    name = "aum_by_fund_house"
    df = strip_text(read(name))
    df["date"] = parse_dates(df["date"])
    df = drop_bad_dates(df, "date", name)
    df = drop_duplicates(df, name, ["date", "fund_house"])
    mismatch = int(((df["aum_lakh_crore"] * 100000 - df["aum_crore"]).abs() > 1000).sum())
    log(name, f"{mismatch} rows where aum_lakh_crore and aum_crore disagree")
    df = df.sort_values(["date", "fund_house"])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df.reset_index(drop=True)


def month_to_date(df, col, name):
    df[col] = parse_dates(df[col])
    df = drop_bad_dates(df, col, name)
    df[col] = df[col].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
    return df


def clean_sip():
    name = "monthly_sip_inflows"
    df = strip_text(read(name))
    df = month_to_date(df, "month", name)
    df = drop_duplicates(df, name, ["month"])
    df = df.sort_values("month").reset_index(drop=True)
    log(name, "month converted to first-of-month date")
    return df


def clean_category_inflows():
    name = "category_inflows"
    df = strip_text(read(name))
    df = month_to_date(df, "month", name)
    df = drop_duplicates(df, name, ["month", "category"])
    return df.sort_values(["month", "category"]).reset_index(drop=True)


def clean_folio():
    name = "industry_folio_count"
    df = strip_text(read(name))
    df = month_to_date(df, "month", name)
    df = drop_duplicates(df, name, ["month"])
    parts = df[["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]].sum(axis=1)
    off = int(((parts - df["total_folios_crore"]).abs() > 0.05).sum())
    log(name, f"{off} rows where component folios do not add up to total (tolerance 0.05)")
    return df.sort_values("month").reset_index(drop=True)


def clean_performance(fund_master):
    name = "scheme_performance"
    df = strip_text(read(name))
    df = drop_duplicates(df, name, ["amfi_code"])
    numeric_cols = [c for c in df.columns if c not in ("amfi_code", "scheme_name", "fund_house", "category", "plan", "risk_grade")]
    for col in numeric_cols:
        before = df[col].isna().sum()
        df[col] = pd.to_numeric(df[col], errors="coerce")
        coerced = int(df[col].isna().sum() - before)
        if coerced:
            log(name, f"{coerced} non-numeric values in '{col}' converted to missing")

    notes = {i: [] for i in df.index}

    def flag(mask, text):
        for i in df.index[mask.fillna(False)]:
            notes[i].append(text)
        log(name, f"{int(mask.fillna(False).sum())} rows flagged: {text}")

    flag(~df["expense_ratio_pct"].between(EXPENSE_MIN, EXPENSE_MAX), "expense_ratio outside 0.1-2.5%")
    flag(df[numeric_cols].isna().any(axis=1), "missing numeric value")
    for col in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct"]:
        z = (df[col] - df[col].mean()) / df[col].std()
        flag(z.abs() > 3, f"{col} outlier (|z|>3)")
    flag(df["sharpe_ratio"] > 3, "sharpe_ratio above 3 (unusually high)")
    flag(df["sharpe_ratio"] < 0, "negative sharpe_ratio")
    flag(df["max_drawdown_pct"] > 0, "max_drawdown_pct should be negative")
    flag(~df["beta"].between(0, 1.5), "beta outside 0-1.5")
    flag((df["return_3yr_pct"] - df["benchmark_3yr_pct"] - df["alpha"]).abs() > 0.01, "alpha does not equal return_3yr - benchmark_3yr")

    fm = fund_master.set_index("amfi_code")
    exp_master = df["amfi_code"].map(fm["expense_ratio_pct"])
    flag((df["expense_ratio_pct"] - exp_master).abs() > 0.001, "expense_ratio differs from fund_master")
    risk_master = df["amfi_code"].map(fm["risk_category"])
    flag(df["risk_grade"] != risk_master, "risk_grade differs from fund_master")

    df["anomaly_flag"] = [int(bool(notes[i])) for i in df.index]
    df["anomaly_notes"] = ["; ".join(notes[i]) if notes[i] else "" for i in df.index]
    return df.reset_index(drop=True)


def clean_transactions(fund_master):
    name = "investor_transactions"
    df = strip_text(read(name))
    log(name, f"source rows: {len(df):,}")

    key = df["transaction_type"].str.lower().str.replace(r"[^a-z]", "", regex=True)
    df["transaction_type"] = key.map(TX_TYPE_MAP)
    unmapped = int(df["transaction_type"].isna().sum())
    if unmapped:
        log(name, f"dropped {unmapped} rows with unrecognised transaction_type")
        df = df[df["transaction_type"].notna()]
    log(name, f"transaction_type standardised: {df['transaction_type'].value_counts().to_dict()}")

    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    bad_amt = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    if bad_amt.any():
        log(name, f"dropped {int(bad_amt.sum())} rows with amount <= 0 or non-numeric")
        df = df[~bad_amt]
    log(name, "validated: all amount_inr > 0")
    df["amount_inr"] = df["amount_inr"].astype("int64")

    df["transaction_date"] = parse_dates(df["transaction_date"])
    df = drop_bad_dates(df, "transaction_date", name)

    df["kyc_status"] = df["kyc_status"].str.title()
    bad_kyc = ~df["kyc_status"].isin(KYC_VALUES)
    if bad_kyc.any():
        log(name, f"dropped {int(bad_kyc.sum())} rows with invalid kyc_status")
        df = df[~bad_kyc]
    log(name, f"kyc_status values: {df['kyc_status'].value_counts().to_dict()}")

    unknown = ~df["amfi_code"].isin(fund_master["amfi_code"])
    if unknown.any():
        log(name, f"dropped {int(unknown.sum())} rows with amfi_code not in fund_master")
        df = df[~unknown]

    df = drop_duplicates(df, name)
    df = df.sort_values(["transaction_date", "investor_id", "amfi_code"]).reset_index(drop=True)
    df["is_weekend"] = (df["transaction_date"].dt.dayofweek >= 5).astype(int)
    min_sip = df["amfi_code"].map(fund_master.set_index("amfi_code")["min_sip_amount"])
    df["below_min_sip"] = ((df["transaction_type"] == "SIP") & (df["amount_inr"] < min_sip)).astype(int)
    log(name, f"flagged {int(df['is_weekend'].sum()):,} weekend transactions and {int(df['below_min_sip'].sum()):,} SIPs below fund minimum (kept, not dropped)")
    df["transaction_date"] = df["transaction_date"].dt.strftime("%Y-%m-%d")
    df.insert(0, "transaction_id", [f"TXN{i:06d}" for i in range(1, len(df) + 1)])
    return df


def clean_holdings(fund_master):
    name = "portfolio_holdings"
    df = strip_text(read(name))
    df["portfolio_date"] = parse_dates(df["portfolio_date"])
    df = drop_bad_dates(df, "portfolio_date", name)
    df = drop_duplicates(df, name, ["amfi_code", "stock_symbol", "portfolio_date"])
    bad = (df["weight_pct"] <= 0) | (df["weight_pct"] > 100) | (df["market_value_cr"] <= 0) | (df["current_price_inr"] <= 0)
    if bad.any():
        log(name, f"dropped {int(bad.sum())} rows with invalid weight/value/price")
        df = df[~bad]
    unknown = ~df["amfi_code"].isin(fund_master["amfi_code"])
    if unknown.any():
        log(name, f"dropped {int(unknown.sum())} rows with amfi_code not in fund_master")
        df = df[~unknown]
    df["portfolio_date"] = df["portfolio_date"].dt.strftime("%Y-%m-%d")
    return df.sort_values(["amfi_code", "weight_pct"], ascending=[True, False]).reset_index(drop=True)


def clean_benchmarks():
    name = "benchmark_indices"
    df = strip_text(read(name))
    df["date"] = parse_dates(df["date"])
    df = drop_bad_dates(df, "date", name)
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")
    bad = df["close_value"].isna() | (df["close_value"] <= 0)
    if bad.any():
        log(name, f"dropped {int(bad.sum())} rows with close_value <= 0 or non-numeric")
        df = df[~bad]
    df = drop_duplicates(df, name, ["date", "index_name"])
    df = df.sort_values(["index_name", "date"]).reset_index(drop=True)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def write_report(rows):
    lines = [
        "# Day 2 - Cleaning Report", "",
        "## Row counts: source vs cleaned", "",
        "| Dataset | Source rows | Cleaned rows | Note |", "|---|---|---|---|",
    ]
    for name, src, cleaned in rows:
        note = "daily calendar with forward-fill" if name == "nav_history" and cleaned != src else ""
        lines.append(f"| {name} | {src:,} | {cleaned:,} | {note} |")
    lines += ["", "## Cleaning log", ""]
    lines += [f"- **{d}**: {m}" for d, m in LOG]
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved -> {REPORT_FILE}")


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    fund_master = clean_fund_master()
    cleaned = {
        "fund_master": fund_master,
        "nav_history": clean_nav_history(),
        "aum_by_fund_house": clean_aum(),
        "monthly_sip_inflows": clean_sip(),
        "category_inflows": clean_category_inflows(),
        "industry_folio_count": clean_folio(),
        "scheme_performance": clean_performance(fund_master),
        "investor_transactions": clean_transactions(fund_master),
        "portfolio_holdings": clean_holdings(fund_master),
        "benchmark_indices": clean_benchmarks(),
    }
    rows = []
    for name, df in cleaned.items():
        out = PROCESSED_DIR / f"{name}_clean.csv"
        df.to_csv(out, index=False)
        rows.append((name, len(pd.read_csv(RAW_DIR / FILES[name])), len(df)))
        print(f"saved {out}  {df.shape}")
    write_report(rows)


if __name__ == "__main__":
    main()

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "bluestock_mf.db"
OUT_DIR = Path(__file__).resolve().parent / "powerbi_data"

BENCHMARK_MAP = {
    "NIFTY 50 TRI": ("NIFTY50", 0),
    "NIFTY 100 TRI": ("NIFTY100", 0),
    "NIFTY 500 TRI": ("NIFTY500", 0),
    "NIFTY Midcap 150 TRI": ("NIFTY_MIDCAP150", 0),
    "BSE 250 SmallCap TRI": ("BSE_SMALLCAP", 0),
    "CRISIL Liquid Fund AI Index": ("CRISIL_LIQUID", 0),
    "CRISIL Dynamic Gilt Index": ("CRISIL_GILT", 0),
    "CRISIL Short Term Bond Index": ("CRISIL_GILT", 1),
    "NIFTY Midcap 50 TRI": ("NIFTY_MIDCAP150", 1),
    "NIFTY Large Midcap 250 TRI": ("NIFTY500", 1),
}

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]


def query(conn, sql):
    return pd.read_sql_query(sql, conn)


def save(df, name):
    path = OUT_DIR / f"{name}.csv"
    df.to_csv(path, index=False)
    print(f"{name}.csv  {len(df):,} rows, {df.shape[1]} columns")


def build_dim_date(conn):
    d = query(conn, "SELECT * FROM dim_date ORDER BY date_key")
    out = pd.DataFrame({
        "date": d["full_date"],
        "date_key": d["date_key"],
        "year": d["year"].astype(str),
        "quarter": "Q" + d["quarter"].astype(str),
        "month_num": d["month"],
        "month_name": d["month_name"],
        "month_short": d["month_name"].str[:3],
        "year_month": d["year"].astype(str) + "-" + d["month"].astype(str).str.zfill(2),
        "financial_year": d["financial_year"],
        "day_of_week": d["day_of_week"],
        "is_weekend": d["is_weekend"],
    })
    return out


def build_dim_fund(conn):
    f = query(conn, "SELECT * FROM dim_fund")
    mapped = f["benchmark"].map(lambda b: BENCHMARK_MAP.get(b, (None, 1)))
    f["benchmark_index"] = mapped.map(lambda t: t[0])
    f["benchmark_is_proxy"] = mapped.map(lambda t: t[1])
    f["scheme_short"] = f["scheme_name"].str.split(" - ").str[0].str.replace(" Fund", "", regex=False)
    return f


def build_nav_vs_benchmark(conn, dim_fund):
    nav = query(conn, """
        SELECT n.amfi_code, d.full_date AS date, n.nav
        FROM fact_nav n JOIN dim_date d ON d.date_key = n.date_key
        WHERE n.is_forward_filled = 0
    """)
    bench = query(conn, """
        SELECT d.full_date AS date, b.index_name, b.close_value
        FROM fact_benchmark b JOIN dim_date d ON d.date_key = b.date_key
    """)
    nav["date"] = pd.to_datetime(nav["date"])
    bench["date"] = pd.to_datetime(bench["date"])
    bench_wide = bench.pivot(index="date", columns="index_name", values="close_value").sort_index()

    parts = []
    index_of = dim_fund.set_index("amfi_code")["benchmark_index"]
    for code, g in nav.groupby("amfi_code"):
        idx = index_of.get(code)
        if idx is None or idx not in bench_wide.columns:
            continue
        g = g.sort_values("date").set_index("date")
        b = bench_wide[idx].reindex(g.index).ffill().bfill()
        out = pd.DataFrame({
            "amfi_code": code,
            "date": g.index.strftime("%Y-%m-%d"),
            "nav": g["nav"].values,
            "nav_rebased": (g["nav"] / g["nav"].iloc[0] * 100).round(4).values,
            "benchmark_rebased": (b / b.iloc[0] * 100).round(4).values,
        })
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def build_sip_vs_nifty(conn):
    sip = query(conn, """
        SELECT d.full_date AS date, s.sip_inflow_crore
        FROM fact_sip_inflows s JOIN dim_date d ON d.date_key = s.date_key ORDER BY d.full_date
    """)
    nifty = query(conn, """
        SELECT d.full_date AS date, b.close_value
        FROM fact_benchmark b JOIN dim_date d ON d.date_key = b.date_key
        WHERE b.index_name = 'NIFTY50'
    """)
    nifty["date"] = pd.to_datetime(nifty["date"])
    month_end = nifty.set_index("date")["close_value"].resample("MS").last().rename("nifty50_month_end")
    sip["date"] = pd.to_datetime(sip["date"])
    out = sip.merge(month_end.reset_index(), on="date", how="left")
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out


def dated(conn, table, columns):
    cols = ", ".join(f"t.{c}" for c in columns)
    return query(conn, f"SELECT d.full_date AS date, {cols} FROM {table} t JOIN dim_date d ON d.date_key = t.date_key")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)

    dim_fund = build_dim_fund(conn)
    save(dim_fund, "dim_fund")
    save(build_dim_date(conn), "dim_date")
    save(dated(conn, "fact_nav", ["amfi_code", "nav", "is_forward_filled"]), "fact_nav")
    save(build_nav_vs_benchmark(conn, dim_fund), "fact_nav_vs_benchmark")
    save(query(conn, "SELECT * FROM fact_performance"), "fact_performance")

    tx_cols = ["transaction_id", "investor_id", "amfi_code", "transaction_type", "amount_inr", "state", "city",
               "city_tier", "age_group", "gender", "annual_income_lakh", "payment_mode", "kyc_status", "is_weekend", "below_min_sip"]
    save(dated(conn, "fact_transactions", tx_cols), "fact_transactions")
    save(dated(conn, "fact_aum", ["fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"]), "fact_aum")
    save(dated(conn, "fact_sip_inflows", ["sip_inflow_crore", "active_sip_accounts_crore", "new_sip_accounts_lakh", "sip_aum_lakh_crore", "yoy_growth_pct"]), "fact_sip_inflows")
    save(dated(conn, "fact_category_inflows", ["category", "net_inflow_crore"]), "fact_category_inflows")
    save(dated(conn, "fact_folio_count", ["total_folios_crore", "equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]), "fact_folio_count")
    save(dated(conn, "fact_benchmark", ["index_name", "close_value"]), "fact_benchmark")
    save(build_sip_vs_nifty(conn), "sip_vs_nifty_monthly")
    conn.close()
    print(f"\nPower BI data written to {OUT_DIR}")


if __name__ == "__main__":
    main()

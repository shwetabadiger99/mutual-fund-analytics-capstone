"""
Day 1 - Live NAV fetch from mfapi.in

Part A: GET https://api.mfapi.in/mf/125497 (HDFC Top 100 Direct), parse the JSON
        and save the full NAV history as a raw CSV.
Part B: Fetch the 5 key schemes (SBI, ICICI, Nippon, Axis, Kotak) and save a
        combined raw CSV (full history) plus a one-row-per-scheme latest snapshot.

Run:  python live_nav_fetch.py
"""
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://api.mfapi.in/mf"
RAW_DIR = Path("data/raw")
FUND_MASTER = RAW_DIR / "01_fund_master.csv"

HDFC_TOP100_CODE = 125497

KEY_SCHEMES = {
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def fetch_scheme(code: int, retries: int = 3, timeout: int = 30):
    """Return (meta dict, NAV DataFrame) for one scheme, or (None, None) on failure."""
    url = f"{BASE_URL}/{code}"
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("status") != "SUCCESS" or not payload.get("data"):
                print(f"  [{code}] API returned no data: status={payload.get('status')}")
                return None, None

            df = pd.DataFrame(payload["data"])           # columns: date, nav (both strings)
            df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
            df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
            df = df.dropna(subset=["nav"]).sort_values("date").reset_index(drop=True)

            meta = payload.get("meta", {})
            df.insert(0, "amfi_code", code)
            df.insert(1, "scheme_name", meta.get("scheme_name"))
            df.insert(2, "fund_house", meta.get("fund_house"))
            return meta, df
        except (requests.RequestException, ValueError) as err:
            print(f"  [{code}] attempt {attempt}/{retries} failed: {err}")
            time.sleep(2 * attempt)
    return None, None


def load_master_names() -> dict:
    if FUND_MASTER.exists():
        fm = pd.read_csv(FUND_MASTER)
        return dict(zip(fm["amfi_code"], fm["scheme_name"]))
    return {}


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    master_names = load_master_names()

    # ---- Part A: HDFC Top 100 Direct ----------------------------------------
    print(f"Part A: fetching {HDFC_TOP100_CODE} (HDFC Top 100 Direct)")
    meta, hdfc = fetch_scheme(HDFC_TOP100_CODE)
    if hdfc is not None:
        out = RAW_DIR / f"live_nav_{HDFC_TOP100_CODE}_hdfc_top100_direct.csv"
        hdfc.to_csv(out, index=False)
        print(f"  Scheme: {meta.get('scheme_name')}")
        print(f"  {len(hdfc):,} NAV rows, {hdfc['date'].min().date()} to {hdfc['date'].max().date()}")
        print(f"  Latest NAV: {hdfc['nav'].iloc[-1]} on {hdfc['date'].iloc[-1].date()}")
        print(f"  Saved -> {out}")

    # ---- Part B: 5 key schemes ---------------------------------------------
    print("\nPart B: fetching 5 key schemes")
    frames, latest = [], []
    for code, label in KEY_SCHEMES.items():
        meta, df = fetch_scheme(code)
        if df is None:
            print(f"  [{code}] {label}: FAILED")
            continue
        frames.append(df)
        last = df.iloc[-1]
        latest.append({
            "amfi_code": code,
            "label": label,
            "api_scheme_name": last["scheme_name"],
            "master_scheme_name": master_names.get(code),
            "latest_nav": last["nav"],
            "nav_date": last["date"].date(),
        })
        print(f"  [{code}] {label}: {len(df):,} rows, latest NAV {last['nav']} ({last['date'].date()})")
        # Warn if the live API name differs from the name in fund_master
        if master_names.get(code) and label.split()[0].lower() not in str(last["scheme_name"]).lower():
            print(f"     WARNING: API name '{last['scheme_name']}' differs from fund_master "
                  f"'{master_names[code]}' - check the AMFI code")
        time.sleep(0.5)  # be polite to the free API

    if frames:
        history_file = RAW_DIR / "live_nav_key_schemes_history.csv"
        latest_file = RAW_DIR / "live_nav_key_schemes_latest.csv"
        pd.concat(frames, ignore_index=True).to_csv(history_file, index=False)
        pd.DataFrame(latest).to_csv(latest_file, index=False)
        print(f"\nSaved -> {history_file}\nSaved -> {latest_file}")
        print(pd.DataFrame(latest).to_string(index=False))
    else:
        print("\nNo NAV data fetched - check your internet connection.")


if __name__ == "__main__":
    main()

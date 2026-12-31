# Mutual Fund Analytics Capstone

## Folder structure
```
Capstone_project/
├── data/
│   ├── raw/                 10 provided CSVs + live NAV CSVs
│   └── processed/           10 cleaned CSVs
├── notebooks/
│   ├── EDA_Analysis.ipynb        Day 3: 17 charts + 10 key findings
│   └── Advanced_Analytics.ipynb  Day 4: VaR, rolling Sharpe, cohorts, SIP continuity, HHI
├── sql/
│   ├── schema.sql           star schema CREATE TABLE statements
│   └── queries.sql          10 analytical queries
├── dashboard/               Day 5: Power BI kit (data, theme, DAX, guide)
├── reports/
│   ├── charts/              exported PNG charts
│   └── var_cvar_report.csv  Day 4: VaR and CVaR for all 40 schemes
├── data_ingestion.py        Day 1: load and validate raw data
├── live_nav_fetch.py        Day 1: live NAV from mfapi.in
├── data_cleaning.py         Day 2: clean all 10 datasets
├── load_to_sqlite.py        Day 2: build bluestock_mf.db and verify row counts
├── run_queries.py           Day 2: run queries.sql and print results
├── build_data_dictionary.py Day 2: generate data_dictionary.md
├── recommender.py           Day 4: fund recommender by risk appetite
├── bluestock_mf.db
├── data_dictionary.md
└── requirements.txt
```

## Run
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python data_ingestion.py
python live_nav_fetch.py
python data_cleaning.py
python load_to_sqlite.py
python run_queries.py
python build_data_dictionary.py
jupyter notebook notebooks/EDA_Analysis.ipynb
jupyter notebook notebooks/Advanced_Analytics.ipynb
python recommender.py --risk Moderate
```

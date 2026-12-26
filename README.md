# Mutual Fund Analytics Capstone

## Folder structure
```
Capstone_project/
├── data/
│   ├── raw/                 10 provided CSVs + live NAV CSVs
│   └── processed/           10 cleaned CSVs
├── notebooks/
│   └── EDA_Analysis.ipynb   Day 3: 17 charts + 10 key findings
├── sql/
│   ├── schema.sql           star schema CREATE TABLE statements
│   └── queries.sql          10 analytical queries
├── dashboard/
├── reports/
│   └── charts/              17 exported PNG charts
├── data_ingestion.py        Day 1: load and validate raw data
├── live_nav_fetch.py        Day 1: live NAV from mfapi.in
├── data_cleaning.py         Day 2: clean all 10 datasets
├── load_to_sqlite.py        Day 2: build bluestock_mf.db and verify row counts
├── run_queries.py           Day 2: run queries.sql and print results
├── build_data_dictionary.py Day 2: generate data_dictionary.md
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
```

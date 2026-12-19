# Mutual Fund Analytics Capstone

## Day 1 - Project Setup + Data Ingestion (ETL)

### Folder structure
```
Capstone_project/
├── data/
│   ├── raw/            # 10 provided CSVs + live NAV CSVs from mfapi.in
│   └── processed/      # cleaned data (Day 2)
├── notebooks/
├── sql/
├── dashboard/
├── reports/            # day1_data_quality_summary.md
├── data_ingestion.py   # loads the 10 CSVs, anomalies, fund master, AMFI validation
├── live_nav_fetch.py   # live NAV from mfapi.in
└── requirements.txt
```

### Run
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data_ingestion.py
python live_nav_fetch.py        # needs internet
```

### Day 1 result
- 10 datasets loaded; all 40 `fund_master` AMFI codes exist in `nav_history`.
- Anomalies are listed in `reports/day1_data_quality_summary.md`.

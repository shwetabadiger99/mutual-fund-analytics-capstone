# Day 5 - Power BI Dashboard Build Guide

Power BI Desktop runs only on Windows. Follow the steps in order. Everything you need is in this `dashboard/` folder.

| File | Purpose |
|---|---|
| `export_powerbi_data.py` | Creates the CSV tables in `powerbi_data/` from `bluestock_mf.db` |
| `powerbi_data/*.csv` | 12 tables to import into Power BI |
| `measures.dax` | All DAX measures, ready to paste |
| `bluestock_theme.json` | Colour theme |
| `pdf_to_png.py` | Turns the exported PDF into the 4 page PNGs |

## Numbers that differ from the task text

| KPI | Task says | Your data shows |
|---|---|---|
| Total AUM | ₹81L Cr | ₹62.74L Cr (10 fund houses, Dec 2025) |
| SIP inflows | ₹31K Cr | ₹31,002 Cr (matches) |
| Folios | 26.12 Cr | 26.12 Cr (matches) |
| Schemes | 1,908 | 1,522 (sum of num_schemes, Dec 2025) |

The dashboard must show what the data says. Add a one-line note to your mentor: the dataset covers 10 fund houses, so AUM and scheme count are lower than the full industry figures in the task.

The task says 8 tables. The project has 10 cleaned datasets, and the kit loads 12 tables including two helper tables, so verify that all 12 load.

## 1. Prepare the data

Skip this step if `dashboard/powerbi_data/` already has 12 CSV files. Otherwise, in the VS Code terminal with `.venv` active:

```bash
python dashboard/export_powerbi_data.py
```

## 2. Install Power BI Desktop

Open the Microsoft Store, search for **Power BI Desktop**, and install it. Open it and choose **Blank report**.

## 3. Import the tables

Repeat for each of the 12 CSV files in `dashboard/powerbi_data/`:

1. **Home → Get data → Text/CSV**.
2. Select the file and click **Open**.
3. Click **Load**.

Tables to load: `dim_fund`, `dim_date`, `fact_nav`, `fact_nav_vs_benchmark`, `fact_performance`, `fact_transactions`, `fact_aum`, `fact_sip_inflows`, `fact_category_inflows`, `fact_folio_count`, `fact_benchmark`, `sip_vs_nifty_monthly`.

Verify: open the **Data** view (table icon on the left) and click each table. Expected row counts:

| Table | Rows |
|---|---|
| dim_fund | 40 |
| dim_date | 1,826 |
| fact_nav | 64,320 |
| fact_nav_vs_benchmark | 46,000 |
| fact_performance | 40 |
| fact_transactions | 32,778 |
| fact_aum | 90 |
| fact_sip_inflows | 48 |
| fact_category_inflows | 144 |
| fact_folio_count | 21 |
| fact_benchmark | 8,050 |
| sip_vs_nifty_monthly | 48 |

Check data types: every column named `date` must show a calendar icon (Date type). If one shows as text, select the column and change **Data type** to **Date** in Column tools.

Alternative: SQLite ODBC. You can connect `bluestock_mf.db` through the SQLite ODBC driver instead, but the driver needs a separate install, so the CSV route above is simpler.

## 4. Build the model

Open the **Model** view (third icon on the left). Create each relationship by dragging the column from one table onto the column of the other, or use **Manage relationships → New**.

**On amfi_code** (one-to-many, single direction, from dim_fund):

| From (one) | To (many) |
|---|---|
| dim_fund[amfi_code] | fact_nav[amfi_code] |
| dim_fund[amfi_code] | fact_nav_vs_benchmark[amfi_code] |
| dim_fund[amfi_code] | fact_performance[amfi_code] |
| dim_fund[amfi_code] | fact_transactions[amfi_code] |

**On date** (one-to-many, single direction, from dim_date):

| From (one) | To (many) |
|---|---|
| dim_date[date] | fact_nav[date] |
| dim_date[date] | fact_transactions[date] |
| dim_date[date] | fact_aum[date] |
| dim_date[date] | fact_sip_inflows[date] |
| dim_date[date] | fact_category_inflows[date] |
| dim_date[date] | fact_folio_count[date] |
| dim_date[date] | fact_benchmark[date] |

Leave `sip_vs_nifty_monthly` without relationships. It is a standalone table for the dual-axis chart.

Then:
1. Select `dim_date`, then **Table tools → Mark as date table**, and choose the `date` column.
2. In the Data view, select `dim_date[month_name]`, then **Column tools → Sort by column → month_num**. Do the same for `month_short`.
3. If a relationship shows a dotted line (inactive), delete the extra one so each pair has only one active relationship.

## 5. Apply the theme

**View → Themes → Browse for themes**, select `dashboard/bluestock_theme.json`, and click **Open**. If you have official Bluestock brand colours, edit the `dataColors` list in the JSON first.

## 6. Add the measures

1. **Home → Enter data**, leave it empty, name the table `_Measures`, and click **Load**.
2. Select `_Measures`, then **Table tools → New measure**.
3. Open `measures.dax`, copy one measure at a time into the formula bar, and press Enter. There are 26 measures.

Set the format of these measures in **Measure tools**:
- `NAV Return %`: percentage, 2 decimals
- `Avg SIP Amount`: currency or whole number
- `Latest AUM Label`, `Latest SIP Label`, `Latest Folios Label`: text, no change needed

## 7. Page layout

Use the default 16:9 canvas. Rename each page by double-clicking its tab at the bottom. On every page, add the Bluestock logo at the top left with **Insert → Image**, and add a title text box using **Insert → Text box**.

### Page 1: Industry Overview

| Visual | Type | Fields |
|---|---|---|
| Total AUM | Card | `Latest AUM Label` |
| SIP Inflows | Card | `Latest SIP Label` |
| Folios | Card | `Latest Folios Label` |
| Schemes | Card | `Scheme Count` |
| Industry AUM trend | Line chart | X: `dim_date[date]` (or `fact_aum[date]`), Y: `AUM (L Cr)` |
| AUM by AMC | Clustered bar chart | Y: `fact_aum[fund_house]`, X: `Latest AUM (L Cr)`, sorted descending |

Add a slicer on `dim_date[year]` if you want year filtering. The line chart uses `AUM (L Cr)` because the cards use the latest-date version.

### Page 2: Fund Performance

| Visual | Type | Fields |
|---|---|---|
| Risk vs return | Scatter chart | X: `Avg 3Y Return %`, Y: `Avg Std Dev %`, Size: `Fund AUM (Cr)`, Details: `dim_fund[scheme_name]`, Legend: `dim_fund[category]` |
| Fund scorecard | Table | `scheme_name`, `fund_house`, `plan`, `category`, `return_1yr_pct`, `return_3yr_pct`, `return_5yr_pct`, `sharpe_ratio`, `expense_ratio_pct`, `aum_crore`, `morningstar_rating` from fact_performance and dim_fund |
| NAV vs benchmark | Line chart | X: `fact_nav_vs_benchmark[date]`, Y: `Fund NAV Rebased` and `Benchmark Rebased` |
| Slicers | Slicer x3 | `dim_fund[fund_house]`, `dim_fund[category]`, `dim_fund[plan]` |

The fund scorecard is sortable by clicking a column header. Select one fund in the slicer or table so the NAV vs benchmark chart shows a single fund. Benchmarks for three funds use a proxy index, listed in `dim_fund[benchmark_is_proxy]`.

### Page 3: Investor Analytics

| Visual | Type | Fields |
|---|---|---|
| Amount by state | Clustered bar chart | Y: `fact_transactions[state]`, X: `Transaction Amount (Cr)` |
| Transaction split | Donut chart | Legend: `transaction_type`, Values: `Transaction Amount (Cr)` |
| Age group vs avg SIP | Clustered column chart | X: `age_group`, Y: `Avg SIP Amount` |
| Monthly volume | Line chart | X: `dim_date[year_month]`, Y: `Transaction Count` |
| Slicers | Slicer x3 | `state`, `age_group`, `city_tier` |

### Page 4: SIP & Market Trends

| Visual | Type | Fields |
|---|---|---|
| SIP vs Nifty 50 | Line and clustered column chart | X: `sip_vs_nifty_monthly[date]`, Column Y: `SIP Inflow (Cr)`, Line Y: `Nifty 50 (Month End)` |
| Category inflow heatmap | Matrix | Rows: `fact_category_inflows[category]`, Columns: `dim_date[month_short]`, Values: `Net Inflow (Cr)` |
| Top 5 categories FY25 | Clustered bar chart | Y: `fact_category_inflows[category]`, X: `Net Inflow (Cr)` |

Details:
- **Dual axis:** in the combo chart, the line series automatically uses the secondary axis. Set the X axis type to **Continuous** or use the date hierarchy at month level.
- **Heatmap:** select the matrix, go to **Format → Cell elements → Background colour → fx**, set Format style to **Gradient** on `Net Inflow (Cr)`.
- **Top 5:** open the Filters pane, drag `category` into the visual filters, choose **Top N**, show Top 5 by `Net Inflow (Cr)`. Add `dim_date[financial_year]` as a filter set to `FY2024-25`, which is the period the category data covers (April 2024 to March 2025).

## 8. Interactivity

**Tooltips:** hover tooltips are on by default for every chart. To check one, hover over a bar or point.

**Drill-through from the fund table to a NAV detail page:**
1. Add a fifth page and name it `NAV Detail`.
2. In the Filters pane, under **Drill through**, drag `dim_fund[scheme_name]` into the **Add drill-through fields here** box.
3. Add these visuals: a card with `dim_fund[scheme_name]`, a card with `Latest NAV`, a card with `NAV Return %`, a line chart with `fact_nav[date]` and `fact_nav[nav]`, and a line chart with `Fund NAV Rebased` and `Benchmark Rebased`.
4. Power BI adds a Back button automatically.
5. To test, go to Page 2, right-click a row in the fund scorecard, and choose **Drill through → NAV Detail**.

To keep slicers consistent across pages, select a slicer, go to **View → Sync slicers**, and tick the pages it should apply to.

## 9. Export

1. **File → Save as**, name it `bluestock_mf_dashboard.pbix`, and save it in the `dashboard/` folder.
2. **File → Export → Export to PDF**, name it `Dashboard.pdf`, and save it in the `dashboard/` folder. The hidden drill-through page is not exported.
3. In the terminal, run:
   ```bash
   pip install pymupdf
   python dashboard/pdf_to_png.py
   ```
   This creates 4 PNG files in `dashboard/screenshots/`, one per page.

If you prefer, take the 4 screenshots yourself with the Windows Snipping Tool (`Win + Shift + S`) while each page is open in full screen.

## 10. Deliverables checklist

- [ ] `dashboard/bluestock_mf_dashboard.pbix`
- [ ] `dashboard/Dashboard.pdf`
- [ ] `dashboard/screenshots/` with 4 PNG files
- [ ] All 12 tables load with the row counts above
- [ ] Relationships on `amfi_code` and `date`
- [ ] KPI cards, charts, slicers and tooltips on all 4 pages
- [ ] Drill-through from the fund table to the NAV Detail page works
- [ ] Bluestock theme and logo applied
- [ ] Pushed to GitHub

## Troubleshooting

| Problem | Fix |
|---|---|
| A date column shows as text | Column tools → Data type → Date |
| Month names sort alphabetically | Sort by column: `month_name` by `month_num` |
| Card shows the wrong AUM | Use `Latest AUM Label`, not `AUM (L Cr)`, and clear any date slicer |
| NAV vs benchmark line is flat or odd | Select a single fund with the slicer |
| A visual shows "relationship" errors | Check the Model view for duplicate or inactive relationships |

<p align="center">
  <img src="assets/banner.png" alt="Global Disaster Intelligence & Analytics Platform Banner" width="100%" />
</p>

<h1 align="center">Global Disaster Intelligence &amp; Analytics Platform</h1>

<p align="center">
  <strong>Enterprise Power BI + SQL + Python + Live Official Hazard Feeds (USGS · NASA EONET v3 · GDACS)</strong><br/>
  Upgrading a 4-page Power BI report into an auditable, recruiter-ready global disaster analytics platform.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/BI_Stack-Power_BI-F2C811?logo=powerbi&logoColor=black" alt="Power BI" />
  <img src="https://img.shields.io/badge/Database-SQLite_Star_Schema-003B57?logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/Analytics-Python_3.12-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Live_Feeds-USGS_%7C_NASA_EONET_%7C_GDACS-10B981" alt="Live Feeds" />
  <img src="https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white" alt="pytest" />
</p>

---

## 1. Project Overview & Business Problem

Disaster response agencies, insurers, and risk analysts need a single source of truth to answer three operational questions:
1. **Impact & Exposure:** Where are disaster losses and casualties concentrated, and how large is the **aid funding gap**?
2. **Response Performance:** How quickly are teams responding (`<=6h`, `6–12h`, `12–24h`, `>24h`), and how does response speed relate to recovery duration?
3. **Situational Awareness & Trust:** What official hazards are active **right now**, and how trustworthy are the underlying coordinates and historical records?

> [!WARNING]
> **Critical Data Integrity Disclosure (Senior Analyst Audit):**  
> Before building visuals or ML models, our automated audit flagged two vital facts about the historical CSV (`global_disaster_response_2018_2024.csv`):
> - **98.09% (49,047 / 50,000)** of raw `latitude`/`longitude` values fall **outside** their labeled country's bounding box. All historical maps therefore use explicitly labeled **ISO country reference centroids**, never unaligned points.
> - Chi-square tests (`p = 0.28–0.89`) show near-uniform distributions across countries, disaster types, years, and day-adjusted months — indicating a **simulated/synthetic historical dataset**.  
> - Real-time hazard tracking is therefore **strictly separated** in its own live feed layer powered by **USGS Earthquakes, NASA EONET v3, and GDACS RSS**.

---

## 2. Architecture

```mermaid
flowchart LR
    A["Raw Historical CSV<br/>(50K rows, immutable)"] --> B["Python ETL<br/>src/data_pipeline.py"]
    L1["USGS Earthquake API"] --> L["Live Ingestion Pipeline<br/>src/live_ingest.py"]
    L2["NASA EONET v3 API"] --> L
    L3["GDACS RSS Feed"] --> L
    GHA["GitHub Actions<br/>Every 6 Hours"] -.triggers.-> L

    B --> C["Power BI Star Schema CSVs<br/>fact + 3 dims + DQ"]
    L --> D["Live Snapshot & Audit Log<br/>fact_live_events.csv"]
    C --> E["SQLite Analytics DB<br/>8 KPI Views · 18 SQL Queries"]
    D --> E

    E --> F["Statistical EDA, Honest ML<br/>& 8 Portfolio Charts"]
    E --> G["Automated Reports<br/>MD + 11-Tab Excel"]
    C --> H["Power BI Desktop / Service<br/>Themes · 50+ DAX · M Scripts"]
    D --> H
```

---

## 3. Headline KPI Snapshot (Verified from Actual Data)

| Metric | Historical (2018–2024) | Definition / Logic |
| --- | --- | --- |
| **Total Recorded Disasters** | **50,000** | `COUNT(event_id)` across 2,557 calendar days |
| **Countries / Disaster Types** | **20 / 10** | Across 6 continents & 4 EM-DAT hazard groups |
| **Total Casualties** | **5,029,557** | `SUM(casualties)` (avg **100.59** / event) |
| **Total Economic Loss** | **\$253.43 B** | `SUM(economic_loss_usd)` (avg **\$5.07 M** / event) |
| **Total Aid Disbursed** | **\$12.50 B** | `SUM(aid_amount_usd)` (**4.93%** aid-to-loss coverage) |
| **Avg. Response Time** | **12.18 hrs** | `AVG(response_time_hours)` |
| **Avg. Response Efficiency** | **87.57 / 100** | `AVG(response_efficiency_score)` |
| **Avg. Recovery Days** | **49.68 days** | `AVG(recovery_days)` |
| **3σ Extreme Outliers** | **870 events** | `\|Z\| >= 3` on Economic Loss or Casualties (SQL view) |
| **Raw Coord Mismatch** | **98.09%** | Raw lat/lon outside labeled country bounding box |

*(Live official feed counts refresh automatically via GitHub Actions — check `data/live/live_status.json` for the latest timestamp.)*

---

## 4. Tech Stack

- **BI & Visualization:** Power BI Desktop & Service (Star Schema, PBIR archive preserved, custom Dark/Light JSON themes, 50+ DAX measures, Power Query M web connectors), Matplotlib, Seaborn, Plotly
- **SQL & Data Modeling:** SQLite 3 (normalized Star Schema, foreign keys, indexes, 8 KPI views, 18 documented analytical queries with CTEs & window functions)
- **Data Engineering & Science:** Python 3.12, Pandas, NumPy, SciPy, Scikit-learn, Statsmodels, OpenPyXL, Requests, Pytest
- **Automation & Live APIs:** GitHub Actions (`cron: "0 */6 * * *"`), USGS Earthquake GeoJSON API, NASA EONET v3 API, GDACS RSS (all public, **no API keys required**)

---

## 5. Portfolio Chart Gallery

| Annual Executive Trends | Impact by Disaster Type |
| --- | --- |
| ![Executive KPI Overview](reports/figures/01_executive_kpi_overview.png) | ![Disaster Type Impact](reports/figures/02_disaster_type_impact.png) |

| Country Loss vs. Efficiency Quadrant | Monthly Seasonality Heatmap |
| --- | --- |
| ![Country Comparison](reports/figures/03_country_comparison.png) | ![Monthly Seasonality](reports/figures/04_monthly_seasonality_heatmap.png) |

| Correlations & Key Drivers | Data Quality: Coordinate Alignment Audit |
| --- | --- |
| ![Correlation Analysis](reports/figures/05_correlation_and_drivers.png) | ![Coordinate Audit](reports/figures/06_data_quality_coord_audit.png) |

| Honest ML Evaluation vs. Baselines | Live Official Hazard Feeds Map |
| --- | --- |
| ![ML Evaluation](reports/figures/07_ml_honest_evaluation.png) | ![Live Map](reports/figures/08_live_global_events_map.png) |

Interactive dual-layer map (toggleable **Live WGS84 feeds** + **Historical country centroids**): [`reports/interactive_global_map.html`](reports/interactive_global_map.html)

---

## 6. Key Analytical & ML Findings

- **Data Uniformity & Calendar Artifact:** Chi-square tests confirm uniform distribution across years (`p=0.35`), countries (`p=0.28`), types (`p=0.53`), and day-adjusted months (`p=0.89`). February's apparent dip (~3,854 vs ~4,200 events) is purely due to 28/29 calendar days.
- **Correlation Drivers:** `severity_index` strongly tracks `recovery_days` (`r = 0.969`), `aid_amount_usd` (`r = 0.672`), and `response_time_hours` (`r = -0.676`). Faster response strongly associates with higher efficiency (`r = -0.887`).
- **Honest Machine Learning Verdicts:**
  - *Forecasting (2024 holdout):* Holt-Winters ETS (`RMSE 21.99`, `MAPE 3.17%`) slightly beat Naive Mean (`RMSE 25.98`) mainly by modeling February's shorter month — **not an actionable disaster surge predictor**.
  - *Recovery Days Regression:* Ridge (`R² = 0.9385`, `MAE = 3.98d`) vs. Mean baseline (`R² = 0.00`), caveated as reflecting synthetic linear coupling (`r = 0.969`).
  - *Disaster-Type Classification:* **Rejected for production** — Logistic Regression (`10.47%`) and Random Forest (`9.55%`) fail to beat the `10.26%` majority baseline.
  - *Anomaly Detection (Isolation Forest):* Flags **1,000 events (2%)** for analyst review (lower mean severity `4.29` paired with higher loss `\$5.55M` and casualties `105.7`).

---

## 7. SQL & DAX Highlights

**SQL Window Function Example (`sql/02_kpi_views.sql` — Year-over-Year Growth):**
```sql
SELECT
    year,
    total_disasters,
    LAG(total_disasters) OVER (ORDER BY year) AS prev_year_disasters,
    ROUND(100.0 * (total_disasters - LAG(total_disasters) OVER (ORDER BY year)) /
          NULLIF(LAG(total_disasters) OVER (ORDER BY year), 0), 2) AS yoy_disasters_pct,
    ROUND(100.0 * total_aid_usd / NULLIF(total_economic_loss_usd, 0), 2) AS aid_coverage_pct
FROM yearly
ORDER BY year;
```

**DAX Data Governance Indicator (`powerbi/dax/measures_library.dax`):**
```dax
Data Governance Badge =
IF (
    [Coord Mismatch %] > 0.5,
    "WARNING: Raw lat/lon unaligned (" & FORMAT ( [Coord Mismatch %], "0.0%" ) & ") — Country centroids used on map",
    "PASS: Coordinates aligned"
)
```

---

## 8. Repository Structure

```text
global-disaster-dashboard/
├── .github/workflows/refresh_live_data.yml   # Automated 6-hour live API refresh
├── assets/                                   # Preserved banner & portfolio logo
├── data/
│   ├── raw/                                  # Immutable original CSV (50,000 rows)
│   ├── processed/powerbi/                    # Star Schema CSVs (fact + dims + DQ)
│   ├── live/                                 # Deduplicated live events + refresh log
│   └── database/global_disaster.db           # SQLite DB (7 tables, 8 KPI views)
├── docs/
│   ├── data_dictionary.md                    # Complete schema & column definitions
│   ├── methodology.md                        # Cleaning, audit, SQL & ML policy
│   ├── deployment_guide.md                   # Gateway-free Power BI + GitHub setup
│   └── portfolio_kit.md                      # Resume bullets, LinkedIn, 15 Q&As
├── powerbi/
│   ├── archive/                              # Preserved original .pbix (4 pages)
│   ├── themes/                               # Dark & Light Power BI JSON themes
│   ├── dax/measures_library.dax              # 50+ organized DAX measures
│   ├── power_query/                          # Portable M scripts (CSV + Direct USGS)
│   └── POWERBI_BUILD_GUIDE.md                # 8-page executive Power BI blueprint
├── reports/
│   ├── figures/                              # 8 publication-grade dark PNG charts
│   ├── interactive_global_map.html           # Dual-layer Plotly Geo map
│   ├── monthly_summary_2024_12.md            # Automated monthly report
│   ├── yearly_summary_2024.md                # Automated yearly report
│   └── global_disaster_executive_report.xlsx # Formatted 11-tab Excel workbook
├── sql/
│   ├── 01_schema.sql                         # Star Schema DDL + indexes
│   ├── 02_kpi_views.sql                      # 8 production KPI & DQ views
│   └── 03_analytical_queries.sql             # 18 documented analytical queries
├── src/                                      # Modular Python pipeline modules
└── tests/test_pipeline.py                    # Pytest accuracy & integrity suite
```

---

## 9. How to Run Locally

```bash
git clone https://github.com/varshithavalmiki09/global-disaster-dashboard.git
cd global-disaster-dashboard
pip install -r requirements.txt

# 1. Run historical ETL (Star Schema + data quality audit)
python -m src.data_pipeline

# 2. Fetch live official feeds (USGS, NASA EONET v3, GDACS)
python -m src.live_ingest

# 3. Build & verify SQLite database, 8 KPI views, and 18 SQL queries
python -m src.sql_loader

# 4. Run statistical tests, honest ML benchmarks, 8 charts & interactive map
python -m src.analytics_and_ml

# 5. Generate automated Markdown + 11-tab Excel executive reports
python -m src.generate_reports

# 6. Run automated tests
pytest -v
```

### Live Deployment Links
- **Power BI Service Report:** *(Placeholder — publish using [`docs/deployment_guide.md`](docs/deployment_guide.md) and paste link here)*
- **Interactive Map Preview:** Open [`reports/interactive_global_map.html`](reports/interactive_global_map.html)

---

## 10. Future Improvements

- Swap synthetic historical data for verified empirical records (**EM-DAT / CRED** or **NOAA Storm Events**) while keeping the same Star Schema & Power BI layer.
- Normalize disaster losses and casualties by **population and GDP** (World Bank API).
- Upgrade SQLite to **PostgreSQL / Microsoft Fabric Lakehouse** for enterprise DirectQuery workloads.
- Add automated **Teams/Slack alerts** for Red-level GDACS events.

---

## 11. Portfolio & Interview Resources

See [`docs/portfolio_kit.md`](docs/portfolio_kit.md) for **5 resume bullet points**, a **LinkedIn summary**, **15 MNC interview Q&As**, and a **5-minute walkthrough script**.

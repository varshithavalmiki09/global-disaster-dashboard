# Power BI Enterprise Upgrade Blueprint

This guide upgrades your preserved **4-page Power BI report** (`powerbi/archive/global disaster dashboard (2018-2024).pbix`) into an **8-page Enterprise Global Disaster Intelligence & Analytics Platform** with a Star Schema, automated live official feeds (USGS, NASA EONET v3, GDACS), enterprise Dark/Light themes, and a recruiter-ready governance layer.

---

## 1. Existing Report Audit (Preserved in `powerbi/archive/`)

Your original `.pbix` (37.1 MB, PBIR format, 1280×720 canvas) contains **4 pages**:
| Original Page | Existing Visuals | Upgrade Path |
| --- | --- | --- |
| `home` | 4 Card KPIs, 4 Textboxes, 3 Shapes, 3 Images | → **Page 1: Executive Overview** (navigation hub + KPI cards + YoY deltas + data-freshness banner) |
| `Global snapshot` | 2 KPIs, Clustered Column, Donut, Slicer | → **Page 3: Country Comparison** + **Page 5: Economic & Human Impact** |
| `trend & efficiency` | 2× 100% Stacked Column, Gauge, Line Chart, KPI | → **Page 4: Trends & Seasonality** (YoY/MoM + rolling averages + SLA efficiency buckets) |
| `Global Pulse` | Scatter, Stacked Area, Clustered Bar, Slicer | → **Page 6: Geographic Intelligence Map** (separated live vs centroid layers) |

*New Enterprise Pages Added:*
- **Page 2: Live Global Hazard Feed** (USGS + NASA EONET v3 + GDACS — real-time!)
- **Page 7: Data Quality & Governance** (coordinate mismatch audit, schema checks, refresh log)
- **Page 8: Analytical Insights & ML Validation** (honest baseline comparisons, outlier table, downloadable summary)

---

## 2. Import the Theme & Data Model

### Step A — Apply Theme JSON
1. Open Power BI Desktop → **View** → **Themes** → **Browse for themes**.
2. Select:
   - `powerbi/themes/disaster_intel_dark.json` *(recommended executive dark mode)*, or
   - `powerbi/themes/disaster_intel_light.json` *(clean light mode for printing/PDF export)*.

### Step B — Load Star Schema via Power Query (Zero Local Paths)
1. **Home** → **Transform Data** → **Manage Parameters** → **New Parameter**:
   - Name: `BaseDataUrl` | Type: Text
   - Value: `https://raw.githubusercontent.com/varshithavalmiki09/global-disaster-dashboard/main/data/processed/powerbi/`
2. Open **Advanced Editor** and paste each query from `powerbi/power_query/01_historical_star_schema.pq` (`fact_disasters`, `dim_date`, `dim_country`, `dim_disaster_type`, `data_quality_summary`).
3. Paste `powerbi/power_query/02_live_usgs_eonet.pq` (`fact_live_events`, plus optional `refresh_log.csv`).
4. Click **Close & Apply**.

### Step C — Configure Star Schema Relationships (Model View)
| From Table (Many) | Column | To Table (One) | Column | Cardinality | Cross Filter |
| --- | --- | --- | --- | --- | --- |
| `fact_disasters` | `date_key` | `dim_date` | `date_key` | Many-to-One (`*:1`) | Single |
| `fact_disasters` | `country_id` | `dim_country` | `country_id` | Many-to-One (`*:1`) | Single |
| `fact_disasters` | `disaster_type_id` | `dim_disaster_type` | `disaster_type_id` | Many-to-One (`*:1`) | Single |

> **Best Practice:** Mark `dim_date` as a **Date Table** (`dim_date[date]`), and set **Data Category** for `dim_country[country]` = Country/Region, `dim_country[centroid_lat]` = Latitude, `dim_country[centroid_lon]` = Longitude, and `fact_live_events[latitude]` / `longitude` = Latitude / Longitude.
> Keep `fact_live_events`, `refresh_log`, and `data_quality_summary` **unconnected** from `fact_disasters` so live API data and static 2018–2024 history are never conflated!

### Step D — Create `_Measures` Table
1. **Home** → **Enter Data** → create blank table `_Measures`.
2. Copy measures from `powerbi/dax/measures_library.dax` into display folders:
   - `01 Core KPIs`, `02 Severity & Response`, `03 Time Intelligence`, `04 Rankings`, `05 Governance`, `06 Live Feed`, `07 Dynamic UI`.

---

## 3. Recommended 8-Page Executive Layout (1280 × 720)

| Page | Title | Key Visuals | Slicers / Interactivity |
| --- | --- | --- | --- |
| 1 | **Executive Overview** | 5 KPI Cards (Events, Casualties, Economic Loss, Aid Coverage %, Avg Efficiency), Annual Combo Chart, Hazard Group Donut, Top 5 Countries Bar, **Data Freshness Badge** | Year, Continent, Disaster Type + Page Nav Buttons |
| 2 | **Live Global Hazard Feed** | Map (exact USGS/NASA/GDACS lat/lon, colored by `source`), Alert Level KPI Cards, Source Breakdown Bar, Sortable Live Event Table with clickable `source_url` | Source (`USGS`/`NASA_EONET`/`GDACS`), Alert Level, Event Date |
| 3 | **Country Comparison** | Ranked Matrix (Loss, Casualties, Aid %, Efficiency, Recovery Days), Efficiency vs Recovery Scatter Quadrant, Drill-through to Country Profile | Continent, Country, Severity Tier |
| 4 | **Trends & Seasonality** | Monthly Line + 3M Rolling Average, Year × Month Matrix Heatmap, YoY % Bar Chart, Season Column Chart | Year, Climate vs Geophysical |
| 5 | **Economic & Human Impact** | Aid vs Economic Loss Clustered Bar, Funding Gap Waterfall/Bar, Severity Tier Table, Operational SLA Bucket Chart (`<=6h`, `6–12h`, `12–24h`, `>24h`) | Country, Disaster Type, Year |
| 6 | **Geographic Intelligence** | Azure Map / Bubble Map using **`dim_country[centroid_lat/lon]`** *(explicitly titled "Country Reference Centroids — Raw Event Coords Excluded")* + Continent Summary Cards | Disaster Type, Severity Tier |
| 7 | **Data Quality & Governance** | `data_quality_summary` Status Table (conditional icons: PASS / INFO / WARNING), Coordinate Mismatch % Bar by Country, `refresh_log` Table | Status (`PASS`/`INFO`/`WARNING`) |
| 8 | **SQL, Outliers & ML Notes** | Top Outliers Table (`vw_outliers_zscore` export or Excel source), Static PNG visuals from `reports/figures/07_ml_honest_evaluation.png`, Honest Methodology Callout Card | Bookmark toggle: Dark / Light tips |

---

## 4. Enterprise UX Polish Checklist

- **Sync Slicers:** Sync `Year`, `Continent`, and `Disaster Type` across Pages 1, 3, 4, 5, and 6 only (leave Page 2 Live Feed independent).
- **Custom Tooltip Page:** Build a hidden 320×200 tooltip page showing Country, Total Events, Economic Loss ($B), Aid Coverage %, Avg Efficiency, and Avg Recovery Days.
- **Drill-Through:** Create a hidden **Country Detail** drill-through page triggered from any chart on Pages 1, 3, or 6.
- **Dark/Light Theme Toggle Note:** Power BI Desktop applies one active theme JSON per `.pbix`. To offer an interactive toggle in Power BI Service, either publish both dark & light themes as separate App items or use Bookmarks swapping background rectangles and visual colors.
- **Scheduled Refresh in Power BI Service:** Because `BaseDataUrl` and `LiveUrl` point to public HTTPS URLs (`raw.githubusercontent.com`), **no on-premises data gateway is required**. Enable **Scheduled Refresh** (up to 8×/day on Pro, synced behind the 6-hour GitHub Actions cron!).

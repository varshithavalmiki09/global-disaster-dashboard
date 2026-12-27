# Methodology & Governance Documentation

## 1. Data Integrity & Authenticity Audit

A rigorous exploratory audit was performed **before** modeling or visualization:

1. **Completeness:** 50,000 rows, 0 nulls, 0 exact duplicates, 100% continuous daily coverage (2,557/2,557 days, 2018–2024).
2. **Multi-event Days:** 2,299 records share `(date, country, disaster_type)`. These represent distinct event rows (different severity/loss/aid/coordinates) and are preserved with unique surrogate `event_id` keys rather than erroneously deduplicated.
3. **Coordinate Alignment Check (Critical Finding):** Each record's raw `latitude`/`longitude` was tested against its labeled country's bounding box. **49,047 / 50,000 rows (98.09%) fall outside their country bounds** (e.g., "Brazil" spans `-59.9°` to `+60.0°` latitude and `-170.0°` to `+170.0°` longitude uniformly across oceans and continents).
   - *Mitigation:* Raw coordinates are retained only for auditability (`raw_latitude`, `raw_longitude`). Historical country maps use explicitly labeled **ISO country reference centroids** (`dim_country.centroid_lat/lon`), never fabricated event points. Live maps use verified WGS84 coordinates from USGS, NASA EONET v3, and GDACS.
4. **Statistical Uniformity Check (Chi-Square Goodness-of-Fit):**
   - Country distribution: `χ² = 22.04, p = 0.2822` (consistent with uniform simulation)
   - Disaster type distribution: `χ² = 8.03, p = 0.5314` (consistent with uniform simulation)
   - Year distribution: `χ² = 6.74, p = 0.3451` (consistent with uniform simulation)
   - Day-adjusted month distribution: `χ² = 5.72, p = 0.8916` (February's apparent dip is purely 28/29 calendar days vs. 30/31)

## 2. Analytical & KPI Design

All business KPIs are implemented in **both SQL (`sql/02_kpi_views.sql`) and DAX (`powerbi/dax/measures_library.dax`)** and cross-checked via `pytest` against the raw CSV:
- **Aid Coverage %** = `SUM(aid_amount_usd) / SUM(economic_loss_usd)` (4.93% overall)
- **Aid Funding Gap** = `SUM(economic_loss_usd) - SUM(aid_amount_usd)`
- **YoY / MoM Change %** via SQL `LAG()` window functions and DAX `SAMEPERIODLASTYEAR` / `DATEADD`
- **Operational SLA Buckets:** `<=6h` (Rapid), `6–12h` (Standard), `12–24h` (Delayed), `>24h` (Critical Delay)
- **Z-Score Outlier Flagging:** Portable SQLite variance math `(x - mean)^2 >= 9 * variance` (equivalent to `|Z| >= 3`), identifying **870 extreme events** on economic loss or casualties.

## 3. Machine Learning Evaluation Policy

We evaluate each candidate ML task **honestly against simple baselines with zero data leakage**:
- **Monthly Event Forecasting (Chronological split 2018–2023 → 2024):** Holt-Winters ETS (`RMSE 21.99`, `MAPE 3.17%`) slightly outperforms Naive Mean (`RMSE 25.98`), mainly by capturing February's fewer calendar days — not an actionable surge predictor.
- **Recovery Days Regression (80/20 holdout, target-derived tiers excluded):** Ridge (`R² = 0.9385`, `MAE = 3.98d`) vs. Mean baseline (`R² = 0.00`, `MAE = 16.32d`). High `R²` reflects the near-linear synthetic coupling (`r = 0.969`) with `severity_index`.
- **Disaster-Type Classification:** Logistic Regression (`10.47%`) and Random Forest (`9.55%`) fail to beat the majority baseline (`10.26%`) — **explicitly rejected for production.**
- **Anomaly Detection (Isolation Forest, 2% contamination):** Flags 1,000 events exhibiting unusual severity-vs-impact or delayed-response profiles for analyst review.
- **Country Clustering (K-Means):** Best silhouette `0.358` at `k = 2`, confirming country averages are tightly clustered under uniform simulation.

## 4. Real-Time Data Governance

- Official feeds (USGS, NASA EONET v3, GDACS) are ingested via `src/live_ingest.py` every 6 hours by `.github/workflows/refresh_live_data.yml`.
- Deduplication uses composite primary key `(source, source_event_id)` in both CSV and SQLite.
- Every run is logged to `refresh_log` with status (`SUCCESS`/`FAILED`), counts fetched/inserted/updated, and error message if unreachable.
- If an API fails during refresh, existing stored events remain intact and the stale timestamp is visibly reported — **static data is never misrepresented as live.**

# Data Dictionary

## 1. Raw Historical Source (`data/raw/global_disaster_response_2018_2024.csv`)

- **Rows:** 50,000 | **Columns:** 12 | **Date Range:** `2018-01-01` to `2024-12-31` (2,557 continuous calendar days)
- **Preservation Policy:** Original raw CSV is kept immutable; all transformations happen in `src/data_pipeline.py`.

| Column | Type | Range / Values | Nulls | Description |
| --- | --- | --- | --- | --- |
| `date` | Date (`YYYY-MM-DD`) | 2018-01-01 – 2024-12-31 | 0 | Event date |
| `country` | Text | 20 countries | 0 | Labeled country name |
| `disaster_type` | Text | 10 categories | 0 | Hazard category |
| `severity_index` | Float | 1.00 – 10.00 | 0 | Composite severity score |
| `casualties` | Integer | 0 – 524 | 0 | Reported casualties (136 zero-casualty events) |
| `economic_loss_usd` | Float | \$527 – \$24.46M | 0 | Direct economic loss in USD |
| `response_time_hours` | Float | 1.00 – 63.10 | 0 | Hours from event onset to response |
| `aid_amount_usd` | Float | \$17 – \$1.13M | 0 | Financial aid disbursed in USD |
| `response_efficiency_score` | Float | 29.75 – 100.00 | 0 | Response effectiveness score (0–100) |
| `recovery_days` | Integer | 2 – 112 | 0 | Days to recovery |
| `latitude` | Float | -59.99 – 60.00 | 0 | Raw latitude (*WARNING: 98.09% outside labeled country bounds*) |
| `longitude` | Float | -170.00 – 170.00 | 0 | Raw longitude (*WARNING: unaligned with country*) |

---

## 2. Power BI Star Schema (`data/processed/powerbi/` & SQLite)

### `fact_disasters` (50,000 rows)
- Primary key: `event_id` (surrogate sequential ID)
- Foreign keys: `date_key` → `dim_date`, `country_id` → `dim_country`, `disaster_type_id` → `dim_disaster_type`
- Derived analytical columns:
  - `severity_tier`: `Low` (≤3.0), `Moderate` (3.01–5.5), `High` (5.51–7.5), `Critical` (>7.5)
  - `efficiency_tier`: `Needs Improvement` (≤75), `Fair` (75–85), `Good` (85–92), `Excellent` (>92)
  - `recovery_tier`: `Fast (<=30d)`, `Moderate (31-55d)`, `Slow (56-75d)`, `Prolonged (>75d)`
  - `aid_to_loss_ratio`: `aid_amount_usd / economic_loss_usd`
  - `loss_per_casualty_usd`: `economic_loss_usd / casualties` (`NULL` when `casualties = 0`)
  - `lat_lon_valid_range`: `1` if in `[-90,90] × [-180,180]`
  - `coord_matches_country_bbox`: `1` if raw lat/lon falls inside labeled country bounding box, else `0`
  - `data_source`: `"historical_csv_2018_2024"`
  - `is_synthetic_warning`: `1`

### `dim_date` (2,557 rows)
`date_key` (`YYYYMMDD`), `date`, `year`, `quarter`, `year_quarter`, `month`, `month_name`, `month_short`, `year_month`, `week_of_year`, `day_of_month`, `day_of_week`, `day_name`, `is_weekend`, `season_nh` (Northern Hemisphere meteorological season).

### `dim_country` (20 rows)
`country_id`, `country`, `iso3`, `continent`, `region`, `centroid_lat`, `centroid_lon`, `bbox_lat_min`, `bbox_lat_max`, `bbox_lon_min`, `bbox_lon_max`.

### `dim_disaster_type` (10 rows)
`disaster_type_id`, `disaster_type`, `category_group` (`Geophysical`, `Hydrological`, `Meteorological`, `Climatological`), `is_climate_related` (`0` = Geophysical, `1` = Hydrological/Meteorological/Climatological).

---

## 3. Live Official Events (`data/live/fact_live_events.csv`)

Public feeds requiring **no API keys**, deduplicated on `(source, source_event_id)`:
- **USGS Earthquake Hazards API** (`https://earthquake.usgs.gov/fdsnws/event/1/query`) — M4.5+ global earthquakes (GeoJSON)
- **NASA EONET v3** (`https://eonet.gsfc.nasa.gov/api/v3/events`) — open global natural hazard events
- **GDACS RSS** (`https://www.gdacs.org/xml/rss.xml`) — Global Disaster Alert and Coordination System alerts

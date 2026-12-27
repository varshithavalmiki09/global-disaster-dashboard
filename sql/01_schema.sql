-- ============================================================================
-- Global Disaster Intelligence & Analytics Platform
-- 01_schema.sql : Relational Star Schema + Live Feed Governance Tables (SQLite)
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_disasters;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_country;
DROP TABLE IF EXISTS dim_disaster_type;
DROP TABLE IF EXISTS data_quality_summary;
DROP TABLE IF EXISTS live_events;
DROP TABLE IF EXISTS refresh_log;

-- Dimension: Calendar Date (2018-01-01 to 2024-12-31)
CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,
    date          TEXT NOT NULL UNIQUE,
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year_quarter  TEXT NOT NULL,
    month         INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name    TEXT NOT NULL,
    month_short   TEXT NOT NULL,
    year_month    TEXT NOT NULL,
    week_of_year  INTEGER NOT NULL,
    day_of_month  INTEGER NOT NULL,
    day_of_week   INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name      TEXT NOT NULL,
    is_weekend    INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    season_nh     TEXT NOT NULL
);

-- Dimension: Country (with ISO-3, continent, region, and reference centroids)
CREATE TABLE dim_country (
    country_id    INTEGER PRIMARY KEY,
    country       TEXT NOT NULL UNIQUE,
    iso3          TEXT NOT NULL UNIQUE,
    continent     TEXT NOT NULL,
    region        TEXT NOT NULL,
    centroid_lat  REAL NOT NULL,
    centroid_lon  REAL NOT NULL,
    bbox_lat_min  REAL NOT NULL,
    bbox_lat_max  REAL NOT NULL,
    bbox_lon_min  REAL NOT NULL,
    bbox_lon_max  REAL NOT NULL
);

-- Dimension: Disaster Type (aligned with EM-DAT hazard group taxonomy)
CREATE TABLE dim_disaster_type (
    disaster_type_id   INTEGER PRIMARY KEY,
    disaster_type      TEXT NOT NULL UNIQUE,
    category_group     TEXT NOT NULL,
    is_climate_related INTEGER NOT NULL CHECK (is_climate_related IN (0, 1))
);

-- Fact: Historical Disaster Events (2018-2024)
CREATE TABLE fact_disasters (
    event_id                   INTEGER PRIMARY KEY,
    date_key                   INTEGER NOT NULL,
    event_date                 TEXT NOT NULL,
    country_id                 INTEGER NOT NULL,
    disaster_type_id           INTEGER NOT NULL,
    severity_index             REAL NOT NULL CHECK (severity_index >= 0),
    severity_tier              TEXT NOT NULL,
    casualties                 INTEGER NOT NULL CHECK (casualties >= 0),
    economic_loss_usd          REAL NOT NULL CHECK (economic_loss_usd >= 0),
    response_time_hours        REAL NOT NULL CHECK (response_time_hours >= 0),
    aid_amount_usd             REAL NOT NULL CHECK (aid_amount_usd >= 0),
    aid_to_loss_ratio          REAL,
    loss_per_casualty_usd      REAL,
    response_efficiency_score  REAL NOT NULL CHECK (response_efficiency_score BETWEEN 0 AND 100),
    efficiency_tier            TEXT NOT NULL,
    recovery_days              INTEGER NOT NULL CHECK (recovery_days >= 0),
    recovery_tier              TEXT NOT NULL,
    raw_latitude               REAL,
    raw_longitude              REAL,
    lat_lon_valid_range        INTEGER NOT NULL CHECK (lat_lon_valid_range IN (0, 1)),
    coord_matches_country_bbox INTEGER NOT NULL CHECK (coord_matches_country_bbox IN (0, 1)),
    data_source                TEXT NOT NULL,
    is_synthetic_warning       INTEGER NOT NULL CHECK (is_synthetic_warning IN (0, 1)),
    FOREIGN KEY (date_key)         REFERENCES dim_date(date_key),
    FOREIGN KEY (country_id)       REFERENCES dim_country(country_id),
    FOREIGN KEY (disaster_type_id) REFERENCES dim_disaster_type(disaster_type_id)
);

-- Governance: Automated Data Quality Checks
CREATE TABLE data_quality_summary (
    check_name    TEXT PRIMARY KEY,
    metric_value  TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('PASS', 'INFO', 'WARNING', 'FAIL')),
    details       TEXT NOT NULL
);

-- Live Feed: Official Real-Time Events (USGS, NASA EONET v3, GDACS)
CREATE TABLE live_events (
    source                TEXT NOT NULL,
    source_event_id       TEXT NOT NULL,
    event_title           TEXT NOT NULL,
    disaster_type         TEXT NOT NULL,
    event_datetime_utc    TEXT,
    event_date            TEXT,
    latitude              REAL,
    longitude             REAL,
    magnitude_or_severity REAL,
    alert_level           TEXT,
    location_description  TEXT,
    source_url            TEXT,
    ingested_at_utc       TEXT NOT NULL,
    PRIMARY KEY (source, source_event_id)
);

-- Governance: Live Feed Refresh Audit Log
CREATE TABLE refresh_log (
    log_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp_utc TEXT NOT NULL,
    source            TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('SUCCESS', 'FAILED')),
    records_fetched   INTEGER NOT NULL,
    records_inserted  INTEGER NOT NULL,
    records_updated   INTEGER NOT NULL,
    error_message     TEXT
);

-- Performance indexes for analytical slicing & Power BI DirectQuery/ODBC
CREATE INDEX idx_fact_date_key       ON fact_disasters(date_key);
CREATE INDEX idx_fact_country_id     ON fact_disasters(country_id);
CREATE INDEX idx_fact_type_id        ON fact_disasters(disaster_type_id);
CREATE INDEX idx_fact_severity_tier  ON fact_disasters(severity_tier);
CREATE INDEX idx_dim_date_year_month ON dim_date(year, month);
CREATE INDEX idx_live_event_date     ON live_events(event_date);
CREATE INDEX idx_live_source         ON live_events(source);

-- ============================================================================
-- Global Disaster Intelligence & Analytics Platform
-- 02_kpi_views.sql : Production KPI Views for BI Reporting & SQL Portfolio
-- ============================================================================

DROP VIEW IF EXISTS vw_executive_kpis;
DROP VIEW IF EXISTS vw_yearly_trends;
DROP VIEW IF EXISTS vw_monthly_seasonality;
DROP VIEW IF EXISTS vw_country_rankings;
DROP VIEW IF EXISTS vw_continent_summary;
DROP VIEW IF EXISTS vw_disaster_type_summary;
DROP VIEW IF EXISTS vw_outliers_zscore;
DROP VIEW IF EXISTS vw_data_quality_by_country;

-- 1. Executive Headline KPI Snapshot (entire historical window)
CREATE VIEW vw_executive_kpis AS
SELECT
    COUNT(*)                                           AS total_disasters,
    COUNT(DISTINCT f.country_id)                       AS countries_covered,
    COUNT(DISTINCT f.disaster_type_id)                 AS disaster_types_covered,
    MIN(f.event_date)                                  AS date_min,
    MAX(f.event_date)                                  AS date_max,
    SUM(f.casualties)                                  AS total_casualties,
    ROUND(AVG(f.casualties), 2)                        AS avg_casualties_per_event,
    ROUND(SUM(f.economic_loss_usd), 2)                 AS total_economic_loss_usd,
    ROUND(AVG(f.economic_loss_usd), 2)                 AS avg_economic_loss_usd,
    ROUND(SUM(f.aid_amount_usd), 2)                    AS total_aid_usd,
    ROUND(100.0 * SUM(f.aid_amount_usd) /
          NULLIF(SUM(f.economic_loss_usd), 0), 2)      AS overall_aid_coverage_pct,
    ROUND(AVG(f.severity_index), 2)                    AS avg_severity_index,
    ROUND(AVG(f.response_time_hours), 2)               AS avg_response_time_hours,
    ROUND(AVG(f.response_efficiency_score), 2)         AS avg_efficiency_score,
    ROUND(AVG(f.recovery_days), 2)                     AS avg_recovery_days,
    SUM(CASE WHEN f.severity_tier = 'Critical' THEN 1 ELSE 0 END) AS critical_events,
    SUM(CASE WHEN f.coord_matches_country_bbox = 0 THEN 1 ELSE 0 END) AS coord_mismatch_events,
    ROUND(100.0 * SUM(CASE WHEN f.coord_matches_country_bbox = 0 THEN 1 ELSE 0 END) /
          COUNT(*), 2)                                 AS coord_mismatch_pct
FROM fact_disasters f;

-- 2. Yearly Trends with YoY Growth (LAG window function)
CREATE VIEW vw_yearly_trends AS
WITH yearly AS (
    SELECT
        d.year,
        COUNT(*)                           AS total_disasters,
        SUM(f.casualties)                  AS total_casualties,
        ROUND(SUM(f.economic_loss_usd), 2) AS total_economic_loss_usd,
        ROUND(SUM(f.aid_amount_usd), 2)    AS total_aid_usd,
        ROUND(AVG(f.severity_index), 2)    AS avg_severity,
        ROUND(AVG(f.response_time_hours), 2) AS avg_response_time_hours,
        ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency_score,
        ROUND(AVG(f.recovery_days), 2)     AS avg_recovery_days
    FROM fact_disasters f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year
)
SELECT
    year,
    total_disasters,
    LAG(total_disasters) OVER (ORDER BY year) AS prev_year_disasters,
    ROUND(100.0 * (total_disasters - LAG(total_disasters) OVER (ORDER BY year)) /
          NULLIF(LAG(total_disasters) OVER (ORDER BY year), 0), 2) AS yoy_disasters_pct,
    total_casualties,
    ROUND(100.0 * (total_casualties - LAG(total_casualties) OVER (ORDER BY year)) /
          NULLIF(LAG(total_casualties) OVER (ORDER BY year), 0), 2) AS yoy_casualties_pct,
    total_economic_loss_usd,
    ROUND(100.0 * (total_economic_loss_usd - LAG(total_economic_loss_usd) OVER (ORDER BY year)) /
          NULLIF(LAG(total_economic_loss_usd) OVER (ORDER BY year), 0), 2) AS yoy_loss_pct,
    total_aid_usd,
    ROUND(100.0 * total_aid_usd / NULLIF(total_economic_loss_usd, 0), 2) AS aid_coverage_pct,
    avg_severity,
    avg_response_time_hours,
    avg_efficiency_score,
    avg_recovery_days
FROM yearly
ORDER BY year;

-- 3. Monthly Seasonality Summary (aggregated across all years)
CREATE VIEW vw_monthly_seasonality AS
SELECT
    d.month,
    d.month_name,
    d.month_short,
    d.season_nh,
    COUNT(*)                           AS total_disasters,
    ROUND(COUNT(*) / 7.0, 2)           AS avg_disasters_per_year_month,
    SUM(f.casualties)                  AS total_casualties,
    ROUND(SUM(f.economic_loss_usd), 2) AS total_economic_loss_usd,
    ROUND(AVG(f.severity_index), 2)    AS avg_severity,
    ROUND(AVG(f.recovery_days), 2)     AS avg_recovery_days,
    ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency_score
FROM fact_disasters f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.month, d.month_name, d.month_short, d.season_nh
ORDER BY d.month;

-- 4. Country Rankings with Share of Loss & Aid Ratio
CREATE VIEW vw_country_rankings AS
WITH country_agg AS (
    SELECT
        c.country_id,
        c.country,
        c.iso3,
        c.continent,
        c.region,
        c.centroid_lat,
        c.centroid_lon,
        COUNT(*)                           AS total_disasters,
        SUM(f.casualties)                  AS total_casualties,
        ROUND(SUM(f.economic_loss_usd), 2) AS total_economic_loss_usd,
        ROUND(SUM(f.aid_amount_usd), 2)    AS total_aid_usd,
        ROUND(AVG(f.severity_index), 2)    AS avg_severity,
        ROUND(AVG(f.response_time_hours), 2) AS avg_response_time_hours,
        ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency_score,
        ROUND(AVG(f.recovery_days), 2)     AS avg_recovery_days,
        SUM(CASE WHEN f.severity_tier = 'Critical' THEN 1 ELSE 0 END) AS critical_events
    FROM fact_disasters f
    JOIN dim_country c ON f.country_id = c.country_id
    GROUP BY c.country_id, c.country, c.iso3, c.continent, c.region, c.centroid_lat, c.centroid_lon
)
SELECT
    *,
    RANK() OVER (ORDER BY total_economic_loss_usd DESC) AS rank_by_loss,
    RANK() OVER (ORDER BY total_casualties DESC)        AS rank_by_casualties,
    RANK() OVER (ORDER BY total_disasters DESC)         AS rank_by_events,
    RANK() OVER (ORDER BY avg_efficiency_score DESC)    AS rank_by_efficiency,
    ROUND(100.0 * total_aid_usd / NULLIF(total_economic_loss_usd, 0), 2) AS aid_coverage_pct,
    ROUND(100.0 * total_economic_loss_usd /
          SUM(total_economic_loss_usd) OVER (), 2)      AS share_of_global_loss_pct
FROM country_agg
ORDER BY rank_by_loss;

-- 5. Continent Summary
CREATE VIEW vw_continent_summary AS
SELECT
    c.continent,
    COUNT(DISTINCT c.country_id)       AS countries_count,
    COUNT(*)                           AS total_disasters,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_disasters), 2) AS share_of_events_pct,
    SUM(f.casualties)                  AS total_casualties,
    ROUND(SUM(f.economic_loss_usd), 2) AS total_economic_loss_usd,
    ROUND(SUM(f.aid_amount_usd), 2)    AS total_aid_usd,
    ROUND(100.0 * SUM(f.aid_amount_usd) / NULLIF(SUM(f.economic_loss_usd), 0), 2) AS aid_coverage_pct,
    ROUND(AVG(f.severity_index), 2)    AS avg_severity,
    ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency_score,
    ROUND(AVG(f.recovery_days), 2)     AS avg_recovery_days
FROM fact_disasters f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.continent
ORDER BY total_economic_loss_usd DESC;

-- 6. Disaster Type & Hazard Group Summary
CREATE VIEW vw_disaster_type_summary AS
SELECT
    t.disaster_type,
    t.category_group,
    CASE WHEN t.is_climate_related = 1 THEN 'Climate-Related' ELSE 'Geophysical' END AS hazard_class,
    COUNT(*)                           AS total_disasters,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_disasters), 2) AS share_of_events_pct,
    SUM(f.casualties)                  AS total_casualties,
    ROUND(AVG(f.casualties), 2)        AS avg_casualties,
    ROUND(SUM(f.economic_loss_usd), 2) AS total_economic_loss_usd,
    ROUND(AVG(f.economic_loss_usd), 2) AS avg_economic_loss_usd,
    ROUND(SUM(f.aid_amount_usd), 2)    AS total_aid_usd,
    ROUND(100.0 * SUM(f.aid_amount_usd) / NULLIF(SUM(f.economic_loss_usd), 0), 2) AS aid_coverage_pct,
    ROUND(AVG(f.severity_index), 2)    AS avg_severity,
    ROUND(AVG(f.response_time_hours), 2) AS avg_response_time_hours,
    ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency_score,
    ROUND(AVG(f.recovery_days), 2)     AS avg_recovery_days
FROM fact_disasters f
JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
GROUP BY t.disaster_type, t.category_group, t.is_climate_related
ORDER BY total_economic_loss_usd DESC;

-- 7. Extreme Outliers View (|Z-score| >= 3 on Economic Loss OR Casualties)
-- Portable SQLite syntax (no math extension required):
--   |x - mean| / std >= 3  <==>  (x - mean)^2 >= 9 * variance
CREATE VIEW vw_outliers_zscore AS
WITH stats AS (
    SELECT
        AVG(economic_loss_usd) AS mean_loss,
        MAX(0, AVG(economic_loss_usd * economic_loss_usd) -
               AVG(economic_loss_usd) * AVG(economic_loss_usd)) AS var_loss,
        AVG(casualties) AS mean_cas,
        MAX(0, AVG(casualties * casualties) -
               AVG(casualties) * AVG(casualties)) AS var_cas
    FROM fact_disasters
),
scored AS (
    SELECT
        f.event_id,
        f.event_date,
        c.country,
        t.disaster_type,
        f.severity_index,
        f.casualties,
        f.economic_loss_usd,
        f.response_time_hours,
        f.response_efficiency_score,
        f.recovery_days,
        ROUND((f.economic_loss_usd - s.mean_loss) * (f.economic_loss_usd - s.mean_loss) /
              NULLIF(s.var_loss, 0), 2) AS loss_zscore_sq,
        ROUND((f.casualties - s.mean_cas) * (f.casualties - s.mean_cas) /
              NULLIF(s.var_cas, 0), 2) AS casualty_zscore_sq,
        CASE WHEN (f.economic_loss_usd - s.mean_loss) * (f.economic_loss_usd - s.mean_loss) >= 9.0 * s.var_loss
             THEN 1 ELSE 0 END AS is_loss_outlier_3sigma,
        CASE WHEN (f.casualties - s.mean_cas) * (f.casualties - s.mean_cas) >= 9.0 * s.var_cas
             THEN 1 ELSE 0 END AS is_casualty_outlier_3sigma
    FROM fact_disasters f
    JOIN dim_country c ON f.country_id = c.country_id
    JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
    CROSS JOIN stats s
)
SELECT *
FROM scored
WHERE is_loss_outlier_3sigma = 1 OR is_casualty_outlier_3sigma = 1
ORDER BY MAX(loss_zscore_sq, casualty_zscore_sq) DESC;

-- 8. Coordinate Alignment Audit by Country
CREATE VIEW vw_data_quality_by_country AS
SELECT
    c.country,
    c.continent,
    COUNT(*) AS total_events,
    SUM(CASE WHEN f.coord_matches_country_bbox = 1 THEN 1 ELSE 0 END) AS coords_inside_bbox,
    SUM(CASE WHEN f.coord_matches_country_bbox = 0 THEN 1 ELSE 0 END) AS coords_outside_bbox,
    ROUND(100.0 * SUM(CASE WHEN f.coord_matches_country_bbox = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS mismatch_pct,
    SUM(CASE WHEN f.casualties = 0 THEN 1 ELSE 0 END) AS zero_casualty_events
FROM fact_disasters f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.country, c.continent
ORDER BY mismatch_pct DESC;

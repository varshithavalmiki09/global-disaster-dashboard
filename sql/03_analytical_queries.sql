-- ============================================================================
-- Global Disaster Intelligence & Analytics Platform
-- 03_analytical_queries.sql : 18 Recruiter-Ready Analytical SQL Queries
-- Engine: SQLite 3.35+ (window functions & CTEs)
-- ============================================================================

-- Q01: Executive KPI Headline Snapshot
SELECT * FROM vw_executive_kpis;

-- Q02: Year-over-Year Disaster Frequency, Casualties & Economic Loss
SELECT * FROM vw_yearly_trends;

-- Q03: Month-over-Month Trend with 3-Month Rolling Average (Window Frame)
WITH monthly AS (
    SELECT
        d.year_month,
        COUNT(*) AS events,
        ROUND(SUM(f.economic_loss_usd) / 1e6, 2) AS loss_musd,
        SUM(f.casualties) AS casualties
    FROM fact_disasters f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    events,
    LAG(events) OVER (ORDER BY year_month) AS prev_month_events,
    ROUND(100.0 * (events - LAG(events) OVER (ORDER BY year_month)) /
          NULLIF(LAG(events) OVER (ORDER BY year_month), 0), 2) AS mom_change_pct,
    ROUND(AVG(events) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rolling_3m_avg_events,
    loss_musd,
    casualties
FROM monthly
ORDER BY year_month DESC
LIMIT 24;

-- Q04: Top 10 Countries by Total Economic Loss with Global Share
SELECT
    rank_by_loss,
    country,
    continent,
    total_disasters,
    total_casualties,
    ROUND(total_economic_loss_usd / 1e9, 3) AS loss_busd,
    share_of_global_loss_pct,
    aid_coverage_pct,
    avg_efficiency_score,
    avg_recovery_days
FROM vw_country_rankings
LIMIT 10;

-- Q05: Top 2 Most Affected Countries Within Each Continent (PARTITION BY + ROW_NUMBER)
WITH ranked AS (
    SELECT
        continent,
        country,
        total_disasters,
        ROUND(total_economic_loss_usd / 1e9, 3) AS loss_busd,
        total_casualties,
        ROW_NUMBER() OVER (PARTITION BY continent ORDER BY total_economic_loss_usd DESC) AS rn
    FROM vw_country_rankings
)
SELECT continent, rn AS continent_rank, country, total_disasters, loss_busd, total_casualties
FROM ranked
WHERE rn <= 2
ORDER BY continent, rn;

-- Q06: Disaster Type Distribution & Climate-Related Share
SELECT
    disaster_type,
    category_group,
    hazard_class,
    total_disasters,
    share_of_events_pct,
    total_casualties,
    ROUND(total_economic_loss_usd / 1e9, 3) AS loss_busd,
    avg_severity,
    avg_recovery_days
FROM vw_disaster_type_summary;

-- Q07: Climate-Related vs Geophysical Impact Split
SELECT
    CASE WHEN t.is_climate_related = 1 THEN 'Climate-Related' ELSE 'Geophysical' END AS hazard_class,
    COUNT(*) AS total_events,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_disasters), 2) AS event_share_pct,
    SUM(f.casualties) AS total_casualties,
    ROUND(SUM(f.economic_loss_usd) / 1e9, 2) AS loss_busd,
    ROUND(AVG(f.severity_index), 2) AS avg_severity,
    ROUND(AVG(f.recovery_days), 2) AS avg_recovery_days
FROM fact_disasters f
JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
GROUP BY hazard_class;

-- Q08: Pareto Cumulative Contribution of Disaster Types to Economic Loss
WITH type_loss AS (
    SELECT disaster_type, SUM(economic_loss_usd) AS loss_usd
    FROM fact_disasters f
    JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
    GROUP BY disaster_type
)
SELECT
    disaster_type,
    ROUND(loss_usd / 1e9, 3) AS loss_busd,
    ROUND(100.0 * loss_usd / SUM(loss_usd) OVER (), 2) AS loss_pct,
    ROUND(100.0 * SUM(loss_usd) OVER (ORDER BY loss_usd DESC
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / SUM(loss_usd) OVER (), 2) AS cumulative_pct
FROM type_loss
ORDER BY loss_usd DESC;

-- Q09: Severity Tier Breakdown & Response Performance
SELECT
    severity_tier,
    COUNT(*) AS events,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_disasters), 2) AS share_pct,
    ROUND(AVG(casualties), 1) AS avg_casualties,
    ROUND(AVG(economic_loss_usd) / 1e6, 2) AS avg_loss_musd,
    ROUND(AVG(response_time_hours), 2) AS avg_response_hrs,
    ROUND(AVG(response_efficiency_score), 2) AS avg_efficiency,
    ROUND(AVG(recovery_days), 2) AS avg_recovery_days
FROM fact_disasters
GROUP BY severity_tier
ORDER BY AVG(severity_index);

-- Q10: Response Speed Bucket vs Efficiency & Recovery (Operational SLA Analysis)
SELECT
    CASE
        WHEN response_time_hours <= 6  THEN '1. Rapid (<=6h)'
        WHEN response_time_hours <= 12 THEN '2. Standard (6-12h)'
        WHEN response_time_hours <= 24 THEN '3. Delayed (12-24h)'
        ELSE                                '4. Critical Delay (>24h)'
    END AS response_sla_bucket,
    COUNT(*) AS events,
    ROUND(AVG(response_efficiency_score), 2) AS avg_efficiency,
    ROUND(AVG(recovery_days), 2) AS avg_recovery_days,
    ROUND(AVG(severity_index), 2) AS avg_severity
FROM fact_disasters
GROUP BY response_sla_bucket
ORDER BY response_sla_bucket;

-- Q11: Aid Funding Gap Analysis (Lowest Aid-to-Loss Coverage Countries)
SELECT
    country,
    continent,
    ROUND(total_economic_loss_usd / 1e9, 3) AS loss_busd,
    ROUND(total_aid_usd / 1e6, 2) AS aid_musd,
    ROUND((total_economic_loss_usd - total_aid_usd) / 1e9, 3) AS funding_gap_busd,
    aid_coverage_pct
FROM vw_country_rankings
ORDER BY aid_coverage_pct ASC
LIMIT 10;

-- Q12: Seasonal Distribution (Northern Hemisphere Meteorological Seasons)
SELECT
    d.season_nh,
    COUNT(*) AS events,
    SUM(f.casualties) AS casualties,
    ROUND(SUM(f.economic_loss_usd) / 1e9, 2) AS loss_busd,
    ROUND(AVG(f.severity_index), 2) AS avg_severity,
    ROUND(AVG(f.recovery_days), 2) AS avg_recovery_days
FROM fact_disasters f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.season_nh
ORDER BY events DESC;

-- Q13: Weekend vs Weekday Event Frequency (Uniformity Sanity Check)
SELECT
    CASE WHEN d.is_weekend = 1 THEN 'Weekend (Sat-Sun)' ELSE 'Weekday (Mon-Fri)' END AS day_group,
    COUNT(DISTINCT d.date) AS calendar_days,
    COUNT(*) AS total_events,
    ROUND(1.0 * COUNT(*) / COUNT(DISTINCT d.date), 2) AS avg_events_per_day
FROM fact_disasters f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY day_group;

-- Q14: Top 15 Extreme Outlier Events (|Z-score| >= 3)
SELECT *
FROM vw_outliers_zscore
LIMIT 15;

-- Q15: Efficiency Quartiles per Disaster Type (NTILE window function)
WITH tiled AS (
    SELECT
        t.disaster_type,
        f.response_efficiency_score,
        f.recovery_days,
        NTILE(4) OVER (PARTITION BY t.disaster_type ORDER BY f.response_efficiency_score) AS eff_quartile
    FROM fact_disasters f
    JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
)
SELECT
    disaster_type,
    eff_quartile,
    COUNT(*) AS events,
    ROUND(MIN(response_efficiency_score), 2) AS min_eff,
    ROUND(MAX(response_efficiency_score), 2) AS max_eff,
    ROUND(AVG(recovery_days), 2) AS avg_recovery_days
FROM tiled
WHERE eff_quartile IN (1, 4)
GROUP BY disaster_type, eff_quartile
ORDER BY disaster_type, eff_quartile;

-- Q16: Most Common Disaster Type per Country (Mode Detection)
WITH counts AS (
    SELECT
        c.country,
        t.disaster_type,
        COUNT(*) AS events,
        ROW_NUMBER() OVER (PARTITION BY c.country ORDER BY COUNT(*) DESC, t.disaster_type) AS rn
    FROM fact_disasters f
    JOIN dim_country c ON f.country_id = c.country_id
    JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
    GROUP BY c.country, t.disaster_type
)
SELECT country, disaster_type AS most_frequent_type, events
FROM counts
WHERE rn = 1
ORDER BY events DESC;

-- Q17: Data Quality Coordinate Alignment Audit (Country-Level)
SELECT * FROM vw_data_quality_by_country;

-- Q18: Live Official Events Summary (Real-Time Feed Governance)
SELECT
    source,
    COUNT(*) AS live_events,
    COUNT(DISTINCT disaster_type) AS event_categories,
    MIN(event_date) AS earliest_event,
    MAX(event_date) AS latest_event,
    MAX(ingested_at_utc) AS last_ingested_utc
FROM live_events
GROUP BY source
ORDER BY live_events DESC;

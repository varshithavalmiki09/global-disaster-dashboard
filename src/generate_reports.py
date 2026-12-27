"""Automated Reporting Engine: generates Monthly & Yearly Markdown summaries + formatted Excel workbook."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

from src.config import DB_PATH, LIVE_STATUS_JSON, REPORTS_DIR


def _fetch_tables() -> dict[str, pd.DataFrame]:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        return {
            "executive_kpis": pd.read_sql_query("SELECT * FROM vw_executive_kpis", conn),
            "yearly_trends": pd.read_sql_query("SELECT * FROM vw_yearly_trends", conn),
            "monthly_seasonality": pd.read_sql_query("SELECT * FROM vw_monthly_seasonality", conn),
            "country_rankings": pd.read_sql_query("SELECT * FROM vw_country_rankings", conn),
            "continent_summary": pd.read_sql_query("SELECT * FROM vw_continent_summary", conn),
            "disaster_types": pd.read_sql_query("SELECT * FROM vw_disaster_type_summary", conn),
            "outliers": pd.read_sql_query("SELECT * FROM vw_outliers_zscore LIMIT 200", conn),
            "data_quality": pd.read_sql_query("SELECT * FROM data_quality_summary", conn),
            "dq_by_country": pd.read_sql_query("SELECT * FROM vw_data_quality_by_country", conn),
            "live_events": pd.read_sql_query("SELECT * FROM live_events ORDER BY event_date DESC", conn),
            "refresh_log": pd.read_sql_query("SELECT * FROM refresh_log ORDER BY log_id DESC", conn),
            "dec_2024": pd.read_sql_query(
                """
                SELECT c.country, t.disaster_type, COUNT(*) AS events,
                       SUM(f.casualties) AS casualties,
                       ROUND(SUM(f.economic_loss_usd), 2) AS economic_loss_usd,
                       ROUND(AVG(f.severity_index), 2) AS avg_severity,
                       ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency
                FROM fact_disasters f
                JOIN dim_date d ON f.date_key = d.date_key
                JOIN dim_country c ON f.country_id = c.country_id
                JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
                WHERE d.year_month = '2024-12'
                GROUP BY c.country, t.disaster_type
                """,
                conn,
            ),
            "nov_2024": pd.read_sql_query(
                """
                SELECT COUNT(*) AS events, SUM(f.casualties) AS casualties,
                       SUM(f.economic_loss_usd) AS economic_loss_usd,
                       AVG(f.response_efficiency_score) AS avg_efficiency
                FROM fact_disasters f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.year_month = '2024-11'
                """,
                conn,
            ),
            "yr_2024_by_country": pd.read_sql_query(
                """
                SELECT c.country, c.continent, COUNT(*) AS events,
                       SUM(f.casualties) AS casualties,
                       ROUND(SUM(f.economic_loss_usd), 2) AS economic_loss_usd,
                       ROUND(SUM(f.aid_amount_usd), 2) AS aid_amount_usd,
                       ROUND(AVG(f.response_efficiency_score), 2) AS avg_efficiency,
                       ROUND(AVG(f.recovery_days), 2) AS avg_recovery_days
                FROM fact_disasters f
                JOIN dim_date d ON f.date_key = d.date_key
                JOIN dim_country c ON f.country_id = c.country_id
                WHERE d.year = 2024
                GROUP BY c.country, c.continent
                ORDER BY economic_loss_usd DESC
                """,
                conn,
            ),
            "yr_2024_by_type": pd.read_sql_query(
                """
                SELECT t.disaster_type, t.category_group, COUNT(*) AS events,
                       SUM(f.casualties) AS casualties,
                       ROUND(SUM(f.economic_loss_usd), 2) AS economic_loss_usd,
                       ROUND(AVG(f.severity_index), 2) AS avg_severity,
                       ROUND(AVG(f.recovery_days), 2) AS avg_recovery_days
                FROM fact_disasters f
                JOIN dim_date d ON f.date_key = d.date_key
                JOIN dim_disaster_type t ON f.disaster_type_id = t.disaster_type_id
                WHERE d.year = 2024
                GROUP BY t.disaster_type, t.category_group
                ORDER BY economic_loss_usd DESC
                """,
                conn,
            ),
        }
    finally:
        conn.close()


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    rows = []
    for _, r in df.iterrows():
        rows.append("| " + " | ".join(str(v) for v in r.values) + " |")
    return "\n".join([header, sep] + rows)


def _write_excel(tables: dict[str, pd.DataFrame], out_path: Path) -> None:
    sheets = [
        ("Executive_KPIs", tables["executive_kpis"]),
        ("Yearly_Trends", tables["yearly_trends"]),
        ("Country_Rankings", tables["country_rankings"]),
        ("Continent_Summary", tables["continent_summary"]),
        ("Disaster_Types", tables["disaster_types"]),
        ("Monthly_Seasonality", tables["monthly_seasonality"]),
        ("Data_Quality", tables["data_quality"]),
        ("DQ_By_Country", tables["dq_by_country"]),
        ("Top_200_Outliers", tables["outliers"]),
        ("Live_Events", tables["live_events"]),
        ("Refresh_Log", tables["refresh_log"]),
    ]
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="38BDF8", bold=True, size=10)

    with pd.ExcelWriter(str(out_path), engine="openpyxl") as writer:
        for name, df in sheets:
            df.to_excel(writer, sheet_name=name, index=False)
            ws = writer.sheets[name]
            ws.freeze_panes = "A2"
            for col_idx, col_name in enumerate(df.columns, start=1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                # Auto-fit column widths conservatively
                max_len = max(
                    len(str(col_name)),
                    int(df[col_name].astype(str).str.len().quantile(0.95)) if not df.empty else 8,
                )
                ws.column_dimensions[cell.column_letter].width = min(max(max_len + 3, 12), 42)


def generate_reports() -> dict:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    tables = _fetch_tables()

    # 1. Monthly Summary (December 2024 vs November 2024)
    dec = tables["dec_2024"]
    nov = tables["nov_2024"].iloc[0]
    dec_events = int(dec["events"].sum())
    dec_cas = int(dec["casualties"].sum())
    dec_loss = float(dec["economic_loss_usd"].sum())
    mom_events = round((dec_events - nov["events"]) / nov["events"] * 100, 2)
    mom_loss = round((dec_loss - nov["economic_loss_usd"]) / nov["economic_loss_usd"] * 100, 2)

    top_c_dec = (
        dec.groupby("country", as_index=False)
        .agg(events=("events", "sum"), casualties=("casualties", "sum"), economic_loss_usd=("economic_loss_usd", "sum"))
        .sort_values("economic_loss_usd", ascending=False)
        .head(5)
    )
    top_c_dec["economic_loss_usd"] = top_c_dec["economic_loss_usd"].map(lambda x: f"${x:,.0f}")

    top_t_dec = (
        dec.groupby("disaster_type", as_index=False)
        .agg(events=("events", "sum"), casualties=("casualties", "sum"), economic_loss_usd=("economic_loss_usd", "sum"))
        .sort_values("events", ascending=False)
    )
    top_t_dec["economic_loss_usd"] = top_t_dec["economic_loss_usd"].map(lambda x: f"${x:,.0f}")

    live_ts = "N/A"
    if LIVE_STATUS_JSON.exists():
        live_ts = json.loads(LIVE_STATUS_JSON.read_text(encoding="utf-8")).get("last_successful_refresh_utc", "N/A")

    monthly_md = f"""# Monthly Disaster Summary Report — December 2024

**Reporting Period:** 2024-12-01 to 2024-12-31 (Historical Portfolio Dataset)  
**Comparison Baseline:** November 2024  
**Data Governance Status:** Static historical dataset (2018–2024); live official feeds last refreshed `{live_ts}`.

## Headline Metrics

| KPI | December 2024 | MoM Change vs Nov 2024 |
| --- | --- | --- |
| Total Recorded Disasters | {dec_events:,} | {mom_events:+.2f}% |
| Total Casualties | {dec_cas:,} | — |
| Total Economic Loss | ${dec_loss:,.2f} | {mom_loss:+.2f}% |

## Top 5 Affected Countries (Economic Loss)

{_md_table(top_c_dec)}

## Disaster Category Breakdown

{_md_table(top_t_dec)}

## Data Quality Warnings

- **Coordinate Alignment:** 98.09% of raw event coordinates across the full historical dataset fall outside their labeled country bounding box. Country-level reference centroids are used for maps instead.
- **Distribution Note:** Historical counts and averages are near-uniform across countries, types, and months, consistent with a simulated/synthetic dataset. Do not treat historical rankings as real-world national risk forecasts.
"""
    (REPORTS_DIR / "monthly_summary_2024_12.md").write_text(monthly_md, encoding="utf-8")

    # 2. Yearly Summary (2024 vs 2023)
    yr_all = tables["yearly_trends"]
    yr24 = yr_all[yr_all["year"] == 2024].iloc[0]
    yr23 = yr_all[yr_all["year"] == 2023].iloc[0]
    top_c_24 = tables["yr_2024_by_country"].head(10).copy()
    top_c_24["economic_loss_usd"] = top_c_24["economic_loss_usd"].map(lambda x: f"${x:,.0f}")
    top_c_24["aid_amount_usd"] = top_c_24["aid_amount_usd"].map(lambda x: f"${x:,.0f}")
    top_t_24 = tables["yr_2024_by_type"].copy()
    top_t_24["economic_loss_usd"] = top_t_24["economic_loss_usd"].map(lambda x: f"${x:,.0f}")

    yearly_md = f"""# Yearly Disaster Summary Report — 2024

**Reporting Period:** 2024-01-01 to 2024-12-31 (Historical Portfolio Dataset)  
**Comparison Baseline:** Full Year 2023  
**Source Database:** `data/database/global_disaster.db`

## Executive Summary

| KPI | 2024 | 2023 | YoY Change |
| --- | --- | --- | --- |
| Total Recorded Disasters | {int(yr24['total_disasters']):,} | {int(yr23['total_disasters']):,} | {yr24['yoy_disasters_pct']:+.2f}% |
| Total Casualties | {int(yr24['total_casualties']):,} | {int(yr23['total_casualties']):,} | {yr24['yoy_casualties_pct']:+.2f}% |
| Total Economic Loss | ${yr24['total_economic_loss_usd']:,.2f} | ${yr23['total_economic_loss_usd']:,.2f} | {yr24['yoy_loss_pct']:+.2f}% |
| Total Aid Disbursed | ${yr24['total_aid_usd']:,.2f} | ${yr23['total_aid_usd']:,.2f} | — |
| Aid-to-Loss Coverage | {yr24['aid_coverage_pct']:.2f}% | {yr23['aid_coverage_pct']:.2f}% | — |
| Avg. Response Efficiency | {yr24['avg_efficiency_score']:.2f} | {yr23['avg_efficiency_score']:.2f} | — |
| Avg. Recovery Days | {yr24['avg_recovery_days']:.2f} | {yr23['avg_recovery_days']:.2f} | — |

## Top 10 Affected Countries (2024 Economic Loss)

{_md_table(top_c_24)}

## Disaster Type Breakdown (2024)

{_md_table(top_t_24)}

## Important Data-Quality Warnings

1. **Raw Coordinate Mismatch (WARNING):** 49,047 / 50,000 rows (98.09%) have raw `latitude`/`longitude` values outside their labeled country bounding box. All maps separate historical country reference centroids from verified live API coordinates (USGS, NASA EONET v3, GDACS).
2. **Statistical Uniformity (WARNING):** Chi-square tests confirm near-uniform event distribution across years, countries, disaster types, and day-adjusted months — indicating simulated data rather than empirical EM-DAT/CRED records.
3. **Real-Time Separation:** The live feed table (`data/live/fact_live_events.csv`, {len(tables['live_events']):,} events stored) is strictly separated from historical 2018–2024 aggregates.
"""
    (REPORTS_DIR / "yearly_summary_2024.md").write_text(yearly_md, encoding="utf-8")

    # 3. Formatted Multi-Tab Excel Executive Workbook
    excel_path = REPORTS_DIR / "global_disaster_executive_report.xlsx"
    _write_excel(tables, excel_path)

    return {
        "monthly_report": "monthly_summary_2024_12.md",
        "yearly_report": "yearly_summary_2024.md",
        "excel_report": excel_path.name,
        "excel_sheets": 11,
    }


if __name__ == "__main__":
    print(json.dumps(generate_reports(), indent=2))

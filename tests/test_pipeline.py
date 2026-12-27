"""Automated quality & accuracy tests for the Global Disaster Intelligence Platform."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.config import (
    DB_PATH,
    LIVE_EVENTS_CSV,
    POWERBI_DATA_DIR,
    RAW_CSV,
    REPORTS_DIR,
    SQL_DIR,
)
from src.live_ingest import LIVE_COLUMNS, deduplicate_and_merge


def test_raw_csv_preserved_and_complete():
    assert RAW_CSV.exists(), "Original raw CSV must be preserved in data/raw/."
    df = pd.read_csv(RAW_CSV)
    assert len(df) == 50000
    assert df.shape[1] == 12
    assert df.isnull().sum().sum() == 0


def test_star_schema_files_and_keys():
    fact = pd.read_csv(POWERBI_DATA_DIR / "fact_disasters.csv")
    dim_date = pd.read_csv(POWERBI_DATA_DIR / "dim_date.csv")
    dim_country = pd.read_csv(POWERBI_DATA_DIR / "dim_country.csv")
    dim_type = pd.read_csv(POWERBI_DATA_DIR / "dim_disaster_type.csv")

    assert len(fact) == 50000
    assert fact["event_id"].is_unique
    assert dim_date["date_key"].is_unique
    assert dim_country["country_id"].is_unique
    assert dim_type["disaster_type_id"].is_unique

    # Referential integrity
    assert set(fact["date_key"]).issubset(set(dim_date["date_key"]))
    assert set(fact["country_id"]).issubset(set(dim_country["country_id"]))
    assert set(fact["disaster_type_id"]).issubset(set(dim_type["disaster_type_id"]))


def test_coordinate_mismatch_audit_detected():
    fact = pd.read_csv(POWERBI_DATA_DIR / "fact_disasters.csv")
    mismatch_pct = (fact["coord_matches_country_bbox"] == 0).mean() * 100
    assert 90.0 < mismatch_pct < 100.0, f"Expected >90% raw coord mismatch, got {mismatch_pct:.2f}%"


def test_sqlite_kpis_match_raw_csv():
    raw = pd.read_csv(RAW_CSV)
    conn = sqlite3.connect(str(DB_PATH))
    try:
        kpi = pd.read_sql_query("SELECT * FROM vw_executive_kpis", conn).iloc[0]
        fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
    finally:
        conn.close()

    assert fk_errors == []
    assert int(kpi["total_disasters"]) == len(raw)
    assert int(kpi["total_casualties"]) == int(raw["casualties"].sum())
    assert abs(float(kpi["total_economic_loss_usd"]) - float(raw["economic_loss_usd"].sum())) < 1.0
    assert abs(float(kpi["total_aid_usd"]) - float(raw["aid_amount_usd"].sum())) < 1.0


def test_all_analytical_sql_queries_execute():
    conn = sqlite3.connect(str(DB_PATH))
    try:
        queries_sql = (SQL_DIR / "03_analytical_queries.sql").read_text(encoding="utf-8")
        executed = 0
        for stmt in queries_sql.split(";"):
            lines = [ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")]
            if not lines:
                continue
            conn.execute(stmt).fetchall()
            executed += 1
    finally:
        conn.close()
    assert executed >= 18


def test_live_deduplication_logic():
    existing = pd.DataFrame(
        [
            {
                "source": "USGS", "source_event_id": "eq_1", "event_title": "M5.0",
                "disaster_type": "Earthquake", "event_datetime_utc": "2026-01-01T00:00:00+00:00",
                "event_date": "2026-01-01", "latitude": 10.0, "longitude": 20.0,
                "magnitude_or_severity": 5.0, "alert_level": "Green",
                "location_description": "Test", "source_url": "https://example.com",
                "ingested_at_utc": "2026-01-01T01:00:00+00:00",
            }
        ],
        columns=LIVE_COLUMNS,
    )
    incoming = [
        dict(existing.iloc[0].to_dict(), magnitude_or_severity=5.2),  # update existing
        dict(existing.iloc[0].to_dict(), source_event_id="eq_2"),     # brand new
    ]
    merged, inserted, updated = deduplicate_and_merge(existing, incoming)
    assert len(merged) == 2
    assert inserted == 1
    assert updated == 1
    assert float(merged.loc[merged["source_event_id"] == "eq_1", "magnitude_or_severity"].iloc[0]) == 5.2


def test_live_events_and_gdacs_coordinates_present():
    assert LIVE_EVENTS_CSV.exists()
    live = pd.read_csv(LIVE_EVENTS_CSV)
    assert not live.empty
    assert not live.duplicated(subset=["source", "source_event_id"]).any()
    gdacs = live[live["source"] == "GDACS"]
    if not gdacs.empty:
        assert gdacs["latitude"].notna().sum() > 0, "GDACS RSS coordinates must be parsed."


def test_reports_and_powerbi_artifacts_exist():
    assert (REPORTS_DIR / "monthly_summary_2024_12.md").exists()
    assert (REPORTS_DIR / "yearly_summary_2024.md").exists()
    assert (REPORTS_DIR / "global_disaster_executive_report.xlsx").exists()
    assert (REPORTS_DIR / "interactive_global_map.html").exists()

    summary = json.loads((REPORTS_DIR / "analytics_ml_summary.json").read_text(encoding="utf-8"))
    assert len(summary["charts_generated"]) == 8

    base = Path(__file__).resolve().parent.parent / "powerbi"
    assert (base / "themes" / "disaster_intel_dark.json").exists()
    assert (base / "themes" / "disaster_intel_light.json").exists()
    assert (base / "dax" / "measures_library.dax").exists()
    assert (base / "POWERBI_BUILD_GUIDE.md").exists()
    # Validate Power BI theme JSON syntax
    json.loads((base / "themes" / "disaster_intel_dark.json").read_text(encoding="utf-8"))
    json.loads((base / "themes" / "disaster_intel_light.json").read_text(encoding="utf-8"))

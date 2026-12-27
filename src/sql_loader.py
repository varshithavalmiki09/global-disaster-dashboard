"""Build and validate the SQLite analytical database from processed & live CSVs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.config import (
    DB_DIR,
    DB_PATH,
    LIVE_EVENTS_CSV,
    POWERBI_DATA_DIR,
    REFRESH_LOG_CSV,
    SQL_DIR,
)


def build_database(db_path: Path = DB_PATH) -> dict:
    """Create SQLite schema, load Star Schema + live tables, create KPI views, and verify."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")

        # 1. Execute DDL schema
        schema_sql = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        # 2. Load Star Schema dimensions and fact table
        table_files = [
            ("dim_date", POWERBI_DATA_DIR / "dim_date.csv"),
            ("dim_country", POWERBI_DATA_DIR / "dim_country.csv"),
            ("dim_disaster_type", POWERBI_DATA_DIR / "dim_disaster_type.csv"),
            ("fact_disasters", POWERBI_DATA_DIR / "fact_disasters.csv"),
            ("data_quality_summary", POWERBI_DATA_DIR / "data_quality_summary.csv"),
        ]
        row_counts: dict[str, int] = {}
        for table_name, csv_path in table_files:
            df = pd.read_csv(csv_path)
            df.to_sql(table_name, conn, if_exists="append", index=False)
            row_counts[table_name] = len(df)

        # 3. Load live events and refresh log if available
        if LIVE_EVENTS_CSV.exists():
            live_df = pd.read_csv(LIVE_EVENTS_CSV)
            if not live_df.empty:
                live_df = live_df.drop_duplicates(subset=["source", "source_event_id"], keep="last")
                live_df.to_sql("live_events", conn, if_exists="append", index=False)
                row_counts["live_events"] = len(live_df)
            else:
                row_counts["live_events"] = 0
        else:
            row_counts["live_events"] = 0

        if REFRESH_LOG_CSV.exists():
            log_df = pd.read_csv(REFRESH_LOG_CSV)
            if not log_df.empty:
                keep_cols = [
                    "run_timestamp_utc", "source", "status",
                    "records_fetched", "records_inserted", "records_updated", "error_message",
                ]
                log_df[keep_cols].to_sql("refresh_log", conn, if_exists="append", index=False)
                row_counts["refresh_log"] = len(log_df)
            else:
                row_counts["refresh_log"] = 0
        else:
            row_counts["refresh_log"] = 0

        # 4. Create KPI views
        views_sql = (SQL_DIR / "02_kpi_views.sql").read_text(encoding="utf-8")
        conn.executescript(views_sql)

        # 5. Validate every view returns rows without error
        cur = conn.cursor()
        views = [
            r[0] for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name"
            ).fetchall()
        ]
        view_counts: dict[str, int] = {}
        for v in views:
            cnt = cur.execute(f"SELECT COUNT(*) FROM {v}").fetchone()[0]
            view_counts[v] = int(cnt)

        # 6. Validate analytical queries script executes cleanly
        queries_sql = (SQL_DIR / "03_analytical_queries.sql").read_text(encoding="utf-8")
        statements = [s.strip() for s in queries_sql.split(";") if s.strip()]
        executed_queries = 0
        for stmt in statements:
            # Skip pure comment blocks
            lines = [ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")]
            if not lines:
                continue
            cur.execute(stmt).fetchall()
            executed_queries += 1

        # 7. Foreign-key integrity check
        fk_violations = cur.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key violations detected: {fk_violations[:5]}")

        conn.commit()
        return {
            "database": str(db_path.name),
            "size_mb": round(db_path.stat().st_size / (1024 * 1024), 2),
            "tables": row_counts,
            "views": view_counts,
            "analytical_queries_verified": executed_queries,
            "foreign_key_violations": len(fk_violations),
        }
    finally:
        conn.close()


if __name__ == "__main__":
    print(json.dumps(build_database(), indent=2))

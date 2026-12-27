"""Live Official Disaster Feed Ingestion Pipeline (USGS Earthquakes, NASA EONET v3, GDACS RSS).

- Uses public official feeds (no API keys required).
- Deduplicates using (source, source_event_id).
- Persists historical live snapshots, logs every refresh attempt, and fails gracefully
  so offline environments or API hiccups never break existing data.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from src.config import (
    GDACS_RSS_URL,
    LIVE_DIR,
    LIVE_EVENTS_CSV,
    LIVE_STATUS_JSON,
    NASA_EONET_URL,
    REFRESH_LOG_CSV,
    USGS_API_URL,
)

LIVE_COLUMNS = [
    "source",
    "source_event_id",
    "event_title",
    "disaster_type",
    "event_datetime_utc",
    "event_date",
    "latitude",
    "longitude",
    "magnitude_or_severity",
    "alert_level",
    "location_description",
    "source_url",
    "ingested_at_utc",
]


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def fetch_usgs_earthquakes(timeout: int = 20) -> list[dict]:
    """Fetch recent M4.5+ global earthquakes from USGS FDSN GeoJSON API."""
    resp = requests.get(USGS_API_URL, timeout=timeout, headers={"User-Agent": "GlobalDisasterIntel/1.0"})
    resp.raise_for_status()
    payload = resp.json()
    ingested = _now_utc_iso()
    rows: list[dict] = []
    for feat in payload.get("features", []):
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or [None, None, None]
        lon = coords[0] if len(coords) > 0 else None
        lat = coords[1] if len(coords) > 1 else None
        ts_ms = props.get("time")
        if ts_ms is not None:
            dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
            dt_iso = dt.replace(microsecond=0).isoformat()
            d_str = dt.strftime("%Y-%m-%d")
        else:
            dt_iso, d_str = "", ""
        mag = props.get("mag")
        alert = props.get("alert")
        if not alert:
            if mag is not None and mag >= 6.5:
                alert = "Red"
            elif mag is not None and mag >= 5.5:
                alert = "Orange"
            elif mag is not None and mag >= 4.5:
                alert = "Green"
            else:
                alert = "Info"
        rows.append(
            {
                "source": "USGS",
                "source_event_id": str(feat.get("id", "")),
                "event_title": str(props.get("title") or "Earthquake"),
                "disaster_type": "Earthquake",
                "event_datetime_utc": dt_iso,
                "event_date": d_str,
                "latitude": float(lat) if lat is not None else None,
                "longitude": float(lon) if lon is not None else None,
                "magnitude_or_severity": float(mag) if mag is not None else None,
                "alert_level": str(alert).title(),
                "location_description": str(props.get("place") or ""),
                "source_url": str(props.get("url") or ""),
                "ingested_at_utc": ingested,
            }
        )
    return rows


def fetch_nasa_eonet(timeout: int = 20) -> list[dict]:
    """Fetch open natural hazard events from NASA EONET v3 API."""
    resp = requests.get(NASA_EONET_URL, timeout=timeout, headers={"User-Agent": "GlobalDisasterIntel/1.0"})
    resp.raise_for_status()
    payload = resp.json()
    ingested = _now_utc_iso()
    rows: list[dict] = []
    for ev in payload.get("events", []):
        cats = ev.get("categories") or []
        cat_title = cats[0].get("title", "Natural Event") if cats else "Natural Event"
        geoms = ev.get("geometry") or []
        if not geoms:
            continue
        latest = geoms[-1]
        coords = latest.get("coordinates") or []
        lon, lat = None, None
        # Handle Point vs Polygon coordinates safely
        if latest.get("type") == "Point" and len(coords) >= 2:
            lon, lat = float(coords[0]), float(coords[1])
        dt_raw = str(latest.get("date") or "")
        d_str = dt_raw[:10] if len(dt_raw) >= 10 else ""
        mag_val = latest.get("magnitudeValue")
        sources = ev.get("sources") or []
        src_url = sources[0].get("url", "") if sources else str(ev.get("link", ""))
        rows.append(
            {
                "source": "NASA_EONET",
                "source_event_id": str(ev.get("id", "")),
                "event_title": str(ev.get("title") or cat_title),
                "disaster_type": str(cat_title),
                "event_datetime_utc": dt_raw,
                "event_date": d_str,
                "latitude": lat,
                "longitude": lon,
                "magnitude_or_severity": float(mag_val) if mag_val is not None else None,
                "alert_level": "Active",
                "location_description": str(ev.get("description") or ev.get("title") or ""),
                "source_url": str(src_url),
                "ingested_at_utc": ingested,
            }
        )
    return rows


def fetch_gdacs_rss(timeout: int = 20) -> list[dict]:
    """Fetch recent global disaster alerts from GDACS official RSS feed."""
    resp = requests.get(GDACS_RSS_URL, timeout=timeout, headers={"User-Agent": "GlobalDisasterIntel/1.0"})
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    ns = {
        "gdacs": "http://www.gdacs.org",
        "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
    }
    type_map = {
        "EQ": "Earthquake",
        "TC": "Tropical Cyclone",
        "FL": "Flood",
        "VO": "Volcanic Eruption",
        "DR": "Drought",
        "WF": "Wildfire",
    }
    ingested = _now_utc_iso()
    rows: list[dict] = []
    for item in root.findall("./channel/item"):
        ev_type_code = item.findtext("gdacs:eventtype", default="", namespaces=ns)
        ev_id = item.findtext("gdacs:eventid", default="", namespaces=ns) or item.findtext("guid", default="")
        title = item.findtext("title", default="GDACS Alert")
        alert = item.findtext("gdacs:alertlevel", default="Info", namespaces=ns)
        country = item.findtext("gdacs:country", default="", namespaces=ns)
        link = item.findtext("link", default="")
        from_date = item.findtext("gdacs:fromdate", default="", namespaces=ns)
        lat_txt = item.findtext("geo:Point/geo:lat", default="", namespaces=ns) or item.findtext("geo:lat", default="", namespaces=ns)
        lon_txt = item.findtext("geo:Point/geo:long", default="", namespaces=ns) or item.findtext("geo:long", default="", namespaces=ns)
        sev_el = item.find("gdacs:severity", namespaces=ns)
        sev_val = None
        if sev_el is not None and sev_el.attrib.get("value"):
            try:
                sev_val = float(sev_el.attrib["value"])
            except ValueError:
                sev_val = None
        try:
            lat = float(lat_txt) if lat_txt else None
            lon = float(lon_txt) if lon_txt else None
        except ValueError:
            lat, lon = None, None
        d_str = ""
        dt_iso = from_date
        if from_date:
            try:
                parsed = pd.to_datetime(from_date, utc=True)
                dt_iso = parsed.replace(microsecond=0).isoformat()
                d_str = parsed.strftime("%Y-%m-%d")
            except Exception:
                d_str = ""
        rows.append(
            {
                "source": "GDACS",
                "source_event_id": f"{ev_type_code}_{ev_id}".strip("_"),
                "event_title": title.strip(),
                "disaster_type": type_map.get(ev_type_code, ev_type_code or "Alert"),
                "event_datetime_utc": dt_iso,
                "event_date": d_str,
                "latitude": lat,
                "longitude": lon,
                "magnitude_or_severity": sev_val,
                "alert_level": alert.title() if alert else "Info",
                "location_description": country.strip(),
                "source_url": link.strip(),
                "ingested_at_utc": ingested,
            }
        )
    return rows


def deduplicate_and_merge(existing_df: pd.DataFrame, incoming_rows: list[dict]) -> tuple[pd.DataFrame, int, int]:
    """Merge incoming records into existing dataframe, deduplicating by (source, source_event_id).

    Returns (merged_df, inserted_count, updated_count).
    """
    incoming_df = pd.DataFrame(incoming_rows, columns=LIVE_COLUMNS) if incoming_rows else pd.DataFrame(columns=LIVE_COLUMNS)
    if existing_df.empty:
        merged = incoming_df.drop_duplicates(subset=["source", "source_event_id"], keep="last").reset_index(drop=True)
        return merged, len(merged), 0

    if incoming_df.empty:
        return existing_df.copy(), 0, 0

    existing_keys = set(zip(existing_df["source"].astype(str), existing_df["source_event_id"].astype(str)))
    incoming_dedup = incoming_df.drop_duplicates(subset=["source", "source_event_id"], keep="last")
    incoming_keys = set(zip(incoming_dedup["source"].astype(str), incoming_dedup["source_event_id"].astype(str)))

    inserted = len(incoming_keys - existing_keys)
    updated = len(incoming_keys & existing_keys)

    frames = [f for f in [existing_df, incoming_dedup] if not f.empty]
    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=LIVE_COLUMNS)
    combined = combined.drop_duplicates(subset=["source", "source_event_id"], keep="last").reset_index(drop=True)
    return combined, inserted, updated


def run_live_ingestion(live_dir: Path = LIVE_DIR) -> dict:
    """Fetch all official live feeds, deduplicate, save CSVs, and write refresh status JSON."""
    live_dir.mkdir(parents=True, exist_ok=True)
    events_csv = live_dir / "fact_live_events.csv"
    log_csv = live_dir / "refresh_log.csv"
    status_json = live_dir / "live_status.json"

    existing_events = pd.read_csv(events_csv) if events_csv.exists() else pd.DataFrame(columns=LIVE_COLUMNS)
    existing_log = pd.read_csv(log_csv) if log_csv.exists() else pd.DataFrame(
        columns=["run_timestamp_utc", "source", "status", "records_fetched", "records_inserted", "records_updated", "error_message"]
    )

    run_ts = _now_utc_iso()
    fetchers = [
        ("USGS", fetch_usgs_earthquakes),
        ("NASA_EONET", fetch_nasa_eonet),
        ("GDACS", fetch_gdacs_rss),
    ]

    log_entries: list[dict] = []
    source_statuses: dict[str, dict] = {}
    all_fetched = existing_events.copy()

    for source_name, fn in fetchers:
        try:
            rows = fn()
            # Filter out blank IDs before dedup
            rows = [r for r in rows if r.get("source_event_id")]
            all_fetched, ins, upd = deduplicate_and_merge(all_fetched, rows)
            entry = {
                "run_timestamp_utc": run_ts,
                "source": source_name,
                "status": "SUCCESS",
                "records_fetched": len(rows),
                "records_inserted": ins,
                "records_updated": upd,
                "error_message": "",
            }
        except Exception as exc:
            entry = {
                "run_timestamp_utc": run_ts,
                "source": source_name,
                "status": "FAILED",
                "records_fetched": 0,
                "records_inserted": 0,
                "records_updated": 0,
                "error_message": str(exc)[:300],
            }
        log_entries.append(entry)
        source_statuses[source_name] = entry

    # Sort latest events first
    if not all_fetched.empty:
        all_fetched = all_fetched.sort_values("event_date", ascending=False).reset_index(drop=True)
    all_fetched.to_csv(events_csv, index=False)

    new_log = pd.concat([existing_log, pd.DataFrame(log_entries)], ignore_index=True)
    new_log.to_csv(log_csv, index=False)

    any_success = any(e["status"] == "SUCCESS" for e in log_entries)
    status_payload = {
        "last_attempt_utc": run_ts,
        "last_successful_refresh_utc": run_ts if any_success else (
            json.loads(status_json.read_text(encoding="utf-8")).get("last_successful_refresh_utc")
            if status_json.exists() else None
        ),
        "total_live_events_stored": int(len(all_fetched)),
        "sources": source_statuses,
        "note": "Historical dataset (2018-2024) is static; live events originate from USGS, NASA EONET v3, and GDACS.",
    }
    status_json.write_text(json.dumps(status_payload, indent=2), encoding="utf-8")
    return status_payload


if __name__ == "__main__":
    print(json.dumps(run_live_ingestion(), indent=2))

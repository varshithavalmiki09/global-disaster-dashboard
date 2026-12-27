// ============================================================================
// Power Query (M) — Direct Live Feeds (No API Key Required)
// Option A (Recommended): Connect to GitHub Actions auto-refreshed CSVs:
//   https://raw.githubusercontent.com/varshithavalmiki09/global-disaster-dashboard/main/data/live/fact_live_events.csv
// Option B (Direct API inside Power BI Desktop): Use the USGS GeoJSON query below.
// ============================================================================

// ---- Option A: fact_live_events (USGS + NASA EONET + GDACS deduplicated) ----
let
    LiveUrl = "https://raw.githubusercontent.com/varshithavalmiki09/global-disaster-dashboard/main/data/live/fact_live_events.csv",
    Source = Csv.Document(
        Web.Contents(LiveUrl),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"source", type text},
            {"source_event_id", type text},
            {"event_title", type text},
            {"disaster_type", type text},
            {"event_date", type date},
            {"latitude", type number},
            {"longitude", type number},
            {"magnitude_or_severity", type number},
            {"alert_level", type text},
            {"location_description", type text},
            {"source_url", type text},
            {"ingested_at_utc", type text}
        }
    )
in
    Typed

// ---- Option B: Direct USGS Earthquake Feed (GeoJSON -> Table) ----
let
    Source = Json.Document(
        Web.Contents("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minmagnitude=4.5&orderby=time&limit=250")
    ),
    Features = Source[features],
    ToTable = Table.FromList(Features, Splitter.SplitByNothing(), null, null, ExtraValues.Error),
    Expanded = Table.ExpandRecordColumn(ToTable, "Column1", {"id", "properties", "geometry"}, {"event_id", "properties", "geometry"}),
    Props = Table.ExpandRecordColumn(Expanded, "properties", {"title", "mag", "place", "time", "alert", "url"}, {"title", "magnitude", "place", "time_ms", "alert", "url"}),
    Geom = Table.ExpandRecordColumn(Props, "geometry", {"coordinates"}, {"coordinates"}),
    AddLon = Table.AddColumn(Geom, "longitude", each [coordinates]{0}, type number),
    AddLat = Table.AddColumn(AddLon, "latitude", each [coordinates]{1}, type number),
    AddDate = Table.AddColumn(AddLat, "event_datetime_utc", each #datetime(1970, 1, 1, 0, 0, 0) + #duration(0, 0, 0, [time_ms] / 1000), type datetime),
    Cleaned = Table.RemoveColumns(AddDate, {"coordinates", "time_ms"})
in
    Cleaned

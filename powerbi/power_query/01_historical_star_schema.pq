// ============================================================================
// Power Query (M) — Historical Star Schema Loader (Portable, No Local Paths)
// Create a Power Query Text Parameter named `BaseDataUrl` set to:
//   https://raw.githubusercontent.com/varshithavalmiki09/global-disaster-dashboard/main/data/processed/powerbi/
// (Or swap to a local folder path during offline development.)
// ============================================================================

// ---- Query 1: fact_disasters ----
let
    Source = Csv.Document(
        Web.Contents(BaseDataUrl & "fact_disasters.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"event_id", Int64.Type},
            {"date_key", Int64.Type},
            {"event_date", type date},
            {"country_id", Int64.Type},
            {"disaster_type_id", Int64.Type},
            {"severity_index", type number},
            {"severity_tier", type text},
            {"casualties", Int64.Type},
            {"economic_loss_usd", Currency.Type},
            {"response_time_hours", type number},
            {"aid_amount_usd", Currency.Type},
            {"aid_to_loss_ratio", type number},
            {"loss_per_casualty_usd", Currency.Type},
            {"response_efficiency_score", type number},
            {"efficiency_tier", type text},
            {"recovery_days", Int64.Type},
            {"recovery_tier", type text},
            {"raw_latitude", type number},
            {"raw_longitude", type number},
            {"lat_lon_valid_range", Int64.Type},
            {"coord_matches_country_bbox", Int64.Type},
            {"data_source", type text},
            {"is_synthetic_warning", Int64.Type}
        }
    )
in
    Typed

// ---- Query 2: dim_date ----
let
    Source = Csv.Document(
        Web.Contents(BaseDataUrl & "dim_date.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"date_key", Int64.Type},
            {"date", type date},
            {"year", Int64.Type},
            {"quarter", Int64.Type},
            {"year_quarter", type text},
            {"month", Int64.Type},
            {"month_name", type text},
            {"month_short", type text},
            {"year_month", type text},
            {"week_of_year", Int64.Type},
            {"day_of_month", Int64.Type},
            {"day_of_week", Int64.Type},
            {"day_name", type text},
            {"is_weekend", Int64.Type},
            {"season_nh", type text}
        }
    )
in
    Typed

// ---- Query 3: dim_country ----
let
    Source = Csv.Document(
        Web.Contents(BaseDataUrl & "dim_country.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"country_id", Int64.Type},
            {"country", type text},
            {"iso3", type text},
            {"continent", type text},
            {"region", type text},
            {"centroid_lat", type number},
            {"centroid_lon", type number}
        }
    )
in
    Typed

// ---- Query 4: dim_disaster_type ----
let
    Source = Csv.Document(
        Web.Contents(BaseDataUrl & "dim_disaster_type.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"disaster_type_id", Int64.Type},
            {"disaster_type", type text},
            {"category_group", type text},
            {"is_climate_related", Int64.Type}
        }
    )
in
    Typed

// ---- Query 5: data_quality_summary ----
let
    Source = Csv.Document(
        Web.Contents(BaseDataUrl & "data_quality_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Promoted

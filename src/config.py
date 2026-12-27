"""Project-wide configuration and reference metadata (portable relative paths)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Data paths
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_CSV = RAW_DIR / "global_disaster_response_2018_2024.csv"

PROCESSED_DIR = BASE_DIR / "data" / "processed"
POWERBI_DATA_DIR = PROCESSED_DIR / "powerbi"

LIVE_DIR = BASE_DIR / "data" / "live"
LIVE_EVENTS_CSV = LIVE_DIR / "fact_live_events.csv"
REFRESH_LOG_CSV = LIVE_DIR / "refresh_log.csv"
LIVE_STATUS_JSON = LIVE_DIR / "live_status.json"

DB_DIR = BASE_DIR / "data" / "database"
DB_PATH = DB_DIR / "global_disaster.db"

SQL_DIR = BASE_DIR / "sql"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

# Reference country dimension (ISO-3, Continent, Sub-region, Reference Capital/Country Centroid).
# Note: Centroids are explicitly kept separate from raw event coordinates and are used ONLY
# for country-level aggregation maps because raw event lat/lon values do not fall inside
# their labeled countries' geographic bounds.
COUNTRY_REF = {
    "Australia":     {"iso3": "AUS", "continent": "Oceania",       "region": "Australia & NZ",     "centroid_lat": -25.2744, "centroid_lon": 133.7751, "lat_min": -44.0, "lat_max": -10.0, "lon_min": 112.0, "lon_max": 154.0},
    "Bangladesh":    {"iso3": "BGD", "continent": "Asia",          "region": "South Asia",         "centroid_lat": 23.6850,  "centroid_lon": 90.3563,  "lat_min": 20.5,  "lat_max": 26.7,  "lon_min": 88.0,  "lon_max": 92.8},
    "Brazil":        {"iso3": "BRA", "continent": "South America", "region": "South America",      "centroid_lat": -14.2350, "centroid_lon": -51.9253, "lat_min": -34.0, "lat_max": 5.5,   "lon_min": -74.0, "lon_max": -34.5},
    "Canada":        {"iso3": "CAN", "continent": "North America", "region": "Northern America",   "centroid_lat": 56.1304,  "centroid_lon": -106.3468,"lat_min": 41.5,  "lat_max": 83.2,  "lon_min": -141.0,"lon_max": -52.5},
    "Chile":         {"iso3": "CHL", "continent": "South America", "region": "South America",      "centroid_lat": -35.6751, "centroid_lon": -71.5430, "lat_min": -56.0, "lat_max": -17.5, "lon_min": -76.0, "lon_max": -66.5},
    "China":         {"iso3": "CHN", "continent": "Asia",          "region": "East Asia",          "centroid_lat": 35.8617,  "centroid_lon": 104.1954, "lat_min": 18.0,  "lat_max": 53.6,  "lon_min": 73.5,  "lon_max": 135.1},
    "France":        {"iso3": "FRA", "continent": "Europe",        "region": "Western Europe",     "centroid_lat": 46.2276,  "centroid_lon": 2.2137,   "lat_min": 41.2,  "lat_max": 51.2,  "lon_min": -5.2,  "lon_max": 9.6},
    "Germany":       {"iso3": "DEU", "continent": "Europe",        "region": "Western Europe",     "centroid_lat": 51.1657,  "centroid_lon": 10.4515,  "lat_min": 47.2,  "lat_max": 55.1,  "lon_min": 5.8,   "lon_max": 15.1},
    "Greece":        {"iso3": "GRC", "continent": "Europe",        "region": "Southern Europe",    "centroid_lat": 39.0742,  "centroid_lon": 21.8243,  "lat_min": 34.8,  "lat_max": 41.8,  "lon_min": 19.3,  "lon_max": 29.7},
    "India":         {"iso3": "IND", "continent": "Asia",          "region": "South Asia",         "centroid_lat": 20.5937,  "centroid_lon": 78.9629,  "lat_min": 6.5,   "lat_max": 35.7,  "lon_min": 68.0,  "lon_max": 97.5},
    "Indonesia":     {"iso3": "IDN", "continent": "Asia",          "region": "Southeast Asia",     "centroid_lat": -0.7893,  "centroid_lon": 113.9213, "lat_min": -11.0, "lat_max": 6.1,   "lon_min": 95.0,  "lon_max": 141.0},
    "Italy":         {"iso3": "ITA", "continent": "Europe",        "region": "Southern Europe",    "centroid_lat": 41.8719,  "centroid_lon": 12.5674,  "lat_min": 35.5,  "lat_max": 47.1,  "lon_min": 6.6,   "lon_max": 18.6},
    "Japan":         {"iso3": "JPN", "continent": "Asia",          "region": "East Asia",          "centroid_lat": 36.2048,  "centroid_lon": 138.2529, "lat_min": 24.0,  "lat_max": 45.6,  "lon_min": 122.9, "lon_max": 154.0},
    "Mexico":        {"iso3": "MEX", "continent": "North America", "region": "Central America",    "centroid_lat": 23.6345,  "centroid_lon": -102.5528,"lat_min": 14.5,  "lat_max": 32.8,  "lon_min": -118.4,"lon_max": -86.7},
    "Nigeria":       {"iso3": "NGA", "continent": "Africa",        "region": "Western Africa",     "centroid_lat": 9.0820,   "centroid_lon": 8.6753,   "lat_min": 4.2,   "lat_max": 13.9,  "lon_min": 2.6,   "lon_max": 14.7},
    "Philippines":   {"iso3": "PHL", "continent": "Asia",          "region": "Southeast Asia",     "centroid_lat": 12.8797,  "centroid_lon": 121.7740, "lat_min": 4.5,   "lat_max": 21.2,  "lon_min": 116.9, "lon_max": 126.7},
    "South Africa":  {"iso3": "ZAF", "continent": "Africa",        "region": "Southern Africa",    "centroid_lat": -30.5595, "centroid_lon": 22.9375,  "lat_min": -34.9, "lat_max": -22.1, "lon_min": 16.4,  "lon_max": 32.9},
    "Spain":         {"iso3": "ESP", "continent": "Europe",        "region": "Southern Europe",    "centroid_lat": 40.4637,  "centroid_lon": -3.7492,  "lat_min": 35.9,  "lat_max": 43.8,  "lon_min": -9.4,  "lon_max": 4.4},
    "Turkey":        {"iso3": "TUR", "continent": "Asia",          "region": "Western Asia",       "centroid_lat": 38.9637,  "centroid_lon": 35.2433,  "lat_min": 35.8,  "lat_max": 42.2,  "lon_min": 25.6,  "lon_max": 44.9},
    "United States": {"iso3": "USA", "continent": "North America", "region": "Northern America",   "centroid_lat": 37.0902,  "centroid_lon": -95.7129, "lat_min": 18.9,  "lat_max": 71.5,  "lon_min": -179.9,"lon_max": -66.9},
}

# EM-DAT aligned disaster category taxonomy
DISASTER_TAXONOMY = {
    "Earthquake":        {"category_group": "Geophysical",    "is_climate_related": 0},
    "Volcanic Eruption": {"category_group": "Geophysical",    "is_climate_related": 0},
    "Landslide":         {"category_group": "Geophysical",    "is_climate_related": 0},
    "Flood":             {"category_group": "Hydrological",   "is_climate_related": 1},
    "Storm Surge":       {"category_group": "Hydrological",   "is_climate_related": 1},
    "Hurricane":         {"category_group": "Meteorological", "is_climate_related": 1},
    "Tornado":           {"category_group": "Meteorological", "is_climate_related": 1},
    "Extreme Heat":      {"category_group": "Meteorological", "is_climate_related": 1},
    "Drought":           {"category_group": "Climatological", "is_climate_related": 1},
    "Wildfire":          {"category_group": "Climatological", "is_climate_related": 1},
}

# Live official APIs (public, no API key required)
USGS_API_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query"
    "?format=geojson&minmagnitude=4.5&orderby=time&limit=250"
)
NASA_EONET_URL = "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=200"
GDACS_RSS_URL = "https://www.gdacs.org/xml/rss.xml"

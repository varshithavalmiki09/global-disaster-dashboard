# Yearly Disaster Summary Report — 2024

**Reporting Period:** 2024-01-01 to 2024-12-31 (Historical Portfolio Dataset)  
**Comparison Baseline:** Full Year 2023  
**Source Database:** `data/database/global_disaster.db`

## Executive Summary

| KPI | 2024 | 2023 | YoY Change |
| --- | --- | --- | --- |
| Total Recorded Disasters | 7,086 | 7,139 | -0.74% |
| Total Casualties | 715,498 | 716,902 | -0.20% |
| Total Economic Loss | $36,052,085,273.21 | $36,261,206,966.14 | -0.58% |
| Total Aid Disbursed | $1,787,053,103.83 | $1,770,330,710.32 | — |
| Aid-to-Loss Coverage | 4.96% | 4.88% | — |
| Avg. Response Efficiency | 87.59 | 87.68 | — |
| Avg. Recovery Days | 49.85 | 49.66 | — |

## Top 10 Affected Countries (2024 Economic Loss)

| country | continent | events | casualties | economic_loss_usd | aid_amount_usd | avg_efficiency | avg_recovery_days |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Germany | Europe | 378 | 40152 | $2,044,622,935 | $98,690,551 | 87.73 | 51.11 |
| Nigeria | Africa | 384 | 39221 | $2,005,341,962 | $97,841,702 | 87.5 | 49.48 |
| France | Europe | 358 | 39026 | $1,869,397,970 | $92,560,957 | 87.86 | 51.29 |
| Brazil | South America | 337 | 33469 | $1,859,232,233 | $88,127,533 | 88.67 | 51.35 |
| Philippines | Asia | 358 | 35257 | $1,856,024,299 | $94,634,582 | 87.63 | 50.76 |
| Bangladesh | Asia | 354 | 36730 | $1,855,918,667 | $87,783,031 | 88.88 | 50.71 |
| China | Asia | 361 | 36052 | $1,851,869,767 | $91,558,399 | 87.25 | 49.42 |
| Italy | Europe | 350 | 36752 | $1,833,389,603 | $90,425,808 | 88.82 | 50.76 |
| Greece | Europe | 358 | 36765 | $1,818,513,200 | $92,517,292 | 87.6 | 51.04 |
| United States | North America | 358 | 35140 | $1,807,797,468 | $90,200,439 | 86.84 | 49.22 |

## Disaster Type Breakdown (2024)

| disaster_type | category_group | events | casualties | economic_loss_usd | avg_severity | avg_recovery_days |
| --- | --- | --- | --- | --- | --- | --- |
| Earthquake | Geophysical | 753 | 77426 | $3,833,300,400 | 5.01 | 49.24 |
| Storm Surge | Hydrological | 740 | 73430 | $3,786,309,315 | 4.97 | 49.44 |
| Tornado | Meteorological | 712 | 72732 | $3,699,077,007 | 5.01 | 49.9 |
| Drought | Climatological | 719 | 72261 | $3,684,228,690 | 5.02 | 49.66 |
| Flood | Hydrological | 702 | 71780 | $3,652,018,081 | 5.05 | 50.12 |
| Landslide | Geophysical | 725 | 72961 | $3,598,079,465 | 5.01 | 49.43 |
| Hurricane | Meteorological | 723 | 71424 | $3,580,640,931 | 4.95 | 49.08 |
| Extreme Heat | Meteorological | 676 | 68892 | $3,457,748,328 | 5.13 | 50.86 |
| Wildfire | Climatological | 685 | 68449 | $3,446,729,600 | 5.07 | 50.45 |
| Volcanic Eruption | Geophysical | 651 | 66143 | $3,313,953,457 | 5.13 | 50.55 |

## Important Data-Quality Warnings

1. **Raw Coordinate Mismatch (WARNING):** 49,047 / 50,000 rows (98.09%) have raw `latitude`/`longitude` values outside their labeled country bounding box. All maps separate historical country reference centroids from verified live API coordinates (USGS, NASA EONET v3, GDACS).
2. **Statistical Uniformity (WARNING):** Chi-square tests confirm near-uniform event distribution across years, countries, disaster types, and day-adjusted months — indicating simulated data rather than empirical EM-DAT/CRED records.
3. **Real-Time Separation:** The live feed table (`data/live/fact_live_events.csv`, 587 events stored) is strictly separated from historical 2018–2024 aggregates.

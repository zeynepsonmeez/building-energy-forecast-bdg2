-- Site weather on a complete hourly grid, with short gaps forward-filled.
-- Forward fill only looks backwards in time (last observed value within the
-- previous N hours), so no future weather leaks into an hour.
-- Inputs: weather_raw, meters_long; {ffill_hours} is filled in from configs/config.yaml

CREATE OR REPLACE TABLE weather_grid AS
WITH grid AS (
    SELECT s.site_id, t.timestamp
    FROM (SELECT DISTINCT site_id FROM weather_raw) s
    CROSS JOIN (SELECT DISTINCT timestamp FROM meters_long) t
),
joined AS (
    SELECT g.site_id, g.timestamp,
           w.airTemperature, w.dewTemperature, w.windSpeed, w.cloudCoverage
    FROM grid g
    LEFT JOIN weather_raw w USING (site_id, timestamp)
)
SELECT
    site_id,
    timestamp,
    last_value(airTemperature IGNORE NULLS) OVER past AS air_temp_c,
    last_value(dewTemperature IGNORE NULLS) OVER past AS dew_temp_c,
    last_value(windSpeed IGNORE NULLS) OVER past AS wind_speed_ms,
    last_value(cloudCoverage IGNORE NULLS) OVER past AS cloud_cover_oktas
FROM joined
WINDOW past AS (PARTITION BY site_id ORDER BY timestamp
                ROWS BETWEEN {ffill_hours} PRECEDING AND CURRENT ROW);

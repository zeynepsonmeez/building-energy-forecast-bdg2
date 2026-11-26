-- Final modelling table: one row per building and hour.
-- Meters join building metadata on building_id and weather on site_id + local timestamp;
-- calendar fields are derived from the timestamp (all sites are in the northern hemisphere).
-- Inputs: meters_long, metadata_raw, weather_grid

CREATE OR REPLACE TABLE hourly AS
SELECT
    m.building_id,
    b.site_id,
    b.primaryspaceusage AS space_usage,
    b.sqm AS floor_area_m2,
    m.timestamp,
    m.kwh_raw,
    m.kwh,
    w.air_temp_c,
    w.dew_temp_c,
    w.wind_speed_ms,
    w.cloud_cover_oktas,
    hour(m.timestamp) AS hour,
    isodow(m.timestamp) AS day_of_week, -- 1 = Monday ... 7 = Sunday
    month(m.timestamp) AS month,
    isodow(m.timestamp) >= 6 AS is_weekend,
    CASE
        WHEN month(m.timestamp) IN (12, 1, 2) THEN 'winter'
        WHEN month(m.timestamp) IN (3, 4, 5) THEN 'spring'
        WHEN month(m.timestamp) IN (6, 7, 8) THEN 'summer'
        ELSE 'autumn'
    END AS season
FROM meters_long m
JOIN metadata_raw b USING (building_id)
LEFT JOIN weather_grid w ON w.site_id = b.site_id AND w.timestamp = m.timestamp
ORDER BY m.building_id, m.timestamp;

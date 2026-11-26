-- Wide meter tables (one column per building) -> long format (building_id, timestamp, kwh).
-- INCLUDE NULLS keeps missing and cleaned-out hours, so every building keeps a full hourly grid
-- (the default UNPIVOT silently drops them, which would break lag features later).
-- Inputs (registered from Python): meters_raw_wide, meters_clean_wide

CREATE OR REPLACE TABLE meters_long AS
WITH raw AS (
    SELECT * FROM meters_raw_wide
    UNPIVOT INCLUDE NULLS (kwh_raw FOR building_id IN (COLUMNS(* EXCLUDE (timestamp))))
),
cleaned AS (
    SELECT * FROM meters_clean_wide
    UNPIVOT INCLUDE NULLS (kwh FOR building_id IN (COLUMNS(* EXCLUDE (timestamp))))
)
SELECT building_id, timestamp, CAST(raw.kwh_raw AS DOUBLE) AS kwh_raw, CAST(cleaned.kwh AS DOUBLE) AS kwh
FROM raw
JOIN cleaned USING (building_id, timestamp);

-- Bonus · gold_anomaly_watchlist in one statement
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.raw_customers
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
CREATE OR REPLACE TABLE <CATALOG>.<SCHEMA>.gold_anomaly_watchlist AS
SELECT customer_id, first_name, last_name, region, city, meter_type, anomaly_type
FROM <CATALOG>.<SCHEMA>.raw_customers
WHERE anomaly_flag

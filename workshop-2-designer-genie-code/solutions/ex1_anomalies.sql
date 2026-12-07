-- Ex1 · The seed: customers flagged as anomalies
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.raw_customers
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT anomaly_type, COUNT(*) AS customers
FROM <CATALOG>.<SCHEMA>.raw_customers
WHERE anomaly_flag
GROUP BY anomaly_type
ORDER BY customers DESC

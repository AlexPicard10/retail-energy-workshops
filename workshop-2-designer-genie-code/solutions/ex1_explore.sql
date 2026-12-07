-- Ex1 · Row counts of the 5 bronze tables
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.raw_customers, <CATALOG>.<SCHEMA>.raw_consumption, <CATALOG>.<SCHEMA>.raw_billing, <CATALOG>.<SCHEMA>.raw_tariff_plans, <CATALOG>.<SCHEMA>.raw_customer_interactions
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT 'raw_customers' AS table_name, COUNT(*) AS row_count FROM <CATALOG>.<SCHEMA>.raw_customers
UNION ALL SELECT 'raw_consumption', COUNT(*) FROM <CATALOG>.<SCHEMA>.raw_consumption
UNION ALL SELECT 'raw_billing', COUNT(*) FROM <CATALOG>.<SCHEMA>.raw_billing
UNION ALL SELECT 'raw_tariff_plans', COUNT(*) FROM <CATALOG>.<SCHEMA>.raw_tariff_plans
UNION ALL SELECT 'raw_customer_interactions', COUNT(*) FROM <CATALOG>.<SCHEMA>.raw_customer_interactions

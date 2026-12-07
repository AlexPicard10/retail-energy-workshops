-- Ex2 · customer_tariff
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators customers, tariffs_flagged (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT c.customer_id, c.first_name, c.last_name, c.region,
       c.tariff_plan_id AS plan_id,
       t.name AS plan_name, t.plan_type, t.peak_rate_eur_kwh, t.off_peak_rate_eur_kwh, t.is_flat_tariff
FROM customers c
LEFT JOIN tariffs_flagged t ON t.plan_id = c.tariff_plan_id

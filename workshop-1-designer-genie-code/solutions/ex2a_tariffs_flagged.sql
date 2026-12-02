-- Ex2 · tariffs_flagged
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators tariff_plans (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT *,
       abs(peak_rate_eur_kwh - off_peak_rate_eur_kwh) < 0.02 AS is_flat_tariff
FROM tariff_plans

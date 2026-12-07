-- Graduation · variant: latest interaction is a billing dispute
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.gold_customer_classifications, <CATALOG>.<SCHEMA>.gold_customer_energy_profile, <CATALOG>.<SCHEMA>.gold_customer_topics
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT COUNT(*) AS at_risk_customers,
       ROUND(SUM(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh), 0) AS revenue_at_stake_eur
FROM <CATALOG>.<SCHEMA>.gold_customer_classifications c
JOIN <CATALOG>.<SCHEMA>.gold_customer_energy_profile p ON p.customer_id = c.customer_id
JOIN <CATALOG>.<SCHEMA>.gold_customer_topics t ON t.customer_id = c.customer_id
WHERE c.consumption_profile = 'Peak Heavy' AND c.is_flat_tariff AND t.topic = 'billing dispute'

-- Graduation · the call list, highest revenue first
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.gold_customer_classifications, <CATALOG>.<SCHEMA>.gold_customer_energy_profile, <CATALOG>.<SCHEMA>.raw_customer_interactions, <CATALOG>.<SCHEMA>.silver_message_topics
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
WITH disputers AS (
  SELECT DISTINCT i.customer_id
  FROM <CATALOG>.<SCHEMA>.raw_customer_interactions i
  JOIN <CATALOG>.<SCHEMA>.silver_message_topics t ON t.raw_message = i.raw_message
  WHERE t.topic = 'billing dispute'
)
SELECT p.customer_id, p.first_name, p.last_name, p.region, p.plan_name,
       ROUND(p.avg_daily_kwh, 1) AS avg_daily_kwh,
       ROUND(p.payment_reliability_pct, 0) AS payment_reliability_pct,
       ROUND(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh, 0) AS annual_revenue_at_stake_eur
FROM <CATALOG>.<SCHEMA>.gold_customer_classifications c
JOIN <CATALOG>.<SCHEMA>.gold_customer_energy_profile p ON p.customer_id = c.customer_id
JOIN disputers d ON d.customer_id = c.customer_id
WHERE c.consumption_profile = 'Peak Heavy' AND c.is_flat_tariff
ORDER BY annual_revenue_at_stake_eur DESC

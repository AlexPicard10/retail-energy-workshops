-- Bonus · retention_list on the canvas
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators interactions, message_topics, profile_final (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
WITH disputers AS (
  SELECT DISTINCT i.customer_id
  FROM interactions i
  JOIN message_topics t ON t.raw_message = i.raw_message
  WHERE t.topic = 'billing dispute'
)
SELECT p.customer_id, p.first_name, p.last_name, p.region, p.plan_name,
       p.avg_daily_kwh, p.peak_consumption_pct, p.payment_reliability_pct,
       ROUND(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh, 0) AS annual_revenue_at_stake_eur
FROM profile_final p
JOIN disputers d ON d.customer_id = p.customer_id
WHERE p.peak_consumption_pct >= 75 AND p.is_flat_tariff
ORDER BY annual_revenue_at_stake_eur DESC

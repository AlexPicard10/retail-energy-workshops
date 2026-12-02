-- Ex2 · profile_final
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators customer_tariff, consumption, billing (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
WITH consumption_agg AS (
  SELECT customer_id,
         AVG(kwh_consumed) AS avg_daily_kwh,
         AVG(CASE WHEN dayofweek(timestamp) IN (1, 7) THEN kwh_consumed END)
           / AVG(CASE WHEN dayofweek(timestamp) NOT IN (1, 7) THEN kwh_consumed END) AS weekend_ratio,
         AVG(CASE WHEN month(timestamp) IN (11, 12, 1, 2) THEN kwh_consumed END)
           / AVG(CASE WHEN month(timestamp) IN (6, 7, 8) THEN kwh_consumed END) AS seasonal_ratio,
         AVG(CASE WHEN month(timestamp) >= 7 THEN kwh_consumed END)
           - AVG(CASE WHEN month(timestamp) <= 6 THEN kwh_consumed END) AS consumption_trend
  FROM consumption
  GROUP BY customer_id
),
billing_agg AS (
  SELECT customer_id,
         100 * SUM(peak_kwh) / SUM(kwh_billed) AS peak_consumption_pct,
         100 * COUNT_IF(payment_status = 'paid') / COUNT(*) AS payment_reliability_pct
  FROM billing
  GROUP BY customer_id
)
SELECT ct.customer_id, ct.first_name, ct.last_name, ct.region,
       c.avg_daily_kwh, b.peak_consumption_pct, c.weekend_ratio, c.seasonal_ratio,
       c.consumption_trend, b.payment_reliability_pct,
       ct.plan_id, ct.plan_name, ct.plan_type, ct.peak_rate_eur_kwh, ct.off_peak_rate_eur_kwh, ct.is_flat_tariff
FROM customer_tariff ct
LEFT JOIN consumption_agg c ON c.customer_id = ct.customer_id
LEFT JOIN billing_agg b ON b.customer_id = ct.customer_id

-- Ex2 · the whole profile in one statement
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.raw_customers, <CATALOG>.<SCHEMA>.raw_tariff_plans, <CATALOG>.<SCHEMA>.raw_consumption, <CATALOG>.<SCHEMA>.raw_billing
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
CREATE OR REPLACE TABLE <CATALOG>.<SCHEMA>.gold_customer_energy_profile AS
WITH customer_tariff AS (
  SELECT c.customer_id, c.first_name, c.last_name, c.region,
         c.tariff_plan_id AS plan_id,
         t.name AS plan_name, t.plan_type, t.peak_rate_eur_kwh, t.off_peak_rate_eur_kwh,
         abs(t.peak_rate_eur_kwh - t.off_peak_rate_eur_kwh) < 0.02 AS is_flat_tariff
  FROM <CATALOG>.<SCHEMA>.raw_customers c
  LEFT JOIN <CATALOG>.<SCHEMA>.raw_tariff_plans t ON t.plan_id = c.tariff_plan_id
),
consumption_agg AS (
  SELECT customer_id,
         AVG(kwh_consumed) AS avg_daily_kwh,
         AVG(CASE WHEN dayofweek(timestamp) IN (1, 7) THEN kwh_consumed END)
           / AVG(CASE WHEN dayofweek(timestamp) NOT IN (1, 7) THEN kwh_consumed END) AS weekend_ratio,
         AVG(CASE WHEN month(timestamp) IN (11, 12, 1, 2) THEN kwh_consumed END)
           / AVG(CASE WHEN month(timestamp) IN (6, 7, 8) THEN kwh_consumed END) AS seasonal_ratio,
         AVG(CASE WHEN month(timestamp) >= 7 THEN kwh_consumed END)
           - AVG(CASE WHEN month(timestamp) <= 6 THEN kwh_consumed END) AS consumption_trend
  FROM <CATALOG>.<SCHEMA>.raw_consumption
  GROUP BY customer_id
),
billing_agg AS (
  SELECT customer_id,
         100 * SUM(peak_kwh) / SUM(kwh_billed) AS peak_consumption_pct,
         100 * COUNT_IF(payment_status = 'paid') / COUNT(*) AS payment_reliability_pct
  FROM <CATALOG>.<SCHEMA>.raw_billing
  GROUP BY customer_id
)
SELECT ct.customer_id, ct.first_name, ct.last_name, ct.region,
       c.avg_daily_kwh, b.peak_consumption_pct, c.weekend_ratio, c.seasonal_ratio,
       c.consumption_trend, b.payment_reliability_pct,
       ct.plan_id, ct.plan_name, ct.plan_type, ct.peak_rate_eur_kwh, ct.off_peak_rate_eur_kwh, ct.is_flat_tariff
FROM customer_tariff ct
LEFT JOIN consumption_agg c ON c.customer_id = ct.customer_id
LEFT JOIN billing_agg b ON b.customer_id = ct.customer_id

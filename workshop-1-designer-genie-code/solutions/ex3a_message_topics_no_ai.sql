-- Ex3 · message_topics without AI Functions (facilitator call)
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators interactions (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
-- Only if AI Functions are unavailable: maps the source system's category to the 5 labels
-- (same map as setup/01_fast_forward_to_w2 with topic_mode = deterministic).
SELECT DISTINCT raw_message,
       CASE
         WHEN interaction.category = 'billing_dispute' THEN 'billing dispute'
         WHEN interaction.category IN ('outage', 'voltage_quality') THEN 'service outage'
         WHEN interaction.category IN ('tariff_change', 'contract_info', 'consumption_question') THEN 'tariff inquiry'
         WHEN interaction.category IN ('meter_issue', 'meter_installation', 'estimated_reading') THEN 'meter issue'
         ELSE 'general feedback'
       END AS topic
FROM interactions

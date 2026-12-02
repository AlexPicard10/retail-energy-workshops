-- Ex3 · topics_final (latest interaction + topic)
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators interactions, message_topics (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
WITH latest_interaction AS (
  SELECT customer_id, raw_message, interaction_date,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY interaction_date DESC) AS rn
  FROM interactions
)
SELECT l.customer_id, l.raw_message,
       CAST(l.interaction_date AS TIMESTAMP) AS last_interaction_date,
       t.topic
FROM latest_interaction l
JOIN message_topics t ON t.raw_message = l.raw_message
WHERE l.rn = 1

-- Ex3 · gold_customer_topics in one statement (after silver_message_topics)
-- Where: run in the SQL editor
-- Reads: <CATALOG>.<SCHEMA>.raw_customer_interactions, <CATALOG>.<SCHEMA>.silver_message_topics
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
CREATE OR REPLACE TABLE <CATALOG>.<SCHEMA>.gold_customer_topics AS
WITH latest_interaction AS (
  SELECT customer_id, raw_message, interaction_date,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY interaction_date DESC) AS rn
  FROM <CATALOG>.<SCHEMA>.raw_customer_interactions
)
SELECT l.customer_id, l.raw_message,
       CAST(l.interaction_date AS TIMESTAMP) AS last_interaction_date,
       t.topic
FROM latest_interaction l
JOIN <CATALOG>.<SCHEMA>.silver_message_topics t ON t.raw_message = l.raw_message
WHERE l.rn = 1

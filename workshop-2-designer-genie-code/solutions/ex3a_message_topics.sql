-- Ex3 · message_topics (Unique + AI Function)
-- Where: paste into a SQL operator on the energy_customer_360 canvas
-- Reads: the upstream operators interactions (by name)
-- Tokens: replace <CATALOG> and <SCHEMA> with yours (the workshop app shows this SQL already substituted).
-- Status: validated on the shipped data (2026-12-02)
-- Generated from app/src/content/workshop1.ts (`solutions`). Edit it there, not here.
SELECT raw_message,
       ai_classify(raw_message, '{"billing dispute":"The customer contests the amount of a bill: too high, wrong amount, charged twice, disputes the bill. Not about estimated readings.","service outage":"Loss or poor quality of supply: power cut, no electricity, micro-outages, surges, flickering.","tariff inquiry":"A question with no complaint about offers, tariffs, contracts, moving home, subscribed power, explaining a bill or consumption.","meter issue":"Meter problems: faulty or beeping meter, display error, Linky installation, and any complaint about an estimated reading or a reading not taken.","general feedback":"Opinions with no request: satisfaction, praise, app feedback, green energy, service reviews."}', MAP('version', '2.1')):response[0].value::string AS topic
FROM (SELECT DISTINCT raw_message FROM interactions)

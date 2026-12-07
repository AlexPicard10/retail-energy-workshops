# Workshop 2 · Solutions and fallbacks

Use these when a step does not work, or when you fall behind. The workshop App shows the same SQL under each
exercise, with your catalog and schema already filled in. Here, replace `<CATALOG>` and `<SCHEMA>` yourself.

This folder is part of your Git folder, which is read-only course material. To change a file, copy it to your home
folder first.

## Two kinds of SQL

- **Designer SQL operator.** Add a **SQL** operator on the `energy_customer_360` canvas, connect the operators it
  reads, and paste the file. It refers to upstream operators by their names (`customers`, `customer_tariff`,
  `interactions`…), so keep the operator names of the exercise.
- **SQL editor.** Run the file in the SQL editor. It reads the `raw_*` tables of your schema and writes the step's
  table directly, without Designer.

## Files

| Step | Designer SQL operator | SQL editor |
|---|---|---|
| Ex1 · Sources | (use the `raw_*` tables as Sources) | `ex1_explore.sql`, `ex1_anomalies.sql` (read only) |
| Ex2 · Customer energy profile | `ex2a_tariffs_flagged.sql` → `ex2b_customer_tariff.sql` → `ex2c_profile_final.sql` | `ex2_gold_customer_energy_profile.sql` |
| Ex3 · Topics, branch A | `ex3a_message_topics.sql` (or `ex3a_message_topics_no_ai.sql` without AI Functions) | `ex3_silver_message_topics.sql` |
| Ex3 · Topics, branch B | `ex3b_topics_final.sql` | `ex3_gold_customer_topics.sql` (after `silver_message_topics`) |
| Ex4 · Train the model | | notebook `ex4_train_consumption_classifier` (widgets `catalog`, `schema`; Run all) |
| Ex5 · Inference pipeline | | `ex5_classification_pipeline.py`: copy it to your home folder and use it as the pipeline source (instructions at the top of the file) |
| Graduation | | `ex7_retention_list.sql`, `ex7_call_list.sql`, `ex7_retention_list_latest_only.sql` (read only) |
| Bonus · retention list | `bonus_retention_list_canvas.sql` | `bonus_gold_retention_list.sql` |
| Bonus · anomaly watchlist | | `bonus_gold_anomaly_watchlist.sql` |

The SQL editor files that write a table use `CREATE OR REPLACE`, so running them twice is safe. They only write in
your own schema.

## Maintainers

The `.sql` files are generated from `app/src/content/workshop1.ts` (the `solutions` list), so the App and this
folder always show the same SQL. Edit them there, then regenerate. Each file's header says whether it was validated
against a reference schema.

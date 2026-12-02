# Workshop 2: Metric Views, AI/BI and Genie (start here)

Workshop 2 builds on the tables and the model that Workshop 1 produces. You can play it **after Workshop 1** or
**on its own**: a fast-forward notebook builds the same outputs in about 4 minutes. Either way, finish this page
with `setup/02_validate_contract` showing no ❌. Then your schema satisfies [`DATA_CONTRACT.md`](../DATA_CONTRACT.md),
and the Workshop 2 exercises will run on it.

Placeholders: `<CATALOG>` is the workshop catalog (default `retail_energy_workshops`), `<SCHEMA>` is your schema
(default `energy_<your login>`, for example `energy_ab1234`). The notebooks fill both in as widgets for you.

## Before you start

- You can open the workspace and attach a notebook to **Serverless**.
- You have the repo as a **Git folder** in your home: **+ New → More → Git folder**, paste the repo URL. This gives you
  `/Workspace/Users/<you>/retail-energy-workshops/`. If you already cloned it for Workshop 1, click **Pull**.
- You can use the workshop catalog (`USE CATALOG` + `CREATE SCHEMA`). The facilitator sets this up. If the first
  notebook says the catalog is not visible, ask them.

## Pick your entry path

| You… | Path | Time |
|---|---|---|
| finished Workshop 1 in your schema | **A · validate** | ≈ 2 min |
| did not do Workshop 1, or want a clean start | **B · load + fast-forward** | ≈ 6 min |
| are in a room where the facilitator prepared a shared schema | **Room option**: read-only, nothing to run | 0 min |

### A · After Workshop 1: validate

1. Open `setup/02_validate_contract` in your Git folder, keep the default widgets (or set the catalog and schema
   you used in Workshop 1), then **Run all**.
2. Read the table at the end:
   - **✅** the object is as the contract requires.
   - **⚠️** allowed, but worth a look. Examples: an extra column, `last_interaction_date` stored as a `DATE`,
     "Peak Heavy" far from ≈ 4,468 customers.
   - **❌** Workshop 2 cannot rely on this object yet. The `detail` column says what is wrong and which Workshop 1
     exercise produces it.
3. Fix the ❌ rows in Workshop 1 (or with the SQL fallbacks in `workshop-1-designer-genie-code/solutions/`), then
   re-run the validator.

Out of time? Run `setup/01_fast_forward_to_w2` on the same schema (path B, step 3). It **replaces** your
Workshop 1 tables and registers a new model version with the alias `champion`. Your Designer file and your
pipeline are not touched.

### B · Fresh start: load + fast-forward

1. Open `setup/00_load_raw_data`, keep `mode = load`, then **Run all** (≈ 2 min). It creates your schema, the
   `raw_data` volume (one subfolder per file) and the 5 `raw_*` tables. It stops early if the schema name already
   belongs to someone else. In that case, pick another name in the `schema` widget and use it in every notebook.
2. Check that the last cell says **✅ Ready**.
3. Open `setup/01_fast_forward_to_w2`, same catalog and schema, `topic_mode = ai`, then **Run all** (≈ 4 min). The
   first cells install MLflow (about a minute). Then it builds every Workshop 1 output: the energy profile, the
   message topics (`ai_classify` on the 80 distinct messages), the latest topic per customer, a K-Means model
   registered in Unity Catalog, and the classifications.
4. Its last cell runs `02_validate_contract` and fails if any check is ❌. No error means you are ready.

If `ai_classify` is unavailable or rate-limited (the notebook retries for about 5 minutes), re-run step 3 with
`topic_mode = deterministic`. It maps each message's `interaction.category` to one of the 5 topic labels: same
tables, no AI call.

### Room option: one shared, read-only schema

For a room where attendees should not wait on setup, the facilitator fast-forwards **once** into a schema they
own, `energy_room`, and grants read access. Attendees read from it and create their Workshop 2 objects (metric
views, dashboards, Genie agents) in **their own** schema. They never write to `energy_room`.

Facilitator, before the session:

1. Run `setup/00_load_raw_data` with `schema = energy_room` (mode `load`), then `setup/01_fast_forward_to_w2` with
   `schema = energy_room`. All checks should be ✅.
2. Grant read access to `account users`, the group the catalog grant uses:

   ```sql
   GRANT USE SCHEMA, SELECT, EXECUTE, READ VOLUME ON SCHEMA <CATALOG>.energy_room TO `account users`;
   ```

   `SELECT` covers the tables, `EXECUTE` the model, `READ VOLUME` the raw files.
3. Tell attendees to set `<SCHEMA>` to `energy_room` wherever a Workshop 2 step **reads** data, and to keep their own
   schema for everything they **create**. If they only want to check the room schema, attendees can run
   `02_validate_contract` with `schema = energy_room`. It only reads.

## What Workshop 2 can rely on

All objects are in `<CATALOG>.<SCHEMA>`. Row counts are exact for the shipped data. Full column lists and rules:
[`DATA_CONTRACT.md`](../DATA_CONTRACT.md).

| Object | Rows | Grain and key columns |
|---|---|---|
| `raw_customers` | 10,000 | one row per customer: `customer_id`, `first_name`, `last_name`, `region`, `tariff_plan_id`, `signup_date`, `anomaly_flag`, `churn_risk_score`… |
| `raw_consumption` | 3,650,000 | one daily reading per customer, calendar year 2025: `customer_id`, `timestamp`, `kwh_consumed` |
| `raw_billing` | 120,000 | one bill per customer per month: `billing_period`, `kwh_billed`, `peak_kwh`, `amount_eur`, `payment_status` |
| `raw_tariff_plans` | 11 | `plan_id`, `name`, `peak_rate_eur_kwh`, `off_peak_rate_eur_kwh`, `plan_type` |
| `raw_customer_interactions` | 30,000 | one contact: `customer_id`, `interaction_date`, `channel`, `raw_message`, structs `interaction`, `sentiment`, `details` |
| `gold_customer_energy_profile` | 10,000 | one row per customer: 6 metrics (`avg_daily_kwh`, `peak_consumption_pct` 0–100, `weekend_ratio`, `seasonal_ratio`, `consumption_trend`, `payment_reliability_pct` 0–100), tariff columns, `is_flat_tariff` (1,006 customers) |
| `silver_message_topics` | 80 | one row per distinct `raw_message` → `topic` (7 messages are `billing dispute`) |
| `gold_customer_topics` | 9,250 | each contacted customer's **latest** interaction: `raw_message`, `last_interaction_date`, `topic` (750 customers were never contacted) |
| `gold_customer_classifications` | 10,000 | `customer_id`, `cluster_id`, `consumption_profile` (Peak Heavy, Seasonal Spiker, Green Saver), tariff pass-through |
| model `consumption_classifier` | | Unity Catalog model, alias `champion`: K-Means on 5 of the metrics (not `weekend_ratio`). Its description is the JSON map from cluster id to label. Peak Heavy ≈ 4,468 customers |

Topic labels, exact text: `billing dispute`, `service outage`, `tariff inquiry`, `meter issue`, `general feedback`.

Joins Workshop 2 can use:

- `customer_id` links every customer-level table, and the facts `raw_consumption`, `raw_billing` and
  `raw_customer_interactions`.
- `raw_customer_interactions.raw_message = silver_message_topics.raw_message` puts a topic on **every** interaction.
- `raw_customers.tariff_plan_id = raw_tariff_plans.plan_id`.

Do not count on:

- **the exact topic of a message.** `ai_classify` can label a borderline message differently from one run, or one
  attendee, to the next. Counts based on topics are "≈". The validator checks labels and consistency, not which
  label a message gets.
- **how `gold_customer_classifications` was built.** After Workshop 1 it can be a pipeline-managed table. After the
  fast-forward it is a plain Delta table with the same columns. There is no inference pipeline in path B.
- **`target_profile`** in `raw_customers`. It is the data generator's ground truth: use it to check results, never
  as a feature or a dimension in a dashboard.

### The retention call list (computed live)

The question both workshops end on: which **Peak Heavy** customers on a **flat tariff** have complained about their
bill? The adopted definition is **(b) ever disputed** (at least one interaction with `topic = 'billing dispute'`).
**(a) latest disputed** (their latest interaction) is the variant.

```sql
SELECT p.customer_id, p.first_name, p.last_name, p.region, p.plan_name,
       ROUND(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh, 0) AS annual_revenue_at_stake_eur
FROM <CATALOG>.<SCHEMA>.gold_customer_classifications k
JOIN <CATALOG>.<SCHEMA>.gold_customer_energy_profile p ON p.customer_id = k.customer_id
WHERE k.consumption_profile = 'Peak Heavy'
  AND p.is_flat_tariff
  AND k.customer_id IN (SELECT i.customer_id
                        FROM <CATALOG>.<SCHEMA>.raw_customer_interactions i
                        JOIN <CATALOG>.<SCHEMA>.silver_message_topics s ON s.raw_message = i.raw_message
                        WHERE s.topic = 'billing dispute')
ORDER BY annual_revenue_at_stake_eur DESC;
```

For the variant (a), replace the `IN (…)` subquery with
`(SELECT customer_id FROM <CATALOG>.<SCHEMA>.gold_customer_topics WHERE topic = 'billing dispute')`.

Expect about **86 customers and €303k a year** for (b), and about **18 customers and €53k** for (a). These figures
are a proxy computed from the raw files, so your own result can differ a little with the labels `ai_classify`
gives. `02_validate_contract` prints your numbers in its ℹ️ rows.

## Reset

`setup/00_load_raw_data` has two clean-up modes. Both touch only your own objects:

- `mode = teardown_w1` removes the Workshop 1 outputs: tier-1 tables, the inference pipeline, the model, the MLflow
  runs of this schema. It keeps the raw data, so you can redo Workshop 1 or the fast-forward right away.
- `mode = teardown_all`, with your schema name typed in the `confirm` widget, drops the whole schema.

Delete your visual data prep `energy_customer_360` from the workspace UI yourself.

## Exercises

Coming soon: Metric Views · AI/BI dashboards · Genie Agent · Domains · Pages · Ontology. They will be added to this
folder and to the Workshop 2 track of the `energy-workshops` App.

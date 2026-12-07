# Data contract: the data products (fast-forward or Workshop 2 → Workshop 1)

Maintained by the workshop authors (build repo: hot file, changes are proposed in `docs/CONTRACTS.md` C2 first).
Producers: `setup/01_fast_forward` (the start of Workshop 1) **or** attendees in Workshop 2, by hand. Enforced by
`setup/02_validate_contract`.
Includes the design amendments adopted on 2026-12-02 (A1 ratios of averages, A2 one subfolder per file, A3
`silver_message_topics`, A5 retention definition (b), A6 bonus rule).

All objects live in the attendee schema `<CATALOG>.<SCHEMA>`:

- **Catalog**: `retail_energy_workshops` (ENGIE workspace; notebooks expose it as an editable `catalog` widget).
- **Schema**: `energy_<login>` by default, derived from `current_user()`: the part before `@`, lowercased, with
  `.` and `-` replaced by `_` (for example `ab1234@engie.com` → `energy_ab1234`). Notebooks expose it as an
  editable `schema` widget.

## General rules

- **Required columns** must exist with a compatible type. Extra columns are allowed; the validator reports them as
  ⚠️, not ❌.
- **Numeric** means any of `DOUBLE`, `FLOAT`, `DECIMAL(p,s)`. Lakeflow Designer may produce `DECIMAL`, which is fine.
  **Integer** means `INT` or `BIGINT`.
- Tier-1 objects can be a Delta table or a materialized view. Workshop 1 (Genie One) needs plain tables: the
  fast-forward builds them, and `setup/03_genie_assets` stops if one is a view.
- Row counts below are exact for the shipped data (`data/`). The single source of the published numbers is
  the App's checkpoints, computed from `data/` by the authors' build scripts.

## Tier 0: raw data (`setup/00_load_raw_data`)

### Volume `raw_data`: one subfolder per file (A2)

A Designer **Source** pointed at a folder reads and combines every file in it, so each file gets its own folder.

| Path | Source in `data/` |
|---|---|
| `/Volumes/<CATALOG>/<SCHEMA>/raw_data/customers/raw_customers.csv` | `raw_customers.csv` |
| `/Volumes/<CATALOG>/<SCHEMA>/raw_data/consumption/raw_consumption.csv` | `raw_consumption.csv.gz` (gunzipped on load) |
| `/Volumes/<CATALOG>/<SCHEMA>/raw_data/billing/raw_billing.csv` | `raw_billing.csv` |
| `/Volumes/<CATALOG>/<SCHEMA>/raw_data/tariff_plans/raw_tariff_plans.csv` | `raw_tariff_plans.csv` |
| `/Volumes/<CATALOG>/<SCHEMA>/raw_data/interactions/raw_customer_interactions.json` | `raw_customer_interactions.json` (JSON Lines) |

### `raw_*` Delta tables: typed bronze copies

These are the Designer fallback sources (Workshop 2) and the facts and dimensions for Workshop 1. Column names are
the file headers, unchanged.

| Table | Rows | Key columns and types |
|---|---|---|
| `raw_customers` | 10,000 | 21 columns. `customer_id` STRING (unique), `tariff_plan_id` STRING, `region` STRING, `signup_date` DATE, `subscribed_power_kva` / `household_size` integer, `has_ev_charger` / `has_solar_panels` / `anomaly_flag` BOOLEAN, `anomaly_type` STRING (null when no anomaly), `churn_risk_score` numeric, `target_profile` STRING (generator ground truth: never a model feature) |
| `raw_consumption` | 3,650,000 | `reading_id`, `customer_id`, `timestamp` TIMESTAMP (daily, calendar year 2025, 365 per customer), `kwh_consumed` numeric (> 0), `meter_type` |
| `raw_billing` | 120,000 | `bill_id`, `customer_id`, `billing_period` STRING (`YYYY-MM`), `billing_start_date` / `billing_end_date` / `due_date` / `payment_date` DATE (`payment_date` nullable), `kwh_billed` / `peak_kwh` / `off_peak_kwh` / `amount_ht_eur` / `tax_eur` / `amount_eur` numeric, `payment_status` ∈ {`paid`, `pending`, `overdue`, `partial`} |
| `raw_tariff_plans` | 11 | `plan_id`, `name`, `peak_rate_eur_kwh`, `off_peak_rate_eur_kwh`, `standing_charge_eur_month` numeric, `green_energy_pct` integer, `plan_type` |
| `raw_customer_interactions` | 30,000 | `interaction_id`, `customer_id`, `interaction_date` TIMESTAMP, `channel`, `raw_message` STRING (80 distinct values), `interaction` STRUCT<`type`, `priority`, `category`>, `sentiment` STRUCT<`score`, `label`, `keywords` ARRAY<STRING>>, `details` STRUCT<`resolution` STRUCT<…> (null in about 60% of rows), `metadata` STRUCT<…>> |

## Tier 1: the data products (fast-forward or Workshop 2)

### `gold_customer_energy_profile` (Ex2, Designer Output 1)

One row per customer: **10,000 rows**, `customer_id` unique, `avg_daily_kwh > 0`.

| Column | Type | Rule |
|---|---|---|
| `customer_id`, `first_name`, `last_name`, `region` | STRING | from `customers` |
| `avg_daily_kwh` | numeric | `AVG(kwh_consumed)` over all daily readings |
| `peak_consumption_pct` | numeric, 0–100 | `100 · Σ peak_kwh / Σ kwh_billed` (billing) |
| `weekend_ratio` | numeric | **average** daily kWh on Sat + Sun / **average** daily kWh Mon–Fri. Weekend = `dayofweek(timestamp) IN (1, 7)` (A1) |
| `seasonal_ratio` | numeric | **average** daily kWh in Nov, Dec, Jan, Feb / **average** daily kWh in Jun, Jul, Aug (A1) |
| `consumption_trend` | numeric | average daily kWh Jul–Dec − average daily kWh Jan–Jun |
| `payment_reliability_pct` | numeric, 0–100 | `100 · bills with payment_status = 'paid' / all bills` |
| `plan_id` | STRING | `customers.tariff_plan_id` |
| `plan_name` | STRING | `tariff_plans.name` |
| `plan_type`, `peak_rate_eur_kwh`, `off_peak_rate_eur_kwh` | STRING, numeric, numeric | from `tariff_plans` |
| `is_flat_tariff` | BOOLEAN | `abs(peak_rate_eur_kwh − off_peak_rate_eur_kwh) < 0.02` |

Sanity values from the shipped data: `avg_daily_kwh` min ≈ 1.29, mean ≈ 31.0 · `weekend_ratio` mean ≈ 0.99 (≈ 0.40
means sums were used instead of averages) · `seasonal_ratio` mean ≈ 2.84 (≈ 2.98 means Dec–Feb was used instead of Nov–Feb) · `peak_consumption_pct` mean ≈ 67.7 ·
`payment_reliability_pct` mean ≈ 78.6 · `is_flat_tariff` true for **1,006** customers (PLAN-09 and PLAN-11).

Why averages (A1): the weekend has 2 days and the week 5; Nov–Feb has 4 months and Jun–Aug 3. Ratios of sums
measure the calendar, not the customer.

### `silver_message_topics` (Ex3 branch A, Designer Output 2) (A3)

The topic lookup: **80 rows**, one per distinct `raw_message`.

| Column | Type | Rule |
|---|---|---|
| `raw_message` | STRING | unique, the 80 distinct messages of `raw_customer_interactions` |
| `topic` | STRING | `ai_classify(raw_message, <labels>)`, plain label text, never JSON |

Topic labels, exact text: `billing dispute`, `service outage`, `tariff inquiry`, `meter issue`, `general feedback`.

**Label descriptions (pinned, decision P-D2 2026-12-02).** With label names only, `ai_classify` also tags questions
about a bill and estimated-reading complaints as disputes (12 messages instead of 7, so 137 at-risk customers instead
of 86). With these descriptions it tags exactly the 7 messages that contest a bill amount (3/3 runs on ENGIE). The
same text is used by the App and the solutions (build repo: `topicLabelDescriptions` in `app/src/content/shared.ts`; keep both copies identical).

| Label | Description |
|---|---|
| `billing dispute` | The customer contests the amount of a bill: too high, wrong amount, charged twice, disputes the bill. Not about estimated readings. |
| `service outage` | Loss or poor quality of supply: power cut, no electricity, micro-outages, surges, flickering. |
| `tariff inquiry` | A question with no complaint about offers, tariffs, contracts, moving home, subscribed power, explaining a bill or consumption. |
| `meter issue` | Meter problems: faulty or beeping meter, display error, Linky installation, and any complaint about an estimated reading or a reading not taken. |
| `general feedback` | Opinions with no request: satisfaction, praise, app feedback, green energy, service reviews. |

- **Fast-forward, `topic_mode = ai`**: `ai_classify(raw_message, '<JSON label → description>', MAP('version', '2.1')):response[0].value::string`, on the 80 distinct messages.
- **Designer Ex3**: the AI Function's Labels field takes names only, so the descriptions go into **Column to classify**
  as an expression (`topicClassifyExpression` in `shared.ts`). Expect 7 dispute messages (now and then 8).
- **Fast-forward, `topic_mode = deterministic`** (no AI Functions): each message's most frequent `interaction.category`
  mapped to a label: `billing_dispute` → billing dispute · `outage`, `voltage_quality` → service outage ·
  `tariff_change`, `contract_info`, `consumption_question` → tariff inquiry · `meter_issue`, `estimated_reading`,
  `meter_installation` → meter issue · `general`, `positive_experience`, `service_review`, `app_feedback`,
  `green_energy_comment`, `moving` → general feedback.

Expected: **7** messages labelled `billing dispute`.

Why this table: it lets Workshop 1 attach a topic to *every* interaction (`raw_customer_interactions` ⋈
`silver_message_topics` on `raw_message`), and the retention list needs it.

### `gold_customer_topics` (Ex3 branch B, Designer Output 3)

The latest interaction per customer, with its topic: **9,250 rows** (customers with at least one interaction; 750 were
never contacted), `customer_id` unique.

| Column | Type | Rule |
|---|---|---|
| `customer_id` | STRING | unique |
| `raw_message` | STRING | message of the customer's latest interaction (max `interaction_date`) |
| `last_interaction_date` | TIMESTAMP | `interaction_date` of that interaction (`DATE` or a timestamp `STRING` is reported ⚠️) |
| `topic` | STRING | not null, one of the 5 labels (same value as `silver_message_topics` for that message) |

### Model `consumption_classifier` (Ex4)

| Item | Rule |
|---|---|
| Name | `<CATALOG>.<SCHEMA>.consumption_classifier`, registered in Unity Catalog, at least version 1 |
| Alias | `champion` points to the version the pipeline scores with |
| Model | scikit-learn `Pipeline(StandardScaler, KMeans(n_clusters=3))`, logged with MLflow and a signature. The fast-forward uses `random_state=42` |
| Input | **5 features**, in this order: `avg_daily_kwh, peak_consumption_pct, seasonal_ratio, consumption_trend, payment_reliability_pct`. Not `weekend_ratio` (it stays in the profile table), never `target_profile`, never topic columns |
| Output | the cluster id (integer 0–2) |
| Description | the registered model's description contains **one JSON object** mapping each cluster id (string key) to its label, for example `{"0": "Green Saver", "1": "Peak Heavy", "2": "Seasonal Spiker"}`. The 3 values are exactly the 3 labels |
| Experiment | `/Users/<user>/energy_consumption_classifier` |

Why 5 features (decision P-D1, 2026-12-02, from a test run on the shipped data): `weekend_ratio` mostly separates business
from home customers, so with it K-Means isolates ~1,450 commercial customers as their own cluster. Peak Heavy then
drops to 1,618 (adjusted Rand index vs the generator 0.45, stable across seeds). Without it, Peak Heavy = 4,468, ARI 0.89.

**Label rule** (on cluster means of the training data): the cluster with the highest mean `peak_consumption_pct` →
`Peak Heavy`; of the other two, the one with the highest mean `seasonal_ratio` → `Seasonal Spiker`; the last →
`Green Saver`.

### `gold_customer_classifications` (Ex5, Lakeflow pipeline `energy_retail_classification_pipeline`)

One row per customer: **10,000 rows**, `customer_id` unique.

| Column | Type | Rule |
|---|---|---|
| `customer_id` | STRING | unique |
| `cluster_id` | integer | model output |
| `consumption_profile` | STRING | ∈ {`Peak Heavy`, `Seasonal Spiker`, `Green Saver`}, read from the model description |
| `plan_id`, `plan_name`, `plan_type`, `peak_rate_eur_kwh`, `off_peak_rate_eur_kwh`, `is_flat_tariff` | as in the profile | tariff pass-through |

Expected, but not enforced: `Peak Heavy` ≈ 4,468 customers with the 5 features (generator `peak_heavy` = 4,367;
4,364 customers have `peak_consumption_pct ≥ 75`). The validator reports a large gap as ⚠️.

## Retention list (computed live, never stored by the contract)

> **Adopted definition: (b) ever disputed** (user choice, 2026-12-02). (a) is shown as a variant.

At-risk customer = `consumption_profile = 'Peak Heavy'` ∧ `is_flat_tariff` ∧ a billing-dispute signal:

- **(b) adopted: ever disputed.** At least one interaction whose message has `topic = 'billing dispute'`
  (`raw_customer_interactions` ⋈ `silver_message_topics` on `raw_message`).
- **(a) variant: latest disputed.** `gold_customer_topics.topic = 'billing dispute'` (the latest interaction only).

Revenue at stake = `ROUND(Σ avg_daily_kwh × 365 × peak_rate_eur_kwh, 0)` over those customers, in €/year.

The app's "≈" numbers come from a proxy computed on the raw files (`checkpoints.json`: `target_profile = peak_heavy`
instead of K-Means, `interaction.category = 'billing_dispute'` instead of `ai_classify`):
`proxy_at_risk_customers` / `proxy_at_risk_revenue_eur` for the adopted definition and
`proxy_at_risk_variant_customers` / `proxy_at_risk_variant_revenue_eur` for the other one.

**Bonus rule in Designer (A6)**: there is no K-Means inside the canvas, so the in-canvas list uses
`peak_consumption_pct ≥ 75` instead of `consumption_profile = 'Peak Heavy'`. Both select about the same customers.

## Optional objects (bonus, not validated)

`gold_retention_list`, `gold_anomaly_watchlist` (486 rows: 262 spike, 224 flatline).

## Teardown

`setup/00_load_raw_data` `mode = teardown_w1` (it removes what Workshop 1 built, and the start of Workshop 2 runs it)
drops `silver_message_topics`, `gold_customer_energy_profile`, `gold_customer_topics`, `gold_customer_classifications`,
the optional bonus tables, the pipeline `energy_retail_classification_pipeline`, the model `consumption_classifier`,
this schema's runs in the experiment `energy_consumption_classifier` (the experiment itself only when no run is left),
and the Workshop 1 assets: `mv_customer_value`, `ref_retention_offers`, the Genie Agent and the dashboard. It matches
names exactly or by the `energy_` prefix and keeps tier 0.
`mode = teardown_all` drops the schema (`CASCADE`, behind a confirmation widget). Delete the visual data prep
`energy_customer_360` from the workspace UI yourself.

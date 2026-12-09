# Databricks notebook source
# MAGIC %md
# MAGIC # Fast-forward: build the data products in one Run all
# MAGIC
# MAGIC The start of Workshop 1 (Genie One), and the catch-up button of Workshop 2. It builds every **tier-1** object
# MAGIC of `DATA_CONTRACT.md` (the data products) in your schema, exactly as Workshop 2 builds them by hand:
# MAGIC
# MAGIC | Object | Workshop 2 step it replaces | How it is built here |
# MAGIC |---|---|---|
# MAGIC | `gold_customer_energy_profile` | Ex2, Designer Output 1 | Spark SQL, the pinned formulas over the `raw_*` tables |
# MAGIC | `silver_message_topics` | Ex3 branch A, Designer Output 2 | `ai_classify` with the pinned label descriptions on the **80 distinct messages** (or the deterministic map) |
# MAGIC | `gold_customer_topics` | Ex3 branch B, Designer Output 3 | latest interaction per customer ⋈ the topic lookup |
# MAGIC | model `consumption_classifier` | Ex4, Genie Code | `StandardScaler + KMeans(k=3, random_state=42)` on 5 features, MLflow run, Unity Catalog, alias `champion`, description = cluster → label JSON |
# MAGIC | `gold_customer_classifications` | Ex5, Lakeflow pipeline | batch scoring with `@champion` + labels read from the model description |
# MAGIC
# MAGIC **Before**: run `00_load_raw_data` (mode `load`) for the same catalog and schema.
# MAGIC **How**: attach to **Serverless**, check the widgets, **Run all** (≈ 5 minutes). If you did Workshop 2 in this
# MAGIC schema, it also deletes your Ex5 pipeline: its materialized view must become a table (the code stays in your
# MAGIC home folder).
# MAGIC The last cell runs `02_validate_contract` and fails if a check is ❌. Re-running is safe (tables are
# MAGIC replaced; the model gets a new version and `champion` moves to it).
# MAGIC
# MAGIC **topic_mode**: `ai` (default) calls `ai_classify` (Foundation Model APIs). Use `deterministic` if AI Functions are
# MAGIC unavailable or rate-limited: each message's `interaction.category` is mapped to one of the 5 labels.

# COMMAND ----------

# MAGIC %md
# MAGIC The serverless environment has no MLflow by default: install it with scikit-learn (≈ 1 minute), then restart
# MAGIC Python so the fresh packages are used. Widget values are kept.

# COMMAND ----------

# MAGIC %pip install --quiet "mlflow>=2.16,<4" "scikit-learn>=1.3"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import re

_login = spark.sql("SELECT current_user()").first()[0]
_default_schema = "energy_" + re.sub(r"[^a-z0-9_]", "_", _login.split("@")[0].lower())

dbutils.widgets.text("catalog", "retail_energy_workshops", "1. Catalog")
dbutils.widgets.text("schema", _default_schema, "2. Schema (yours)")
dbutils.widgets.dropdown("topic_mode", "ai", ["ai", "deterministic"], "3. Topic mode")

CATALOG = dbutils.widgets.get("catalog").strip()
SCHEMA = dbutils.widgets.get("schema").strip()
TOPIC_MODE = dbutils.widgets.get("topic_mode").strip()
ME = _login
for _name, _value in (("catalog", CATALOG), ("schema", SCHEMA)):
    if not re.fullmatch(r"[A-Za-z0-9_]+", _value or ""):
        raise ValueError(f"Widget '{_name}' = {_value!r}: use letters, digits and underscores only.")

def _home_of(me: str) -> str:
    """Your home folder: /Users/<you>, or /Users/Groups/<role> when you act as an RBAC role (then
    current_user() is the role's name). Falls back to /Users/<you>."""
    from databricks.sdk import WorkspaceClient as _WC
    _client = _WC()
    for path in (f"/Users/{me}", f"/Users/Groups/{me}"):
        try:
            _client.workspace.get_status(path)
            return path
        except Exception:
            continue
    return f"/Users/{me}"


HOME = _home_of(ME)
MODEL_FULL = f"{CATALOG}.{SCHEMA}.consumption_classifier"
EXPERIMENT_PATH = f"{HOME}/energy_consumption_classifier"
RUN_SCOPE_TAG = "workshop_schema"  # 00_load_raw_data teardown deletes only the runs carrying this schema

# Model input (DATA_CONTRACT, decision P-D1): 5 features in this order. weekend_ratio stays in the profile table but
# is not a feature: it mostly separates business from home customers. Never target_profile, never topic columns.
FEATURES = ["avg_daily_kwh", "peak_consumption_pct", "seasonal_ratio", "consumption_trend", "payment_reliability_pct"]
LABELS = ["billing dispute", "service outage", "tariff inquiry", "meter issue", "general feedback"]
# Label descriptions pinned in DATA_CONTRACT (decision P-D2), identical to topicLabelDescriptions in shared.ts.
# With names only, ai_classify also tags bill questions and estimated readings as disputes (12 messages, not 7).
LABEL_DESCRIPTIONS = {
    "billing dispute": "The customer contests the amount of a bill: too high, wrong amount, charged twice, disputes "
                       "the bill. Not about estimated readings.",
    "service outage": "Loss or poor quality of supply: power cut, no electricity, micro-outages, surges, flickering.",
    "tariff inquiry": "A question with no complaint about offers, tariffs, contracts, moving home, subscribed power, "
                      "explaining a bill or consumption.",
    "meter issue": "Meter problems: faulty or beeping meter, display error, Linky installation, and any complaint "
                   "about an estimated reading or a reading not taken.",
    "general feedback": "Opinions with no request: satisfaction, praise, app feedback, green energy, service reviews.",
}
PROFILES = ["Peak Heavy", "Seasonal Spiker", "Green Saver"]


def q(name: str) -> str:
    return f"`{CATALOG}`.`{SCHEMA}`.`{name}`"


print(f"user = {ME} · target = {CATALOG}.{SCHEMA} · topic_mode = {TOPIC_MODE}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pre-checks: your schema, the raw tables

# COMMAND ----------

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

w = WorkspaceClient()
try:
    _owner = w.schemas.get(f"{CATALOG}.{SCHEMA}").owner
except NotFound:
    raise RuntimeError(f"Schema {CATALOG}.{SCHEMA} does not exist. Run setup/00_load_raw_data first "
                       "(same catalog and schema).") from None
if _owner.lower() != ME.lower():
    raise RuntimeError(f"Schema {CATALOG}.{SCHEMA} is owned by {_owner}, not by you ({ME}). The fast-forward only "
                       "writes into your own schema: change the 'schema' widget.")

_raw = {"raw_customers": 10_000, "raw_consumption": 3_650_000, "raw_billing": 120_000, "raw_tariff_plans": 11,
        "raw_customer_interactions": 30_000}
_existing = {t.name for t in w.tables.list(catalog_name=CATALOG, schema_name=SCHEMA)}
_missing = [t for t in _raw if t not in _existing]
if _missing:
    raise RuntimeError(f"Missing {_missing} in {CATALOG}.{SCHEMA}. Run setup/00_load_raw_data (mode = load) first.")
for _t, _n in _raw.items():
    _c = spark.table(q(_t)).count()
    print(f"  {'✓' if _c == _n else '⚠️'} {_t}: {_c:,} rows" + ("" if _c == _n else f" (expected {_n:,})"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pre-check: data products owned by a pipeline
# MAGIC
# MAGIC After Workshop 2 (Ex5), `gold_customer_classifications` is the **materialized view** of your pipeline
# MAGIC `energy_retail_classification_pipeline`. A pipeline-owned view cannot be dropped or overwritten, and Workshop 1
# MAGIC needs a plain table (comments, certification). So the fast-forward **deletes that pipeline** first, only if you
# MAGIC created it and it publishes to this catalog.schema, then drops the view. The pipeline's code stays in your home
# MAGIC folder. The Designer outputs are plain tables: they are simply replaced below.

# COMMAND ----------

import time

TIER1_OUTPUTS = ["gold_customer_energy_profile", "silver_message_topics", "gold_customer_topics",
                 "gold_customer_classifications"]
_DROP_VERB = {"MATERIALIZED_VIEW": "MATERIALIZED VIEW", "STREAMING_TABLE": "TABLE", "VIEW": "VIEW"}


def _rest(method: str, path: str, **kwargs) -> dict:
    return w.api_client.do(method, path, **kwargs) or {}


def _table_info(name: str):
    try:
        return _rest("GET", f"/api/2.1/unity-catalog/tables/{CATALOG}.{SCHEMA}.{name}")
    except NotFound:
        return None


for _name in TIER1_OUTPUTS:
    _info = _table_info(_name)
    if not _info:
        continue
    _kind = _info.get("table_type") or ""
    _pid = _info.get("pipeline_id") or (_info.get("properties") or {}).get("pipelines.pipelineId")
    if not _pid and _kind not in _DROP_VERB:
        continue  # a plain table: replaced below
    if _pid:
        try:
            _p = _rest("GET", f"/api/2.0/pipelines/{_pid}")
        except NotFound:
            _p = None  # the pipeline is already gone: only the view is left
        if _p:
            _spec = _p.get("spec") or {}
            _creator = _p.get("creator_user_name") or ""
            _target = (_spec.get("catalog"), _spec.get("schema") or _spec.get("target"))
            if _creator.lower() != ME.lower() or _target != (CATALOG, SCHEMA):
                raise RuntimeError(
                    f"{_name} belongs to the pipeline '{_p.get('name')}' (creator {_creator}, target "
                    f"{_target[0]}.{_target[1]}). The fast-forward only deletes your own pipeline for this schema: "
                    "use your own schema, or delete that pipeline in Jobs & Pipelines and run again.")
            _rest("DELETE", f"/api/2.0/pipelines/{_pid}", query={"cascade": "true"})
            print(f"  ✓ pipeline '{_p.get('name')}' ({_pid}) deleted; its code stays in "
                  f"{_spec.get('root_path') or 'your home folder'}")
    _verb = _DROP_VERB.get(_kind, "MATERIALIZED VIEW")
    for _attempt in range(24):  # the pipeline deletion releases its datasets within seconds to a minute
        if not _table_info(_name):
            break
        try:
            spark.sql(f"DROP {_verb} IF EXISTS {q(_name)}")
            break
        except Exception as e:
            if _attempt == 23:
                raise RuntimeError(f"Could not drop {_name} ({_kind}): {str(e).splitlines()[0]}") from None
            time.sleep(5)
    print(f"  ✓ {_kind.lower().replace('_', ' ') or 'object'} {_name} removed: rebuilt below as a table")
print("✓ no pipeline-owned data product left")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 · `gold_customer_energy_profile` (Workshop 2 Ex2)
# MAGIC
# MAGIC One row per customer. Consumption and billing are aggregated per customer **before** the joins (no row
# MAGIC multiplication), and the joins start from `raw_customers` (left joins, nobody dropped). Ratios are ratios of
# MAGIC **daily averages** (A1): the weekend has 2 days and the week 5, Nov–Feb has 4 months and Jun–Aug 3.

# COMMAND ----------

spark.sql(f"""
CREATE OR REPLACE TABLE {q('gold_customer_energy_profile')}
COMMENT 'Customer energy profile (Workshop 2 Ex2 / fast-forward): one row per customer, pinned formulas of DATA_CONTRACT.md'
AS
WITH consumption AS (
  SELECT customer_id,
         AVG(kwh_consumed)                                                           AS avg_daily_kwh,
         AVG(CASE WHEN dayofweek(`timestamp`) IN (1, 7)     THEN kwh_consumed END)
       / AVG(CASE WHEN dayofweek(`timestamp`) NOT IN (1, 7) THEN kwh_consumed END)  AS weekend_ratio,
         AVG(CASE WHEN month(`timestamp`) IN (11, 12, 1, 2) THEN kwh_consumed END)
       / AVG(CASE WHEN month(`timestamp`) IN (6, 7, 8)      THEN kwh_consumed END)  AS seasonal_ratio,
         AVG(CASE WHEN month(`timestamp`) >= 7 THEN kwh_consumed END)
       - AVG(CASE WHEN month(`timestamp`) <= 6 THEN kwh_consumed END)               AS consumption_trend
  FROM {q('raw_consumption')}
  GROUP BY customer_id
),
billing AS (
  SELECT customer_id,
         100 * SUM(peak_kwh) / SUM(kwh_billed)                   AS peak_consumption_pct,
         100 * COUNT_IF(payment_status = 'paid') / COUNT(*)      AS payment_reliability_pct
  FROM {q('raw_billing')}
  GROUP BY customer_id
)
SELECT c.customer_id, c.first_name, c.last_name, c.region,
       CAST(co.avg_daily_kwh AS DOUBLE)           AS avg_daily_kwh,
       CAST(b.peak_consumption_pct AS DOUBLE)     AS peak_consumption_pct,
       CAST(co.weekend_ratio AS DOUBLE)           AS weekend_ratio,
       CAST(co.seasonal_ratio AS DOUBLE)          AS seasonal_ratio,
       CAST(co.consumption_trend AS DOUBLE)       AS consumption_trend,
       CAST(b.payment_reliability_pct AS DOUBLE)  AS payment_reliability_pct,
       c.tariff_plan_id                           AS plan_id,
       t.name                                     AS plan_name,
       t.plan_type,
       t.peak_rate_eur_kwh,
       t.off_peak_rate_eur_kwh,
       abs(t.peak_rate_eur_kwh - t.off_peak_rate_eur_kwh) < 0.02 AS is_flat_tariff
FROM {q('raw_customers')} c
LEFT JOIN consumption co ON co.customer_id = c.customer_id
LEFT JOIN billing b      ON b.customer_id = c.customer_id
LEFT JOIN {q('raw_tariff_plans')} t ON t.plan_id = c.tariff_plan_id
""")
display(spark.sql(f"""
  SELECT COUNT(*) AS customers, COUNT_IF(is_flat_tariff) AS flat_tariff_customers,
         ROUND(MIN(avg_daily_kwh), 2) AS min_avg_daily_kwh, ROUND(AVG(avg_daily_kwh), 2) AS mean_avg_daily_kwh,
         ROUND(AVG(weekend_ratio), 3) AS mean_weekend_ratio, ROUND(AVG(seasonal_ratio), 3) AS mean_seasonal_ratio,
         ROUND(AVG(peak_consumption_pct), 2) AS mean_peak_pct, ROUND(AVG(payment_reliability_pct), 2) AS mean_reliability_pct
  FROM {q('gold_customer_energy_profile')}"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 · `silver_message_topics` and `gold_customer_topics` (Workshop 2 Ex3)
# MAGIC
# MAGIC Branch A classifies the **80 distinct messages** with the label descriptions pinned in `DATA_CONTRACT.md`
# MAGIC (expect 7 `billing dispute` messages); not the 30,000 interactions: 375× fewer AI calls, which
# MAGIC matters when a whole room runs this at the same time). The result is collected once and written, so the
# MAGIC LLM is never called again downstream. Rate-limit errors are retried with a back-off.
# MAGIC Branch B keeps each customer's latest interaction and looks its topic up by message text.

# COMMAND ----------

import json
import time

# topic_mode = deterministic: interaction.category → label. Also used in ai mode to report the agreement.
CATEGORY_TO_LABEL = {
    "billing_dispute": "billing dispute",
    "outage": "service outage", "voltage_quality": "service outage",
    "tariff_change": "tariff inquiry", "contract_info": "tariff inquiry", "consumption_question": "tariff inquiry",
    "meter_issue": "meter issue", "estimated_reading": "meter issue", "meter_installation": "meter issue",
    "general": "general feedback", "positive_experience": "general feedback", "service_review": "general feedback",
    "app_feedback": "general feedback", "green_energy_comment": "general feedback", "moving": "general feedback",
}
LABELS_JSON = json.dumps(LABEL_DESCRIPTIONS, separators=(",", ":"), ensure_ascii=False)  # = JSON.stringify in shared.ts
assert list(LABEL_DESCRIPTIONS) == LABELS and "'" not in LABELS_JSON
AI_CLASSIFY = f"ai_classify(raw_message, '{LABELS_JSON}', MAP('version', '2.1'))"
RETRYABLE = ("429", "rate limit", "rate_limit", "request_limit_exceeded", "too many requests", "temporarily",
             "unavailable", "503", "timeout", "timed out")

messages = spark.sql(f"""
  SELECT raw_message, mode(interaction.category) AS category
  FROM {q('raw_customer_interactions')} WHERE raw_message IS NOT NULL GROUP BY raw_message
""").toPandas()
deterministic = {m: CATEGORY_TO_LABEL.get(c) for m, c in zip(messages.raw_message, messages.category)}
unmapped = sorted({c for c in messages.category if c not in CATEGORY_TO_LABEL})
if unmapped:
    print(f"⚠️ categories without a label in CATEGORY_TO_LABEL: {unmapped}")
print(f"{len(messages)} distinct messages to classify")


def normalise(value):
    """Plain label text whatever ai_classify returns (a STRING label, or a VARIANT {"response": [label]} as text)."""
    if value is None:
        return None
    s = str(value).strip()
    if s[:1] in "{[\"":
        try:
            v = json.loads(s)
            if isinstance(v, dict):
                v = v.get("response", v.get("result"))
            if isinstance(v, list):
                v = v[0] if v else None
            s = "" if v is None else str(v)
        except ValueError:
            pass
    s = s.strip().strip('"').strip().lower()
    return s if s in LABELS else None


def classify_with_ai(texts, max_attempts=6):
    topics, pending, last_error = {}, list(texts), None
    for attempt in range(1, max_attempts + 1):
        if not pending:
            break
        try:
            rows = (spark.createDataFrame([(t,) for t in pending], "raw_message STRING")
                    .selectExpr("raw_message", f"{AI_CLASSIFY} AS r")
                    .selectExpr("raw_message", "r:response[0].value::string AS answer",
                                "r:error_message::string AS error")
                    .collect())
            errors = sorted({r.error for r in rows if r.error})
            if errors:
                print(f"  attempt {attempt}: ai_classify errors: {errors[:3]}")
            for r in rows:
                label = normalise(r.answer)
                if label:
                    topics[r.raw_message] = label
            pending = [t for t in pending if t not in topics]
            if pending:
                print(f"  attempt {attempt}: {len(pending)} message(s) without a valid label, retrying them")
        except Exception as e:
            last_error = str(e).splitlines()[0][:300]
            if not any(k in str(e).lower() for k in RETRYABLE) and attempt >= 2:
                break
            print(f"  attempt {attempt} failed ({last_error}), retrying")
        if pending and attempt < max_attempts:
            time.sleep(min(10 * 2 ** (attempt - 1), 120))
    if pending:
        raise RuntimeError(
            f"ai_classify gave no valid label for {len(pending)} message(s) after {max_attempts} attempts "
            f"(last error: {last_error}). Re-run later, or set topic_mode = deterministic."
        )
    return topics


if TOPIC_MODE == "ai":
    topics = classify_with_ai(list(messages.raw_message))
    agree = sum(topics[m] == deterministic.get(m) for m in topics)
    print(f"✓ ai_classify labelled {len(topics)} messages · agreement with the deterministic map: {agree}/{len(topics)}")
    for m in sorted(topics):
        if topics[m] != deterministic.get(m):
            print(f"    ai = {topics[m]:16} · map = {deterministic.get(m)!s:16} · {m}")
else:
    topics = {m: label for m, label in deterministic.items() if label}
    if len(topics) != len(messages):
        raise RuntimeError(f"{len(messages) - len(topics)} message(s) have an unmapped category: {unmapped}")
    print(f"✓ deterministic map labelled {len(topics)} messages")

(spark.createDataFrame(sorted(topics.items()), "raw_message STRING, topic STRING")
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(q("silver_message_topics")))
spark.sql(f"COMMENT ON TABLE {q('silver_message_topics')} IS "
          f"'Topic lookup (Workshop 2 Ex3 branch A / fast-forward, topic_mode = {TOPIC_MODE}): one row per distinct raw_message'")

spark.sql(f"""
CREATE OR REPLACE TABLE {q('gold_customer_topics')}
COMMENT 'Latest interaction per customer with its topic (Workshop 2 Ex3 branch B / fast-forward)'
AS
WITH ranked AS (
  SELECT customer_id, raw_message, interaction_date,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY interaction_date DESC, interaction_id DESC) AS rn
  FROM {q('raw_customer_interactions')}
)
SELECT r.customer_id, r.raw_message, r.interaction_date AS last_interaction_date, s.topic
FROM ranked r
JOIN {q('silver_message_topics')} s ON s.raw_message = r.raw_message
WHERE r.rn = 1
""")
display(spark.sql(f"""
  SELECT topic, COUNT(*) AS customers FROM {q('gold_customer_topics')} GROUP BY topic ORDER BY customers DESC"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 · Model `consumption_classifier` (Workshop 2 Ex4)
# MAGIC
# MAGIC `StandardScaler + KMeans(n_clusters=3, random_state=42)` on the 5 features (rows sorted by `customer_id`, so the
# MAGIC result is reproducible), logged with MLflow and a signature, registered in Unity Catalog, alias `champion`.
# MAGIC **Label rule** on the cluster means: highest `peak_consumption_pct` → Peak Heavy; of the other two, highest
# MAGIC `seasonal_ratio` → Seasonal Spiker; the last → Green Saver. The registered model's description is exactly that
# MAGIC cluster → label JSON object, which the inference step (and Workshop 2 Ex5) reads back.

# COMMAND ----------

import mlflow
import pandas as pd
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

pdf = (spark.table(q("gold_customer_energy_profile")).select("customer_id", *FEATURES).toPandas()
       .sort_values("customer_id").reset_index(drop=True))
X = pdf[FEATURES].astype("float64")
if X.isna().any().any():
    raise RuntimeError(f"Null features in gold_customer_energy_profile: {X.isna().sum().to_dict()}")

model = Pipeline([("scaler", StandardScaler()),
                  ("kmeans", KMeans(n_clusters=3, random_state=42, n_init=10))])
model.fit(X)
clusters = model.predict(X)

means = X.assign(cluster_id=clusters).groupby("cluster_id")[FEATURES].mean()
if len(means) != 3:
    raise RuntimeError(f"K-Means produced {len(means)} non-empty clusters instead of 3")
peak = int(means["peak_consumption_pct"].idxmax())
seasonal = int(means.drop(index=peak)["seasonal_ratio"].idxmax())
green = next(int(c) for c in means.index if int(c) not in (peak, seasonal))
CLUSTER_LABELS = {str(c): label for c, label in sorted({peak: "Peak Heavy", seasonal: "Seasonal Spiker",
                                                         green: "Green Saver"}.items())}
print("cluster → label:", json.dumps(CLUSTER_LABELS))
display(means.assign(label=[CLUSTER_LABELS[str(int(c))] for c in means.index],
                     customers=pd.Series(clusters).value_counts().sort_index().values).round(3).reset_index())

mlflow.set_registry_uri("databricks-uc")
client = MlflowClient(registry_uri="databricks-uc")
_exp = client.get_experiment_by_name(EXPERIMENT_PATH)
if _exp is not None and _exp.lifecycle_stage == "deleted":  # after a teardown: MLflow refuses a deleted name
    client.restore_experiment(_exp.experiment_id)
mlflow.set_experiment(EXPERIMENT_PATH)
with mlflow.start_run(run_name=f"fast_forward_{SCHEMA}") as run:
    mlflow.set_tags({RUN_SCOPE_TAG: f"{CATALOG}.{SCHEMA}", "workshop_source": "setup/01_fast_forward"})
    mlflow.log_params({"model": "StandardScaler+KMeans", "n_clusters": 3, "random_state": 42, "n_init": 10,
                       "features": ",".join(FEATURES), "training_rows": len(X)})
    scaled = model.named_steps["scaler"].transform(X)
    mlflow.log_metrics({
        "inertia": float(model.named_steps["kmeans"].inertia_),
        "silhouette": float(silhouette_score(scaled, clusters, sample_size=3000, random_state=42)),
        **{f"customers_{label.lower().replace(' ', '_')}": int((clusters == int(c)).sum())
           for c, label in CLUSTER_LABELS.items()},
    })
    mlflow.log_dict({"cluster_labels": CLUSTER_LABELS,
                     "cluster_means": {str(int(k)): v for k, v in means.round(4).to_dict(orient="index").items()}},
                    "cluster_labels.json")
    info = mlflow.sklearn.log_model(model, "model", signature=infer_signature(X, clusters),
                                    input_example=X.head(5), registered_model_name=MODEL_FULL)
RUN_ID = run.info.run_id

VERSION = getattr(info, "registered_model_version", None)
if VERSION is None:
    VERSION = max(int(v.version) for v in client.search_model_versions(f"name='{MODEL_FULL}'") if v.run_id == RUN_ID)
VERSION = str(VERSION)
client.update_registered_model(MODEL_FULL, description=json.dumps(CLUSTER_LABELS))
client.update_model_version(MODEL_FULL, VERSION, description=(
    f"StandardScaler + KMeans(k=3, random_state=42) on {', '.join(FEATURES)}; trained by "
    f"setup/01_fast_forward on {CATALOG}.{SCHEMA}. Cluster labels: {json.dumps(CLUSTER_LABELS)}"))
client.set_model_version_tag(MODEL_FULL, VERSION, "cluster_labels", json.dumps(CLUSTER_LABELS))
client.set_registered_model_alias(MODEL_FULL, "champion", VERSION)
print(f"✓ {MODEL_FULL} v{VERSION} @champion · run {RUN_ID} in {EXPERIMENT_PATH}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4 · `gold_customer_classifications` (Workshop 2 Ex5)
# MAGIC
# MAGIC Batch scoring with the version behind `@champion`; labels are read back from the model description, the way
# MAGIC the Workshop 2 pipeline does it. The tariff columns are passed through from the profile.

# COMMAND ----------

label_map = json.loads(client.get_registered_model(MODEL_FULL).description)
champion = mlflow.pyfunc.load_model(f"models:/{MODEL_FULL}@champion")
cluster_ids = [int(c) for c in champion.predict(X)]
scored = spark.createDataFrame(
    pd.DataFrame({"customer_id": pdf["customer_id"], "cluster_id": cluster_ids,
                  "consumption_profile": [label_map[str(c)] for c in cluster_ids]}),
    "customer_id STRING, cluster_id INT, consumption_profile STRING",
)
(scored.join(spark.table(q("gold_customer_energy_profile"))
             .select("customer_id", "plan_id", "plan_name", "plan_type", "peak_rate_eur_kwh",
                     "off_peak_rate_eur_kwh", "is_flat_tariff"), "customer_id", "left")
 .select("customer_id", "cluster_id", "consumption_profile", "plan_id", "plan_name", "plan_type",
         "peak_rate_eur_kwh", "off_peak_rate_eur_kwh", "is_flat_tariff")
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(q("gold_customer_classifications")))
spark.sql(f"COMMENT ON TABLE {q('gold_customer_classifications')} IS "
          f"'Consumption profile per customer (Workshop 2 Ex5 / fast-forward): {MODEL_FULL} v{VERSION} @champion'")

# Facilitator view: how the clusters line up with the generator ground truth (never used for training).
display(spark.sql(f"""
  SELECT k.consumption_profile, c.target_profile, COUNT(*) AS customers
  FROM {q('gold_customer_classifications')} k JOIN {q('raw_customers')} c USING (customer_id)
  GROUP BY ALL ORDER BY consumption_profile, customers DESC"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5 · Contract check
# MAGIC
# MAGIC Runs `02_validate_contract` on this catalog and schema and shows its ✅ / ❌ table. Any ❌ fails this notebook.

# COMMAND ----------

_out = dbutils.notebook.run("./02_validate_contract", 1800,
                            {"catalog": CATALOG, "schema": SCHEMA, "fail_on_error": "false",
                             "retention_list": "no"})  # no at-risk query before Workshop 1 step 0 (cold baseline)
CONTRACT = json.loads(_out)
display(spark.createDataFrame(CONTRACT["checks"], "tier STRING, object STRING, check STRING, status STRING, detail STRING"))
print(CONTRACT["summary"])
if CONTRACT["failed"]:
    raise RuntimeError(f"{CONTRACT['failed']} contract check(s) failed: see the table above.")

# COMMAND ----------

dbutils.notebook.exit(json.dumps({
    "catalog": CATALOG, "schema": SCHEMA, "topic_mode": TOPIC_MODE, "model_version": VERSION,
    "cluster_labels": CLUSTER_LABELS, "run_id": RUN_ID, "contract": CONTRACT["summary"],
}))

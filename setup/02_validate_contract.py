# Databricks notebook source
# MAGIC %md
# MAGIC # Validate the data contract (Workshop 1 precondition · Workshop 2 graduation)
# MAGIC
# MAGIC Checks your schema against `DATA_CONTRACT.md` and prints one ✅ / ⚠️ / ❌ line per check:
# MAGIC
# MAGIC - **tier 0** (from `00_load_raw_data`): the `raw_data` volume and its 5 files, the 5 `raw_*` tables;
# MAGIC - **tier 1** (from `01_fast_forward` or Workshop 2): `gold_customer_energy_profile`, `silver_message_topics`,
# MAGIC   `gold_customer_topics`, the model `consumption_classifier`, `gold_customer_classifications`;
# MAGIC - **ℹ️ retention list**: the at-risk customers computed live (never stored by the contract).
# MAGIC
# MAGIC ✅ = as the contract requires · ⚠️ = allowed but worth a look (extra column, unusual type or value) ·
# MAGIC ❌ = nothing downstream (Workshop 1, the graduation) can rely on this object yet: the `detail` column says
# MAGIC what to fix.
# MAGIC
# MAGIC Attach to **Serverless**, check the widgets (same catalog and schema as the other notebooks), **Run all**.
# MAGIC Read-only: this notebook never writes anything.

# COMMAND ----------

# MAGIC %md
# MAGIC MLflow is only needed to read the model signature; the serverless environment has none by default.

# COMMAND ----------

# MAGIC %pip install --quiet "mlflow-skinny>=2.16,<4"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import re

_login = spark.sql("SELECT current_user()").first()[0]
_default_schema = "energy_" + re.sub(r"[^a-z0-9_]", "_", _login.split("@")[0].lower())

dbutils.widgets.text("catalog", "retail_energy_workshops", "1. Catalog")
dbutils.widgets.text("schema", _default_schema, "2. Schema")
dbutils.widgets.dropdown("fail_on_error", "true", ["true", "false"], "3. Fail the run on ❌")
# The fast-forward (start of Workshop 1) passes "no": running the at-risk rule as the attendee before the cold
# question of step 0 could teach Genie One the answer (its ontology learns from the queries people run).
dbutils.widgets.dropdown("retention_list", "yes", ["yes", "no"], "4. Compute the retention list (ℹ️)")

CATALOG = dbutils.widgets.get("catalog").strip()
SCHEMA = dbutils.widgets.get("schema").strip()
FAIL_ON_ERROR = dbutils.widgets.get("fail_on_error").strip() == "true"
RETENTION_LIST = dbutils.widgets.get("retention_list").strip() != "no"
for _name, _value in (("catalog", CATALOG), ("schema", SCHEMA)):
    if not re.fullmatch(r"[A-Za-z0-9_]+", _value or ""):
        raise ValueError(f"Widget '{_name}' = {_value!r}: use letters, digits and underscores only.")
print(f"validating {CATALOG}.{SCHEMA}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## The contract, as data

# COMMAND ----------

S, N, I, B, D, T, ST, AR = "string", "numeric", "integer", "boolean", "date", "timestamp", "struct", "array"
T_SOFT = "timestamp (date or string ⚠️)"
TYPE_FAMILIES = {  # pyspark DataType class name → contract family
    "StringType": S, "VarcharType": S, "CharType": S,
    "DoubleType": N, "FloatType": N, "DecimalType": N,
    "IntegerType": I, "LongType": I,
    "BooleanType": B, "DateType": D, "TimestampType": T, "TimestampNTZType": T,
    "StructType": ST, "ArrayType": AR,
}

LABELS = ["billing dispute", "service outage", "tariff inquiry", "meter issue", "general feedback"]
PROFILES = ["Peak Heavy", "Seasonal Spiker", "Green Saver"]
PROFILE_METRICS = ["avg_daily_kwh", "peak_consumption_pct", "weekend_ratio", "seasonal_ratio", "consumption_trend",
                   "payment_reliability_pct"]  # columns of gold_customer_energy_profile
# Model input (P-D1, 2026-12-02): 5 features, in this order. weekend_ratio stays in the profile, not in the model.
FEATURES = ["avg_daily_kwh", "peak_consumption_pct", "seasonal_ratio", "consumption_trend", "payment_reliability_pct"]
TARIFF = {"plan_id": S, "plan_name": S, "plan_type": S, "peak_rate_eur_kwh": N, "off_peak_rate_eur_kwh": N,
          "is_flat_tariff": B}

# Exact for the shipped data/ (app/src/content/checkpoints.json, scripts/compute_checkpoints.py).
EXPECTED = {"customers": 10_000, "consumption_rows": 3_650_000, "billing_rows": 120_000, "tariff_plans": 11,
            "interactions": 30_000, "distinct_messages": 80, "customers_with_interaction": 9_250,
            "flat_tariff_customers": 1_006, "peak_heavy_5_features": 4_468, "billing_dispute_messages": 7,
            "proxy_at_risk_customers": 86, "proxy_at_risk_revenue_eur": 303_199,
            "proxy_at_risk_variant_customers": 18, "proxy_at_risk_variant_revenue_eur": 53_221}

VOLUME_FILES = {"customers": "raw_customers.csv", "consumption": "raw_consumption.csv", "billing": "raw_billing.csv",
                "tariff_plans": "raw_tariff_plans.csv", "interactions": "raw_customer_interactions.json"}

TABLES = {
    # tier 0
    "raw_customers": dict(tier=0, rows=EXPECTED["customers"], unique="customer_id", columns={
        "customer_id": S, "first_name": S, "last_name": S, "tariff_plan_id": S, "region": S, "signup_date": D,
        "subscribed_power_kva": I, "household_size": I, "has_ev_charger": B, "has_solar_panels": B,
        "anomaly_flag": B, "anomaly_type": S, "churn_risk_score": N, "target_profile": S}),
    "raw_consumption": dict(tier=0, rows=EXPECTED["consumption_rows"], columns={
        "reading_id": S, "customer_id": S, "timestamp": T, "kwh_consumed": N, "meter_type": S}),
    "raw_billing": dict(tier=0, rows=EXPECTED["billing_rows"], unique="bill_id", columns={
        "bill_id": S, "customer_id": S, "billing_period": S, "billing_start_date": D, "billing_end_date": D,
        "due_date": D, "payment_date": D, "kwh_billed": N, "peak_kwh": N, "off_peak_kwh": N, "amount_ht_eur": N,
        "tax_eur": N, "amount_eur": N, "payment_status": S}),
    "raw_tariff_plans": dict(tier=0, rows=EXPECTED["tariff_plans"], unique="plan_id", columns={
        "plan_id": S, "name": S, "peak_rate_eur_kwh": N, "off_peak_rate_eur_kwh": N,
        "standing_charge_eur_month": N, "green_energy_pct": I, "plan_type": S}),
    "raw_customer_interactions": dict(tier=0, rows=EXPECTED["interactions"], unique="interaction_id", columns={
        "interaction_id": S, "customer_id": S, "interaction_date": T, "channel": S, "raw_message": S,
        "interaction": ST, "sentiment": ST, "details": ST},
        nested=["interaction.type", "interaction.priority", "interaction.category", "sentiment.score",
                "sentiment.label", "sentiment.keywords", "details.resolution", "details.metadata"]),
    # tier 1
    "gold_customer_energy_profile": dict(tier=1, rows=EXPECTED["customers"], unique="customer_id", columns={
        "customer_id": S, "first_name": S, "last_name": S, "region": S, **{f: N for f in PROFILE_METRICS}, **TARIFF},
        hint="Workshop 2 Ex2 (Designer Output 1) or 01_fast_forward"),
    "silver_message_topics": dict(tier=1, rows=EXPECTED["distinct_messages"], unique="raw_message",
                                  columns={"raw_message": S, "topic": S},
                                  hint="Workshop 2 Ex3 branch A (Designer Output 2) or 01_fast_forward"),
    "gold_customer_topics": dict(tier=1, rows=EXPECTED["customers_with_interaction"], unique="customer_id",
                                 columns={"customer_id": S, "raw_message": S, "last_interaction_date": T_SOFT,
                                          "topic": S},
                                 hint="Workshop 2 Ex3 branch B (Designer Output 3) or 01_fast_forward"),
    "gold_customer_classifications": dict(tier=1, rows=EXPECTED["customers"], unique="customer_id", columns={
        "customer_id": S, "cluster_id": I, "consumption_profile": S, **TARIFF},
        hint="Workshop 2 Ex5 (pipeline energy_retail_classification_pipeline) or 01_fast_forward"),
}
MODEL_FULL = f"{CATALOG}.{SCHEMA}.consumption_classifier"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Checks

# COMMAND ----------

import json

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
CHECKS = []  # (tier, object, check, status, detail)


def add(tier, obj, check, ok, detail="", warn=False, info=False):
    status = "ℹ️" if info else ("✅" if ok else ("⚠️" if warn else "❌"))
    CHECKS.append((str(tier), obj, check, status, str(detail)))
    return ok


def q(name: str) -> str:
    return f"`{CATALOG}`.`{SCHEMA}`.`{name}`"


def scalar(sql: str):
    return spark.sql(sql).first()[0]


def first_line(e: Exception) -> str:
    return str(e).strip().splitlines()[0][:200]


existing = {}
try:
    existing = {t.name: (t.table_type.value if t.table_type else "") for t in
                w.tables.list(catalog_name=CATALOG, schema_name=SCHEMA)}
    add("0", f"{CATALOG}.{SCHEMA}", "schema exists", True, f"{len(existing)} tables / views")
except Exception as e:
    add("0", f"{CATALOG}.{SCHEMA}", "schema exists", False, f"{first_line(e)} · run setup/00_load_raw_data")


def family(dtype) -> str:
    return TYPE_FAMILIES.get(type(dtype).__name__, dtype.simpleString())


def check_table(name: str, spec: dict) -> bool:
    """Existence, required columns and types, row count, unique key. Returns True if the table can be queried."""
    tier = spec["tier"]
    if name not in existing:
        add(tier, name, "exists", False, "missing · build it with " + spec.get("hint", "setup/00_load_raw_data"))
        return False
    add(tier, name, "exists", True, existing[name].lower())
    schema = {f.name: f.dataType for f in spark.table(q(name)).schema.fields}
    for col, want in spec["columns"].items():
        if col not in schema:
            add(tier, name, f"column {col}", False, f"missing (expected {want})")
            continue
        got = family(schema[col])
        if want == T_SOFT:
            add(tier, name, f"column {col}", got == T, f"{schema[col].simpleString()}", warn=got in (D, S))
        else:
            add(tier, name, f"column {col}", got == want, f"{schema[col].simpleString()}"
                + ("" if got == want else f" (expected {want})"))
    for path in spec.get("nested", []):
        parent, child = path.split(".")
        dt = schema.get(parent)
        ok = dt is not None and type(dt).__name__ == "StructType" and child in dt.fieldNames()
        add(tier, name, f"field {path}", ok, "" if ok else "missing nested field")
    extra = sorted(set(schema) - set(spec["columns"]))
    if extra and tier == 1:
        add(tier, name, "extra columns", False, ", ".join(extra), warn=True)
    n = spark.table(q(name)).count()
    add(tier, name, "row count", n == spec["rows"], f"{n:,} (expected {spec['rows']:,})")
    key = spec.get("unique")
    if key and key in schema:
        r = spark.sql(f"SELECT COUNT(*) AS n, COUNT(DISTINCT `{key}`) AS d, COUNT_IF(`{key}` IS NULL) AS z "
                      f"FROM {q(name)}").first()
        add(tier, name, f"{key} unique, not null", r.d == r.n and r.z == 0,
            f"{r.n - r.d:,} duplicates, {r.z:,} nulls")
    return True

# COMMAND ----------

# Tier 0: volume, files, raw tables
try:
    w.volumes.read(f"{CATALOG}.{SCHEMA}.raw_data")
    add("0", "volume raw_data", "exists", True, f"/Volumes/{CATALOG}/{SCHEMA}/raw_data")
    for entity, fname in VOLUME_FILES.items():
        folder = f"/Volumes/{CATALOG}/{SCHEMA}/raw_data/{entity}"
        try:
            files = {e.name: e.file_size for e in w.files.list_directory_contents(folder) if e.name}
        except Exception:
            files = {}
        add("0", "volume raw_data", f"{entity}/{fname}", bool(files.get(fname)),
            f"{files[fname] / 1024 / 1024:.1f} MB" if files.get(fname) else "missing · run setup/00_load_raw_data")
        if set(files) - {fname}:
            add("0", "volume raw_data", f"{entity}/ only one file", False,
                f"extra files {sorted(set(files) - {fname})}: a Designer Source on this folder combines them", warn=True)
except Exception as e:
    add("0", "volume raw_data", "exists", False, f"{first_line(e)} · run setup/00_load_raw_data")

for _name, _spec in TABLES.items():
    if _spec["tier"] == 0:
        check_table(_name, _spec)

# COMMAND ----------

# Tier 1: gold_customer_energy_profile
P = "gold_customer_energy_profile"
if check_table(P, TABLES[P]):
    try:
        r = spark.sql(f"""SELECT COUNT_IF(avg_daily_kwh IS NULL OR avg_daily_kwh <= 0) AS bad_kwh,
                 COUNT_IF(peak_consumption_pct IS NULL OR peak_consumption_pct NOT BETWEEN 0 AND 100) AS bad_peak,
                 COUNT_IF(payment_reliability_pct IS NULL OR payment_reliability_pct NOT BETWEEN 0 AND 100) AS bad_rel,
                 COUNT_IF(is_flat_tariff) AS flat, COUNT_IF(plan_id IS NULL OR is_flat_tariff IS NULL) AS no_plan,
                 MAX(peak_consumption_pct) AS max_peak, AVG(weekend_ratio) AS we, AVG(seasonal_ratio) AS se,
                 AVG(avg_daily_kwh) AS kwh FROM {q(P)}""").first()
        add(1, P, "avg_daily_kwh > 0, not null", r.bad_kwh == 0, f"{r.bad_kwh:,} rows ≤ 0 or null")
        add(1, P, "peak_consumption_pct in 0–100", r.bad_peak == 0,
            f"{r.bad_peak:,} rows outside" + (" · looks like a 0–1 share: multiply by 100" if (r.max_peak or 0) <= 1 else ""))
        add(1, P, "payment_reliability_pct in 0–100", r.bad_rel == 0, f"{r.bad_rel:,} rows outside")
        add(1, P, "tariff joined", r.no_plan == 0, f"{r.no_plan:,} rows without plan / is_flat_tariff")
        add(1, P, "is_flat_tariff customers", r.flat == EXPECTED["flat_tariff_customers"],
            f"{r.flat:,} (expected {EXPECTED['flat_tariff_customers']:,}: abs(peak − off_peak) < 0.02)")
        add(1, P, "weekend_ratio mean ≈ 0.99", abs((r.we or 0) - 0.99) < 0.05,
            f"{(r.we or 0):.3f}" + (" · ≈ 0.40 means sums were used instead of averages" if (r.we or 0) < 0.6 else ""), warn=True)
        add(1, P, "seasonal_ratio mean ≈ 2.84", abs((r.se or 0) - 2.84) < 0.15, f"{(r.se or 0):.3f}", warn=True)
        add(1, P, "avg_daily_kwh mean ≈ 31.0", abs((r.kwh or 0) - 31.0) < 1, f"{(r.kwh or 0):.2f}", warn=True)
    except Exception as e:
        add(1, P, "value checks", False, first_line(e))

# COMMAND ----------

# Tier 1: silver_message_topics and gold_customer_topics
labels_sql = ", ".join(f"'{label}'" for label in LABELS)
M = "silver_message_topics"
if check_table(M, TABLES[M]):
    try:
        r = spark.sql(f"""SELECT COUNT_IF(topic IS NULL) AS nulls, COUNT_IF(topic NOT IN ({labels_sql})) AS off,
                 (SELECT COUNT(DISTINCT i.raw_message) FROM {q('raw_customer_interactions')} i
                   LEFT ANTI JOIN {q(M)} s ON s.raw_message = i.raw_message) AS uncovered
                 FROM {q(M)}""").first()
        add(1, M, "topic in the 5 labels, not null", r.nulls == 0 and r.off == 0,
            f"{r.nulls:,} null, {r.off:,} off-label (plain text expected, e.g. billing dispute, never JSON)")
        add(1, M, "covers every distinct message", r.uncovered == 0, f"{r.uncovered:,} messages without a topic")
        disputes = scalar(f"SELECT COUNT_IF(topic = 'billing dispute') FROM {q(M)}")
        exp = EXPECTED["billing_dispute_messages"]
        add(1, M, f"{exp} messages labelled billing dispute", disputes == exp,
            f"{disputes}" + ("" if disputes == exp else " · without the label descriptions of DATA_CONTRACT, ai_classify "
                             "also tags bill questions and estimated readings as disputes"), warn=True)
    except Exception as e:
        add(1, M, "value checks", False, first_line(e))

G = "gold_customer_topics"
if check_table(G, TABLES[G]):
    try:
        r = spark.sql(f"""
          WITH latest AS (
            SELECT customer_id, raw_message FROM (
              SELECT customer_id, raw_message, ROW_NUMBER() OVER (PARTITION BY customer_id
                     ORDER BY interaction_date DESC, interaction_id DESC) AS rn
              FROM {q('raw_customer_interactions')}) WHERE rn = 1)
          SELECT COUNT_IF(g.topic IS NULL) AS nulls, COUNT_IF(g.topic NOT IN ({labels_sql})) AS off,
                 COUNT_IF(l.customer_id IS NULL OR l.raw_message <> g.raw_message) AS not_latest
          FROM {q(G)} g LEFT JOIN latest l ON l.customer_id = g.customer_id""").first()
        add(1, G, "topic in the 5 labels, not null", r.nulls == 0 and r.off == 0, f"{r.nulls:,} null, {r.off:,} off-label")
        add(1, G, "raw_message = latest interaction", r.not_latest == 0,
            f"{r.not_latest:,} customers with another message" + (" · sorted ascending instead of descending?" if r.not_latest else ""))
        if M in existing:
            mism = scalar(f"SELECT COUNT(*) FROM {q(G)} g JOIN {q(M)} s ON s.raw_message = g.raw_message "
                          f"WHERE g.topic <> s.topic")
            add(1, G, "topic = silver_message_topics topic", mism == 0, f"{mism:,} rows disagree with the lookup")
    except Exception as e:
        add(1, G, "value checks", False, first_line(e))

# COMMAND ----------

# Tier 1: model consumption_classifier
LABEL_MAP = None
try:
    # REST, not w.registered_models.get(include_aliases=…): older serverless SDKs lack that argument.
    rm = w.api_client.do("GET", f"/api/2.1/unity-catalog/models/{MODEL_FULL}", query={"include_aliases": "true"})
    add(1, "consumption_classifier", "registered in Unity Catalog", True, MODEL_FULL)
    versions = sorted(int(v.version) for v in w.model_versions.list(MODEL_FULL))
    add(1, "consumption_classifier", "≥ 1 version", len(versions) >= 1, f"versions {versions}")
    aliases = {a["alias_name"]: a.get("version_num") for a in (rm.get("aliases") or [])}
    add(1, "consumption_classifier", "alias champion", "champion" in aliases,
        f"champion → v{aliases['champion']}" if "champion" in aliases else
        f"aliases {aliases or 'none'} · set it: MlflowClient().set_registered_model_alias(name, 'champion', version)")
    desc = (rm.get("comment") or "").strip()
    try:
        match = re.search(r"\{.*\}", desc, re.S)
        LABEL_MAP = json.loads(match.group(0)) if match else None
    except ValueError:
        LABEL_MAP = None
    ok_map = (isinstance(LABEL_MAP, dict) and set(LABEL_MAP) == {"0", "1", "2"}
              and sorted(LABEL_MAP.values()) == sorted(PROFILES))
    add(1, "consumption_classifier", "description = cluster → label JSON", ok_map,
        json.dumps(LABEL_MAP) if ok_map else f"description {desc[:120]!r} · expected e.g. "
        '{"0": "Green Saver", "1": "Peak Heavy", "2": "Seasonal Spiker"}')
    if not ok_map:
        LABEL_MAP = None
    if "champion" in aliases:
        try:
            import mlflow
            mlflow.set_registry_uri("databricks-uc")
            sig = mlflow.models.get_model_info(f"models:/{MODEL_FULL}@champion").signature
            names = sig.inputs.input_names() if sig and sig.inputs else []
            if names == FEATURES:
                add(1, "consumption_classifier", "input = the 5 features", True, ", ".join(names))
            elif sorted(names) == sorted(FEATURES):
                add(1, "consumption_classifier", "input = the 5 features", False,
                    f"same features, other order: {names}", warn=True)
            else:
                add(1, "consumption_classifier", "input = the 5 features", False,
                    f"{names or 'no signature'} · expected {FEATURES} (not weekend_ratio, never target_profile "
                    "or topic columns)")
        except Exception as e:
            add(1, "consumption_classifier", "input = the 5 features", False,
                f"could not read the signature: {first_line(e)}", warn=True)
except Exception as e:
    add(1, "consumption_classifier", "registered in Unity Catalog", False,
        f"{first_line(e)} · Workshop 2 Ex4 or 01_fast_forward")

# COMMAND ----------

# Tier 1: gold_customer_classifications
C = "gold_customer_classifications"
if check_table(C, TABLES[C]):
    try:
        profiles_sql = ", ".join(f"'{p}'" for p in PROFILES)
        r = spark.sql(f"""SELECT COUNT_IF(consumption_profile IS NULL OR consumption_profile NOT IN ({profiles_sql})) AS off,
                 COUNT_IF(consumption_profile = 'Peak Heavy') AS peak,
                 COUNT(DISTINCT consumption_profile) AS n_profiles,
                 COUNT_IF(cluster_id IS NULL OR cluster_id NOT BETWEEN 0 AND 2) AS bad_cluster FROM {q(C)}""").first()
        add(1, C, "consumption_profile in the 3 labels", r.off == 0, f"{r.off:,} null or off-label")
        add(1, C, "cluster_id in 0–2", r.bad_cluster == 0, f"{r.bad_cluster:,} rows outside")
        add(1, C, "3 profiles present", r.n_profiles == 3, f"{r.n_profiles} distinct", warn=True)
        exp = EXPECTED["peak_heavy_5_features"]
        add(1, C, f"Peak Heavy ≈ {exp:,}", abs(r.peak - exp) <= 0.05 * exp, f"{r.peak:,} customers"
            + ("" if abs(r.peak - exp) <= 0.05 * exp else " · ≈ 1,618 means weekend_ratio was used as a feature"),
            warn=True)
        if LABEL_MAP:
            case = " ".join(f"WHEN {int(k)} THEN '{v}'" for k, v in LABEL_MAP.items())
            mism = scalar(f"SELECT COUNT_IF(consumption_profile <> CASE cluster_id {case} END) FROM {q(C)}")
            add(1, C, "labels = model description", mism == 0, f"{mism:,} rows disagree with {json.dumps(LABEL_MAP)}")
    except Exception as e:
        add(1, C, "value checks", False, first_line(e))

# COMMAND ----------

# ℹ️ Retention list, computed live (DATA_CONTRACT: adopted (b) ever disputed, (a) latest disputed as variant)
if RETENTION_LIST and all(t in existing for t in (P, M, G, C)):
    try:
        base = f"""FROM {q(C)} k JOIN {q(P)} p ON p.customer_id = k.customer_id
                   WHERE k.consumption_profile = 'Peak Heavy' AND p.is_flat_tariff"""
        b = spark.sql(f"""SELECT COUNT(*) AS n, ROUND(SUM(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh), 0) AS eur {base}
              AND k.customer_id IN (SELECT i.customer_id FROM {q('raw_customer_interactions')} i
                                    JOIN {q(M)} s ON s.raw_message = i.raw_message WHERE s.topic = 'billing dispute')""").first()
        a = spark.sql(f"""SELECT COUNT(*) AS n, ROUND(SUM(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh), 0) AS eur {base}
              AND k.customer_id IN (SELECT customer_id FROM {q(G)} WHERE topic = 'billing dispute')""").first()
        add("info", "retention list", "(b) ever disputed (adopted)", True,
            f"{b.n:,} customers · €{(b.eur or 0):,.0f}/yr (proxy ≈ {EXPECTED['proxy_at_risk_customers']} · "
            f"€{EXPECTED['proxy_at_risk_revenue_eur']:,})", info=True)
        add("info", "retention list", "(a) latest disputed (variant)", True,
            f"{a.n:,} customers · €{(a.eur or 0):,.0f}/yr (proxy ≈ {EXPECTED['proxy_at_risk_variant_customers']} · "
            f"€{EXPECTED['proxy_at_risk_variant_revenue_eur']:,})", info=True)
    except Exception as e:
        add("info", "retention list", "computed live", False, first_line(e), warn=True)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Result

# COMMAND ----------

counts = {s: sum(c[3] == s for c in CHECKS) for s in ("✅", "⚠️", "❌", "ℹ️")}
SUMMARY = (f"{CATALOG}.{SCHEMA}: ✅ {counts['✅']} · ⚠️ {counts['⚠️']} · ❌ {counts['❌']} · ℹ️ {counts['ℹ️']} → "
           + ("contract satisfied: Workshop 1 can start, Workshop 2 graduates" if counts["❌"] == 0 else "not ready: fix the ❌ rows"))
display(spark.createDataFrame(CHECKS, "tier STRING, object STRING, check STRING, status STRING, detail STRING"))
for c in CHECKS:
    if c[3] != "✅":
        print(f"{c[3]}  [{c[0]}] {c[1]} · {c[2]}: {c[4]}")
print(SUMMARY)
if FAIL_ON_ERROR and counts["❌"]:
    raise AssertionError(SUMMARY)

# COMMAND ----------

dbutils.notebook.exit(json.dumps({"checks": [list(c) for c in CHECKS], "failed": counts["❌"],
                                  "warnings": counts["⚠️"], "summary": SUMMARY}))

# Databricks notebook source
# MAGIC %md
# MAGIC # Retail energy workshops: load the raw data into your schema
# MAGIC
# MAGIC Run this notebook at the start of each workshop: Workshop 1 runs it (mode `load`) before the fast-forward;
# MAGIC Workshop 2 runs it with `teardown_w1`, then `load`. It creates your schema, a `raw_data` volume with the 5 raw
# MAGIC files that ship with this repo (one subfolder per file), and a typed Delta copy of each file (`raw_*` tables).
# MAGIC No data is generated and nothing runs on your laptop.
# MAGIC
# MAGIC **How to run**
# MAGIC 1. Open this notebook from your Git folder (`/Users/<you>/retail-energy-workshops/setup/`).
# MAGIC 2. Attach to **Serverless**.
# MAGIC 3. Check the widgets at the top. The defaults are right for most attendees:
# MAGIC    - **catalog**: the workshop catalog (`retail_energy_workshops` unless the facilitator says otherwise).
# MAGIC    - **schema**: your own schema, `energy_<your login>` by default. It must not belong to someone else.
# MAGIC    - **mode**: `load` (default). See *Teardown* at the bottom for the two clean-up modes.
# MAGIC 4. **Run all** (≈ 2–3 minutes). The last cell prints a ✅ / ❌ summary.
# MAGIC
# MAGIC Re-running is safe: files are overwritten and tables are replaced.
# MAGIC
# MAGIC | Mode | What it does |
# MAGIC |---|---|
# MAGIC | `load` | schema + volume `raw_data` + 5 files + 5 `raw_*` tables + checks |
# MAGIC | `teardown_w1` | removes what Workshop 1 left: the data products (tier-1 tables, inference pipeline, model, MLflow runs) and the Workshop 1 assets; keeps the raw data. Workshop 2 starts with it |
# MAGIC | `teardown_all` | drops your whole schema (`CASCADE`). Type the schema name in the **confirm** widget first |

# COMMAND ----------

import re

_login = spark.sql("SELECT current_user()").first()[0]
# CONTRACTS C1: energy_<part before @>, lowercased, "." and "-" → "_" (any other unusual character → "_" too).
_default_schema = "energy_" + re.sub(r"[^a-z0-9_]", "_", _login.split("@")[0].lower())

dbutils.widgets.text("catalog", "retail_energy_workshops", "1. Catalog")
dbutils.widgets.text("schema", _default_schema, "2. Schema (yours)")
dbutils.widgets.dropdown("mode", "load", ["load", "teardown_w1", "teardown_all"], "3. Mode")
dbutils.widgets.text("confirm", "", "4. teardown_all only: type the schema name")
dbutils.widgets.text("source_dir", "", "5. Data folder (blank = ../data)")

CATALOG = dbutils.widgets.get("catalog").strip()
SCHEMA = dbutils.widgets.get("schema").strip()
MODE = dbutils.widgets.get("mode").strip()
CONFIRM = dbutils.widgets.get("confirm").strip()
ME = _login

for _name, _value in (("catalog", CATALOG), ("schema", SCHEMA)):
    if not re.fullmatch(r"[A-Za-z0-9_]+", _value or ""):
        raise ValueError(f"Widget '{_name}' = {_value!r}: use letters, digits and underscores only.")

VOLUME = "raw_data"
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
FQ_SCHEMA = f"`{CATALOG}`.`{SCHEMA}`"
print(f"user    = {ME}\ncatalog = {CATALOG}\nschema  = {SCHEMA}\nmode    = {MODE}\nvolume  = {VOLUME_PATH}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup: names, expected numbers, helpers

# COMMAND ----------

import gzip
import io
import json
import os

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

w = WorkspaceClient()  # inside a notebook this authenticates as you; no profile, no token

# One subfolder per raw file (DATA_CONTRACT tier 0, A2): a Designer Source on a folder combines every file in it.
# entity → (file in data/, file name in the volume, raw_* table, expected rows for the shipped data)
RAW_FILES = {
    "customers":    ("raw_customers.csv",              "raw_customers.csv",              "raw_customers",              10_000),
    "consumption":  ("raw_consumption.csv.gz",         "raw_consumption.csv",            "raw_consumption",         3_650_000),
    "billing":      ("raw_billing.csv",                "raw_billing.csv",                "raw_billing",                120_000),
    "tariff_plans": ("raw_tariff_plans.csv",           "raw_tariff_plans.csv",           "raw_tariff_plans",                11),
    "interactions": ("raw_customer_interactions.json", "raw_customer_interactions.json", "raw_customer_interactions",   30_000),
}

# Typed bronze copies: column names = file headers, unchanged. Every CSV value is read as text, "" → NULL, then cast.
CSV_TYPES = {
    "customers": [
        ("customer_id", "STRING"), ("first_name", "STRING"), ("last_name", "STRING"), ("email", "STRING"),
        ("customer_type", "STRING"), ("contract_type", "STRING"), ("tariff_plan_id", "STRING"),
        ("subscribed_power_kva", "INT"), ("meter_type", "STRING"), ("region", "STRING"), ("city", "STRING"),
        ("signup_date", "DATE"), ("dwelling_type", "STRING"), ("heating_type", "STRING"), ("household_size", "INT"),
        ("has_ev_charger", "BOOLEAN"), ("has_solar_panels", "BOOLEAN"), ("anomaly_flag", "BOOLEAN"),
        ("anomaly_type", "STRING"), ("churn_risk_score", "DOUBLE"), ("target_profile", "STRING"),
    ],
    "consumption": [
        ("reading_id", "STRING"), ("customer_id", "STRING"), ("timestamp", "TIMESTAMP"),
        ("kwh_consumed", "DOUBLE"), ("meter_type", "STRING"),
    ],
    "billing": [
        ("bill_id", "STRING"), ("customer_id", "STRING"), ("billing_period", "STRING"),
        ("billing_start_date", "DATE"), ("billing_end_date", "DATE"), ("kwh_billed", "DOUBLE"),
        ("peak_kwh", "DOUBLE"), ("off_peak_kwh", "DOUBLE"), ("amount_ht_eur", "DOUBLE"), ("tax_eur", "DOUBLE"),
        ("amount_eur", "DOUBLE"), ("payment_status", "STRING"), ("due_date", "DATE"), ("payment_date", "DATE"),
    ],
    "tariff_plans": [
        ("plan_id", "STRING"), ("name", "STRING"), ("peak_rate_eur_kwh", "DOUBLE"),
        ("off_peak_rate_eur_kwh", "DOUBLE"), ("standing_charge_eur_month", "DOUBLE"), ("green_energy_pct", "INT"),
        ("plan_type", "STRING"),
    ],
}
INTERACTIONS_SCHEMA = (
    "interaction_id STRING, customer_id STRING, interaction_date STRING, channel STRING, raw_message STRING, "
    "interaction STRUCT<type: STRING, priority: STRING, category: STRING>, "
    "sentiment STRUCT<score: DOUBLE, label: STRING, keywords: ARRAY<STRING>>, "
    "details STRUCT<resolution: STRUCT<status: STRING, action: STRING, resolved_by: STRING, "
    "resolution_time_hours: INT>, metadata: STRUCT<device: STRING, browser: STRING, session_duration_sec: INT>>"
)
TABLE_COMMENTS = {
    "raw_customers": "Typed copy of raw_customers.csv, a safety net: Workshop 2 (Lakeflow Designer) reads the CSV file in the raw_data volume. target_profile is the generator ground truth: never a model feature.",
    "raw_consumption": "Typed copy of raw_consumption.csv, a safety net (Workshop 2, in Lakeflow Designer, reads the file in the raw_data volume): one reading per customer per day, calendar year 2025.",
    "raw_billing": "Typed copy of raw_billing.csv, a safety net (Workshop 2, in Lakeflow Designer, reads the file in the raw_data volume): 12 monthly bills per customer.",
    "raw_tariff_plans": "Typed copy of raw_tariff_plans.csv, a safety net (Workshop 2, in Lakeflow Designer, reads the file in the raw_data volume): the 11 tariff plans.",
    "raw_customer_interactions": "Typed copy of raw_customer_interactions.json (JSON Lines, nested structs), a safety net: Workshop 2 (Lakeflow Designer) reads the file in the raw_data volume.",
}

# The data products (tier 1 + optional bonus tables) and the Workshop 1 assets built on them (setup/03_genie_assets):
# what teardown_w1 removes. Tier 0 (raw_*, volume) is kept.
TIER1_TABLES = [
    "gold_customer_energy_profile", "silver_message_topics", "gold_customer_topics",
    "gold_customer_classifications", "gold_retention_list", "gold_anomaly_watchlist",
    "mv_customer_value", "ref_retention_offers",
]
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
W2_FOLDER = f"{HOME}/energy_w2/{SCHEMA}"                 # 03_genie_assets: dashboard + agent of this schema
W2_MARKER = f"[energy_w2 {CATALOG}.{SCHEMA}]"            # 03_genie_assets: in the agent description
MODEL_NAME = "consumption_classifier"
PIPELINE_NAME = "energy_retail_classification_pipeline"
EXPERIMENT_PATH = f"{HOME}/energy_consumption_classifier"
RUN_SCOPE_TAG = "workshop_schema"  # set by 01_fast_forward on its MLflow runs: "<catalog>.<schema>"


def sql_str(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


def q(name: str) -> str:
    return f"`{CATALOG}`.`{SCHEMA}`.`{name}`"


def schema_owner():
    """Owner of <catalog>.<schema>, or None if the schema does not exist."""
    try:
        return w.schemas.get(f"{CATALOG}.{SCHEMA}").owner
    except NotFound:
        return None


def resolve_source_dir() -> str:
    """data/ next to setup/, found from this notebook's own path (CONTRACTS C1.1 rule 8), never a fixed path."""
    override = dbutils.widgets.get("source_dir").strip()
    candidates = [override] if override else []
    try:
        nb_path = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
        nb_dir = os.path.dirname(nb_path if nb_path.startswith("/Workspace") else "/Workspace" + nb_path)
        candidates += [os.path.normpath(os.path.join(nb_dir, "..", "data")), os.path.join(nb_dir, "data")]
    except Exception as e:
        print(f"  (could not read the notebook path: {e})")
    candidates += [os.path.normpath(os.path.join(os.getcwd(), "..", "data")), os.path.join(os.getcwd(), "data")]
    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "raw_customers.csv")):
            return c
    raise FileNotFoundError(
        "Could not find the repo's data/ folder. Tried:\n  " + "\n  ".join(c for c in candidates if c) +
        "\nOpen this notebook from your Git folder (…/retail-energy-workshops/setup/), or set the 'source_dir' widget"
        " to the absolute path of the data/ folder (e.g. /Workspace/Users/<you>/retail-energy-workshops/data)."
    )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pre-checks: catalog access and schema ownership

# COMMAND ----------

try:
    w.catalogs.get(CATALOG)
except Exception as e:
    raise RuntimeError(
        f"Catalog '{CATALOG}' is not visible to {ME} ({e}). Check the 'catalog' widget, or ask the facilitator for "
        "USE CATALOG + CREATE SCHEMA on it."
    ) from None

OWNER = schema_owner()
if OWNER is not None and OWNER.lower() != ME.lower():
    raise RuntimeError(
        f"Schema {CATALOG}.{SCHEMA} already exists and is owned by {OWNER}, not by you ({ME}). "
        "Pick another name in the 'schema' widget (for example energy_<your login>_2). "
        "This notebook never writes into, or tears down, somebody else's schema."
    )
print(f"✓ catalog {CATALOG} visible · schema {CATALOG}.{SCHEMA} " +
      ("does not exist yet" if OWNER is None else f"owned by you ({OWNER})"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load (mode = `load`): schema, volume, files

# COMMAND ----------

def load_files(src: str) -> None:
    for entity, (fname, target, _, _) in RAW_FILES.items():
        local = os.path.join(src, fname)
        if not os.path.isfile(local):
            raise FileNotFoundError(f"{local} is missing from the data folder.")
        folder = f"{VOLUME_PATH}/{entity}"
        w.files.create_directory(folder)
        size_mb = os.path.getsize(local) / 1024 / 1024
        if fname.endswith(".gz"):
            # The SDK uploader needs a seekable stream with a known length; a gzip stream is neither, so the
            # decompressed bytes are materialised in memory first (≈ 270 MB for consumption).
            print(f"  → {fname} ({size_mb:.1f} MB gz) → {entity}/{target}")
            with gzip.open(local, "rb") as f:
                data = f.read()
            w.files.upload(f"{folder}/{target}", io.BytesIO(data), overwrite=True)
            del data
        else:
            print(f"  → {fname} ({size_mb:.1f} MB) → {entity}/{target}")
            with open(local, "rb") as f:
                w.files.upload(f"{folder}/{target}", f, overwrite=True)


if MODE == "load":
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {FQ_SCHEMA} COMMENT 'Retail energy workshops: attendee schema of {ME}'")
    spark.sql(f"CREATE VOLUME IF NOT EXISTS {FQ_SCHEMA}.`{VOLUME}` COMMENT 'Raw retail energy files, one subfolder per file'")
    print(f"✓ schema {CATALOG}.{SCHEMA} and volume {VOLUME} ready")
    SOURCE_DIR = resolve_source_dir()
    print(f"Uploading the raw files from {SOURCE_DIR}")
    load_files(SOURCE_DIR)
    print(f"✓ files uploaded to {VOLUME_PATH}/<entity>/")
else:
    print(f"mode = {MODE}: load skipped")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load (mode = `load`): typed `raw_*` Delta tables
# MAGIC
# MAGIC These tables are the Designer fallback sources (if a file Source is slow or misbehaves) and the facts and
# MAGIC dimensions Workshop 1 builds on. They are read from the files you just uploaded.

# COMMAND ----------

def cast_expr(col: str, typ: str) -> str:
    text = f"NULLIF(`{col}`, '')"
    return f"{text} AS `{col}`" if typ == "STRING" else f"CAST({text} AS {typ}) AS `{col}`"


def build_tables() -> None:
    for entity, (_, target, table, _) in RAW_FILES.items():
        path = f"{VOLUME_PATH}/{entity}/{target}"
        if entity == "interactions":
            df = (spark.read.schema(INTERACTIONS_SCHEMA).option("mode", "FAILFAST").json(path)
                  .selectExpr("interaction_id", "customer_id",
                              "CAST(interaction_date AS TIMESTAMP) AS interaction_date",
                              "channel", "raw_message", "interaction", "sentiment", "details"))
        else:
            cols = CSV_TYPES[entity]
            raw = spark.read.option("header", True).option("mode", "FAILFAST").csv(path)
            missing = [c for c, _ in cols if c not in raw.columns]
            if missing:
                raise ValueError(f"{path}: missing columns {missing}")
            df = raw.selectExpr(*[cast_expr(c, t) for c, t in cols])
        df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(q(table))
        spark.sql(f"COMMENT ON TABLE {q(table)} IS {sql_str(TABLE_COMMENTS[table])}")
        print(f"  ✓ {table}")
    spark.sql(f"ALTER TABLE {q('raw_customers')} ALTER COLUMN target_profile COMMENT "
              "'Generator ground truth (peak_heavy / seasonal_spiker / green_saver). Never use it as a model feature.'")


if MODE == "load":
    print("Creating the raw_* tables…")
    build_tables()
else:
    print(f"mode = {MODE}: tables skipped")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load (mode = `load`): checks

# COMMAND ----------

def verify() -> list:
    rows = []
    for entity, (_, target, table, expected) in RAW_FILES.items():
        folder = f"{VOLUME_PATH}/{entity}"
        try:
            files = {e.name: e.file_size for e in w.files.list_directory_contents(folder) if e.name}
        except Exception as e:
            files = {}
            print(f"  could not list {folder}: {e}")
        size = files.get(target)
        ok_file = bool(size)
        rows.append(("file", f"{entity}/{target}", "✅" if ok_file else "❌",
                     f"{size / 1024 / 1024:.1f} MB" if ok_file else "missing or empty"))
        extra = sorted(set(files) - {target})
        if extra:  # a Designer Source on this folder would combine them with the raw file
            rows.append(("file", f"{entity}/", "⚠️", f"extra files in the folder: {extra}; remove them"))
        n = spark.table(q(table)).count()
        rows.append(("table", table, "✅" if n == expected else "❌", f"{n:,} rows (expected {expected:,})"))
    nulls = spark.sql(f"""
        SELECT (SELECT COUNT(*) FROM {q('raw_consumption')} WHERE `timestamp` IS NULL OR kwh_consumed IS NULL) AS c,
               (SELECT COUNT(*) FROM {q('raw_customer_interactions')} WHERE interaction_date IS NULL) AS i,
               (SELECT COUNT(*) FROM {q('raw_customers')} WHERE anomaly_flag IS NULL OR signup_date IS NULL) AS u
    """).first()
    rows.append(("table", "typed columns", "✅" if not any(nulls) else "❌",
                 f"unparsed values: consumption {nulls.c}, interactions {nulls.i}, customers {nulls.u}"))
    return rows


RESULT = {"mode": MODE, "catalog": CATALOG, "schema": SCHEMA}
if MODE == "load":
    checks = verify()
    print(f"\n{'kind':6} {'object':45} {'':3} detail")
    for kind, obj, status, detail in checks:
        print(f"{kind:6} {obj:45} {status:3} {detail}")
    failed = [c for c in checks if c[2] == "❌"]
    RESULT.update(checks=[list(c) for c in checks], failed=len(failed))
    if failed:
        raise RuntimeError(f"{len(failed)} check(s) failed, see the table above. Re-run the notebook; "
                           "if it fails again, call the facilitator.")
    print(f"\n✅ Ready. Your raw files are in {VOLUME_PATH}/<entity>/ and the raw_* tables in {CATALOG}.{SCHEMA}.")
    print("   Next: Workshop 1 (Genie One) → run setup/01_fast_forward: it builds the data products.")
    print("         Workshop 2 (Designer) → open Lakeflow Designer (+ New → Visual data prep).")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Teardown (mode = `teardown_w1` or `teardown_all`)
# MAGIC
# MAGIC Only **your** objects are touched, even if you are an admin:
# MAGIC - tables and the model: only inside the widget schema (the data products and names starting with `energy_`);
# MAGIC - the inference pipeline: only if its name is `energy_retail_classification_pipeline` (or starts with
# MAGIC   `energy_`), it publishes to this catalog.schema **and** you created it;
# MAGIC - MLflow: only experiments under `/Users/<you>/` whose name starts with `energy_`, and in them only the runs
# MAGIC   of this schema: the fast-forward's (tagged with their schema) and the ones registered as a version of this
# MAGIC   schema's model (your Workshop 2 training). The experiment itself is deleted only when no run is left in it;
# MAGIC - Workshop 1 (`03_genie_assets`): the metric view and `ref_retention_offers` (tables above), the Genie Agent whose
# MAGIC   description carries this catalog.schema, and the "Retention cockpit" dashboard in `/Users/<you>/energy_w2/<schema>/`
# MAGIC   (the folder itself only if it is then empty). A "Retention cockpit…" dashboard you built in the UI and saved
# MAGIC   elsewhere in your home (up to 3 folders deep) is trashed too, but only if one of its datasets reads this exact
# MAGIC   catalog.schema; every trashed path is printed.
# MAGIC
# MAGIC `teardown_w1` keeps the schema, the volume, the files and the `raw_*` tables. `teardown_all` drops the schema
# MAGIC (`CASCADE`) after the confirmation widget. In both cases, delete your visual data prep `energy_customer_360`
# MAGIC yourself from the workspace UI (Designer files have no API). The pipeline's source folder in your home (the one
# MAGIC **+ New → ETL pipeline** created, e.g. `New Pipeline <date>/transformations/`) is **not** deleted either: it may
# MAGIC hold other files. The summary prints its path so you can move it to the trash yourself.

# COMMAND ----------

def _scoped_name(name: str) -> bool:
    return bool(name) and name.startswith("energy_")


def rest(method: str, path: str, **kwargs) -> dict:
    """REST through the SDK's client: the SDK bundled with serverless can be older than the API (missing args)."""
    return w.api_client.do(method, path, **kwargs) or {}


def paged(method: str, path: str, key: str, payload: dict) -> list:
    items, token = [], None
    while True:
        args = dict(payload, **({"page_token": token} if token else {}))
        page = rest(method, path, **({"query": args} if method == "GET" else {"body": args}))
        items += page.get(key, [])
        token = page.get("next_page_token")
        if not token:
            return items


LEFTOVER_FOLDERS = []  # pipeline source folders (spec.root_path) left in place on purpose


def teardown_pipelines() -> None:
    try:
        found = paged("GET", "/api/2.0/pipelines", "statuses", {"filter": "name LIKE 'energy_%'", "max_results": 100})
    except Exception as e:
        print(f"  ⚠️ pipelines: {e}")
        return
    if not found:
        print("  · no pipeline named energy_…")
    for p in found:
        name, pid = p.get("name") or "", p["pipeline_id"]
        if not (name == PIPELINE_NAME or _scoped_name(name)):
            continue
        try:
            info = rest("GET", f"/api/2.0/pipelines/{pid}")
        except Exception as e:
            print(f"  ⚠️ pipeline {name}: {e}")
            continue
        spec = info.get("spec") or {}
        target = (spec.get("catalog"), spec.get("schema") or spec.get("target"))
        creator = info.get("creator_user_name") or p.get("creator_user_name") or ""
        if creator.lower() != ME.lower() or target != (CATALOG, SCHEMA):
            print(f"  · pipeline {name} skipped (creator {creator}, target {target[0]}.{target[1]})")
            continue
        root = spec.get("root_path")  # the folder + New → ETL pipeline created; never deleted (may hold other files)
        rest("DELETE", f"/api/2.0/pipelines/{pid}")
        print(f"  ✓ pipeline {name} ({pid}) deleted")
        if root:
            LEFTOVER_FOLDERS.append(root)
            print(f"    its source folder is kept: {root}")


def _schema_model_run_ids() -> set:
    """Runs registered as a version of this schema's model: the Workshop 2 training (Genie Code) carries no schema tag."""
    ids = set()
    try:
        for m in w.registered_models.list(catalog_name=CATALOG, schema_name=SCHEMA):
            if m.name == MODEL_NAME or _scoped_name(m.name):
                ids.update(v.run_id for v in w.model_versions.list(m.full_name) if v.run_id)
    except Exception as e:  # e.g. the schema does not exist
        print(f"  · model versions of {CATALOG}.{SCHEMA}: none ({str(e).splitlines()[0][:80]})")
    return ids


def teardown_experiments() -> None:
    scope = f"{CATALOG}.{SCHEMA}"
    model_runs = _schema_model_run_ids()
    try:
        exps = paged("POST", "/api/2.0/mlflow/experiments/search", "experiments",
                     {"filter": f"name LIKE '{HOME}/energy_%'", "max_results": 1000})
    except Exception as e:
        print(f"  ⚠️ experiments: {e}")
        return
    if not exps:
        print(f"  · no experiment {HOME}/energy_…")
    for ex in exps:
        name, eid = ex.get("name") or "", ex["experiment_id"]
        if not (name.startswith(f"{HOME}/") and _scoped_name(os.path.basename(name))):
            continue
        tagged = paged("POST", "/api/2.0/mlflow/runs/search", "runs",
                       {"experiment_ids": [eid], "filter": f"tags.{RUN_SCOPE_TAG} = '{scope}'", "max_results": 1000})
        mine = {r["info"]["run_id"] for r in tagged}
        for rid in model_runs - mine:  # untagged, but registered as a version of this schema's model
            try:
                info = rest("GET", "/api/2.0/mlflow/runs/get", query={"run_id": rid})["run"]["info"]
                if info.get("experiment_id") == eid and info.get("lifecycle_stage") == "active":
                    mine.add(rid)
            except Exception:
                pass
        for rid in mine:
            rest("POST", "/api/2.0/mlflow/runs/delete", body={"run_id": rid})
        # Any active run left (another schema's, or untagged and not this schema's model) keeps the experiment.
        # (A "tags.x != 'y'" filter would miss runs without the tag: that deleted a Workshop 2 training once.)
        others = rest("POST", "/api/2.0/mlflow/runs/search", body={"experiment_ids": [eid], "max_results": 1}).get("runs")
        if others:
            print(f"  ✓ experiment {name}: {len(mine)} run(s) of {scope} deleted; kept (other runs are left in it)")
        else:
            rest("POST", "/api/2.0/mlflow/experiments/delete", body={"experiment_id": eid})
            print(f"  ✓ experiment {name} deleted ({len(mine)} run(s) of {scope})")


def teardown_models() -> None:
    try:
        models = list(w.registered_models.list(catalog_name=CATALOG, schema_name=SCHEMA))
    except Exception as e:
        print(f"  ⚠️ models: {e}")
        return
    for m in models:
        if not (m.name == MODEL_NAME or _scoped_name(m.name)):
            continue
        try:
            info = w.api_client.do("GET", f"/api/2.1/unity-catalog/models/{m.full_name}",
                                   query={"include_aliases": "true"})  # REST: older SDKs lack include_aliases
            for a in (info.get("aliases") or []):
                w.registered_models.delete_alias(m.full_name, a["alias_name"])
            for v in w.model_versions.list(m.full_name):
                w.model_versions.delete(m.full_name, v.version)
            w.registered_models.delete(m.full_name)
            print(f"  ✓ model {m.full_name} deleted")
        except Exception as e:
            print(f"  ⚠️ model {m.full_name}: {e}")


def home_dashboards(max_depth: int = 3) -> list:
    """DASHBOARD objects under /Users/<me>/, down to max_depth folder levels (Trash folders skipped)."""
    found, level = [], [HOME]
    for _ in range(max_depth):
        nxt = []
        for folder in level:
            try:
                objects = rest("GET", "/api/2.0/workspace/list", query={"path": folder}).get("objects", [])
            except Exception:
                continue
            for o in objects:
                kind, base = o.get("object_type"), os.path.basename(o.get("path", ""))
                if kind == "DASHBOARD" and o.get("resource_id"):
                    found.append(o)
                elif kind in ("DIRECTORY", "REPO") and base.lower() not in ("trash", ".trash"):
                    nxt.append(o["path"])
        level = nxt
    return found


def reads_this_schema(serialized: str) -> bool:
    """True if a dataset of this serialized dashboard reads <catalog>.<schema>: a fully-qualified name in its query
    (backticks ignored, exact names, so energy_x does not match energy_x_2) or a dataset whose default catalog and
    schema are this schema (UI datasets with bare table names)."""
    target = re.compile(r"(?<![\w])" + re.escape(f"{CATALOG}.{SCHEMA}".lower()) + r"\.")
    try:
        datasets = json.loads(serialized).get("datasets", [])
    except ValueError:
        return False
    for ds in datasets:
        text = " ".join(ds.get("queryLines") or [ds.get("query") or ""]) + " " + (ds.get("asset_name") or "")
        if target.search(text.replace("`", "").lower()):
            return True
        if (ds.get("catalog") or "").lower() == CATALOG.lower() and (ds.get("schema") or "").lower() == SCHEMA.lower():
            return True
    return False


def teardown_w2_workspace() -> None:
    """Genie Agent + dashboard built by 03_genie_assets for this schema; never other objects of the folder."""
    try:
        spaces, token = [], None
        while True:
            page = rest("GET", "/api/2.0/genie/spaces", query={"page_token": token} if token else None)
            spaces += page.get("spaces", [])
            token = page.get("next_page_token")
            if not token:
                break
        for sp in spaces:
            if (sp.get("title") or "").startswith("Retention Analyst") and W2_MARKER in (sp.get("description") or ""):
                rest("DELETE", f"/api/2.0/genie/spaces/{sp['space_id']}")
                print(f"  ✓ Genie Agent '{sp.get('title')}' trashed")
    except Exception as e:
        print(f"  ⚠️ Genie Agents: {str(e).splitlines()[0][:200]}")
    try:
        objects = rest("GET", "/api/2.0/workspace/list", query={"path": W2_FOLDER}).get("objects", [])
    except Exception:
        objects = []  # no folder: nothing was built for this schema
    trashed = set()
    for o in objects:
        name = os.path.basename(o.get("path", ""))
        if o.get("object_type") == "DASHBOARD" and name.startswith("Retention cockpit"):
            rest("DELETE", f"/api/2.0/lakeview/dashboards/{o['resource_id']}")
            trashed.add(o["resource_id"])
            print(f"  ✓ dashboard {o.get('path')} trashed")
    # Dashboards built in the UI land in the home folder (or wherever the student saved them): trash a "Retention
    # cockpit…" dashboard anywhere under /Users/<me>/ (depth ≤ 3) only if one of its datasets reads this exact schema.
    for o in home_dashboards(max_depth=3):
        if o["resource_id"] in trashed or not os.path.basename(o["path"]).startswith("Retention cockpit"):
            continue
        try:
            dash = rest("GET", f"/api/2.0/lakeview/dashboards/{o['resource_id']}")
            if reads_this_schema(dash.get("serialized_dashboard") or "{}"):
                rest("DELETE", f"/api/2.0/lakeview/dashboards/{o['resource_id']}")
                trashed.add(o["resource_id"])
                print(f"  ✓ dashboard {o['path']} trashed (reads {CATALOG}.{SCHEMA})")
        except Exception as e:
            print(f"  ⚠️ dashboard {o['path']}: {str(e).splitlines()[0][:150]}")
    for folder in (W2_FOLDER, os.path.dirname(W2_FOLDER)):  # only if empty: they may hold the user's own files
        try:
            if not rest("GET", "/api/2.0/workspace/list", query={"path": folder}).get("objects"):
                rest("POST", "/api/2.0/workspace/delete", body={"path": folder, "recursive": False})
                print(f"  ✓ empty folder {folder} deleted")
            else:
                print(f"  · folder {folder} kept (not empty)")
        except Exception:
            pass


def teardown_tables() -> None:
    drop = {"VIEW": "VIEW", "METRIC_VIEW": "VIEW", "MATERIALIZED_VIEW": "MATERIALIZED VIEW"}
    for t in w.tables.list(catalog_name=CATALOG, schema_name=SCHEMA):
        if not (t.name in TIER1_TABLES or _scoped_name(t.name)):
            continue
        kind = t.table_type.value if t.table_type else "?"  # older SDKs: no METRIC_VIEW in the enum → None
        first = drop.get(kind, "TABLE")
        for verb in dict.fromkeys([first, "TABLE", "VIEW", "MATERIALIZED VIEW"]):
            try:
                spark.sql(f"DROP {verb} IF EXISTS {q(t.name)}")
                print(f"  ✓ {verb.lower()} {t.name} dropped")
                break
            except Exception as e:
                if "WRONG_COMMAND_FOR_OBJECT_TYPE" not in str(e):  # a real error, not just the wrong DROP verb
                    print(f"  ⚠️ {t.name}: {str(e).splitlines()[0]}")
                    break


if MODE in ("teardown_w1", "teardown_all"):
    if MODE == "teardown_all" and CONFIRM != SCHEMA:
        raise ValueError(f"teardown_all drops the whole schema {CATALOG}.{SCHEMA}. Type '{SCHEMA}' in the 'confirm' "
                         "widget and run again.")
    print("Workshop 1 agent and dashboard…");  teardown_w2_workspace()
    print("Inference pipeline…");  teardown_pipelines()
    print("MLflow experiments…");  teardown_experiments()
    if OWNER is None:
        print(f"Schema {CATALOG}.{SCHEMA} does not exist: nothing else to remove.")
    else:
        print("Model…");            teardown_models()
        if MODE == "teardown_w1":
            print("Data products (tables)…"); teardown_tables()
            print(f"\n✅ teardown_w1 done. Kept: schema, volume {VOLUME}, raw files and raw_* tables.")
        else:
            spark.sql(f"DROP SCHEMA IF EXISTS {FQ_SCHEMA} CASCADE")
            print(f"\n✅ teardown_all done: schema {CATALOG}.{SCHEMA} dropped.")
    print("   Delete your visual data prep 'energy_customer_360' yourself (workspace UI → Move to trash).")
    for folder in LEFTOVER_FOLDERS:
        print(f"   Delete this folder in the UI (pipeline source, not deleted automatically): {folder}")
    RESULT.update(teardown="done", leftover_folders=LEFTOVER_FOLDERS)

# COMMAND ----------

dbutils.notebook.exit(json.dumps(RESULT))

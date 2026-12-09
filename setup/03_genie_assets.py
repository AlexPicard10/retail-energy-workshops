# Databricks notebook source
# MAGIC %md
# MAGIC # Workshop 1 assets: build the schema at a given step ("Teach Genie One your business")
# MAGIC
# MAGIC Workshop 1 adds business context to your schema **one asset at a time** and re-asks Genie One the same question
# MAGIC after each step. This notebook builds those assets for you, up to the step you choose: use it to **catch up**
# MAGIC (late arrival, broken step), or as a facilitator to prepare a schema at a known step.
# MAGIC
# MAGIC | step | What exists afterwards (cumulative) | Knowledge it carries |
# MAGIC |---|---|---|
# MAGIC | `base` | `ref_retention_offers` (3 rows); technical comments only; nothing certified | none: the starting point |
# MAGIC | `1 · comments` | + data-semantics comments, 5 tables certified (needs data-steward rights: skipped with a ⚠️ otherwise, the facilitator demonstrates it) | what the columns *mean* (no business rule) |
# MAGIC | `2 · metric view` | + metric view `mv_customer_value` | how *revenue at stake* is computed |
# MAGIC | `3 · agent` | + Genie Agent **Retention Analyst – &lt;login&gt;** (not shared) | the retention playbook: at-risk rule, offer policy |
# MAGIC | `4 · dashboard` / `all` | + AI/BI dashboard **Retention cockpit – &lt;login&gt;** (published, only you) | how the retention team *looks* at it |
# MAGIC
# MAGIC Step 5 (re-ask) adds nothing; steps 6 (domain) and 7 (Pages) are account-level: the facilitator does them in the UI
# MAGIC (instructions printed below); step 8 (ontology) only inspects.
# MAGIC
# MAGIC The widget defaults to `base` (step 0). **`step = k` leaves your schema exactly at step k**: it resets the
# MAGIC metadata, rebuilds steps up to k, and removes the assets of later steps. The agent and the dashboard go to
# MAGIC the trash only if this notebook created them (never yours); the metric view `mv_customer_value` and all
# MAGIC comments are reset whoever made them (same names as the step assets). Re-running is safe.
# MAGIC
# MAGIC **Before**: your schema holds the data products of the data contract (`00_load_raw_data` + `01_fast_forward`,
# MAGIC the start of Workshop 1). **How**: attach to **Serverless**, check the widgets, **Run all** (≈ 1–2 minutes).

# COMMAND ----------

import re

_login = spark.sql("SELECT current_user()").first()[0]
_local = re.sub(r"[^a-z0-9_]", "_", _login.split("@")[0].lower())
_default_schema = "energy_" + _local

dbutils.widgets.text("catalog", "retail_energy_workshops", "1. Catalog")
dbutils.widgets.text("schema", _default_schema, "2. Schema (yours)")
# Same numbering as the Workshop 1 steps in the App (PLAN_W2 §11). Bare digits (1–4) are accepted too, for jobs.
STEPS = ["base", "1 · comments", "2 · metric view", "3 · agent", "4 · dashboard", "all"]
# Default = base, the Workshop 1 starting point: catching up to a later step must be a deliberate choice.
dbutils.widgets.dropdown("step", "base", STEPS, "3. Build up to step")
dbutils.widgets.text("warehouse_id", "", "4. SQL warehouse id (blank = auto)")

CATALOG = dbutils.widgets.get("catalog").strip()
SCHEMA = dbutils.widgets.get("schema").strip()
_step = dbutils.widgets.get("step").strip()
_head = _step.split()[0] if _step else ""
if _head not in ("base", "all", "0", "1", "2", "3", "4"):
    raise ValueError(f"Widget 'step' = {_step!r}: use one of {STEPS} (or a bare digit 1–4).")
STEP = 0 if _head in ("base", "0") else 4 if _head == "all" else int(_head)
ME, LOGIN = _login, _local
for _name, _value in (("catalog", CATALOG), ("schema", SCHEMA)):
    if not re.fullmatch(r"[A-Za-z0-9_]+", _value or ""):
        raise ValueError(f"Widget '{_name}' = {_value!r}: use letters, digits and underscores only.")

TIER1 = ["gold_customer_energy_profile", "silver_message_topics", "gold_customer_topics",
         "gold_customer_classifications"]
REF, MV = "ref_retention_offers", "mv_customer_value"
CERTIFIED = TIER1 + [REF]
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


FOLDER = f"{_home_of(ME)}/energy_w2/{SCHEMA}"   # dashboard + agent live here (your home, one folder per schema)
DASHBOARD = f"Retention cockpit – {LOGIN}"
AGENT = f"Retention Analyst – {LOGIN}"
MARKER = f"[energy_w2 {CATALOG}.{SCHEMA}]"           # in the agent description: how teardown finds it
CERT_TAG = "system.certification_status"
# Setting / removing this tag needs data-steward rights on the system.certification_status tag policy. Students do
# not have them: certification is then skipped (the facilitator demonstrates it) and every other step goes on.
CERT_SKIP_MSG = "certification skipped: needs data-steward rights on system.certification_status (facilitator demo)"
CERT_SKIPPED = False


def q(name: str) -> str:
    return f"`{CATALOG}`.`{SCHEMA}`.`{name}`"


def fq(name: str) -> str:  # plain 3-part name for Genie / dashboard SQL
    return f"{CATALOG}.{SCHEMA}.{name}"


def sql_str(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


print(f"user = {ME} · target = {CATALOG}.{SCHEMA} · step = {_step} (→ {STEP})")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pre-checks: your schema, the data product tables, a SQL warehouse

# COMMAND ----------

import json
import time
import uuid

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

w = WorkspaceClient()


def rest(method: str, path: str, **kwargs) -> dict:
    """REST through the SDK's client: the SDK bundled with serverless can be older than the API."""
    return w.api_client.do(method, path, **kwargs) or {}


try:
    _owner = w.schemas.get(f"{CATALOG}.{SCHEMA}").owner
except NotFound:
    raise RuntimeError(f"Schema {CATALOG}.{SCHEMA} does not exist. Run setup/00_load_raw_data and "
                       "setup/01_fast_forward first (the start of Workshop 1).") from None
if _owner.lower() != ME.lower():
    raise RuntimeError(f"Schema {CATALOG}.{SCHEMA} is owned by {_owner}, not by you ({ME}): change the 'schema' widget.")
EXISTING = {t.name: (t.table_type.value if t.table_type else "") for t in
            w.tables.list(catalog_name=CATALOG, schema_name=SCHEMA)}
_missing = [t for t in TIER1 + ["raw_customers", "raw_customer_interactions"] if t not in EXISTING]
if _missing:
    raise RuntimeError(f"Missing {_missing} in {CATALOG}.{SCHEMA}: run setup/01_fast_forward first "
                       "(Workshop 1 · Start here).")
_not_tables = [t for t in TIER1 if EXISTING.get(t) not in ("MANAGED", "EXTERNAL")]
if _not_tables:
    raise RuntimeError(f"{_not_tables} must be plain tables, not {[EXISTING[t] for t in _not_tables]} (after Workshop 2, "
                       "gold_customer_classifications is your pipeline's materialized view). Run setup/00_load_raw_data "
                       "then setup/01_fast_forward first (Workshop 1 · Start here): it rebuilds them as tables.")

WAREHOUSE_ID = dbutils.widgets.get("warehouse_id").strip()
if STEP >= 3 and not WAREHOUSE_ID:  # dashboards and agents need a warehouse: prefer a running serverless one
    _whs = rest("GET", "/api/2.0/sql/warehouses").get("warehouses", [])
    _whs.sort(key=lambda x: (x.get("state") != "RUNNING", not x.get("enable_serverless_compute"), x.get("name", "")))
    if not _whs:
        raise RuntimeError("No SQL warehouse visible: ask the facilitator for CAN USE on one, or set 'warehouse_id'.")
    WAREHOUSE_ID = _whs[0]["id"]
    print(f"warehouse: {_whs[0].get('name')} ({WAREHOUSE_ID}, {_whs[0].get('state')})")
print(f"✓ schema owned by you · data product tables present · {len(EXISTING)} tables / views")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Removing the assets of later steps (only the ones this notebook created)

# COMMAND ----------

def find_agent():
    token, found = None, []
    while True:
        page = rest("GET", "/api/2.0/genie/spaces", query={"page_token": token} if token else None)
        found += [s for s in page.get("spaces", [])
                  if s.get("title") == AGENT and MARKER in (s.get("description") or "")]
        token = page.get("next_page_token")
        if not token:
            return found[0]["space_id"] if found else None


def find_dashboard():
    try:
        st = rest("GET", "/api/2.0/workspace/get-status", query={"path": f"{FOLDER}/{DASHBOARD}.lvdash.json"})
        return st.get("resource_id")
    except Exception:
        return None


AGENT_ID, TRASHED_AGENT = None, None  # the Genie spaces list is eventually consistent: remember what this run did
if STEP < 4 and (did := find_dashboard()):
    rest("DELETE", f"/api/2.0/lakeview/dashboards/{did}")
    print(f"  ✓ dashboard '{DASHBOARD}' trashed (step < 4)")
if STEP < 3 and (sid := find_agent()):
    rest("DELETE", f"/api/2.0/genie/spaces/{sid}")
    TRASHED_AGENT = sid
    print(f"  ✓ agent '{AGENT}' trashed (step < 3)")
if STEP < 2 and MV in EXISTING:
    spark.sql(f"DROP VIEW IF EXISTS {q(MV)}")
    print(f"  ✓ metric view {MV} dropped (step < 2)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Base: the offers reference table, technical comments only, nothing certified
# MAGIC
# MAGIC `ref_retention_offers` is the one new data asset: what to propose to each customer segment. The metadata of
# MAGIC every data product table is reset to purely technical comments, so every attendee starts Workshop 1 from the
# MAGIC same place.

# COMMAND ----------

OFFERS = [  # consumption_profile, offer_plan_id, offer_name, action, rationale
    ("Peak Heavy", "PLAN-06", "Offre Heures Creuses Plus",
     "Switch to the off-peak plan and book a smart-meter coaching call to move part of the peak usage to off-peak hours",
     "Most of their consumption falls at peak hours: shifting load is the only lever that lowers their bill"),
    ("Seasonal Spiker", "PLAN-03", "Offre Fixe 24 Mois",
     "Offer the 24-month fixed price and monthly payment smoothing over the winter",
     "Winter consumption spikes make their bills volatile: price stability is what they value"),
    ("Green Saver", "PLAN-05", "Offre Verte Premium",
     "Offer the 100% green premium plan with a loyalty bonus",
     "Low, steady consumption and green preference: loyalty and green credentials keep them"),
]
TECH_COMMENTS = {  # provenance only: what built the table, nothing about what it means
    "gold_customer_energy_profile": "Data product (Workshop 2 Ex2, Designer Output 1). Built by setup/01_fast_forward or in Lakeflow Designer.",
    "silver_message_topics": "Data product (Workshop 2 Ex3 branch A, Designer Output 2). Built by setup/01_fast_forward or in Lakeflow Designer.",
    "gold_customer_topics": "Data product (Workshop 2 Ex3 branch B, Designer Output 3). Built by setup/01_fast_forward or in Lakeflow Designer.",
    "gold_customer_classifications": "Data product (Workshop 2 Ex5, inference pipeline). Built by setup/01_fast_forward or by the Lakeflow pipeline.",
    REF: "Workshop 1 reference table. Built by setup/03_genie_assets.",
}
TARGET_PROFILE_BASE = ("Generator ground truth (peak_heavy / seasonal_spiker / green_saver). "
                       "Never use it as a model feature.")  # = the comment 00_load_raw_data sets

values = ", ".join("(" + ", ".join(sql_str(v) for v in row) + ")" for row in OFFERS)
spark.sql(f"CREATE OR REPLACE TABLE {q(REF)} AS SELECT * FROM VALUES {values} "
          "AS t(consumption_profile, offer_plan_id, offer_name, action, rationale)")
EXISTING[REF] = "MANAGED"


def comment_column(table: str, column: str, text) -> None:
    # ALTER COLUMN … COMMENT '' clears a comment; COMMENT ON COLUMN … IS NULL reports success but changes nothing.
    spark.sql(f"ALTER TABLE {q(table)} ALTER COLUMN `{column}` COMMENT {sql_str(text or '')}")


def tag_best_effort(statement: str) -> bool:
    """Run a certification tag statement; on a tag-policy refusal, skip certification for the rest of the run."""
    global CERT_SKIPPED
    if CERT_SKIPPED:
        return False
    try:
        spark.sql(statement)
        return True
    except Exception as e:
        if "PERMISSION_DENIED" not in str(e) and "not authorized" not in str(e).lower():
            raise
        CERT_SKIPPED = True
        print(f"  ⚠️ {CERT_SKIP_MSG}")
        return False


def reset_metadata() -> None:
    for table, text in TECH_COMMENTS.items():
        spark.sql(f"COMMENT ON TABLE {q(table)} IS {sql_str(text)}")
    # Column comments come from information_schema: the Spark schema metadata comes back empty on serverless.
    commented = spark.sql(f"""SELECT table_name, column_name FROM `{CATALOG}`.information_schema.columns
                              WHERE table_schema = {sql_str(SCHEMA)} AND comment IS NOT NULL AND comment <> ''
                                AND table_name <> {sql_str(MV)}""").collect()
    for r in commented:
        if (r.table_name, r.column_name) != ("raw_customers", "target_profile"):
            comment_column(r.table_name, r.column_name, None)
    comment_column("raw_customers", "target_profile", TARGET_PROFILE_BASE)
    tagged = spark.sql(f"""SELECT table_name FROM `{CATALOG}`.information_schema.table_tags
                           WHERE schema_name = {sql_str(SCHEMA)} AND tag_name = {sql_str(CERT_TAG)}""").collect()
    for r in tagged:
        tag_best_effort(f"ALTER TABLE {q(r.table_name)} UNSET TAGS ({sql_str(CERT_TAG)})")


reset_metadata()
print(f"✓ base: {REF} (3 rows) · technical comments only · certification removed")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1: data-semantics comments and certification
# MAGIC
# MAGIC What the columns **mean**, and which tables are official. Deliberately **no business rule** here (no at-risk
# MAGIC definition, no revenue formula, no offer policy): those belong to the metric view, the agent and the Pages.

# COMMAND ----------

TABLE_COMMENTS_1 = {
    "gold_customer_classifications": "One row per customer: the customer segment scored by the K-Means model "
                                     "consumption_classifier, with the tariff plan of the customer.",
    "silver_message_topics": "Topic of each distinct customer message (one row per raw_message). Join "
                             "raw_customer_interactions on raw_message to get the topic of every interaction.",
    "gold_customer_topics": "Latest interaction only: one row per contacted customer with the topic of their most "
                            "recent message.",
    REF: "Reference table, one row per consumption_profile. Join key: consumption_profile "
         "(= gold_customer_classifications.consumption_profile); offer_plan_id = raw_tariff_plans.plan_id.",
}
FLAT = "True when the plan's peak and off-peak prices differ by less than 0.02 EUR/kWh (a flat tariff)."
COLUMN_COMMENTS_1 = {
    ("raw_customers", "churn_risk_score"): "Synthetic score from the data generator, not a business KPI: do not use "
                                           "it for analysis.",
    ("raw_customers", "target_profile"): "Generator ground truth (peak_heavy / seasonal_spiker / green_saver): never "
                                         "use it, neither for analysis nor as a model feature.",
    ("gold_customer_classifications", "consumption_profile"): "Customer segment from the K-Means model: Peak Heavy = "
        "high share of consumption at peak hours; Seasonal Spiker = strong winter peaks; Green Saver = low, steady "
        "consumption.",
    ("gold_customer_classifications", "is_flat_tariff"): FLAT,
    ("gold_customer_energy_profile", "is_flat_tariff"): FLAT,
    ("silver_message_topics", "topic"): "One of: billing dispute, service outage, tariff inquiry, meter issue, "
                                        "general feedback.",
}

if STEP >= 1:
    for table, text in TABLE_COMMENTS_1.items():
        spark.sql(f"COMMENT ON TABLE {q(table)} IS {sql_str(text)}")
    for (table, column), text in COLUMN_COMMENTS_1.items():
        comment_column(table, column, text)
    n_cert = sum(tag_best_effort(f"ALTER TABLE {q(table)} SET TAGS ({sql_str(CERT_TAG)} = 'certified')")
                 for table in CERTIFIED)
    print(f"✓ step 1: {len(TABLE_COMMENTS_1)} table + {len(COLUMN_COMMENTS_1)} column comments · "
          + (f"{n_cert} tables certified" if not CERT_SKIPPED else CERT_SKIP_MSG))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2: metric view `mv_customer_value`
# MAGIC
# MAGIC One row per customer. The governed measure `revenue_at_stake_eur` (with the synonyms people actually use) and
# MAGIC the dimensions to slice it. Deliberately **no at-risk measure or filter**: who is at risk is the retention team's
# MAGIC rule (step 3, the agent) and the company definition (step 7, the Pages).

# COMMAND ----------

MV_YAML = f"""
version: 1.1
comment: "One row per customer with segment, tariff and billing-dispute flag, and the consumption value measures. Built by setup/03_genie_assets (Workshop 1 step 2)."
source: |
  SELECT p.customer_id, p.region, k.consumption_profile, p.plan_name, p.is_flat_tariff,
         p.avg_daily_kwh, p.peak_rate_eur_kwh, d.customer_id IS NOT NULL AS has_disputed_bill
  FROM {q('gold_customer_energy_profile')} p
  JOIN {q('gold_customer_classifications')} k ON k.customer_id = p.customer_id
  LEFT JOIN (SELECT DISTINCT i.customer_id
             FROM {q('raw_customer_interactions')} i
             JOIN {q('silver_message_topics')} s ON s.raw_message = i.raw_message
             WHERE s.topic = 'billing dispute') d ON d.customer_id = p.customer_id
dimensions:
  - name: region
    expr: region
    comment: "Region of the customer."
  - name: consumption_profile
    expr: consumption_profile
    comment: "Customer segment from the K-Means model: Peak Heavy, Seasonal Spiker or Green Saver."
    display_name: "Customer segment"
  - name: plan_name
    expr: plan_name
    comment: "Name of the customer's tariff plan."
  - name: is_flat_tariff
    expr: is_flat_tariff
    comment: "True when the plan's peak and off-peak prices differ by less than 0.02 EUR/kWh."
    display_name: "Flat tariff"
  - name: has_disputed_bill
    expr: has_disputed_bill
    comment: "True when at least one of the customer's interactions has a message whose topic is billing dispute."
    display_name: "Disputed a bill"
measures:
  - name: customers
    expr: COUNT(1)
    comment: "Number of customers."
    display_name: "Customers"
  - name: revenue_at_stake_eur
    expr: SUM(avg_daily_kwh * 365 * peak_rate_eur_kwh)
    comment: "Annual revenue at stake in EUR per year: average daily consumption (kWh) x 365 x the plan's peak rate (EUR/kWh)."
    display_name: "Annual revenue at stake (EUR)"
    synonyms: ["revenue at risk", "money on the table", "annual revenue at stake"]
    format:
      type: currency
      currency_code: EUR
      decimal_places:
        type: max
        places: 0
"""
# Step 2 must not carry an at-risk rule: no global filter, no filtered measure, no dimension/measure named at-risk
# (the synonym "revenue at risk" is fine: it names the revenue measure).
assert not re.search(r"^\s*filter:|FILTER\s*\(|name:\s*\w*at_?risk", MV_YAML, re.I | re.M), "at-risk rule in step 2"
MV_DDL = f"CREATE OR REPLACE VIEW {q(MV)} WITH METRICS LANGUAGE YAML AS $${MV_YAML}$$"


def warehouse_sql(statement: str) -> dict:
    r = rest("POST", "/api/2.0/sql/statements", body={"warehouse_id": WAREHOUSE_ID, "statement": statement,
                                                       "wait_timeout": "50s", "on_wait_timeout": "CONTINUE"})
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        time.sleep(3)
        r = rest("GET", f"/api/2.0/sql/statements/{r['statement_id']}")
    if r.get("status", {}).get("state") != "SUCCEEDED":
        raise RuntimeError(r.get("status", {}).get("error", {}).get("message", str(r.get("status"))))
    return r


if STEP >= 2:
    try:
        spark.sql(MV_DDL)
    except Exception as e:  # runtime without metric-view YAML 1.1 semantics: use a SQL warehouse instead
        print(f"  notebook runtime refused the metric view ({str(e).splitlines()[0][:120]}); using the SQL warehouse")
        if not WAREHOUSE_ID:
            WAREHOUSE_ID = rest("GET", "/api/2.0/sql/warehouses").get("warehouses", [{}])[0].get("id", "")
        warehouse_sql(MV_DDL)
    EXISTING[MV] = "METRIC_VIEW"
    print(f"✓ step 2: metric view {MV}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3: Genie Agent "Retention Analyst – &lt;login&gt;"
# MAGIC
# MAGIC The retention team's playbook: who is at risk, what to offer, which measure is the revenue at stake, and two
# MAGIC trusted SQL examples. Not shared with anyone.

# COMMAND ----------

AT_RISK_WHERE = "consumption_profile = 'Peak Heavy' AND is_flat_tariff AND has_disputed_bill"


def gid(key: str) -> str:  # stable 32-hex ids, so re-runs send the same payload
    return uuid.uuid5(uuid.NAMESPACE_URL, f"energy_w2/{CATALOG}.{SCHEMA}/{key}").hex


AT_RISK_SQL = f"""SELECT k.customer_id, p.first_name, p.last_name, p.region, k.plan_name,
       ROUND(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh, 0) AS annual_revenue_at_stake_eur,
       o.offer_name, o.action
FROM {fq('gold_customer_classifications')} k
JOIN {fq('gold_customer_energy_profile')} p ON p.customer_id = k.customer_id
JOIN {fq(REF)} o ON o.consumption_profile = k.consumption_profile
WHERE k.consumption_profile = 'Peak Heavy'
  AND k.is_flat_tariff
  AND k.customer_id IN (SELECT i.customer_id
                        FROM {fq('raw_customer_interactions')} i
                        JOIN {fq('silver_message_topics')} s ON s.raw_message = i.raw_message
                        WHERE s.topic = 'billing dispute')
ORDER BY annual_revenue_at_stake_eur DESC"""
BY_REGION_SQL = f"""SELECT region,
       MEASURE(customers) AS at_risk_customers,
       ROUND(MEASURE(revenue_at_stake_eur), 0) AS annual_revenue_at_stake_eur
FROM {fq(MV)}
WHERE {AT_RISK_WHERE}
GROUP BY region
ORDER BY annual_revenue_at_stake_eur DESC"""
INSTRUCTIONS = [
    "At-risk customer (retention team rule): consumption_profile = 'Peak Heavy' AND is_flat_tariff = true AND the "
    "customer has EVER disputed a bill, i.e. at least one interaction in raw_customer_interactions whose raw_message "
    "has topic 'billing dispute' in silver_message_topics (has_disputed_bill = true in mv_customer_value). Do not use "
    "gold_customer_topics for this (latest interaction only). Never use raw_customers.churn_risk_score or "
    "target_profile.\n",
    "Revenue at stake = the measure revenue_at_stake_eur of the metric view mv_customer_value "
    "(MEASURE(revenue_at_stake_eur)), in EUR per year. Do not compute it from bills.\n",
    "Retention offer policy: each customer gets the offer of their segment, ref_retention_offers joined on "
    "consumption_profile; give offer_name and action.\n",
]  # the API joins the strings verbatim: each one ends with a newline
SPACE = {
    "version": 2,
    "config": {"sample_questions": sorted([
        {"id": gid("sq1"), "question": ["Who are our at-risk customers and what should we offer them?"]},
        {"id": gid("sq2"), "question": ["How much annual revenue is at stake in each region?"]},
    ], key=lambda x: x["id"])},
    "data_sources": {
        "tables": [{"identifier": fq(t)} for t in sorted(
            ["gold_customer_classifications", "gold_customer_energy_profile", REF, "silver_message_topics",
             "raw_customer_interactions"])],
        "metric_views": [{"identifier": fq(MV)}],
    },
    "instructions": {
        "text_instructions": [{"id": gid("ti"), "content": INSTRUCTIONS}],
        "example_question_sqls": sorted([
            {"id": gid("ex1"), "question": ["List the at-risk customers with their retention offer"],
             "sql": [AT_RISK_SQL]},
            {"id": gid("ex2"), "question": ["How many at-risk customers and how much revenue at stake by region?"],
             "sql": [BY_REGION_SQL]},
        ], key=lambda x: x["id"]),
    },
}

if STEP >= 3:
    for name, sql in (("at-risk list", AT_RISK_SQL), ("by region", BY_REGION_SQL)):
        print(f"  example SQL '{name}': {spark.sql(sql).count()} rows")
    rest("POST", "/api/2.0/workspace/mkdirs", body={"path": FOLDER})
    desc = f"Retention playbook on {CATALOG}.{SCHEMA} (Workshop 1 step 3). {MARKER}"

    def space_body(space):
        return {"title": AGENT, "description": desc, "warehouse_id": WAREHOUSE_ID,
                "serialized_space": json.dumps(space, ensure_ascii=False)}

    def save(space):
        sid = find_agent()
        if sid:
            rest("PATCH", f"/api/2.0/genie/spaces/{sid}", body=space_body(space))
            return sid
        return rest("POST", "/api/2.0/genie/spaces", body={**space_body(space), "parent_path": FOLDER})["space_id"]

    try:
        AGENT_ID = save(SPACE)
    except Exception as e:  # API without a metric_views list: the metric view goes with the tables
        print(f"  metric_views list refused ({str(e).splitlines()[0][:120]}); listing the metric view as a table")
        alt = json.loads(json.dumps(SPACE))
        alt["data_sources"]["tables"] = sorted(alt["data_sources"]["tables"] + alt["data_sources"].pop("metric_views"),
                                               key=lambda t: t["identifier"])
        AGENT_ID = save(alt)
    print(f"✓ step 3: Genie Agent '{AGENT}' · {w.config.host}/genie/rooms/{AGENT_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4: AI/BI dashboard "Retention cockpit – &lt;login&gt;"
# MAGIC
# MAGIC Page 1 shows the retention team's view: customers who are Peak Heavy, on a flat tariff and disputed a bill, by
# MAGIC region. Page 2 is the segment overview. Published for you only (nobody else is granted access).

# COMMAND ----------

EUR = {"type": "number-currency", "currencyCode": "EUR", "abbreviation": "compact",
       "decimalPlaces": {"type": "max", "places": 1}}


def text_widget(name, lines, y, h=1):
    return {"widget": {"name": name, "multilineTextboxSpec": {"lines": lines}},
            "position": {"x": 0, "y": y, "width": 12, "height": h}}


def counter(name, ds, field, title, fmt, x, y):
    enc = {"fieldName": f"sum({field})", "displayName": title}
    if fmt:
        enc["format"] = fmt
    return {"widget": {"name": name, "queries": [{"name": "main_query", "query": {
                "datasetName": ds, "fields": [{"name": f"sum({field})", "expression": f"SUM(`{field}`)"}],
                "disaggregated": False}}],
            "spec": {"version": 2, "widgetType": "counter", "encodings": {"value": enc},
                     "frame": {"showTitle": True, "title": title}}},
            "position": {"x": x, "y": y, "width": 6, "height": 3}}


def bar(name, ds, xcol, xtitle, field, title, fmt, x, y, w=6):
    yenc = {"fieldName": f"sum({field})", "scale": {"type": "quantitative"}, "displayName": title}
    if fmt:
        yenc["format"] = fmt
    return {"widget": {"name": name, "queries": [{"name": "main_query", "query": {
                "datasetName": ds, "fields": [{"name": xcol, "expression": f"`{xcol}`"},
                                              {"name": f"sum({field})", "expression": f"SUM(`{field}`)"}],
                "disaggregated": False}}],
            "spec": {"version": 3, "widgetType": "bar", "encodings": {
                "x": {"fieldName": xcol, "scale": {"type": "categorical", "sort": {"by": "y-reversed"}},
                      "displayName": xtitle},
                "y": yenc},
                "frame": {"showTitle": True, "title": title}}},
            "position": {"x": x, "y": y, "width": w, "height": 6}}


def table_widget(name, ds, cols, title, y):
    return {"widget": {"name": name, "queries": [{"name": "main_query", "query": {
                "datasetName": ds, "fields": [{"name": c, "expression": f"`{c}`"} for c, _ in cols],
                "disaggregated": True}}],
            "spec": {"version": 2, "widgetType": "table",
                     "encodings": {"columns": [{"fieldName": c, "displayName": t} for c, t in cols]},
                     "frame": {"showTitle": True, "title": title}}},
            "position": {"x": 0, "y": y, "width": 12, "height": 6}}


DASHBOARD_JSON = {
    "datasets": [
        {"name": "ds_at_risk", "displayName": "At-risk customers by region",
         "queryLines": [f"SELECT region, MEASURE(customers) AS customers, MEASURE(revenue_at_stake_eur) AS revenue_at_stake_eur ",
                        f"FROM {fq(MV)} WHERE {AT_RISK_WHERE} ", "GROUP BY region ORDER BY revenue_at_stake_eur DESC"]},
        {"name": "ds_segments", "displayName": "Customers by segment",
         "queryLines": ["SELECT consumption_profile, is_flat_tariff, has_disputed_bill, MEASURE(customers) AS customers, ",
                        f"MEASURE(revenue_at_stake_eur) AS revenue_at_stake_eur FROM {fq(MV)} ",
                        "GROUP BY ALL ORDER BY consumption_profile, is_flat_tariff, has_disputed_bill"]},
    ],
    "pages": [
        {"name": "at_risk", "displayName": "At-risk customers", "pageType": "PAGE_TYPE_CANVAS",
         "layoutVersion": "GRID_V1", "layout": [
            text_widget("title", ["## At-risk customers (Peak Heavy · flat tariff · disputed a bill)\n", "\n",
                                  f"Retention team view on `{fq(MV)}`."], 0, 2),
            counter("kpi_customers", "ds_at_risk", "customers", "At-risk customers", None, 0, 2),
            counter("kpi_revenue", "ds_at_risk", "revenue_at_stake_eur", "Annual revenue at stake", EUR, 6, 2),
            bar("revenue_by_region", "ds_at_risk", "region", "Region", "revenue_at_stake_eur",
                "Annual revenue at stake by region", EUR, 0, 5),
            bar("customers_by_region", "ds_at_risk", "region", "Region", "customers",
                "At-risk customers by region", None, 6, 5),
        ]},
        {"name": "segments", "displayName": "Segments overview", "pageType": "PAGE_TYPE_CANVAS",
         "layoutVersion": "GRID_V1", "layout": [
            text_widget("segments_title", ["## Segments overview\n", "\n",
                                           "All customers by segment, tariff and billing disputes."], 0, 2),
            bar("customers_by_segment", "ds_segments", "consumption_profile", "Segment", "customers",
                "Customers by segment", None, 0, 2),
            bar("revenue_by_segment", "ds_segments", "consumption_profile", "Segment", "revenue_at_stake_eur",
                "Annual revenue at stake by segment", EUR, 6, 2),
            table_widget("segments_table", "ds_segments",
                         [("consumption_profile", "Segment"), ("is_flat_tariff", "Flat tariff"),
                          ("has_disputed_bill", "Disputed a bill"), ("customers", "Customers"),
                          ("revenue_at_stake_eur", "Annual revenue at stake (EUR)")], "Detail", 8),
        ]},
    ],
    "uiSettings": {"theme": {
        "canvasBackgroundColor": {"light": "#FCFCFC", "dark": "#1F272D"},
        "widgetBackgroundColor": {"light": "#FFFFFF", "dark": "#11171C"},
        "fontColor": {"light": "#11171C", "dark": "#E8ECF0"},
        "selectionColor": {"light": "#2272B4", "dark": "#8ACAFF"},
        "visualizationColors": ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9"],
        "widgetHeaderAlignment": "LEFT"}},
}

if STEP >= 4:
    for ds in DASHBOARD_JSON["datasets"]:  # every dataset query must run before it goes into the dashboard
        n = spark.sql("".join(ds["queryLines"])).count()
        print(f"  dataset {ds['name']}: {n} rows")
    rest("POST", "/api/2.0/workspace/mkdirs", body={"path": FOLDER})
    body = {"display_name": DASHBOARD, "warehouse_id": WAREHOUSE_ID,
            "serialized_dashboard": json.dumps(DASHBOARD_JSON, ensure_ascii=False)}
    DASHBOARD_ID = find_dashboard()
    if DASHBOARD_ID:
        rest("PATCH", f"/api/2.0/lakeview/dashboards/{DASHBOARD_ID}", body=body)
    else:
        DASHBOARD_ID = rest("POST", "/api/2.0/lakeview/dashboards", body={**body, "parent_path": FOLDER})["dashboard_id"]
    rest("POST", f"/api/2.0/lakeview/dashboards/{DASHBOARD_ID}/published",
         body={"embed_credentials": False, "warehouse_id": WAREHOUSE_ID})
    print(f"✓ step 4: dashboard '{DASHBOARD}' published · {w.config.host}/sql/dashboardsv3/{DASHBOARD_ID}/published")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Steps 6 and 7 (facilitator, account-level)

# COMMAND ----------

print("""Steps 6–7 are account-level: the facilitator does them once, in the UI.
  6 · Domain "Customer Retention": Catalog Explorer → Discover → Domains → create the domain (needs MANAGE DISCOVER),
      add the retention assets (the room schema's certified tables, mv_customer_value, the dashboard).
  7 · Pages (if enabled on the account): attendees draft "At-risk customer", "Revenue at stake" and
      "Retention offer policy"; the facilitator publishes one official set in the "Customer Retention" domain
      (published Pages reach every Genie One user of the account: unpublish them after the event).""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Self-check: the schema is exactly at the requested step, and no step leaks a later step's knowledge

# COMMAND ----------

CHECKS = []


def check(what, ok, detail="", warn=False):
    CHECKS.append((what, "✅" if ok else ("⚠️" if warn else "❌"), str(detail)))


tables_now = {t.name: (t.table_type.value if t.table_type else "") for t in
              w.tables.list(catalog_name=CATALOG, schema_name=SCHEMA)}
check(f"{REF} has 3 rows", spark.table(q(REF)).count() == 3)
certified = {r.table_name for r in spark.sql(f"""SELECT table_name FROM `{CATALOG}`.information_schema.table_tags
    WHERE schema_name = {sql_str(SCHEMA)} AND tag_name = {sql_str(CERT_TAG)} AND tag_value = 'certified'""").collect()}
if CERT_SKIPPED:  # not an error: students cannot certify; the facilitator shows it
    check("certified tables", False, f"{CERT_SKIP_MSG} · now: {sorted(certified) or 'none'}", warn=True)
else:
    check("certified tables", certified == (set(CERTIFIED) if STEP >= 1 else set()), sorted(certified) or "none")

comments = spark.sql(f"""
    SELECT table_name, NULL AS column_name, comment FROM `{CATALOG}`.information_schema.tables
     WHERE table_schema = {sql_str(SCHEMA)} AND comment IS NOT NULL AND table_name <> {sql_str(MV)}
    UNION ALL
    SELECT table_name, column_name, comment FROM `{CATALOG}`.information_schema.columns
     WHERE table_schema = {sql_str(SCHEMA)} AND comment IS NOT NULL AND comment <> '' AND table_name <> {sql_str(MV)}
""").collect()
leaks = [f"{r.table_name}.{r.column_name or '(table)'}" for r in comments
         if re.search(r"at[- ]risk|revenue|\b365\b|retention offer|offer policy", r.comment, re.I)]
check("no business rule in comments", not leaks, ", ".join(leaks) or "clean")
col_comments = {(r.table_name, r.column_name) for r in comments if r.column_name}
expected_cols = set(COLUMN_COMMENTS_1) if STEP >= 1 else {("raw_customers", "target_profile")}
check("column comments as expected", col_comments == expected_cols,
      f"{len(col_comments)} commented columns" + ("" if col_comments == expected_cols else
                                                  f" · unexpected {sorted(col_comments ^ expected_cols)}"))
check(f"metric view {MV}", (MV in tables_now) == (STEP >= 2), "present" if MV in tables_now else "absent")
if STEP >= 2 and MV in tables_now:
    r = spark.sql(f"SELECT MEASURE(customers) AS n, MEASURE(revenue_at_stake_eur) AS eur FROM {q(MV)}").first()
    check("metric view: customers = 10,000", r.n == 10_000, f"{r.n:,} · revenue at stake (all) €{r.eur:,.0f}")
    a = spark.sql(f"SELECT MEASURE(customers) AS n, ROUND(MEASURE(revenue_at_stake_eur), 0) AS eur FROM {q(MV)} "
                  f"WHERE {AT_RISK_WHERE}").first()
    g = spark.sql(AT_RISK_SQL.replace("ORDER BY annual_revenue_at_stake_eur DESC", "")).count()
    check("metric view at-risk slice = graduation SQL", a.n == g, f"{a.n} customers · €{a.eur:,.0f}/yr (SQL: {g})")
check(f"dashboard '{DASHBOARD}'", bool(find_dashboard()) == (STEP >= 4), "present" if find_dashboard() else "absent")
if STEP >= 3:  # read it back by id: a space created seconds ago may not be listed yet
    _sp = rest("GET", f"/api/2.0/genie/spaces/{AGENT_ID}")
    check(f"agent '{AGENT}'", _sp.get("title") == AGENT and MARKER in (_sp.get("description") or ""), "present")
else:
    _left = find_agent()
    check(f"agent '{AGENT}'", _left in (None, TRASHED_AGENT), "absent" if _left in (None, TRASHED_AGENT) else "present")

for c in CHECKS:
    print(f"{c[1]} {c[0]}: {c[2]}")
failed = [c for c in CHECKS if c[1] == "❌"]
warned = [c for c in CHECKS if c[1] == "⚠️"]
SUMMARY = (f"{CATALOG}.{SCHEMA} at step {_step}: ✅ {len(CHECKS) - len(failed) - len(warned)} · ⚠️ {len(warned)} · "
           f"❌ {len(failed)}" + (" · certification skipped (needs data-steward rights)" if CERT_SKIPPED else ""))
print(SUMMARY)
if failed:
    raise AssertionError(SUMMARY)

# COMMAND ----------

dbutils.notebook.exit(json.dumps({"catalog": CATALOG, "schema": SCHEMA, "step": _step, "summary": SUMMARY,
                                  "certification": "skipped" if CERT_SKIPPED else ("done" if STEP >= 1 else "none"),
                                  "checks": [list(c) for c in CHECKS], "folder": FOLDER}, ensure_ascii=False))

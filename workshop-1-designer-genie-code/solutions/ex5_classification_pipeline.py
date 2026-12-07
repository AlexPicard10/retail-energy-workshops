# Reference source of the Lakeflow pipeline `energy_retail_classification_pipeline` (Workshop 1, Ex5).
#
# Scores every customer of gold_customer_energy_profile with the Unity Catalog model
# consumption_classifier@champion (Ex4) and writes the materialized view gold_customer_classifications
# (DATA_CONTRACT.md). The cluster -> label map is read from the model description, never hard-coded.
#
# How to use it (if your Genie Code pipeline does not work, or you fell behind):
#   1. Copy this file into your HOME folder, e.g. /Users/<you>/energy_retail_classification_pipeline/
#      (not inside the Git folder: it is read-only course material).
#   2. + New -> ETL pipeline, named energy_retail_classification_pipeline (serverless), default catalog = your
#      catalog, default schema = your schema; Settings -> Code assets -> Configure paths: use the copied file.
#   3. Settings -> Configuration -> add 2 keys: catalog = your catalog, schema = your schema. This file reads them
#      to find your model (inside a pipeline, current_catalog() is not the pipeline's default catalog).
#   4. Settings -> Pipeline environment -> Edit environment -> Add dependency: mlflow and scikit-learn (pin the
#      version your training notebook printed: scikit-learn==<that version>), so the model loads as trained.
#   5. Run pipeline.

import json

import mlflow
from mlflow import MlflowClient
from pyspark import pipelines as dp
from pyspark.sql import functions as F

# The 5 model features, in model order (DATA_CONTRACT.md); weekend_ratio is not one of them.
FEATURES = [
    "avg_daily_kwh",
    "peak_consumption_pct",
    "seasonal_ratio",
    "consumption_trend",
    "payment_reliability_pct",
]
TARIFF_COLUMNS = ["plan_id", "plan_name", "plan_type", "peak_rate_eur_kwh", "off_peak_rate_eur_kwh", "is_flat_tariff"]
PROFILES = {"Peak Heavy", "Seasonal Spiker", "Green Saver"}

# Pipeline configuration keys (Settings -> Configuration). Required: inside a pipeline, current_catalog() and
# current_schema() return the workspace defaults, not the pipeline's default catalog and schema.
CATALOG = spark.conf.get("catalog", "").strip()
SCHEMA = spark.conf.get("schema", "").strip()
if not CATALOG or not SCHEMA:
    raise ValueError(
        "Add the pipeline configuration keys `catalog` and `schema` (Settings -> Configuration) with your catalog "
        "and schema, then run the pipeline again."
    )
SOURCE_TABLE = f"{CATALOG}.{SCHEMA}.gold_customer_energy_profile"
MODEL_NAME = f"{CATALOG}.{SCHEMA}.consumption_classifier"
MODEL_URI = f"models:/{MODEL_NAME}@champion"

# The registered model description is ONE JSON object {"<cluster_id>": "<label>"} (DATA_CONTRACT.md).
mlflow.set_registry_uri("databricks-uc")
LABELS = json.loads(MlflowClient().get_registered_model(MODEL_NAME).description)
if set(LABELS.values()) != PROFILES:
    raise ValueError(f"{MODEL_NAME} description must map the 3 clusters to {sorted(PROFILES)}, got {LABELS}")

label_of_cluster = F.create_map(*[x for cid, label in LABELS.items() for x in (F.lit(int(cid)), F.lit(label))])
predict_cluster = mlflow.pyfunc.spark_udf(spark, MODEL_URI, result_type="int")


@dp.temporary_view(name="customer_features", comment="Model input: one row per customer, sanity-checked.")
@dp.expect_or_drop("valid_customer_id", "customer_id IS NOT NULL")
@dp.expect_or_drop("positive_consumption", "avg_daily_kwh > 0")
@dp.expect_or_drop("valid_reliability", "payment_reliability_pct BETWEEN 0 AND 100")
def customer_features():
    return spark.read.table(SOURCE_TABLE).select("customer_id", *FEATURES, *TARIFF_COLUMNS)


@dp.materialized_view(
    name="gold_customer_classifications",
    comment=f"Consumption profile of every customer, scored with {MODEL_URI}.",
)
def gold_customer_classifications():
    features = F.struct(*[F.col(c).cast("double").alias(c) for c in FEATURES])
    return (
        spark.read.table("customer_features")
        .withColumn("cluster_id", predict_cluster(features))
        .withColumn("consumption_profile", label_of_cluster[F.col("cluster_id")])
        .select("customer_id", "cluster_id", "consumption_profile", *TARIFF_COLUMNS)
    )

# Databricks notebook source
# MAGIC %md
# MAGIC # Ex4 reference: train and register `consumption_classifier`
# MAGIC
# MAGIC The reference answer to Workshop 1 Ex4, for anyone whose Genie Code run went wrong or who fell behind.
# MAGIC It does exactly what the Ex4 prompt asks:
# MAGIC
# MAGIC 1. reads `<catalog>.<schema>.gold_customer_energy_profile` (Ex2) into pandas, **5 features only**
# MAGIC    (not `weekend_ratio`, never `target_profile`, never topic columns);
# MAGIC 2. fits `StandardScaler` + `KMeans(n_clusters=3, random_state=42)`;
# MAGIC 3. logs the run in the MLflow experiment `/Users/<you>/energy_consumption_classifier` (silhouette, inertia,
# MAGIC    3 figures, the model with a signature);
# MAGIC 4. names the clusters with the label rule of `DATA_CONTRACT.md`;
# MAGIC 5. registers `<catalog>.<schema>.consumption_classifier` in Unity Catalog, writes the cluster → label map as
# MAGIC    **one JSON object** in the model description and points the alias **`champion`** at the new version.
# MAGIC
# MAGIC **How to run**: connect to **Serverless**, check the `catalog` / `schema` widgets, then **Run all** (2–3 minutes).
# MAGIC Re-running is safe: it adds a model version and moves `champion` to it.
# MAGIC
# MAGIC Do not edit this notebook in the Git folder (it is course material): **File → Clone** it to your home folder
# MAGIC first if you want to change it.

# COMMAND ----------

# MAGIC %pip install -q -U "mlflow>=2.16" scikit-learn matplotlib

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import re

dbutils.widgets.text("catalog", "retail_energy_workshops", "catalog")
_user = spark.sql("SELECT current_user()").first()[0]
dbutils.widgets.text("schema", "energy_" + re.sub(r"[^a-z0-9_]", "_", _user.split("@")[0].lower()), "schema")
dbutils.widgets.text("experiment", "", "experiment (blank = /Users/<you>/energy_consumption_classifier)")

CATALOG = dbutils.widgets.get("catalog").strip()
SCHEMA = dbutils.widgets.get("schema").strip()
USER = _user

SOURCE_TABLE = f"{CATALOG}.{SCHEMA}.gold_customer_energy_profile"
MODEL_NAME = f"{CATALOG}.{SCHEMA}.consumption_classifier"
MODEL_ALIAS = "champion"
EXPERIMENT = dbutils.widgets.get("experiment").strip() or f"/Users/{USER}/energy_consumption_classifier"

# The 5 model features, in model order (DATA_CONTRACT.md). Nothing else goes into the model. weekend_ratio stays in
# the profile table but is left out: it mostly separates business from home customers.
FEATURES = [
    "avg_daily_kwh",
    "peak_consumption_pct",
    "seasonal_ratio",
    "consumption_trend",
    "payment_reliability_pct",
]
PROFILES = ["Peak Heavy", "Seasonal Spiker", "Green Saver"]

print(f"source     {SOURCE_TABLE}")
print(f"model      {MODEL_NAME}@{MODEL_ALIAS}")
print(f"experiment {EXPERIMENT}")

# COMMAND ----------

# MAGIC %md ## 1 · Data: the 5 features of every customer

# COMMAND ----------

pdf = spark.table(SOURCE_TABLE).select("customer_id", *FEATURES).toPandas()
X = pdf[FEATURES].astype("float64")  # Designer may write DECIMAL; scikit-learn and the signature want floats

n_null = int(X.isna().any(axis=1).sum())
if n_null:
    raise ValueError(
        f"{n_null} customers have a null feature in {SOURCE_TABLE}. Re-run the Ex2 Output on the full data "
        "(a preview never writes) or use the Ex2 SQL fallback, then run this notebook again."
    )
print(f"{len(X):,} customers × {len(FEATURES)} features")
display(X.describe().T)

# COMMAND ----------

# MAGIC %md ## 2 · Model: StandardScaler + KMeans(k = 3)

# COMMAND ----------

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

model = Pipeline([
    ("scaler", StandardScaler()),
    ("kmeans", KMeans(n_clusters=3, n_init=10, random_state=42)),
])
cluster_ids = model.fit_predict(X)
X_scaled = model.named_steps["scaler"].transform(X)

silhouette = float(silhouette_score(X_scaled, cluster_ids))
inertia = float(model.named_steps["kmeans"].inertia_)
print(f"silhouette {silhouette:.3f} · inertia {inertia:,.0f}")

# COMMAND ----------

# MAGIC %md ## 3 · Labels: the rule of the data contract
# MAGIC
# MAGIC Highest mean `peak_consumption_pct` → **Peak Heavy**; of the two others, highest mean `seasonal_ratio` →
# MAGIC **Seasonal Spiker**; the last → **Green Saver**. Cluster ids are arbitrary, so the rule runs on the means.

# COMMAND ----------

means = X.assign(cluster_id=cluster_ids).groupby("cluster_id")[FEATURES].mean()

peak_heavy = int(means["peak_consumption_pct"].idxmax())
others = means.drop(index=peak_heavy)
seasonal_spiker = int(others["seasonal_ratio"].idxmax())
green_saver = int(others.drop(index=seasonal_spiker).index[0])

label_map = {str(peak_heavy): "Peak Heavy", str(seasonal_spiker): "Seasonal Spiker", str(green_saver): "Green Saver"}
assert sorted(label_map.values()) == sorted(PROFILES)

summary = means.copy()
summary.insert(0, "label", [label_map[str(i)] for i in summary.index])
summary.insert(1, "customers", X.assign(cluster_id=cluster_ids).groupby("cluster_id").size())
display(summary.reset_index())

# COMMAND ----------

# MAGIC %md ## 4 · Figures

# COMMAND ----------

import matplotlib.pyplot as plt
from sklearn.decomposition import PCA

order = [peak_heavy, seasonal_spiker, green_saver]
names = [label_map[str(i)] for i in order]
colors = {peak_heavy: "#d62728", seasonal_spiker: "#1f77b4", green_saver: "#2ca02c"}

# Cluster centres in real units, coloured by z-score so features with different units stay comparable.
centres = means.loc[order, FEATURES]
z = (centres - X.mean()) / X.std()
fig_heatmap, ax = plt.subplots(figsize=(11, 3.2))
im = ax.imshow(z.values, cmap="coolwarm", vmin=-2, vmax=2, aspect="auto")
ax.set_xticks(range(len(FEATURES)), FEATURES, rotation=30, ha="right")
ax.set_yticks(range(len(order)), [f"{i} · {n}" for i, n in zip(order, names)])
for r in range(len(order)):
    for c in range(len(FEATURES)):
        ax.text(c, r, f"{centres.values[r, c]:.2f}", ha="center", va="center", fontsize=9)
ax.set_title("Cluster centres (real units; colour = z-score)")
fig_heatmap.colorbar(im, ax=ax, fraction=0.025)
fig_heatmap.tight_layout()

fig_box, axes = plt.subplots(2, 3, figsize=(13, 7))
for ax in axes.ravel()[len(FEATURES):]:
    ax.axis("off")
for ax, feature in zip(axes.ravel(), FEATURES):
    ax.boxplot([X.loc[cluster_ids == i, feature] for i in order], showfliers=False)
    ax.set_xticks(range(1, len(order) + 1), names, rotation=15)
    ax.set_title(feature)
fig_box.suptitle("Feature distributions by cluster")
fig_box.tight_layout()

xy = PCA(n_components=2, random_state=42).fit_transform(X_scaled)
fig_pca, ax = plt.subplots(figsize=(7, 6))
for i, n in zip(order, names):
    sel = cluster_ids == i
    ax.scatter(xy[sel, 0], xy[sel, 1], s=4, alpha=0.5, color=colors[i], label=f"{i} · {n}")
ax.set_xlabel("PC1")
ax.set_ylabel("PC2")
ax.set_title("PCA projection of the scaled features")
ax.legend(markerscale=4)
fig_pca.tight_layout()

# COMMAND ----------

# MAGIC %md ## 5 · Track, register, describe, alias

# COMMAND ----------

import json

import mlflow
import sklearn
from mlflow import MlflowClient
from mlflow.models import infer_signature

mlflow.set_registry_uri("databricks-uc")
mlflow.set_experiment(EXPERIMENT)

signature = infer_signature(X.head(200), model.predict(X.head(200)))
log_kwargs = {"name": "model"} if int(mlflow.__version__.split(".")[0]) >= 3 else {"artifact_path": "model"}

with mlflow.start_run(run_name="kmeans_k3") as run:
    mlflow.log_params({
        "features": ",".join(FEATURES),
        "n_clusters": 3,
        "n_init": 10,
        "random_state": 42,
        "source_table": SOURCE_TABLE,
        "rows": len(X),
    })
    mlflow.log_metrics({"silhouette": silhouette, "inertia": inertia})
    mlflow.log_dict(label_map, "cluster_labels.json")
    mlflow.log_figure(fig_heatmap, "cluster_centers_heatmap.png")
    mlflow.log_figure(fig_box, "feature_boxplots.png")
    mlflow.log_figure(fig_pca, "pca_projection.png")
    model_info = mlflow.sklearn.log_model(model, signature=signature, input_example=X.head(5), **log_kwargs)

version = mlflow.register_model(model_info.model_uri, MODEL_NAME)

client = MlflowClient()
# The description holds ONE JSON object and nothing else: the pipeline (Ex5) reads it with json.loads.
client.update_registered_model(MODEL_NAME, description=json.dumps(label_map, sort_keys=True))
client.set_registered_model_alias(MODEL_NAME, MODEL_ALIAS, version.version)
client.update_model_version(
    MODEL_NAME, version.version,
    description=f"KMeans k=3 on {SOURCE_TABLE} ({len(X):,} rows), silhouette {silhouette:.3f}, scikit-learn {sklearn.__version__}",
)

# COMMAND ----------

# MAGIC %md ## 6 · Check

# COMMAND ----------

registered = client.get_registered_model(MODEL_NAME)
mapping = json.loads(registered.description)
champion = client.get_model_version_by_alias(MODEL_NAME, MODEL_ALIAS)
assert sorted(mapping.values()) == sorted(PROFILES), mapping

print(f"model       {MODEL_NAME}")
print(f"version     {version.version}  (alias {MODEL_ALIAS} → {champion.version})")
print(f"description {registered.description}")
print(f"run         {run.info.run_id} in {EXPERIMENT}")
print(f"sklearn     {sklearn.__version__}  ← use the same version in the pipeline environment (Ex5)")
print()
for cid, label in sorted(mapping.items()):
    print(f"  cluster {cid} → {label:<16} {int((cluster_ids == int(cid)).sum()):>6,} customers")

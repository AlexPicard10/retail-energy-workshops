# Workshop 1 · Facilitator notes

Lakeflow Designer + Genie Code, about 2 hours, English. Attendees go from 5 raw files to a retention call list. The
step-by-step content lives in the `energy-workshops` App (and in `GUIDE.md`, generated from it). Open the App with
`?facilitator=1` to see timings and talking points next to each exercise.

These notes cover what the App does not: preparing the room, the timing, the numbers to expect, how to unblock
people, teardown, and what to re-check in the dry run.

## 1. At a glance

| | |
|---|---|
| Attendees build | visual data prep `energy_customer_360` (3 Outputs), model `consumption_classifier` (Unity Catalog, alias `champion`), pipeline `energy_retail_classification_pipeline`, the retention list |
| Each attendee works in | their own schema `<CATALOG>.energy_<login>` in the shared catalog `retail_energy_workshops`, and their own home folder |
| Course material | the repo, cloned by each attendee as a **Git folder** in their home. It is read-only: attendee work goes **outside** it |
| Escape hatches | an SQL fallback for every Designer step (`solutions/`), a reference training notebook, a reference pipeline source, and `setup/01_fast_forward_to_w2` (all Workshop 1 outputs in about 5 minutes) |
| Not in Workshop 1 | AI/BI dashboards, Genie Q&A. They are Workshop 2, which starts from these tables |

## 2. Before the event

### One week before: workspace readiness (organiser + facilitator)

- [ ] **Catalog grant** for attendees on `retail_energy_workshops`: `USE CATALOG` + `CREATE SCHEMA`.
- [ ] **SQL warehouse** sized for the room. The Serverless Starter Warehouse is Small with 1 cluster: 30
      people running checks at once will queue.
- [ ] **Lakeflow Designer** available to attendees: **+ New → Visual data prep** shows up.
- [ ] **Genie Code** available (top bar button and the prompt above the Designer canvas).
- [ ] **AI Functions**: `SELECT ai_classify('My bill is far too high', '["billing dispute","general feedback"]')`
      returns a label on the attendee warehouse.
- [ ] **Serverless** notebooks, jobs and pipelines work for a non-admin user.
- [ ] The repo is published and `<REPO_URL>` is set in the App config. A test user can clone it with
      **+ New → More → Git folder**.
- [ ] The App `energy-workshops` is deployed and every attendee can open it. The first visit shows a
      **Permission Requested · energy-workshops** consent screen (identity only: name and e-mail): attendees click
      **Authorize**, once.
- [ ] Workshop 2 the same week? Prepare the room schema `energy_room` (see `workshop-2-aibi-genie/README.md`).

### 2–3 days before: dry run (one person, as a non-admin attendee, about 2h)

Run the whole workshop from the App, in a fresh schema, exactly as attendees will. Tick the
[dry-run checklist](#9-dry-run-checklist) as you go and write down:

- [ ] the time each exercise really takes (adjust §3);
- [ ] the numbers you get at each checkpoint (compare with §5);
- [ ] any UI label that differs from the App text (report them to the workshop maintainers);
- [ ] how long `ai_classify` takes on the 80 messages, and the first pipeline update.

Then tear down (`setup/00_load_raw_data`, `mode = teardown_all`) and delete the visual data prep.

### On the day, 30 minutes before

- [ ] Open the App with `?facilitator=1`, and the workspace, on the projector.
- [ ] Warm up the SQL warehouse (run any query).
- [ ] Have `setup/01_fast_forward_to_w2` and the `solutions/` folder open in your own Git folder.
- [ ] If you pushed a last-minute fix to the repo, tell attendees to **Pull** their Git folder.

## 3. Timing (2 hours)

| Clock | Module | Min | Where | Must be done before moving on |
|---|---|---|---|---|
| 0:00 | Welcome: the brief | 10 | App | profile drawer filled (catalog, schema) |
| 0:10 | Setup: Git folder, Genie Code skills, Run all `00_load_raw_data` | 10 | notebook | `raw_*` tables exist |
| 0:20 | Ex1 · Sources and exploration | 10 | Designer | 5 Sources named right |
| 0:30 | Ex2 · Customer energy profile | 25 | Designer + Genie Code | `gold_customer_energy_profile` written (10,000 rows) |
| 0:55 | Ex3 · AI topics | 20 | Designer | `silver_message_topics` (80) + `gold_customer_topics` (9,250) |
| 1:15 | Break | 5 | | anyone behind runs a fallback now (§6) |
| 1:20 | Ex4 · Train K-Means with Genie Code | 20 | notebook | model with alias `champion` + JSON description |
| 1:40 | Ex5 · Inference pipeline with Genie Code | 15 | pipeline | `gold_customer_classifications` (10,000) |
| 1:55 | Graduation: contract check + retention list | 5 | notebook + SQL | no ❌ |
| 2:00 | Wrap-up and bridge to Workshop 2 | 5 | App | |

The plan is 125 minutes with the break. Where to cut if you run late:

- Ex1 is the cheapest to shorten: demo the folder trap and the sampled preview on the projector, attendees add their
  Sources.
- In Ex3, give branch B's Genie Code prompt (App, Ex3 payloads) instead of building it by hand.
- Past 1:30 with Ex4 not started, run Ex4 as a demo and have attendees run the reference notebook (§6).
- The bonus exercises are for fast attendees and for after the session. Never present them to the whole room.

## 4. Module notes

The talking points are in the App (`?facilitator=1`). Below: the one message per module, and where people get stuck.

**Welcome.** The story: Peak Heavy customers on a flat tariff who already disputed a bill are the most valuable and
the most likely to leave, and nobody sees it because it sits in 5 files nobody joined. Insist on the profile drawer:
every copy button depends on the right catalog and schema.

**Setup.** Stuck points: no `CREATE SCHEMA` grant (fix it for the room, not per person); "schema owned by someone
else" (two people with the same login prefix: change the `schema` widget **and** the App profile); the AI Dev Kit
installer failing (skip it, Genie Code works without the skills).

**Ex1.** Two lessons, both shown on the projector:

1. *The folder trap*: in **Browse existing data**, the **Use this folder** button reads and combines every file in the
   folder. Each file has its own subfolder for that reason; click the file.
2. *Previews are samples*: the toolbar says **Preview: First 1000 rows**. The consumption preview covers 3 customers.
   This explains every "null" in Ex2. Never switch to **All rows** on 3.65 M readings.

Plant the seed: `anomaly_flag` (486 customers). Don't fix it; bonus 3 pays it off.

**Ex2.** Do the hand-built part (Prepare, Join, Select) together, then let everyone send the Genie Code prompt. What
to watch:

- Genie Code adding **SQL** or **Python** operators: send the follow-up prompt from the App.
- Genie Code editing `customer_tariff` or a Source: **Undo**, or compare in **Version history**.
- People "fixing" nulls in the preview: stop them, then **Run up to this operator** on `profile_final`.
- The Output: **Table**, **Mode = Create or replace**. Nothing is written until a run.
- Sanity means after the run: `weekend_ratio` ≈ 0.99 (≈ 0.40 = sums instead of averages), `seasonal_ratio` ≈ 2.84
  (≈ 2.98 = winter taken as Dec–Feb instead of Nov–Feb), `peak_consumption_pct` ≈ 67.7, `payment_reliability_pct` ≈ 78.6.

**Ex3.** The key message is *Unique before AI*: 30,000 interactions, 80 distinct messages, 375× fewer AI calls. With
a full room on one workspace, that is also what keeps everyone under the Foundation Model API rate limits.

The second message is that labels need definitions. The Designer AI Function takes label *names* only. With names
only, `ai_classify` tags "Can you explain my bill for the month of March?" (×4 months) and "Estimate far too high
compared to my actual consumption." as *billing dispute*: 12 messages instead of 7, and the retention list grows from
86 to about 137 customers. The App therefore has attendees paste an expression in **Column to classify** that
prepends a one-line definition of each label (§10). Ask the room to filter `message_topics` on `billing dispute`:
everyone should see the same 7 messages. If time allows, show the "names only" version on the projector first: it is
a good AI-governance moment.

Two other stuck points: the Unique **Order by** chip starts *ascending*, so it must be clicked to sort descending
(otherwise the oldest message is kept, and the topic mix differs from the neighbour's). And the **Split join**'s
left-only output must be empty after **Run all**.

**Ex4.** Genie Code in a notebook: the right-rail **Genie Code** pane, **New chat**. There is no mode to switch: it
writes and runs the cells by itself and comments each step (about 5 minutes in the dry run). Make sure people click
**Accept all cells** at the end, or the cells stay pending. The prompt pins the 5 features (not `weekend_ratio`), the label rule
and the description format, because Ex5 and Workshop 2 depend on them. If someone's Peak Heavy has only ~1,600
customers, `weekend_ratio` went into the model: K-Means found the business customers instead. That makes a good
stretch question for fast attendees. Stuck points: Genie Code using `target_profile` (stop it, it is the
generator's answer key); `Decimal` errors (cast to float); a prose description instead of a bare JSON object (send the
follow-up prompt, or edit it in Catalog Explorer); no `champion` alias.

Facilitator-only spoiler: the generator planted exactly 3 profiles. Don't say it before the clusters appear.

**Ex5.** Create the pipeline from the UI first (**+ New → ETL pipeline**: it is created at once, with the
*workspace default* catalog and schema, so the catalog/schema button next to the name must be changed), then let
Genie Code write the file. Add `mlflow` and `scikit-learn` in **Settings → Pipeline environment** (**Save & apply**)
before Genie Code runs it; applying it on the empty pipeline leaves one harmless "no tables" error. Close the
Settings panel first: it covers the Genie Code pane. Check the code
on the projector: `from pyspark import pipelines as dp`, 3 `@dp.expect_or_drop`, the model URI ending in `@champion`,
and the label map read from the model description. The first update takes 2–5 minutes, so fill the wait with the
lineage message.

**Graduation.** `02_validate_contract` on everyone's schema, then the retention query. Read a few attendees' numbers
out loud. They will be close, not identical (§5).

**Wrap-up.** Show the lineage graph from `gold_customer_classifications`. Ask people to **keep their schema** if they
come to Workshop 2.

## 5. Numbers to expect

From `app/src/content/checkpoints.json` (computed from the shipped data by `scripts/compute_checkpoints.py`):

| Checkpoint | Value |
|---|---|
| customers / consumption rows / bills / interactions | 10,000 / 3,650,000 / 120,000 / 30,000 |
| distinct messages (Unique) · AI-call reduction | 80 · 375× |
| customers contacted / never contacted | 9,250 / 750 |
| flat-tariff plans / customers | 2 (PLAN-09, PLAN-11) / 1,006 |
| `peak_consumption_pct ≥ 75` · … ∧ flat tariff | 4,364 · 454 |
| anomaly customers | 486 (262 spike, 224 flatline) |
| messages labelled `billing dispute` | 7 |
| Peak Heavy cluster (5-feature K-Means) | ≈ 4,468 |
| retention (b) *ever disputed*, proxy | ≈ 86 customers · ≈ €303,199 / year |
| retention (a) *latest disputed*, proxy | ≈ 18 customers · ≈ €53,221 / year |

Why attendees' numbers differ from the proxy:

- **AI labels.** The proxy uses the source system's `interaction.category`. With the label definitions (§10),
  `ai_classify` agrees on the 7 dispute messages in most runs. One stray borderline label, typically "Estimate far
  too high…", moves (b) from 86 to about 113. Without definitions (label names only), expect about 137 /
  €516,543.
- **K-Means.** The proxy uses the generator's `target_profile` (4,367 peak-heavy). The model uses 5 features
  (`weekend_ratio` is left out because it isolates the business customers). Expect Peak Heavy
  ≈ 4,468 and, with the label definitions, retention (b) ≈ 88 customers (reference run), close to the
  proxy's 86. With `weekend_ratio` in the model, Peak Heavy drops to about 1,618 and (b) to about 41.

## 6. Catch-up playbook (fast-forward)

Use the break at 1:15 as the catch-up point. The App shows every fallback under each exercise, and the files are in
`workshop-1-designer-genie-code/solutions/` in everyone's Git folder.

| Behind on | Fastest unblock (≈ time) | What they keep |
|---|---|---|
| Ex1: volume Sources slow or broken | Use the `raw_*` tables as Sources, same operator names (2 min) | the whole Designer path |
| Ex2: Genie Code failed or slow | On the canvas: a **SQL** operator `profile_final` with `ex2c_profile_final.sql`, then Guardrails + Output (3 min). Out of time: run `ex2_gold_customer_energy_profile.sql` in the SQL editor (1 min) | Ex3 still in Designer |
| Ex3: AI Function errors | A **SQL** operator `message_topics` with `ex3a_message_topics.sql` (2 min). Or both tables from the SQL editor: `ex3_silver_message_topics.sql` then `ex3_gold_customer_topics.sql` (2 min) | Ex4/Ex5 with Genie Code |
| Ex3: AI Functions unavailable for the room | `ex3a_message_topics_no_ai.sql` (maps `interaction.category`). Facilitator decision | same tables, no AI |
| Ex4: Genie Code failed | Run `solutions/ex4_train_consumption_classifier` from the Git folder, widgets `catalog` / `schema` (3 min) | Ex5 with Genie Code |
| Ex5: pipeline failed | Copy `solutions/ex5_classification_pipeline.py` to the home folder, use it as the pipeline source, add the configuration keys `catalog` / `schema` and the environment dependencies, run (5 min) | graduation |
| More than 20 minutes behind | `setup/01_fast_forward_to_w2` on their schema (≈ 5 min): it builds every Workshop 1 output. They then follow the remaining exercises as a read-along, or redo one on top | graduation, Workshop 2 |

Fast-forward caveats: it **replaces** the tier-1 tables and moves `champion` to a new model version. If the attendee
already ran their own pipeline, `gold_customer_classifications` is managed by that pipeline: keep it, or delete the
pipeline first. The visual data prep is never touched.

## 7. Troubleshooting (room-level)

| Symptom | Likely cause | Fix |
|---|---|---|
| The App shows a blank page or a **Permission Requested** screen | first visit: the App asks to read the attendee's identity | click **Authorize** (once per user). It shares only name and e-mail, to pre-fill the schema; the App has no data access |
| Many attendees get `PERMISSION_DENIED` on CREATE SCHEMA | catalog grant missing | grant `USE CATALOG`, `CREATE SCHEMA` on `retail_energy_workshops` to the attendee group |
| SQL checks hang for everyone | warehouse queueing | scale the warehouse (max clusters), or ask people to run checks one exercise later |
| Null topics, `topic_ai_error` filled, many people at once | Foundation Model API rate limits | wait a minute and **Re-run preview**; the Unique keeps it to 80 calls per attendee |
| No **Visual data prep** in **+ New** | Designer not enabled for the user | workspace admin setting; meanwhile pair with a neighbour |
| No Genie Code | Genie Code disabled for the user or the workspace | the Designer still works without it (manual operators, SQL fallbacks); use the reference notebook and pipeline for Ex4/Ex5 |
| Everyone's Ex2 preview "looks broken" | sampled previews | explain once on the projector (Ex1 lesson 2) |
| UI label differs from the App | Designer UI changed since the dry run | say so, give the new label, report it after the session |
| "Pull" fails in a Git folder | the attendee edited files inside it | **Clone** their changes to the home folder, discard in the Git folder, Pull |

## 8. Teardown

Per attendee (they can do it themselves, it only touches their own objects):

1. `setup/00_load_raw_data` with `mode = teardown_w1` (keeps the raw data, for Workshop 2 or a redo) or
   `mode = teardown_all` + the schema name in `confirm` (drops the schema).
2. Delete the visual data prep: **⋮ → Move to trash** (or `databricks workspace delete "/Workspace/Users/<user>/energy_customer_360.designer.ipynb"`).
3. Delete or pause any **Schedule** they created (bonus 2): **Schedule → ⋮ → Delete**, or in **Jobs & Pipelines**.
4. **+ New → ETL pipeline** creates a *New Pipeline <date>* folder in the home folder (it keeps that name after the
   pipeline is renamed). `teardown_w1` deletes the pipeline, not that folder, so delete it in the UI
   (**⋮ → Move to trash**). The training notebook `energy_train_consumption_classifier` is theirs to keep or delete.

Facilitator, after the event:

- [ ] List leftover attendee schemas: `SHOW SCHEMAS IN retail_energy_workshops LIKE 'energy_*'`. Drop only after the
      agreed retention period, and only schemas of this event.
- [ ] Remove the attendee grant on the catalog if the catalog is not reused.
- [ ] Check for running schedules: **Jobs & Pipelines**, filter on `energy_`.
- [ ] Workshop 2 done too? Drop `energy_room`.

## 9. Dry-run checklist

**Dry run of 2026-12-02** (one non-admin-like attendee, fresh schema, public Git folder, Designer + Genie Code, no
fallbacks): every exercise produced the contract tables and `02_validate_contract` showed **✅ 144 · ⚠️ 0 · ❌ 0**,
retention (b) **88 / €305,402**, (a) **19 / €54,606**. Measured: load (teardown + load) 102 s · Ex2 Output run 55 s ·
Ex3 **Run all** 135 s · Ex4 Genie Code ≈ 5 min · Ex5 Genie Code + update ≈ 3 min · validator 77 s.

Verified in that run: Git folder dialog (provider and name auto-filled); Source **Browse existing data** (the
`raw_data` volume is listed after the tables), **Use this folder**, JSON auto-detection, operators auto-named after the
file; **Prepare → Formula** (Expression + New column name); Genie Code on the canvas (review bar **Reject / Accept**,
no SQL or Python operator); **Materialized View** greyed out on Outputs → **Table**, **Mode = Create or replace**;
**Run up to this operator** on an Output writes the table; the AI Function **Column to classify** expression editor
accepts the `concat(…)` expression → exactly 7 `billing dispute` messages; Unique **Order by** descending (0 rows that
are not the latest interaction); Genie Code in a notebook (no mode toggle, **Accept all cells**); **+ New → ETL
pipeline** (default location must be changed), **Settings → Pipeline environment → Save & apply**, **Create with Genie
Code**, `spark_udf` loads the model with `mlflow` + `scikit-learn`; the reference notebook and the reference pipeline
(with the `catalog` / `schema` configuration keys) run green.

Seen in the dry run, and already in the App:

- Genie Code once joined the three profile inputs in **one** Join. A Join with three or more inputs is always an
  inner join, even though Genie Code's summary said "left join". On the shipped data it still gives 10,000 rows. The
  prompt now asks for two separate two-input Left joins.
- Pipeline root folders keep the name *New Pipeline <date>* after the pipeline is renamed: include them in teardown.

Still to check before the event:

- [ ] App first visit as a non-admin attendee: the **Permission Requested · energy-workshops** screen appears,
      **Authorize** works, and the profile drawer is pre-filled with the attendee's schema (not tested: the consent
      is per user).
- [ ] The whole flow as a real **non-admin** attendee (the dry run used the catalog owner): `CREATE SCHEMA`, model
      registration and the pipeline in their own schema without extra grants.
- [ ] Ex1: **Open results table side panel** shows the column distributions; the 3.65 M-row CSV preview speed.
- [ ] Ex2: the hand-built **Join** + **Select** (Start with no columns, Rename) by hand. The dry run used precise Genie
      Code prompts for them and for the Guardrails configurations.
- [ ] Ex3: the hand-built branch B (the dry run used the App's optional Genie Code prompt) and the **Split join**
      output names on the canvas.
- [ ] Bonus 1–3: **Visualization** Counter/Bar, **Schedule** + **Pause**, **Version history** diff, **Parameters → Use
      a parameter** on the Output **Location**.

## 10. Reference: topic labels

Labels (exact text): `billing dispute`, `service outage`, `tariff inquiry`, `meter issue`, `general feedback`.

Designer AI Function, **Column to classify** expression (the App's copy button holds the exact text):

```sql
concat('Energy supplier customer message. Labels: billing dispute = contests the amount of a bill; tariff inquiry = a question about offers, contracts, moving or explaining a bill; meter issue = meter fault, Linky installation or estimated reading; service outage = power cut or voltage problem; general feedback = opinion, praise, app or service review. Message: ', raw_message)
```

SQL fallbacks (`solutions/ex3a_message_topics.sql`, `ex3_silver_message_topics.sql`) use `ai_classify` v2.1 with one
description per label, which tagged exactly the 7 dispute messages in 3 out of 3 runs on the workshop workspace.

No-AI mapping (`ex3a_message_topics_no_ai.sql`, same as `setup/01_fast_forward_to_w2` with
`topic_mode = deterministic`): `billing_dispute` → billing dispute · `outage`, `voltage_quality` → service outage ·
`tariff_change`, `contract_info`, `consumption_question` → tariff inquiry · `meter_issue`, `meter_installation`,
`estimated_reading` → meter issue · everything else → general feedback.

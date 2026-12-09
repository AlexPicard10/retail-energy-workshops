# Workshop 1: Teach Genie One your business (start here)

Monday morning, the Head of Retention opens **Genie One** and asks one question: *who are our at-risk customers, how
much annual revenue is at stake in each region, and what should we offer them?* On the bare data products (the
tables and the model the fast-forward builds for you), Genie One answers confidently and wrongly. It has no idea what "at risk" means at your company, so it invents a definition
(a churn score, about 904 customers), invents a revenue formula and has nothing to say about offers. Over about two
hours you put that knowledge into the platform, one asset at a time: comments, a metric view, a Genie Agent, a
dashboard, a domain and Pages. After each step you ask the **same question again** and watch the answer move to the
company's real numbers (about 88 customers and €305k a year on the reference data). The last step opens the
**ontology** behind the answer and shows which asset taught Genie One which piece.

The step-by-step instructions, copy-paste payloads and the scorecard are in the **energy-workshops** App
(Workshop 1 track). This page is the overview, the setup and the catch-up.

Placeholders: `<CATALOG>` is the workshop catalog (default `retail_energy_workshops`), `<SCHEMA>` is your schema
(default `energy_<your login>`, for example `energy_ab1234`), `<login>` is the part of your e-mail before `@`. The
notebooks fill catalog and schema in as widgets for you.

## Before you start

- **Your schema gets the data products, the same way for everybody** (≈ 8 min): `setup/00_load_raw_data` (mode
  `load`, safe to re-run), then `setup/01_fast_forward` (`topic_mode = ai`). It builds the gold tables, the K-Means
  model and the classifications; its last cell runs `setup/02_validate_contract` and fails on any ❌. In Workshop 2
  you build the same data products by hand. Did Workshop 2 in this schema before? The fast-forward replaces your
  tables and deletes your Ex5 pipeline: its materialized view `gold_customer_classifications` must become a plain
  table (the pipeline code stays in your home folder).

  Then run `setup/03_genie_assets` with **Build up to step** = `base` (the default). It adds the offers table
  `ref_retention_offers` and resets the metadata, so everybody starts Workshop 1 from the same place.
- **A SQL warehouse.** Genie One, the metric view, the dashboard and the agent run on the workshop SQL warehouse. You
  need `CAN USE` on it. If Genie One says it has no warehouse, ask the facilitator.
- **Genie One.** Open it from the workspace (`<WORKSPACE_URL>/one`) and check that you can start a chat.
- **The repo as a Git folder** in your home (**+ New → More → Git folder**, paste the repo URL, or **Pull** if you
  already cloned it). Create everything you build (dashboard, agent, queries) **outside** the Git folder.

## The two golden rules

1. **A new chat for every question.** Genie One remembers your earlier conversations. If you continue a chat, or drop
   the first sentence, it anchors on its first answer and ignores what you added since.
2. **Always the same scope**, pasted in full: "the data and assets of `<CATALOG>.<SCHEMA>`". Without it, Genie One
   searches everything you can read, including other teams' real data, and your answer depends on what else is in the
   account.

The text to paste, unchanged, at every re-ask (the App fills in your catalog and schema):

```text
Start from scratch and do not reuse my earlier conversations. Look only at the data and assets of <CATALOG>.<SCHEMA> (tables, metric views, dashboards and Genie agents built on it): who are our at-risk customers, how much annual revenue is at stake in each region, and what retention offer should we make to each of them?
```

## The steps (≈ 2 h)

| # | Min | Step | You add | What Genie One does next time |
|---|---|---|---|---|
| 0 | 10 | **Baseline** | nothing: ask, then read the steps of the answer and its sources | uses the churn score: ≈ 904 customers, confident and wrong |
| 1 | 15 | **Comments** | table and column comments that say what the data *means* (Catalog Explorer, *AI generate* then edit); the facilitator demonstrates certification | stops using the churn score, but still invents a definition (a different one each time) |
| 2 | 15 | **Metric view** | `mv_customer_value`: the governed measure `revenue_at_stake_eur` and its synonyms ("revenue at risk", "money on the table") | uses the governed revenue formula (after a few minutes), still no at-risk definition |
| 3 | 15 | **Genie Agent** | "Retention Analyst – `<login>`": the retention team's at-risk rule, offer policy and two trusted SQL examples; test it directly | the agent itself answers right: ≈ 88 customers, ≈ €305k, the offer |
| 4 | 15 | **Dashboard** | "Retention cockpit – `<login>`" on the metric view, with *Ask Genie* (meanwhile Genie One indexes your agent) | no change: a walk-through |
| 5 | 5 | **Re-ask** | nothing: new chat, same text | **delegates to your agent** (a call to Retention Analyst in the steps of the answer) → ≈ 88, ≈ €305k, the offer |
| 6 | 10 | **Domain** (facilitator) | domain "Customer Retention" in Discover, grouping the official assets | no change: organisation |
| 7 | 15 | **Pages** (if enabled) | drafts "At-risk customer", "Revenue at stake", "Retention offer policy" | the company definitions become citable sources |
| 8 | 10 | **Ontology** | nothing: open the citations and map each one to the asset that produced it, then ask an *unseen* question | — |

**Pages depend on an account preview.** Knowledge Pages must be enabled for the account by an account admin. If
step 7 shows "Knowledge pages are not enabled for this account", follow the facilitator's explanation and go on to
step 8. Published Pages reach every Genie One user of the account, so attendees keep theirs as drafts; the facilitator
publishes one official set and unpublishes it after the session.

### Score each answer

After each ask, tick the scorecard in the App:

| Criterion | Right when… |
|---|---|
| definition | the at-risk rule used is **Peak Heavy ∧ flat tariff ∧ ever disputed a bill**, never `churn_risk_score`, `target_profile` or the latest message only |
| count | the number of at-risk customers equals your truth (≈ 88 on the reference data) |
| revenue | the annual revenue at stake equals your truth (≈ €305,402 a year), from the governed measure |
| offer | each at-risk customer gets the offer of their segment from `ref_retention_offers` (Peak Heavy → *Offre Heures Creuses Plus*, PLAN-06) |
| delegated | from step 5: the steps of the answer show a call to your Retention Analyst agent |

The truth is the same for everybody, because the fast-forward builds the same data: **88 customers · €305,402 a
year**. Do **not** run the at-risk query before the step-0 ask: Genie One learns from the queries you run, and would
answer from your own SQL (the fast-forward's contract check skips its retention list for the same reason). Run it at
the wrap-up, to check Genie One's final answer on your own tables:

```sql
SELECT p.region, COUNT(*) AS at_risk_customers,
       ROUND(SUM(p.avg_daily_kwh * 365 * p.peak_rate_eur_kwh), 0) AS annual_revenue_at_stake_eur
FROM <CATALOG>.<SCHEMA>.gold_customer_classifications k
JOIN <CATALOG>.<SCHEMA>.gold_customer_energy_profile p ON p.customer_id = k.customer_id
WHERE k.consumption_profile = 'Peak Heavy'
  AND p.is_flat_tariff
  AND k.customer_id IN (SELECT i.customer_id
                        FROM <CATALOG>.<SCHEMA>.raw_customer_interactions i
                        JOIN <CATALOG>.<SCHEMA>.silver_message_topics s ON s.raw_message = i.raw_message
                        WHERE s.topic = 'billing dispute')
GROUP BY ROLLUP(p.region)
ORDER BY annual_revenue_at_stake_eur DESC;
```

The row with an empty region is the total. Your numbers can differ a little from the reference ones: they depend on
your own model and AI labels.

## Catch-up: `setup/03_genie_assets`

Late, or one step broke? `setup/03_genie_assets` builds your schema **exactly** at a given step. It resets the
metadata, builds every asset up to that step, and removes the later-step assets. The agent and the dashboard are
removed (to the trash) only if this notebook created them; the metric view `mv_customer_value` and all comments are
reset whoever made them, since they share the names of the step assets. Re-running it is safe. Attach to
**Serverless**, set **Build up to step** (default `base`), then **Run all** (1–2 minutes).

The notebook uses the same step numbers as the App. Pick the step you have just finished:

| Build up to step | What exists afterwards (cumulative) |
|---|---|
| `base` | `ref_retention_offers`, technical comments only, nothing certified: ready for step 0 |
| `1 · comments` | + the data-semantics comments (and certification, see below) |
| `2 · metric view` | + `mv_customer_value` |
| `3 · agent` | + "Retention Analyst – `<login>`", not shared |
| `4 · dashboard` or `all` | + "Retention cockpit – `<login>`", published, visible to you only: ready for step 5 |
| — | steps 6–8 add no schema asset: the domain and Pages are account-level (the notebook prints the facilitator's instructions) |

- **Certification is skipped for students.** Certifying a table needs data-steward rights on the
  `system.certification_status` tag policy. Without them the notebook prints
  `certification skipped: needs data-steward rights on system.certification_status (facilitator demo)`,
  shows one ⚠️ and builds everything else. That ⚠️ is expected.
- **Give the agent time.** Genie One needs 15–20 minutes to index a new agent before it can delegate to it at step 5.
  If you catch up late, build `3 · agent` first (it does not need the dashboard) and read steps 2–4 in the App while
  it is indexed. Facilitators build their demo schema with `all` at least 20 minutes before step 5.
- The notebook ends with a self-check (no ❌ expected), including a check that no comment carries a business rule: in
  this workshop, the at-risk rule belongs to the agent and the Pages, the revenue formula to the metric view.

## What Workshop 1 builds on

All objects are in `<CATALOG>.<SCHEMA>`. Row counts are exact for the shipped data; full rules in
[`DATA_CONTRACT.md`](../DATA_CONTRACT.md).

| Object | Rows | Content |
|---|---|---|
| `raw_customers`, `raw_consumption`, `raw_billing`, `raw_tariff_plans`, `raw_customer_interactions` | 10,000 · 3,650,000 · 120,000 · 11 · 30,000 | the 5 raw files as typed tables |
| `gold_customer_energy_profile` | 10,000 | one row per customer: consumption and billing metrics, tariff, `is_flat_tariff` |
| `silver_message_topics` | 80 | topic of each distinct message (7 are `billing dispute`) |
| `gold_customer_topics` | 9,250 | each contacted customer's latest interaction and its topic |
| `gold_customer_classifications` | 10,000 | `consumption_profile` (Peak Heavy, Seasonal Spiker, Green Saver) from the K-Means model, tariff pass-through |
| model `consumption_classifier` | | Unity Catalog model, alias `champion`; its description maps cluster ids to labels |
| `ref_retention_offers` (Workshop 1, step 0) | 3 | one retention offer per segment |
| `mv_customer_value` (Workshop 1, step 2) | | metric view: `customers`, `revenue_at_stake_eur`; dimensions region, segment, plan, flat tariff, disputed a bill |

Do not use `raw_customers.target_profile` (the data generator's ground truth) or `churn_risk_score` (a synthetic
score) for analysis. Spotting that Genie One uses them at step 0 is part of the exercise.

## Facilitator: shared demo schema

Every attendee needs their **own** schema: from step 1 on, they write comments and create assets on their own tables.
A facilitator-owned schema (for example `energy_room`, built with the loader, the fast-forward and
`setup/03_genie_assets` `all`, with `SELECT` granted to attendees) is useful as the demo and as a reference to compare
with. Attendees read it but never write to it. Grant that `SELECT` only after step 0: Genie One's knowledge
snippets learned on the demo tables reach everyone who can read them, and would warm up the cold baseline.

## Clean up

`setup/00_load_raw_data` has two clean-up modes, and both touch only your own objects:

- `mode = teardown_w1` removes the data products **and the Workshop 1 assets built on them**: the metric view
  `mv_customer_value`, `ref_retention_offers`, the "Retention cockpit" dashboard and the "Retention Analyst" agent.
  The raw data stays: Workshop 2 starts with this mode, then builds the data products again by hand.
- `mode = teardown_all`, with your schema name typed in the `confirm` widget, drops the whole schema and removes the
  same dashboard and agent.

Remove yourself what lives outside your schema: your Page drafts, your Genie One chats if you want, and the visual data
prep `energy_customer_360` from Workshop 2.

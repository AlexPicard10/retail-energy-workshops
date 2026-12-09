# Facilitator notes · Workshop 1 and Workshop 2

Play them in this order, in the same schema: **Workshop 1 · Teach Genie One your business** (part 1, below), then
**Workshop 2 · Lakeflow Designer + Genie Code** ([part 2](#workshop-2--lakeflow-designer--genie-code)). Workshop 1
starts from the data products the fast-forward builds; Workshop 2 resets them (`00_load_raw_data`,
`mode = teardown_w1`) and builds them by hand.

The step-by-step content lives in the `energy-workshops` App (and in each folder's `GUIDE.md`, generated from it).
Open the App with `?facilitator=1` to see timings and talking points next to each exercise.

These notes cover what the App does not: preparing the room, the timing, the numbers to expect, how to unblock
people, teardown, and what to re-check in the dry run.

---

# Workshop 1 · Teach Genie One your business

About 2 hours, English. Attendees ask **Genie One** one business question ("who are our at-risk customers, how much
annual revenue is at stake in each region, and what retention offer should we make to each of them?"), then add
context to the platform one asset at a time and ask again after each step, in a **new chat** every time. The answer
moves from a confident guess to the governed answer. The App's Workshop 1 track has every step, payload and the
scorecard; open it with `?facilitator=1` for the talking points.

It is played **first**, on purpose: Workshop 2 has attendees compute the at-risk rule themselves (graduation SQL,
retention list), and Genie One's ontology learns it from that activity as knowledge snippets. Played after Workshop 2,
step 0 would no longer be cold.

## 1.1 Before the event

- [ ] Workspace readiness (catalog grant, SQL warehouse, App deployed, consent screen): the list in §2.2 serves both
      workshops; do it before Workshop 1.
- [ ] One start for everybody: `00_load_raw_data` + `01_fast_forward` (≈ 8 min, its last cell runs
      `02_validate_contract`). Start it while you introduce the workshop. If an attendee did Workshop 2 in that schema
      before, it deletes their Ex5 pipeline: a pipeline-owned materialized view cannot become the plain table
      Workshop 1 needs.
- [ ] Attendees have **CAN USE** on the workshop SQL warehouse (Genie One, the agent and the dashboard all need one).
- [ ] **Genie budget (D-7)**: Genie One and Genie Agents can be capped by an **account budget** (a Unity Gateway
      budget on the tag `databricks-product = genie`, with **Block usage** and per-user thresholds; see the Databricks
      docs on Genie budgets). Ask the account admin to check **account console → Usage → Budgets** for such a budget
      and, if there is one, to add an **override for the attendee group** on the event day. Once blocked, a user gets
      "You've reached your budget. Contact your admin to request a budget increase." Human users have a free monthly
      allowance, service principals none; daily thresholds reset at 00:00 UTC. Measured: a service principal was
      blocked after about 25 heavy questions.
- [ ] **Pages**: check that Knowledge Pages are enabled on the account (a preview an account admin turns on in the
      account console → Previews). Measured: a non-admin can create and delete a **draft** Page in the default
      **General** domain, with no domain rights. Off → step 7 becomes your explanation (see §1.5).
- [ ] **Domain**: you hold MANAGE DISCOVER (account level) to create the "Customer Retention" domain in step 6.
- [ ] **Certification**: you hold data-steward rights on the `system.certification_status` tag policy, for the
      step-1 demo. Attendees cannot certify.
- [ ] **Rehearse with a fresh user** (no Genie One history). Genie One recalls your earlier conversations, and its
      ontology keeps **knowledge snippets** learned from the SQL, dashboards and agents run on tables you can read
      (seen 2026-12-07: 20 snippets spelling out the at-risk rule, even after `03_genie_assets base`). There is no API to
      delete them: with your usual account step 0 is never cold. A fresh schema helps only partly (Genie One then
      skips snippets of other schemas, but still lists them).
- [ ] Grant attendees `SELECT` on your demo schema only **after step 0**: snippets learned on it reach anyone who can
      read it.
- [ ] **Check the cold baseline with a different person** (a colleague's non-admin login, or the test SP once it has a
      Genie budget override), on a fresh schema. An RBAC role is not enough: rehearsing as `role-…` (2026-12-09),
      Genie One still showed 20 snippets learned from *your* query history (source "Query history", author = you),
      even on a schema dropped days before. Snippets cannot be deleted.
- [ ] Prepare your **demo schema with its agent at least 20 minutes before step 5** (`setup/03_genie_assets`, **Build up
      to step** = `3 · agent`, or `all` for the dashboard too), so you can show the delegation on the projector even if
      attendees' agents are still being indexed.

## 1.2 Timing (about 2 hours)

| Clock | Step | Min | Watch out for |
|---|---|---|---|
| 0:00 | Start here: load + fast-forward, for everybody | 10 | ≈ 8 min: start it first, introduce meanwhile |
| 0:10 | 0 · Baseline (`03_genie_assets` `step = base`, first ask) | 10 | everyone pastes the **whole** text in a **new** chat |
| 0:20 | 1 · Comments (+ your certification demo) | 15 | meaning only, no business rule |
| 0:35 | 2 · Metric view | 15 | ask only once it is a few minutes old |
| 0:50 | 3 · Genie Agent, tested directly | 15 | **note the creation time**: indexing takes 15–20 min |
| 1:05 | 4 · Dashboard (while the agent is indexed) | 15 | no Genie One effect: it is the product walk-through |
| 1:20 | 5 · Re-ask | 5 | ≥ 20 min after step 3; no delegation yet → wait 5 min, new chat |
| 1:25 | 6 · Domain (you) | 10 | account-level: attendees watch |
| 1:35 | 7 · Pages (drafts), then re-ask | 15 | drafts only, never **Publish**; click the citation in the answer |
| 1:50 | 8 · Ontology | 5 | no new question: map each citation of the step-7 answer to its asset |
| 1:55 | Wrap-up: where each kind of knowledge belongs + the unseen question | 5 | new chat, same first sentence; bridge to Workshop 2 (keep the schema) |

The order is deliberate: the agent (step 3) comes **before** the dashboard (step 4) so that Genie One has had about
20 minutes to index it when people re-ask in step 5.

**Keep the number of questions low.** Every re-ask is a heavy question for Genie One (10–25 internal steps). The
flow needs 6 Genie One questions (steps 0, 1, 2, 5 and 7, and the unseen question of the wrap-up) plus the 2 test
questions to the agent in step 3: 8 in all. Ask attendees not to add more: extra questions eat into the Genie budget
(see §1.1) and leave them stuck before the wrap-up.

## 1.3 The four traps (explain them at step 0)

1. **Memory**: Genie One recalls your past conversations (no off switch). Every re-ask = a **new chat** + the first
   sentence "Start from scratch and do not reuse my earlier conversations…". Otherwise the first answer anchors
   every later one and the new asset is ignored.
2. **Scope**: the question names "the data and assets of `<catalog>.<schema>`", never "the tables". Unscoped, Genie
   One searched the whole account and answered from another team's real customer catalog. "The tables" made it
   ignore the metric view and the agent.
3. **Index lag**: a new metric view is found after a few minutes, a new Genie Agent after about 15–20 minutes, a
   draft Page within minutes (no lag measured).
4. **Learned queries**: Genie One's ontology also learns from the SQL people run. Nobody runs the at-risk query before
   the step-0 ask: the App gives the truth to score against, the fast-forward's contract check skips its retention
   list (`retention_list = no`), and the at-risk query comes only at the wrap-up. Seen 2026-12-09: after running it,
   Genie One answered step 0 correctly at once, citing "ontology snippets".

## 1.4 What to expect at each step (measured with a clean student-like user)

| Step | Genie One's "at risk" | Customers · revenue | What changed |
|---|---|---|---|
| 0 baseline | `churn_risk_score ≥ 0.70` | ≈ 904 · ≈ €89M | nothing to go on: a confident guess; the offer is already right (`ref_retention_offers`) |
| 1 comments | invented (no churn score any more) | e.g. 3,454 · €17M | comments are read and obeyed; without a definition it improvises |
| 2 metric view (a few min old) | still invented | e.g. 6,674 · €23M | the governed revenue formula is used; "at risk" still missing |
| 3 agent, asked directly | Peak Heavy ∧ flat ∧ ever disputed | **88 · €305,402** | the team's playbook knows the rule |
| 4 dashboard | — | — | no Genie One effect in any run |
| 5 re-ask (agent ≈ 20 min old) | delegated to the agent | **88 · €305,402** + offer | routing: Genie One hands the question to the agent |
| 7 draft Pages | the Page's definition, **cited inline** (a citation after each sentence) | **88 · €305,402** + offer | modeled knowledge: each Page quoted as a source, used within minutes |

Pages alone are enough: on a schema at step 2 (comments + metric view, **no agent**), the three draft Pages gave
4/4 at +3 and +12 minutes, each cited inline, against 1/4 for the same schema without them. At step 7 the numbers
are already right (step 5), so the new thing to show is the citation of the Page.

The strongest teaching moment: **without a governed definition, Genie One invents a different "at risk" every
time** (904 → 3,454 → 6,674 → …). Ask two attendees to read their numbers out loud at step 1 or 2.

The truth is the same for everybody (88 · €305,402: the fast-forward builds the same data). The at-risk query
runs only at the wrap-up (it is also the Workshop 2 graduation query): never before the step-0 ask. The App shows the estimate
from the shipped data (≈ 86 customers, ≈ €303,199 a year, from the generator's answer key); the measured runs in
this table, on a reference schema with a real model and AI labels, gave 88 · €305,402. Expect the same range.

## 1.5 Your demos

- **Certification** (step 1): run the "certify the 5 tables" SQL of the App on your demo schema, show the
  *Certified* badge in Catalog Explorer, and say why it is a data-steward right.
- **The comment shortcut** (step 1): on your demo schema, write the whole at-risk rule into the table comment of
  `gold_customer_classifications` and re-ask: Genie One gets everything right. Then ask the room who owns that
  comment and who reviews it. Put the plain comment back afterwards: re-run `03_genie_assets` on your schema at the
  step your demo needs (any step from `1 · comments` on rewrites the comments).
- **Domain** (step 6): in **Discover**, **Create domain** → **Customer Retention**, add the certified tables, the
  metric view and the dashboard of your demo schema; then open it with the room under **Browse by domain**.
  **View recommended domains** shows the domains Genie suggests from the catalog: worth a look, create only yours.
- **Pages** (step 7): attendees draft their own three Pages (drafts are used only in their owner's Genie One
  conversations, so they never leak to a neighbour). Make them click the citation in the answer. Publishing
  reaches **every** Genie One user of the account: nobody publishes during the workshop; if you want one official
  set afterwards, that is a governance decision for the data owners.
- **Pages off on a workspace**: show the three Page texts from the App and explain what they would add: the
  at-risk definition, today known only to each attendee's agent, becomes a company-wide, owned and citable
  definition, so Genie One answers correctly even for people who have no agent (measured: 4/4 without an agent).

## 1.6 Catch-up

`setup/03_genie_assets` builds a schema at a given step (cumulative, idempotent). A lower step trashes the agent and
the dashboard only if the notebook created them, and resets the metric view and all comments whoever made them. Its
**Build up to step** values are the App's step numbers: `base` (the default), `1 · comments`, `2 · metric view`,
`3 · agent`, `4 · dashboard`, `all` (bare digits work too). Certification is skipped for students (⚠️, expected).
If the room is late at step 2, have the stragglers run `3 · agent` right away: their agent then has time to be
indexed before step 5, and they can still read through steps 2–4 in the App. The notebook builds nothing for steps 6 (domain,
account-level) and 7 (Pages, drafted by each attendee in the UI): it only prints your instructions for them.

## 1.7 Troubleshooting (room-level)

| Symptom | Likely cause | Fix |
|---|---|---|
| Everyone gets the same answer at every step | old chat continued, or the first sentence dropped | new chat, paste the whole text |
| An answer about another country, currency or company | the scope was removed from the question | paste the full text again |
| No delegation at step 5 | agent not indexed yet (< 15–20 min) | wait, re-ask in a new chat; show your demo schema meanwhile |
| Genie One "has no warehouse" | CAN USE missing | grant it on the workshop warehouse |
| `PERMISSION_DENIED` on certification | expected for students | your demo |
| No **Create page** in Discover, or "Knowledge pages are not enabled for this account" | Pages preview off | step 7 = your explanation |
| "You've reached your budget. Contact your admin to request a budget increase." | the account's Genie budget blocks this user (see §1.1) | the attendee pairs with a neighbour, or watches your screen, for the remaining re-asks. Do not send them to their Genie Agent instead: agents count against the same budget (tag `genie`) |

## 1.8 Cleanup

Attendees going on to Workshop 2 skip item 1: its setup runs `teardown_w1` for them. Per attendee:

1. `setup/00_load_raw_data` with `mode = teardown_w1` removes the Workshop 1 objects too: the metric view,
   `ref_retention_offers`, the Genie Agent whose description carries `[energy_w2 <catalog>.<schema>]`, the
   catch-up dashboard in `/Users/<user>/energy_w2/<schema>/`, and a "Retention cockpit…" dashboard built in the UI
   anywhere in the attendee's home folder (up to 3 folders deep), only if one of its datasets reads this schema.
   `mode = teardown_all` drops the schema.
2. An agent without the marker in its description, or a dashboard renamed to something else, is not found: delete
   it in the UI (**Move to trash**).
3. Draft Pages: each attendee deletes their own (open the Page → **More actions → Delete**).

Facilitator, after the event:

- [ ] Delete the **Customer Retention** domain.
- [ ] Unpublish and delete any published Pages.
- [ ] Drop the room schema (`energy_room`) and your demo schema; remove the attendee grants if the catalog is not
      reused.

## 1.9 Dry-run checklist (Workshop 1)

The App's labels below were checked in the UI. Re-check them the day before: the products change often.

- [ ] **Catalog Explorer** (step 1): **AI generate** sits in the table's **Columns** card (not next to the
      description) and opens **Edit column comments**, one suggestion per column → **Save all**. Table descriptions:
      **Edit description** under **About this table**.
- [ ] **+ New → Metric view** (step 2): **Create metric view** (name, catalog, schema) → the editor opens on **UI** →
      switch to **YAML**, replace the prefilled `version: '1.1'` with the App's YAML → **Save** (otherwise the SQL
      statement).
- [ ] **+ New → Genie Agent** (step 3): **Select tables manually** → **Connect your data** (the **Metric views**
      filter finds the metric view) → **Create manually**. The agent opens with an AI name and description. Then
      **Configure → About** (**Edit About this agent**: Name, Default warehouse; **Edit Description**: the marker;
      **Edit Common questions**), **Instructions** (**General Instructions**), **Examples** (**Add → Example query**:
      Instruction title + SQL). An agent built in the UI has **no folder**: teardown finds it by its name and the
      marker in its description.
- [ ] **+ New → Dashboard** (step 4): created as "New Dashboard" + date in the home folder (it can stay there:
      teardown finds it by its "Retention cockpit…" name and its datasets), renamed by its title; **Data → Add SQL
      dataset** (the editor starts on another catalog: the App's SQL uses full names); **Publish** with **Share data
      permission (default)**; **View published** → **Genie Code** answers questions about the dashboard.
- [ ] Genie One (`/one`): how the answer shows its steps (search, assets opened, SQL, delegation to the agent).
- [ ] **Discover** (step 6): **Create domain**, **View recommended domains**, **Browse by domain**. Attendees look
      only.
- [ ] **Pages** (step 7): **Discover → Create → Create page**; title, **Domain** = **General**, **Synonyms** (**Add
      synonym**, Enter, one at a time), **Description**; the **Page body** starts with *Definition* / *Business use*:
      select all and paste, the Markdown becomes headings, bold and lists; **Save as draft** → a **Draft** badge, with
      **Edit**, **Publish** (never during the workshop) and **More actions** (**Delete**). In Genie One each sentence
      carries a citation that opens a card (Page, domain, owner, synonyms, **View full page**), and **Genie Ontology**
      under the answer lists the Pages. When the preview is off, Discover has no **Create page**.
- [ ] Timing of the agent indexing on the day (15–20 min measured).

---

# Workshop 2 · Lakeflow Designer + Genie Code

**Workshop 2**: Lakeflow Designer + Genie Code, about 2 hours, English. Played after Workshop 1, in the same schema:
attendees rebuild by hand the data products Workshop 1 started from, from 5 raw files to a retention call list.
Open the App's Workshop 2 track with `?facilitator=1` for timings and talking points next to each exercise.

## 2.1 At a glance

| | |
|---|---|
| Attendees build | visual data prep `energy_customer_360` (3 Outputs), model `consumption_classifier` (Unity Catalog, alias `champion`), pipeline `energy_retail_classification_pipeline`, the retention list |
| Each attendee works in | their own schema `<CATALOG>.energy_<login>` in the shared catalog `retail_energy_workshops`, and their own home folder |
| Course material | the repo, cloned by each attendee as a **Git folder** in their home. It is read-only: attendee work goes **outside** it |
| Escape hatches | an SQL fallback for every Designer step (`solutions/`), a reference training notebook, a reference pipeline source, and `setup/01_fast_forward` (all the data products in about 5 minutes) |
| Not in Workshop 2 | AI/BI dashboards, Genie One. They are Workshop 1, played first on the same data products (built for it by the fast-forward) |

## 2.2 Before the event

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
- [ ] Workshop 1 (Genie One) comes first, on the same schemas: its own checklist is in part 1 (§1.1), its demo
      schema `energy_room` in `workshop-1-aibi-genie/README.md`.

### 2–3 days before: dry run (one person, as a non-admin attendee, about 2h)

Run the whole workshop from the App, in a fresh schema, exactly as attendees will. Tick the
[dry-run checklist](#29-dry-run-checklist) as you go and write down:

- [ ] the time each exercise really takes (adjust §2.3);
- [ ] the numbers you get at each checkpoint (compare with §2.5);
- [ ] any UI label that differs from the App text (report them to the workshop maintainers);
- [ ] how long `ai_classify` takes on the 80 messages, and the first pipeline update.

Then tear down (`setup/00_load_raw_data`, `mode = teardown_all`) and delete the visual data prep.

### On the day, 30 minutes before

- [ ] Open the App with `?facilitator=1`, and the workspace, on the projector.
- [ ] Warm up the SQL warehouse (run any query).
- [ ] Have `setup/01_fast_forward` and the `solutions/` folder open in your own Git folder.
- [ ] If you pushed a last-minute fix to the repo, tell attendees to **Pull** their Git folder.

## 2.3 Timing (2 hours)

| Clock | Module | Min | Where | Must be done before moving on |
|---|---|---|---|---|
| 0:00 | Welcome: the brief | 10 | App | profile drawer filled (catalog, schema) |
| 0:10 | Setup: Pull the Git folder, Genie Code skills, `00_load_raw_data` `teardown_w1` then `load` | 10 | notebook | `raw_*` tables exist, no gold table left |
| 0:20 | Ex1 · Sources and exploration | 10 | Designer | 5 Sources named right |
| 0:30 | Ex2 · Customer energy profile | 25 | Designer + Genie Code | `gold_customer_energy_profile` written (10,000 rows) |
| 0:55 | Ex3 · AI topics | 20 | Designer | `silver_message_topics` (80) + `gold_customer_topics` (9,250) |
| 1:15 | Break | 5 | | anyone behind runs a fallback now (§2.6) |
| 1:20 | Ex4 · Train K-Means with Genie Code | 20 | notebook | model with alias `champion` + JSON description |
| 1:40 | Ex5 · Inference pipeline with Genie Code | 15 | pipeline | `gold_customer_classifications` (10,000) |
| 1:55 | Graduation: contract check + retention list | 5 | notebook + SQL | no ❌ |
| 2:00 | Wrap-up | 5 | App | |

The plan is 125 minutes with the break. Where to cut if you run late:

- Ex1 is the cheapest to shorten: demo the folder trap and the sampled preview on the projector, attendees add their
  Sources.
- In Ex3, give branch B's Genie Code prompt (App, Ex3 payloads) instead of building it by hand.
- Past 1:30 with Ex4 not started, run Ex4 as a demo and have attendees run the reference notebook (§2.6).
- The bonus exercises are for fast attendees and for after the session. Never present them to the whole room.

## 2.4 Module notes

The talking points are in the App (`?facilitator=1`). Below: the one message per module, and where people get stuck.

**Welcome.** The story: Peak Heavy customers on a flat tariff who already disputed a bill are the most valuable and
the most likely to leave, and nobody sees it because it sits in 5 files nobody joined. Insist on the profile drawer:
every copy button depends on the right catalog and schema.

**Setup.** Workshop 2 starts by resetting the schema Workshop 1 used: `00_load_raw_data` with `mode = teardown_w1`
(removes the data products, the model, the pipeline and the Workshop 1 metric view, agent and dashboard; keeps the
raw data), then `mode = load`. Attendees already have the Git folder from Workshop 1: they click **Pull**. Stuck
points: no `CREATE SCHEMA` grant (fix it for the room, not per person); "schema owned by someone
else" (two people with the same login prefix: change the `schema` widget **and** the App profile); the AI Dev Kit
installer failing (skip it, Genie Code works without the skills).

The skills are the **official Databricks skills** from `github.com/databricks/databricks-agent-skills`. The AI Dev Kit
notebook is only the way to copy them into `/Users/<user>/.assistant/skills/` for Genie Code (`databricks aitools
install` targets local coding agents, not Genie Code). The App pins the Databricks source to one release tag
(`SKILLS_TAG` in `app/src/content/workshop1.ts`, today `v0.2.62`); the MLflow source stays on `main`. **D-1:** run the
installer once with the pinned block on the event workspace; if it fails, bump the tag (one constant) or tell the
room to skip the step. The installer calls GitHub's anonymous API (≈ 60 requests per hour per network): if 20 people
start it at once and some get HTTP 403 or 429, they retry at the break.

**Why `raw_*` tables if Ex1 uses the files?** They are typed copies of the 5 files, kept as a safety net (Designer
fallback when a file loads badly, the SQL fallbacks, the graduation query) and used by the fast-forward and Workshop 1.
In Designer's **Browse existing data** they are listed *above* the `raw_data` volume: say out loud "pick the file in the
volume, not the table". If someone used a table, it is not wrong (same data, already typed); let them carry on.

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
- Guardrails: only **3 checks** (Ex2) and **2** (Ex3), each one tied to a real mistake: Unique `customer_id` (join
  before aggregate), Minimum rows 10000 (inner join), `peak_consumption_pct` 0–100 (share as 0–1); in Ex3 Accepted
  values on the AI `topic` and Unique `customer_id`. The full contract (columns, types, nulls) is checked by
  `02_validate_contract` at graduation, so nobody has to click it in.
- The Output: **Table**, **Mode = Create or replace**. Nothing is written until a run.
- The Output must start from the Guardrails **Passed** output, not **Failed**: from Failed the table is created but
  stays empty (seen in a real run). Same in Ex3 with `topics_checks`.
- Sanity means after the run: `weekend_ratio` ≈ 0.99 (≈ 0.40 = sums instead of averages), `seasonal_ratio` ≈ 2.84
  (≈ 2.98 = winter taken as Dec–Feb instead of Nov–Feb), `peak_consumption_pct` ≈ 67.7, `payment_reliability_pct` ≈ 78.6.

**Ex3.** The key message is *Unique before AI*: 30,000 interactions, 80 distinct messages, 375× fewer AI calls. With
a full room on one workspace, that is also what keeps everyone under the Foundation Model API rate limits.

The second message is that labels need definitions. The Designer AI Function takes label *names* only. With names
only, `ai_classify` tags "Can you explain my bill for the month of March?" (×4 months) and "Estimate far too high
compared to my actual consumption." as *billing dispute*: 12 messages instead of 7, and the retention list grows from
86 to about 137 customers. The App therefore has attendees paste an expression in **Column to classify** that
prepends a one-line definition of each label (§2.10). Ask the room to filter `message_topics` on `billing dispute`:
everyone should see the same 7 messages. If time allows, show the "names only" version on the projector first: it is
a good AI-governance moment.

Two other stuck points: the Unique **Order by** chip starts *ascending*, so it must be clicked to sort descending
(otherwise the oldest message is kept, and the topic mix differs from the neighbour's). And the **Split join**'s
left-only output must be empty after **Run all**.

**Ex4.** Genie Code in a notebook: the right-rail **Genie Code** pane, **New chat**. There is no mode to switch: it
writes and runs the cells by itself and comments each step (about 5 minutes in the dry run). Make sure people click
**Accept all cells** at the end, or the cells stay pending. The prompt pins the 5 features (not `weekend_ratio`), the label rule
and the description format, because Ex5 and the graduation depend on them. If someone's Peak Heavy has only ~1,600
customers, `weekend_ratio` went into the model: K-Means found the business customers instead. That makes a good
stretch question for fast attendees. Stuck points: Genie Code using `target_profile` (stop it, it is the
generator's answer key); `Decimal` errors (cast to float); a prose description instead of a bare JSON object (send the
follow-up prompt, or edit it in Catalog Explorer); no `champion` alias.

Facilitator-only spoiler: the generator planted exactly 3 profiles. Don't say it before the clusters appear.

**Ex5.** Create the pipeline from the UI first (**+ New → ETL pipeline**: it is created at once, with the
*workspace default* catalog and schema, so the catalog/schema button next to the name must be changed), then let
Genie Code write the file. The prompt also asks it to set **Settings → Pipeline environment** to the model's
own versions (`requirements.txt`: mlflow, scikit-learn, cloudpickle, pinned); in the 2026-12-07 run it did so even
unprompted (*Pipeline settings updated*). If the list stays empty, add `mlflow` and `scikit-learn` by hand.
The training prints `sklearn.__version__`; if the model fails to load, pin that exact version in the pipeline
environment (`scikit-learn==<version>`). A Genie Code remark in Ex4 about a version mismatch with "your
pipeline" is only a heads-up, not an error. The Settings panel covers the Genie Code pane: close it after a
check. Check the code on the projector: `from pyspark import pipelines as dp`, 3 `@dp.expect_or_drop`, the model URI ending in `@champion`,
and the label map read from the model description. The first update takes 2–5 minutes, so fill the wait with the
lineage message.

**Graduation.** `02_validate_contract` on everyone's schema, then the retention query. Read a few attendees' numbers
out loud. They will be close, not identical (§2.5), and close to the ones Genie One gave in Workshop 1.

**Wrap-up.** Show the lineage graph from `gold_customer_classifications`: the data products Workshop 1 started from
are now built by hand, and the attendees know every rule behind them. Cleanup: §2.8.

## 2.5 Numbers to expect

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

- **AI labels.** The proxy uses the source system's `interaction.category`. With the label definitions (§2.10),
  `ai_classify` agrees on the 7 dispute messages in most runs. One stray borderline label, typically "Estimate far
  too high…", moves (b) from 86 to about 113. Without definitions (label names only), expect about 137 /
  €516,543.
- **K-Means.** The proxy uses the generator's `target_profile` (4,367 peak-heavy). The model uses 5 features
  (`weekend_ratio` is left out because it isolates the business customers). Expect Peak Heavy
  ≈ 4,468 and, with the label definitions, retention (b) ≈ 88 customers (reference run), close to the
  proxy's 86. With `weekend_ratio` in the model, Peak Heavy drops to about 1,618 and (b) to about 41.

## 2.6 Catch-up playbook (fast-forward)

Use the break at 1:15 as the catch-up point. The App shows every fallback under each exercise, and the files are in
`workshop-2-designer-genie-code/solutions/` in everyone's Git folder.

| Behind on | Fastest unblock (≈ time) | What they keep |
|---|---|---|
| Ex1: volume Sources slow or broken | Use the `raw_*` tables as Sources, same operator names (2 min) | the whole Designer path |
| Ex2: Genie Code failed or slow | On the canvas: a **SQL** operator `profile_final` with `ex2c_profile_final.sql`, then Guardrails + Output (3 min). Out of time: run `ex2_gold_customer_energy_profile.sql` in the SQL editor (1 min) | Ex3 still in Designer |
| Ex3: AI Function errors | A **SQL** operator `message_topics` with `ex3a_message_topics.sql` (2 min). Or both tables from the SQL editor: `ex3_silver_message_topics.sql` then `ex3_gold_customer_topics.sql` (2 min) | Ex4/Ex5 with Genie Code |
| Ex3: AI Functions unavailable for the room | `ex3a_message_topics_no_ai.sql` (maps `interaction.category`). Facilitator decision | same tables, no AI |
| Ex4: Genie Code failed | Run `solutions/ex4_train_consumption_classifier` from the Git folder, widgets `catalog` / `schema` (3 min) | Ex5 with Genie Code |
| Ex5: pipeline failed | Copy `solutions/ex5_classification_pipeline.py` to the home folder, use it as the pipeline source, add the configuration keys `catalog` / `schema` and the environment dependencies, run (5 min) | graduation |
| More than 20 minutes behind | `setup/01_fast_forward` on their schema (≈ 5 min): it builds all the data products. They then follow the remaining exercises as a read-along, or redo one on top | graduation |

Fast-forward caveats: it **replaces** the tier-1 tables and moves `champion` to a new model version. If the attendee
already ran their own pipeline, the fast-forward deletes it: its materialized view `gold_customer_classifications`
cannot be overwritten (the pipeline code stays in their home folder). The visual data prep is never touched.

## 2.7 Troubleshooting (room-level)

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

## 2.8 Teardown

Per attendee (they can do it themselves, it only touches their own objects):

1. `setup/00_load_raw_data` with `mode = teardown_w1` (keeps the raw data, for a redo) or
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
- [ ] Both workshops done? Drop `energy_room` (the Workshop 1 demo schema).

## 2.9 Dry-run checklist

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
- [ ] Ex1: **Open results table side panel** (last icon at the right of the Preview header, no text label: attendees miss it) shows the column distributions; the 3.65 M-row CSV preview speed.
- [ ] Ex2: the hand-built **Join** + **Select** (Start with no columns, Rename) by hand. The dry run used precise Genie
      Code prompts for them and for the Guardrails configurations.
- [ ] Ex3: the hand-built branch B (the dry run used the App's optional Genie Code prompt) and the **Split join**
      output names on the canvas.
- [ ] Bonus 1–3: **Visualization** Counter/Bar, **Schedule** + **Pause**, **Version history** diff, **Parameters → Use
      a parameter** on the Output **Location**.

## 2.10 Reference: topic labels

Labels (exact text): `billing dispute`, `service outage`, `tariff inquiry`, `meter issue`, `general feedback`.

Designer AI Function, **Column to classify** expression (the App's copy button holds the exact text):

```sql
concat('Energy supplier customer message. Labels: billing dispute = contests the amount of a bill; tariff inquiry = a question about offers, contracts, moving or explaining a bill; meter issue = meter fault, Linky installation or estimated reading; service outage = power cut or voltage problem; general feedback = opinion, praise, app or service review. Message: ', raw_message)
```

SQL fallbacks (`solutions/ex3a_message_topics.sql`, `ex3_silver_message_topics.sql`) use `ai_classify` v2.1 with one
description per label, which tagged exactly the 7 dispute messages in 3 out of 3 runs on the workshop workspace.

No-AI mapping (`ex3a_message_topics_no_ai.sql`, same as `setup/01_fast_forward` with
`topic_mode = deterministic`): `billing_dispute` → billing dispute · `outage`, `voltage_quality` → service outage ·
`tariff_change`, `contract_info`, `consumption_question` → tariff inquiry · `meter_issue`, `meter_installation`,
`estimated_reading` → meter issue · everything else → general feedback.

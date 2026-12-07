# retail-energy-workshops

Hands-on workshops on Databricks for a retail energy supplier. Attendees start from 5 raw files (customers,
daily meter readings, bills, tariff plans, customer interactions) and end with a retention call list.

Play them in this order, in the same schema:

| Track | What attendees do | Folder |
|---|---|---|
| **Workshop 1** · Teach Genie One your business | Ask Genie One one business question, then add context one asset at a time (comments, a metric view, a Genie Agent, a dashboard, a domain, Pages) and watch its answer converge. Starts from the data products, built for you by the fast-forward | [`workshop-1-aibi-genie/`](workshop-1-aibi-genie/) |
| **Workshop 2** · Lakeflow Designer + Genie Code (~2h) | Build the data products yourself: the gold tables in **Lakeflow Designer**, then **Genie Code** to train a K-Means model and build the Lakeflow pipeline that scores every customer | [`workshop-2-designer-genie-code/`](workshop-2-designer-genie-code/) |

A Databricks App (`energy-workshops`, the link is given by your facilitator) walks attendees through each exercise. It only shows
content and has no data access. Progress is kept in the browser.

## Before you start

In the workspace, **+ New → More → Git folder**, paste this repo's URL, and create it in your home folder. Build your
own work (notebooks, visual data prep, pipeline, dashboards) in your home folder, **not** inside the Git folder, so you
can **Pull** updates at any time.

## Run Workshop 1 (Genie One)

1. Open `setup/00_load_raw_data`, check the `catalog` / `schema` widgets, then **Run all**. This creates your
   schema, the `raw_data` volume (one subfolder per file) and the `raw_*` tables.
2. Run `setup/01_fast_forward`: it builds the data products (the gold tables, the model, the classifications) and
   runs `setup/02_validate_contract`, which must show no ❌.
3. Open the App and follow Workshop 1: its step 0 runs `setup/03_genie_assets` with **Build up to step** = `base`.
   The step-by-step guide is also in [`workshop-1-aibi-genie/GUIDE.md`](workshop-1-aibi-genie/GUIDE.md); see also
   [`workshop-1-aibi-genie/README.md`](workshop-1-aibi-genie/README.md).

## Run Workshop 2 (Lakeflow Designer + Genie Code)

1. Start clean: open `setup/00_load_raw_data`, set `mode = teardown_w1` and **Run all**. It removes what Workshop 1
   built in your schema (the data products, the model, the Workshop 1 assets) and keeps the raw data. Then run it
   again with `mode = load`.
2. Open the App and follow Workshop 2. The step-by-step guide is also in
   [`workshop-2-designer-genie-code/GUIDE.md`](workshop-2-designer-genie-code/GUIDE.md).
3. Finish with `setup/02_validate_contract`: every check should be ✅.

## Clean up

`setup/00_load_raw_data` with `mode = teardown_w1` removes the data products and the Workshop 1 assets, and keeps the
raw data. `mode = teardown_all` drops the schema (needs the confirmation widget). Delete the visual data prep
`energy_customer_360` from the workspace UI yourself.

## Docs

- [`DATA_CONTRACT.md`](DATA_CONTRACT.md): the tables, columns and rules of the data products, shared by both workshops

## License

[MIT](LICENSE)

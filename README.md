# retail-energy-workshops

Hands-on workshops on Databricks for a retail energy supplier. Attendees start from 5 raw files (customers,
daily meter readings, bills, tariff plans, customer interactions) and end with a retention call list.

| Track | What attendees do | Folder |
|---|---|---|
| **Workshop 1** (~2h) | Build the gold tables in **Lakeflow Designer**, then use **Genie Code** to train a K-Means model and build the Lakeflow pipeline that scores every customer | [`workshop-1-designer-genie-code/`](workshop-1-designer-genie-code/) |
| **Workshop 2** | Metric Views, AI/BI, Genie Agent and more, built on Workshop 1's outputs. Content is coming; the foundation (data contract, fast-forward) is ready | [`workshop-2-aibi-genie/`](workshop-2-aibi-genie/) |

A Databricks App (`energy-workshops`, the link is given by your facilitator) walks attendees through each exercise. It only shows
content and has no data access. Progress is kept in the browser.

## Run Workshop 1

1. In the workspace, **+ New → More → Git folder**, paste this repo's URL, and create it in your home folder.
   Build your own work (visual data prep, notebooks, pipeline) in your home folder, **not** inside the Git folder,
   so you can **Pull** updates at any time.
2. Open `setup/00_load_raw_data`, check the `catalog` / `schema` widgets, then **Run all**. This creates your
   schema, the `raw_data` volume (one subfolder per file) and the `raw_*` tables.
3. Open the App and follow Workshop 1. The step-by-step guide is also in
   [`workshop-1-designer-genie-code/GUIDE.md`](workshop-1-designer-genie-code/GUIDE.md).
4. Finish with `setup/02_validate_contract`: every check should be ✅.

## Start Workshop 2 (with or without Workshop 1)

Everybody starts from the same schema: run `setup/00_load_raw_data`, then `setup/01_fast_forward_to_w2` (it builds
every Workshop 1 output and runs `setup/02_validate_contract`). After Workshop 1 it replaces your Workshop 1 outputs.
See [`workshop-2-aibi-genie/README.md`](workshop-2-aibi-genie/README.md).

## Clean up

`setup/00_load_raw_data` with `mode = teardown_w1` removes the Workshop 1 outputs and keeps the raw data.
`mode = teardown_all` drops the schema (needs the confirmation widget). Delete the visual data prep
`energy_customer_360` from the workspace UI yourself.

## Docs

- [`DATA_CONTRACT.md`](DATA_CONTRACT.md): the tables, columns and rules shared by Workshop 1 and Workshop 2

## License

[MIT](LICENSE)

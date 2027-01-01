# Capstone Project 5 - Kalaghar Art Exhibition

End-to-end Lakehouse pipeline for the Kalaghar art-exhibition business on Databricks: batch + incremental ingestion, curated tables, a revenue mart, an orchestrated nightly job, monitoring, and Unity Catalog governance. This repo is both the source of truth for the notebooks/scripts and a Databricks Declarative Automation Bundle (DAB) that deploys the pipeline as code.

## Run order

| Step | Folder | What happens |
| --- | --- | --- |
| 1 | `00_setup/` | Catalog `art_exhibition` + schemas raw/clean/mart/ctl; managed volume `ctl.landing` (base/, incremental/) |
| 2 | `01_raw/` | UI upload vs code twin; metadata-driven config (`ctl.ingest_config`); Auto Loader incremental batches with schema evolution; COPY INTO payments |
| 3 | `02_clean/` | Profiling + `ctl.data_issues`; lookup tables; typed rebuilds with idempotent MERGE; payments reconciliation; CUBE/ROLLUP analytics |
| 4 | `03_analytics/` | Parameterised SQL (session variables, EXECUTE IMMEDIATE, IDENTIFIER); Lakeflow SDP pipeline (bronze `clean.tickets_sdp` with expectations -> gold `mart.revenue_per_exhibition`) |
| 5 | `04_production/` | `kalaghar_daily` job: read_config -> for-each ingest (concurrency 3) -> SDP pipeline -> wheel report -> payments primary/fallback -> consolidate / page-oncall -> reconciliation -> assertions; plus `kalaghar_stream_continuous` |
| 6 | `06_monitoring/` | event_log() review, expectation counts, load audit (`mart.v_load_audit`), data-skipping statistics, five data assertions, failure diagnoses |
| 7 | `07_governance/` | Column masks on Email/DOB, uk_team row filter, grants matrix, `system.access.audit` query, sharing + lifecycle write-ups |

## DevOps layout (Section 5)

* `databricks.yml` + `resources/kalaghar_daily.job.yml` - the `kalaghar_daily` job as code, with the `kalaghar_lib` wheel built from source as a bundle artifact and `dev` / `prod` targets (the nightly schedule exists only in prod).
* `src/kalaghar_lib/` - wheel source (`profiling`, `delta_upsert`, `standardise`), `pyproject.toml` for the standard build, and `build_whl.py`, the stdlib-only deterministic builder the bundle uses because jobs compute has no build toolchain.
* `CODEOWNERS` and `.github/PULL_REQUEST_TEMPLATE.md` - review rules for pull requests into `main`.

## Workflow

1. Branch: `git checkout -b feature/<topic>` off `feature/working_branch`
2. Make changes; for bundle edits run `bundle validate --strict --target dev`
3. Push the branch and open a PR against `main` (the template auto-fills; CODEOWNERS requests review)
4. After merge, deploy: `bundle deploy --target prod` (binds to the production `kalaghar_daily` job)


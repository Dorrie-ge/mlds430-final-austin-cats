# Inside the Shelter: Austin Cats

A reproducible API → Snowflake → dbt → Streamlit project, with daily Airflow
orchestration. The study describes **cat intake trends and outcome-status
composition by estimated age at intake** at Austin Animal Center.

## Research questions

1. How do monthly cat intake volumes and age composition change over time?
2. How does the composition of recorded outcomes differ by age at intake?

The source includes both Cat and Kitten records. Recorded outcomes are status
events, not necessarily unique stays. Adoption shares are descriptive shares of
outgoing-status records, not eventual adoption probabilities among admissions.
See [metric definitions](docs/METRICS.md) for denominators, age rules, repeated
statuses, partial months, and limitations.

## Verified execution and observations

Verified on November 23, 2026. The final Airflow run
`final_live_20261123_02` completed all five tasks successfully on the first
attempt (48.495 seconds). dbt built five models and one seed; **52 data tests
passed**, with no warnings/errors. Both manually triggered end-to-end runs
succeeded; unpausing also produced a successful scheduled run.

The final snapshot contains **11,292 intake events and 11,366 outcome status
records**. Independent Python aggregation matched **every monthly-flow and
age/outcome count** in Snowflake. Re-loading the same batch skipped insertion;
raw source keys remain unique. The source gained three intake events between the
initial extraction and the final refresh, rather than merely reusing a fixed file.

In the default completed-month window (June 2025-October 2026), there are 10,103
intake records and 10,439 outgoing-status records. June 2026 has 1,036 intakes,
compared with 352 in February 2026. Adoption statuses represent 62.5% of outcomes
for cats admitted under six months old, compared with 45.4% for the 1-6-year group
and 40.8% for the 7+-year group. These are descriptive event-record shares;
unknown ages, repeated statuses and differing admission cohorts limit interpretation.

The final source has 618 intake and 655 outcome records with unknown/invalid
age, 50 outcome records sharing a stay key, and 8 flagged invalid durations.
No source outcome status is unmapped. See [reconciliation evidence](evidence/independent_reconciliation.json)
and [Airflow task states](evidence/airflow_task_states.json).

![Streamlit live dashboard](evidence/screenshots/02_streamlit_live_overview.png)
![Five-task Airflow success](evidence/screenshots/04_airflow_five_tasks_success.png)

## Architecture

```mermaid
flowchart LR
    A[Current Austin Socrata APIs] --> B[Python ordered cat snapshots]
    B --> C[Validate IDs, counts and checksums]
    C --> D[Snowflake RAW records and batches]
    D --> E[dbt staging and status mapping]
    E --> F[Batch-versioned mart tables]
    F --> G[dbt tests and count reconciliation]
    G --> H[Publish successful batch]
    H --> I[Streamlit read-only dashboard]
    J[Airflow daily at 08:00 America/Chicago] -. orchestrates .-> B
    J -. orchestrates .-> G
```

Airflow actually extracts and loads the data consumed by dbt. A raw batch loads
atomically; the app selects the latest **PUBLISHED** batch. Mart tables retain
earlier batches, so an incomplete refresh does not replace the last good app
data. `max_active_runs=1` serializes DAG runs; the source-key/batch checks make
retries idempotent. See [Airflow setup](airflow/README.md).

## Data sources

- [Current intakes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes/pyqf-r2dc)
- [Current outcomes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes/gsvs-ypi7)
- [Government catalogue description](https://catalog.data.gov/dataset/austin-animal-center-outcomes)

These are the current ShelterBuddy datasets, documented as refreshed hourly
since the May 2025 migration. This project does not mix in the frozen legacy
datasets. It omits animal names and street addresses from its extraction.
Pagination uses explicit ordering and 5,000-row pages; it checks source counts
and update metadata before/after the read, with bounded retries. A full daily
cat snapshot captures historical corrections as well as new records.

## Run the dashboard without Snowflake credentials

Use Python 3.12 in a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-app.txt
streamlit run app.py
```

Open `http://localhost:8501`. Select **Recorded successful run** to use the
included exports from an actual successful Snowflake/dbt execution. This mode
is labeled and does not claim live updates. The two main components are:

- Monthly intake/outcome trend with month-range and age filters; click a month
  to focus the outcome comparison below. Clear the focus to return to the full
  window. Sidebar filter changes reset the chart selection.
- Outcome composition by age with percentage/count switching, explicit sample
  sizes, and count/denominator/share tooltips. Filter-aware peak and adoption-share
  observations are calculated from the selected records.

A definitions/quality panel and two CSV downloads support interpretation. Downloads
include their date/age scope and snapshot batch for reproducibility. The four
headline metrics describe the sidebar date window; a clicked month focuses only
the outcome comparison. Headline cards use two columns on narrow screens.
The app defaults to full interior months; selected boundary months are flagged.
See the [June 2026 linked-view example](evidence/screenshots/06_linked_june_outcomes.png).

## Reproduce the warehouse pipeline

```sh
pip install -r requirements.txt
pip install -e .
```

An authorized administrator first creates a dedicated database, schemas and
service roles using [setup instructions](sql/README.md). Set environment variables
from `.env.example` in your shell; keep keys outside this repository. The app
uses a separate read-only identity. Copy `dbt/profiles.yml.example` to a private
profiles directory and set `PROFILE_DIR` to that directory.

Example with a new batch ID (never reuse an existing ID for different input):

```sh
python -m austin_cats.pipeline extract --batch-id my_run_001
python -m austin_cats.pipeline validate --directory runtime/snapshots/my_run_001
python -m austin_cats.pipeline init
python -m austin_cats.pipeline load --directory runtime/snapshots/my_run_001
dbt build --project-dir dbt --profiles-dir "$PROFILE_DIR" --vars '{"batch_id":"my_run_001"}'
python -m austin_cats.pipeline publish --batch-id my_run_001
dbt docs generate --project-dir dbt --profiles-dir "$PROFILE_DIR" --vars '{"batch_id":"my_run_001"}'
pytest -q
streamlit run app.py
```

Choose **Snowflake · latest published batch** for live warehouse reads. API
errors are failures, never empty successful snapshots. App connection errors
do not silently switch to recorded mode. Snowflake and API usage are subject
to the user's account limits; no new paid subscription is required by this code.

## Models and tests

| Model | Materialization | Purpose |
|---|---|---|
| `outcome_mapping` | Seed table | Explicit raw-status categories |
| `stg_cat_intakes` | View | Typed intake events, estimated age, quality flags |
| `stg_cat_outcomes` | View | Typed outcome statuses, intake age, mapping and flags |
| `mart_cat_monthly_flow` | Incremental table | Counts by batch, month and age |
| `mart_cat_age_outcomes` | Incremental table | Counts by batch, outcome month, age and status |
| `mart_data_quality` | Incremental table | Batch counts and quality metrics |

Tests check uniqueness/non-nullness, accepted age/status categories, raw-event
keys, age flags, nonnegative counts, and raw-to-mart reconciliation. Unknown
source statuses block publication. Build results and genuine execution evidence
are retained in `evidence/`; temporary dbt artifacts stay excluded from Git.

## Repository layout

```text
app.py                 Streamlit dashboard
src/austin_cats/        API extraction, validation, warehouse load, CLI
dbt/                   Staging, seed mapping, mart models, tests and docs
airflow/               Five-task daily DAG and portable Astro configuration
sql/                   Scoped setup templates and grants
tests/                 Snapshot and app interaction checks
data/demo/             Exports from a successful warehouse batch
evidence/              Actual run results, query IDs and UI screenshots
docs/                  Definitions, video outline and submission checklist
```

## Video and submission

See [GitHub upload steps](docs/GITHUB_UPLOAD.md).

Use the [2:40 video outline](docs/VIDEO_OUTLINE.md) to prepare your own narrated
demo, and follow the [submission checklist](docs/SUBMISSION_CHECKLIST.md).
The course requests a GitHub repository URL and a 2-3 minute recording, with
repository access for `adashofdata` and `Hibb-bb`. Files are not automatically
uploaded to GitHub or Canvas by running this project.

## Assistance and ownership

This project was developed with AI assistance for implementation, validation,
documentation, and a reference narration outline. The student should review and
explain the research choices, definitions, findings, and code before submission.

# 2-3 minute walkthrough outline

Target: **2:40**. Use your own wording and record your own narration. This is a
reference outline; verify visible numbers against the selected batch and filters.
Do not claim the local daily scheduler runs when the computer/containers are off.

| Time | Show | Explain |
|---|---|---|
| 0:00-0:20 | App title and two questions | Why you chose shelter cats, what you want to compare, and that this is Austin shelter event data. Add your own motivation. |
| 0:20-0:45 | README architecture diagram | Public Socrata APIs → Python → raw Snowflake batch → dbt → Streamlit. Airflow coordinates the whole refresh. |
| 0:45-1:10 | dbt models and tests | Staging parses JSON and computes age at intake. Mart tables aggregate monthly counts and outcome groups. Explain one test and the publication gate. |
| 1:10-1:40 | Monthly-flow chart | Choose a month range or age group, then click June 2026 in the trend to focus the outcome view. Mention partial months and the difference between records and individual cats. |
| 1:40-2:10 | Outcome composition chart | Show the linked month label, switch Share (%) to Record counts, and point out the visible age-group sample sizes. Say adoption share is among outcome records, not eventual adoption probability. |
| 2:10-2:30 | Airflow success graph and task log | Show the actual five-task live refresh. Explain retries and that failed tests prevent publication. |
| 2:30-2:40 | README or app quality panel | One limitation (unknown birth dates/repeated statuses) and one future improvement. |

Suggested opening to adapt:

“My project examines how cat intake changes over time at Austin Animal Center,
and how recorded outcomes differ by age at intake. I built a reproducible pipeline
that turns two public APIs into tested Snowflake models and an interactive
Streamlit dashboard.”

Suggested engineering explanation:

“Each refresh creates a separate snapshot batch. Airflow extracts both sources,
validates and loads them, then runs dbt models and tests. The dashboard only reads
a published batch, so an incomplete refresh does not replace the last good data.”

Before recording: open the app, README/model files, and successful Airflow run;
practice one clear filter change; close unrelated pages; keep the recording under
three minutes. Do not display keys, `.env`, or private configuration. The required
deliverable is your actual recording; this outline is not a video submission.

## Verified numbers you may use

Use the default completed-month window, June 2025-October 2026, with all age
groups selected: 10,103 intakes; 10,439 outcome status records; 53.5% adoption
share. June 2026 has 1,036 intakes versus 352 in February 2026. Adoption shares
are 62.5% for under-six-month intake age and 45.4% for ages 1-6. Explain that
these are descriptive shares among recorded outcomes, not eventual adoption odds.
The actual final DAG completed five tasks and 52 dbt tests passed.

If using live mode after a later refresh, confirm the displayed numbers again.

## Optional interaction demo

Click June 2026 on the trend: the outcome comparison becomes **915 status
records** for that month. The headline metrics retain the full sidebar period;
the comparison states its own scope. Switch to Record counts to show why equal
percentage-height bars can represent very different sample sizes, then clear
the month focus before quoting the completed-period figures above.

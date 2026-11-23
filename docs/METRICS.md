# Metrics and analytical scope

The source is Austin Animal Center's **current ShelterBuddy** intake and outcome
datasets (`pyqf-r2dc`, `gsvs-ypi7`). Legacy pre-May-2025 archives are excluded.
Both `Cat` and `Kitten` are selected. This is a single-center descriptive study.

## Questions

1. How do monthly cat intake volumes and age composition change over time?
2. How does the mix of recorded outcomes differ by estimated age at intake?

## Units and denominators

- **Intake records** count distinct source intake IDs within one snapshot batch.
  Repeated admissions of the same animal are separate events.
- **Outcome status records** count distinct source outgoing-status IDs, including
  administrative/disposition statuses. Multiple statuses can refer to one stay.
  They must not be called unique cats or unique completed stays.
- **Adoption share** = mapped Adoption records / all selected outcome status
  records in the same age group and outcome-date window. It is not eventual
  adoption probability among admitted cats and not a causal effect of age.
- Monthly intake and outcome lines use their respective event dates. Their
  difference is not absolute shelter population. Outcomes can refer to admissions
  before the current intake dataset begins.
- The app sums counts after filtering before computing percentages. It never
  averages monthly percentages with different denominators.

## Age

Age is estimated from the source birth date **at intake**, including for the
outcome chart. dbt calculates calendar-day difference at the source's recorded
local dates. Boundaries use calendar anniversaries: birth date plus 6 months,
1 year, and 7 years. A date exactly on the first birthday belongs to 1-6 years.
Month-end anniversaries clamp to the last day of the target month, matching
Snowflake DATEADD and the independent Python check. These are calendar-age bins,
rather than fixed day-count approximations. Birth dates may themselves
be estimates. Missing birth dates, negative ages, or ages above 30 years become
Unknown, with quality flags. Cat/Kitten labels are not an exact age measure.

## Outcome grouping

`dbt/seeds/outcome_mapping.csv` maps reviewed source statuses explicitly.
All observed Adopted variants are Adoption; transfers, reclaims, habitat returns,
euthanasia, unassisted deaths, and DOA/disposition statuses remain separate.
Unrecognized statuses become Unmapped and fail a dbt accepted-values test, blocking
publication until the mapping is reviewed. No source IDs are silently removed.

## Repeated stays and invalid durations

The analytical unit remains outgoing-status records. A repeated `(animal_id,
intake_at)` key is flagged, not automatically discarded or described as another
completed stay. Negative elapsed or reported stay durations are flagged. This
project does not use them to estimate waiting time. A future stay-level analysis
would need explicit final-status selection, censoring rules, and validation.

## Time and freshness

The source timestamps have no timezone offset; event months use the recorded
local date without pretending these fields are UTC. Extraction and publication
times are UTC timestamps with timezone. Airflow runs at 08:00 America/Chicago,
including daylight-saving transitions. Default charts omit the first and latest
source months, which may be partial. The available period is too short to claim
stable long-term seasonality.

Full daily cat snapshots capture historical corrections. Extraction checks count
and source `rowsUpdatedAt` before/after pagination; these checks reduce drift but
are not a transactionally frozen API snapshot. Raw batches are append-only;
only a validated, tested, reconciled batch is marked PUBLISHED for the app.

## Linked dashboard scopes

The four headline metrics use the sidebar date range and age selection. Clicking
a trend point restricts only the outcome comparison and its table/CSV to that
month. Its date and record count are displayed explicitly. Clear month focus or
change sidebar filters to return to the full selected window. Switching between
shares and counts changes only the visual encoding, not the underlying records
or denominator. The comparison table shows every displayed age group's sample
size. CSV exports include date/age scope and batch provenance.

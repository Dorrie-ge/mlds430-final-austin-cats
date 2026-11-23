# Daily live-data orchestration

`austin_cats_daily` runs at **08:00 America/Chicago** with `catchup=False`,
`max_active_runs=1`, one retry, and a 15-minute task timeout.

```text
extract_current_cats
  -> validate_snapshot
  -> load_snowflake
  -> dbt_build_and_test
  -> verify_and_publish
```

The extraction task fetches current API data; later tasks consume those exact
files. XCom carries only the batch ID/path, not thousands of records. Files are
in the shared `include/austin_cats/runtime/snapshots/` mount, not a worker's
unshared `/tmp`. The deterministic hash of the Airflow run ID is the batch ID.
Retries reuse a checksum-validated snapshot and skip an already-loaded batch.

## Portable setup

Use Docker Desktop and the official Astro CLI. Initialize a separate directory
with `astro dev init --runtime-version 3.1-25`. Copy this directory's DAG,
Dockerfile, requirements and packages files into that Astro project. Replace
the generated example DAGs so only this project's DAG runs.

Place a copy of the repository under `include/austin_cats/`, excluding `.git`,
`airflow`, keys, local configuration, and generated caches. Place the public
dbt profile template at `include/profiles/profiles.yml` and supply the variables
in `.env.example`. The source code adds `include/austin_cats/src` to Python's
path; dbt runs from `include/austin_cats/dbt`.

Copy the override example to `docker-compose.override.yml`, set
`FINAL_PRIVATE_KEY_PATH` to the host's restricted pipeline key path, and
`FINAL_RUNTIME_UID` to the host UID (501 for the verified Mac setup). The key is
mounted read-only. The provided image adds uid 501; adapt that user mapping for
another OS/user rather than changing private keys to world-readable files.

```sh
ASTRO_TELEMETRY_DISABLED=1 astro dev start --no-proxy --no-browser
```

Open `http://localhost:8080`. Unpause `austin_cats_daily`, trigger a manual run,
and inspect the five task results and logs. Keep the computer and Docker/Airflow
running for daily scheduling. Startup alone does not prove a successful refresh.

Pause the DAG before stopping the local services:

```sh
astro dev stop
```

This preserves metadata/history; `astro dev kill` is not part of the workflow.
The local verification reused the installed HW4 image to save disk space. The
portable Dockerfile here installs the pinned dependencies from the official
Astro base and does not depend on that local image name.

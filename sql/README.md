# Scoped Snowflake configuration

An account administrator executes `setup.sql.example` after substituting the
account's warehouse and **public** RSA keys. The sample creates a dedicated
database/schemas and two service identities. Private keys stay outside Git.

`FINAL_PIPELINE_ROLE` has usage of the selected warehouse and can create
tables/views only in `MLDS430_FINAL.RAW` and `.ANALYTICS`. It owns tables it
creates and therefore can load, update, and grant access to those project tables.
It is not an administrator and has no access to earlier homework databases.

`FINAL_APP_ROLE` has warehouse/database/schema usage. After pipeline initialization
and the first successful dbt build, execute `app_read_grants.sql` as the pipeline
role (the owner of those tables). The app receives SELECT on exactly the batch
registry and the two presentation marts. No future/all-table grants are used.

Use a pipeline key for Airflow and dbt, and a separate app key for Streamlit.
Do not commit keys, real `.env` files, or personal configuration. Actual key
paths are provided through environment variables.

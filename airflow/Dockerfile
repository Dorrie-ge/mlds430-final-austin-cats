FROM astrocrpublic.azurecr.io/runtime:3.1-25
# Optional local uid mapping for read-only 0600 host keys on this Mac.
USER root
RUN useradd --uid 501 --gid 0 --home-dir /usr/local/airflow --no-create-home finalrunner
USER astro

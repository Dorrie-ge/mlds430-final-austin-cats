"""Daily live refresh. A batch reaches the app only after build/tests/reconciliation."""
import hashlib
import json
import os
import sys
from datetime import timedelta
from pathlib import Path
import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.standard.operators.bash import BashOperator

PROJECT=Path('/usr/local/airflow/include/austin_cats')
sys.path.insert(0,str(PROJECT/'src'))

def extract(**context):
    from austin_cats.extract import extract_snapshot
    batch='af_'+hashlib.sha256(context['run_id'].encode()).hexdigest()[:20]
    location=extract_snapshot(batch,PROJECT/'runtime/snapshots')
    return {'batch_id':batch,'directory':location}

def validate(ti):
    from austin_cats.extract import validate_snapshot
    return validate_snapshot(ti.xcom_pull(task_ids='extract_current_cats')['directory'])['batch_id']

def load(ti):
    from austin_cats.warehouse import initialize,load_snapshot
    initialize()
    return load_snapshot(ti.xcom_pull(task_ids='extract_current_cats')['directory'])

def publish(ti):
    from austin_cats.warehouse import verify_and_publish
    batch=ti.xcom_pull(task_ids='extract_current_cats')['batch_id']
    evidence=verify_and_publish(batch)
    folder=PROJECT/'evidence';folder.mkdir(exist_ok=True)
    (folder/f'airflow_publish_{batch}.json').write_text(json.dumps(evidence,indent=2,default=str))
    return evidence

with DAG('austin_cats_daily',schedule='0 8 * * *',
         start_date=pendulum.datetime(2026,11,23,tz='America/Chicago'),
         catchup=False,max_active_runs=1,
         default_args={'owner':'shuoyu','retries':1,'retry_delay':timedelta(minutes=2),'execution_timeout':timedelta(minutes=15)},
         tags=['final-project','austin','cats','live-api']) as dag:
    a=PythonOperator(task_id='extract_current_cats',python_callable=extract)
    b=PythonOperator(task_id='validate_snapshot',python_callable=validate)
    c=PythonOperator(task_id='load_snowflake',python_callable=load)
    d=BashOperator(task_id='dbt_build_and_test',
        bash_command="cd /usr/local/airflow/include/austin_cats/dbt && dbt build --profiles-dir /usr/local/airflow/include/profiles --vars '{\"batch_id\": \"{{ ti.xcom_pull(task_ids=\"extract_current_cats\")[\"batch_id\"] }}\"}'",
        env={'PYTHONPATH':str(PROJECT/'src')},append_env=True)
    e=PythonOperator(task_id='verify_and_publish',python_callable=publish)
    a >> b >> c >> d >> e

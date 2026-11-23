"""Batch-atomic raw loads and gated publication of tested mart batches."""
import json
import os
from pathlib import Path
import snowflake.connector
from .extract import validate_snapshot

def connect(app=False):
    prefix = 'APP_' if app else ''
    return snowflake.connector.connect(
        account=os.environ['SF_ACCOUNT'], user=os.environ[prefix+'SF_USER'],
        role=os.environ[prefix+'SF_ROLE'], warehouse=os.getenv('SF_WAREHOUSE','HW2_WH'),
        database='MLDS430_FINAL', schema='RAW', private_key_file=os.environ[prefix+'SF_PRIVATE_KEY_PATH'],
        session_parameters={'QUERY_TAG':'MLDS430_FINAL_AUSTIN_CATS','TIMEZONE':'UTC','CLIENT_STAGE_ARRAY_BINDING_THRESHOLD':0})

def initialize():
    with connect() as conn, conn.cursor() as c:
        c.execute('CREATE TABLE IF NOT EXISTS RAW.RAW_RECORDS (BATCH_ID VARCHAR, DATASET VARCHAR, EVENT_ID VARCHAR, FETCHED_AT TIMESTAMP_TZ, PAYLOAD_TEXT VARCHAR)')
        c.execute('CREATE TABLE IF NOT EXISTS RAW.BATCHES (BATCH_ID VARCHAR, FETCHED_AT TIMESTAMP_TZ, STATUS VARCHAR, INTAKE_ROWS NUMBER, OUTCOME_ROWS NUMBER, MANIFEST_TEXT VARCHAR, PUBLISHED_AT TIMESTAMP_TZ)')

def load_snapshot(directory):
    manifest = validate_snapshot(directory)
    batch = manifest['batch_id']
    with connect() as conn, conn.cursor() as c:
        c.execute('SELECT STATUS FROM RAW.BATCHES WHERE BATCH_ID=%s',(batch,))
        existing = c.fetchone()
        if existing:
            print(f'Batch {batch} already {existing[0]}; load is idempotent')
            return batch
        try:
            c.execute('BEGIN')
            for kind in ['intakes','outcomes']:
                rows = json.loads((Path(directory)/f'{kind}.json').read_text())
                for start in range(0,len(rows),1000):
                    values = [(batch,kind,r['id'],manifest['fetched_at'],json.dumps(r,separators=(',',':'))) for r in rows[start:start+1000]]
                    c.executemany('INSERT INTO RAW.RAW_RECORDS VALUES (%s,%s,%s,%s,%s)',values)
            c.execute('INSERT INTO RAW.BATCHES (BATCH_ID,FETCHED_AT,STATUS,INTAKE_ROWS,OUTCOME_ROWS,MANIFEST_TEXT) VALUES (%s,%s,%s,%s,%s,%s)',(batch,manifest['fetched_at'],'LOADED',manifest['sources']['intakes']['rows'],manifest['sources']['outcomes']['rows'],json.dumps(manifest)))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK')
            raise
    return batch

def verify_and_publish(batch):
    project=Path(__file__).resolve().parents[2]
    build=json.loads((project/'dbt/target/run_results.json').read_text())
    args=build.get('args',{})
    variables=args.get('vars',{})
    if isinstance(variables,str):
        variables=json.loads(variables)
    if args.get('which')!='build' or variables.get('batch_id')!=batch:
        raise ValueError('Publication requires dbt build results for this exact batch')
    if not build.get('results') or any(r['status'] not in ['success','pass'] for r in build['results']):
        raise ValueError('Publication blocked: dbt build/tests did not all succeed')
    nodes={r['unique_id'] for r in build['results']}
    required={f'model.austin_cats.{name}' for name in ['mart_cat_monthly_flow','mart_cat_age_outcomes','mart_data_quality']}
    if not required.issubset(nodes) or not any(n.startswith('test.') for n in nodes):
        raise ValueError('Publication requires the complete mart build and tests')
    with connect() as conn, conn.cursor() as c:
        c.execute('SELECT INTAKE_ROWS,OUTCOME_ROWS FROM RAW.BATCHES WHERE BATCH_ID=%s',(batch,))
        expected = c.fetchone()
        if not expected:
            raise ValueError('Unknown batch')
        queries = {
            'flow': 'SELECT SUM(INTAKE_RECORDS),SUM(OUTCOME_RECORDS) FROM ANALYTICS.MART_CAT_MONTHLY_FLOW WHERE BATCH_ID=%s',
            'outcomes': 'SELECT SUM(RECORD_COUNT) FROM ANALYTICS.MART_CAT_AGE_OUTCOMES WHERE BATCH_ID=%s',
            'quality': 'SELECT INTAKE_ROWS,OUTCOME_ROWS FROM ANALYTICS.MART_DATA_QUALITY WHERE BATCH_ID=%s',
        }
        evidence = {'batch_id':batch,'dbt_invocation_id':build['metadata']['invocation_id'],
                    'dbt_successful_nodes':len(build['results']),'checks':{}}
        for name,sql in queries.items():
            c.execute(sql,(batch,)); values=tuple(c.fetchone())
            want = expected if name in ['flow','quality'] else (expected[1],)
            if values != tuple(want):
                raise ValueError(f'{name} reconciliation failed: {values} != {want}')
            evidence['checks'][name]={'actual':values,'expected':want,'query_id':c.sfqid}
        c.execute("UPDATE RAW.BATCHES SET STATUS='PUBLISHED',PUBLISHED_AT=CURRENT_TIMESTAMP() WHERE BATCH_ID=%s",(batch,))
        evidence['publish_query_id']=c.sfqid
        print(json.dumps(evidence,indent=2,default=str))
        return evidence

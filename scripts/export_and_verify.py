"""Independently reconcile Snowflake marts against the actual raw snapshot."""
import argparse
import json
from collections import Counter
from datetime import date,timezone
from dateutil.relativedelta import relativedelta
from pathlib import Path
import csv
from austin_cats.extract import validate_snapshot
from austin_cats.warehouse import connect

ROOT=Path(__file__).resolve().parents[1]

def age_group(birth,intake):
    arrival=date.fromisoformat(intake[:10]);dob=date.fromisoformat(birth[:10]) if birth else None
    if dob is None or arrival<dob or arrival>dob+relativedelta(years=30):return 'Unknown'
    if arrival<dob+relativedelta(months=6):return 'Under 6 months'
    if arrival<dob+relativedelta(years=1):return '6-11 months'
    if arrival<dob+relativedelta(years=7):return '1-6 years'
    return '7+ years'

def export(directory):
    directory=Path(directory)
    meta=validate_snapshot(directory);batch=meta['batch_id']
    mapping={r['raw_status']:r['outcome_group'] for r in csv.DictReader((ROOT/'dbt/seeds/outcome_mapping.csv').open())}
    expected_flow=Counter();expected_outcomes=Counter()
    for kind in ['intakes','outcomes']:
        for r in json.loads((directory/f'{kind}.json').read_text()):
            arrival=r['source_date'] if kind=='intakes' else r['intake_date']
            age=age_group(r.get('date_of_birth'),arrival)
            month=(r['source_date'] if kind=='intakes' else r['outcome_date'])[:7]
            expected_flow[(month,age,kind)]+=1
            if kind=='outcomes':expected_outcomes[(month,age,mapping[r['outcome_status']])]+=1
    exports={};query_ids={}
    with connect() as conn,conn.cursor() as c:
        for key,table in [('monthly_flow','MART_CAT_MONTHLY_FLOW'),('age_outcomes','MART_CAT_AGE_OUTCOMES'),('data_quality','MART_DATA_QUALITY')]:
            c.execute(f'SELECT * FROM ANALYTICS.{table} WHERE BATCH_ID=%s ORDER BY ROW_KEY',(batch,))
            columns=[col[0].lower() for col in c.description]
            exports[key]=[dict(zip(columns,r)) for r in c.fetchall()]
            query_ids[key]=c.sfqid
        c.execute("SELECT FETCHED_AT,PUBLISHED_AT,STATUS FROM RAW.BATCHES WHERE BATCH_ID=%s",(batch,))
        fetched,published,status=c.fetchone()
        assert status=='PUBLISHED','Only a published batch may be exported as a successful demo'
    got_flow=Counter()
    for r in exports['monthly_flow']:
        month=str(r['event_month'])[:7]
        got_flow[(month,r['age_group'],'intakes')]=int(r['intake_records'])
        got_flow[(month,r['age_group'],'outcomes')]=int(r['outcome_records'])
    got_outcomes=Counter({(str(r['event_month'])[:7],r['age_group'],r['outcome_group']):int(r['record_count']) for r in exports['age_outcomes']})
    assert got_flow==expected_flow,'Monthly counts differ from independent source-record aggregation'
    assert got_outcomes==expected_outcomes,'Outcome counts differ from independent source-record aggregation'
    dest=ROOT/'data/demo';dest.mkdir(parents=True,exist_ok=True)
    for key in ['monthly_flow','age_outcomes']:
        (dest/f'{key}.json').write_text(json.dumps(exports[key],indent=2,default=str))
    metadata={'batch_id':batch,'fetched_at':str(fetched.astimezone(timezone.utc)),'published_at':str(published.astimezone(timezone.utc)),'mode':'Actual successful Snowflake/dbt export','query_ids':query_ids,'sources':meta['sources']}
    (dest/'metadata.json').write_text(json.dumps(metadata,indent=2))
    result={'batch_id':batch,'independent_python_reconciliation':'PASS','monthly_flow_rows':len(exports['monthly_flow']),'age_outcome_rows':len(exports['age_outcomes']),'query_ids':query_ids,'data_quality':exports['data_quality']}
    (ROOT/'evidence/independent_reconciliation.json').write_text(json.dumps(result,indent=2,default=str))
    print(json.dumps(result,indent=2,default=str))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot_directory');args=p.parse_args();export(args.snapshot_directory)

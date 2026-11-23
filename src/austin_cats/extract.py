"""Ordered complete cat snapshots, not a recent-event-date watermark."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DATASETS = {'intakes': 'pyqf-r2dc', 'outcomes': 'gsvs-ypi7'}
FIELDS = {
    'intakes': 'id,source_date,animal_id,type,source_name,sex,primary_breed,date_of_birth,timestamp',
    'outcomes': 'id,outcome_date,animal_id,outcome_status,type,sex,primary_breed,date_of_birth,intake_date,days_in_shelter,timestamp',
}

def validate_rows(rows, kind):
    if not rows:
        raise ValueError(f'{kind}: empty snapshot; refusing publication')
    ids = [r.get('id') for r in rows]
    if any(not x for x in ids) or len(set(ids)) != len(ids):
        raise ValueError(f'{kind}: missing or repeated event ID')
    required = ['animal_id', 'type', 'source_date'] if kind == 'intakes' else ['animal_id', 'type', 'outcome_date', 'intake_date', 'outcome_status']
    if any(not r.get(f) for r in rows for f in required):
        raise ValueError(f'{kind}: missing required event fields')
    if any(r['type'] not in ('Cat', 'Kitten') for r in rows):
        raise ValueError('Non-cat row in snapshot')

def extract_snapshot(batch_id, directory):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',batch_id):
        raise ValueError('Batch ID must contain only letters, digits, underscores or hyphens')
    directory = Path(directory) / batch_id
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / 'manifest.json').exists():
        if validate_snapshot(directory)['batch_id']!=batch_id:
            raise ValueError('Snapshot batch ID mismatch')
        return str(directory)
    session = requests.Session()
    session.mount('https://', HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[429,500,502,503,504])))
    if os.getenv('SOCRATA_APP_TOKEN'):
        session.headers['X-App-Token'] = os.environ['SOCRATA_APP_TOKEN']
    manifest = {'batch_id': batch_id, 'fetched_at': datetime.now(timezone.utc).isoformat(), 'sources': {}}
    def get(url, params=None):
        response = session.get(url, params=params, timeout=(15,60))
        response.raise_for_status()
        return response.json()
    for kind, dataset in DATASETS.items():
        url = f'https://data.austintexas.gov/resource/{dataset}.json'
        meta_url = f'https://data.austintexas.gov/api/views/{dataset}.json'
        for attempt in range(3):
            before = get(meta_url)
            where = "type in ('Cat','Kitten')"
            count = int(get(url, {'$where':where,'$select':'count(*) as n'})[0]['n'])
            rows = []
            for offset in range(0,count+5000,5000):
                page = get(url, {'$where':where,'$select':FIELDS[kind],'$order':'id ASC','$limit':5000,'$offset':offset})
                rows.extend(page)
                if len(page) < 5000:
                    break
            after = get(meta_url)
            end_count = int(get(url, {'$where':where,'$select':'count(*) as n'})[0]['n'])
            if len(rows) == count == end_count and before.get('rowsUpdatedAt') == after.get('rowsUpdatedAt'):
                break
        else:
            raise RuntimeError(f'{kind}: source changed during pagination; retry later')
        validate_rows(rows,kind)
        content = json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
        (directory/f'{kind}.json').write_bytes(content)
        manifest['sources'][kind] = {'dataset_id':dataset,'url':url,'rows':len(rows),'sha256':hashlib.sha256(content).hexdigest(),'rows_updated_at':after.get('rowsUpdatedAt')}
        print(f'{kind}: {len(rows):,} validated records',flush=True)
    (directory/'manifest.json').write_text(json.dumps(manifest,indent=2))
    validate_snapshot(directory)
    return str(directory)

def validate_snapshot(directory):
    directory = Path(directory)
    manifest = json.loads((directory/'manifest.json').read_text())
    for kind in DATASETS:
        content = (directory/f'{kind}.json').read_bytes()
        if hashlib.sha256(content).hexdigest() != manifest['sources'][kind]['sha256']:
            raise ValueError('Snapshot checksum mismatch')
        rows = json.loads(content)
        validate_rows(rows,kind)
        if len(rows) != manifest['sources'][kind]['rows']:
            raise ValueError('Snapshot count mismatch')
    return manifest

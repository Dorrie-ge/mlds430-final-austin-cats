import argparse
import json
from pathlib import Path
from .extract import extract_snapshot, validate_snapshot
from .warehouse import initialize, load_snapshot, verify_and_publish

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['extract','validate','init','load','publish'])
    p.add_argument('--batch-id')
    p.add_argument('--directory',default='runtime/snapshots')
    args=p.parse_args()
    if args.action=='extract':
        if not args.batch_id: p.error('--batch-id required')
        print(extract_snapshot(args.batch_id,args.directory))
    elif args.action=='validate': print(json.dumps(validate_snapshot(args.directory),indent=2))
    elif args.action=='init': initialize()
    elif args.action=='load': print(load_snapshot(args.directory))
    else:
        if not args.batch_id: p.error('--batch-id required')
        evidence=verify_and_publish(args.batch_id)
        out=Path('evidence')/f'publish_{args.batch_id}.json'
        out.parent.mkdir(exist_ok=True); out.write_text(json.dumps(evidence,indent=2,default=str))

if __name__=='__main__': main()

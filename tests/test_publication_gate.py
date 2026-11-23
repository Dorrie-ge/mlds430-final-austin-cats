import json
from pathlib import Path
import pytest
from austin_cats import warehouse

@pytest.mark.parametrize('batch,status,which',[('other','pass','build'),('expected','fail','build'),('expected','success','run')])
def test_bad_or_wrong_batch_dbt_results_never_reach_publication(tmp_path,monkeypatch,batch,status,which):
    target=tmp_path/'dbt/target';target.mkdir(parents=True)
    (target/'run_results.json').write_text(json.dumps({'args':{'which':which,'vars':{'batch_id':batch}},'results':[{'status':status,'unique_id':'test.example'}]}))
    monkeypatch.setattr(warehouse,'__file__',str(tmp_path/'src/austin_cats/warehouse.py'))
    def forbidden_connection():
        raise AssertionError('Invalid build must be rejected before any warehouse update')
    monkeypatch.setattr(warehouse,'connect',forbidden_connection)
    with pytest.raises(ValueError):warehouse.verify_and_publish('expected')

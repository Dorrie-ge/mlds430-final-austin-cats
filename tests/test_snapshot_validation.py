import pytest
from austin_cats.extract import validate_rows

def record(event='1',animal_type='Kitten'):
    return {'id':event,'animal_id':'a','type':animal_type,'source_date':'2026-11-01T12:00:00'}

def test_cats_and_kittens_included():
    validate_rows([record('1','Cat'),record('2','Kitten')],'intakes')

@pytest.mark.parametrize('rows',[[],[record(),record()],[record(animal_type='Dog')],[{'id':'1'}]])
def test_bad_snapshot_is_not_publishable(rows):
    with pytest.raises(ValueError): validate_rows(rows,'intakes')

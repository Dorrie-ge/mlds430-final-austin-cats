from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.skipif(not (ROOT/'data/demo/metadata.json').exists(),reason='Requires the exported successful Snowflake run')
def test_age_filter_recomputes_counts_and_empty_selection_is_handled(monkeypatch):
    for name in ['SF_ACCOUNT','APP_SF_USER','APP_SF_ROLE','APP_SF_PRIVATE_KEY_PATH']:
        monkeypatch.delenv(name,raising=False)
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    assert not at.exception
    assert len(at.metric)==4
    initial=at.metric[0].value
    at.radio[0].set_value('Record counts').run()
    assert not at.exception
    assert at.metric[0].value==initial
    at.multiselect[0].set_value(['7+ years']).run()
    assert not at.exception
    assert at.metric[0].value != initial
    at.multiselect[0].set_value([]).run()
    assert not at.exception
    assert any('No records' in x.value for x in at.info)

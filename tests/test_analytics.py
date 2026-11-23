import pandas as pd
import pytest
from austin_cats.analytics import age_summary,outcome_breakdown,selected_month

def test_percentages_use_counts_after_month_filter_not_mean_of_monthly_rates():
    raw=pd.DataFrame([
        {'age_group':'7+ years','outcome_group':'Adoption','record_count':1},
        {'age_group':'7+ years','outcome_group':'Transfer','record_count':1},
        {'age_group':'7+ years','outcome_group':'Adoption','record_count':1},
        {'age_group':'7+ years','outcome_group':'Transfer','record_count':7},
        {'age_group':'Unknown','outcome_group':'Transfer','record_count':4},
    ])
    result=age_summary(outcome_breakdown(raw)).set_index('age_group')
    assert result.loc['7+ years','adoption_share']==pytest.approx(.2)
    assert result.loc['Unknown','adoption_share']==0
    assert result.loc['Unknown','outcome_records']==4

def test_chart_selection_outside_new_date_range_is_ignored():
    event={'selection':{'month_focus':[{'event_month':'2026-06'}]}}
    assert selected_month(event,['2026-06','2026-07'])=='2026-06'
    assert selected_month(event,['2026-07']) is None
    assert selected_month({'selection':{'month_focus':[]}},['2026-06']) is None

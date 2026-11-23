"""Filter-aware dashboard summaries; percentages are computed from additive counts."""
AGES=['Under 6 months','6-11 months','1-6 years','7+ years','Unknown']

def selected_month(event, valid_months):
    """Ignore a stale chart selection after changing the date window."""
    values=event.get('selection',{}).get('month_focus',[])
    if not values or not isinstance(values,list) or not isinstance(values[0],dict):
        return None
    month=values[0].get('event_month')
    return month if month in valid_months else None

def outcome_breakdown(outcomes):
    bars=outcomes.groupby(['age_group','outcome_group'],as_index=False)['record_count'].sum()
    bars['total']=bars.groupby('age_group')['record_count'].transform('sum')
    bars=bars[bars['total']>0].copy()
    bars['share']=bars['record_count']/bars['total']
    return bars

def age_summary(bars):
    result=bars.groupby('age_group',as_index=False)['record_count'].sum().rename(columns={'record_count':'outcome_records'})
    adoptions=bars[bars['outcome_group']=='Adoption'].set_index('age_group')['record_count']
    result['adoption_records']=result['age_group'].map(adoptions).fillna(0).astype(int)
    result['adoption_share']=result['adoption_records']/result['outcome_records']
    result['sort_order']=result['age_group'].map({age:i for i,age in enumerate(AGES)})
    return result.sort_values('sort_order').drop(columns='sort_order').reset_index(drop=True)

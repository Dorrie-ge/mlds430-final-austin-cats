"""Read-only Streamlit analytics over published Snowflake mart batches."""
import json
import os
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

ROOT=Path(__file__).resolve().parent
AGES=['Under 6 months','6-11 months','1-6 years','7+ years','Unknown']
COLORS={'Adoption':'#237A68','Transfer':'#5E88B0','Reclaimed':'#D3A23B','Return to habitat':'#8A9D59','Euthanasia':'#C67D78','Unassisted death':'#956D94','Dead on arrival / disposition':'#767D86','Other recorded statuses':'#B6ACA1','Unmapped':'#D04B40'}
st.set_page_config(page_title='Inside the Shelter | Austin Cats',page_icon='🐈',layout='wide')
st.markdown('''<style>
.stApp {background:#FAF9F5;color:#23352E;}
[data-testid="stMainBlockContainer"] {padding-top:4rem;}
[data-testid="stMetric"] {background:#FFFFFF;border:1px solid #E3E8DF;border-radius:12px;padding:14px;}
.eyebrow{letter-spacing:.16em;color:#477C69;font-size:.8rem;font-weight:700;}
</style>''',unsafe_allow_html=True)
st.markdown('<div class="eyebrow">AUSTIN ANIMAL CENTER · CAT & KITTEN RECORDS</div>',unsafe_allow_html=True)
st.title('Inside the Shelter')
st.write('Explore how cat intake changes over time, and how recorded outcomes differ by age at intake.')

@st.cache_data(ttl=60)
def load_data(mode):
    if mode=='Snowflake · latest published batch':
        from austin_cats.warehouse import connect
        with connect(app=True) as conn,conn.cursor() as c:
            c.execute("SELECT BATCH_ID,FETCHED_AT,PUBLISHED_AT FROM RAW.BATCHES WHERE STATUS='PUBLISHED' ORDER BY FETCHED_AT DESC LIMIT 1")
            row=c.fetchone()
            if row is None: raise ValueError('No published batch. Complete the pipeline first.')
            batch,fetched,published=row
            frames=[]
            for table in ['MART_CAT_MONTHLY_FLOW','MART_CAT_AGE_OUTCOMES']:
                c.execute(f'SELECT * FROM ANALYTICS.{table} WHERE BATCH_ID=%s',(batch,))
                frames.append(pd.DataFrame(c.fetchall(),columns=[x[0].lower() for x in c.description]))
            return frames[0],frames[1],{'batch_id':batch,'fetched_at':str(fetched),'published_at':str(published)}
    flow=pd.read_json(ROOT/'data/demo/monthly_flow.json')
    outcomes=pd.read_json(ROOT/'data/demo/age_outcomes.json')
    meta=json.loads((ROOT/'data/demo/metadata.json').read_text())
    return flow,outcomes,meta

configured=all(os.getenv(x) for x in ['SF_ACCOUNT','APP_SF_USER','APP_SF_ROLE','APP_SF_PRIVATE_KEY_PATH'])
with st.sidebar:
    st.header('Explore the data')
    mode=st.selectbox('Data source',['Snowflake · latest published batch','Recorded successful run'],index=0 if configured else 1)
    if st.button('Refresh data'):
        load_data.clear()
    st.caption('Recorded mode uses exported results from a verified Snowflake/dbt run. It does not fetch live data.')
try:
    flow,outcomes,meta=load_data(mode)
except Exception as exc:
    st.error(f'Unable to load the selected data source: {type(exc).__name__}. Check configuration or select the recorded successful run.')
    st.stop()
if flow.empty or outcomes.empty:
    st.error('The selected published batch has no analytical rows.');st.stop()
for frame in [flow,outcomes]:
    frame['event_month']=pd.to_datetime(frame['event_month']).dt.strftime('%Y-%m')
months=sorted(flow['event_month'].unique())
with st.sidebar:
    period=st.select_slider('Month range',options=months,value=(months[1],months[-2]) if len(months)>2 else (months[0],months[-1]))
    ages=st.multiselect('Age at intake',AGES,default=AGES)
    st.divider()
    st.caption('Age is estimated from recorded birth date at intake, not from the Cat/Kitten label.')
    st.caption('Unknown includes missing birth dates and invalid ages. Both cats and kittens are included.')
    st.caption('Daily Airflow refresh requires the local scheduler to be running.')
selected_flow=flow[flow['event_month'].between(*period)&flow['age_group'].isin(ages)]
selected_outcomes=outcomes[outcomes['event_month'].between(*period)&outcomes['age_group'].isin(ages)]
if selected_flow.empty or selected_outcomes.empty:
    st.info('No records for these filters. Select at least one age group and a wider month range.');st.stop()
intakes=int(selected_flow['intake_records'].sum()); exits=int(selected_outcomes['record_count'].sum())
adoptions=int(selected_outcomes.loc[selected_outcomes['outcome_group']=='Adoption','record_count'].sum())
unknown=int(selected_outcomes.loc[selected_outcomes['age_group']=='Unknown','record_count'].sum())
cols=st.columns(4)
cols[0].metric('Intake records',f'{intakes:,}')
cols[1].metric('Outcome status records',f'{exits:,}')
cols[2].metric('Adoption share',f'{adoptions/exits:.1%}' if exits else '—',help='Adoption records divided by all selected outcome status records.')
cols[3].metric('Unknown-age outcomes',f'{unknown:,}')
refreshed=pd.Timestamp(meta['fetched_at']).tz_convert('UTC').strftime('%b %d, %Y %H:%M UTC')
st.caption(f"{period[0]} to {period[1]} · {mode} · Refreshed {refreshed}")
if period[0]==months[0] or period[1]==months[-1]:
    st.info('A boundary month is selected. The first source month and current latest month may be partial.')

st.subheader('01  Monthly flow')
st.write('Compare intake events with outgoing-status records in each calendar month.')
trend=selected_flow.groupby('event_month',as_index=False)[['intake_records','outcome_records']].sum()
trend=trend.melt('event_month',var_name='series',value_name='records')
trend['series']=trend['series'].map({'intake_records':'Intake records','outcome_records':'Outcome status records'})
line=alt.Chart(trend).mark_line(point=True,strokeWidth=3).encode(
    x=alt.X('event_month:O',title='Event month',axis=alt.Axis(labelAngle=-45)),
    y=alt.Y('records:Q',title='Records',scale=alt.Scale(zero=True)),
    color=alt.Color('series:N',title=None,scale=alt.Scale(domain=['Intake records','Outcome status records'],range=['#237A68','#D39A48'])),
    tooltip=[alt.Tooltip('event_month:O',title='Month'),alt.Tooltip('series:N',title='Series'),alt.Tooltip('records:Q',title='Records',format=',')]
).properties(height=260)
st.altair_chart(line,width='stretch')
st.caption('Intakes use intake dates; outcomes use outcome dates. These are event counts, not a matched admission cohort or a shelter-inventory estimate.')
with st.expander('Explore intake age composition by month'):
    mix=selected_flow.groupby(['event_month','age_group'],as_index=False)['intake_records'].sum()
    mix['monthly_total']=mix.groupby('event_month')['intake_records'].transform('sum')
    mix=mix[mix['monthly_total']>0].copy()
    mix['share']=mix['intake_records']/mix['monthly_total']
    area=alt.Chart(mix).mark_bar().encode(
        x=alt.X('event_month:O',title='Intake month',axis=alt.Axis(labelAngle=-45)),
        y=alt.Y('share:Q',stack='zero',title='Share of selected intake records',axis=alt.Axis(format='%')),
        color=alt.Color('age_group:N',sort=AGES,title='Age at intake'),
        tooltip=[alt.Tooltip('event_month:O',title='Month'),alt.Tooltip('age_group:N',title='Age'),alt.Tooltip('intake_records:Q',title='Records',format=','),alt.Tooltip('share:Q',title='Share',format='.1%')]
    ).properties(height=240)
    st.altair_chart(area,width='stretch')
    st.caption('Shares are recomputed among the age groups currently selected in the sidebar.')

st.subheader('02  Outcomes by age at intake')
st.write('Within each age group, how are the recorded outcomes distributed?')
bars=selected_outcomes.groupby(['age_group','outcome_group'],as_index=False)['record_count'].sum()
bars['total']=bars.groupby('age_group')['record_count'].transform('sum')
bars['share']=bars['record_count']/bars['total']
chart=alt.Chart(bars).mark_bar(cornerRadiusTopLeft=2,cornerRadiusTopRight=2).encode(
    x=alt.X('age_group:N',sort=AGES,title='Estimated age at intake',axis=alt.Axis(labelAngle=0)),
    y=alt.Y('share:Q',stack='zero',title='Share of outcomes',axis=alt.Axis(format='%'),scale=alt.Scale(domain=[0,1])),
    color=alt.Color('outcome_group:N',title='Recorded outcome',legend=alt.Legend(orient='bottom',columns=2,labelLimit=300),scale=alt.Scale(domain=[k for k in COLORS if k in set(bars['outcome_group'])],range=[v for k,v in COLORS.items() if k in set(bars['outcome_group'])])),
    tooltip=[alt.Tooltip('age_group:N',title='Age'),alt.Tooltip('outcome_group:N',title='Outcome'),alt.Tooltip('record_count:Q',title='Records',format=','),alt.Tooltip('total:Q',title='Age-group denominator',format=','),alt.Tooltip('share:Q',title='Share',format='.1%')]
).properties(height=420)
st.altair_chart(chart,width='stretch')
st.caption('Denominator: all outcome status records for that age group in the selected outcome months. This is not the probability that an admitted cat will eventually be adopted.')

with st.expander('Definitions, data quality, and record-level limitations'):
    st.caption(f"Published snapshot batch: {meta['batch_id']}")
    st.write('An outcome is a recorded outgoing-status update. Some stays have multiple status records. We preserve source event IDs; records are not unique cats or unique completed stays. Unknown ages remain visible. Age groups use calendar birthdays at 6 months, 1 year and 7 years, with month-end dates clamped to the target month.')
    st.write(f"Selected outcomes flagged with a repeated-stay key: {int(selected_outcomes['repeated_stay_records'].sum()):,}. Flagged invalid durations: {int(selected_outcomes['invalid_duration_records'].sum()):,}. Invalid durations are not used for stay-length claims.")
    st.write('All observed Adopted variants map to Adoption. Transfers and returns to habitat are separate groups. Source revisions may change historical counts. The available period is too short to establish long-term seasonality or causal effects of age.')
    st.dataframe(bars[['age_group','outcome_group','record_count','total','share']],hide_index=True,width='stretch')
st.download_button('Download filtered outcome counts',bars.to_csv(index=False),'austin_cat_outcome_counts.csv','text/csv')
st.caption('Sources: City of Austin · Current ShelterBuddy intakes (pyqf-r2dc) and outcomes (gsvs-ypi7), accessed through the public Socrata API.')

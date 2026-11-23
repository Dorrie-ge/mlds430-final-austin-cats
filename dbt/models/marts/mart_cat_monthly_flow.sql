with events as (
    select batch_id,fetched_at,event_month,age_group,1 as intake_record,0 as outcome_record from {{ ref('stg_cat_intakes') }}
    union all
    select batch_id,fetched_at,event_month,age_group,0,1 from {{ ref('stg_cat_outcomes') }}
)
select md5(batch_id||'|'||event_month::varchar||'|'||age_group) as row_key,
       batch_id,max(fetched_at) as fetched_at,event_month,age_group,
       sum(intake_record)::integer as intake_records,
       sum(outcome_record)::integer as outcome_records
from events
group by batch_id,event_month,age_group

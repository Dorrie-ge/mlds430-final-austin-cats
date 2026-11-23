select md5(batch_id||'|'||event_month::varchar||'|'||age_group||'|'||outcome_group) as row_key,
       batch_id,max(fetched_at) as fetched_at,event_month,age_group,outcome_group,
       count(*)::integer as record_count,
       count_if(repeated_stay)::integer as repeated_stay_records,
       count_if(invalid_duration)::integer as invalid_duration_records
from {{ ref('stg_cat_outcomes') }}
group by batch_id,event_month,age_group,outcome_group

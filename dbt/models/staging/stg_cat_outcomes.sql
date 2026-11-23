with parsed as (
    select batch_id, fetched_at, event_id, parse_json(payload_text) as p
    from {{ source('raw','raw_records') }}
    where dataset='outcomes' and {{ batch_filter() }}
), typed as (
    select batch_id, fetched_at, event_id,
        p:animal_id::varchar as animal_id, p:type::varchar as animal_type,
        p:outcome_date::timestamp_ntz as outcome_at,
        p:intake_date::timestamp_ntz as intake_at,
        try_to_timestamp_ntz(p:date_of_birth::varchar)::date as birth_date,
        p:outcome_status::varchar as raw_status,
        try_to_number(p:days_in_shelter::varchar) as reported_stay_days,
        datediff('day',birth_date,intake_at::date) as age_days
    from parsed
)
select t.*, {{ age_group('birth_date','intake_at') }} as age_group,
    birth_date is null as missing_birth_date,
    coalesce(intake_at::date<birth_date or intake_at::date>dateadd('year',30,birth_date),false) as invalid_age,
    outcome_at<intake_at or reported_stay_days<0 as invalid_duration,
    count(*) over (partition by batch_id,animal_id,intake_at)>1 as repeated_stay,
    coalesce(m.outcome_group,'Unmapped') as outcome_group,
    date_trunc('month',outcome_at)::date as event_month
from typed t
left join {{ ref('outcome_mapping') }} m on t.raw_status=m.raw_status

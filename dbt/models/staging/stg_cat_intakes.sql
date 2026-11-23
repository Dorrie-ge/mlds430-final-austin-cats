with parsed as (
    select batch_id, fetched_at, event_id, parse_json(payload_text) as p
    from {{ source('raw','raw_records') }}
    where dataset='intakes' and {{ batch_filter() }}
), typed as (
    select batch_id, fetched_at, event_id,
        p:animal_id::varchar as animal_id,
        p:type::varchar as animal_type,
        p:source_date::timestamp_ntz as intake_at,
        try_to_timestamp_ntz(p:date_of_birth::varchar)::date as birth_date,
        p:source_name::varchar as intake_type,
        p:primary_breed::varchar as breed,
        datediff('day',birth_date,intake_at::date) as age_days
    from parsed
)
select *, {{ age_group('birth_date','intake_at') }} as age_group,
    birth_date is null as missing_birth_date,
    coalesce(intake_at::date<birth_date or intake_at::date>dateadd('year',30,birth_date),false) as invalid_age,
    date_trunc('month',intake_at)::date as event_month
from typed

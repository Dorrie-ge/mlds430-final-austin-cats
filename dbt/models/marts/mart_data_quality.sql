select md5(i.batch_id) as row_key, i.batch_id,i.intake_rows,o.outcome_rows,
       i.unknown_age_intakes,o.unknown_age_outcomes,o.invalid_durations,
       o.repeated_stay_records,o.unmapped_status_records
from (
    select batch_id,count(*) as intake_rows,count_if(age_group='Unknown') as unknown_age_intakes
    from {{ ref('stg_cat_intakes') }} group by batch_id
) i
join (
    select batch_id,count(*) as outcome_rows,count_if(age_group='Unknown') as unknown_age_outcomes,
           count_if(invalid_duration) as invalid_durations,count_if(repeated_stay) as repeated_stay_records,
           count_if(outcome_group='Unmapped') as unmapped_status_records
    from {{ ref('stg_cat_outcomes') }} group by batch_id
) o using(batch_id)

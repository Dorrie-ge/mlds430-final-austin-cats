select row_key from {{ ref('mart_cat_monthly_flow') }} where intake_records<0 or outcome_records<0
union all
select row_key from {{ ref('mart_cat_age_outcomes') }} where record_count<0 or repeated_stay_records<0 or invalid_duration_records<0

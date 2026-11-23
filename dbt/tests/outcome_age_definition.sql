select * from {{ ref('stg_cat_outcomes') }}
where age_group <> {{ age_group('birth_date','intake_at') }}

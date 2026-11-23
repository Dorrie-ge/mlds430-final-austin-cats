with raw_counts as (
 select batch_id,dataset,count(*) as n from {{ source('raw','raw_records') }}
 where {{ batch_filter() }} group by batch_id,dataset
), flow as (
 select batch_id,sum(intake_records) as i,sum(outcome_records) as o
 from {{ ref('mart_cat_monthly_flow') }} where {{ batch_filter() }} group by batch_id
), outcomes as (
 select batch_id,sum(record_count) as o from {{ ref('mart_cat_age_outcomes') }}
 where {{ batch_filter() }} group by batch_id
)
select r.* from raw_counts r
left join flow f using(batch_id)
left join outcomes o using(batch_id)
where (r.dataset='intakes' and coalesce(f.i,-1)<>r.n)
   or (r.dataset='outcomes' and (coalesce(f.o,-1)<>r.n or coalesce(o.o,-1)<>r.n))

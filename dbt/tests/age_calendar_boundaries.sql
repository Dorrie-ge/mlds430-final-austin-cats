with cases as (
 select '2025-11-23'::date as dob,'2026-11-23'::date as arrival,'1-6 years' as expected
 union all select '2026-05-23'::date,'2026-11-23'::date,'6-11 months'
 union all select '2026-05-24'::date,'2026-11-23'::date,'Under 6 months'
 union all select '2019-11-23'::date,'2026-11-23'::date,'7+ years'
 union all select '2024-02-29'::date,'2025-02-28'::date,'1-6 years'
 union all select '2026-01-01'::date,'2025-12-31'::date,'Unknown'
 union all select null::date,'2026-11-23'::date,'Unknown'
)
select * from cases where {{ age_group('dob','arrival') }}<>expected

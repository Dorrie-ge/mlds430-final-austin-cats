{% macro age_group(birth, intake) %}
case when {{ birth }} is null or {{ intake }}::date < {{ birth }}
          or {{ intake }}::date > dateadd('year',30,{{ birth }}) then 'Unknown'
     when {{ intake }}::date < dateadd('month',6,{{ birth }}) then 'Under 6 months'
     when {{ intake }}::date < dateadd('year',1,{{ birth }}) then '6-11 months'
     when {{ intake }}::date < dateadd('year',7,{{ birth }}) then '1-6 years'
     else '7+ years' end
{% endmacro %}

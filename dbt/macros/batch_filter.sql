{% macro batch_filter() %}
{% if var('batch_id', '') %}
batch_id = '{{ var("batch_id") }}'
{% else %}
batch_id = (select batch_id from {{ source('raw','batches') }} order by fetched_at desc limit 1)
{% endif %}
{% endmacro %}

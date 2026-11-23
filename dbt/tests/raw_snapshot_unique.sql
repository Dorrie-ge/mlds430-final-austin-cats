select batch_id,dataset,event_id,count(*) as n
from {{ source('raw','raw_records') }}
where {{ batch_filter() }} group by batch_id,dataset,event_id having count(*)>1

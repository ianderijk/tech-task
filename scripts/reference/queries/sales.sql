select
    s.tran_id,
    s.tran_date::date as tran_date,
    s.cust_id,
    s.prod_id,
    r.tran_date::date as refund_date
from deduplicated_transactions as s
left join deduplicated_transactions as r on r.reversal = s.tran_id
where s.reversal is null

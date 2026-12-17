select cust_id
from sales
where refund_date is null
group by cust_id
having count(distinct strftime(tran_date, '%Y-%m')) = (
    select count(distinct strftime(tran_date, '%Y-%m')) from sales
)
order by cust_id

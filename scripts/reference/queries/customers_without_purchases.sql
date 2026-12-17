select c.cust_id
from customers as c
left join transactions as t using (cust_id)
where t.cust_id is null
order by c.cust_id

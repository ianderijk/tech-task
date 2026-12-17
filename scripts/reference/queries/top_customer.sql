select
    s.cust_id,
    printf('£%.2f', sum(p.price) / 100) as total_spent
from sales as s
join products as p using (prod_id)
where s.refund_date is null
group by s.cust_id
order by sum(p.price) desc
limit 1

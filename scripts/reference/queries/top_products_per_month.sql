select
    strftime(s.tran_date, '%Y-%m') as month,
    p.name,
    count(*) as units_sold
from sales as s
join products as p using (prod_id)
where s.refund_date is null
group by month, p.name
qualify rank() over (partition by month order by count(*) desc) <= 2
order by month, units_sold desc, p.name

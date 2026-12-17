with monthly as (
    select
        strftime(s.tran_date, '%Y-%m') as month,
        sum(p.price) as revenue
    from sales as s
    join products as p using (prod_id)
    where s.refund_date is null
    group by month
)
select
    month,
    revenue,
    revenue - lag(revenue) over (order by month) as change
from monthly
order by month

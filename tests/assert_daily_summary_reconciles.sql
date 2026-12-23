-- The daily summary must add up to the same totals as the fact table.

with daily as (
    select sum(transactions) as n, sum(total_amount) as total from {{ ref('mart_daily_summary') }}
),

fact as (
    select count(*) as n, sum(amount) as total from {{ ref('fct_transactions') }}
)

select *
from daily cross join fact
where daily.n is distinct from fact.n or daily.total is distinct from fact.total

-- A handful of rows don't balance in the source, so this is a threshold, not a
-- rule. Fewer than 99.9% matching would mean the logic or the data has changed.

select avg(is_origin_balance_consistent::int) as share_consistent
from {{ ref('fct_transactions') }}
having avg(is_origin_balance_consistent::int) < 0.999

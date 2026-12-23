-- One row per account that appears on either side of a transaction.

with sides as (

    select origin_account_id as account_id, step_number, amount, 'sent' as side
    from {{ ref('stg_transactions') }}

    union all

    select destination_account_id, step_number, amount, 'received'
    from {{ ref('stg_transactions') }}

)

select
    account_id,
    case when starts_with(account_id, 'M') then 'Merchant' else 'Customer' end as account_type,
    min(step_number)                                as first_step,
    max(step_number)                                as last_step,
    count(*) filter (where side = 'sent')           as times_as_origin,
    count(*) filter (where side = 'received')       as times_as_destination,
    coalesce(sum(amount) filter (where side = 'sent'), 0)     as amount_as_origin,
    coalesce(sum(amount) filter (where side = 'received'), 0) as amount_as_destination
from sides
group by account_id

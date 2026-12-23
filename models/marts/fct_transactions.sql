-- The central fact table: one row per transaction, plus balance checks.

with transactions as (

    select * from {{ ref('stg_transactions') }}

),

types as (

    select transaction_type, money_direction from {{ ref('dim_transaction_type') }}

),

expected as (

    select
        t.*,
        -- What the sender's balance should be afterwards. PaySim stops at zero
        -- when the amount is larger than the balance.
        case
            when y.money_direction = 'in' then t.origin_balance_before + t.amount
            else greatest(t.origin_balance_before - t.amount, 0)
        end as origin_balance_expected,
        y.money_direction
    from transactions as t
    left join types as y using (transaction_type)

)

select
    transaction_id,
    step_number,
    transaction_type,
    origin_account_id,
    destination_account_id,
    is_merchant_destination,
    amount,
    origin_balance_before,
    origin_balance_after,
    destination_balance_before,
    destination_balance_after,
    is_fraud,
    is_flagged_by_system,

    -- PaySim rounds balances, so differences of one cent are expected
    abs(origin_balance_after - origin_balance_expected) <= 0.01         as is_origin_balance_consistent,
    money_direction = 'out' and amount > origin_balance_before          as is_amount_over_balance,
    money_direction = 'out' and amount > 0 and amount = origin_balance_before as is_full_balance_sent
from expected

-- One row per transaction, with clear names, proper types and no business logic.

with source as (

    select * from {{ source('raw', 'paysim_transactions') }}

),

renamed as (

    select
        source_row                                  as transaction_id,
        step                                        as step_number,
        upper(trim(type))                           as transaction_type,
        amount,

        nameOrig                                    as origin_account_id,
        oldbalanceOrg                               as origin_balance_before,
        newbalanceOrig                              as origin_balance_after,

        nameDest                                    as destination_account_id,
        starts_with(nameDest, 'M')                  as is_merchant_destination,

        -- PaySim does not record merchant balances and stores 0 instead.
        -- Null is honest here: 0 would look like an empty account.
        case when not starts_with(nameDest, 'M') then oldbalanceDest end as destination_balance_before,
        case when not starts_with(nameDest, 'M') then newbalanceDest end as destination_balance_after,

        isFraud = 1                                 as is_fraud,
        isFlaggedFraud = 1                          as is_flagged_by_system

    from source

)

select * from renamed

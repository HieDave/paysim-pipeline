select
    count(*)                                                        as total_rows,
    count(*) filter (where is_fraud)                                as frauds,
    count(*) filter (where is_fraud and is_full_balance_sent)       as frauds_emptying_account,
    count(*) filter (where not is_fraud and is_full_balance_sent)   as genuine_emptying_account,
    count(*) filter (where is_flagged_by_system)                    as flagged_by_paysim,
    count(*) filter (where not is_origin_balance_consistent)        as balance_mismatches
from fct_transactions
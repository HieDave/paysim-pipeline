select transaction_id, amount
from {{ ref('stg_transactions') }}
where amount < 0 or origin_balance_before < 0 or origin_balance_after < 0

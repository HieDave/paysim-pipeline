select
    transaction_type,
    type_label,
    money_direction,
    description
from {{ ref('transaction_types') }}

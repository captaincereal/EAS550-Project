select
    seller_id,
    seller_state
from {{ source('olist', 'sellers') }}

-- business rule: an order can't arrive before it was placed
select
    order_item_key,
    purchased_at,
    delivered_at
from {{ ref('fct_order_items') }}
where delivered_at is not null
    and delivered_at < purchased_at

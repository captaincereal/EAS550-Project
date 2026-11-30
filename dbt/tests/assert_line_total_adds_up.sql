-- business rule: line_total is price plus freight and never negative
select order_item_key
from {{ ref('fct_order_items') }}
where line_total <> price + freight_value
    or line_total < 0

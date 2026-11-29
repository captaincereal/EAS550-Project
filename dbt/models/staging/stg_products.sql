select
    product_id,
    product_category_name as product_category
from {{ source('olist', 'products') }}

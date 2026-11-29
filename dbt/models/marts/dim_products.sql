select
    product_id,
    coalesce(product_category, 'unknown') as product_category
from {{ ref('stg_products') }}

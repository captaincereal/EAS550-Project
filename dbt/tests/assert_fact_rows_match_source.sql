-- fails when the fact is empty or doesn't have one row per source item line
with counts as (
    select
        (select count(*) from {{ ref('fct_order_items') }}) as fact_rows,
        (select count(*) from {{ source('olist', 'order_items') }}) as source_rows
)

select *
from counts
where fact_rows = 0
    or fact_rows <> source_rows
